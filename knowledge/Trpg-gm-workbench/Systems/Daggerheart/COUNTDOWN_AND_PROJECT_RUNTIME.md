# Daggerheart｜Countdown 与长期项目 Runtime

> 规则基准：用户指定的中文版 1.3；当前按中文版 HTML SRD 页面逐项校准。
> 范围：Core Set。此文档是主持运行指南，不替代敌人、环境、NPC 或项目特性文本。
> 中文来源索引：./CHINESE_HTML_SRD_SOURCE_INDEX.md

## 运行摘编

记录每个倒计时的所属效果、类别、起点、当前值和到零结果。标准、动态、时间和卡面定义各取自己的推进条件。项目按实际行动和适用规则推进，保留记录中的事件依据。

## 1. 核心规则

倒计时用于表示某种效果发生前的时间或事件序列。倒计时从起始值开始；每次推进减少 1；到达 0 时触发效果。

**不要把所有 Countdown 当作同一种倒计时。** 中文公开规则目前可确认的类别：
- Standard Countdown：每次 PC Action Roll 推进。
- Dynamic Countdown：按 Action Roll 结果推进。
- Progress Countdown：Dynamic Countdown 的正向目标。
- Consequence Countdown：Dynamic Countdown 的负面后果。
- Long-term Countdown：在休息而非 Action Roll 后推进。
- Loop / Increasing / Decreasing / Linked：卡面或候选资料中可见的高级标签；当前公开中文 HTML SRD 核心机制页未给出完整通用定义，见 DH-I-025。不得仅凭标签推断重置值、上限变化或联动顺序。
- Random starting value：若卡面给出骰值（如 1d8），启动时掷骰并记录实际起始值；这属于起始值生成方式，不是独立倒计时类型。
- NPC / Adversary / Environment 特性可能定义独立触发条件和推进方式；具体文本优先。

**中文版通用定义：** 敌人或环境特性只写“Countdown (n)”时，表示起始值为 n 的标准倒计时；每次 PC 进行 Action Roll 推进。标注为 Progress Countdown / Consequence Countdown 时，则属于 Dynamic Countdown，按结果表推进。特性若另写专属触发器，则该触发器覆盖对应的默认推进方式。

## 2. 推进规则

### Standard Countdown
- 每次 PC 进行 Action Roll 时减少 1。
- 一次 Action Roll 对同一 Standard Countdown 只推进一次。Group Action 由 Leader 进行一次 Action Roll，协助者的 Reaction Roll 不额外推进；Tag Team Roll 虽由双方分别掷骰，但规则明确将其视为一次 Action Roll，因此只推进一次。
- 敌人掷骰、PC Reaction Roll、无掷骰的自动成功行动，不自动推进 Standard Countdown，除非具体文本另有规定。

### Dynamic Countdown

| PC Action Roll 结果 | Progress 减少 | Consequence 减少 |
|---|---:|---:|
| Fear Failure | 0 | 3 |
| Hope Failure | 0 | 2 |
| Fear Success | 1 | 1 |
| Hope Success | 2 | 0 |
| Critical Success | 3 | 0 |

- 按该表一次性推进；推进量最多为 3。
- Progress Countdown / Consequence Countdown 是 Dynamic Countdown 的正向 / 负向版本；它们不是“标准倒计时只看方向”的标签。
- 若结果使 Countdown 到达或低于 0，触发其效果。
- 若一个 Feature 明确要求同一次 Action Roll 推进多条倒计时（例如 Heist / Infiltration），按该 Feature 的说明逐条推进；不要把这种卡面程序泛化成所有 Linked Countdown 的通用规则。
- 当多个效果同时触发且先后顺序未规定时，按控制这些效果的一方决定的顺序结算。

### Loop / Increasing / Decreasing / Linked（待中文版 1.3 通用规则核验）
- 当前公开中文核心机制页明确了 Standard、Dynamic、Progress、Consequence 与 Long-term Countdown，但没有给出 Loop / Increasing / Decreasing / Linked 的完整通用定义。
- 中文卡面会使用这些标签，并明确部分卡面的启动、推进、触发、取消或额外调整；这些卡面文字可以直接执行。
- 对卡面未说明的重置数值、上限变化、循环间隔或联动顺序，不从英文候选数据反向补全。标记 VERSION_UNRESOLVED，见 Rule_Reference/RULE_ISSUES.md 的 DH-I-025。
- 若卡面明确写明触发后重掷、清除、暂停、结束或改变倒计时，按卡面明确文字执行；不要把它们自动推广成同类标签的普遍规则。

### Long-term Countdown
- 在休息而非 Action Roll 后推进。
- Long Rest 结束时，GM 获得 1d4 + PC 数量 Fear，并**可以**推进一个由 GM 选择的 Long-term Countdown。
- 规则表述为 GM 可以推进其选择的一个倒计时，不代表所有 Long-term Countdown 自动推进，也不代表必须推进一个与队伍最相关的倒计时。
- 休整行动“推进长期项目”是另一条独立推进路径，需经 GM 同意；每次使用该行动，可自动减少项目倒计时，或由 GM 决定通过一次 Action Roll 推进。
- 简单项目通常每次行动自动推进；复杂项目通常需要掷骰。倒计时起始值应考虑项目复杂度、工具可用性和故事影响。
- 中断休息的 GM Fear 与 Long-term Countdown 后果仍按 DH-I-019 的 Campaign 桌面裁定处理。

## 3. 项目建立与推进

首次建立长期项目时：
1. 与玩家明确项目目标、可观察的完成状态，以及完成后会改变什么。
2. 判断项目复杂度、所需资源、工具可用性与故事影响。
3. 设立 Progress Countdown；起始值反映项目难度，而不是按预设“标准项目天数”。
4. 标记项目负责人、可协作者、所需条件和潜在阻碍。
5. 在 Long Rest 的“推进长期项目”行动中，按项目规则推进。
6. 到达 0 时兑现项目成果，更新世界状态，并关闭或重置该项目。

项目不是一条只在休息时扣数字的抽象进度条。玩家行动可能带来关键材料、盟友、信息、风险或替代方案；这些变化应反映到项目所需条件和剩余倒计时上，但不能为了奖励巧妙行动而随意跳过已建立的规则门槛。

## 4. Adversary / Environment / NPC 特性倒计时

特性卡面可能写明：
- 启动时机（例如战斗开始、PC 进入区域、特定角色受击）。
- 推进触发器（例如 PC 攻击失败、进入某范围、触发某事件）。
- 倒计时类型（Standard、Loop 等）。
- 到达 0 时的效果、目标选择与伤害/状态结算。

运行时：
1. 进入场景或满足“选择”条件时，建立 Countdown，并记录起始值。
2. 卡面写明专属推进触发器时，以专属触发器为准；卡面未另列推进触发器时，才回退到该 Countdown 类型的通用推进规则。不要把所有特性倒计时都自动替换为标准 Action Roll 推进。
3. 事件触发后先核对 Countdown 是否已经由同一事件推进，避免重复。
4. 到 0 时立即执行特性效果，之后按 Loop / 特性文本决定重置、结束或持续。
5. 触发的 Reaction、伤害、Condition 与 Spotlight 依各自规则结算，不把 Countdown 的推进当成效果本身。

## 5. 中文版敌人 / 环境卡面的特性倒计时样例

这些例子说明：Feature-defined Countdown 的启动、推进与取消条件由具体卡面决定，不能套用 Standard / Dynamic Countdown 的默认触发。

| 卡面 | 倒计时类型 / 启动 | 推进触发 | 结果 / 例外 |
|---|---|---|---|
| 持弓警卫队长 On My Signal | Countdown (5)，警卫队长第一次获得 Spotlight 时启动 | PC 进行攻击掷骰时推进 | 触发后远距离内持弓警卫攻击最近目标；多人命中同一目标时合并伤害 |
| 废弃矿井 Impending Collapse | Countdown (2)，PC 第一次掷出 Fear 结果时启动 | 每次 PC 掷出 Fear 结果推进 | 触发时全队进行敏捷 Reaction Roll；失败承受伤害并被瓦砾束缚 |
| 汹涌河流 Dangerous Crossing | Progress Countdown (4)，开始渡河时启动 | 按队伍推进进展倒计时 | PC 掷出 Fear Failure 时，立即成为 Undertow 的目标；不需要再花费 Fear 发动该 Action |
| 邪教仪式 The Summoning | Countdown (6)，PC 进入场景或仪式开始时启动 | PC 掷出 Fear 结果时推进 | 触发时召唤小型恶魔；仪式主祭提前被击败则倒计时结束且不产生效果 |
| 海滩日 R&R | 无需建立额外倒计时 | 休息时生效 | PC 获得额外一次休整行动；GM 不获得 Fear，Long-term Countdown 不推进 |

运行时应先检查环境/敌人 Feature 的启动条件、专属推进触发器、取消与重掷条件；若卡面没有定义专属推进触发器，再按 Countdown 类型应用通用规则。环境特性可以覆盖通用休息后果；例如 R&R 休息时不结算 GM Fear 和 Long-term Countdown 推进。

更多已核验卡面（包括山地巨魔、火焰泰坦、米特拉、时序执法者、余烬暴君，以及多个环境 Countdown）的完整逐项审计见 [FEATURE_COUNTDOWN_AUDIT.md](./FEATURE_COUNTDOWN_AUDIT.md)。当倒计时与 Spotlight、Reaction、伤害或 HP 标记发生交叉触发时，另查 [FEATURE_CROSS_TRIGGER_AUDIT.md](./FEATURE_CROSS_TRIGGER_AUDIT.md)。

## 6. 最小状态记录

| 字段 | 内容 |
|---|---|
| ID / Name | 唯一标识与名称 |
| Type | Standard / Dynamic / Progress / Consequence / Loop / Long-term / Feature-defined |
| Start / Current | 起始值与当前值 |
| Trigger | 推进触发器，尽量写清来源 |
| Last advanced by | 最近一次推进的事件 ID / Action Roll |
| At zero | 触发效果、目标、伤害或状态 |
| Reset / End | 触发后重置方式或结束条件 |
| Owner | PC 项目、GM、NPC、敌人或环境 |

每次推进记录简短原因即可，不需要建立第二套繁重审计系统。若一次事件可能推进多个倒计时，逐个核对各自触发器。

## 7. 叙事呈现

- Progress Countdown：让玩家感受到接近目标的迹象，例如解码出现规律、盟友准备就绪、仪式结构逐渐稳定。
- Consequence Countdown：逐步呈现危险逼近的信号，推进到 0 时兑现已经建立的威胁。
- Loop Countdown：让重复发生的危险有节奏和变化，不只是机械重复同一伤害。
- Long-term Countdown：在休整、准备、时间跳跃或长期项目中呈现变化，避免每次都只播报数字。
- 计时器是机制，不是玩家必然知道的 UI。除非角色能观察或推断其节奏，不必公开精确剩余点数。

## 8. 资料来源与未决边界

- 核心机制：https://www.daggerheart.cn/SRD/core-mechanics/
- 运作一场游戏：https://www.daggerheart.cn/SRD/running-a-game/
- 中文页面已明确 Standard、Dynamic、Progress、Consequence、Loop、Increasing / Decreasing、Linked 与 Long-term 的基本定义。
- 中断休息时 GM Fear / Long-term Countdown 后果仍未由公开文本明确，见 Rule_Reference/RULE_ISSUES.md 的 DH-I-019。
- 特定敌人、环境、NPC Feature 的触发条件优先于通用倒计时规则。
