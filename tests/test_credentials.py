import json
import pathlib
import time

import pytest

from doubao_checkin import config, credentials


def test_normalize_accepts_val_alias():
    cookie = credentials.normalize_cookie(
        {"name": "sessionid", "val": "abc", "host_key": ".doubao.com"}
    )
    assert cookie["value"] == "abc"
    assert cookie["domain"] == ".doubao.com"


def test_normalize_rejects_empty_value():
    assert credentials.normalize_cookie({"name": "sessionid", "value": ""}) is None
    assert credentials.normalize_cookie({"name": "", "value": "abc"}) is None


def test_normalize_accepts_expiration_date():
    cookie = credentials.normalize_cookie(
        {"name": "sessionid", "value": "a", "expirationDate": 1893456000.5}
    )
    assert cookie["expires"] == pytest.approx(1893456000.5)


def test_normalize_tolerates_bad_expires():
    cookie = credentials.normalize_cookie({"name": "sessionid", "value": "a", "expires": "下午"})
    assert cookie["expires"] == -1


def test_normalize_converts_millisecond_timestamp():
    cookie = credentials.normalize_cookie(
        {"name": "sessionid", "value": "a", "expires": 1893456000500}
    )
    assert cookie["expires"] == pytest.approx(1893456000.5)


def test_parse_array_and_object():
    assert (
        len(credentials.cookies_from_json(json.dumps([{"name": "sessionid", "value": "a"}]))) == 1
    )
    assert (
        len(
            credentials.cookies_from_json(
                json.dumps({"cookies": [{"name": "sid_tt", "value": "b"}]})
            )
        )
        == 1
    )


def test_parse_cookie_header():
    raw = json.dumps({"cookie": "sessionid=x; sid_guard=y"})
    cookies = credentials.cookies_from_json(raw)
    assert {c["name"] for c in cookies} == {"sessionid", "sid_guard"}


def test_parse_cookie_header_with_prefix():
    cookies = credentials.cookies_from_json(json.dumps({"cookie": "Cookie: sessionid=x"}))
    assert cookies[0]["name"] == "sessionid"


def test_empty_json_is_an_error():
    with pytest.raises(ValueError):
        credentials.cookies_from_json("[]")


def test_session_days_left_prefers_session_cookie():
    soon = {"name": "sessionid", "value": "x", "expires": time.time() + 86400}
    later = {"name": "sid_guard", "value": "x", "expires": time.time() + 86400 * 30}
    assert credentials.session_days_left([later, soon]) == pytest.approx(1.0, abs=0.1)


def test_session_days_left_ignores_session_cookies():
    assert credentials.session_days_left([{"name": "sessionid", "value": "x"}]) is None


def _session_cookie(expires: float = -1) -> dict:
    return {"name": "sessionid", "value": "x", "expires": expires}


def test_load_credential_from_env(monkeypatch):
    monkeypatch.setenv("DOUBAO_COOKIES_JSON", json.dumps([_session_cookie()]))
    monkeypatch.setattr(config, "COOKIE_FILE", pathlib.Path("/nonexistent"))
    credential = credentials.load_credential()
    assert credential.mode == "env"


def test_load_credential_from_file(tmp_path, monkeypatch):
    cookie_file = tmp_path / "cookies.json"
    cookie_file.write_text(json.dumps([_session_cookie()]), encoding="utf-8")
    monkeypatch.delenv("DOUBAO_COOKIES_JSON", raising=False)
    monkeypatch.setattr(config, "COOKIE_FILE", cookie_file)
    credential = credentials.load_credential()
    assert credential.mode == "file"


def test_env_has_priority_over_file(tmp_path, monkeypatch):
    cookie_file = tmp_path / "cookies.json"
    cookie_file.write_text(json.dumps([{"name": "sid_tt", "value": "file"}]), encoding="utf-8")
    monkeypatch.setenv("DOUBAO_COOKIES_JSON", json.dumps([_session_cookie()]))
    monkeypatch.setattr(config, "COOKIE_FILE", cookie_file)
    assert credentials.load_credential().mode == "env"


def test_bad_env_does_not_fall_back_to_file(tmp_path, monkeypatch):
    cookie_file = tmp_path / "cookies.json"
    cookie_file.write_text(json.dumps([_session_cookie()]), encoding="utf-8")
    monkeypatch.setenv("DOUBAO_COOKIES_JSON", "{bad")
    monkeypatch.setattr(config, "COOKIE_FILE", cookie_file)
    with pytest.raises(RuntimeError, match="DOUBAO_COOKIES_JSON"):
        credentials.load_credential()


def test_env_requires_session_cookie(monkeypatch):
    monkeypatch.setenv("DOUBAO_COOKIES_JSON", json.dumps([{"name": "other", "value": "x"}]))
    with pytest.raises(RuntimeError, match="sessionid"):
        credentials.load_credential()


def test_file_requires_session_cookie(tmp_path, monkeypatch):
    cookie_file = tmp_path / "cookies.json"
    cookie_file.write_text(json.dumps([{"name": "other", "value": "x"}]), encoding="utf-8")
    monkeypatch.delenv("DOUBAO_COOKIES_JSON", raising=False)
    monkeypatch.setattr(config, "COOKIE_FILE", cookie_file)
    with pytest.raises(RuntimeError, match="sessionid"):
        credentials.load_credential()


def test_missing_credential_message(tmp_path, monkeypatch):
    monkeypatch.delenv("DOUBAO_COOKIES_JSON", raising=False)
    monkeypatch.setattr(config, "COOKIE_FILE", tmp_path / "missing.json")
    with pytest.raises(RuntimeError, match="DOUBAO_COOKIES_JSON"):
        credentials.load_credential()
