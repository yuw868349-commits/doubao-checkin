# 取 Cookie

脚本只需要豆包网页的登录态。不启动浏览器，Cookie 直接交给 HTTP 客户端。

## 从浏览器复制

在浏览器登录豆包，打开开发者工具：

1. `Application` → `Cookies` → `https://www.doubao.com`；
2. 找到 `sessionid`（或 `sessionid_ss`、`sid_tt`、`sid_guard`）；
3. 复制完整 Cookie 串，或把几条 Cookie 导出成 JSON。

最少需要一个 `sessionid` 类 Cookie。`expires` 可以省略；传 0 或负数当会话 Cookie，传毫秒时间戳会自动换算成秒。

## 注入方式

按优先级：

1. 环境变量 `DOUBAO_COOKIES_JSON`；
2. 文件 `data/cookies.json`。

支持三种形状：

```json
[
  {"name": "sessionid", "value": "...", "domain": ".doubao.com", "path": "/"}
]
```

```json
{"cookies": [{"name": "sessionid", "value": "...", "domain": ".doubao.com"}]}
```

```json
{"cookie": "sessionid=...; sid_guard=..."}
```

## GitHub Actions

在仓库 `Settings → Secrets and variables → Actions` 添加 `DOUBAO_COOKIES_JSON`，值是上面任意一种 JSON 的压缩版。workflow 只把它注进环境变量，不落盘。

```bash
gh secret set DOUBAO_COOKIES_JSON -R <owner>/<repo> < cookies.json
```

没有配置 secret 时，workflow 会跳过并写 notice，不会失败刷红。定时是 UTC `10 0 * * *`，对应北京时间 08:10。

## 失效了怎么办

- `AUTH_ERROR`：Cookie 过期，重新登录后覆盖 `data/cookies.json`，或更新 secret。
- `NO_CREDENTIAL`：没有找到环境变量或文件，先跑 `doctor`。
- `SIGNIN_CLOSED`（`710010702`）：平台临时拒绝，可能是灰度、风控或时段限制；接口和登录态本身没坏，`silent-poll` 会在窗口内继续重试。
- `NETWORK` / `TIMEOUT`：接口打不开或超时，先查网络和代理。

会话一般能撑 30 天左右。`doctor` 会显示 `session_days_left`，少于 7 天就重新登录。

## 安全

`data/` 整个目录都在 `.gitignore` 里。不要把 `cookies.json` 或日志发到 issue 或群里。Cookie 等同于账号，泄漏了请立刻退出登录。
