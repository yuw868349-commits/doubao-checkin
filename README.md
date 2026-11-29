# doubao-checkin

[![CI](https://github.com/yuw868349-commits/doubao-checkin/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/yuw868349-commits/doubao-checkin/actions/workflows/ci.yml)
[![CodeQL](https://github.com/yuw868349-commits/doubao-checkin/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/yuw868349-commits/doubao-checkin/actions/workflows/codeql.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

豆包每日签到与活动奖励，纯 HTTP API。只用 Python 标准库，不启动浏览器，不读取豆包客户端数据库。

> 非官方项目。接口来自抓包与实测，平台改版、风控或灰度都可能让它失效。请只在自己的账号上使用，并自行承担账号风险。

## 边界

- 只支持单账号，不做凭据共享。
- 只领平台已经下发的奖励，不伪造文档、表格、PPT、提醒等任务的完成状态。
- 不绕过风控；`710010702` 这类平台侧拒绝会如实返回，交给 `silent-poll` 重试。
- 不保证接口永久可用，改版后需要重新抓包适配。

## 快速开始

需要 Python 3.10+，无第三方运行时依赖。

```bash
git clone https://github.com/yuw868349-commits/doubao-checkin.git
cd doubao-checkin
python3 -m venv .venv
source .venv/bin/activate
pip install .

python checkin.py doctor --online
python checkin.py run
```

`doctor --online` 会检查凭据、会话剩余天数、数据目录和一次活动详情请求。`run` 会先查额度流水，今天已经签过就直接返回 `already`，不会重复领取。

## 登录凭据

只接受两种来源，按优先级：

| 来源 | 适用 | 配置 |
| --- | --- | --- |
| `DOUBAO_COOKIES_JSON` | 服务器、容器、GitHub Actions | 环境变量 |
| `data/cookies.json` | 本机或挂载目录 | 文件 |

最少需要一个 `sessionid` 类 Cookie。支持三种 JSON 形状：

```json
[{"name": "sessionid", "value": "<你的值>", "domain": ".doubao.com", "path": "/"}]
```

```json
{"cookies": [{"name": "sessionid", "value": "<你的值>", "domain": ".doubao.com"}]}
```

```json
{"cookie": "sessionid=...; sid_guard=..."}
```

浏览器登录豆包后，从开发者工具复制 Cookie 即可。`expires` 可省略；传毫秒时间戳会自动换算。详细说明见 [docs/cookies.md](docs/cookies.md)。

Cookie 等同于账号：不要提交、不要外发、不要贴到 issue。`data/` 已在 `.gitignore`，建议把 `data/cookies.json` 设成 `600`。

## 命令

| 命令 | 说明 |
| --- | --- |
| `python checkin.py run` | 签到一次，已签则返回 `already` |
| `python checkin.py silent` | 静默签到，今天成功过就跳过 |
| `python checkin.py silent-poll` | 网络、超时、未知状态或平台临时拒绝时，在窗口内轮询补签 |
| `python checkin.py tasks` | 查看任务、状态、累计额度 |
| `python checkin.py claim` | 领取所有已完成任务奖励 |
| `python checkin.py records` | 查看额度流水 |
| `python checkin.py status` | 签到状态 + 任务概览 |
| `python checkin.py doctor [--online]` | 自检；`--online` 额外请求一次活动详情 |

所有命令都支持 `--json`；`tasks`、`status`、`records`、`claim` 的 JSON 直接输出结构化数据，适合监控和脚本消费。签到命令还支持 `--notify-webhook`，默认读 `DOUBAO_NOTIFY_WEBHOOK`，只在需要关注的结果上 POST。

通用环境变量：

| 变量 | 默认 | 用途 |
| --- | --- | --- |
| `DOUBAO_DATA_DIR` | `./data` | 结果、日志、Cookie 文件目录 |
| `DOUBAO_TIMEOUT` | `20` | 单次请求超时（秒） |
| `DOUBAO_RETRIES` | `2` | 网络重试次数 |
| `DOUBAO_POLL_INTERVAL` | `600` | `silent-poll` 间隔（秒） |
| `DOUBAO_POLL_WINDOW` | `21600` | `silent-poll` 总窗口（秒） |

## 部署

systemd：

```bash
sudo cp deploy/systemd/doubao-checkin.service deploy/systemd/doubao-checkin.timer /etc/systemd/system/
# 按实际用户、目录和虚拟环境路径修改 service
sudo install -d -m 700 /var/lib/doubao-checkin
sudo install -m 600 cookies.json /var/lib/doubao-checkin/cookies.json
sudo systemctl daemon-reload
sudo systemctl enable --now doubao-checkin.timer
```

`/etc/doubao-checkin.env` 是可选的，可放 `DOUBAO_NOTIFY_WEBHOOK` 等非敏感变量。

Docker：

```bash
docker build -t doubao-checkin .
docker run --rm --user "$(id -u):$(id -g)" \
  -e DOUBAO_COOKIES_JSON="$(cat cookies.json)" \
  -v "$PWD/data:/data" doubao-checkin
```

## GitHub Actions

[`.github/workflows/checkin.yml`](.github/workflows/checkin.yml) 默认每天 **UTC 00:10（北京时间 08:10）** 运行，也支持手动 `workflow_dispatch`。

在 `Settings → Secrets and variables → Actions` 添加 `DOUBAO_COOKIES_JSON`：

```bash
gh secret set DOUBAO_COOKIES_JSON -R <owner>/<repo> < cookies.json
```

没有配置 secret 时，workflow 写一条 notice 并跳过，不会每天把仓库刷红。GitHub 的定时任务不保证准点，生产环境更推荐 systemd 或自己的 cron。

## 架构

```text
checkin.py
  └─ cli.py            命令解析、JSON/文本输出、退出码、webhook
       └─ campaign.py  活动解析、签到、领奖、额度流水
            └─ api.py  客户端信封、Cookie、重试与超时分类
                 └─ credentials.py  环境变量 / data/cookies.json
```

- 接口路径、信封参数、UA、超时集中在 [`doubao_checkin/config.py`](doubao_checkin/config.py)。
- 结果码的唯一数据源是 [`doubao_checkin/report.py`](doubao_checkin/report.py) 的 `META`。
- 更细的调用链和排障见 [docs/architecture.md](docs/architecture.md) 与 [docs/troubleshooting.md](docs/troubleshooting.md)。

## 接口

所有活动接口必须带客户端信封 query 参数（`aid`、`version_code`、`pc_version`、`web_tab_id` 等），否则返回 `{"code":1,"message":"invalid param"}`。

| 路径 | 用途 |
| --- | --- |
| `POST /alice/ug/campaign/v3/detail/` | 任务清单、进度、里程碑 |
| `POST /alice/ug/campaign/quota/records/` | 额度流水，用来判断当天是否已签 |
| `POST /alice/ug/campaign/landing/report` | 上报签到卡点击，是 `checkin` 的前置 |
| `POST /alice/ug/campaign/landing/checkin` | 每日签到 |
| `POST /alice/ug/campaign/item/reward/claim/` | 领奖，body `{"task_id": "<字符串 id>"}` |

实测要点：

- `task_id` 只在任务完成后下发；领奖传数字会返回 400，必须传字符串。
- 签到接口可能对部分账号或时段返回 `710010702`。这是平台侧灰度、风控或时段限制，不是签名或参数问题。
- `SIGNIN_CLOSED` 表示这次被临时拒绝，`silent-poll` 会在窗口内继续重试。

## 结果码

| result | 含义 | 退出码 |
| --- | --- | --- |
| `success` | 签到成功 | 0 |
| `already` | 今天已经签过 | 0 |
| `AUTH_ERROR` | 登录态失效 | 2 |
| `NETWORK` | 接口打不开，重试后仍失败 | 4 |
| `TIMEOUT` | 请求超时，重试后仍失败 | 5 |
| `NO_CREDENTIAL` | 没有可用凭据 | 7 |
| `unknown` | 接口返回了没见过的状态 | 8 |
| `ERROR` | 未预期异常 | 9 |
| `FAILED` | 接口明确拒绝签到 | 10 |
| `SIGNIN_CLOSED` | 平台临时拒绝签到，稍后重试 | 11 |

## 安全

- `data/` 在 `.gitignore`，目录权限 700；`last-result.json` 和日志权限 600，`cookies.json` 建议 600。
- 结果文件和日志不打印 Cookie。
- 会话一般约 30 天过期；`doctor` 会显示 `session_days_left`，少于 7 天就重新登录。
- 漏洞上报请看 [SECURITY.md](SECURITY.md)，不要开公开 issue。

## 开发

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pre-commit install
make check
```

`make` 目标：`lint`、`format`、`format-check`、`type`、`test`、`coverage`、`build`、`check`。CI 会跑 Python 3.10 / 3.11 / 3.12 / 3.13，以及 Windows 冒烟。

## License

MIT
