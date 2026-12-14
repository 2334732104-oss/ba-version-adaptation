# Version Adaptation Notes — IL2CPP 游戏版本跟进方法论

> **目的**：说明「一个已打过本地改动的 IL2CPP 客户端，如何跟进到新版本」这条路径是**走得通**的，
> 并把可复用的方法、流程、验证手段，以及**不依赖外部商店平台的商城改造思路**沉淀下来。
>
> **本仓库不含任何游戏资源、密钥、二进制补丁签名或偏移值。** 它只讲方法。

## ⚠️ Alpha 声明（请先读这一段）

- 本仓库处于 **alpha** 阶段，内容来自实验性探索，**不保证可运行、不保证适用于你的版本/环境**；
- 文中描述的做法**可能**导致数据损坏、客户端无法启动、账号数据异常等后果；
- **一切操作风险由使用者自行承担**。请务必先备份，并准备好回滚手段。

## 结论先行

在一版具体版本上，我们完整走通了下面这条链，并验证了同一套流程可以复用到后续版本：

1. **定位**：用"方法自身的初始化守卫 + 稳定的指令特征"定位目标方法，而不是硬编码绝对地址；
2. **验证**：先静态确认特征唯一，再运行时用日志确认命中的是预期方法；
3. **改动**：最小改动（分支跳转、常量、返回值）；**能改数据就不改代码**；
4. **兜底**：每次改动自动备份 + 可一键回滚；
5. **回归**：以"对照实验 + 日志零新增异常"作为验收标准，而不是"看起来能跑"。

这套流程与版本号无关，因此**版本更新后只需重新采集特征**，不需要重写工具链。

## 目录

| 文档 | 内容 |
|---|---|
| [docs/01-workflow.md](docs/01-workflow.md) | 五步法总览与验收标准 |
| [docs/02-locate-methods.md](docs/02-locate-methods.md) | 稳定定位方法（守卫常量、指令特征、唯一性检查） |
| [docs/03-data-tables.md](docs/03-data-tables.md) | 数据表/表结构变化的兼容做法 |
| [docs/04-safety-net.md](docs/04-safety-net.md) | 备份、回滚、对照实验 |
| [docs/05-pitfalls.md](docs/05-pitfalls.md) | 实际踩过的坑与排查顺序 |
| [docs/06-upgrade-path-193-to-196.md](docs/06-upgrade-path-193-to-196.md) | 一次真实升级路径的抽象记录（含各阶段检查清单） |
| [docs/07-cash-shop-desteam.md](docs/07-cash-shop-desteam.md) | 商城"去平台化"改造：实现思路、效果与限制 |
| [docs/08-faq.md](docs/08-faq.md) | 常见问题：症状 → 判断依据 → 处理 |
| [docs/09-field-contract-debugging.md](docs/09-field-contract-debugging.md) | 客户端/服务端字段契约排查：数据发了但 UI 为空 |
| [docs/10-startup-preflight.md](docs/10-startup-preflight.md) | 启动顺序与前置检查：服务端 → Steam/mitm → 客户端 |
| [docs/11-practice-log-2026-12-13.md](docs/11-practice-log-2026-12-13.md) | 2026-12-13 实战记录：成果、坑、限制 |
| [docs/12-sanitized-patches.md](docs/12-sanitized-patches.md) | 补丁脱敏规范与可公开模板 |
| [docs/13-announcement-webview-and-loading.md](docs/13-announcement-webview-and-loading.md) | 公告 WebView 自动关闭与启动加载时间线 |
| [docs/14-memory-lobby-implementation.md](docs/14-memory-lobby-implementation.md) | 记忆大厅 Live2D：服务端到客户端的完整实现路径 |
| [docs/15-shop-billing-orderlist.md](docs/15-shop-billing-orderlist.md) | 商城点击卡住：Billing 历史订单交换修复 |
| [docs/16-shop-failfast-error-path.md](docs/16-shop-failfast-error-path.md) | 商城快速失败：服务端错误路径与客户端边界 |
| [docs/17-daily-reset-random-systems.md](docs/17-daily-reset-random-systems.md) | 每日刷新与随机系统审计 |
| [docs/18-midnight-reset-and-session-keepalive.md](docs/18-midnight-reset-and-session-keepalive.md) | 本地化：00:00 日常刷新与 AES 会话保活 |

## 代码骨架

`tools/skeleton/` 下是**通用**骨架，不含任何项目专属特征值：

- `pe_tools.py` — PE 段表解析、RVA↔文件偏移换算、`.pdata` 函数边界查找
- `sigscan.py` — 带通配符的特征扫描与唯一性统计
- `patch.py` — 带备份与清单的补丁应用/回滚（apply / verify / revert）
- `redact_manifest.py` — 把私有补丁清单脱敏成可公开版本
- `patch_manifest.example.json` — 已脱敏的清单模板

参考实现放在 `reference/server-side/`，只保留字段契约/启动顺序这类**不含偏移和密钥**的代码形状。

## 使用限制

1. **仅限本地、个人合法持有副本**的兼容性研究、调试与学习；
2. **禁止**用于商业用途、分发、公开服务器、任何线上环境；
3. **禁止**将本方法论与任何游戏资源、密钥一起传播；
4. 不得用于绕过付费、破坏他人服务或任何违法用途；
5. 若你所在地区法律不允许此类修改，请**立即停止使用**。

## 免责声明

本仓库内容按"现状"提供，作者**不作任何明示或默示担保**，包括但不限于适销性、特定用途适用性与非侵权担保。
在任何情况下，作者均**不对**因使用或无法使用本仓库内容而产生的任何直接、间接、偶然、特殊或后果性损害承担责任，包括但不限于数据丢失、设备损坏、账号封禁、服务中断或利润损失。

本仓库不包含、也不提供任何游戏本体文件、数据表、密钥或规避版权保护的内容；文中提及的第三方项目与工具仅作为背景参考，其行为与责任由各自作者承担。

## 告知义务

使用本仓库内容即表示你已知悉并同意：

1. **你已备份**所有可能被修改的文件，并确认可以恢复；
2. **你理解**这些改动可能与官方行为不一致（价格、限购、发放节奏、界面显示等）；
3. **你知晓**改动可能被客户端/服务端的完整性机制检测到，并承担由此产生的后果；
4. **你自行确认**所在地区的法律法规，并对自己的行为负责；
5. 若你发现本仓库内容无意中涉及第三方权利，请**停止使用并联系删除**，而不是继续传播。

## 公开仓库边界

- 不放游戏资源、客户端二进制、数据库、存档；
- 不放绝对偏移、精确特征字节、原始/补丁后字节；
- 不放 token、密钥、证书、账号或可复现的完整部署包；
- 补丁只以**行为描述 + 脱敏模板**的形式出现。

## License

MIT（见 [LICENSE](LICENSE)）
