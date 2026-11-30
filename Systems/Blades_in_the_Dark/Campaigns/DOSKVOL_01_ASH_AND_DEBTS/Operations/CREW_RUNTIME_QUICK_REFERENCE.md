# Crew Runtime Quick Reference｜灰烬与欠账

> Campaign: 灰烬与欠账 / Doskvol  
> Rules:《暗夜刀锋》中文版 V1.3 / English v8.2  
> Status: SETUP_IN_PROGRESS（Agency 创建选择已确定；尚未正式激活）  
> 本文是运行速查，不替代 Crew Sheet 与核心规则原文；官方规则、战役约定与待确认事项分开标注。

## 0. 当前战役状态

- Agency 已进入创建阶段：Crew Type、Preferred Operation、Reputation、Lair 区域、Special Ability、四项升级、Favorite Contact 与主要派系 Status 已选定。
- Agency 创建选择已基本完成，尚未正式激活。Hunting Grounds 已确认：Charterhall 南侧—Charhollow 北缘交界处，约 3–4 个相邻街区；Cyphers 为局部控制派系。
- 初始账本：Tier 0、Strong Hold、Rep 0、Turf 0、Crew XP 0/8、Heat 0、Wanted 0、Claims 0、无 Cohort；Crew Coin 0，Vault 容量 4。
- 罗文、薇拉、莉莎仍是自主 L3 合作者；不自动转化为 Cohort 或免费骰池。
- Agency 自定义 Crew Type：[AGENCY_CREW_TYPE.md](./AGENCY_CREW_TYPE.md)；当前状态：[CREW_STATE.md](../CREW_STATE.md)。

## 1. 建团流程总览

按顺序完成；每一步先展示选择与规则后果，再由玩家决定。

| 顺序 | 项目 | 必须完成的记录 |
|---:|---|---|
| 1 | Crew Type | 从六类官方 Crew Type 中选择，或使用已建立的 Campaign Custom Agency；确认 XP Trigger、业务倾向、Crew Ability、升级与 Claim Map |
| 2 | Reputation & Lair | 初始声望；巢穴地点、类型、出入口与实际条件 |
| 3 | 经营领域 | 按 Crew Type 记录 Hunting Grounds / Sacred Site / Market / Cargo Category；只有标准 Hunting Grounds 执行区域控制派系付费与 Status 处理 |
| 4 | Preferred Operation / Category | 选择偏好活动或货物类别；不要把非 Hunting Grounds 领域误记为 Hunting Grounds |
| 5 | Crew Special Ability | 选择一项起始组织能力；核对触发、效果、成本、次数与例外 |
| 6 | Crew Upgrades | Crew Sheet 两项预选 + 玩家再选两项 = 四项起始升级；按 Cohort 创建规则处理 |
| 7 | Upgrade Faction Changes | 一个受益派系、一个受损派系；结算 Status 与可选 Coin 调整 |
| 8 | Favorite Contact | 选择联系人；确定友好派系与敌对派系，并结算 Status |
| 9 | Starting State Audit | 核对 Tier、Hold、Rep、Turf、Coin、Vault、Heat、Wanted、Claims、Lair、Cohorts、Status |
| 10 | Canonize | 玩家确认后更新 Crew Sheet、Campaign State、Faction Ledger 与关系记录 |

Tier 0 → Tier 1 六类路线与 Coin/Rep 模拟：[Crew Tier 0 to Tier 1 Simulation](../../../Rule_Reference/CREW_TIER0_TO_TIER1_SIMULATION_2026-11-30.md)。

Agency 自定义规则：[Agency Crew Type](./AGENCY_CREW_TYPE.md)；当前创建状态：[CREW_STATE.md](../CREW_STATE.md)。标准规则入口：[Crew Claims & Startup Reference](../../../Rule_Reference/CREW_CLAIMS_AND_STARTUP_REFERENCE.md)；能力触发与效果：[ABILITY_RUNTIME_MATRIX](../../../Rule_Reference/ABILITY_RUNTIME_MATRIX.md)；能力目录：[PLAYBOOKS_AND_CREW_REFERENCE](../../../Rule_Reference/PLAYBOOKS_AND_CREW_REFERENCE.md)；建团工作表：[Crew Creation Worksheet](./CREW_CREATION_WORKSHEET.md)。实际选项以锁定版本的 Crew Sheet 为准。 交互审计：[Crew Ability × Upgrade × Claim Audit](../../../Rule_Reference/CREW_ABILITY_UPGRADE_INTERACTION_AUDIT.md)。 六类地图策略分析：[Crew Claim Map Scenario Analysis](../../../Rule_Reference/CREW_CLAIM_MAP_SCENARIO_ANALYSIS.md)。

## 2. 官方 Crew Type 与 Campaign Custom Agency 快速比较

| 类型 | 核心业务倾向 | 经营领域 | 偏好活动 / 类别 | Crew XP Trigger |
|---|---|---|---|---|
| Assassins（刺客） | 暗杀、绑架、失踪、处理目标 | Hunting Grounds | Accident / Disappearance / Murder / Ransom | 成功造成事故、失踪、谋杀或绑票 |
| Bravos（勇士） | 武力、地盘、勒索、破坏 | Hunting Grounds | Battle / Extortion / Sabotage / Smash & Grab | 成功执行战斗、勒索、破坏或打砸抢 |
| Cult（邪教） | 奥术、仪式、神秘目标与崇拜 | Sacred Site | Acquisition / Augury / Consecration / Sacrifice | 推进神明宏愿，或在行动中展现其戒律 |
| Hawkers（掮客） | 商品、服务、供应、场所与社交网络 | Market | Sale / Supply / Show of Force / Socialize | 获得新供货来源、进行暗中销售，或获得新市场 |
| Smugglers（走私者） | 运输、违禁品、武器、乘客与异常货物 | Cargo Category | Arcane/Weird / Arms / Contraband / Passengers | 完成走私活动、获得新客户或新的货物来源 |
| Shadows（暗影） | 窃盗、潜入、情报、抢劫与破坏 | Market | Burglary / Espionage / Robbery / Sabotage | 成功行窃、谍报、抢劫或破坏 |
| Agency（Campaign Custom） | 调查、情报、追踪、寻人与专业秘密委托 | Hunting Grounds（自定义采用标准规则） | Investigation | 成功完成核心调查业务；挑战更高地位；发展声望；体现组织本质（详见 Agency Crew Type 第 6 节） |

Crew Type 定义常见业务与 XP 奖励框架，不是业务禁令；不限制 Crew 接其他类型的 Score。选择时比较：挣钱业务、行动风格（Ability/Upgrades）、城市痕迹（Reputation/Lair/经营领域）与 Claim Map 的长期发展。能力效果必须查实际卡面，不凭简介推测。

## 3. 建团时的 Coin 与派系关系

### 3.1 Hunting Grounds 控制派系

本节适用于 Assassins / Bravos 的标准 Hunting Grounds，以及明确采用该规则的 Campaign Custom Crew Type（本战役 Agency）。Cult 的 Sacred Site、Hawkers / Shadows 的 Market、Smugglers 的 Cargo Category 不自动套用此区域付费规则。

对标准 Hunting Grounds，先确定该区域当前由哪个派系控制，再由玩家选择一项：

| 选择 | Coin 成本 | 对该派系 Status |
|---|---:|---:|
| 支付活动空间 | 1 | 取得活动空间 |
| 付出更高代价换取友好关系 | 2 | +1 |
| 不付钱 | 0 | -1 |

这是 Crew Creation 的一次性选择，不是每轮租金。最终 Status 写入派系账本。

### 3.2 升级影响派系

依据玩家额外选择的两项起始升级，确定：
- 一个帮助 Crew 获得这些升级的派系：基础 +1 Status；支付 1 Coin 可提高为 +2。
- 一个因这些升级利益受损的派系：基础 -2 Status；支付 1 Coin 可缓和为 -1。

这是对两项玩家选择升级的建团关系结算，不要把 Crew Type 已预设的两项起始升级再重复计入一轮。派系选择必须由具体升级与利益关系支持；不能任意挑派系凑数。两项变化各结算一次。

### 3.3 Favorite Contact 关系

选择 Favorite Contact 后：
- 确定一个与其友好的派系：+1 Status；
- 确定一个与其敌对的派系：-1 Status；
- 玩家可选择这些派系是否会更关注该联系人：普通关注为 +1 / -1；更高关注则为 +2 / -2。此项不支付 Coin；不要与升级关系调整时可支付 1 Coin 的规则混淆。
- Contact 与 PC 的私人关系、Contact 与 Crew 的组织关系分开记录；Crew 不自动继承 PC 的私人关系。

## 3.3 六类 Crew 的起始领域与预设升级

| Crew Type | 起始经营领域 | 两项预设升级 |
|---|---|---|
| Assassins | Hunting Grounds | Training: Insight；Training: Resolve |
| Bravos | Hunting Grounds | Training: Prowess；Cohort：Gang / Thugs |
| Cult | Sacred Site | Training: Resolve；Cohort：Gang / Adepts |
| Hawkers | Market | Training: Resolve；Lair: Secure |
| Smugglers | Cargo Category | Training: Prowess；Vehicle：Boat 或 Carriage |
| Shadows | Market | Training: Prowess；Lair: Hidden |

这两项属于 Crew Sheet 的起始预设升级；玩家仍需另选两项，总计四项起始升级。Bravos / Cult 的起始 Cohort 需按 Cohort 规则补齐其余字段。具体英文名称与效果以所选 V1.3 Crew Sheet 为准。

## 4. 建团起始状态

标准起始基线（再按所选 Crew Sheet 明文核对）：

| 字段 | 起始值 |
|---|---:|
| Tier | 0 |
| Hold | Strong |
| Rep | 0 |
| Turf | 0 |
| Coin | 2 |
| Lair Vault Capacity | 4 Coin |
| Heat | 0（若锁定版本另有设置，以其为准） |
| Wanted Level | 0（若锁定版本另有设置，以其为准） |

- 起始升级总计四项：两项由 Crew Sheet 预选，两项由玩家选择。
- 起始 Crew Ability 一项。
- Lair、Hunting Grounds、Preferred Operation、Reputation、Favorite Contact 与 Faction Status 必须全部落档。
- Crew Coin 与 PC 个人 Coin、PC Stash 是不同账户。建团资金不得重复记入奥兰个人余额；但 Score Payoff 可分配给 PC，分配后的 Coin 仍可用于 Crew Tier Advancement，支付时记录出资账户即可，无须先存回 Crew Vault。PC Stash 仍不是 Coin，取现按锁定规则处理。
- 不要把整张 Crew 专属升级列表都当作免费升级；只记录实际拥有的项目。

## 5. Hunting Grounds / Preferred Operation 奖励

当且仅当 Score 同时满足：位于 Crew 自己的标准 Hunting Grounds，且业务类型符合所选 Preferred Operation，则：
1. 与该 Score 准备相关的 Gather Information Rolls +1d；
2. 获得一个免费的额外 Downtime Activity，且必须用于这次 Score 的准备。

该活动不能挪去治疗、训练、沉溺 Vice 等无关事项；单独记录，不占通常活动预算，也不等同于支付 1 Coin / 1 Rep 购买额外活动。此奖励不自动适用于 Sacred Site、Market 或 Cargo Category。取得 Turf 后，Assassins / Bravos 按规则扩大 Hunting Grounds 区域和/或业务类型；其他类型按其领域规则处理。

## 6. Crew 经营与成长速查

### 6.1 Tier / Hold / Rep / Turf

- Tier：组织资源、品质与影响力层级；也影响资产品质与 Cohort Quality/Scale。
- Hold：Strong / Weak，代表组织巩固当前地位的能力。
- Rep 轨基础 12；每片 Turf 使晋级所需 Rep -1，最多 6 片 Turf，最低阈值 6。Tier 0 对 Tier 1 目标完成成功 Score 时，基础 Rep 为 3（2 + 目标高 1 Tier）；每次 Score 后再检查当时已持有的 Claim，不能把刚夺取 Claim 的收益追溯到当前 Score。
- Rep 达阈值时：
  - Hold 为 Weak：恢复为 Strong，Rep 清零；
  - Hold 为 Strong：可支付新 Tier × 8 Coin 晋升 Tier；晋升后 Rep 清零、Hold 降为 Weak。
- Tier 不等于单纯人数；它同时关系到资产品质、Cohort 与组织地位。

### 6.2 Crew XP

每次 Session 结束，依据 Crew Type 的 XP Trigger 检查：
- 是否成功执行该组织擅长的业务；
- 是否面对比自身地位更强的挑战；
- 是否加强或发展组织声望；
- 是否表达组织目标、驱力、冲突或本质。

逐项说明证据，再结算 XP。Crew XP 轨填满后，按规则获得一项 Crew Special Ability 或两个 Upgrade boxes。每次 Crew Advance 后，每名 PC 获得 Stash = 当前 Crew Tier + 2（按锁定版本 Crew Sheet 核对）。

### 6.3 War 状态

派系 Status -3 = War。基础影响：
- 每次 Score Heat +1；
- Crew 暂时失去 1 Hold；若战前 Hold 为 Weak，可能暂时降低 Tier；War 结束后恢复战前 Tier；
- 每名 PC 每轮 Downtime 通常只有 1 项正式活动；
- 产生 Coin 的 Claims 收入减半，向下取整。收入型 Claim 按 Crew Tier 掷骰；Tier 0 是 0d，依核心规则掷 2d 取低值，不是自动 0 Coin。
- 只有明确 Crew Ability 覆盖的具体惩罚才可豁免；多个派系同时 War 时，逐项核对原文与已批准裁定，不自行推定同一惩罚叠加。

Status 不是好感度分数，而是派系会采取何种行动的规则状态。完整 -3 至 +3 行为定义查核心规则 §10。

## 7. Claims｜夺取与防守

### 7.1 夺取流程

1. 玩家指定目标 Claim。
2. GM 确认位置、收益、当前控制派系与可行路径。
3. 若目标不沿 Claim Map 的既定连接路线，先处理额外 Gather Information / 调查，建立发现路径。
4. 将夺取作为普通 Score：明确目标、对手、风险、路线与失败后果。
5. Score 成功后，Claim 转移给 Crew；原控制派系失去它。
6. 通常原控制派系 -2 Status；若明确有敌对派系从行动中受益，可对其 +1 Status。按实际事件与规则裁定，不自动给所有敌对派系加值。
7. 若夺取的是 Turf Claim，更新 Crew Turf 数量与 Rep 晋级阈值；普通 Claim 不自动增加 Turf。
8. 立即启用 Claim 收益，并记录来源事件。

Claim Map 是默认成长路线，不是禁止其他路径的硬边界；地图外特殊 Claim 可以存在，但需要额外发现和充分努力。

### 7.2 持有与失去

- Claim 收益仅在 Crew 持有期间生效。
- 失去 Claim 后收益立即停止；同步更新派系 Status 与控制者。
- 若 Lair 被夺走，Crew 暂时失去所有 Claims 收益；必须通过 Score 恢复原 Lair 或建立新 Lair。
- 敌对派系可能尝试夺回 Claim；是否防守、交易或反击由玩家选择。
- 每个 Claim 记录 ID、地点、原控制派系、当前控制者、收益、取得/失去事件与 Status 变化。

> 回归测试：[Crew Runtime Regression](../../../Testing/CREW_RUNTIME_REGRESSION.md)（41 个经营领域、Cohort、Claim、Tier 0 经济与 Claim Map 拓扑案例；人工场景追踪，非自动引擎测试）。

## 8. Cohort｜组织同伙

Cohort 是 Gang 或 Expert，不等于核心 PC/L3 伙伴。

| 类型 | Quality | Scale |
|---|---|---|
| Gang | 等于 Crew Tier | 等于 Crew Tier |
| Expert | Crew Tier +1 | 0（单人） |

- 新 Cohort 通常花费 2 个 Upgrade boxes。
- Gang 类型：Adepts / Rooks / Rovers / Skulks / Thugs；Expert 记录具体专长。
- 创建时选择 1–2 个 Edges，并选择相同数量 Flaws；按实际行为体现，不自动换算为通用骰池加成。
- **先核对 Type 是否匹配任务**：匹配时使用 Cohort Quality；不匹配时 Quality 视为 0。Gang 的 Type 从五类中选；Expert 记录具体专长领域。若有第二 Type，必须确实购买对应 Upgrade。
- **独立派遣**：Cohort 自行完成目标时，以适用的 Quality 作 Fortune Roll；结果结合目标难度、对手质量/规模与虚构判断成败及代价。不要把 Fortune Roll 的 1–3 / 4–5 / 6 / Critical 直接当成自动成功等级，必须解释结果对当前目标的意义。
- **PC 指挥**：PC 以 Command 进行 Threat Dice；按预先说明的行动效果与威胁处理，不把 Cohort 当作自动成功的额外骰池。
- **PC 与 Cohort 并肩行动**：PC 以对应 Action 掷 Threat Dice；Cohort 按其 Quality 与实际参与方式提供协助、掩护或同步支持。对手质量、规模与双方处境决定威胁内容和严重程度。
- Cohort 不能脱离虚构限制：任务超出其能力、Type 不匹配、规模不足或环境不利时，反映在其可提供的支援、威胁数量/严重程度或可行性上；不以“派出去”自动获得一次成功。
- Cohort Harm：Weakened（Effect 降低）→ Impaired（Quality -1）→ Broken（不能行动）→ Dead（摧毁）。
- Downtime 中 Cohort 通常自动恢复 1 级 Harm；PC 花 1 项 Downtime Activity 帮助时可恢复 2 级。
- 被摧毁的 Cohort 可替换：支付 Crew Tier + 2 Coin，并花 2 项 Downtime Activities 招募。

### 8.1 Cohort 创建与运行步骤

1. 确认 Crew 已实际拥有 Cohort Upgrade（新建一个 Cohort 通常花 2 个 Upgrade boxes）；不要把 Crew Type 的预设 Cohort 与后来额外招募的 Cohort 混为一笔。
2. 选择 Gang 或 Expert。Gang 从 Adepts / Rooks / Rovers / Skulks / Thugs 选 Type；Expert 写明具体专长。
3. 计算初始 Quality / Scale：Gang = Crew Tier / Crew Tier；Expert = Crew Tier +1 / 0。
4. 选择 1–2 个 Edge，并选择相同数量的 Flaw。它们是明确的行为特征，不是通用骰池修正。
5. 记录 Cohort 的名称、Types、Quality、Scale、Edges、Flaws 与当前 Harm。
6. 需要增加第二 Type 时，先确认支付 2 个 Upgrade boxes；通常最多两个 Type。只有明确能力允许突破时才例外。
7. 每次派遣先判定 Type 匹配，再选择独立派遣、PC 指挥或并肩行动的掷骰程序。
8. 结果若导致 Cohort 受伤，记录具体 Harm 等级及后续可用性；不得把 Cohort Harm 当作 PC Harm。

### 8.2 Cohort Downtime 恢复

- 每个 Downtime，若条件允许，每个 Cohort 自动恢复 1 级 Harm。
- PC 可额外花费 1 个 Downtime Activity 帮助一个 Cohort；该 Cohort 本次恢复 2 级 Harm，而不是 1 级。
- Harm 由高到低移除；若处于 Broken，恢复到可行动状态后才可重新派遣。
- 若 Cohort 已到 Dead / Destroyed，普通恢复不能将其复活；替换需 Crew Tier + 2 Coin 与 2 个 Downtime Activities。
- 替换完成后创建新 Cohort 记录；旧 Cohort 记录保留为历史，不覆盖旧伤害与事件。

## 9. Crew Coin / Vault / PC Stash

### 官方账户区分

- Crew Coin：组织流动资金。
- Crew Vault：组织金库容量；Lair 默认 4 Coin，Vault 升级后提高至 8，再到 16。
- PC Coin：个人流动现金。
- PC Stash：个人长期财富，不等同于 Crew Coin，也不能随意当作现金花费。
- 实体携带现金时按 Load 规则处理。

### 本战役已明确的兑换约定

- **4 Coin → 1 Stash**：按本战役此前明确采用的换算约定执行；记录为 Campaign Table Adaptation，不冒充系统通用规则。
- 兑换前确认资金属于 PC 个人账户还是 Crew 金库。Crew Coin 不自动兑换为 PC Stash；若要分配给成员，先明确分配事件与金额。
- 兑换由玩家明确选择，不自动把超额现金转成 Stash。
- 系统级通用规则中的 Stash / Coin 兑换条目如与本战役约定有差异，以本战役明确采用的 4:1 约定为准，并在账本注明来源。

### 其他常见 Coin 用途

| 成本 | 用途 |
|---:|---|
| 1 Coin | 购买 1 项额外 Downtime Activity（也可用 1 Rep） |
| 1 Coin | Downtime Roll 后提升一个结果等级（规则允许时；先掷骰再决定） |
| 按虚构报价 | 贿赂、服务、打点、交易与普通便利 |
| 新 Tier × 8 Coin | Crew 从 Strong Hold 晋升 Tier |
| 1 / 2 Coin | 建团时 Hunting Grounds 处理方式 |
| 1 Coin | 建团升级派系关系的指定幅度调整 |
| Crew Tier + 2 Coin | 替换被摧毁 Cohort（另需 2 Downtime Activities） |

Acquire Asset 是活动/掷骰机制，不是随便花钱购买任何永久资产。

## 10. Faction Status 速查

| Status | 标签 | 行为倾向 |
|---:|---|---|
| +3 | Allies | 即使帮助不符合自身利益，也会出手；期待回报 |
| +2 | Friendly | 不造成严重麻烦时愿意帮助 |
| +1 | Helpful | 不造成明显麻烦/成本时愿意帮助 |
| 0 | Neutral | 中立 |
| -1 | Interfering | 低风险时制造麻烦或从困境中获利 |
| -2 | Hostile | 在代价不严重时主动伤害并防范 |
| -3 | War | 即使代价高也主动伤害；双方警戒 |

每次变化写明触发事件与知情范围。Crew 对派系的 Status 与 PC 对派系/联系人的私人关系分开记账。派系不会自动知道 Crew 的秘密行动。

## 11. 运行时调用顺序

### 每次 Score 结束后

1. Payoff：确认报酬与 Rep。
2. Heat：按真实暴露与规则修正结算。
3. Wanted：检查 Heat 阈值与通缉变化。
4. Entanglement：按规则查表与掷骰。
5. Downtime：检查 War 状态、PC 活动预算、Cohort 恢复、Claim 被动收益及能力恢复时点。
6. Faction Downtime：只推进与当前局势有因果关系的少数派系。
7. 更新 PC / Crew / Faction / Claim / Cohort / Clock 账本。

### 每次 Session 结束

1. 逐项检查 PC Playbook XP 与 Attribute XP。
2. 检查 Crew XP Trigger（按当前 Crew Type）。
3. 展示每项 XP 的触发证据。
4. 玩家确认分配；不代替玩家选择成长方向。
5. 若 Crew XP 填满，执行 Crew Advance；记录 Ability / Upgrade 选择及 PC Stash 奖励。
6. 更新 Crew Sheet 与 Campaign State。

### 每次 Crew / Faction 重大变化

记录事件来源、受影响实体、变化前后数值、生效时点、收益变化与相关 NPC 知情范围。禁止无来源地调整 Status、Rep、Tier、Heat、Claims 或 Cohort。

## 12. 最小 Crew 状态字段

建团前 Crew 状态保持 null。正式成立后至少记录：

- 身份：Crew 名称、Type、Reputation。
- 组织：Tier、Hold、Rep、Turf、Crew XP。
- 资产：Coin、Vault 容量、Lair、Operating Domain（按 Crew Type 记录 Hunting Grounds / Sacred Site / Market / Cargo Category；不得同时生成不适用的领域字段）。
- 业务：Preferred Operation / Preferred Cargo Category、Crew Ability、Upgrades。
- 城市：Claims（当前持有者、原控制派系、地点、收益、生效状态）、Faction Status、Heat、Wanted Level。
- 人员：Favorite Contact、Cohorts（类型、Quality/Scale、Edges/Flaws、Harm）。
- 历史：每项变化的事件来源与时间。

以上是最小字段索引，不替代实际 Crew Sheet。

## 13. 建团验收清单

- [ ] 玩家明确决定正式成立 Crew。
- [ ] Crew Type 与对应 V1.3 Crew Sheet 已核对。
- [ ] Reputation 与 Lair 已确定。
- [ ] 对应 Operating Domain 已记录；仅 Hunting Grounds 需要记录控制派系与建团处理。
- [ ] Preferred Operation / Preferred Cargo Category 已选择。
- [ ] Crew Ability 已选择并核对完整规则。
- [ ] 两项 Crew Sheet 预选升级已确认；另两项由玩家选择。
- [ ] Cohort 已按规则创建（如有）。
- [ ] 升级相关派系 Status 已结算。
- [ ] Favorite Contact 及其关联派系 Status 已结算。
- [ ] Tier / Hold / Rep / Turf / Coin / Vault / Heat / Wanted 已核对。
- [ ] Claim Map 与初始 Claims 已核对。
- [ ] PC 个人资产与 Crew 资产分账。
- [ ] Crew Sheet、Faction Ledger、Campaign State 三处一致。
- [ ] 玩家确认后才标记 CREW_ACTIVE。

## 14. 关键防错

- Crew Type 不限制其他类型 Score。
- Claim 不等于 Turf；两者收益和晋级关系分别核对。
- Status -3 War 的影响要在 Score / Downtime 入口检查。
- Preferred Operation 免费活动只用于该次 Score 准备。
- Crew Ability 只调用实际拥有的能力；不按类型默认启用所有能力。
- 升级列表不等于已购入列表；只记录实际拥有的项目。
- PC Coin、Crew Coin、PC Stash 三账分离。
- Crew 候选成员不是 Cohort；L3 伙伴不是免费骰池。
- Crew 的组织声望、派系关系、PC 私人关系不合并。
- 不为单人玩家改变原版团队规则；只按已锁定的 Campaign 约定管理状态。

## 14. Deep Cuts 规则兼容

本 Campaign 已采用 Deep Cuts v1.0 的 Threat Dice、Harm、Trauma（适配）与 Load；若未来正式成立 Crew，本文件的 Crew 经营、Claims、Tier、Faction Status、Cohort 规则继续沿用核心 V1.3，除非 Deep Cuts 某项已启用模块明确覆盖。

- **PC 与 Cohort 并肩行动 / PC 指挥：** 本战役危险行动使用 Threat Dice，不再使用 Action Roll / Position / Effect 六步流程。Cohort 参与的方式、Quality、Scale、Type 匹配和 Harm 仍按其 V1.3 规则；Cohort 不因此成为 PC。
- **Cohort 自主行动：** 若结果独立于 PC 当前行动且确实不确定，使用适用 Fortune Roll；不得用 Cohort Quality 替 PC 掷 Threat Dice。
- **Crew 负载升级：** Deep Cuts 的“装配”只有在 Crew 实际购买/获得后，才允许指定类别 2 Load 物品免费携带且仍保持谨慎。未拥有前不生效。
- **负载与装备：** Crew 升级不会自动改变显眼6 / 谨慎4 的基准，除非升级原文明确修改。
- **未启用项：** Deep Cuts 的 Crew 提升进度钟、整套 Downtime、罪熵与回报调整均未启用。Crew 成立时不得默认导入。


## 当前 Agency Setup（2026-11-30）

Agency 已确定主要创建项目，尚未正式激活。已选：Investigation；Professional；Charhollow；No Traces；Insight Training、Documents Quality、Public Office、Client Registry；Favorite Contact 洛克。Hunting Grounds 已确认在 Charterhall 南侧—Charhollow 北缘交界处，约 3–4 个相邻街区，由 Cyphers 局部控制；激活时按已选方案支付 2 Coin，Crew Coin 余额为 0。派系关系方案：City Council +2、The Wraiths -2、Spirit Wardens -1、Cyphers +1、Inspectors 无变化。当前唯一待玩家确认的自定义规则项是 Agency XP Trigger；Crew 正式激活仍需玩家明确指令。详见 [CREW_STATE.md](../CREW_STATE.md)。