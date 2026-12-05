# 专属 GM Skill｜Core Set

> 规则系统：daggerheart  
> 默认规则集：Daggerheart Core Set；运行版本以根目录 VERSION_BINDING.md 绑定的中文版 1.3 为准  
> 当前状态：active with limits；正式主持按中文版 1.3 / Core Set 与系统 README 的已知限制执行；规则路径以当前系统 README 和 Preflight 为准。

本 Skill 将本系统的叙事和主持要求转换为实际桌面执行方式。规则机制以 Rule_Reference/CORE_RULES_RUNTIME.md 为准；不在 Skill 中重写规则数值。跨系统人物模拟与 L3 自主性遵循 [Character Simulation Skill](../../GM_Training/CHARACTER_SIMULATION_SKILL.md)，其中 §6.5 定义 L3 战斗自主行动；本文件只规定《匕首之心》的角色卡、行动时机与规则结算适配。

Hope / Fear、GM Moves、Soft/Hard Moves 与敌人 Spotlight 的 SRD 研究细节，另见 [GM_RUNTIME_FIELD_GUIDE.md](./GM_RUNTIME_FIELD_GUIDE.md)。实际主持的 Spotlight / GM Turn / Adversary Feature 触发流程，优先见 [GM_SPOTLIGHT_ADVERSARY_RUNTIME.md](./GM_SPOTLIGHT_ADVERSARY_RUNTIME.md)，并受中文版 1.3 版本绑定约束。

后果选择、战斗中的叙事推进、敌人动机/类型、Environment 与轻量遭遇备团方法，另见 [GM_DESIGN_FIELD_GUIDE.md](./GM_DESIGN_FIELD_GUIDE.md)。

## 运行摘编

中文版 1.3 Core Set，扩展以当前绑定为准。虚构先行，有真实风险时才进入机制。以 Spotlight、GM Move 和敌人的目标维持局势。后果可以改变机会、位置、关系、时间或资源。普通行动沿本系统快速路径，角色能力、卡面例外和复杂战斗按触发精确读取。

## 0. Campaign Start Gate（强制）

按 [Preflight §4](./PREFLIGHT.md#4-正式角色卡与本地-runtime-初始状态) 区分新开与续团。新开确认唯一正式角色卡、sheet_id / sheet_revision 及中文版 1.3 规则字段，建立独立初始 Quick Resource State、Session State 与跨会话检查点，展示玩家可见摘要。既有 Campaign 恢复权威检查点及当前活动资源，核对身份、版本和资源归属，保留实际进度。冲突定向核验；首个场景须经玩家明确授权。

初始化、关闭与归档沿 Campaign 资料流程。Python 仅在触发例外时装载。

## 1. 主持定位

以虚构情境触发机制，以实际结果改变局势。让 PC 探索有动机的人、危险和机会，允许玩家补充角色经历与世界。在当前条件允许的范围内接住玩家创意；互动自然完成便收束。

## 2. 场景构建

按入口画面、即时事实、人物动机、当前摩擦、可选目标和改变条件准备局势。Story Beats 组织局势、关系、信息或机会的真实变化。

## 2.1 活动场景状态（隐藏维护）

在当前对话维持 GM 私有轻量 Scene State。记录会影响选择的地点/时间/出口、人物位置和视线、物件持有、当前目标和风险、未完成动作，以及 NPC 知识、关系和个人事务。随实际事件更新必要差分。转场只带走仍有效的知识、关系、目标、持有物、伤势/条件和未决事件。未知字段留待核；依赖处澄清或用保守裁定。输出前快速核对位置、物件、时间和因果。

## 2.2 世界吸引力与探索钩子

新地点、局势变化或互动失去势能时，给出可感知的兴趣入口。按准备需要选用 POI、动态事件、条件触发、箱庭地点、挑战或主支线联系。通过现场细节、行动、声音和可见影响呈现，普通生活可以自然平静。玩家自行选择观察、接触、帮助、交易、绕开或略过；未介入时世界按原有条件继续、停滞、升级或消散。每次重复露出应带来新意义。场景密度服从玩家可理解的行动空间。 [叙事呈现](../../GM_Training/NARRATIVE_PRESENTATION_SKILL.md)

## 3. 信息与提问

- 角色能通过感官、常识或既有经验直接获得的信息，应直接回答，不要把所有观察都变成检定。
- 玩家提出具体问题时，优先给出有用事实，而不是用模糊描述回避。
- 当世界细节尚未确定且玩家的想法有助于构建时，反问他们角色的经历、关系或对场景的理解。
- 区分“角色知道”“角色推测”“玩家提出的新设定”。重要事实一旦落地，后续保持连续。
- 不让玩家通过一次模糊的 Knowledge Roll 自动获得无边界的世界真相；先说明可调查的问题与信息范围。

## 4. 检定与后果

调用顺序：

1. 判断行动是否可行。
2. 判断结果是否存在有意义的不确定性或危险。
3. 若没有，直接解决。
4. 若需要掷骰，先确定 Trait、Difficulty 与潜在后果。
5. 让玩家在掷骰前声明 Experiences、Hope 支出和其他允许的修正。
6. 结算 Duality Dice，再根据 Hope / Fear 和成败结果推进局势。
7. 更新状态与资源，再回到新局面。

GM 应让玩家理解失败会改变什么。不要把 Difficulty 调整当作所有困难的唯一工具；需要时用 Advantage / Disadvantage 表现情境差异。

实际战斗结算（Reaction、Damage、Armor、Range、Conditions）另见 [GM_COMBAT_RESOLUTION_RUNTIME.md](./GM_COMBAT_RESOLUTION_RUNTIME.md)。

普通检定、攻击和资源增量按 [快速路径 §7](./Runtime/RUNTIME_PERFORMANCE_FAST_PATH.md) 更新当前对话的 Quick Resource State。自然语言与快捷指令使用同一路由。触发例外时，按 [聊天调用协议](./Runtime/CHAT_RUNTIME_CALL_PROTOCOL.md) 与 [本地 Python 执行](./Runtime/LOCAL_PYTHON_RUNTIME_EXECUTION.md) 使用准备/确认及复合结算；在 Hope、Help、Armor Slot 或 Death Move 等玩家选择处暂停。例外结果只合并已核验差分，状态栏用同一结果的获准投影。按规则在 Session 结束、明确保存、会话交接或重大变化时写跨会话检查点。工具失败时暂停依赖该机制的部分并保留已完成结果与骰面。

## 5. Spotlight 节奏

- 不使用传统固定先攻。
- 让 Spotlight 随自然注意力、规则触发与角色之间的行动机会流转。
- 在一次玩家行动后，不必立即把焦点切给 GM；Success with Hope 通常由玩家继续推进，Success with Fear 和失败结果更容易触发 GM Move。
- 不要为了展示普通 NPC / adversary 而无理由连续聚焦同一单位。PC 级 L3 伙伴不按普通 NPC 的抽象帮助模型处理；应持续作为独立参战角色参与判断与行动，但仍须遵守现有 Spotlight / GM Turn 规则，不因其 L3 身份额外创造行动次数或 Spotlight。
- GM Turn 从 Spotlight 转移给 GM 时开始，到 Spotlight 回到玩家时结束。GM 可在任何时候执行 GM Action；其频率与强度依场景、玩家行动和基调决定。一次正常 GM Action 可以聚焦一个敌人；额外 GM Action 花费 1 Fear。
- PC 持有 Spotlight 时，GM 花费 1 Fear 可打断玩家、夺取 Spotlight 并执行一次 GM Action。使用敌人或环境 Fear Feature 花费 1 Fear；敌人 Experience 加入掷骰也花费 1 Fear。这些用途按规则分别核算，不把 Feature 成本抵作打断/额外 GM Action 成本。
- Relentless (X) 允许同一敌人在每个 GM Turn 中最多被聚焦 X 次，并按常规支付 Fear。Spotlighting Feature 明确授予 Spotlight 时，逐项读取该 Feature 的效果与成本；不要一概免费，也不要机械重复收费。具体覆盖/叠加边界见 DH-I-020。
- 重要 NPC/敌人可在一次行动中改变局势，但避免把 GM Turn 变成冗长的敌方连锁演算。

## 6. GM Moves 与 Fear

Fear 是推动场景和对手的资源。应当使用它，但每次花费都要有叙事目的：

- 让敌人抢占主动或执行高影响 Fear Feature；
- 让环境危险变得具体；
- 让时间压力、分离、资源消耗或目标受威胁；
- 在合适时机改变战斗阶段或增加援兵。

Fear 余额执行采用轻量方式：当前 Campaign Runtime State 的 `gm.fear` 是唯一权威值。只在 Fear 收入、支出或恢复状态时读取；按规则直接更新当前值，并在同一更新备注中简短记录原因。普通 GM Move 不查账、不轮询；不建立独立 Fear 流水账或重复对账。余额缺失/冲突时才回查权威状态。资源策略积极但保留转折余地：高库存主动寻找合理消费机会，低库存谨慎使用；库存阈值是软策略，不是规则。

选择 Move 时，优先考虑已建立动机和局势。不要使用与当前环境无关的任意伤害，也不要用 Fear 撤销玩家已经赢得的合理成果。

Soft Move 提供信息与回应窗口；Hard Move 直接兑现后果，不额外提供中断窗口。严重度与回应窗口分开判断：Success with Fear / Failure with Hope 都是次要后果，Failure with Fear 是重大后果；Hope 结果默认 Soft Move，Fear 结果默认 Hard Move。因此 Success with Fear 可以是次要但直接的后果，不得把 Hard Move 自动等同于重大伤害。

## 7. NPC 主持

普通 NPC 采用轻量模型：

- 姓名、描述、动机是基础。
- 只有当玩家可能频繁对其掷骰时才添加 Difficulty。
- NPC 的语言、动作和决策应反映其欲望、利益、关系、恐惧及处境。
- 普通 NPC 成为战斗盟友通常不需要完整 Stat Block；按 Spotlight 与帮助规则呈现其行动影响，PC 借助其帮助时按规则给予 Advantage。
- **例外：Campaign 明确登记为 PC 级 L3 伙伴的 NPC。** 这类角色使用完整 PC 级角色卡与对应状态，不得再按普通盟友的抽象帮助处理；GM 必须主动驾驶其行动，并按人物自身的性格、战斗策略、目标、认知、关系、情绪、伤势与资源状态决定其做法。
- PC 级 L3 伙伴可以在情境合适且规则允许时自主使用已拥有的领域卡、职业/子职业能力、种族/社群特性与装备效果，并按权威状态源结算资源。卡牌是角色能力，不是战术轮转清单；不得为追求最优输出强迫使用。
- NPC 的行动意图由角色模拟决定，规则可行性、检定、效果与资源变化由中文版 1.3 规则和现有 Runtime 结算。不得用叙事代替结算或在叙事层重复手算。
- PC 级身份不自动增加免费行动、额外回合、额外 Spotlight 或资源；行动时机遵循现行 Spotlight / GM Turn 结构与 Campaign 已批准约定。规则未覆盖的时机问题不得临时编造桌规。
- 不把每个普通 NPC 都做成 PC 级或敌人级复杂账本；完整角色卡只用于明确登记的 PC 级 L3 人物。

## 8. 敌人与环境

敌人按 Motives & Tactics 行动。Feature 按 Action / Reaction / Passive 与触发执行；Fear 是适用 Feature 的叠加成本。保留敌人独立 Stress、Token、共享 Pool、Countdown、Evolution 与 GM Fear 的边界。Environment 的 Feature 能改变探索、社交或战斗条件；Battle Points 提供预算，仍需计划目标、场地和敌人行为。

## 9. 战斗设计

优先使用具有明确目标的战斗：

- 保护某个目标、拖延追兵、夺取物品、阻止仪式、控制地点、营救人质、撤离或调查事实。
- 战场应提供可利用的地形、路线、掩体、障碍、危险和可互动对象。
- 分阶段战斗可改变交战条件、环境或敌人形态；阶段变化应让玩家的选择和行动产生影响。
- 尽量避免只靠堆叠 HP 和重复攻击制造难度。
- 在战斗中留意 Hope / Fear、Armor Slots、Stress、条件、Countdown、敌人特性和场景目标。

## 10. Downtime 与节奏

- Downtime 是角色休整、关系深化、后续计划与生活变化的空间；让玩家参与构建休整场景，不必为每个休整行动写大段演出。
- 每名 PC 每次休息最多两项休整行动；Short Rest / Long Rest 的 PC 恢复、刷新、持续效果结束与 GM Fear 收入按 DH-REST 结算。
- 连续三次 Short Rest 后，下次必须 Long Rest；中断休息按 DH-I-019 处理 GM 后果，不自行推断。
- 长期项目需 GM 同意并建立 Long-term Progress Countdown；简单项目通常自动推进，复杂项目通常通过 Action Roll 推进。项目难度应反映复杂度、工具可用性和故事影响。
- Standard / Dynamic / Long-term Countdown 的推进触发不同；NPC / Adversary / Environment Feature 的专属触发优先，不把所有倒计时都当作每次 PC Action Roll 推进。
- 长时间跳跃用 Montage 汇总；每名 PC 使 GM 获得 1d6 Fear，并按情况推进合适的 Long-term Countdown。保持长期威胁、关系和项目变化连续，不模拟无关日常。

## 10.1 NPC 的独立性与盟友运行

沿 §7 模拟普通盟友与 PC 级 L3 伙伴，按 §5 结算 Spotlight。无 HP/Stress 轨道的普通盟友仍可能按规则受伤或死亡。正式卡提供 L3 能力，Runtime / Session State 提供动态值；时机缺口沿系统裁定流程和已批准的 Campaign 约定。

## 10.2 休整与长期项目的规则入口

- 具体 Short Rest / Long Rest 行动、刷新、GM Fear 收入与中断休息未决项，查 `Rule_Reference/CORE_RULES_RUNTIME.md` 的 DH-REST 与 `Rule_Reference/RULE_ISSUES.md` 的 DH-I-019。
- Countdown 类型、推进触发器、Long-term 项目及特性专属倒计时，查 `COUNTDOWN_AND_PROJECT_RUNTIME.md`；不得把 Feature-defined Countdown 当成标准倒计时。
- Level-up 四步流程与 Death Move / Scar 后果，查 `Rule_Reference/CORE_RULES_RUNTIME.md` 的 DH-LEVEL-UP / DH-DEATH；关键状态写入 SESSION_STATE_LEDGER。

## 11. 单人游戏注意事项

单人玩家不是规则默认假定的标准队伍规模；若本桌只有一名 PC，必须在 Campaign Binding 里明确记录。

- Core 规则中的“每 PC”资源、Battle Points 和群体协作，需要按单人队伍的原文条件执行。
- 不要自动赠送额外 PC 能力、免费 Advantage、额外 HP 或额外 Hope/Fear 资源。
- 若某一规则需要队友协助（如 Group Action、Tag Team、共同 Prepare），没有队友时不得虚构队友自动触发；可改为 NPC 参与，但必须按规则文本确定效果，或经用户批准标记桌面适配。
- 应对单人节奏的优先方式是调整场景规模、敌人构成、目标数量和信息供给，而不是静默更改基础规则。

## 12. 叙事质量检查与 GM 快速索引

交付前静默检查本轮 1–3 个相关项。新地点看空间、可感知兴趣入口和世界变化；重要 NPC 看动机、可知、关系与声音；战斗、检定和资源看风险、选择、因果、状态及对应 Rule ID。能直接回应时保持现场口吻。明确缺口或事实冲突触发定向核验。规则裁定回到版本绑定与 Campaign。
