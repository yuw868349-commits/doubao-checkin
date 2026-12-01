# 更新记录

## 0.4.1 - 2026-12-01

按线上前端对齐签到载荷，失败前先复核，不再把「已经签过」误报成失败。

- 签到先发前端实际载荷 `{"scene": campaign_group}`，被拒再退到带 `biz_params` 的旧载荷。
- `710010702` 之后复核活动详情的 `daily_checkin.checked_in_today` 与额度流水，任一命中即记 `already`。
- 结果里补上签到状态摘要（上次签到 / 连续天数 / 累计天数）与网关 `x-tt-logid`（`trace=`），便于报障。
- `code 0` 时把 `idempotent` 也算作成功信号，与前端判据一致。
- `status` 输出增加详情口径的签到状态。

## 0.4.0 - 2026-11-29

纯 API 收口，删掉与服务器签到无关的桌面端逻辑和遗留状态。

- 凭据只保留 `DOUBAO_COOKIES_JSON` 与 `data/cookies.json`；删除 macOS 钥匙串、Windows DPAPI、SQLite Cookie 库读取。
- 移除 `pycryptodome`，运行时零第三方依赖。
- 删除 `CLIENT_ONLY`、`BROWSER` 和 `screenshot` 字段；`TIMEOUT` 成为独立结果码，由 HTTP 超时触发。
- `tasks`、`status`、`records`、`claim` 支持 `--json`；`silent --json` 现在会真正输出 JSON。
- 新增 `DOUBAO_NOTIFY_WEBHOOK`，systemd 不传参数也能用 webhook。
- 删除 `CODE_OF_CONDUCT.md`、`.github/CODEOWNERS`、`requirements.txt` 和 macOS / Windows 部署模板。
- CI 增加 Python 3.11，移除 macOS 冒烟和 pip-audit；Dependabot 并发上限降到 3。

## 0.3.2 - 2026-11-29

- CI 升级到当前 actions 大版本：checkout / setup-python / upload-artifact / CodeQL / dependency-review。
- dev 依赖上限跟随 Dependabot：pytest `<10`、mypy `<3`、twine `<8`。

## 0.3.1 - 2026-11-29

仓库工程化，不改变签到协议。

- 修正 `SIGNIN_CLOSED` 语义：`710010702` 是平台临时灰度/风控，不是永久下线。
- GitHub Actions 签到增加 secret 预检，没有 secret 时跳过而不是失败。
- 新增 CodeQL、依赖审查、Release 工作流，CI 增加覆盖率与并发取消。
- 新增架构/排障文档、Makefile、Issue 与 PR 模板。

## 0.3.0 - 2026-11-28

改成纯 API，删除 Playwright 与浏览器依赖。

- 新增标准库 HTTP 客户端，自动拼客户端信封 query、Cookie、UA 与 `Agw-Js-Conv`。
- 新增活动任务解析、额度流水、签到与领奖；领奖只认服务端下发的字符串 `task_id`。
- 新增 `SIGNIN_CLOSED`（退出码 11）。
- 命令改为 `run` / `silent` / `silent-poll` / `tasks` / `claim` / `records` / `status` / `doctor`。
