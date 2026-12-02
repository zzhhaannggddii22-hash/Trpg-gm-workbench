# Daggerheart Runtime｜单人跑团快速路径

> 目标：让主持人在玩家行动到来时已经掌握本场资料；普通行动直接推进，检定只调用本地 Python Runtime 一次。
> 适用：Core Set / 中文版 1.3；Hope & Fear 扩展默认关闭。
> 核心原则：Preflight 做准备，游戏中做判断；不重复查找已准备的数据，不把每个行动变成工程流程。

## 1. Preflight：一次性把本场资料准备到位

新对话/新 Session 恢复时，只做一次：

1. 确认 Campaign、规则版本、角色绑定和当前运行状态。
2. 读取当前 Session State、最近有效交接/Session Log、当前场景 GM Prep/Runtime Quick Reference。
3. 读取本场会用到的重要 NPC 私有档案与 Quick Encounter。
4. 读取常用规则速查索引；只补读本场确定会触发的规则或卡牌。
5. 需要本地 Python Runtime 时，在当前内核装载完整模块一次；不做源码 SHA、字节长度核验、healthcheck 或测试。
6. 将场景、NPC、敌人数据、规则速查和当前状态保持在活动对话上下文中，直到出现新对话、内核重置、来源变化或相关冲突。

### 遭遇数据预载（强制）

Preflight 必须把本场可能使用的敌人数据装入当前上下文，至少包括：
- 位阶/类型、难度、阈值、HP、Stress；
- 攻击修正、攻击方式、范围、伤害骰/伤害值与伤害类型；
- 经历、完整特性、触发条件、资源成本与行动时机；
- 动机、目标优先级、战术、撤退条件和环境限制。

数据已经写在 Quick Encounter/GM Prep 中时，直接使用已读取内容。不得在玩家声明攻击或敌人行动后才回 GitHub 查敌人卡、重新搜索规则或重新读取遭遇文件。若预载资料确实缺字段，只定向补读缺失的那一项，并在本场上下文中复用。

## 2. Live Action：游戏中直接使用已准备上下文

1. 区分提问、意图和明确承诺行动。
2. 先使用当前场景快照、已预载敌人/NPC 数据和规则速查；普通行动不重新读取 GM Prep、人物卡、Runtime 协议或规则书。
3. 无风险或结果确定的行动直接叙事，不为展示机制强行掷骰。
4. 只有规则确实要求检定时，才一次性确定 Trait、Difficulty、目标、Experience、Help、修正、Range、成本和可见风险。
5. 每个玩家声明的行动默认只发起一次 Python 工具调用；优先使用复合 operation（PC 攻击用 resolve_pc_attack，敌人攻击用 resolve_adversary_attack），避免把自动阶段拆成多轮请求。
6. 需要玩家确认的预付成本、Armor Slot、Death Move 等真实选择处才暂停；其余自动后续在同一次 Python 调用内完成。攻击失败不掷普通伤害。
7. 敌人行动直接按已预载 Stat Block 和当前虚构位置裁定；不把敌人当成战棋棋子，也不临时编造额外特性。

## 3. 状态与存档：当前对话维护，检查点保存

- 活动对话内维护唯一的当前运行快照；每次 Runtime 成功后，立即用返回状态更新该快照。
- 不为每个行动重新读取 GitHub HEAD、campaign.json、人物卡或 Session State。
- 没有状态变化的叙事行动不调用 Runtime。
- 普通骰子检定及其自动伤害阶段不提交 GitHub，不等待远程写入后才呈现结果。
- 在 Session 结束、用户明确要求保存、对话交接/切换，或重大状态变化需要长期保留时，将最新 campaign state、runtime_snapshot 与 Session State / Log 保存为检查点。
- 新环境重置但对话未切换时，使用当前对话最近一次成功 Runtime 返回值恢复；新对话则从最近检查点和交接记录恢复。
- 若 Python 返回失败，不修改活动快照、不编造结果、不盲目重掷；只恢复受影响的机制。

## 4. 绝不进入实时行动的工作

- GitHub Actions Runtime、旧 Actions Bridge、Vercel Bridge、远程 Host、workflow polling；
- 全仓库扫描、整本规则书重读、全套测试或工程验收；
- 每个行动前重新 Bootstrap、重新导入 Python、重新核验源码 SHA/字节长度；
- 重读已经预载的敌人、NPC、场景和人物卡资料；
- 对每个普通行动重复检查全部协议；
- 为普通 GM Move 建立额外 Fear Ledger；
- 重算 Runtime 已返回的骰子和资源差分。

## 5. 性能判断

优先减少模型与工具往返、重复文件读取和重复规则核验。不要把骰子计算微优化当成主要提速手段，也不报告未经实际端到端测量的固定耗时。


## 6. 活动 Runtime 常驻与响应精简

- 每个活动 Campaign 使用稳定的 `runtime_session_id`；首次请求传完整 state，后续请求复用 Python 环境内的活动 Runtime 实例。
- 普通行动默认使用 compact 响应，不导出完整 state / runtime_snapshot；玩家卡片和事件只返回当前结算所需信息。
- Session 结束、明确保存、交接/切换或重大状态变化时才使用 checkpoint 响应导出完整 state 与 runtime_snapshot。
- Python 内核重置后，使用最近一次检查点恢复；不要把进程内缓存当成跨内核持久存储。
- 旧式不带 Session ID 的 stateless/full 请求仍可兼容，但正式战役不再每轮重建快照。


## 7. 默认快速路径修订（2026-12-03）

本节优先于本文件此前“检定调用本地 Python Runtime 一次”的表述。默认采用 [快速投掷与资源增量记录协议](./QUICK_ROLL_AND_RESOURCE_DELTA_PROTOCOL.md)：

1. 普通检定由玩家提供 Hope/Fear 骰面，或由 GM 直接生成两个 D12；默认不调用 Runtime。
2. 攻击在同一轮完成检定、命中与伤害处理；不拆成多轮工具调用。
3. 动态资源在活动对话的 Quick Resource State 中增量更新，只记本次变化字段及结果，不全量重读人物卡、不全表重算。
4. 不为普通行动读取 GitHub 或写入检查点；只在明确存档点保存。
5. Runtime 仅用于复杂联动、冲突恢复/对账、必须依赖其事务状态机的机制，或用户明确要求。
6. 叙事质量不降级；优化后台工具与状态流程，不压缩场景和人物呈现。

旧有常驻 Runtime、compact/checkpoint、复合操作等技术要求只在进入 Runtime 例外路径时适用。