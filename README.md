# doubao-checkin

[![CI](https://github.com/yuw868349-commits/doubao-checkin/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/yuw868349-commits/doubao-checkin/actions/workflows/ci.yml)
[![CodeQL](https://github.com/yuw868349-commits/doubao-checkin/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/yuw868349-commits/doubao-checkin/actions/workflows/codeql.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![HTTP API](https://img.shields.io/badge/transport-HTTP%20API-0ea5e9)](#架构)

豆包「额度天天送」每日签到与活动奖励。**纯 HTTP API 实现，不启动浏览器，不依赖 Playwright，不下载 Chromium。**

> 这是非官方项目。接口全部来自抓包与实测，页面改版、风控升级、灰度开关都可能让它失效。
> 请只在自己的账号上使用，并自行承担账号风险。

## 目录

- [特性](#特性)
- [快速开始](#快速开始)
- [登录凭据](#登录凭据)
- [命令](#命令)
- [GitHub Actions](#github-actions)
- [部署](#部署)
- [架构](#架构)
- [接口](#接口)
- [结果码](#结果码)
- [安全](#安全)
- [开发](#开发)

## 特性

- **每日签到**：先 `landing/report` 上报 click，再调 `landing/checkin`；额度流水出现当天记录即视为已签，避免重复领取。
- **任务面板**：拉取活动任务、完成状态、累计额度、里程碑。
- **自动领奖**：对已完成任务的字符串 `task_id` 逐个调领奖接口；不伪造任务完成状态。
- **幂等**：当天有成功记录就直接跳过；`silent-poll` 在窗口内轮询补签。
- **结构化结果**：`data/last-result.json` 带结果码、明细、会话剩余天数，方便接入监控。
- **零浏览器**：标准库 `urllib` + 客户端信封，适合服务器、容器、NAS 和 GitHub Actions。

## 它不做什么

- 不做多账号。
- 不伪造文档、表格、PPT、定时提醒等任务的完成状态；这些任务需要你先真实使用一次豆包，脚本只负责领奖。
- 不保证接口永久可用；平台改版后需要重新抓包适配。

## 快速开始

需要 Python 3.10+，无浏览器依赖。

```bash
git clone https://github.com/yuw868349-commits/doubao-checkin.git
cd doubao-checkin
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install .

python checkin.py doctor --online
python checkin.py run
```

`doctor --online` 会检查凭据、会话剩余天数，并额外请求一次活动详情；`run` 只签到一次。

## 登录凭据

| 方式 | 适用 | 怎么配 |
| --- | --- | --- |
| Cookie 注入 | Linux、容器、GitHub Actions | `DOUBAO_COOKIES_JSON` 环境变量，或 `data/cookies.json` |
| macOS 客户端 | 装过豆包电脑版并登录 | 自动读钥匙串 + `~/Library/Application Support/Doubao` |
| Windows 客户端 | 装过豆包电脑版并登录 | 自动读 DPAPI + `%LOCALAPPDATA%\Doubao` |

优先级：环境变量 → `data/cookies.json` → 客户端凭据。

`data/cookies.json` 最少一条 `sessionid`：

```json
[{"name": "sessionid", "value": "<你的值>", "domain": ".doubao.com", "path": "/"}]
```

也支持 `{"cookies": [...]}` 和 `{"cookie": "sessionid=...; sid_guard=..."}` 两种形状。详见 [docs/cookies.md](docs/cookies.md)。

Cookie 等同于账号：不要提交、不要外发、不要贴到 issue。`data/` 已在 `.gitignore` 中，文件权限会尽量设成 `600`。

## 命令

| 命令 | 说明 |
| --- | --- |
| `python checkin.py run` | 签到一次 |
| `python checkin.py silent` | 静默签到，当天成功过就跳过 |
| `python checkin.py silent-poll` | 失败时在窗口内轮询补签 |
| `python checkin.py tasks` | 查看任务、状态、累计额度 |
| `python checkin.py claim` | 领取所有已完成任务奖励 |
| `python checkin.py records` | 查看额度流水 |
| `python checkin.py status` | 签到状态 + 任务概览 |
| `python checkin.py doctor [--online]` | 自检，`--online` 额外请求一次活动详情 |

通用参数：`--json`、`--notify-webhook`。`silent-poll` 另有 `--poll-interval`、`--poll-window`。

## GitHub Actions

仓库自带 [`.github/workflows/checkin.yml`](.github/workflows/checkin.yml)，默认每天 **UTC 00:10（北京时间 08:10）** 跑一次，也可以手动 `workflow_dispatch`。

在仓库 `Settings → Secrets and variables → Actions` 里加一个 `DOUBAO_COOKIES_JSON`，值是 Cookie JSON 的压缩版：

```bash
gh secret set DOUBAO_COOKIES_JSON -R <owner>/<repo> < cookies.json
```

没有配置 secret 时，workflow 会写一条 notice 并跳过签到，不会把仓库刷成一片红。配置后才会真正执行。

> GitHub 的定时任务不保证准点，高峰期可能延迟几十分钟。生产使用更推荐下面的 systemd 或自己的 cron。

## 部署

systemd：

```bash
sudo cp deploy/systemd/*.service deploy/systemd/*.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now doubao-checkin.timer
```

Docker：

```bash
docker build -t doubao-checkin .
docker run --rm -e DOUBAO_COOKIES_JSON="$(cat cookies.json)" -v "$PWD/data:/data" doubao-checkin
```

macOS launchd 和 Windows 计划任务模板在 [`deploy/`](deploy)。

## 架构

```text
checkin.py
  └─ cli.py            命令解析、结果输出、退出码、webhook
       └─ campaign.py  活动解析、签到、领奖、额度流水
            └─ api.py  客户端信封、Cookie、重试与错误分类
                 └─ credentials.py  环境变量 / cookies.json / 客户端凭据
```

- 接口路径、信封参数、UA、超时集中在 [`doubao_checkin/config.py`](doubao_checkin/config.py)。
- 结果码的唯一数据源是 [`doubao_checkin/report.py`](doubao_checkin/report.py) 的 `META`。
- 更细的调用链和排障见 [docs/architecture.md](docs/architecture.md) 与 [docs/troubleshooting.md](docs/troubleshooting.md)。

## 接口

所有活动接口必须带客户端信封 query 参数（`aid`、`version_code`、`pc_version`、`web_tab_id` 等，见 `doubao_checkin/config.py`），否则返回 `{"code":1,"message":"invalid param"}`。

| 路径 | 用途 |
| --- | --- |
| `POST /alice/ug/campaign/v3/detail/` | 任务清单、进度、里程碑 |
| `POST /alice/ug/campaign/quota/records/` | 额度流水（判断当天是否已签） |
| `POST /alice/ug/campaign/landing/report` | 上报签到卡点击（checkin 的前置） |
| `POST /alice/ug/campaign/landing/checkin` | 每日签到 |
| `POST /alice/ug/campaign/item/reward/claim/` | 领奖，body `{"task_id": "<字符串 id>"}` |

实测要点：

- `task_id` 只在任务完成后下发；领奖传数字会 400，必须传字符串。
- 签到接口可能对部分账号/时段返回 `710010702 系统错误`。这是平台侧灰度、风控或时段限制，不是签名或参数问题；入口恢复后同一请求会返回 `code=0`。
- 结果码 `SIGNIN_CLOSED` 表示这次被临时拒绝，`silent-poll` 会在窗口内继续重试。

## 结果码

| result | 含义 | 退出码 |
| --- | --- | --- |
| `success` | 签到成功 | 0 |
| `already` | 今天已经签过 | 0 |
| `AUTH_ERROR` | 登录态失效 | 2 |
| `CLIENT_ONLY` | 被判定成网页端（历史结果码） | 3 |
| `NETWORK` | 接口打不开 | 4 |
| `TIMEOUT` | 时间预算或请求超时 | 5 |
| `BROWSER` | 历史结果码，保留兼容 | 6 |
| `NO_CREDENTIAL` | 没有可用凭据 | 7 |
| `unknown` | 状态没认出来 | 8 |
| `ERROR` | 未预期异常 | 9 |
| `FAILED` | 接口明确拒绝 | 10 |
| `SIGNIN_CLOSED` | 平台临时拒绝签到，稍后重试 | 11 |

## 安全

- `data/` 在 `.gitignore`，权限 700；`cookies.json`、`last-result.json`、日志权限 600。
- 结果文件和日志不打印 Cookie。
- 会话一般约 30 天过期，建议每两周检查一次；`doctor` 会显示 `session_days_left`，少于 7 天就重新登录。
- 漏洞上报请看 [SECURITY.md](SECURITY.md)，不要开公开 issue。

## 开发

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pre-commit install
make check
```

`make` 目标：`lint`、`format`、`type`、`test`、`build`、`check`。CI 会跑 Python 3.10 / 3.12 / 3.13，以及 Windows / macOS 冒烟。

## License

MIT
