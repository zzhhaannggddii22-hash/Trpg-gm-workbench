# 核心规则运行手册（Core Set）

> system_id: `daggerheart`  
> 来源基准：Official Daggerheart SRD 2.0（2026-08-25）；属于辅助参考，尚未逐条校准中文版 1.3  
> 规则范围：Core Set only。Hope & Fear 扩展默认关闭。  
> 状态：SOURCE_IMPORTED / 第一轮运行化；尚未通过完整回归与实际跑团验收。

本手册将基础规则规范为按触发条件调用的步骤，避免每次跑团重新搜索网页或重建机制。它是自写运行摘要，不替代完整官方规则书。角色、卡牌、敌人与环境的具体数值/特性优先查同目录本地 JSON。

## 运行摘编

先确认中文版 1.3 与已启用扩展。普通行动用当前快速路径，按触发分开 Action、Reaction、Attack、Damage 和敌人行动。寻对应条目核对精确门槛、修正、资源、范围、骰面和例外。数值按权威卡面与当前资源。

## 0. 运行原则

**版本警戒：** 本手册当前内容由 SRD 2.0 导入。实际 Campaign 以根目录 VERSION_BINDING.md 指定的中文版 1.3 为准。若行动成本、聚焦时机、敌人行动次数或特性效果存在差异，先标记 DISPUTED / VERSION_UNRESOLVED，不得直接照搬本手册的 SRD 2.0 结论。Spotlight 与 Adversary 的实际主持流程另见 [GM_SPOTLIGHT_ADVERSARY_RUNTIME.md](../GM_SPOTLIGHT_ADVERSARY_RUNTIME.md)。


1. **先虚构情境，后调用机制。** 行动轻而易举，或失败只会拖慢游戏而不会产生有趣变化时，直接成功。只有结果未知、行动困难或承担真实风险时才要求 Action Roll。
2. **每次重要掷骰都改变局势。** 推进信息、危险、资源、关系、位置或时机；不要以“失败但什么也没发生”结束重要行动。
3. **先明确赌注。** 在玩家作出不可逆决定前，说明角色能够理解的主要风险与资源成本。Difficulty 是否公开由 GM 决定，但风险应当可理解。
4. **没有固定先攻与固定行动次数。** Spotlight 随叙事自然流转；不要把游戏改成每人每轮只能做一次行动。
5. **叙事与规则往返。** 描述场景 → 提问和补充 → 行动 → 结算不确定结果 → 描述变化后的场景。
6. **不为规则而制造掷骰。** 普通交谈、观察、移动或没有实际风险的尝试，不应机械化切割成动作掷骰。
7. **状态变化有据可查。** Hope、Fear、HP、Stress、Armor Slots、Countdown、Conditions、休息次数和卡牌装载变化，记录触发来源和结算结果。
8. **不要把 Fear 当作惩罚额度。** Fear 用于推动对手、环境与场景压力；后果必须符合已建立的虚构事实。
9. **隔离系统与扩展。** Daggerheart 当前为 active（ACTIVE_WITH_LIMITS）；不得把其他 TRPG 的检定、资源、先攻或伤害流程导入本系统。默认只加载 Core Set；中文版 1.3 未核实或尚未实现的机制仍按 UNKNOWN / BLOCKED 处理。

## 1. 规则调用目录

| Rule ID | 触发条件 | 主要处理 |
|---|---|---|
| DH-LOOP | 场景开始、局势变化、玩家行动结束 | 核心桌面循环 |
| DH-SPOTLIGHT | 聚焦在 PC、GM、敌人或环境间转移 | 聚焦与行动经济 |
| DH-CREATE | 建立新 PC | 角色创建流程 |
| DH-ACTION | PC 行动有真实不确定性/风险 | Duality Dice 动作掷骰 |
| DH-HOPE-FEAR | 获得、消耗、检查上限 | Hope / Fear 资源 |
| DH-GM-MOVE | 失败、Fear 结果、不可避免后果、Golden Opportunity | GM Move 与后果 |
| DH-REACTION | PC 应对攻击或迫近危险 | 反应掷骰 |
| DH-GROUP | 多名 PC 协作解决同一行动 | Group Action Roll |
| DH-TAG-TEAM | 两名 PC 发起协同高光行动 | Tag Team Roll |
| DH-ADV | 存在优势/劣势来源 | d6 优劣势骰与抵消 |
| DH-SPELLCAST | 卡牌/能力明确要求 Spellcast Roll | 子职业施法属性掷骰 |
| DH-ATTACK | PC 攻击目标 | 攻击掷骰 |
| DH-ENEMY-ATTACK | 敌人攻击 PC | GM d20 攻击与 Evasion |
| DH-DAMAGE | 攻击/效果造成伤害 | 伤害骰、阈值、Armor、HP |
| DH-RANGE | 移动、目标范围、视线影响结算 | 距离、移动与范围效果 |
| DH-CONDITION | 获得/解除状态 | 标准条件与特殊条件 |
| DH-DOMAIN | 获取/使用/调换领域卡 | Loadout / Vault / Recall |
| DH-REST | 队伍休息 | Short / Long Rest、恢复与 Fear |
| DH-COUNTDOWN | 场景有时限、累积风险或进度 | Standard / Dynamic Countdown |
| DH-NPC | 普通 NPC 进入场景 | 动机驱动的轻量 NPC |
| DH-ENEMY-DATA | 选取、运行敌人 | 敌人数据结构与 Fear 特性 |
| DH-ENV-DATA | 场景需要环境机制 | 环境数据结构 |
| DH-ENCOUNTER | 准备战斗遭遇 | Battle Points 预算 |
| DH-GEAR | 装备、背包、消耗品、经济 | 武器/护甲/物品/Gold |
| DH-LEVEL-UP | 达到叙事里程碑 | 等级、Advancement、领域卡 |
| DH-DEATH | PC 标记最后一个 HP | Death Move |

## 2. DH-LOOP｜核心桌面循环

**触发：** 新场景开始、PC 行动改变局势、信息或威胁出现重要变化。

1. GM 描述角色能察觉的地点、角色、危险、行动机会和即时变化。
2. 玩家提问以深入探索场景；对角色可以直接观察或合理知道的内容，GM 直接回答。GM 也可以提出问题，让玩家共同补充世界。
3. 玩家说明意图和具体做法。没有真实风险时直接处理；结果未知或有风险时调用对应规则。
4. 按结果叙述世界反应，更新资源、状态、关系、威胁与位置。
5. 回到新的场景描述，直到场景自然结束或机制明确触发结束。

准备局势、人物动机、危险、时间压力和线索，不预写唯一正确解法。玩家选择应能改变真实局势。

## 3. DH-SPOTLIGHT｜聚焦与行动经济

- Spotlight 代表桌面当前注意力与叙事/机制焦点。
- 没有传统固定先攻顺序，也没有每名角色固定的行动次数。
- 聚焦随场景自然流转；当规则触发时，按机制转移。例如 PC 动作掷骰失败或掷出 Fear，GM 接管聚焦并采取 GM Move。
- GM Turn 完成后，聚焦通常回到 PC 一方。
- GM 可花费 Fear 抢夺聚焦、执行额外 Move，或让更多敌人获得聚焦。
- 可选 Spotlight Tracker：若桌面偏好更传统的行动经济，每名玩家在 Session 或场景开始时获得约 3 枚标记；每次获得行动机会消耗一枚，耗尽者暂不再获得聚焦；全员耗尽后补满。它是可选辅助，不是基础先攻规则。

## 4. DH-CREATE｜Core Set 角色创建

1. **职业与子职业：** 从九个 Core 职业中选择；选择其中一个子职业，取得其 Foundation 卡。登记职业 Class Feature 与 Hope Feature。
2. **Heritage：** 选择一个 Ancestry 与一个 Community，取得对应卡牌。两者合称 Heritage。
3. **Traits：** 六项属性为 Agility、Strength、Finesse、Instinct、Presence、Knowledge。将 +2、+1、+1、+0、+0、−1 任意分配。
4. **基础状态：** 从职业表读取 Evasion 与起始 HP；新角色从 Level 1 开始；所有 PC 有 6 Stress 槽、2 Hope。
5. **初始装备：** 选择 Tier 1 的双手 Primary Weapon，或一把单手 Primary + 一把单手 Secondary；选择一套 Tier 1 Armor。Proficiency 从 1 开始。记录职业指南要求的职业物品、火把、50 英尺绳索、基础补给、一把 Gold，以及 Minor Health Potion 或 Minor Stamina Potion 二选一。若职业需要法术载体，按角色指南取得。
6. **背景：** 回答角色指南的 Background Questions。背景没有独立固定数值效果，但会影响角色表达与 GM 备团；可以调整早先选择以贴合背景。
7. **Experiences：** 创造两个 +2 Experiences。它们是具体技能、经历、身份或习惯的概括，不应过于宽泛，也不能直接授予法术或超常能力。
8. **Domain Cards：** 从职业两个 Domains 中选择两张 1 级卡，可各选一张或都选同一领域。角色可选卡等级不得高于当前 Level。
9. **Connections：** 玩家介绍角色，并通过职业指南中的问题建立 PC 关系；单人游戏可将此步骤转化为 PC 与关键 NPC / 组织的关系锚点，但属于桌面适配，需在 Campaign Binding 记录。

Core Set 角色选项索引见 [CHARACTER_OPTIONS_INDEX.md](./CHARACTER_OPTIONS_INDEX.md)，数值与完整字段查 `Reference_Data/Core_Set/`。

## 5. DH-ACTION｜PC 动作掷骰

**骰子：** 两枚可区分颜色的 d12，分别代表 Hope Die 与 Fear Die。

**步骤：**
1. 识别行动适用 Trait。能力指定时按指定值；否则 GM 根据行动方式判断。存在多个合理属性时，GM 决定或让玩家选择。
2. 确定 Difficulty。能力指定时按能力；否则根据场景压力、危险、时间、阻碍与目标防备程度设定。攻击敌人时遵循 DH-ATTACK。
3. 掷骰前声明 Experiences、额外骰和修正；除非能力明确允许事后使用，不可在看到结果后补报。
4. 掷两枚 Duality Dice，合计并加 Trait、Experience、优势骰等适用修正。
5. 总值与 Difficulty 比较；相等视为成功。再比较 Hope Die 与 Fear Die，确定 Hope / Fear 倾向。
6. 与玩家共同确定后果、叙事变化和状态差分。

| 结果 | 成败 | 资源 | 聚焦/后果 |
|---|---|---|---|
| Success with Hope | 成功 | PC +1 Hope | 玩家侧保有聚焦；展示成功与世界回应 |
| Success with Fear | 成功 | GM +1 Fear | 有代价/复杂状况；GM 接管聚焦并作较轻 Move |
| Failure with Hope | 失败 | PC +1 Hope | 较轻后果/复杂状况；GM 接管聚焦 |
| Failure with Fear | 失败 | GM +1 Fear | 重大危险或机会损失；GM 接管聚焦 |
| Critical Success | 自动成功并有额外收益 | PC +1 Hope、清除 1 Stress | 双骰点数相同；视为 Hope 结果；攻击时额外造成暴击伤害 |

总值决定成功/失败；两枚骰子的相对大小决定 Hope/Fear 倾向。不要把 Hope/Fear 简化为成败骰。

## 6. DH-HOPE-FEAR｜资源

### Hope
- 每名 PC 创建时 2 Hope；上限 6；跨 Session 保留。
- 可用于 Help an Ally、Utilize an Experience、发起 Tag Team Roll、启用 Hope Feature。
- Class Hope Feature 成本为 3 Hope；其他能力按卡面文本。若 Hope Feature 用于当前这次动作掷骰，且该掷骰结果为 Hope，刚获得的 Hope 可以立即用于支付该 Feature 的成本。
- Help an Ally：每名协助者花费 1 Hope，描述协助方式并掷 d6 Advantage Die；多名协助者可分别花费 Hope，但行动者只加所有适用优势骰（包括行动者自身已有的 Advantage Die）中的最高值。
- Utilize an Experience：在相关 Action / Reaction Roll 前花 1 Hope，加入 Experience 修正；可同时应用多个不同 Experience，按成本逐项支付。
- 超过资源上限时不保留超额点数。

### Fear
- **Campaign 起始 Fear：** Campaign 开始时，GM 获得等于 PC 数量的 Fear。已按中文版 HTML SRD《运作一场游戏》核实。
- PC 掷出 Fear 结果、队伍休息或能力明确给予时获得 Fear。
- 上限 12，跨 Session 保留。
- 花费 1 Fear 可：抢夺 Spotlight 并作 GM Move；作额外 GM Move；启用 Adversary Fear Feature；启用 Environment Fear Feature；为敌方掷骰加入适用 Experience。
- 休息 Fear 增量按 DH-REST：Short Rest 获得 1d4；Long Rest 获得 1d4 + PC 数量。

## 7. DH-GM-MOVE｜GM Move

**考虑作 Move 的时机：**
- PC 动作掷骰出现 Fear；
- PC 动作掷骰失败；
- 玩家行为产生不可避免后果；
- 玩家给出立即回应的明显机会（Golden Opportunity）；
- 玩家期待 GM 推进局势。

**结果导向：**
- Critical Success：让玩家描述成功，并给予额外机会/优势。
- Success with Hope：让玩家描述成功，GM 展示世界回应。
- Success with Fear：认可行动成功，同时加入较轻代价、复杂状况或压力；GM 获得 Fear 并接管聚焦。
- Failure with Hope：行动未达意图，但产生较轻代价、复杂状况或压力；PC 仍获得 Hope。
- Failure with Fear：局势明显恶化，带来重大危险、分离、失去重要机会或多名敌人聚焦；GM 获得 Fear。

Soft Move：呈现危险、线索或即将发生的影响，并留出反应窗口。  
Hard Move：后果更直接地兑现，PC 没有机会先中断、改变或预判结果。Hard / Soft 描述回应窗口，不直接决定后果严重度。

GM Move 是推动场景的工具，不是惩罚玩家的任意权力。后果必须来自已建立的威胁、行动方式、局势或明确机制触发。

## 8. DH-REACTION｜反应掷骰

- 用于回应攻击或迫近危险，代表角色避免/承受即将发生的影响。
- PC Reaction Roll 使用动作掷骰的基础结构，但不产生 Hope / Fear、不触发额外 GM Move，其他 PC 不能通过 Help an Ally 协助该反应。
- PC Reaction Roll Critical Success：忽略该次成功时本会承受的影响，例如伤害或标记 Stress；不获得 Hope，也不清除 Stress。
- 不得把普通 Action Roll 的资源结算套给 Reaction Roll。
- 敌方 Reaction Roll 按敌人规则使用单 d20；可依特定规则花 Fear 添加 Experience。敌方 Reaction Roll 自然 20 自动成功，但不附带额外 Critical 收益。

## 9. DH-GROUP / DH-TAG-TEAM｜协作行动

> 已按中文版 HTML SRD 核对；来源与术语定位见 CHINESE_HTML_SRD_SOURCE_INDEX.md。

### Group Action
1. 多名 PC 共同完成一项行动，队伍指定一名 Leader。
2. 其他参与者说明协助方式，各自进行适合情境的 Reaction Roll。
3. Leader 进行正常 Action Roll；每名成功协助者使结果 +1，每名失败者使结果 −1。
4. 协助者 Reaction Roll 不产生 Hope / Fear；Leader 的 Action Roll 正常结算。

### Tag Team Roll
- 每名玩家每场游戏可发起一次；花费 3 Hope，邀请另一名 PC 协同完成高光行动。同一 PC 可以参与其他玩家发起的 Tag Team Roll。
- 两名玩家分别作 Action Roll；结算前选择其中一组结果应用于两名角色的共同动作。
- 被选结果为 Hope 时，所有参与 PC 各获得 1 Hope；为 Fear 时，GM 按参与 PC 人数获得 Fear。
- 若为成功的 Tag Team 攻击，两名 PC 分别掷伤害并将伤害合计作为同一来源处理。
- Tag Team Roll 在追踪 Action Roll 次数的 Countdown 或特性看来，计为一次 Action Roll；不要因双方各自掷了一组骰而推进两次。

## 10. DH-ADV｜优势与劣势

- Advantage：掷 1d6，加到结果。
- Disadvantage：掷 1d6，从结果中扣除。
- 同一掷骰无论有多少来源，最多只掷一枚普通优势骰或劣势骰。
- 优势与劣势一对一抵消；最终不会同时投掷两者。
- Help an Ally 是特别情况：每名协助者独立掷 d6；行动者将自己和所有协助者的骰比较，只加最高一个结果。
- 敌人优势/劣势不同：GM 为敌方相关 d20 额外掷一枚 d20，优势取高、劣势取低。

## 11. DH-SPELLCAST｜施法掷骰

- Spellcast Roll 是使用 Spellcast Trait 的 Trait Roll。
- Spellcast Trait 由子职业决定；只有卡牌或特性明确要求时才掷 Spellcast Roll。
- 成功后按特性文本执行；不能把所有施法行为都自动视作 Spellcast Roll。
- 能造成伤害的 Spellcast Roll 同时属于 Attack Roll，适用攻击和伤害规则。
- 法术持续时间按卡牌文本处理；没有列明机械结束条件时，由控制效果的玩家、GM 或故事自然时机决定；GM 可依相关规则花 Fear 结束临时效果。

## 12. DH-ATTACK｜PC 攻击

1. 攻击是以造成伤害为目的的 Action Roll。
2. 使用武器/法术指定的 Trait；徒手攻击由 GM 在 Strength 或 Finesse 中选择。
3. 对敌人攻击的 Difficulty 等于目标 Adversary 的 Difficulty；其他针对敌人的动作通常以其 Difficulty 为基准，并在相关 Experience 适用时加上修正。
4. 成功后掷伤害；失败不掷普通伤害，除非能力文本另有规定。
5. 武器伤害骰数量等于 Proficiency；固定修正只加一次，不随 Proficiency 倍增。
6. 徒手攻击成功造成 Proficiency d4 伤害。
7. 特性写明按 Spellcast Trait 决定伤害骰数时，掷骰数等于该 Trait；Trait ≤ 0 时不掷伤害骰。
8. Attack Roll Critical Success：正常掷伤害，再加伤害骰可取得的最高总值；固定修正不乘算。
9. 一次能力允许攻击多个目标时，通常作一次攻击掷骰与一次伤害掷骰，再将结果分别应用于每个目标；按能力文本处理差异。
10. 同时来自多个来源的伤害先合计，再与阈值比较。

## 13. DH-ENEMY-ATTACK｜敌人攻击

- GM 使用单 d20，不使用 Duality Dice。
- 掷 d20 + 敌人 Attack Modifier；总值达到或超过 PC Evasion 则命中。
- 命中后掷 Stat Block 所列伤害骰。
- 自然 20 自动命中并增加伤害：正常掷伤害，再加伤害骰可能达到的最高点数；固定修正不重复加倍。
- GM 可在掷骰前给予敌人 Advantage / Disadvantage，或花 Fear 添加相关 Experience。
- 多目标攻击按敌人能力文本处理；若规则指定一次掷骰对比多个目标，应分别比较各自 Evasion，不把目标的伤害承受合并成一个事务。

## 14. DH-DAMAGE｜伤害、阈值与 Armor

### HP 结算
- 最终伤害 ≥ Severe Threshold：标记 3 HP。
- 最终伤害 ≥ Major Threshold 且低于 Severe：标记 2 HP。
- 最终伤害低于 Major：标记 1 HP。
- 伤害减至 0 或更低：不标记 HP。
- PC 的 Major / Severe Threshold = 角色等级 + 当前装备护甲的基础阈值。
- 未穿护甲时 Armor Score=0，Major Threshold=等级，Severe Threshold=等级×2。
- PC HP 槽位上限 12；可通过成长、特性等增加。

### Armor
- Armor Score 代表可标记的 Armor Slots 数量，上限 12。
- 受到伤害时可标记一个 Armor Slot，将伤害严重程度降低一级：Severe→Major→Minor→无 HP 损失。
- Armor Score 为 0 时不能标记 Armor Slot。
- 临时提升 Armor Score 时，获得对应额外 Armor Slots；效果结束时额外 Slots 同时消失。
- 换装后重算阈值；未穿护甲时按基础规则计算。

### 抗性、免疫与特殊伤害
- Resistance：对应伤害类型的 Incoming Damage 先减半，再比较阈值；小数向上取整。Resistance 先于 Armor Slot 生效。
- Immunity：忽略对应伤害类型的 Incoming Damage。
- 多个相同伤害类型的 Resistance 不叠加。
- 混合 Physical / Magic Damage：只有角色对两种伤害类型都具备 Resistance 或 Immunity，才能对该混合伤害应用防护；只防护其中一种时，不得只减免该部分。
- 同时发生的多个伤害来源先合计，再比较 HP Threshold；同一类型的伤害先按类型合计后应用 Resistance。
- Direct Damage 不能通过标记 Armor Slot 降低，但仍受适用的 Resistance / Immunity 影响。
- Incoming Damage 指同一次攻击或来源、标记 Armor Slots 前的伤害总值。

## 15. DH-RANGE｜范围、移动与视线

| Range | 场景距离参考 |
|---|---|
| Melee | 可触及，几英尺 |
| Very Close | 约 5–10 ft |
| Close | 约 10–30 ft |
| Far | 约 30–100 ft |
| Very Far | 约 100–300 ft |
| Out of Range | 超过 Very Far，通常不可指定 |

- 武器、法术、能力和物品的 Range 是最大距离；除非特指，可在更近距离使用。
- 处于压力/危险中并进行 Action Roll 时，通常可在该行动中移动到 Close 范围内的位置。
- 若没有同时进行 Action Roll，或希望移动超过 Close，则需成功完成 Agility Roll 才能安全重新定位。
- 敌人可将 Close 范围内移动作为行动的一部分；移动至 Very Far 通常需要独立行动。
- 远程攻击需要 Line of Sight。部分遮挡给予目标 Cover，使攻击带 Disadvantage；完全遮挡则没有视线。
- 默认 Area of Effect：受影响目标都须位于一个处于效果范围内的共同原点 Very Close 范围内。
- 可选方格映射：Melee 1 格、Very Close 3 格、Close 6 格、Far 12 格、Very Far 13 格以上、Out of Range 在地图外。它是可选辅助，不与默认距离混算。

## 16. DH-CONDITION｜条件状态

**标准条件：**
- Hidden：角色不在所有敌人视线内，且敌人不知道其位置；对 Hidden 目标进行的掷骰带 Disadvantage。敌人移动到可看见其的位置、角色进入其视线或角色发动攻击时，Hidden 结束。
- Restrained：不能移动，但仍可从当前位置行动。
- Vulnerable：所有以该目标为对象的掷骰带 Advantage。

**其他条件：**
- 除非能力另有说明，同一条件不能在同一目标身上重复叠加。
- Temporary：PC 通常须执行适当行动掷骰解除；敌人解除时，GM 将 Spotlight 给该敌人并描述其行动，占用它本次聚焦。
- Special Condition：满足能力文本规定的要求后才能清除。
- 状态记录包含来源、目标、开始事件、解除条件及是否已消费。

## 17. DH-DOMAIN｜领域卡、Loadout 与 Vault

> 已按中文版 HTML SRD《领域》页面核对；来源：https://www.daggerheart.cn/SRD/core-resources/domains/。

- 每个职业开放两个 Domain；角色创建时获得两张 1 级领域卡，每次升级再获得一张角色等级或更低的领域卡。
- Domain Card 类型：Ability、Spell、Grimoire。
- 卡牌等级不得高于角色等级；选牌必须属于角色职业可用 Domain。
- Loadout 是当前可用领域卡，最多 5 张；其余已获得领域卡放入 Vault。
- 子职业、种族和社群卡不占 Loadout 上限，持续生效。
- 每次休息开始、Downtime Moves 前，可免费在 Loadout 与 Vault 间调换卡牌。
- 其他时间从 Vault 调回 Loadout，须标记该卡 Recall Cost 数量的 Stress；如 Loadout 已满，先免费把一张当前卡移入 Vault。
- 升级新获得的 Domain Card 可免费立即放入 Loadout；若已满，仍需把另一张卡移入 Vault。升级时也可将一张已获得领域卡替换为一张等级相同或更低的新卡。
- 用途次数限制按卡牌文本记录；某些特性根据 Trait 修正赋予次数，修正为 +0 或更低时得到 0 次。

## 18. DH-REST｜休整与 Downtime

**中文版 HTML SRD 核对结果：** 每名 PC 在一次休息期间最多执行 2 个休整行动；队伍选择 Short Rest 或 Long Rest。连续进行了 3 次 Short Rest 后，下次休整必须为 Long Rest。

### Short Rest
- 约 1 小时游戏内时间。
- 若被打断（例如遭遇敌人攻击），PC 不获得本次短休收益。
- 每名 PC 免费在 Loadout 与 Vault 之间移动 Domain Cards，然后选择两项休整行动；可以重复选择同一项：
  - **处理伤口（Tend to Wounds）：** 为自己或一名盟友恢复 1d4 + Tier HP。
  - **缓解压力（Clear Stress）：** 清除 1d4 + Tier Stress。
  - **修理护甲（Repair Armor）：** 为自己或一名盟友清除 1d4 + Tier 已标记 Armor Slots。
  - **做好准备（Prepare）：** 独自准备获得 1 Hope；若与队伍中一名或多名成员共同准备，参与者每人获得 2 Hope。
- 结束时刷新所有“每次休息 X 次”与“每短休 X 次”的次数；结束“持续至下次休息”的效果。
- GM 获得 1d4 Fear。

### Long Rest
- 扎营、放松或睡眠数小时。
- 若被打断，PC 只获得 Short Rest 的收益：按 Short Rest 选择两项休整行动，并应用 Short Rest 的刷新与持续效果结束规则；不要发放 Long Rest 的完整恢复行动、Long Rest 专属刷新或完整恢复。
- 每名 PC 免费在 Loadout 与 Vault 之间移动 Domain Cards，然后选择两项休整行动；可以重复选择同一项：
  - **处理所有伤口（Tend to All Wounds）：** 为自己或一名盟友恢复全部 HP。
  - **缓解所有压力（Clear All Stress）：** 清除全部 Stress。
  - **修理所有护甲（Repair All Armor）：** 为自己或一名盟友清除全部已标记 Armor Slots。
  - **做好充分准备（Prepare）：** 独自准备获得 1 Hope；若与队伍中一名或多名成员共同准备，参与者每人获得 2 Hope。
  - **推进长期项目（Work on a Project）：** 经 GM 同意，为长期项目建立 Countdown；每次选择该行动可自动推进，或由 GM 决定通过 Action Roll 推进。简单项目通常自动推进；复杂项目通常需要掷骰。
- 结束时刷新所有“每次休息一次”与“每长休一次”的次数；结束“持续至下次休息”与“持续至下次长休”的效果。
- GM 获得 1d4 + PC 数量 Fear，并且可以推进 GM 选择的一个 Long-term Countdown。该倒计时推进是 GM 的选择，不是所有倒计时自动推进。

### 环境特性覆盖与中断休息边界
- **环境特性可能覆盖通用休息后果。** 例如 Beach Day 的 R&R：PC 在此休息时额外获得一次 Downtime Move；GM 不获得 Fear，Long-term Countdown 也不推进。休息结算前必须检查当前环境 Feature。
- 中文规则明确 PC 收益：中断 Short Rest = 无短休收益；中断 Long Rest = 只获得 Short Rest 收益。
- 中文规则未明确中断的休息是否仍触发 GM Fear 收入、Long-term Countdown 推进，也未明确中断 Long Rest 是否影响连续 Short Rest 计数。
- 按 DH-I-019 处理：不要静默推断 GM 后果为 0，也不要自动结算。中断 Long Rest 后，Runtime 将连续 Short Rest 计数标为待裁定，并阻止下一次休整，直到 Campaign Binding / 桌面明确选择 `count_as_short`、`reset_as_long` 或 `preserve`；这些是桌面裁定选项，不是官方规则结论。

## 19. DH-COUNTDOWN｜倒计时

完整类型、推进时机与项目运行流程见 [COUNTDOWN_AND_PROJECT_RUNTIME.md](../COUNTDOWN_AND_PROJECT_RUNTIME.md)。

- Countdown 从起始值开始；每次推进减少 1，达到 0 时触发其效果。
- **Standard Countdown：** 每当 PC 进行一次 Action Roll 时推进 1。
- **Dynamic Countdown：** 根据该次 Action Roll 结果推进，最多推进 3；分 Progress（正向目标）与 Consequence（负面后果）两种。

| Action Roll 结果 | Progress Countdown 减少 | Consequence Countdown 减少 |
|---|---:|---:|
| Fear Failure | 0 | 3 |
| Hope Failure | 0 | 2 |
| Fear Success | 1 | 1 |
| Hope Success | 2 | 0 |
| Critical Success | 3 | 0 |

- 进阶类型：随机起始值、Loop（触发后重置）、Increasing / Decreasing（每轮循环调整起始值）、Linked（关联的 Progress 与 Consequence 根据同一次掷骰同时推进）、Long-term（在休息而非 Action Roll 后推进）。
- NPC Feature / Adversary / Environment 可能有自己的触发条件和专属倒计时推进方式；优先遵循其文本，不把所有 Countdown 都套用 Standard 规则。
- 记录每次推进的触发事件，防止同一次 Action Roll 或同一个触发被重复推进。倒计时到 0 后立即结算效果，再按其类型重置或结束。

## 20. DH-NPC｜GM NPC

- 普通 NPC 的基本信息只需 Name、Description、Motive。
- 只有当 PC 可能对其频繁掷骰时，才加 Difficulty。
- NPC 的行动由欲望、关系、利益、恐惧和处境驱动；不用为每个 NPC 创建完整敌人 Stat Block。
- NPC 成为战斗盟友时通常无需完整 Stat Block；可把 Spotlight 给 NPC 并描述其行动如何改变局势。若 PC 借助其帮助，给 PC Advantage。
- 即使没有 HP / Stress 轨，NPC 也可能按虚构情境受伤或死亡。
- 重要 NPC 可有少量 Feature；每项明确 Choice（如适用）、Trigger、Effect。避免过度模拟普通 NPC。

## 21. DH-ENEMY-DATA / DH-ENV-DATA｜敌人与环境

敌人和环境的完整本地数据分别位于：
- `Reference_Data/Core_Set/adversaries.json`
- `Reference_Data/Core_Set/environments.json`

Hope & Fear 对应数据单独放在 `Reference_Data/Hope_and_Fear/`，默认关闭。

**Adversary Stat Block：** Name、Tier、Type、Description、Motives & Tactics、Difficulty、Major / Severe Threshold、HP、Stress、Attack Modifier、Standard Attack、可选 Experience、Action / Reaction / Passive Features、Fear Features；必要时还有 Token Pool 与 Evolution。

敌人类型：Bruiser、Horde、Leader、Minion、Ranged、Skulk、Social、Solo、Standard、Support。

**Environment Stat Block：** Name、Tier、Type、Description、Impulses、Difficulty、Potential Adversaries、Features 与 Feature Questions。环境类型：Exploration、Social、Traversal、Event。

- 敌人表现其自身动机与战术，不只作为伤害数字。
- Reaction 在触发时结算，不需等待 Spotlight；Passive 持续生效；Action 在 Spotlight 时使用。
- Fear Feature 按其文本消耗 Fear；若已花费 Fear 抢夺 Spotlight，Fear Feature 的成本是额外支出。
- Horde、Minion、Relentless、Slow、Pool 和 Evolution 等特性按敌人卡面执行，不要只凭类型猜规则。
- Core Rulebook p.195 的特定 Team-Up Reaction 经 2025 Errata 修正为 Very Close 触发距离；该特性未出现在当前 SRD 2.0 的 129 条 Core Adversary 数据中。只在取得并确认对应敌人原文后应用，不推广成通用 Team-Up 距离规则。

## 22. DH-ENCOUNTER｜遭遇预算（Battle Points）

**初始预算：** `3 × 实际参与战斗的 PC 数量 + 2`。

调整：
- −1：希望战斗更轻或更短。
- −2：使用 2 个或更多 Solo。
- −2：全部敌人伤害骰额外增加 1d4（或固定 +2）。
- +1：选用低于队伍 Tier 的敌人。
- +1：遭遇中没有 Bruiser、Horde、Leader 或 Solo。
- +2：希望战斗更困难或更长。

加入敌人的 BP 成本：

| 类型 | BP |
|---|---:|
| 一组 Minions（数量等于 PC 人数） | 1 |
| Social / Support | 1 |
| Horde / Ranged / Skulk / Standard | 2 |
| Leader | 3 |
| Bruiser | 4 |
| Solo | 5 |

预算是准备工具，不是强制脚本或胜负保证。仍须检查目标、地形、敌人组合、Fear 储备与队伍 Tier。

## 23. DH-GEAR｜装备、背包与经济

> 装备规则按中文版 HTML SRD 装备页面核对；来源：https://www.daggerheart.cn/SRD/core-mechanics/equipment/。Gold 单位与经济处理另见 CHINESE_HTML_SRD_SOURCE_INDEX.md。

- 角色只能使用已装备的武器、护甲和物品能力；装备 Tier 不得高于角色 Tier。
- Active Weapon 最多一件 Primary 与一件 Secondary；库存可携带最多两件额外武器。休息或平静时可免费替换 Active / Inventory Weapon；其他时候更换需标记 Stress。
- 护甲只能装备一套；处于危险/压力中不能换装；护甲不能放入普通 Inventory。卸下护甲时仍需记录该护甲已标记的 Armor Slots；换装后重算阈值，之后重新装备原护甲时恢复其格数状态。
- 武器字段：Tier、Trait、Range、Damage、Damage Type、Burden、可选 Feature。Burden 是占用手数；角色装备武器总 Burden 上限 2。
- 投掷已装备武器：可对 Very Close 目标使用 Finesse 攻击；投出后不再视为已装备，必须取回并重新装备才能再次攻击或受益于其 Feature。
- 魔法伤害武器通常要求角色拥有 Spellcast Trait。
- 每一种 Consumable 最多持有 5 件；使用通常不要求检定，除非物品文本或虚构情境要求。
- Gold 抽象为 Handfuls、Bags、Chests：10 Handfuls = 1 Bag；10 Bags = 1 Chest；最多持有 1 Chest。满格后再获同档财富，转换为上一级单位并清空低级单位。

## 24. DH-LEVEL-UP｜成长与升级

**中文版 HTML SRD 核对结果：** GM 判断队伍达成叙事重要节点时，全队同时升级；通常约每 3 场游戏，但这是节奏参考，不是固定经验值门槛。
- 共 10 级、4 个 Tier：Tier 1 = Lv1；Tier 2 = Lv2–4；Tier 3 = Lv5–7；Tier 4 = Lv8–10。
- 每次升级都必须完成下列四步；不能把 Step 4 的领域卡获取误算为 Step 2 的两项 Advancement 之一。

### Step 1｜Tier Achievement

达到对应等级时获得 Tier Achievement：
- Lv2：获得一个 +2 Experience，并永久提高 Proficiency +1。
- Lv5：获得一个 +2 Experience、Proficiency +1，并清除此前标记的 Trait 提升限制。
- Lv8：获得一个 +2 Experience、Proficiency +1，并清除此前标记的 Trait 提升限制。

### Step 2｜Advancements

每次升级选择任意两个当前 Tier 或更低 Tier 中仍有空格的 Advancement。选中一项时标记它的一个格；多格项目可以重复选择。部分项目明确需要两个 Advancement 格。

| Advancement | 效果 |
|---|---|
| Increase two Traits | 选择两个未标记 Traits，各永久 +1，并标记它们；在下一次 Tier Achievement 清除这些标记前，不能再次提升这两个 Traits |
| Add HP Slots | 永久增加 HP 槽位 |
| Add Stress Slots | 永久增加 Stress 槽位 |
| Increase Experiences | 选择角色卡上的两个 Experiences，各永久 +1 |
| Additional Domain Card | 额外取得一张符合等级和职业 Domain 限制的领域卡 |
| Increase Evasion | Evasion 永久 +1 |
| Upgraded Subclass Card | 若只有 Foundation，取得 Specialization；已有 Specialization，则取得 Mastery；选择后划掉本 Tier 的 Multiclass 选项 |
| Increase Proficiency | 填写一个 Proficiency 圆点，并使武器伤害骰数量 +1；必须占用两个 Advancement 格 |
| Multiclass | 选择额外职业、取得其一个 Domain 与 Class Feature，加入 Multiclass Module，并取得该职业一个 Subclass Foundation；必须占用两个 Advancement 格 |

### Step 3｜Damage Thresholds

每次升级后，所有 Damage Threshold 均提高 1。

### Step 4｜Domain Card

每次升级取得一张本级或更低等级、属于角色可用职业 Domain 的领域卡。可放入 Loadout 或 Vault；若 Loadout 已满，新卡先放入 Vault，之后再按规则调换。升级时也可把一张已取得领域卡替换为一张等级相同或更低的新卡。

### Multiclass 细则

- Multiclass 从 Lv5 开始可选。
- 选择额外 Class，取得该职业的一个 Domain 与 Class Feature；将 Multiclass Module 加入角色卡，并选择该职业一个 Subclass 的 Foundation 卡。
- 若两个 Foundation 指定不同 Spellcast Trait，角色可在进行 Spellcast Roll 时选择使用其中一个。
- 之后选择新 Domain Card 时，可以改选 Multiclass 时选择的 Domain；该 Domain 的卡等级不得超过当前角色等级的一半，向上取整。
- 选择 Multiclass 后，划掉本 Tier 的 Upgraded Subclass Advancement，并划掉角色卡上所有其他 Multiclass Advancement 选项。
- 选择 Upgraded Subclass Advancement 后，划掉本 Tier 的 Multiclass 选项。

### Beastbound Companion

- Beastbound 子职业提供动物伙伴，并使用独立的 Ranger Companion Sheet；伙伴有自己的 Stress、Evasion、攻击和成长选项。
- 2025 Core Errata 明确加入 Physical / Magic 伤害类型选择；创建或更新伙伴时记录玩家选择的类型，不默认固定为 Physical。
- 当前结构化 Core JSON 只包含 Beastbound 子职业文本，不含完整 Companion Sheet；伙伴数值、等级选项与具体特性以官方 Sheet 为准。

不得把 Tier Achievement、两项 Advancement、Damage Threshold +1 与 Step 4 领域卡获得合并成一个模糊的“升级加点”；这些步骤均须结算。

## 25. DH-DEATH｜死亡行动

PC 标记最后一个 HP 时，视为被击败，并立即选择一项 Death Move：

1. **光荣就义（Blaze of Glory）：** 角色进行最后一次行动；经 GM 同意，该行动自动 Critical Success，随后角色死亡。GM 同意是规则条件，不能擅自把所有临终行动自动判为 Critical。
2. **回避死亡（Avoid Death）：** 角色暂时昏迷，不能移动、行动或成为攻击目标。盟友为其恢复至少 1 HP，或队伍完成 Long Rest 后醒来。昏迷后掷 Hope Die；若点数 ≤ 角色等级，获得一道 Scar：永久划去一个 Hope Slot，并与 GM 确定长期叙事影响及可能的恢复方式。若划去最后一个 Hope Slot，角色旅程终结。
3. **孤注一掷（Risk It All）：** 掷 Duality Dice。Hope Die 更高：角色存活，恢复/清除合计等于 Hope Die 点数的 HP 和/或 Stress，可自行分配；Fear Die 更高：角色死亡；双骰相同（Critical Success）：角色存活并恢复全部 HP、清除全部 Stress。

若角色死亡，在下一场游戏前创建一名与队伍其他 PC 当前等级相同的新角色。

## 26. 运行状态最小账本

本章休整、Countdown、升级与死亡规则以中文版 HTML SRD 页面校准；页面定位见 [CHINESE_HTML_SRD_SOURCE_INDEX.md](../CHINESE_HTML_SRD_SOURCE_INDEX.md)。Countdown 的逐步操作见 [COUNTDOWN_AND_PROJECT_RUNTIME.md](../COUNTDOWN_AND_PROJECT_RUNTIME.md)。

内部状态至少按需维护：

- PC：Level / Tier / Traits / Evasion / HP / Stress / Hope / Proficiency
- Domain：Loadout / Vault / Recall Cost / 每卡使用次数与刷新条件
- Gear：Active Weapons / Inventory Weapons / Active Armor / Armor Score / Armor Slots / 阈值 / Gold / 消耗品
- Scene：地点 / Range 关系 / Spotlight / 当前威胁 / 可见线索
- GM：Fear（0–12）/ 当前 GM Turn / 已聚焦敌人
- Enemy：HP / Stress / Armor 或 Resistance / Token / Pool / Evolution / Fear Features
- Countdown：类型 / 起始值 / 当前值 / 触发条件 / 下一次推进来源
- Condition：来源 / 目标 / 生效和解除条件
- Rest：上次 Short/Long、连续 Short 次数、各角色已用 Downtime Moves、刷新状态
- Transaction：Rule ID、骰值、前状态、结果、状态差分、来源分类、提交状态

恢复 Session 时，先恢复状态和未完成效果；不得重掷已提交骰、重复应用已提交差分或自动清空跨 Session 的 Hope / Fear。

## 27. 本地检索与回查策略

- 常规规则：查本手册与 [LOOKUP_TABLES.md](./LOOKUP_TABLES.md)，不重复搜索网页。
- 角色/职业/卡牌/装备：查 `Reference_Data/Core_Set/`，按英文名称、类别、Tier 检索。
- 敌人/环境：查本地 JSON 和 [ADVERSARY_INDEX.md](./ADVERSARY_INDEX.md) / [ENVIRONMENT_INDEX.md](./ENVIRONMENT_INDEX.md)。
- 只有本地未覆盖、规则文本冲突、出现官方勘误、新版本、特殊能力覆盖、数据缺失或用户提出具体规则质疑时，才定向回查官方来源。
- SRD 无法替代完整 Core Rulebook；书本特有的示例、完整 GM 指导、地图与专有资料，按许可边界处理。
- 不确定时标记 `UNKNOWN` / `VERSION_UNRESOLVED`，只暂停依赖该缺口的行动，不冻结无关互动。

## 28. 核验状态

- `SOURCE_IMPORTED`：条目已由 SRD 2.0 结构化数据导入或按其整理。
- `SOURCE_CHECKED`：已回查官方 SRD 对应内容与版本归属。
- `VERIFIED_CORE`：步骤、例外、结算顺序已核对，并具备对应测试用例。
- `RUNTIME_TESTED`：已在 GM 运行或独立回归中验证。
- `UNKNOWN` / `DISPUTED` / `VERSION_UNRESOLVED`：仍待解决。

本版完成第一轮结构化和运行化，不代表全部条目已达到 VERIFIED_CORE 或 RUNTIME_TESTED。