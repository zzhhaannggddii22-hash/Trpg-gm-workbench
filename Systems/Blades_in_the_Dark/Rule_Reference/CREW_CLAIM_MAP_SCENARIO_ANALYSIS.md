# Blades in the Dark｜六类 Crew Claim Map 路线情景分析

> 规则基准：中文《暗夜刀锋》V1.3 / 英文 v8.2 Crew Sheets。  
> 原始地图核验：核心规则书 PDF 第 107、111、115、119、123、127 页（各 Crew 的 Claim Map）。  
> 本文是策略分析与模拟，不是规则原文，也不是对任何尚未成立 Crew 的预设。地图路径是默认成长路线；玩家可以选择其他 Claim，但偏离地图连接路径时需要额外调查/发现，且行动会更困难。 二次复核已按原始地图的实际连线修正直接邻接节点：Assassins 的 Victim Trophies 经 Turf 到达；Cult 的 Lair 直连 Sacred Nexus 而非 Sanctuary；Hawkers 的 Lair 直连 Local Graft 而非 Lookouts。  
> 规则摘要：[CREW_CLAIMS_AND_STARTUP_REFERENCE.md](./CREW_CLAIMS_AND_STARTUP_REFERENCE.md)。交互边界：[CREW_ABILITY_UPGRADE_INTERACTION_AUDIT.md](./CREW_ABILITY_UPGRADE_INTERACTION_AUDIT.md)。

## 1. 模拟口径

### 起始条件

六种 Crew 分别独立模拟，均从规则起始基线开始：
- Tier 0、Strong Hold、0 Rep、0 Turf、2 Coin；
- Lair 已建立，Vault 默认容量 4 Coin；
- 已完成该 Crew Type 的起始 Ability 与四项起始 Upgrade 选择，但具体可选项会因玩家选择而变化；
- 初始 Claims 为空（地图中央 Lair 是路线锚点，不是额外夺取的收益 Claim）。

每项 Claim 都需要通过一次 Score 夺取；成功后通常使原控制派系 Status -2，只有明确有敌对派系受益时才可能 +1。夺取 Turf Claim 才增加 Turf、降低 Crew 晋升所需 Rep；普通 Claim 不增加 Turf。所有收益都要求 Crew 持有 Claim 且 Lair 处于有效状态。

### 比较维度

- **早期现金流**：Claim 是否提供 Coin 收入或 Score Payoff 增益。
- **晋升效率**：Turf 对 Rep 阈值的降低，或直接增加 Rep。
- **行动效率**：Gather Information、Engagement、Acquire Asset、治疗等骰池收益。
- **组织能力**：Cohort Scale / 载具 / 领域扩张等。
- **代价与暴露**：夺取目标引发的派系冲突、Score 复杂度、收益适用条件。
- **主持负担**：是否需要追踪特殊对象、特定地点、供应链或状态条件。

## 2. 六类 Crew 的地图结构与首轮路线

### 2.1 Assassins｜刺客

<text>地图来源：核心规则书第 107 页。</text>

**Lair 直接邻接的首批方向**
- **Fixer（调解人）**：低阶层客户 Score Payoff +2 Coin。
- **Turf（地盘）**：左右各有一块；增加 Turf，降低晋升 Rep 阈值，并扩展 Hunting Grounds。
- **Envoy（特使）**：高阶层客户 Score Payoff +2 Coin。

**经 Turf 可继续取得**
- **Victim Trophies（尸首奖杯）**：持有期间每次后续 Score +1 Rep；夺取它的 Score 已在 Claim 转移前完成 Payoff，不追溯获得这 +1 Rep。

**模拟路线 A：成长导向**
1. Lair → Turf：先取得实际 Turf，降低未来晋升阈值并扩展 Hunting Grounds。
2. → Victim Trophies：之后的每次 Score +1 Rep；这是沿 Turf 连接的下一步，不是 Lair 直连 Claim。
3. → Cover Operation：每次 Score -2 Heat，适合高频行动、需要长期压低执法压力的路线。

**模拟路线 B：经济导向**
1. Lair → Fixer 或 Envoy：按目标层级与业务客户选择，提升对应 Score 的 Payoff。
2. → Turf：让长期晋升更容易。
3. → Vice Den / Protection Racket：Downtime 以 Tier Roll 减 Heat结算 Coin 收入，补充组织现金流。

**关键判断**
- Victim Trophies 是六类地图中最直接的“每次 Score Rep”型 Claim 之一；它的收益与 Turf 不同，前者加速声望积累，后者降低晋升门槛。
- 目标层级不同，Fixer / Envoy 的收益条件不同；不要把 +2 Coin 当作每次 Score 固定收入。
- Training Rooms 提供 Skulks Cohort +1 Scale；它不是初始必需项，只有确实拥有 Skulks Cohort 时才兑现。
- Hagfish Farm 的 +1d 依赖“涉及杀戮的 Score 后，以 Downtime Activity Reduce Heat”；它不是通用 Reduce Heat 加骰。

**路线结论**：刺客可以选择 Rep 或 Coin 两种早期 Claim 方向。Victim Trophies 在目标与自身同 Tier、Rep 增长较慢时更能缩短晋层周期；若目标普遍高于自身 Tier，Turf 已让 Rep 门槛降至 11，+1 Rep 未必能减少所需 Score 数，此时 Fixer / Envoy 的 +2 Coin Payoff 可能更有价值。

### 2.2 Bravos｜勇士

<text>地图来源：核心规则书第 111 页。</text>

**Lair 邻接的首批方向**
- **Terrorized Citizens（恐吓市民）**：Battle / Extortion Score Payoff +2 Coin。
- **Street Fence（街头销赃客）**：涉及底层目标的 Score Payoff +2 Coin。
- **Turf（地盘）**：增加 Turf。
- 进一步沿 Turf 路线可到达 **Barracks（兵营）**：Thugs Cohort +1 Scale。

**模拟路线 A：暴力收益**
1. Lair → Terrorized Citizens：若主要接 Battle / Extortion 业务，直接提升 Payoff。
2. → 第一块 Turf → 第二块 Turf → Barracks：Barracks 需要沿左上连接继续推进；第二块 Turf 也会再降低 1 点 Rep 晋升阈值。取得后与起始 Gang / Thugs Cohort 以及 Blood Brothers 的 Thugs Type 形成协同。
3. → Bluecoat Intimidation：每次 Score -2 Heat，减少暴力业务带来的执法压力。

**模拟路线 B：底层掠夺**
1. Lair → Street Fence：若主要针对底层目标，Score Payoff +2 Coin。
2. → Warehouses：Acquire Asset +1d，增强组织获取资产的稳定性。
3. → Turf / Protection Racket：兼顾晋升阈值和 Downtime 收入。

**关键判断**
- Bravos 的起始 Cohort 是 Gang / Thugs；若选择 Blood Brothers，Thugs Type 会被免费赋予所有 Cohort，已有 Thugs 的 Cohort 会获得额外 Type。规则原文还明确允许该能力突破 Cohort 通常最多两种 Type 的限制，因此可出现三 Type Cohort。
- Barracks 的 +1 Scale 只作用于有 Thugs Type 的 Cohort；Blood Brothers 会让这一 Claim 更容易兑现，但不会自动增加 Quality。
- War Dogs 是 Crew 处于 -3 War 时的强防御能力，避免失去 1 Hold，并保留 PC 两项 Downtime Activities；它不等于消除 War 的 Score Heat +1 或其他派系敌对行动。
- Terrorized Citizens / Street Fence 都是条件 Payoff，不是无条件的每 Score +2 Coin。

**路线结论**：Bravos 的地图把“战斗/勒索收入”“Thugs 规模”“压低 Heat”串成一条很清楚的组织路线。其核心优势是 Cohort 与领地协同，现金收益取决于实际 Score 目标类型。

### 2.3 Cult｜邪教

<text>地图来源：核心规则书第 115 页。</text>

**Lair 直接邻接的首批方向**
- **Offertory（献金）**：涉及超凡活动的 Score Payoff +2 Coin。
- **Turf（地盘）**：增加 Turf。
- **Sacred Nexus（神圣纽带）**：Healing Roll +1d。

**沿连接路径继续取得**
- Lair → Offertory → **Ancient Obelisk（远古方尖碑）**：使用神秘力量和举行仪式的 Stress 成本 -1。
- Lair → Sacred Nexus → **Sanctuary（圣殿）**：在该地点 Command / Sway +1d。

**模拟路线 A：仪式经济**
1. Lair → Offertory：当主要 Score 围绕超凡活动时，增加 Payoff。
2. → Ancient Obelisk：降低神秘力量 / 仪式 Stress 成本，属于长期、重复使用型收益。
3. → Ancient Tower：在地点内与神秘实体 Consort +1d，强化超自然关系与资源路线。

**模拟路线 B：信徒与场所**
1. Lair → Sacred Nexus：取得治疗 +1d 的地点收益。
2. → Sanctuary：沿底部连接取得 Command / Sway +1d 的地点收益。
3. 另一条组织路线可从 Lair → Turf → Vice Den → Cloister；Cloister 使 Adepts Cohort +1 Scale。

**关键判断**
- Cult 的领域是 Sacred Site，没有标准 Hunting Grounds 的建团付费流程和 Preferred Operation 免费 Downtime Activity。
- Ancient Obelisk 的 Stress 减免适用于其原文指定的神秘力量与仪式成本；不是所有 Stress 支出都减少。
- Cloister 提升 Adepts Cohort Scale；Zealotry 的 +1d 则只在 Cohort 对信仰敌人行动时生效，两者可在同一场景中分别发挥作用。
- Spirit Well 的 Attune +1d、Ancient Tower 的 Consort +1d、Sanctuary 的 Command / Sway +1d 都有地点限制。

**路线结论**：Cult 的地图围绕“超自然交易与仪式”“神圣地点”“信徒组织”展开。其高价值 Claim 多为地点或仪式相关的持续收益，主持时必须清楚记录地点、神明关系与触发条件。

### 2.4 Hawkers｜掮客

<text>地图来源：核心规则书第 119 页。</text>

**Lair 直接邻接的首批方向**
- **Local Graft（本地贿金）**：Show of Force / Socialize Score Payoff +2 Coin。
- **Turf（地盘）**：左右各有一块；增加实际 Turf。
- **Surplus Caches（盈余）**：Sale / Supply Score Payoff +2 Coin。

**沿 Turf 路线继续取得**
- **Lookouts（瞭望台）**：在 Crew 自己 Turf 上 Hunt / Survey +1d；它不是 Lair 的直接邻接节点。
- **Informants（眼线）**：Score Gather Information +1d。

**模拟路线 A：销售与供应**
1. Lair → Surplus Caches：主要从事 Sale / Supply 时提高 Payoff。
2. → Turf：增加真实 Turf，降低晋升门槛。
3. → Cover Operation：每次 Score -2 Heat，帮助维持销售网络不被执法压力吞没。

**模拟路线 B：市场情报**
1. Lair → Turf → Lookouts：在已拥有 Turf 上 Hunt / Survey +1d。
2. → Informants：Score Gather Information +1d。
3. → Foreign Market / Vice Den：建立 Downtime 收入来源。

**关键判断**
- Accord 可将最多三个 +3 Faction Status 关系视为 Turf；这与夺取实际 Turf Claim 不同。Status 降到 +3 以下时，相应计数失效。
- Lookouts 明确要求在 Crew 自己 Turf 上使用 Hunt / Survey；仅拥有 Accord 的虚拟 Turf 计数时，不应自动创造一个可供 Lookouts 使用的实际地点。
- Surplus Caches 的 +2 Coin 只适用于 Sale / Supply Score 的 Payoff。
- Hooked 使 Gang 增加一个指定 Flaw，以换取 +1 Quality；需记录代价，不是无条件强化。

**路线结论**：Hawkers 的核心是客户/供应链、市场扩张与派系关系。它比其他 Crew 更容易将组织关系转化为晋升资源，但 Accord 的虚拟 Turf 不应被主持成真实地理控制。

### 2.5 Shadows｜暗影

<text>地图来源：核心规则书第 123 页。</text>

**Lair 邻接的首批方向**
- **Loyal Fence（忠心销赃客）**：Burglary / Robbery Score Payoff +2 Coin。
- **Informants（眼线）**：Score Gather Information +1d。
- **Covert Drops（隐秘接头点）**：Espionage / Sabotage Score Payoff +2 Coin。
- **Turf（地盘）**：增加实际 Turf。

**模拟路线 A：情报到行动**
1. Lair → Informants：提高每次 Score 准备中 Gather Information 的骰池。
2. → Turf → Lookouts：在 Turf 上 Hunt / Survey +1d。
3. → Secret Pathways：Stealth Plan Engagement +1d。

**模拟路线 B：犯罪收益**
1. Lair → Loyal Fence：Burglary / Robbery Payoff +2 Coin。
2. → Covert Drops：Espionage / Sabotage Payoff +2 Coin。
3. → Gambling Den / Drug Den：Downtime Tier Roll 收入，形成稳定现金流。

**关键判断**
- Shadows 的 Pack Rats +1d 与 Warehouse Claim +1d 都指向 Acquire Asset Roll，满足条件时可叠加。
- Slippery 的 +1d 只作用于 Crew Reduce Heat Roll；它不会给自动减 Heat 或其他 Downtime Roll 增加骰子。
- Secret Pathways 加的是 Stealth Plan Engagement，不是 Score 中每次 Prowl Action Roll。
- Loyal Fence / Covert Drops 是不同犯罪类别的 Payoff 奖励，业务覆盖面可以互补。

**路线结论**：Shadows 的地图能把“情报准备 → 潜入交锋 → 赃物兑现”串成闭环，且首批 Claim 已经提供了三种不同类型的收益。对想要频繁切换 Burglary、Espionage、Robbery、Sabotage 的 Crew 来说，路线适配性很强。

### 2.6 Smugglers｜走私者

<text>地图来源：核心规则书第 127 页。</text>

**Lair 邻接的首批方向**
- **Luxury Fence（奢侈品销赃客）**：涉及上流社会的 Score Payoff +2 Coin。
- **Fleet（舰群车队）**：Cohort 也拥有载具；每组 Cohort 有一辆普通载具，Quality 等于 Crew Tier。
- **Turf（地盘）**：增加实际 Turf。
- 进一步可到达 **Warehouse（仓库）**：Acquire Asset +1d；**Secret Routes（秘密路线）**：Transport Plan Engagement +1d。

**模拟路线 A：运输网络**
1. Lair → Fleet：为各 Cohort 提供载具，扩大组织运输能力。
2. → Secret Routes：Transport Plan Engagement +1d。
3. → Cover Operation：每次 Score -2 Heat。

**模拟路线 B：高价值货物**
1. Lair → Luxury Fence：上流社会目标 Score Payoff +2 Coin。
2. → Warehouse：Acquire Asset +1d。
3. → Side Business / Vice Den：Downtime Tier Roll 收入。

**关键判断**
- Smugglers 的经营领域是 Cargo Category，偏好货物类别决定组织擅长的业务方向，不是 Hunting Grounds。
- Like Part of the Family 将一辆 Vehicle 变为 Quality = Crew Tier +1 的 Cohort；Fleet Claim 则让 Cohorts 获得载具。两者是不同的规则权限。
- Reavers 的载具 Armor 与载具冲突效果强化，必须独立记录；不把它当成 Cohort Quality 或 Cohort Harm。
- All Hands 允许一组 Cohort 在 Downtime 执行 Acquire Asset、Reduce Heat 或 Long-Term Project；它不增加 PC Downtime Activity。
- Warehouse 的 Acquire Asset +1d 可与 Pack Rats 组合（若通过合法方式取得该能力），但不能自动转化为永久资产。

**路线结论**：Smugglers 的地图明显强调载具、运输路线、货物来源与资产储存。若战役里频繁发生跨区/跨城运输，Fleet 与 Secret Routes 的收益会比单纯现金 Claim 更能改变行动方式。

## 3. 六种 Crew 的首轮选择比较

| Crew | 最直接的早期 Rep / 晋升收益 | 最直接的条件现金收益 | 最鲜明的组织能力协同 | 主要管理负担 |
|---|---|---|---|---|
| Assassins | Victim Trophies +1 Rep / Score；Turf 降阈值 | Fixer / Envoy +2 Coin Payoff；Vice Den / Protection Racket 收入 | Skulks Scale、Cover Operation、低调业务 | 客户层级、尸体处理、杀戮 Heat 例外 |
| Bravos | Turf 降阈值 | Terrorized Citizens / Street Fence +2 Coin | Blood Brothers + Thugs + Barracks Scale | Cohort Type/Scale、暴力带来的派系冲突 |
| Cult | Turf 降阈值 | Offertory +2 Coin（超凡活动） | Adepts + Cloister、仪式成本减免 | 地点、神明要求、仪式成本与超自然关系 |
| Hawkers | Turf + Accord 的 +3 Status 虚拟计数 | Surplus Caches +2 Coin（Sale/Supply） | Market、供应链、Lookouts、派系关系 | 产品、客户成瘾、Status 条件、Payoff 业务类型 |
| Shadows | Turf 降阈值 | Loyal Fence / Covert Drops +2 Coin | Informants → Secret Pathways | 计划类型、情报收益、赃物流向 |
| Smugglers | Turf 降阈值 | Luxury Fence +2 Coin（上流社会目标） | Vehicle / Fleet / Secret Routes | 货物类别、载具状态、路线与运输风险 |

## 4. 跨类型结论

六种 Crew 的前两次 Claim 与 Tier 0 → Tier 1 的统一现金流、Rep、Faction Status、Vault 容量压力测试，见 [Crew Tier 0 to Tier 1 Simulation](./CREW_TIER0_TO_TIER1_SIMULATION_2026-11-30.md)。本路线分析提供策略选择，模拟文档提供统一输入下的数字验算。

### 4.1 Claim 价值不是单一的“收益高低”

六类地图实际上提供了几种不同的成长资产：
- **晋升资产**：Turf，减少 Rep 晋升阈值。
- **现金资产**：直接提高指定 Score Payoff，或提供 Downtime Tier Roll 收入。
- **行动资产**：Gather Information、Engagement、Acquire Asset、特定地点 Action +1d。
- **组织资产**：Cohort Scale、载具、秘密路线、经营区域或神秘设施。
- **声望资产**：Assassins 的 Victim Trophies 直接增加 Rep。

比较 Claim 时应看它对 Crew 当前瓶颈的帮助，而非只看它是否直接给 Coin。

### 4.2 最值得优先测试的协同

1. Assassins：Victim Trophies 与 Turf 同时持有时，Rep 收益和晋升阈值分别生效。
2. Bravos：Blood Brothers 的 Thugs Type 与 Barracks Scale 形成直接协同；若已有 Elite Thugs，额外 +1d 仍需按 Cohort 任务类型适用。
3. Cult：Cloister Scale、Zealotry +1d、Ancient Obelisk Stress -1 分别作用于不同维度。
4. Hawkers：Accord 虚拟 Turf 与 Lookouts 的真实 Turf 地点条件必须分开验证。
5. Shadows：Informants 的 Gather Information +1d 与 Secret Pathways 的 Engagement +1d 能覆盖 Score 准备的不同阶段。
6. Smugglers：Fleet、Like Part of the Family、Reavers 与 Secret Routes 分别改变运输工具、Cohort 质量、车辆战斗能力和交锋骰。

### 4.3 单人运行时的主持建议

不为单人玩家增加额外 Crew 规则。主持层只需确保：
- Crew 选择与玩家决策由玩家本人作出；
- Cohort、车辆、Claim、派系是独立规则实体，不作为免费骰池；
- Claim Score 的目标和派系代价明确；
- 不因为单人玩家而降低 Claim 夺取难度或自动送出收益；
- 通过 NPC、派系和 Cohort 的独立行动，让 Crew 的组织成长能真实改变城市权力结构。

## 5. 地图来源与验收状态

官方 v8.2 Crew Sheet 地图来源：
- [Assassins Crew Sheet](https://bladesinthedark.com/sites/default/files/sheets/blades_sheets_v8_2_Assassins.pdf)
- [Bravos Crew Sheet](https://bladesinthedark.com/sites/default/files/sheets/blades_sheets_v8_2_Bravos.pdf)
- [Cult Crew Sheet](https://bladesinthedark.com/sites/default/files/sheets/blades_sheets_v8_2_Cult.pdf)
- [Hawkers Crew Sheet](https://bladesinthedark.com/sites/default/files/sheets/blades_sheets_v8_2_Hawkers.pdf)
- [Shadows Crew Sheet](https://bladesinthedark.com/sites/default/files/sheets/blades_sheets_v8_2_Shadows.pdf)
- [Smugglers Crew Sheet / Full Player's Kit](https://bladesinthedark.com/sites/default/files/blades_playerkit_v8_2.pdf)



- 六张 Crew Claim Map 已依据 V1.3 核心规则书图示与 Claim 效果文字完成结构核对。
- 六种 Crew 均完成从 Lair 邻接节点出发的首轮路线分析与两条示例成长路线。
- 本文没有替玩家选择 Crew Type、名称、Reputation、Lair、Ability、Upgrade 或首个 Claim。
- 本文中的路线是策略模拟，不代表最优解；实际夺取仍须依据当前派系控制者、Score 风险、Crew 业务与玩家偏好决定。
- 尚未执行实际 Campaign Claim Score，也未改变《灰烬与欠账》的战役状态。
