# 记忆大厅 Live2D：实现路径与字段契约

> 本文记录「回忆大堂 / Memory Lobby」从数据下发到客户端显示 Live2D 的完整实现路径。
> 不包含密钥、偏移、补丁字节或游戏资源。

## 一、目标与验收

目标：

- 账号拥有对应 Memory Lobby 数据；
- 打开学生详情/回忆大堂入口时，客户端列表能列出已拥有条目；
- 选择条目后能加载对应 Live2D prefab 和 BGM；
- 大厅右上角出现 `1/2` 之类的切换控件；
- 客户端日志无新增异常。

注意：Live2D 是否显示，不只取决于「服务端有没有发数据」，还取决于客户端是否把该条目放进 `MXAccount.MemoryLobbyList`，以及本地是否安装了对应 prefab/资源。

## 二、数据层结构

服务端需要准备两类数据：

1. **静态表**：`MemoryLobbyExcel`
   - `Id`：Memory Lobby 唯一 id；
   - `CharacterId`：对应学生 id；
   - `ProductionStep`：是否已 Release；
   - `Category`：如 `UILobbySpecial`；
   - `PrefabName`：如 `LobbySerina`；
   - `BGMId`：对应 BGM。

2. **账号持有表**：账号的 Memory Lobby 记录/ID 列表。
   - 记录「这个账号拥有哪些 Memory Lobby」；
   - 记录账号当前选中的 `MemoryLobbyUniqueId`（SetMain）。

本次实测环境中，静态表 277 条全部为 `Release`；例如芹奈：

```text
id=26003
ProductionStep=Release
Category=UILobbySpecial
PrefabName=LobbySerina
```

## 三、服务端协议

相关协议：

| 协议 | 作用 |
|---|---|
| `MemoryLobby_List` | 返回账号拥有的 Memory Lobby |
| `MemoryLobby_SetMain` | 设置当前大厅/回忆大堂使用哪一条 |
| `MemoryLobby_UpdateLobbyMode` | 切换是否进入 Memory Lobby 模式 |
| `MemoryLobby_Interact` | 交互心跳；服务端只需确认账号活跃 |

### 关键契约

客户端 1.96 的 `MemoryLobbyListResponse` 真正消费的字段是：

```csharp
public List<long>? MemoryLobbyIds { get; set; }
```

服务端原实现只返回了：

```csharp
public List<MemoryLobbyDB>? MemoryLobbyDBs { get; set; }
```

字段名不同，客户端不会报错，只会让 `MemoryLobbyIds` 保持 `null`，于是 `MXAccount.MemoryLobbyList` 为空，UI 认为「没有回忆大堂」。

### 修复形状

保留旧字段以兼容内部逻辑，同时补上客户端契约字段：

```csharp
public class MemoryLobbyListResponse : ResponsePacket
{
    public List<MemoryLobbyDB>? MemoryLobbyDBs { get; set; }
    public List<long>? MemoryLobbyIds { get; set; }
}
```

填充时覆盖**所有**构造入口，而不只是单独一个 handler：

```csharp
var rows = db.GetAccountMemoryLobbies(account.ServerId).ToList();
response.MemoryLobbyDBs = rows;
response.MemoryLobbyIds = rows.Select(x => x.UniqueId).ToList();
```

本环境实际需要同步修改的入口：

- 登录同步 `Account_LoginSync`；
- `MemoryLobby_List` handler；
- 管理端/AccountData 导出路径。

## 四、客户端消费链

客户端大致按这个顺序消费：

```text
Account_LoginSync
  -> MemoryLobbyListResponse.MemoryLobbyIds
  -> MXAccount.MemoryLobbyList
  -> GetMemoryLobbyListByCharacterId(characterId)
  -> UILobbyCharacterSelectPopup_Slot / 回忆大堂入口
  -> UILobbyService.MemoryLobbySpineLoadInfo(excel, spineIndex)
  -> "UI/UILobbyElement/" + PrefabName
  -> UIMemoryLobbyDirecting / Live2D 播放
```

几个关键点：

1. `MXAccount.GetMemoryLobbyListByCharacterId` 是按 `characterId` 从账号列表里过滤并排序；
2. `UILobbyService.MemoryLobbySpineLoadInfo` 会取 `MemoryLobbyExcel.CharacterId / Id / PrefabName / BGMId`；
3. prefab 路径是 `UI/UILobbyElement/` 加上 prefab 名；
4. BGM 由 `BGMData.GetBGMPlayInfo` 提供；
5. `UIMemoryLobbyDirecting` 负责播放/等待动画，若它卡住，表现可能像输入无响应。

## 五、实现步骤（可复用）

1. 从 `MemoryLobbyExcel` 导出条目，确认 `ProductionStep` 与 `PrefabName`；
2. 检查账号是否真的拥有对应 Memory Lobby 行；
3. 检查服务端响应的字段名是否与客户端 DTO 完全一致；
4. 用 wire log 确认响应中真的出现 `MemoryLobbyIds`；
5. 重启服务端 + 客户端，避免客户端继续消费旧对象；
6. 打开回忆大堂，验证列表、Live2D、BGM、切换控件；
7. 检查客户端日志是否新增异常。

## 六、验证结果

本次实测：

- 修复前：响应里有 Memory Lobby 数据，但客户端列表为空，Live2D 入口不可用；
- 修复后：账号持有 277 条，客户端显示 Live2D，右上角出现 `1/2` 切换；
- 服务端网关响应正常，客户端登录同步没有新增异常；
- 没有修改客户端 ExcelDB，也没有新增二进制补丁。

## 七、已知限制

| 项目 | 说明 |
|---|---|
| 未实装条目 | `CollectionVisible=false` 或 `ProductionStep` 未 Release 的条目不应强塞，客户端可能不显示或异常 |
| prefab/资源缺失 | 服务端只能发数据；本地 catalog/bundle 没有对应 prefab 时仍无法渲染 |
| 客户端 UI 判定 | 某些解锁/显示条件可能在客户端，不只由服务端数据决定 |
| 列表加载时机 | Memory Lobby 列表只在打开相关界面时加载，不像纹章那样登录即全量遍历 |
| 资源层 loading | 活动/公告 WebView 和 Memory Lobby 资源是不同层，不能用同一个 loading 现象判断 |

## 八、结论

记忆大厅的实现关键不是「把 277 条数据塞进账号」这一件事，而是：

1. 服务端把账号持有数据准备好；
2. 响应字段与客户端 DTO 严格对齐；
3. 所有响应入口都填同一个字段；
4. 客户端本地有对应 prefab/BGM 资源；
5. 用重启后的真实登录同步做验证。

字段契约错误会表现为「服务端有数据，客户端完全没有」，这是最容易误判成资源缺失的一类问题。