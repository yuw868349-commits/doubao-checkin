# 参与贡献

先开 issue 描述问题，再提 PR。这个项目不大，不需要太重的流程。

## 本地开发

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pre-commit install
make check
```

`make check` 会跑 lint、格式检查、mypy、覆盖率测试和打包检查。也可以单独跑：

```bash
make lint
make format
make type
make coverage
make build
```

不需要浏览器，也不需要 Chromium。

## 改代码时注意

- 接口路径和客户端信封参数集中在 `doubao_checkin/config.py`；活动字段解析在 `campaign.py`，豆包改版优先改这两处。
- 凭据读取集中在 `credentials.py`，不要往仓库里加任何真实 Cookie。
- 新增结果码只改 `report.py` 的 `META`，退出码、日志、README 和 workflow 都从它派生。
- 领奖只认服务端下发的字符串 `task_id`；不要伪造任务完成状态。
- 不提交多账号、绕过风控、批量薅羊毛的代码。
- 改 workflow 时跑 `actionlint`，CI 也会检查。
- 文档改动同步检查 `README.md`、`docs/`、`CHANGELOG.md`，不要只改一处。

## 测试

```bash
pytest
pytest --cov=doubao_checkin --cov-report=term-missing --cov-fail-under=75
```

新功能至少覆盖成功路径和一个失败路径；不要为了覆盖率写没有断言价值的测试。

## 提交信息

用中文或英文都行，说清楚改了什么、为什么改。不要一条提交里混进格式化、改文案和修 bug。

## 安全

发现漏洞不要开公开 issue，按 [SECURITY.md](SECURITY.md) 私密上报。PR 里不要带真实 Cookie、日志或账号截图。
