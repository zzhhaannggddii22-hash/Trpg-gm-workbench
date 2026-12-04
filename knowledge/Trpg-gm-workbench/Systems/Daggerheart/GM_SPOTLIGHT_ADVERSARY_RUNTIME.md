# GM 运行流程｜Spotlight、GM Turn 与 Adversary Features

> 规则范围：Core Set；Hope & Fear 扩展默认关闭。
> 运行版本：用户指定的中文版 1.3。
> 资料状态：已按中文版 HTML SRD 对核心流程完成页面级核对；完整 Core Rulebook 未归档。具体规则以页面现行文本和 Campaign 绑定为准，版本差异登记于 VERSION_BINDING.md。
> 本文是主持操作指南，不替代规则正文或敌人卡面。

## 运行摘编

Spotlight 随虚构及规则触发流转。敌人启用前核对实际 GM Turn、可用特性和 Fear 成本，依据局势和敌人意图行动。Soft 或 Hard Move 受触发和已呈现危险约束，相关例外查卡面与专项段。

## 1. 运行目标

Spotlight 是《匕首之心》的行动节奏核心。GM 不运行传统固定先攻轮，也不把每个敌人排成固定行动序列。主持时持续判断：

- 当前 Spotlight 在谁手里？
- 是什么规则或叙事事件让 Spotlight 转移？
- GM 当前是否拥有一次正常回应机会，还是需要支付资源打断？
- 这次 GM Turn 应由谁、以什么动机回应？
- 哪些 Adversary Feature 此刻已经触发，哪些必须等待 Spotlight？
- 叙事呈现和规则结算是否都完整？

核心要求：**先判断触发与行动权限，再选择行为；叙事把规则行为表现出来，不能代替规则判断。**

## 2. GM Turn 的规则定义（中文版 HTML SRD 页面核对）

中文版网站《运作一场游戏》给出了比简短流程摘要更精确的定义：

- **GM Turn 从 Spotlight 转移给 GM 时开始，到 Spotlight 回到玩家时结束。**
- GM 可以在任何时候执行 GM Action；频率与强度取决于故事类型、玩家行动和场景基调。列出的情况是“应考虑执行”的提示，不是唯一合法触发条件。
- Fear Success：玩家成功，GM 获得 1 Fear 并执行 GM Action，通常引入轻微后果、复杂情况或代价。
- Hope Failure：玩家失败，GM 执行 GM Action，通常引入轻微后果、复杂情况或代价。
- Fear Failure：玩家失败，GM 获得 1 Fear 并执行 GM Action，引入严重后果、复杂情况或代价。
- Hope Success：玩家成功并获得 Hope；展示世界对成功的反应，不应机械追加一次惩罚性 GM Action。
- Critical Success：让玩家描述成功，并给予额外机会或优势。
- 温和行动提供新信息并给玩家回应机会；强硬行动更直接，玩家没有机会打断、改变或预见结果。希望结果倾向温和行动，恐惧结果倾向强硬行动。

**Fear 支出（中文版 HTML SRD 当前文本）：GM 花费 1 Fear 可以用于：**
- 打断玩家、夺取 Spotlight，并执行一次 GM Action；
- 执行一次额外 GM Action；
- 使用一个敌人的 Fear Feature；
- 使用一个环境的 Fear Feature；
- 将一个敌人的 Experience 加值加入一次掷骰。

GM Action 示例中明确包含“聚焦一个敌人”。因此，运行时应将“GM Action 次数”作为核心结算单位：一次正常 GM Action 可以聚焦一个敌人；额外 GM Action 需要按规则支付 Fear。不要把“敌人获得 Spotlight”误认为敌人自动拥有任意数量的额外行动，也不要把 GM Turn 误解成敌人轮流行动的固定回合。

## 3. Spotlight 事件分类

每次聚焦变化先归类，不要把所有情况都叫作“轮到敌人”：

| 事件 | GM 处理 |
|---|---|
| 规则结果自然将 Spotlight 交给 GM | 进入对应 GM 回应流程；不额外收取“抢夺”成本 |
| 玩家仍持有 Spotlight，GM 想主动打断 | 先核对中文版 1.3 的打断条件与 Fear 成本，再决定是否执行 |
| GM Turn 中让第一名敌人获得 Spotlight | 按该版本的普通敌人聚焦规则处理 |
| GM Turn 中让额外敌人获得 Spotlight | 单独核对额外聚焦成本、敌人限制与当前 GM Turn 的边界 |
| 敌人特性明确授予 Spotlight | 按特性文本执行；不要自动叠加通用费用，也不要擅自免除文本要求的费用 |
| Reaction 被触发 | 立即按触发条件处理；不要求先把 Spotlight 交给该敌人 |
| Passive 条件成立 | 持续生效；不作为一次新的敌人 Spotlight |

**重要：** Feature 明确授予 Spotlight 时，按其完整效果处理，不额外叠加通用 GM Action / Fear 成本；只有卡面明确写明“照常花费 Fear”或另有独立成本时才额外支付。Relentless (X) 明确要求照常支付 Fear；Spitter、Overload、Siphon Magic 等则将再次 Spotlight 写作 Feature 效果。具体卡面模式见 SPOTLIGHT_FEATURE_AUDIT.md，未覆盖案例仍须逐项核对。

## 4. GM Turn 操作流程

### A. 接收聚焦

1. 确认当前 Spotlight 持有者与转移原因。
2. Spotlight 从玩家侧转移给 GM 时，开启 GM Turn；Spotlight 回到玩家侧时，结束 GM Turn。
3. 判断这是自然进入 GM Turn，还是 GM 花费 1 Fear 打断玩家夺取 Spotlight。
4. 确认是否已经处于一个尚未结束的 GM Turn，避免把同一事件重复结算。
5. 只有涉及 Fear 收入/支出时才读取并更新权威 gm.fear；普通叙事回应不查账。

### B. 读取局势

只读取会影响当前决定的信息：
- PC、NPC、敌人和环境的当前位置及范围关系；
- 当前目标、敌人 Motives & Tactics；
- 敌人 HP / Stress、Token Pool、Evolution 等确实存在的资源；
- 已建立的危险、Countdown、持续效果；
- 当前可用的 Action、Reaction、Passive、Fear Features。

不要每次重新扫描整份世界状态；也不要把无关数值塞进叙事。

### C. 选择回应主体

按因果关系选择，而不是默认攻击：
1. 普通 NPC 按自身目标行动；
2. 环境按 Impulses / Feature 改变场景；
3. 敌人按 Motives & Tactics 执行行动；
4. 也可以通过信息、位置、时间、资源、关系或目标变化作出 GM Move，而不让敌人攻击。

如果没有合适的敌人行动，不必强行把 Spotlight 交给敌人。

### D. 选择敌人行动

获得 Spotlight 的敌人，从自身 Stat Block 与当前局势中选择合法行动：
- 标准攻击；
- 满足条件的 Action Feature；
- 合理移动、改变位置或目标；
- 清除临时效果；
- 特性允许的其他行动。

每次选择前检查：触发条件、目标与范围、资源成本、使用次数、敌人自身 Stress、GM Fear、持续时间及结束条件。不得把 GM Fear 与敌人自己的 Stress / Pool 混成一份资源。

### E. 管理 GM Turn 内的额外行动

1. 一次 GM Turn 可以包含多次 GM Action；每次额外 GM Action 都必须按规则支付 1 Fear。
2. 如果 GM Action 是“聚焦一个敌人”，该敌人按自身 Stat Block 执行一次相应行动。
3. 使用带 Fear 成本的敌人 / 环境 Feature 时，支付卡面列出的 Fear 数量；不要把它与独立的“额外 GM Action”成本混为一项，也不要在规则未要求时重复收取。
4. 如果 Feature 本身明确授予 Spotlight / 后续行动，逐字按其效果处理，不额外追加通用聚焦 Fear；只有 Feature 明确要求照常支付 Fear 时才支付。若卡面成本或触发时机仍有歧义，登记待核。

### F. 结束 GM Turn

1. 确认本次 Move / Feature 的全部效果已经结算。
2. 更新受到影响的角色、敌人、环境和倒计时状态。
3. 确认没有把同一 Reaction、伤害或资源变化重复应用。
4. 按规则把 Spotlight 交还玩家侧，结束 GM Turn；若特性明确规定其他聚焦变化，按其文本处理。
5. 用新的局势、可观察变化和可行动机会结束叙事，不输出内部规则清单。

## 5. Adversary Feature 的触发路由

每次敌人或环境进入场景、行动或受到影响时，按下表检查：

| Feature 类型 | 触发时机 | Spotlight 要求 | 运行方式 |
|---|---|---|---|
| Action（可带 Fear 成本） | Stat Block 标注的 Action 触发条件成立，且敌人获得相应行动机会 | 通常需要该敌人获得 Spotlight | 在合法行动机会中选择并执行；若卡面要求 Fear，另核对并支付 |
| Reaction（可带 Fear 成本） | 卡面 Trigger 被满足的瞬间 | 不要求该敌人拥有 Spotlight | 立即检查目标、范围、成本和结算，不等待敌人回合 |
| Passive | 持续条件成立期间 | 不需要 | 持续应用；条件失效时停止 |

**Fear Feature 不是与 Action / Reaction / Passive 并列的第四种类型。** Feature 的基本类型仍是 Action、Reaction、Passive；Fear 描述其资源成本或影响力，一项 Action 或 Reaction 都可能要求支付 Fear。

如果某项 Feature 同时包含“触发 Reaction”与“让敌人获得 Spotlight”等不同效果，分别按其文本检查。Feature 明确授予的 Spotlight 是其效果的一部分，不等于 GM 自行购买了一次额外 GM Action。

## 6. 把特性嵌入叙事：五步法

**以虚构为始、以虚构为终：先从场景中真实发生的事情识别适用规则，再将规则结果融回场景。规则约束结果，不替故事决定角色动机、场景重点或表现方式。**

1. **触发识别（GM 内部）**  
   识别 Feature 的基本类型（Action / Reaction / Passive），再单独检查是否带 Fear 成本；确认触发事件确实发生。

2. **意图与表现（叙事准备）**  
   将特性转译成敌人的动机、身体动作、战术选择或环境变化。优先使用 Motives & Tactics 与场景事实，不照读特性名称。

3. **风险可读性（玩家可见）**  
   如果规则允许玩家回应，先呈现足以理解的信号：敌人抬起武器、调整站位、蓄力、瞄准、锁定某个目标、环境出现异变。不要把本应可回应的危险直接写成既成伤害。

4. **机制结算（GM 内部）**  
   按卡面处理掷骰、Reaction、范围、目标、伤害、状态、Stress、Fear 和其他资源。若特性是即时 Reaction，不为叙事节奏擅自延迟；若特性是 Passive，不要求玩家等到某个“发动动作”。

5. **结果呈现（玩家可见）**  
   描述结果如何改变位置、伤势、局势或目标。只说明玩家角色能观察到的内容，不暴露隐藏数据与 GM-only 信息。

### 叙事转译示例（仅示范呈现，不构成新规则）

- **Action：** 敌人获得行动机会后，甲壳摩擦地面，身体猛然下沉，下一刻从角色脚下的石板间破土而出。随后按该 Action 的范围、Reaction 与状态效果结算。
- **Reaction：** 敌人受到重创时，伤口中喷出的酸液在近处炸开。它不是“敌人回合”，而是受伤事件触发了卡面反应；立即按卡面处理。
- **Passive：** 敌人始终在利用黑暗观察队伍。角色移动或暴露位置时，持续生效的规则条件随之判断，不需要 GM 再宣布它“发动技能”。
- **带 Fear 成本的 Action：** GM 在一次正常 GM Action 中选择环境特性“耐心猎手”，支付其 1 Fear；环境召唤玻璃蛇，且该特性明确要求玻璃蛇立即获得 Spotlight 使用“盘旋之蛇”。这是该特性的完整效果，不要再把它拆成一笔额外 GM Action 费用。
- **带 Fear 成本的 Reaction：** 若某个 Reaction 在触发时要求支付 1 Fear，先确认触发条件，再支付该费用并立即结算；敌人不需要先获得 Spotlight。

### 软硬行动与玩家回应窗口

- **温和行动（Soft Move）**：提供新的信息或危险信号，给玩家一个回应机会。适合在成功结果后展示世界反应，或在失败后引入可处理的复杂情况。
- **强硬行动（Hard Move）**：直接落实严重、关键或不可逆的后果；玩家没有机会打断、改变或预见结果。适合恐惧失败等明确要求严重后果的场景。
- 这不是文风区别，而是玩家是否拥有回应窗口的机制区别。不要把强硬行动写成“敌人正在蓄力，玩家可以先行动”，也不要把温和行动直接写成已经命中的伤害。

## 7. 战斗中的快速决策顺序

每次 GM 获得 Spotlight，按这个简短顺序思考：

1. **为什么现在轮到 GM？** 自然转移、已建立的机会，还是付费打断？
2. **谁最有理由行动？** 根据目标和动机选择，不按敌人列表顺序轮流。
3. **是否有 Reaction / Passive 已经触发？** 先处理事件触发，不要漏掉即时效果。
4. **这个敌人能做什么？** 只从当前合法的 Action / 标准行动中选择。
5. **是否需要额外 Spotlight 或 Fear Feature？** 分别核对费用，不重复收费也不漏收费。
6. **这次行动改变了什么？** 位置、目标、危险、资源、信息或关系至少有一项发生可理解变化。
7. **现在把选择权交给谁？** 按规则结束本次聚焦，不自行扩展成敌方固定回合。

## 8. 常见错误

- 把 GM Turn 理解为所有敌人依次行动。
- 认为每个 GM Move 都必须是攻击。
- 只在敌人获得 Spotlight 时才检查 Reaction。
- 把 Passive 当成需要主动发动的技能。
- 把 Fear Feature 当成普通 Action，漏掉 Fear 成本。
- 把抢夺 Spotlight、额外敌人 Spotlight、额外 GM Move 和 Fear Feature 的成本混成一笔。
- 因为正在写叙事而漏掉即时 Reaction，或为了执行规则而打断叙事。
- 没有呈现玩家可感知的危险信号，却使用本应留有回应窗口的处理。
- 为了制造戏剧性临时扩大范围、目标数量或效果。
- 让敌人只攻击玩家，不再追求自身 Motives & Tactics。

## 9. 相关本地资料

- VERSION_BINDING.md：规则版本与权威来源。
- Rule_Reference/CORE_RULE_INDEX.md：Rule ID 导航。
- Rule_Reference/CORE_RULES_RUNTIME.md：基础机制运行摘要。
- CHINESE_HTML_SRD_SOURCE_INDEX.md：中文版 HTML SRD 页面级来源索引。
- FEATURE_CROSS_TRIGGER_AUDIT.md：Spotlight、Reaction、Countdown 与 Damage 的交叉触发样例及事件防重。
- ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md：多单位 Spotlight、敌人协同与跨敌人 Reaction。
- ADVERSARY_STATE_LIFECYCLE_AUDIT.md：Defeated、复归、Evolution、Phase Change 与状态继承。
- SPOTLIGHT_FEATURE_AUDIT.md：Feature 授予 Spotlight、额外行动成本与代表性敌人/环境卡面审计。
- GM_RUNTIME_FIELD_GUIDE.md：Hope / Fear、GM Move 与 Spotlight 参考。
- GM_DESIGN_FIELD_GUIDE.md：战斗叙事、后果选择与敌人行为。
- Rule_Reference/ADVERSARY_INDEX.md 与 Reference_Data/Core_Set/adversaries.json：敌人检索和完整特性。
- Rule_Reference/RULE_ISSUES.md：待核对的 Spotlight / Feature 成本边界。

## 10. 多单位 Spotlight 与敌人协同

当某项 Feature 一次聚焦多名盟友时，按 [ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md](./ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md) 处理：

- Feature 的 Fear / Stress 成本按整项卡面效果结算，不按盟友人数重复收费，除非卡面明确逐目标收费。
- 每名实际获得 Spotlight 的敌人仍是独立对象：分别检查其 Relentless (X) 次数、Spotlight 触发器、Slow / Token、状态与合法行动。
- 聚焦盟友可能触发其他敌人的 Reaction；不能只检查发起聚焦的领袖。
- 召唤并立即聚焦的新敌人也要进入同一检查流程。
- 不把多目标聚焦自动扩张成卡面没有授予的攻击或额外 GM Action。
- 多个 Reaction 同时满足时，全部登记；顺序未明确且会改变结果时保留为待核，不以叙事先后伪造优先级。

**叙事呈现原则：** 内部完成目标名单、次数、成本和触发检查后，再把协同表现为指挥、齐射、掩护或包抄。不要在玩家视角中展示逐项规则检查，也不要为展示规则而让叙事停顿。
## 11. Defeated、复归、Evolution 与 Phase Change

敌人标记最后一个 HP 即进入 Defeated，但叙事结果可以是失能、被绑缚、溃散或死亡。按 [ADVERSARY_STATE_LIFECYCLE_AUDIT.md](./ADVERSARY_STATE_LIFECYCLE_AUDIT.md) 区分重新激活、重组、召回、Evolution、Phase Change 与对象阶段。

- 被击败后先检查以 Defeated / 最后 HP 为触发条件的 Reaction 与 Evolution，再更新实体状态。
- 只应用卡面明确写出的恢复与清除：例如 Spellbound Armor 只恢复 2 HP；Skeleton Warrior 明确清除 HP，但没有写清 Stress；Spectral Captain 召回盟友时明确清除 HP 与 Stress。
- Evolution 同一敌人在同一场景中最多触发一次。Evolution 是单独的状态改变机制，不是 Action / Reaction / Passive 之外的第四种普通 Feature 类型。
- Phase Change 卡面通常标为 Reaction；不要自动套用 Evolution 的一次/场景限制或状态清除规则。
- 复归、召回或转阶只有在卡面明确写明时才立即获得 Spotlight；随后仍需检查新 Spotlight 的所有触发器。
- 新敌人、替换 Stat Block 与对象阶段必须同步更新状态表，不能让已被替换的旧实体继续行动或触发。
