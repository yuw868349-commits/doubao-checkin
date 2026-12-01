# 排障

先跑自检：

```bash
python checkin.py doctor --online
```

它会输出凭据来源、Cookie 数量、会话剩余天数、数据目录是否可写，以及一次活动详情请求的结果。大多数问题看这一段就能定位。

## 常见结果

### `AUTH_ERROR` / `NO_CREDENTIAL`

登录态过期，或者没有找到凭据。

- 重新从浏览器导出 Cookie，覆盖 `data/cookies.json`，或更新 `DOUBAO_COOKIES_JSON`。
- 不要反复重试，先换凭据。
- `doctor --json` 的 `credential_mode` 会显示当前用的是 `env` 还是 `file`。

### `SIGNIN_CLOSED`（`710010702`）

平台侧签到入口不可用。接口路径、信封参数和登录态本身没坏，常见于灰度、风控或时段限制。

- `run` 会先按线上前端载荷（只带 `scene`）发一次，被拒再退到旧载荷，最后复核详情与流水；真没签上才会返回这个码。
- `detail` 里的 `daily_checkin` 是权威口径：`checked_in_today`、`last_checkin_date`、`total_days`。结果里的括号摘要就是从这来的。
- 如果连续多天都是这个码，先看 `status`：`total_days` 连续几天不再增长，说明签到确实没成功，把结果里的 `trace=` 和 `doctor --json` 一起发给平台反馈。
- `silent-poll` 会在窗口内继续重试；入口恢复后同一请求会返回 `code=0`。

### `NETWORK` / `TIMEOUT`

请求没打通或超时。

- 检查 DNS、代理、防火墙；`https://www.doubao.com` 必须可达。
- 云主机如果走本地劫持代理，注意 Python 的 CA 配置；纯 HTTP 客户端不受 Chromium 证书库影响。
- `silent-poll --poll-window 3600` 可以在一个小时内补签。

### `FAILED` / `unknown` / `ERROR`

接口返回了非预期结构或明确拒绝。

- 看 `data/last-result.json` 的 `detail`，不要只看 `report`。
- 确认 `pyproject.toml` 版本和 `doubao_checkin/config.py` 的信封参数没有过期。
- 开 issue 时贴 `doctor --json` 和 `last-result.json`，**不要贴 Cookie**。

## GitHub Actions 一直不跑

- 检查仓库 `Settings → Secrets and variables → Actions` 是否有 `DOUBAO_COOKIES_JSON`。
- 没有 secret 时 workflow 会写 notice 并跳过，这是预期行为，不会失败。
- 手动触发：`Actions → 每日签到 → Run workflow`。
- 定时是 UTC `10 0 * * *`，北京时间 08:10；GitHub 高峰期可能延迟。

## 会话还剩几天

`doctor` 输出里的 `session_days_left` 是估算值。少于 7 天就重新登录，别等到断签。

## 收集诊断信息

安全的最小集合：

```bash
python checkin.py doctor --json > doctor.json
cat data/last-result.json > result.json
```

把这两个文件发出来即可。**不要**发 `data/cookies.json`、`data/checkin.log` 或浏览器开发者工具里的 Cookie 截图。
