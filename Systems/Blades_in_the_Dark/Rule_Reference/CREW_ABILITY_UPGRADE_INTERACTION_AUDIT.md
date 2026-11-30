# Blades in the Dark｜Crew Ability × Upgrade × Claim 交互审计

> 基准：中文《暗夜刀锋》V1.3 / 英文 Full Player's Kit v8.2。  
> 本文是运行时交互审计与测试设计，不替代 Crew Sheet 卡面。它把已整理的 Crew Ability、通用/专属 Upgrade、Claims 放在同一事件流程中检查。  
> 规则摘要来源：[ABILITY_RUNTIME_MATRIX.md](./ABILITY_RUNTIME_MATRIX.md)、[CREW_CLAIMS_AND_STARTUP_REFERENCE.md](./CREW_CLAIMS_AND_STARTUP_REFERENCE.md)、[PLAYBOOKS_AND_CREW_REFERENCE.md](./PLAYBOOKS_AND_CREW_REFERENCE.md)。  
> 只有实际拥有的能力、升级和 Claim 才参与运行；未购买的选项不加载。

## 1. 审计原则

1. **先确认事件，再加载修正。** 先判断这是 PC Action Roll、Cohort 行动、Engagement、Payoff、Downtime Activity、Tier Advancement，还是被动 Claim 收益。
2. **修正对象必须一致。** +1d、+1 Effect、Quality、Scale、Rep、Turf、Coin 折扣、资源许可不是同一种收益，不能互换。
3. **同一骰池上的独立修正可以并存，除非文本限定或规则明确排斥。** 例如能力与 Claim 都明确加到同一次 Acquire Asset Roll 时，分别记录来源后合并；但 PC 的 Action bonus 不自动加给 Cohort Fortune Roll。
4. **特殊能力的明文例外优先于一般创建规则。** 例如 Blood Brothers 免费给予 Thugs Type、Hooked 以新增 Flaw 换 Quality、Like Part of the Family 创建车辆 Cohort。
5. **被动收益也有状态门槛。** Claim 必须仍由 Crew 持有；Lair 被夺走期间所有 Claims 收益暂停。War、Heat、地点、Score 类型等条件仍按各自文本检查。
6. **不做递归触发。** “每当 Crew 获得 Rep”类效果按原始 Rep 获得事件结算一次；该能力产生的奖励 Rep 不再次触发自身。
7. **不把同名概念混成同一状态。** Turf Claim、Hawkers Accord 的 Turf 计数、Bravos Fiends 的 Wanted-as-Turf 仅在其文本授权范围内使用；它们不自动生成 Turf 地点或 Claim。

## 2. 直接交互矩阵

| 交互组 | 组合 | 运行裁定 | 主要防错点 |
|---|---|---|---|
| Tier / Coin | Patron + Tier Advancement | Patron 将 Tier 晋升的 Coin 成本减半；按晋升规则先确定正常成本，再应用折扣 | 不折扣 Cohort 替换、普通 Upgrade、Claim Score 或其他 Coin 支出 |
| Tier / Turf | Fiends + Wanted Level | Bravos 可按能力把 Wanted Level 计入 Tier 晋升所需 Turf；Wanted Level 上限 4，最低 Rep 成本仍为 6 | 不因此获得 Turf Claim、街区控制或 Turf 上的 Claim 地点收益 |
| Tier / Turf | Hawkers Accord + +3 Faction Status | 最多三个 +3 Status 关系按能力规定计作 Turf，服务于其明确写出的晋升计算 | 不是实际夺取 Turf Claim；Status 降至 +3 以下时失去对应计数；不自动扩张 Market 或产生 Turf 地点 |
| Cohort / Type | Blood Brothers + Cohort Upgrade | 所有 Cohorts 免费获得 Thugs Type；原本已有 Thugs 的 Cohort 按能力文本获得额外 Type | 这是 Crew Ability 的特殊免费授予，不消耗常规增加 Type 的 2 Upgrade boxes；若原本已有 Thugs，能力明确允许再增加一种 Type，因此可能突破 Cohort 通常最多两种 Type 的限制；记录实际 Type，不能凭空复制质量或规模 |
| Cohort / Scale | Blood Brothers + Barracks Claim | Bravos 的 Cohort 因 Blood Brothers 获得 Thugs 后，符合条件的 Thugs Cohort 可应用 Barracks 的 +1 Scale | 先确认 Claim 有效且 Cohort 确有 Thugs Type；Scale 不等于 Quality |
| Cohort / Scale | Cloister / Training Rooms + 对应 Cohort | Cloister 对 Adepts Cohort +1 Scale；Training Rooms 对 Skulks Cohort +1 Scale | 只作用于指定 Type；不增加 Quality、不增加 Type，也不作用于其他 Cohort |
| Cohort / Quality | Hooked + Gang Cohort | 为 Gang 增加 Savage、Unreliable 或 Wild Flaw 之一，换取 +1 Quality | 能力特例；不得再额外要求按常规配平增加 Edge；记录所选 Flaw 与能力来源 |
| Cohort / Dice Pool / Scale | Elite Cohort Upgrade + Claim Scale | Elite 对应 Type 的 Cohort 在执行该 Type 相关行动时 +1d；Claim 的 +1 Scale 仍独立作用于符合 Type 的 Cohort | Elite 的 +1d 不是 +1 Quality；Claim 的 +1 Scale 也不是 Quality；三者分别记录 |
| Cohort / 行动 | Zealotry + Cohort Type / Edge | Cohort 对信仰敌人行动时，按 Zealotry 获得 +1d；Type 匹配、Quality、Scale、Edge/Flaw 另按对应行动规则处理 | +1d 只在敌人确属信仰敌人时生效；不能泛化为所有 Cohort 行动 |
| Cohort / Downtime | All Hands + Cohort | Downtime 中指定一个 Cohort 替 Crew 执行 Acquire Asset、Reduce Heat 或 Long-Term Project | 这是能力授予的额外 Cohort 工作权限；不等于 PC 多获得一个 Downtime Activity，也不自动继承 PC 的 Action bonus |
| Vehicle / Cohort | Like Part of the Family + Reavers | 指定 Vehicle 成为 Quality = Crew Tier +1 的 Cohort；Reavers 再按其文本强化车辆冲突中的伤害/速度效果并赋予 Armor | 车辆 Cohort 的 Quality 与车辆 Armor 分开记录；不得将 Armor 视为 Cohort Harm 等级或 PC Armor |
| Downtime / Heat | High Society / Just Passing Through + Slippery | 前两者按各自文本在 Downtime 减少 Heat；Slippery 只在其明确列出的 Crew Reduce Heat 掷骰上 +1d | 自动减 Heat 不产生骰池；只有实际进行符合条件的 Reduce Heat Roll 才加骰 |
| Downtime / Activities | Calculating + Training Upgrade | Calculating 增加一个 Downtime Activity；若将该活动用于合格 Training，Training Upgrade 再按其文本增加 XP | 额外 Activity 不自动变成 XP；必须明确分配到 Training |
| Downtime / Cohort | War Dogs + All Hands | War Dogs 在 War 状态下保留其规定的 PC Downtime Activities；All Hands 仍按其自身权限安排 Cohort 活动 | Cohort 活动不替代 PC 活动；War Dogs 不会自动增加 All Hands 次数 |
| Downtime / Claim | Claims 被动收益 + War | War 的影响按 War 规则处理；War Dogs 不自动豁免 Score Heat +1 或产生 Coin 的 Claim 收入减半；仍持有且 Lair 正常的 Claim 依各自文本生效 | War 不自动关闭 Claims；Lair 被夺走才会暂停全部 Claims 收益 |
| Heat / Score | Crow's Veil + Cover Operation Claim | Crow's Veil 排除“因杀人本身产生的额外 Heat”；Cover Operation 按每次 Score 的固定数值降低 Heat | 先按来源计算 Heat，再应用固定减 Heat；Crow's Veil 不免除暴露、混乱、尸体、火灾等其他 Heat 来源 |
| Heat / Score | No Traces + Cover Operation | Cover Operation 降低 Score Heat；No Traces 的安静 Score Rep 与 Downtime 结束时 0 Heat 奖励分别检查 | 不把 Cover Operation 的减 Heat 当成“安静 Score”；No Traces 的安静条件仍需满足 |
| Rep / Score | Victim Trophies + Leverage | Victim Trophies 依 Claim 每次 Score +1 Rep；若 Crew 同时拥有 Leverage，原始 Rep 收益事件再触发 Leverage 的 +1 Rep | Leverage 奖励不再次触发 Leverage；逐项记账，避免无限循环 |
| Rep / Score | No Traces + Leverage | No Traces 按其条件给予安静 Score 的 Rep；该次 Crew Rep 获得事件触发 Leverage | 不把 No Traces 的 Downtime 结束 +1 Rep 与 Score Rep 混为同一时点；若都发生，各自独立结算 |
| Payoff / Asset | Pack Rats + Warehouse Claim | 若 Crew 拥有 Pack Rats 且 Warehouse Claim 的 Acquire Asset +1d 适用，两项可同时修正同一次 Acquire Asset Roll | 先确认 Claim 持有、Lair 有效及行动符合 Claim；不能把骰池奖励应用于自动获得的资产 |
| Payoff / Coin | Claim Payoff + Crew Ability | Claim 的 +2 Coin 等 Payoff 收益与能力产生的 Rep/Heat/Engagement 修正分别结算 | Coin 收益不是 Rep；Crew Coin 不自动成为 PC Coin 或 Stash |
| Engagement | Predators / Door Kickers / Second Story + Claim Engagement | 能力与 Claim 若分别明确适用于同一次 Engagement Roll，可同时计入 | 必须逐一满足计划类型、目标与地点条件；不得把 +1d 移到 Score 中任意行动骰 |
| Healing | Anointed / Physicker + Infirmary Claim | 若同一治疗骰同时满足各来源条件，分别适用对应 +1d | Anointed 只针对超自然伤害；Physicker 作用于 Crew PC 的治疗处置骰；Infirmary 按 Claim 地点/收益文本 |
| Action Rating | Crew Action Ability + Mastery | Crew Ability 提供的 Action Rating 加点与 Mastery 的上限解锁是不同规则层 | Crew Ability 自身的 +1 rating 仍遵守其最高 3 的文本；Mastery 不会把该能力改写成 +1d |

## 3. 六种 Crew 的重点交互风险

### Assassins
- **Crow's Veil × Cover Operation × No Traces**：三者分别处理杀人 Heat、每次 Score 固定减 Heat、安静 Score 的 Rep / Downtime 结束时 0 Heat 奖励。不能把它们压缩成一个“潜行任务免 Heat”效果。
- **Victim Trophies × Leverage（若通过 Veteran 等合法方式取得）**：Rep 增益可形成组合；Leverage 按原始 Rep 事件触发一次，不递归。
- **Training Rooms × Skulks**：是 Scale 增益，不是 Quality 或免费 Cohort Type。

### Bravos
- **Blood Brothers × Barracks**：免费 Thugs Type 使 Barracks 的 +1 Scale 更容易兑现；需逐个 Cohort 检查类型。
- **War Dogs**：仅在 Crew 与相关派系处于 War（-3）时触发；其保留 Hold 与 Downtime Activity 的具体效果按能力文本，不扩展为免除 War 的其他代价。
- **Fiends**：Wanted-as-Turf 是 Tier 晋升计算特例，不是实际领土。

### Cult
- **Zealotry × Cloister**：Adepts Cohort 同时可能获得对信仰敌人的 +1d 与 +1 Scale；前者是特定目标骰池修正，后者是规模。
- **Anointed × Sacred Nexus / Infirmary**：治疗骰的多个来源可在条件同时满足时并用；不能把超自然治疗加骰套给普通伤害。
- **Ancient Obelisk × Sealed in Blood**：一个降低奥术力量/仪式相关 Stress 成本，另一个按合格人类献祭降低一次仪式成本；逐项检查成本对象与触发事件，不把折扣跨到普通 Push 或其他 Stress 支出。

### Hawkers
- **Accord × Turf Claims**：虚拟 Turf 计数与实际 Turf Claim 分开记录。失去 +3 Status 时重新计算 Accord 贡献。
- **Hooked × Gang**：能力以新增 Flaw 换 Quality，是对 Cohort 常规创建/升级结构的明确特例；必须记录 Flaw 代价。
- **High Society × Cover Operation / 自动减 Heat Claim**：被动减 Heat 与 Reduce Heat 掷骰分开处理，不能虚构额外骰池。

### Smugglers
- **Like Part of the Family × Reavers × Fleet**：车辆 Cohort 的 Quality、车辆 Armor、车辆行动效果、Fleet 载具权限分别记录。不能将其合并成一个笼统的“载具更强”数值。
- **All Hands**：Cohort 代 Crew 做 Downtime 工作，不意味着 PC 多一个活动；Cohort 的结果仍按 Cohort 规则与任务风险解释。
- **Leverage**：每次 Crew 获得 Rep 时增加 Rep；与任何 Rep Claim/能力的组合必须防止递归。

### Shadows
- **Pack Rats × Warehouse**：都明确指向 Acquire Asset Roll 时可并用；不作用于其他 Downtime Roll。
- **Slippery × Informants / Lookouts 等 Claim**：只有 Claim 与能力明确作用于同一个掷骰、且位置/目标条件成立时才并用；Crew Reduce Heat 的 +1d 不能挪给其他角色的行动。
- **Synchronized**：改变 Group Action 中多个不同 PC 的多个 6 的判定；不改变 Cohort Fortune Roll，也不把同一 PC 的多个骰当作多个参与者的 6。

## 4. 状态与结算顺序

### Score 前
1. 确认本次 Score 类型、目标、地点、计划方式与参与 PC/Cohort。
2. 检查当前 Crew 已拥有的 Ability、Claim 与 Upgrade。
3. 检查 Engagement 专属修正（计划类型、目标、地点）。
4. 确认 War、Lair 状态、Claim 控制权及任何限次资源。

### Score 后
1. 先计算基础 Rep、Coin、Heat 与 Wanted 变化。
2. 应用触发于“每次 Score”或“Crew 获得 Rep”的能力/Claim。
3. 处理固定减 Heat、条件奖励与派系关系变化。
4. 对每个来源单独记账；不得重复触发或把未来 Downtime 条件提前兑现。

### Downtime
1. 确认 War 状态与可用 PC Downtime Activities。
2. 结算能力授予的额外活动、Cohort 工作权限和被动 Claim 收益，分别记账。
3. 只有实际进行的合格 Roll 才应用 +1d / +1 Effect；自动收益不创建掷骰。
4. 处理 Cohort 恢复、Special Armor 恢复、Training XP、Reduce Heat、Claim 收入。
5. Downtime 结束时再检查明确写为“at the end of Downtime”的触发。

### Crew Advancement
1. 先确定本次 Advance 的选项：Crew Ability 或 Upgrade boxes。
2. 若选择 Tier Advancement，按 Tier、Hold、Rep、Turf / 特例计数判断资格。
3. 计算标准 Coin 成本，再应用 Patron 等明确折扣。
4. 记录新增能力/升级生效时点；不得追溯修改已经完成的 Score。
5. 更新 Claim Map、Cohort、Faction Status、Coin/Vault 与 Crew State。

## 5. 回归测试清单

以下是设计用例；完成实际逐项运行后才能标记 PASS。

| ID | 输入情境 | 预期检查 |
|---|---|---|
| CAI-01 | Patron Crew 晋升 Tier | 只对 Tier 晋升成本减半，不折扣其他花费 |
| CAI-02 | Bravos + Fiends + Wanted 2 | Tier 计算可按能力计 Turf；无实际 Turf Claim 产生 |
| CAI-03 | Hawkers Accord 三个 +3 Status | 计入上限 3；任一 Status 降至 +2 后重新计算 |
| CAI-04 | Bravos Blood Brothers + Barracks | Thugs Cohort 获得 Scale；非 Thugs 不获得；已有 Thugs 的 Cohort 可因 Blood Brothers 获得第三种 Type |
| CAI-05 | Cult Adepts + Cloister + Zealotry | Scale 与对信仰敌人 +1d 分别应用 |
| CAI-06 | Hawkers Hooked 对 Gang 使用 | 记录指定 Flaw 与 +1 Quality，不额外套用常规配平 |
| CAI-07 | Smugglers Vehicle Cohort + Reavers | Quality、Armor、伤害/速度效果分开记录 |
| CAI-08 | Spider Calculating 的额外活动分配 Training | 活动数 +1；只有选择 Training 才取得升级的额外 XP |
| CAI-09 | War Dogs 与 All Hands 同时拥有 | PC 活动预算与 Cohort 工作权限分开记录 |
| CAI-10 | Crow's Veil + Cover Operation | 杀人本身 Heat 与固定减 Heat 分别计算 |
| CAI-11 | No Traces + Cover Operation | 安静 Score 条件独立判断，不因减 Heat 自动满足 |
| CAI-12 | Victim Trophies + Leverage | 原始 Rep 收益触发 Leverage 一次，不递归 |
| CAI-13 | Pack Rats + Warehouse | 同一合格 Acquire Asset Roll 可同时获得 +1d |
| CAI-14 | Anointed + Infirmary | 仅在超自然伤害治疗且 Claim 条件成立时叠加 |
| CAI-15 | Lair 被夺走但 Crew 保留其他 Claims | 所有 Claim 收益暂停；恢复 Lair 后仅恢复仍持有的 Claims |
| CAI-16 | PC Action Rating Crew Ability + Mastery | 区分能力加点、Rating 上限与骰池 +1d |
| CAI-17 | Slippery + Hagfish Farm | 杀戮 Score 后以 Downtime Reduce Heat 时，两项 +1d 指向同一掷骰；不满足杀戮条件则 Hagfish Farm 不生效 |
| CAI-18 | Cohort 使用独立 Fortune Roll，PC 同时拥有 Action bonus | PC Action bonus 不转移给 Cohort |
| CAI-19 | Bravos Crew Ability 在建团时选择 | 对应 Action Rating +1 可突破角色创建时 2 点上限，但仍不超过能力自身 max 3；Mastery 后续另行解锁 4 |
| CAI-20 | Bravos War Dogs 在 War 中拥有 Coin Claim | War Dogs 保留 Hold / PC Downtime Activities，但不取消 Claim Coin 收入减半或 Score Heat +1 |

## 6. 仍需按具体卡面复核的边界

- Veteran 能力的可选来源与所选能力正文：按当前 Crew Sheet、角色卡与版本记录核对；不得仅凭目录摘要判定合法性。
- Elite Cohort、车辆 Armor、特殊 Rigging 与 Crew 专属升级的具体数值/次数：建团或购买时回查对应 Crew Sheet，不以本矩阵替代卡面。
- Claim Map 的实际连线路径、Claim 位置与地图外 Claim 的难度：按采用版本的地图与场景事实处理。
- 当某个 Ability / Claim 的原文未明确说明可否对同一掷骰叠加时，先检查它们是否作用于同一对象、同一时点和同一骰池；若仍有版本/文本歧义，登记规则疑点，不临场创造通用叠加规则。

## 7. 执行记录与验收状态

| 项目 | 结果 | 说明 |
|---|---|---|
| 文档级交叉审计 | PASS | 对照 V1.3 Crew Ability、Upgrade 与六类 Claim Map 摘要；发现并修正 Action Rating 起始上限例外、Blood Brothers 三 Type 例外、Elite Cohort +1d 等边界 |
| 交互用例设计 | 20 项 | CAI-01 至 CAI-20 |
| 同会话人工场景推演 | 20/20 PASS | 对每项输入条件、触发时点、收益对象、排除项和状态更新进行逻辑追踪；不是自动化规则引擎执行 |
| 自动化规则引擎验证 | NOT RUN | 当前系统没有覆盖这些能力交互的完整规则引擎 |
| 真人实战验证 | NOT RUN | 尚未在真实 Campaign 中购买并运行这些能力/Claims |

**20/20 PASS 的口径是人工场景推演与规则一致性检查，不等同于自动化测试或真人实战。** 与既有 Crew Runtime Regression 的 41 项人工场景检查分开统计，不合并成同类自动化测试。

## Campaign Overlay｜Deep Cuts v1.0（仅《灰烬与欠账》）

本审计表中的 Action Roll / Resistance Roll 分类仍适用于核心 V1.3 基础规则。若用于《灰烬与欠账》：
- PC 危险行动改为 Threat Dice；所有原本作用于 Action Roll 的骰池修正，按原触发条件转为 Threat Dice 修正。
- 原本作用于 Resistance Roll 的骰池修正，按原触发条件转为对应 Push Yourself 修正。
- Special Armor 若被能力允许用于 Push Yourself，勾选后获得能力允许的一项正常 Push 收益，不承受 Stress，也不掷该次 Push 骰。
- Load 相关升级按 Deep Cuts 负载风格重新核对，Mule 与装配的当前数值见 [PLAYBOOKS_AND_CREW_REFERENCE.md](./PLAYBOOKS_AND_CREW_REFERENCE.md) 的 Campaign Overlay。
- Crew 尚未成立前，不授予任何 Crew Ability、Upgrade、Claim 或 Cohort 资源。
