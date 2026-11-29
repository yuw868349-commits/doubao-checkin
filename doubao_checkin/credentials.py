"""登录凭据。

只接受两种来源：`DOUBAO_COOKIES_JSON` 环境变量，或 `data/cookies.json`。
不读取豆包客户端数据库，不写回任何文件。
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field

from . import config


@dataclass
class Credential:
    cookies: list[dict] = field(default_factory=list)
    mode: str = ""


def _as_expires(raw: object) -> float:
    """Cookie 过期时间统一成 Unix 秒；认不出来、0、负数都当会话 Cookie。"""
    if raw is None or isinstance(raw, bool):
        return -1.0
    if isinstance(raw, (int, float)):
        value = float(raw)
    else:
        text = str(raw).strip()
        if not text:
            return -1.0
        try:
            value = float(text)
        except ValueError:
            return -1.0
    if value <= 0:
        return -1.0
    # 有些导出工具给的是毫秒时间戳，统一换算成秒
    if value > 1e11:
        value /= 1000.0
    return value


def normalize_cookie(raw: dict) -> dict | None:
    name = raw.get("name")
    value = raw.get("value", raw.get("val"))
    if not name or value in (None, ""):
        return None
    text = str(value).strip()
    if not text:
        return None
    return {
        "name": str(name),
        "value": text,
        "domain": str(raw.get("domain") or raw.get("host_key") or ".doubao.com"),
        "path": str(raw.get("path") or "/"),
        "expires": _as_expires(
            raw.get("expires", raw.get("expires_utc", raw.get("expirationDate")))
        ),
    }


def _parse_cookie_header(header: str) -> list[dict]:
    cookies = []
    if header.lower().startswith("cookie:"):
        header = header[len("cookie:") :]
    for chunk in header.split(";"):
        chunk = chunk.strip()
        if not chunk or "=" not in chunk:
            continue
        name, value = chunk.split("=", 1)
        cookies.append({"name": name.strip(), "value": value.strip()})
    return cookies


def cookies_from_json(raw: str) -> list[dict]:
    data = json.loads(raw)
    if isinstance(data, dict):
        if "cookies" in data:
            data = data["cookies"]
        elif "cookie" in data and isinstance(data["cookie"], str):
            data = _parse_cookie_header(data["cookie"])
        else:
            data = [data]
    if not isinstance(data, list):
        raise ValueError("Cookie JSON 必须是数组，或带 cookies 字段的对象")

    # 数组里混着 "a=b; c=d" 这种字符串也认
    expanded: list[dict] = []
    for item in data:
        if isinstance(item, str):
            expanded.extend(_parse_cookie_header(item))
        elif isinstance(item, dict):
            expanded.append(item)

    cookies = [cookie for item in expanded if (cookie := normalize_cookie(item))]
    if not cookies:
        raise ValueError("Cookie JSON 里没有可用的 name/value 对")
    return cookies


def _has_session(cookies: list[dict]) -> bool:
    return any(cookie.get("name") in config.SESSION_COOKIE_NAMES for cookie in cookies)


def _load_env() -> Credential | None:
    raw = os.environ.get("DOUBAO_COOKIES_JSON", "").strip()
    if not raw:
        return None
    try:
        cookies = cookies_from_json(raw)
    except ValueError as exc:
        raise RuntimeError(f"DOUBAO_COOKIES_JSON 解析失败：{exc}") from exc
    if not _has_session(cookies):
        raise RuntimeError("DOUBAO_COOKIES_JSON 里没有 sessionid 类登录 Cookie")
    return Credential(cookies, mode="env")


def _load_file() -> Credential | None:
    if not config.COOKIE_FILE.exists():
        return None
    try:
        cookies = cookies_from_json(config.COOKIE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"data/cookies.json 读取失败：{exc}") from exc
    if not _has_session(cookies):
        raise RuntimeError("data/cookies.json 里没有 sessionid 类登录 Cookie")
    return Credential(cookies, mode="file")


def load_credential() -> Credential:
    """按优先级找凭据：环境变量 → data/cookies.json。"""
    credential = _load_env()
    if credential:
        return credential
    credential = _load_file()
    if credential:
        return credential
    raise RuntimeError("没有找到登录凭据：设置 DOUBAO_COOKIES_JSON 或 data/cookies.json")


def session_days_left(cookies: list[dict]) -> float | None:
    primary, fallback = [], []
    now = time.time()
    for cookie in cookies:
        name = cookie.get("name")
        if name not in config.SESSION_COOKIE_NAMES:
            continue
        expires = _as_expires(cookie.get("expires"))
        if expires <= 0:
            continue
        days = (expires - now) / 86400
        if days <= 0:
            continue
        if name in ("sessionid", "sessionid_ss"):
            primary.append(days)
        else:
            fallback.append(days)
    pool = primary or fallback
    return round(min(pool), 1) if pool else None
