# 补丁脱敏规范：能公开什么，不能公开什么

> 公开补丁的**思路**是有价值的；公开**可直接复用的偏移和字节**会把风险一起放大。
> 本项目采用「行为描述 + 脱敏模板 + 私有清单」的方式。

## 1. 可以公开

- 补丁要解决的**行为问题**；
- 定位方法论（方法入口守卫、特征唯一性、消费方追踪）；
- 改动类型（分支方向、返回值、常量）；
- 验证步骤与回滚策略；
- 脱敏后的伪代码 / 模板；
- 服务端 DTO、协议字段等**非二进制**修复。

## 2. 不应公开

| 内容 | 处理 |
|---|---|
| 绝对 VA / RVA / 文件偏移 | 替换为 `<REDACTED>` |
| 精确特征字节 | 替换为 `<REDACTED>` |
| 原始/补丁后字节 | 不写入公开仓库 |
| 账号、UID、token、session | 不写入 |
| 密钥、证书、私钥 | 不写入 |
| 客户端资源、数据库、二进制 | 不写入 |
| 可复现的完整部署包 | 不写入 |

## 3. 推荐清单格式（已脱敏）

```json
{
  "name": "platform-price-failure-does-not-block",
  "target": {
    "class": "<client-class>",
    "method": "<client-method>"
  },
  "locator": {
    "kind": "signature",
    "signature": "<REDACTED>"
  },
  "mutation": {
    "kind": "branch",
    "description": "让价格失败分支继续到后续流程，而不是直接终止"
  },
  "verification": [
    "目标界面可打开",
    "商品状态不再全部不可购买",
    "客户端日志无新增异常"
  ]
}
```

私有清单可以保存完整值，但必须放在：

- 不进入 git 的目录；
- 或加密存储；
- 或至少 `.gitignore` 明确排除。

## 4. 脱敏工具

`tools/skeleton/redact_manifest.py` 可以递归清理清单中的敏感键：

```bash
python tools/skeleton/redact_manifest.py \
  --input private/patch-manifest.json \
  --output public/patch-manifest.redacted.json
```

它会保留 `name`、`description`、`verification` 等可公开字段，把偏移、特征、原始字节、token 等替换成 `<REDACTED>`。

## 5. 服务端补丁示例（可公开）

不是所有补丁都涉及二进制。下面这种字段契约修复可以完整公开：

```csharp
public class MemoryLobbyListResponse : ResponsePacket
{
    public List<MemoryLobbyDB>? MemoryLobbyDBs { get; set; }
    public List<long>? MemoryLobbyIds { get; set; }
}
```

```csharp
var rows = db.GetAccountMemoryLobbies(account.ServerId).ToList();
response.MemoryLobbyDBs = rows;
response.MemoryLobbyIds = rows.Select(x => x.UniqueId).ToList();
```

这类改动的价值在**排查路径和契约思维**，不在某个偏移值。

## 6. 公开前的检查清单

```text
[ ] 没有绝对路径/用户名
[ ] 没有账号 ID/token/session
[ ] 没有密钥/证书/私钥
[ ] 没有精确偏移/特征/原始字节
[ ] 没有游戏资源/数据库/二进制
[ ] 日志片段已截断并脱敏
[ ] 示例中的类名/字段名不包含私有数据
[ ] 说明文字没有鼓励公开服务器/商业化
```