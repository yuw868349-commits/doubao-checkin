# 架构

这个仓库只做一件事：用已登录的 Cookie，直接请求豆包活动接口，完成签到和领奖。

## 调用链

```text
checkin.py
  └─ doubao_checkin/cli.py
       ├─ 解析命令、JSON / 文本输出、退出码
       ├─ 读 / 写 data/last-result.json
       ├─ 可选 webhook 通知
       └─ doubao_checkin/campaign.py
            ├─ 活动详情与任务解析
            ├─ 额度流水 → 判断今天是否已签
            ├─ landing/report → landing/checkin
            └─ item/reward/claim
                 └─ doubao_checkin/api.py
                      ├─ 客户端信封 query（aid/version_code/pc_version/web_tab_id…）
                      ├─ Cookie、UA、Referer、Agw-Js-Conv
                      ├─ 超时、重试、退避、错误分类
                      └─ doubao_checkin/credentials.py
                           ├─ DOUBAO_COOKIES_JSON
                           └─ data/cookies.json
```

## 模块职责

| 模块 | 职责 | 改版时优先看 |
| --- | --- | --- |
| `config.py` | 站点、活动组、接口路径、信封参数、UA、超时 | 接口路径或 query 参数变了 |
| `api.py` | HTTP 客户端、Cookie 注入、重试、超时与错误分类 | 返回结构或鉴权方式变了 |
| `campaign.py` | 任务字段解析、签到、领奖、额度流水 | 活动 JSON 字段变了 |
| `cli.py` | 命令、参数、JSON / 文本输出、退出码 | 新增命令或输出格式 |
| `report.py` | 结果码、退出码、结果文件、日志 | 新增结果状态 |
| `credentials.py` | 环境变量 / 文件 Cookie | 凭据格式变了 |

## 一次 `run` 发生了什么

1. `load_credential()` 按优先级读 Cookie；找不到返回 `NO_CREDENTIAL`。
2. `CampaignApi.today_signin()` 拉额度流水，找今天的 `daily_signin`。
3. 如果找到：直接返回 `already`，不碰签到接口（幂等）。
4. 如果没找到：先 `landing/report` 上报一次 click，再 `landing/checkin`。
5. `code=0` 且 `checked_in=true` → `success`；`710010702` → `SIGNIN_CLOSED`；
   其他非 0 → `FAILED` / `unknown`。
6. 结果写入 `data/last-result.json`，同时写日志、按需 POST webhook。
7. 进程退出码来自 `report.py` 的 `EXIT_CODES`，方便 systemd / cron / CI 判断。

## 幂等与时间

- 签到周期按 **Asia/Shanghai** 计算，不跟随机器时区。
- “今天已签”的唯一铁证是额度流水里的 `daily_signin` 记录，不是页面文案。
- 同一天重复调用 `run` 不会重复领取；接口本身也是幂等的。
- `silent` 先看 `data/last-result.json`，今天成功过就跳过；`silent-poll` 在窗口内重试可恢复错误。

## 错误分类

| 类型 | 典型结果码 | 是否重试 |
| --- | --- | --- |
| 登录态 | `AUTH_ERROR` / `NO_CREDENTIAL` | 不重试，先换 Cookie |
| 网络 | `NETWORK` / `TIMEOUT` | `silent-poll` 会重试 |
| 平台临时限制 | `SIGNIN_CLOSED`（710010702） | `silent-poll` 会重试 |
| 参数/结构 | `FAILED` / `unknown` | 不盲目重试，先看 `detail` |
| 未预期异常 | `ERROR` | 记录 `detail`，再排查 |

## 输出

- `run` / `silent` / `silent-poll`：默认单行结果，`--json` 输出完整 `CheckinResult`。
- `tasks` / `status`：`--json` 输出活动与任务结构。
- `records`：`--json` 输出额度流水数组。
- `claim`：`--json` 输出 `success`、`failed`、`reasons`。
- `doctor`：`--json` 输出版本、凭据来源、会话天数、数据目录和接口状态。

## 数据文件

`data/` 整体在 `.gitignore` 里：

| 文件 | 内容 | 权限 |
| --- | --- | --- |
| `cookies.json` | 登录态 | 建议 600 |
| `last-result.json` | 最近一次结构化结果 | 600 |
| `checkin.log` | 滚动日志，不打印 Cookie | 600 |

`last-result.json` 的关键字段：`result`、`report`、`detail`、`mode`、`saved_at`、
`session_days_left`、`duration_ms`、`needs_attention`。

## 安全边界

- 仓库不含任何真实 Cookie；示例值都是占位符。
- 日志和结果文件不打印 Cookie / sessionid / token。
- GitHub Actions 只从 `DOUBAO_COOKIES_JSON` secret 读取，不落盘。
- 不读取、不写入豆包客户端数据库。
