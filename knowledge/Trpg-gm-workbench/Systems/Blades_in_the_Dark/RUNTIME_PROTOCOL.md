# Blades in the Dark｜Runtime Protocol

> system_id: blades_in_the_dark  
> 适用范围：按当前 Campaign 的 SYSTEM_BINDING 与 campaign-specific RULE_ADOPTION 调用。旧 Campaign 的 Deep Cuts 适配不得外溢。  
> 本文件负责把系统规则连接到一次具体桌面的运行状态；具体规则数值与效果以 Rule_Reference/CORE_RULES_RUNTIME.md 和 Campaign 锁定版本原文为准。

## 运行摘编

锁定当前 Campaign 的规则采用范围。按 Free Play、Score Setup、Engagement、Score、结算与 Downtime 的实际变化推进。目标、方法、Position、Effect 和原始结果取权威记录。资源与阵营状态按事件更新，扩展只在已采用时生效。

## 1. 目标与边界

### 1.1 本地规则优先（强制）
- 规则问题、状态裁定与装备查询，先读取当前 Campaign Binding 指定版本，再查本仓库对应的 `Rule_Reference`、Runtime Manual、角色卡与战役文件；如完整规则正文保存在用户私人资料库，优先通过本地文件检索核对。
- **不得把外部网页搜索作为默认规则检索方式。** 只有本地资料确实缺失、版本/勘误需要确认，或玩家明确要求外部研究时，才查询已登记的官方来源；不能因为外部网页更容易检索就绕过本地库。
- 规则已在本地整理的，不重复从网页生成另一套摘要；如发现本地摘要缺漏或错误，直接修正仓库的单一来源并补充索引。


本协议是运行时的阶段与状态接口；实际主持行为以 [GM_SKILL.md](./GM_SKILL.md) 为主。GM Skill 负责“如何带团”，本协议负责“当前处于什么阶段、哪些状态需要更新、何时调用规则”。不要把本协议执行成逐项机械清单。

- 系统规则只有在 Campaign Binding 锁定本系统后才可正式执行。
- 运行阶段由 Free Play、Score、Downtime 循环组成。
- 规则按触发调用；常规叙事不逐轮检查全部机制。
- PC、Crew、Faction、Cohort 与 Clock 是不同实体，不得混成单一资源总表。
- 规则和世界状态的所有变化都要有可追溯事件依据。
- 不把本协议变成复杂模拟器；只维护对游戏选择和后果有意义的状态。

## 2. 一次性 Preflight 与运行时锁

新 Campaign / 新 Session 开始前确认：

1. Campaign Binding 的 system_id = blades_in_the_dark。
2. 规则版本明确，中文 SRD 修订号或官方规则版次有记录。
3. 已确认本桌采用的术语表、可选扩展与设定资料来源。
4. 读取当前 Campaign README 与其声明的 Campaign-specific Preflight / Experience Scope / Character Runtime。若有专属体验约束或人物表演 Runtime，用其约束本桌；已核验、仍有效的内容随会话复用。
5. 从当前有效 Campaign Runtime / Campaign State 及近端有效事件确定运行模式、阶段与当前 Score。开局材料中的状态和值用于初始化；已有运行记录时，按通用 [Runtime Control §13.2–§13.5](../../GM_Training/07_RUNTIME_CONTROL_PROTOCOL.md#132-续团快照的最低字段) 恢复。未开团时，按本战役的开始授权办理。
6. 读取与当前行动有关的角色、Crew、活跃派系与项目钟。恢复会话先取当前快照及其后受影响的事件；再补本场缺失或已变化的权威片段。

锁定快照。以下示例已核实为无独立模组、无活动 Score 的 Free Play。实际 `phase` 取 `NOT_STARTED`、`FREE_PLAY`、`SCORE` 或 `DOWNTIME` 中与有效状态一致的单一值。模组和活动 Score 的 ID 用实际 ID 字符串；`null` 表示已核实无对应对象。快照的可选列表和未核验字段按 [系统 Preflight §G](./PREFLIGHT.md#g-session-启动快照) 处理。

```yaml
active_system:
  system_id: blades_in_the_dark
  ruleset_version: "<exact selected version>"
  campaign_id: "<campaign_id>"
  module_id: null
runtime:
  phase: FREE_PLAY
  current_score_id: null
```

同一 Session 中不得静默切换规则版本。若版本/来源缺失或冲突，只暂停依赖该规则的裁定，不冻结无关互动。

先分派规则覆盖，再用 §13.1 快速处理骰前信息。《灰烬与欠账》读取 §14 与其 Binding 列明的模块；Campaign 02（DOSKVOL_02_NEW_CREW）读取自身 RULE_ADOPTION.md，不加载旧 Campaign 的 §14 单人特例；其余战役由各自绑定的核心原文和获准桌规决定。特例只覆盖它声明的子机制，Engagement、未替换的 Downtime 等继续各走自己的条款。

## 3. 最小持久化状态

### 3.1 PC State

每名 PC 保存：
- Playbook、Heritage、Background、Vice、Vice Purveyor、Friend/Rival；
- 12 项 Action Rating、三组 Attribute；
- Stress、Trauma、Harm、Armor / Heavy / Special Armor 使用格；
- Healing Clock；
- Playbook/Attribute XP；
- Stash；
- 当前 Score 的 Load 与本次声明携带物品。

### 3.2 Crew State

Crew 保存：
- Type、Tier、Hold、Rep、Turf、Claims（含每个 Claim 的控制者、位置、生效收益）；
- Reputation、Lair、Hunting Grounds、Favored Operation；
- 起始升级选择、Crew Type 专属升级、Claim Map 路径与当前持有节点；
- Crew Special Abilities、Upgrades；
- Coin / Vault、Heat、Wanted Level；
- 各 Faction Status；
- Cohorts（类型、Quality/Scale、Edges/Flaws、伤害状态）。

### 3.3 World / Faction State

只需保存对当前 Campaign 有意义的：
- 相关 Faction 的 Tier、Status、Hold、Claims、目标和项目钟；
- 重要 NPC 的目标、偏好手段、资源、关系和当前可用状态；
- 公开地点、障碍、威胁、任务窗口和已确立事实。

每个 Faction 不必都有项目钟；只有当一个目标有阶段变化或时间压力时才建立钟。

### 3.4 Score State

当前 Score 保存：
- 目标、委托人/来源、目标对象和地点；
- Plan、Detail、每名 PC Load；
- Engagement Roll 的骰池与结果；
- 当前障碍、活跃时钟、PC/NPC 状态变化；
- 已确定但尚未结算的 Payoff、Heat、Entanglements；
- Score 结束原因（完成、失败、放弃或其他）。

## 4. Free Play Runtime

**触发**：尚未进入 Score，PC 在城市/社区/组织内部自由活动。

流程：
1. 让玩家说清想做什么；使用角色目标和 NPC 目标推进场景。
2. 如果是常识或对角色可直接获知的信息，直接回答。
3. 在 Free Play 中遇到需要专门设计的普通局面，可直接用 [持续冒险 §3.5](../../GM_Training/CONTINUOUS_ADVENTURE_RUNTIME.md#35-遭遇是持续局势不是单次行动题)；调查或操作空间时按其 §3.8。获取信息时先给出角色可直接获知的内容。《灰烬与欠账》按 [Deep Cuts v1.0 运行手册](./Rule_Reference/DEEP_CUTS_V1_RUNTIME.md) §1.10 分流；其余战役按绑定版本的 Gather Information 和行动流程处理。
4. NPC 或派系的行动须有既有动机、机会、权限、资源和游戏内时间。已建立的事务到了行动窗口、条件实际改变，或重新接触时需要衔接此人的状态，就按 [Character Simulation §6.1、§6.4](../../GM_Training/CHARACTER_SIMULATION_SKILL.md) 核算相关的 L3 事务，玩家无须问起或派工。根据实际条件与适用裁定落实执行、受阻、推迟、改做别的或放弃；仍在计划中的事只保留触发条件。实际结果若影响下一次行动或判断，按原流程更新现有状态或事件中的相关部分，避免重复结算。

   对 PC 只呈现他此刻能观察、获告或介入的相关结果。地点、物件或人物的时间安排有了变化，可以直接从变化接着演。玩家主动留意的普通细节可以展开；无人要继续的日常可以安静结束。谈话停顿与现实等待不推进离场事务。只有达到下一项的机会条件，才处理机会或 Score。
5. **主动识别机会。** 在任务或 Downtime 收束、自然过场或相关事务的触发条件改变时，先沿用玩家现有目标。只有当前目标需要可行动入口、已有后果形成新机会，或某个相关人物/派系的条件实际改变时，优先查看直接相关的少量状态或事件。若有可追求目标、可见入口和可信的时机，调用 [SCORE_DESIGN_SKILL.md §2.0](./SCORE_DESIGN_SKILL.md) 或复用本会话已核验的同节内容，形成轻量 Opportunity Seed。没有相关变化和入口时直接继续 Free Play；曾被拒绝或忽略的机会等前提实质改变再考虑。
   - Seed 只保留来源、时机、当前利害、可接触的入口与主要风险。可以自然露出，是否追求由玩家决定。
   - 玩家选择一个具体 Score 目标后按 §5 扩展；主动找上门的危险按实际行动响应，是否进入 Score 仍由 §5 的触发和本桌规则决定。

Free Play 不强制每个对话都掷骰，也不要求玩家在接到任务前先完成一套“任务准备清单”。主动生成机会不等于强迫玩家接单：可以没有新机会；可以只呈现一个正在发生的局势；玩家也可以拒绝、忽略或提出自己的目标。未被玩家选择的机会保持为潜在局势，不自动成为当前 Score 或 Campaign CANON。主动机会扫描属于 GM 的内部判断，不代表需要向玩家呈现事件；若扫描没有发现与当前局势存在实际因果联系的变化或机会，就不产生新的叙事内容。

## 4-A. Crew / Claim 经营触发

**新建 Campaign / 新建 Crew 时**，按 [Crew Claims & Startup Reference](./Rule_Reference/CREW_CLAIMS_AND_STARTUP_REFERENCE.md) 完整执行 Crew Creation；《灰烬与欠账》还需调用 Campaign 专用 [CREW_RUNTIME_QUICK_REFERENCE.md](./Campaigns/DOSKVOL_01_ASH_AND_DEBTS/Operations/CREW_RUNTIME_QUICK_REFERENCE.md) 与 [CREW_CREATION_WORKSHEET.md](./Campaigns/DOSKVOL_01_ASH_AND_DEBTS/Operations/CREW_CREATION_WORKSHEET.md)。起始的区域势力关系、升级影响派系、Favorite Contact 关系必须写入 Faction Status；不能只填 Crew Tier / Coin 就结束建档。

**准备 Preferred Operation 时**，若目标位于 Crew 自己的 Hunting Grounds 且业务类型吻合：
- Gather Information +1d；
- 免费获得一个用于该 Score 准备的额外 Downtime Activity。
这个奖励须与普通 Downtime Activity 预算分开记账，不能挪给无关项目。

**声明夺取 Claim 时**，按 Claim Map 确认节点和路径，识别原控制 Faction，建立一次 Score。成功后记录 Claim 移交、Faction Status 改变及新收益；失去 Claim 或 Lair 时同步撤销收益。

## 5. Score Setup → Engagement

**触发**：玩家决定让 PC / 当前组织执行一个具体任务目标；尚未成立 Crew 时，独立行动者同样可以进入 Score。

按顺序：
1. 明确 Score 目标与成功标准。
2. 玩家选择 Plan 类型；Detail 只需具体到足以说明角色打算如何介入。若关键 Detail 确实未知、且会影响行动是否可行或 Engagement，玩家可以选择 Gather Information；不要求先把所有细节查清。
3. 玩家给出 Detail。GM 只追问会影响 Engagement 或实际行动的缺失事实；若现有信息已足够形成合理计划，直接继续。Flashback 保留给行动中补充此前准备。
4. 每名 PC 按绑定版本选 Load。《灰烬与欠账》调用 §14 的 Load 覆盖与[标准物品及 Load 速查](./Rule_Reference/STANDARD_ITEMS_AND_LOAD_REFERENCE.md)。其他战役按其锁定版本的 Load 程序核验可携带物品及护甲。
5. GM 评估主要优势/劣势，进行 Engagement Roll。
6. Engagement Roll 按当前绑定的核心版本建立开场局势。《灰烬与欠账》后续适用本文件 §6；开场局势可能改变实际呈现的威胁，由当时的虚构与规则决定。

重要约束：
- 不要求玩家把每个步骤、路线和应急方案都事前讲完。
- Engagement Roll 已经解决“如何接近目标”和起始情势；掷完不能再把镜头退回漫长的接近过程。
- Engagement 决定起始局势。后续危险行动采用战役锁定的行动规则。
- 玩家可在障碍出现后提出 Flashback，补充此前合理的准备。
- Engagement 后直接进入第一个真正有意义的遭遇。若接近过程没有独立决策价值，不再演出重复的接近、手续或调查。
- 玩家已经拥有足够信息采取行动时，直接进入行动；未知信息可以在遭遇中通过行动、交易或承担风险继续获得。
- 具体体验按 [行动体验与 Scope 节奏偏好](./INVESTIGATION_PACING_GUIDANCE.md) 执行。

## 5.1 长任务与多 Scope 运行

父级长任务是持续目标的记录，不是一场无限延长的 Score。只有阶段拥有独立即时目标、主要障碍或可改变后续条件的结果时，才建立独立子 Scope / Score。

**子 Scope 运行：**
1. 读取父级长任务当前状态与已发生事实。
2. 确认本阶段即时目标和成功标准；不要把父级总体目标强行塞进本次成功标准。
3. 只准备本阶段会影响玩家决策的行动者、障碍、信息、风险和杠杆。
4. 按正常 Score Setup 进行 Plan + Detail + Load + Engagement。
5. 通过遭遇与行动解决本阶段目标；玩家改变方法时更新局势，不维护旧方案。
6. 关闭子 Scope 后，正常执行 Score Closeout，并把结果写回父级长任务状态。
7. 根据虚构时间与 Campaign Binding 处理 Downtime，再决定是否进入下一 Scope 或回到 Free Play。

**父级状态只记录：** 总体目标、当前阶段、跨阶段持续的行动者/压力、已经改变的条件、下一阶段可能出现的入口。不要提前写完整章节树，也不要把未发生的后续阶段写成既定事实。

**禁止过度拆分：** 同一行动中的普通连续障碍、单场交涉中的多个来回、同一地点里自然连续的行动，通常留在当前 Score；不要为每个遭遇重复 Engagement、Payoff 或 Downtime。拆分依据是即时目标与阶段性结果是否独立，不是场景数量。

## 6. Score Action Loop｜Deep Cuts Threat Dice

本节仅供已在 Binding 中启用 Threat Dice 的《灰烬与欠账》使用。危险行动统一调用 [Deep Cuts v1.0 运行手册](./Rule_Reference/DEEP_CUTS_V1_RUNTIME.md) §1。未启用 Threat Dice 的基础战役从 [Core Rules Runtime](./Rule_Reference/CORE_RULES_RUNTIME.md) 定位当下适用的 Action Roll、Resistance 与 Teamwork。

每次重要行动：
1. 玩家说明目标与实际方法；由玩家选择匹配的 Action。
2. GM 先描述行动预计效果，再逐项公开所有可能威胁与后果。
3. 玩家可改变方法、请求协助、提出额外威胁换取 +1d，或接受代价型魔鬼交易。
4. 骰池 = Action rating + 合法奖励骰 + 每个额外威胁的 1d；零骰沿用 V1.3 的 2d6 取低规则。
5. 掷骰后为每个威胁分配一个骰面：6 避免，4–5 减轻或逼迫自我避免，1–3 承受或逼迫自我减轻。
6. 逼迫自我使用与后果对应的 Attribute 组骰池，按 Deep Cuts 结果支付 0–3 Stress；护甲与逼迫自我对同一后果不重复完整结算。
7. 兑现行动效果与所有未避免威胁，更新 Stress、Harm、Clock、Heat、物品、关系、时间、地点等状态。
8. 共同描述现场变化并交还玩家主动权。

只有结果本身确实值得判定时才加入“失败威胁”；默认行动效果会兑现。无风险、无障碍的行动直接叙述，不掷骰。

### 6.1 Threat event record

重要行动的最小记录：
- action_id / scene_id；
- PC / NPC / Cohort；
- goal 与实际方法 / Action；
- 预先说明的行动效果；
- 每项 Threat（内容、严重程度、来源）；
- Dice pool 来源（Action dots、合法奖励骰、额外 Threat、Blade）；
- Roll result 与分配给各 Threat 的骰面；
- Push Yourself 的 Attribute、骰面与 Stress 成本；
- Armor / Harm / Clock / Heat / 物品 / 关系等实际变化；
- 是否获得或消耗 Blade；
- 世界状态影响与玩家可见信息。

普通、无后果的小互动不需要创建事件记录。

### 6.2 Score 中的 Flashback / Teamwork

- Flashback 继续按核心 V1.3 处理；只在玩家提出或当前局势确实需要时处理，不要每一行动主动提示。
- 团队合作按 Deep Cuts v1.0 §1.11 的协助、掩护、同步处理，不再机械套用旧版固定协助成本与 Group Action 流程。
- 若角色确实通过独立行动提前创造优势，可以叙述并按实际威胁/代价处理；不要把旧版 Setup Action 当作每次协作的强制前置。

### 6.3 Score close conditions

任务目标完成、行动明确失败、PC 放弃任务，或当前局势已到必须结束的点时，关闭 Score。关闭后按固定结算顺序继续。

## 7. Score Closeout

固定顺序：

1. **Payoff**：按实际任务结果、目标 Tier、是否低调、组织能力与任务收益结算 Rep/Coin。
2. **Heat**：确定基础曝光与修正项；写入 Crew Heat。
3. **Wanted Level**：Heat 达 9 时提升 Wanted，并清除/结转 Heat。
4. **Entanglements**：按 Heat/Wanted 查表掷骰，并确定事件如何落到世界。
5. **Downtime**：按 Campaign Binding 决定本次活动窗口是完整、压缩还是因局势连续而暂不开放活动；不得由 GM 临时改变预算。按 V1.3 核心规则书基准：普通 Armor / Heavy Armor 在下一次 Score 选择 Load 时恢复；Playbook Special Armor 按能力文本在 Downtime 开始时恢复。不得把两种恢复时点混为一谈，详见 [R-005](./Rule_Reference/RULE_ISSUES.md#r-005resistance-与-armor-的时序)。
6. **NPC/Faction Downtime**：只在经过的虚构时间、行动窗口与既有机会足以支持时，推动当前相关派系的计划和项目钟，选择合理的 1–2 个行动；若 Score 后直接连续进入下一 Scope，没有可用时间或行动机会，则不因执行了 Score Closeout 就强行推进派系行动。立即触发的反应仍按其实际因果处理。
7. 保存新的 Crew、PC、Faction、Clock 与 Score history 状态。

每个步骤完成后标记已完成。恢复上下文时，不重新执行已提交的 Payoff/Heat/Entanglements；只补完尚未完成的步骤。

## 8. Downtime Runtime

**触发**：Score 结算后进入 Downtime。

执行：
1. 为每名 PC 分配正式活动次数：通常 2；War 时 1。若当前 Campaign Binding 明确启用压缩 Downtime 适配，则按该绑定提供的活动窗口执行（例如每名 PC 仅 1 项标准活动）；不得由 GM 临时自行减少活动数。
2. 玩家逐项选择活动；每项先确认可行的方法和必要前提。
3. 朋友/联系人帮助时 +1d。
4. 完成对应骰型和结果。
5. 需要时花 Coin 提升结果档位。
6. 记录 Coin/Rep 支出、Stress、Harm、Heat、项目钟、资源或能力状态变化。
7. 正式活动次数用完后，仍可继续普通 Free Play 行动。
8. 处理本轮相关 L3、NPC/Faction 世界行动（见第 9 节及 Campaign Downtime Runtime），并更新其造成的关系、资源与局势变化。
9. Downtime 结束前，先检查当前任务是否仍有未解决阶段，以及玩家是否已表达继续意向；有明确继续意向时优先准备该阶段，尚未决定时只呈现现有待办方向。当前任务已关闭时，转用 [§4 的机会扫描](#4-free-play-runtime)，只把玩家角色有资格察觉的内容带入 Free Play。
10. 若 PC 拥有 Ritual / Alchemist / Artificer / Strange Methods 等能力，只有在对应仪式、发明或打造事件触发时才加载 [ARCANE_AND_CRAFTING_RUNTIME.md](./Rule_Reference/ARCANE_AND_CRAFTING_RUNTIME.md)。

**Downtime 窗口校准：**
- 有足够虚构时间、且局势允许休整时，使用 Campaign 绑定的完整活动预算。
- 时间有限但仍有短暂间隔时，只有在 Campaign Binding 明确批准压缩适配后，才使用其规定的较短活动预算；活动本身的可行性、骰型、Coin 成本和结果仍按原规则处理。
- 不得因为长任务尚未结束就跳过本来合理的 Downtime；也不得为了执行完整流程而凭空制造休整时间。
- Payoff、Heat、Wanted、Entanglements 等 Score Closeout 项目照常结算；压缩的只是 Downtime 活动窗口，不是整段结算。

Downtime Activity 选择项：
- Acquire Asset；
- Long-Term Project；
- Recover；
- Reduce Heat；
- Train；
- Indulge Vice。

不要把普通社交、访友、散步、调查等活动误算成有限 Downtime Activity；只有上述清单中的活动计入次数，具体以规则文本为准。

## 9. NPC / Faction 的世界推进

使用低成本、目标驱动的推进方式：
- 每个重要 NPC 有自己的目标、偏好行动方法和当前资源/关系。
- 每个关注中的 Faction 有目标、可用手段、对其他派系的关系及必要的项目钟。
- Downtime 时，只推进本阶段与玩家处境相关的派系；每个关注派系选择 1–2 个符合其目标、资源与机会的行动。
- 不确定派系项目钟推进量时，以派系 Tier 为基础 Trait 作 Fortune Roll：1–3 推进 1 格、4/5 推进 2 格、6 推进 3 格、Critical 推进 5 格；骰池按阻力/机会调整。
- 被暂时忽略的派系可在重新进入焦点时补做若干阶段的合理追赶，不必每轮后台模拟。
- 任何行动都必须满足派系目标、资源、机会及当前世界状态。
- 通过联系人、朋友、Vice purveyor 或可观察事件，把玩家有资格知道的变化传达给他们。

## 10. Ability / Arcane Dispatch

- Action、Resistance、Cohort、Score、Downtime、Session 结算触发能力时，只检查当前 PC/Crew 已拥有能力；查 [ABILITY_RUNTIME_MATRIX.md](./Rule_Reference/ABILITY_RUNTIME_MATRIX.md) 的 Trigger / Scope / Cost / Reset。
- Ritual、Magnitude、发明、打造、改造与炼金品使用事件，查 [ARCANE_AND_CRAFTING_RUNTIME.md](./Rule_Reference/ARCANE_AND_CRAFTING_RUNTIME.md)。
- 不在每次发言时扫描全部能力或完整超自然手册；只在对应事件触发时加载。

## 11. 未知规则与错误恢复

出现规则不确定时：
1. 锁定本 Campaign 的规则版本与对应 Rule ID。
2. 查本地 Rule_Reference 与私人 SRD 镜像。
3. 若本地条文存在翻译冲突/缺口，再回查已登记的官方来源。
4. 标记 SOURCE / TABLE ADAPTATION / GM INTERPRETATION / UNKNOWN。
5. 只暂停依赖该规则的裁定；其他不相关行动继续。
6. 将新问题登记到 Rule_Reference/RULE_ISSUES.md。

不得用别的系统的相似规则替代未知条款。

## 12. GM 行为调用

- Free Play：从 PC 正在做的事和当前可感知的局面继续。按 §4 区分普通活动、实际变化和可追求的机会。有明确新机会时接原有调度；安静收工、等人和闲谈都能自然结束。
- **Scope 调度：** 机会沿用 §4；玩家选择 Score 目标后走 §5，阶段是否独立按 §5.1。已发生且会改变下一行动的结果进入同一局势的状态差分或父级长任务；脱离当前目标的机会保留为潜在入口。
- Score：聚焦当前遭遇与玩家行动；一次行动处理一个有意义的目标及其风险，不拆成无意义的微动作。调查与信息收集为行动提供方向，不应成为默认主循环。
- 长任务：按独立目标拆成多个子 Scope；每个子 Scope 正常进入和关闭 Score，阶段之间按虚构时间及 Campaign Binding 处理 Downtime。
- 《灰烬与欠账》每次 Threat Roll 前：按 Deep Cuts 检查目标、实际方法、预期效果与所有威胁；不得掷后补写威胁。
- 骰后：落实成果与后果，把改变写回当前状态，并交还玩家主动权。
- 场景节奏：普通过程快切；重要关系、选择、危险和角色表达拉近镜头。不要用规则流程填满没有戏剧意义的空白。
- 不预写 Score 结局，不为制造剧情而强行改变骰子结果或 NPC 动机。

## 13. 性能边界

- 新 Campaign / 新 Session：执行一次 Preflight，读取当前快照与需要的规则锚点。
- 同一活动对话：复用已核验版本、PC/Crew Snapshot 和已知规则；不重复扫描全目录。
- 普通行动：不重读全部规则文件。
- 触发某项规则：只调用该 Rule ID；涉及装备/Load 时直接使用 [STANDARD_ITEMS_AND_LOAD_REFERENCE.md](./Rule_Reference/STANDARD_ITEMS_AND_LOAD_REFERENCE.md)，不得凭记忆临时重建装备表。
- 高风险、版本冲突、不可逆后果：回查该条完整规则及特殊能力。
- 只记录对选择、结果、关系或持续世界状态有影响的变化；不为每句台词或轻微动作建立账本。


### 13.1 掷骰前置处理快路径｜所有阶段适用

本节优化的是**叙事开始前的规则与计算准备**，不是要求缩短骰后叙事。重要结果、人物反应、后果和场景变化仍按正常节奏呈现，不为追求速度而略过。

- **先分流，再计算**：根据当前虚构和 Campaign 规则，先确定是否需要掷骰及应使用的骰型/程序。安全、显而易见或已由既定事实决定的行动直接处理；不得为了“有游戏感”强行掷骰。
- **复用已恢复的数据**：优先使用本 Session 已核验的角色卡、能力、装备、资源和 Runtime Snapshot。数据已在当前上下文且没有变化时，不重读人物卡、不重新核账；只有数据缺失、冲突、已变化或高影响规则不确定时才回查权威来源。
- **一次性完成骰前计算**：在内部一次确定适用 Action/Attribute、骰池、合法奖励骰、能力/装备修正、零骰处理及其他规则条件。不要把逐项查找、心算和重复确认过程暴露成多轮对话；不得为了省步骤省略真实适用的修正。
- **只向玩家呈现必要信息**：简洁说明所用行动/骰型、骰池，以及规则要求玩家在掷骰前知道的效果、风险、威胁、代价和可选应对。若缺少的信息会实质改变行动方法或玩家是否承担风险，只问一个必要问题；其余情况直接继续。
- **严格遵守当前战役规则覆盖**：先走 §2 的行动程序分派。《灰烬与欠账》的危险行动用 Threat Dice；无直接危险的不确定事项、Push Yourself、Downtime 分别按本桌对应程序处理。
- **掷骰呈现保持简洁可核验**：给出骰池、骰面与规则所需的结果分配/成本即可；不必展示冗长的后台算式或重复解释已熟悉的规则。
- **骰后叙事不压缩**：计算快不等于叙事快。根据场景重要性正常呈现角色感知、人物反应、后果和环境变化，并保留玩家接手行动的空间。

这是一条常驻运行约束，不要求每次掷骰显示检查清单，也不建立额外台账或测试步骤。

## 14. Campaign 规则覆盖｜Deep Cuts v1.0

《灰烬与欠账》已启用 [Deep Cuts v1.0 运行手册](./Rule_Reference/DEEP_CUTS_V1_RUNTIME.md) 中的 Threat Dice、Harm、Trauma（战役适配）与 Load 模块。本文第 6 节是唯一有效的危险行动流程；文中其他历史性 Action Roll / Resistance Roll 描述仅用于理解 V1.3 基础规则，不可在本 Campaign 运行时调用。

伤害不再自动施加旧版固定 -1d / Reduced Effect；只有符合情境的伤害牵动才产生麻烦。负载不再使用 Light / Normal / Heavy / Encumbered 档位。创伤恢复按个性化长期项目处理；奥兰死亡关联偏执计数受 Campaign 特别规则保护。
