# 商城点击卡住：Billing 历史订单交换修复

> 本文记录一次单机私服里「点击商城后没有进入商城」的定位与修复。
> 不包含密钥、偏移、补丁字节或游戏资源。

## 一、症状

点击大厅「商城」后：

- UI 没有进入商城；
- 服务端只收到 `Billing_PurchaseListByNexon`；
- 没有收到预期的 `Shop_List`；
- 客户端看起来像卡在输入/加载层。

服务端响应本身很快（毫秒级），所以不是服务端处理慢。

## 二、抓到的请求时间线

一次复现中，点击后服务端只新增了：

```text
POST /api/gateway "Billing_PurchaseListByNexon"(29005) -> 200
```

随后没有 `Shop_List`。

`Billing_PurchaseListByNexon` 响应里有两个关键列表：

- `CountList`：39 条购买计数，用于限购/阶梯礼包判断；
- `OrderList`：39 条历史订单，全部 `StatusCode = End`。

也就是说，打开商城的路径被一段「历史订单同步」拦住了：客户端拿到一堆已完成的历史订单后，没有继续发 `Shop_List`。

## 三、修复

服务端只保留 `CountList`，把 `OrderList` 改为空：

```csharp
response.OrderList = [];
```

原因：

- 单机私服没有真实待处理订单；
- 历史已完成订单不是「待处理购买」；
- `CountList` 仍然需要，客户端用它判断某商品买过几次、是否触发限购/阶梯礼包。

修复后重新构建服务端并重启客户端，商城点击可以立即加载。

## 四、验证方式

1. 点击商城；
2. 观察服务端是否新增 `Billing_PurchaseListByNexon`；
3. 确认响应中的 `OrderList` 为空；
4. 确认商城 UI 立即打开；
5. 确认客户端没有新增网络异常。

本次实测结果：

- 修复前：只有 Billing 请求，商城不打开；
- 修复后：商城立即加载；
- `CountList` 保留，限购判断不受影响；
- 客户端日志没有新增相关异常。

## 五、注意

- 不要为了「清空购买记录」而删除 `CountList`；它是限购和阶梯礼包逻辑需要的。
- 只清 `OrderList`，因为它表达的是待处理订单，而离线环境没有待处理订单。
- 如果未来接入真实支付后端，再按实际订单状态回填 `OrderList`。
- 服务端响应时间不是本次问题；瓶颈在客户端打开商城前的购买历史交换。

## 六、结论

商城卡住的根因不是资源加载，也不是输入层，而是：

```text
Billing_PurchaseListByNexon 回传了历史 OrderList
-> 客户端停在历史订单处理
-> 没有继续发 Shop_List
```

把历史 `OrderList` 清空、保留 `CountList` 后，商城打开流程恢复正常。