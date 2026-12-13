# 字段契约：数据明明发了，客户端为什么仍是空的？

> 这类问题最容易被误判成「资源缺失」或「条件没解锁」。实际根因往往只是**客户端与服务端的字段名/类型不一致**。

## 结论先行

JSON 反序列化通常**忽略未知字段**。因此：

- 服务端发了 `MemoryLobbyDBs`；
- 客户端只认 `MemoryLobbyIds`；
- 客户端不会报错，只会让 `MXAccount.MemoryLobbyList` 保持默认空值；
- 最终表现是「数据已经下发，但 UI 判定 0 个条目」。

这不是网络问题，不是缓存问题，也不是资源丢失。它属于**字段契约问题**。

## 本次案例（已脱敏）

客户端 1.96 的响应类型里，真正被消费的字段是：

```csharp
public class MemoryLobbyListResponse : ResponsePacket
{
    public override Protocol Protocol { get; }
    public List<long>? MemoryLobbyIds { get; set; }
}
```

服务端原来只发：

```csharp
public class MemoryLobbyListResponse : ResponsePacket
{
    public override Protocol Protocol { get; }
    public List<MemoryLobbyDB>? MemoryLobbyDBs { get; set; }
}
```

字段名不同。客户端反序列化后，`MemoryLobbyIds` 仍为 `null`。

## 最小修法

保留旧字段以兼容内部逻辑，同时补上客户端真正消费的字段：

```csharp
public class MemoryLobbyListResponse : ResponsePacket
{
    public override Protocol Protocol { get; }
    public List<MemoryLobbyDB>? MemoryLobbyDBs { get; set; }

    // 客户端契约字段：只认这个。
    public List<long>? MemoryLobbyIds { get; set; }
}
```

并且在**所有会构造该响应的入口**都填值，而不只是修一个 handler：

```csharp
var rows = db.GetAccountMemoryLobbies(account.ServerId).ToList();
response.MemoryLobbyDBs = rows;
response.MemoryLobbyIds = rows.Select(x => x.UniqueId).ToList();
```

> 关键点：登录同步、列表请求、管理端导出等入口可能各自构造同一 DTO。只修一处，另一条路径仍会是空。

## 通用排查流程

### 第 1 步：先证明服务端确实发了

- 看服务端 wire log / 抓包 / API 返回；
- 记录实际 JSON 字段名、类型、数组长度；
- 不要只看数据库或代码里的对象。

### 第 2 步：拿到客户端真实 DTO

用 Cpp2IL / Il2CppDumper 导出客户端程序集，找响应类：

```text
客户端响应类 -> 属性名 -> 属性类型 -> 谁在运行时读取它
```

只看类名不够，**要看消费方**。一个响应里可能有多个相似字段，真正驱动 UI 的往往只有一个。

### 第 3 步：逐字段比对

| 检查项 | 例子 |
|---|---|
| 字段名完全一致 | `MemoryLobbyIds` vs `MemoryLobbyDBs` |
| 类型一致 | `List<long>` vs `List<对象>` |
| 可空性/默认值 | null 是否会被 UI 当成 0 |
| 数组元素含义 | id 列表 vs 完整 DB 行 |
| 所有构造入口都填了 | 登录同步 / 列表 / 导出 |

### 第 4 步：修服务端，优先不动客户端

字段契约错误通常**不需要二进制补丁**。先改服务端 DTO 和响应填充，成本最低、可回滚。

### 第 5 步：验证闭环

必须同时满足：

1. 响应 JSON 中出现正确字段；
2. 数组长度与数据库/账号数据一致；
3. 客户端 UI 行为发生变化；
4. 客户端日志没有新增异常；
5. 重启后仍然成立（不是热缓存假象）。

## 为什么日志里有数据仍可能失败

可能原因：

- 响应里是字段 A，客户端消费字段 B；
- 客户端消费的是另一条 payload（登录同步 / 列表请求 / 本地缓存）；
- 字段存在但为 `null`，UI 走了空值分支；
- 数组元素类型不对，反序列化失败后被吞掉；
- 只看服务端日志，没有看客户端实际对象。

## 可复用检查清单

```text
[ ] 复现问题并截图/日志
[ ] 抓服务端实际响应
[ ] 导出客户端 DTO 和消费方 IL
[ ] 比对字段名、类型、数组元素语义
[ ] 搜索该 DTO 的所有构造点
[ ] 修服务端并保留旧字段兼容
[ ] 重启服务端 + 重启客户端
[ ] 验证字段、数量、UI、日志、重启后状态
```

## 本次验证结果

- 修复前：回忆大堂数据在响应里，但客户端列表为空，Live2D 入口不可用；
- 修复后：客户端收到 id 列表，回忆大堂 Live2D 正常显示，右上角出现 `1/2` 切换；
- 全程没有修改客户端 ExcelDB，也没有新增二进制补丁。