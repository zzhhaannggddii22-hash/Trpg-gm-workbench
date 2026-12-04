# GM 运行流程｜战斗结算：Reaction、Damage、Armor、Range 与 Conditions

> 规则范围：Core Set；Hope & Fear 扩展默认关闭。
> 运行版本：用户指定的中文版 1.3。
> 资料状态：已按中文版 HTML SRD 的核心机制、运作一场游戏与装备规则页面完成基础校准；网站未覆盖的完整规则书内容及具体卡面例外仍需单独核对。
> 本文是主持操作指南，不替代规则正文、角色能力或敌人卡面。

## 运行摘编

按事件顺序处理攻击、反应、伤害、护甲和附加状态。核对发起者、目标、视线与射程，再读实际卡面触发。命中、减免、阈值和护甲选择按对应段落结算。每项触发只应用一次。

## 1. 目标

战斗中最容易出错的不是某个单独数值，而是事件顺序：攻击、反应、伤害、护甲、状态和敌人 Reaction 可能互相触发。GM 应按事件顺序结算，避免漏掉触发或重复应用。

每次影响角色或敌人的战斗事件，先识别：
- 谁发起了什么行动/效果？
- 目标是谁，是否在有效范围与视线内？
- 是否触发 Reaction 或 Passive？
- 是否造成伤害？伤害类型和来源是什么？
- 目标是否有 Resistance / Immunity、Armor Slots 或相关特性？
- 是否施加或解除 Condition？
- 哪些状态需要持久化？

## 2. 伤害结算流程

### A. 确认伤害来源

1. 确认攻击或效果已经按对应规则成功命中/生效。
2. 读取该次伤害的骰子、固定修正、伤害类型与目标范围。PC 武器伤害骰数量等于 Proficiency，固定修正不随 Proficiency 改变；法术按施法属性决定伤害骰数量，施法属性 +0 或更低时不掷伤害骰；成功徒手攻击造成 Proficiency d4 伤害。
3. 确认是单一来源还是多个同时发生的来源；多个同时发生的伤害来源先合计，再与阈值比较。
4. 若 PC 的法术或能力同时攻击多个敌人，只进行一次攻击掷骰和一次伤害掷骰，再将结果分别应用于每个目标。
5. 确认是否有伤害相关 Reaction、Passive、抗性、免疫、直接伤害或其他覆盖条款。

不要把“攻击成功”“掷出伤害”“标记 HP”当成同一件事；它们是不同的结算阶段。PC 攻击敌人时通常对抗敌人 Difficulty；敌人攻击 PC 则对抗 PC Evasion。攻击掷骰 Critical Success 时，正常掷伤害后，再加上伤害骰的最大可能值。

### B. 处理防护与最终伤害

中文版 HTML SRD 明确的基础顺序：
1. 确认伤害类型（物理 / 魔法）及总伤害。
2. 若是多个同时发生的伤害来源，先合计总伤害，再与目标阈值比较。
3. 检查 Resistance / Immunity：对应类型的抗性在阈值比较前将伤害减半；若还存在护甲槽等其他减伤方式，先应用抗性。相同伤害类型的多个抗性不叠加；免疫则忽略该类型伤害。
4. 若一次攻击同时造成物理与魔法伤害，只有目标对两种伤害类型都具备相应抗性/免疫时，才享受相应防护。
5. 将处理后的伤害与目标阈值比较，确定轻度 / 重度 / 严重伤害等级。
6. 若规则允许，玩家可标记 1 Armor Slot，将伤害等级降低一级。
7. 按最终伤害等级标记 HP；若伤害降至 0 或更低，不标记 HP。

**关键边界：**
- Direct Damage 明确不能通过标记 Armor Slot 减免；它仍须按伤害类型检查适用的 Resistance / Immunity，除非具体效果另有规定。
- 同时发生的多个伤害来源先合计再比较阈值；不要把同一时间发生的多段伤害逐段分别判定阈值。
- 不要在玩家做出 Armor Slot 选择前，提前固定最终 HP 标记结果。
- PC 的伤害阈值由护甲基础阈值加角色等级计算；敌人的阈值直接读取 Stat Block。

### C. Armor Slot 的时点与 Armor Score

1. 读取目标当前装备护甲、Armor Score、可用 Armor Slots 与伤害阈值。
2. Armor Score 决定可用 Armor Slots 数量；PC 的 Armor Score 上限为 12。
3. 先确定伤害等级，再由玩家决定是否标记 1 Armor Slot；每标记 1 格，伤害等级降低 1 级（严重→重度→轻度→无伤害）。Armor Score 为 0 时不能标记 Armor Slot。
4. 标记 Armor Slot 后，按降低后的等级标记 HP。
5. 暂时增加 Armor Score 的效果会等量增加可用 Armor Slots；效果结束时，这些临时可用格也随之失效。
6. PC 一次只能装备一件护甲；处于危险或压力下不能穿戴/卸下护甲。穿戴或卸下护甲后重新计算伤害阈值。
7. 无甲 PC 的基础 Armor Score 为 0，重度阈值等于角色等级，严重阈值等于角色等级的两倍；穿甲时使用护甲基础阈值并加上角色等级。

不要把 Armor Score 当成固定减伤数值；它决定可用护甲格数量。护甲槽降低的是伤害等级，不是直接从伤害总值中减去 Armor Score。

## 3. Reaction Roll 处理

Reaction 是对攻击或危险的应对，不是每次攻击的固定附加骰。

### PC Reaction Roll

1. 只有效果文本或情境明确要求时才进行 Reaction Roll；不要把所有敌人攻击自动变成 PC Reaction Roll。
2. 按指定 Trait 与 Difficulty 使用 PC 的二元骰流程。
3. PC Reaction Roll 不产生 Hope / Fear，不触发额外 GM Action，其他角色也不能通过 Help an Ally 协助。
4. Reaction Roll 的 Critical Success 不获得 Hope 或清除 Stress；它可以免除成功时本应承受的效果，例如伤害或标记 Stress。
5. 按成功/失败及具体效果文本处理后续影响。

### Enemy Action / Reaction Roll

1. 敌人进行非攻击 Action Roll 或 Reaction Roll 时，掷 d20；结果达到或超过该次行动的 Difficulty 即成功。敌人 Reaction Roll 掷出自然 20 时只自动成功，不获得额外增益。
2. GM 可在敌人掷骰前花费 1 Fear，将敌人 Stat Block 中相关 Experience 加值加入结果；敌人 Reaction Roll 也采用同一处理方式。
3. 敌人攻击 PC 时，掷 d20 并加敌人 ATK；总值达到或超过目标 Evasion 即命中。GM 可在掷骰前给予敌人 Advantage / Disadvantage，或花费 1 Fear 加入相关 Experience。若敌人攻击掷骰掷出自然 20，自动命中并额外增加伤害骰可掷出的最高值（固定伤害修正不翻倍）。
4. 敌人 Action 以外的其他行为通常直接成功；若 GM 认为其行为可能失败，应让相关 PC 进行 Reaction Roll。只有在 PC 无法影响的戏剧性/困难任务中，才考虑让敌人自己进行 Action Roll。
5. 敌人 Action 若攻击多个 PC，只进行一次攻击掷骰，并将同一结果分别与每个目标的 Evasion 比较；伤害按该 Action 的文本结算。

PC 与敌人的 Reaction Roll 使用不同的骰型与资源规则，严禁互相套用。

## 4. Range、移动与视线

每次攻击、能力或移动先检查位置关系，不要靠叙事语感临时改变距离。

| 中文范围 | 规则含义 | 约略距离 |
|---|---|---|
| 近战（Melee） | 能触碰到目标 | 几英尺内 |
| 邻近（Very Close） | 能看清细节 | 约 5–10 英尺 |
| 近距离（Close） | 能看清显著细节 | 约 10–30 英尺 |
| 远距离（Far） | 只能看见少量细节 | 约 30–100 英尺 |
| 极远（Very Far） | 太远，无法分辨细节 | 约 100–300 英尺 |
| 超出范围 | 超出极远范围 | 通常不可作为目标 |

- Range 测量效果来源（如攻击者/施法者）至目标或效果作用物之间的距离。
- 武器、法术、能力和物品标示的是最大有效范围；除非另有说明，更近距离也在范围内。
- 压力/危险状态下，PC 进行一次 Action Roll 时，可将移动至 Close 范围内地点作为该行动的一部分。若没有进行 Action Roll，或想移动超过 Close，则需进行 Agility Roll 才能安全改变位置。
- 敌人可在执行 Action 时免费移动至 Close；若要移动至 Very Far，则需要一个单独行动。
- 群体效果默认要求所有目标位于效果起始点的 Very Close 范围内，除非效果文本另有说明。
- 远程攻击通常要求目标处于视线内；部分遮蔽物提供掩护，使穿过掩护的攻击具有 Disadvantage；完全遮挡会中断视线。
- 默认使用抽象范围，不主动引入方格战棋。只有 Campaign 明确采用可选地图规则时才切换，并保持距离尺度一致。

场景状态只记录会影响后续判断的位置关系，例如“守卫与 PC 处于 Close”“目标隔着完整墙体不可见”，不需要为每一步叙事移动维护精确尺数。

### 4.1 战场 Scene State（轻量维护）

战斗期间，沿用 GM Skill 的隐藏 Scene State，并按需增加战场字段；它是虚构状态工作快照，不是战棋地图或第二套数值账本。

只维护会影响行动合法性与战术判断的信息：
- **单位位置：** PC、PC 级 L3 伙伴、敌人及重要目标所在区域/相对位置。
- **距离与视线：** 规则相关的抽象范围、是否可见、遮挡/掩体；只有确有必要时才补充约略距离。
- **地形：** 会影响行动的高低差、障碍、危险区域、通路与可利用物。
- **行动与意图：** 正在移动、攻击、施法、保护、追击、撤退或准备中的动作，以及当前目标。
- **动态状态：** 与战场判断有关的 Condition、倒地/束缚、临时效果和关键物件归属。HP、Stress、Armor Slots 等资源仍由既有 Runtime / Quick Resource State 管理，不在 Scene State 另记一份。

更新规则：
1. 任何移动、击退、拉拽、传送、遮挡变化、目标改变或场景阶段变化后，立即更新相关位置与关系。
2. 位置变化后，重新检查受影响的 Range、视线、掩护、区域目标与 Reaction 触发；不得沿用变化前的结论。
3. 不追踪无关单位的精确坐标，不为每一步移动画地图；默认使用区域、范围和相对关系。
4. 多单位同名或同类时，给每个实体保留可区分的实例身份，避免位置、Condition 或行动状态串到另一单位。
5. 叙事只呈现玩家决策所需的空间信息；内部快照不转化成战棋式逐格播报。

## 5. Conditions 与临时效果

中文版 HTML SRD 的三种标准状态：
- **隐藏（Hidden）**：目标在所有敌人视线之外，且敌人不知道其位置时获得；以隐藏目标为目标的掷骰具有 Disadvantage。敌人看到其位置、角色主动进入敌人视线或角色发动攻击时，隐藏结束。
- **束缚（Restrained）**：角色无法移动，但仍可在当前位置行动。
- **脆弱（Vulnerable）**：所有以该生物为目标的掷骰具有 Advantage。

运行时检查：
1. 每次 Condition 出现时记录目标、名称、来源/触发事件、持续与解除条件。
2. 同一种标准状态默认不能对同一目标叠加，除非具体效果另有说明。
3. 特殊状态的效果和解除条件以施加该状态的 Feature 文本为准。
4. 带 Temporary 标签的状态/效果可由受影响生物通过行动清除：PC 通常使用适当 Trait 进行成功的 Action Roll；敌人需要获得 Spotlight 并叙述清除过程，不进行掷骰，但会消耗该敌人的一次 Spotlight。
5. 特殊状态只能在其文本规定的条件满足时解除，不自动套用 Temporary 的清除程序。
6. 清除状态后，重新检查移动、攻击、目标合法性、临时 Armor 和其他依赖状态的效果。

Temporary 与 Special Condition 不要混为一类。敌人清除 Temporary 状态需要消耗一次 Spotlight，不等于免费清除，也不要求每种状态都重复掷骰。

## 6. 事件触发队列：避免漏算与重复算

同一战斗事件可能触发多个效果。使用以下顺序作为主持检查框架；若具体能力明确规定不同顺序，以其文本为准：

1. 事件发生（攻击、受伤、移动、进入范围、施法、标记资源等）。
2. 检查该事件触发的 Reaction。
3. 应用相关 Passive 与持续效果。
4. 结算 Reaction / 攻击 / 伤害等主要结果。
5. 检查伤害后、状态后或位置变化后的触发条件。
6. 更新 HP、Armor Slots、Stress、Conditions、位置、Countdown 和资源。
7. 记录已触发/已消费效果，避免重复触发。
8. 回到新的局势并交还适当的行动选择权。

这是一份防漏检查队列，不代表所有效果都必须按固定顺序结算；同时发生或顺序不明的效果仍按中文版 1.3 的通则和具体特性处理。

### Countdown / Spotlight 交叉触发

当攻击、伤害、HP 标记或 Spotlight 同时触发多个 Feature 时，按 [FEATURE_CROSS_TRIGGER_AUDIT.md](./FEATURE_CROSS_TRIGGER_AUDIT.md) 分别检查 Attack、Damage、DamageGrade、HPMarked、Spotlight 与 PCFearResult 事件。特别注意：
- “被攻击”不等于“受到伤害”；攻击未命中仍可能推进以被攻击为触发器的倒计时。
- Reaction 不需要敌人先获得 Spotlight；但 Reaction 直接授予 Spotlight 时，应继续检查该敌人的 Spotlight 触发器。
- 同一 HP 标记事件可以按实际标记数量推进倒计时，并同时触发其他 Reaction。
- 同一事件可触发多个不同 Feature；每个 Feature 独立检查，但同一倒计时不得重复推进。
- 若卡面没有规定同一伤害事件中的减伤 / 伤害等级 / 倒计时顺序，记录为待核，不凭叙事需要临时改变顺序。

## 7. 把战斗规则写进叙事

- **攻击前：** 描述敌人的目标、姿态、武器、位置与危险信号；不要先把骰子结果写成事实。
- **Reaction 时：** 描述角色如何闪避、格挡、承受冲击或抵抗影响；即时 Reaction 不为叙事节奏擅自延迟。
- **伤害时：** 先让玩家理解伤害来自哪里、是什么性质，再处理阈值和 Armor 选择；不要只报“你掉了 2 HP”。
- **Condition 时：** 让状态在角色行为中可见，例如动作受限、站位暴露、攻击窗口改变；同时准确保留机械效果。
- **Range 时：** 用场景细节表达距离和阻隔，必要时明确“已进入某个范围”或“视线被完全遮断”。
- **结算后：** 描述战场如何改变，并给玩家清晰的下一步行动机会。

玩家只需要看到与其决策有关的风险、选择和结果；GM 内部的规则标签、隐藏 Difficulty、敌人资源与幕后触发监控不必全部展示。

## 8. 快速检查

每次伤害结算前：
- [ ] 伤害来源、目标、类型和范围正确？
- [ ] 是否有 Reaction / Passive 先触发？
- [ ] Resistance / Immunity / Direct Damage 是否正确处理？
- [ ] 阈值来源是否正确区分 PC 与敌人？
- [ ] 玩家是否有 Armor Slot 选择机会？
- [ ] HP / Armor / Stress 是否只更新一次？

每次状态或位置变化后：
- [ ] 是否触发新的 Reaction / Passive？
- [ ] Condition 的目标、来源和解除条件是否记录？
- [ ] Range、视线、掩护和区域目标是否仍成立？
- [ ] 是否有临时效果到期或状态解除？
- [ ] 叙事是否准确表达规则结果，而没有擅自增加或削弱效果？

## 9. 相关本地资料

- VERSION_BINDING.md：中文版 1.3 运行权威与版本冲突处理。
- CHINESE_HTML_SRD_SOURCE_INDEX.md：战斗核心规则、装备规则与 GM 敌人掷骰的页面级来源定位。
- GM_SPOTLIGHT_ADVERSARY_RUNTIME.md：Spotlight、GM Turn 与敌人特性触发。
- Rule_Reference/CORE_RULES_RUNTIME.md：DH-REACTION、DH-DAMAGE、DH-RANGE、DH-CONDITION。
- Rule_Reference/ARMOR_INDEX.md：护甲检索。
- Rule_Reference/ADVERSARY_INDEX.md 与 Reference_Data/Core_Set/adversaries.json：敌人完整数据。
- Runtime/SESSION_STATE_LEDGER.md：HP、Armor、Stress、Condition、敌人实例与生命周期状态记录。
- ADVERSARY_STATE_LIFECYCLE_AUDIT.md：Defeated、复归、Evolution、Phase Change 与状态继承。

## 10. 多敌人协同与共享伤害事务

多名敌人共同参与同一场战斗时，使用 [ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md](./ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md) 检查跨单位触发：

- 同一事件可以触发多名敌人各自的 Reaction；逐个检查触发条件、范围、资源与使用次数，防止“先处理一个 Reaction 就漏掉其他 Reaction”。
- 区分 Reaction 对原伤害掷骰的修改、独立新伤害、代替承伤与伤害抵消。它们不是同一种事件。
- 卡面要求多名攻击者命中同一目标后合并伤害时，先分别确认命中，再按卡面合并；不得对同一合并伤害重复判定阈值。
- Reaction 将另一名敌人的攻击伤害加入原伤害掷骰时，不额外虚构一次攻击掷骰或 Spotlight。
- 多单位聚焦、召唤后即时聚焦与群体攻击的具体卡面边界，按协同审计文档执行；未明确的伤害类型叠加和 Reaction 顺序继续标记待核。

叙事只呈现玩家需要理解的因果与结果。内部可以把事件拆分为 Attack / Damage / HPMarked 等记录，但不要把每个内部阶段都写成一段旁白；规则结算完成后，用连贯动作表现协同。
## 11. Defeated 与状态生命周期结算

敌人标记最后 HP 即被击败；被击败的叙事结果不固定为死亡。遇到复归、重组、召回、Evolution 或 Phase Change 时，按 [ADVERSARY_STATE_LIFECYCLE_AUDIT.md](./ADVERSARY_STATE_LIFECYCLE_AUDIT.md) 执行：

- 先记录最后 HP 标记事件，再检查所有以 Damage、HPMarked、LastHP 或 Defeated 为触发条件的 Reaction / Passive / Evolution。
- 区分“受到伤害”与“标记 HP”：Mountain Troll 的 Stolen Armor 在受到伤害时推进，即使减伤后没有标记 HP 也不能漏掉；Phoenix Fireseed 则按实际标记的每 1 HP 召唤。
- 对反射伤害建立独立的反向伤害结果，重新检查目标防护与触发器；卡面未写 Direct Damage 时不得擅自视为 Direct Damage，伤害类型未写明时保留待核。
- 状态恢复严格按卡面：清除 HP 不等于清除 Stress；清除 HP 与 Stress 不等于清除 Conditions、Tokens 或 Countdown。
- Evolution 与 Phase Change 分开处理；替换 Stat Block 时，未明确的旧状态继承不得静默全清或全继承。
- 所有新召唤、重组、召回和替换实体都必须建立独立实例状态，防止同名敌人共用 HP / Stress / Token。

### D. Minion 与 Horde 的特殊伤害处理

- **Minion (X)：** 该敌人受到任何伤害即被击败；每当 PC 对其造成 X 点伤害，可额外击败一个位于攻击范围内、且该次攻击本可命中的 Minion。额外击败数量按造成的伤害与卡面 X 计算，并逐个确认合法目标。
- Minion 没有普通伤害阈值；不要把它当成普通敌人先判轻 / 重 / 严重伤害再扣 HP。
- **Horde 类型的 X/HP** 表示每个 HP 代表的生物数量；**Horde (X) 特性**则是在标记一半或更多 HP 后改变普通攻击伤害。两种用途不要混为一谈。
- **Group Attack：** 按卡面进行一次共享攻击掷骰；成功后按参与攻击的敌人数计算伤害，并对同一目标合并同时伤害后再比较阈值。
- 当前 Roll Adapter 能结算单个目标的基础伤害，但不会自动寻找 Minion (X) 的额外合法目标；GM 必须在同一攻击结果中处理额外击败并更新各实体状态，不能把这部分误报为自动结算。
