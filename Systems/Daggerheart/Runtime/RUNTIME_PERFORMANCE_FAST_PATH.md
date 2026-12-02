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
5. 每个玩家声明的行动默认只发起一次 Python 工具调用；其中可在同一次 Python 调用内顺序执行多个 process_request 阶段，并把每阶段返回的 state 与 runtime_snapshot 传给下一阶段。
6. 需要玩家确认的预付成本、Armor Slot、Death Move 等真实选择处才暂停；其余自动后续（例如成功攻击后的伤害骰与目标伤害应用）在同一次 Python 调用内完成。攻击失败不掷普通伤害。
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
