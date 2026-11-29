# 安全说明

## 支持范围

| 版本 | 支持 |
| --- | --- |
| 0.4.x | ✅ 当前 |
| 0.3.x 及更早 | ❌ 已停止 |

## 这个仓库不包含凭据

源码、示例、文档里没有任何真实 Cookie。`data/` 在 `.gitignore` 里，CI 只从 GitHub Secrets 读取。

## Cookie 等同于账号

`sessionid` 拿到就能操作你的豆包账号。请不要把 `data/cookies.json`、`data/checkin.log`、`data/last-result.json` 里的敏感字段，或浏览器开发者工具里的 Cookie 截图贴到 issue、PR 或聊天窗口。

如果不小心泄漏：

1. 在豆包客户端和网页退出登录，让旧会话失效；
2. 重新登录，生成新的 Cookie；
3. 如果已经推到 GitHub，删掉对应提交并强制推送，同时检查 Actions 日志；
4. 轮换 `DOUBAO_COOKIES_JSON` secret。

## 设计上的边界

- 只从环境变量或 `data/cookies.json` 读取 Cookie，不读取豆包客户端数据库。
- 日志和结果文件不打印 Cookie / sessionid / token。
- GitHub Actions 只从 `DOUBAO_COOKIES_JSON` secret 读取，不落盘。
- 只操作自己的账号；不支持多账号或凭据共享。
- 不伪造任务完成状态，不绕过平台风控。

## 权限

`data/` 目录和结果、日志会尽量设成 `700` / `600`；`data/cookies.json` 由你手动放置，建议设成 `600`。在 Windows 上这个位不一定生效，建议把整个项目放在只有自己能访问的目录。

## 漏洞上报

优先使用 GitHub 的私密漏洞报告：

<https://github.com/yuw868349-commits/doubao-checkin/security/advisories/new>

也可以发邮件到 `yuw868349@gmail.com`，标题以 `[doubao-checkin]` 开头。请不要开公开 issue，也不要在报告里贴真实 Cookie。
