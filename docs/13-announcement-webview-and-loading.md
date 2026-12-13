# 公告 WebView 关闭与启动加载时间线

> 单机私服不需要公告。本文记录如何把公告 WebView 变成「自动关闭」，以及一次真实启动的各阶段耗时。
> 不含任何密钥、偏移、补丁字节或游戏资源。

## 一、先定位白框是什么

登录后出现的大白框不是游戏主 UI，而是客户端打开的公告 WebView：

```text
GET http://bluearchive.nexon.com:5000/webview/sdk?country=PH
```

它会盖在大厅上方，加载期间会挡住输入。单机环境下没有必要展示公告，因此目标不是「让公告加载更快」，而是「不让它停留」。

## 二、实现方式：同端口自动关闭页

在**主服务端**增加一个 `/webview/sdk` 路由，直接返回一个空白页面，页面加载后通过客户端 WebView bridge 自动关闭：

```csharp
app.MapGet("/webview/sdk", () =>
    Results.Content(autoCloseNoticeHtml, "text/html; charset=utf-8"));
```

页面内做三件事：

1. 尝试 `window.close()`；
2. 尝试 `window.toy.invokeToyUnityMethod(...)` 的常见关闭方法；
3. 在 1.5 秒后重试一次，给 WebView bridge 初始化留时间。

默认关闭公告；需要恢复原公告页时，设置环境变量：

```text
SHITTIM_NOTICE=1
```

这个方案不依赖外部转发，也不额外开代理端口；请求仍然走本机已有的服务端监听。

## 三、踩坑：关闭太早会变成「網路連線失敗」

第一次实现时，页面在 `closeNow()` 里**立即**调用关闭 bridge，结果客户端弹出：

```text
網路連線失敗。請確認網路連線狀態。
```

原因：WebView 还没完成初始化，关闭事件被客户端当成加载失败。

修正：

- 不要在页面脚本一开始就关闭；
- 至少等 1.5 秒，或等 `load` 事件后再调用关闭；
- 保留重试，避免 bridge 晚就绪。

这是本次最重要的经验：**自动关闭不是越早越好，要等 bridge 可用。**

## 四、启动加载时间线（实测）

客户端进程启动到标题页：

| 时间 | 阶段 |
|---|---|
| 0.0s | 客户端进程启动 |
| 0.6s | Unity 引擎初始化 |
| 2.7s | Steam/平台 SDK 初始化 |
| 2.7–4.8s | `store.steampowered.com` 外部请求超时，约 2.07s |
| 4.8s | 拉取服务端 `server_config` |
| 8.4s | `Queuing_GetAuthTicket` |
| 12.5s | IAS 登录链路完成 |
| 约 13s | 到达 `TAP TO START` 标题页 |

这一步之后会**等待玩家点击**，不是卡死。

点击开始后：

| 相对时间 | 阶段 |
|---|---|
| 0.35s | `Queuing_ProcessWaitingQueue` |
| 0.57s | `Account_CheckNexon` |
| 0.77s | `Account_Auth` / `ProofToken_RequestQuestion` |
| 1.19s | `Account_LoginSync` / `Academy_GetInfo` |
| 约 5–6s | 客户端请求公告 WebView `/webview/sdk` |
| +1.5s | 公告页自动关闭 |
| 约 10s | 大厅活动/任务入口的资源层完成，底部 `Now Loading...` 消失 |

## 五、底部 `Now Loading...` 是什么

它不是公告，而是活动/任务入口的资源加载指示层。它会在登录后继续存在几秒，加载完成后才消失。

判断方法：

- 公告 WebView：大块白色卡片，常带转圈，会盖住大厅中央；
- 活动资源层：只占右下角一小块 `Now Loading...`，不一定会挡住所有输入；
- 服务端日志在两者期间都正常返回 200。

## 六、结论

- 公告可以在单机环境默认关闭；
- 关闭方式应当是「同端口自动关闭页」，不是外部转发；
- 关闭 bridge 必须延迟调用，立即关闭会触发网络失败提示；
- 启动到标题约 13 秒，其中约 2 秒是 Steam 外部超时；
- 点击开始后约 1.2 秒完成登录同步，公告约 5–6 秒后请求并自动关闭，活动资源层最多再花几秒。

## 七、后续可优化项

1. 跳过 `GetAppDetails` 的 2 秒外部超时；
2. 让活动/任务入口的资源预载更早开始；
3. 若客户端支持「无公告」配置，优先用配置而不是 WebView 自动关闭页；
4. 所有客户端二进制改动仍然坚持：先备份、最小改动、可回滚、脱敏后再公开。