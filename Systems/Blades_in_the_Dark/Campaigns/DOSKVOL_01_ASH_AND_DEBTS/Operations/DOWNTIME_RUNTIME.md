# Downtime Runtime｜幕间阶段快速运行手册

> Campaign: 灰烬与欠账 / Doskvol  
> Rules:《暗夜刀锋》核心规则书 V1.3（对应英文 2017 Digital Release v8.2）+ 本 Campaign 选择性启用 Deep Cuts v1.0 模块  
> Purpose: 将每次 Downtime 的规则调用、活动预算、状态更新和叙事输出固定为可复用流程。本文件是运行流程，不新增官方规则；单人无 Crew 时的接口会明确标注为战役主持约定。

## 0. 主持总原则

- 先读当前 Campaign State，再处理活动；不以旧聊天摘要覆盖仓库中的最新状态。
- 一次只处理玩家当前选择的活动。玩家说“一个个来”时，不预结算后续活动、L3 活动或世界行动。
- 机制说明先于骰子；先确认目标、活动、骰池、帮助、成本和可用资源，再掷骰。
- 叙事承载规则结算，不把每一个 Downtime 活动拆成多轮菜单或机械步骤。
- 自由行动、普通谈话、关系互动和低风险日常不自动消耗正式活动。
- 不虚构骰子来源。只有实际使用可验证的随机工具时才称为随机生成；否则明确标注来源限制或请玩家掷骰。已接受的历史结果不事后换骰。
- 结果结算后立即更新 PC、L3、现金、活动余量、Healing Clock、项目钟与世界状态，避免下一轮重复计算。

## 0.1 资源支出速查

涉及 Coin、Rep、Stash、正式 Downtime Activity 与普通游戏时间的选择，统一查阅系统级 [RESOURCE_SPEND_QUICK_REFERENCE.md](../../../Rule_Reference/RESOURCE_SPEND_QUICK_REFERENCE.md)。本文件负责具体活动执行；速查表负责快速比较可花费资源与可购买选项。

## 1. Downtime 启动顺序

按 Campaign 锁定规则处理：

1. 完成 Score Payoff。
2. 结算 Heat。
3. 处理 Entanglements。
4. 根据本次实际虚构时间与 Campaign Binding，判断是否开启 Downtime 窗口：正常间隔进入完整 Downtime；有限但可休整的间隔进入一项活动的压缩 Downtime；没有经过时间且必须立即继续时，只完成 Score Closeout，不启动 PC/L3 Downtime 活动或例行世界行动。
5. **仅在实际进入 Downtime 时**，按核心 V1.3 恢复明确在 Downtime 开始时恢复的能力资源（例如 Whisper 的 Warded Special Armor）；普通 Armor / Heavy Armor 仍在下一次 Score 选择 Load 时恢复。另按已启用的 Deep Cuts Harm 模块，在 Downtime 开始时清除 PC 所有 1级伤害；这不等于治疗更高等级伤害，也不自动推进 Healing Clock。
6. 建立本轮 PC 活动预算及已使用记录。
7. 让玩家逐项选择 PC 活动；同时标记相关 L3 与世界行动为待处理，不抢先执行。
8. 若本次没有 Downtime 窗口，不执行本文件第 2–12 节的活动流程；保留未处理的角色状态，待下一次真实 Downtime 再处理。Score Closeout 中已经完成的 Payoff、Heat、Entanglements 不重复结算。

### PC 活动预算

- 正常 Downtime 窗口：每名 PC 通常有 **2 项正式 Downtime Activities**。
- 若两个独立子 Scope 之间时间有限、但存在可用休整窗口，按 Campaign Binding 的压缩适配，每名 PC 有 **1 项正式 Downtime Activity**；这不是 War，也不改变活动本身的规则。
- 若虚构时间确实没有经过、下一阶段必须立即发生，则不凭空授予 Downtime Activity；仍完成 Score Closeout，玩家可在之后真正出现的 Downtime 窗口再处理活动。未使用活动不累积、不兑换。
- Crew 处于 War 时通常降为 1 项，除非 Crew Ability 明确覆盖；War 与压缩 Downtime 是不同原因，不重复叠加扣减。
- 每购买 1 项额外活动，支付 **1 Coin 或 1 Rep**。
- 朋友/联系人对某项活动提供实质帮助时，该活动骰池 **+1d**；不是只因“认识某人”就自动加骰。
- Downtime Roll 后，可按规则每花 **1 Coin 提升一个结果等级**。先展示原始骰面与原始结果，再结算玩家选择花费的 Coin。
- 记录每项活动的名称、执行者、骰池构成、原始骰面、原始结果、Coin/Rep 调整、最终效果与状态变化。

## 2. 标准活动流程

每项活动统一使用以下短流程：

1. **目标**：玩家具体想改善、取得或推进什么？
2. **资格与渠道**：是否有合适的人、资源、地点或前置条件？
3. **活动类型**：映射到 Recover、Indulge Vice、Acquire Asset、Long-Term Project、Reduce Heat、Train 或其他规则明文允许的活动。
4. **预算**：是否消耗正式活动？当前剩余几项？
5. **骰池**：Action rating / Attribute / NPC Quality / Crew Tier；确认帮助骰与其他明确修正。
6. **先掷后付**：先显示骰面与基础结果，再让玩家决定是否花 Coin 提升结果等级。
7. **结算**：明确进度、资源、风险与后果。
8. **叙事**：用场景呈现活动过程与结果，不再重复讲规则。

## 3. Recover｜治疗

**触发：** 有 Harm 的角色使用自己的一项 Downtime Activity 接受治疗。

### 3.1 治疗者与骰池

- 有 PC Physicker 或明确治疗能力：按能力文本使用指定 Action（通常 Tinker；个别能力可能指定 Attune）。
- NPC 治疗者：使用该 NPC 的 Quality。
- 治疗者帮助其他角色时，不消耗治疗者自己的 Downtime Activity；被治疗者仍必须花自己的 Recover 活动。
- 朋友/联系人提供了实际帮助时，可按通用帮助规则给本次活动 +1d。
- 角色可以自行治疗，但额外承受 **2 Stress**。
- 没有治疗者、选择硬撑时：承受 **1 Stress**，以 **0d** 掷骰（2d6 取低值）。

### 3.2 Healing Clock

- 标准治疗钟：**4 格**。
- 1–3：推进 1 格。
- 4/5：推进 2 格。
- 6：推进 3 格。
- Critical：推进 5 格。
- 治疗钟填满时：角色所有现有 Harm 各降低一级；治疗钟清空；超出所需的进度结转。
- 若角色在治疗钟填满前再次受到新 Harm，现有 Healing Clock 进度清零。
- Harm 降级后应按角色卡更新具体伤势；降至 Level 0 即移除。

### 3.3 找治疗者与单人无 Crew 接口

- **已有医生/治疗联系人：** 直接通过 Free Play 或关系场景联系；找人和约诊本身不额外消耗 Recover 以外的活动，除非情境明确形成另一项有成本的正式活动。
- **朋友介绍医生：** 若朋友实际提供引荐或担保，可把其帮助计入治疗活动 +1d；在叙事中说明帮助的具体作用。
- **需要购买临时医疗服务：** 正常 Crew 使用 Acquire Asset 获取服务；该规则通常使用 Crew Tier。当前战役未建立 Crew/Tier，因此不得虚构个人 Tier 或自动套用 Acquire Asset 表。先用既有联系人、具体报价/交易或合适的 Fortune/Action 方式建立渠道；是否需要额外活动与成本，依据实际交易和风险裁定，并在掷骰前说明。
- **当前战役实例：** 司库洛克已为奥兰引荐私人医师西拉斯·莫兰；引荐本身不另占活动。莫兰以 NPC Quality 治疗，奥兰仍支付自己的 Recover 活动。

### 3.4 治疗输出模板

简明记录：
- 执行者 / 医师 / Quality：
- 骰池构成（包含帮助骰）：
- 骰面 / 最高骰 / 原始结果：
- Coin 调整：
- Healing Clock：旧进度 → 新进度：
- Harm：是否变化：
- PC 活动余量：

## 4. Indulge Vice｜沉溺癖好 / 压力缓解

**触发：** PC 使用一项 Downtime Activity 满足其角色卡上的 Vice。

- 使用 PC 最低 Attribute 的骰池；并列时可任选该最低值 Attribute（骰数相同，不影响骰池）。
- 正常骰池取最高骰面，直接清除等量 Stress。
- 仅当骰池为 0 或负数时，使用通用零骰规则：2d6 取最低；此规则不适用于骰池为 1 或以上。
- 若清除量超过角色当前 Stress，触发 **Overindulgence**。
- 若角色不能或不愿沉溺 Vice，按规则承担等同其 Trauma 数量的 Stress。
- Overindulgence 的结果包括：额外麻烦/Entanglement、吹嘘导致 +2 Heat、失踪一段时间、Vice Purveyor 切断供应并需另寻渠道。按规则与情境处理，不把它简化为“多清的压力作废”。
- 叙事必须体现 PC 实际选择的 Vice 方式；不把所有 Vice 都写成饮酒或放纵。

### 奥兰当前数据

- Vice：Indulgence（享乐）；美食、美酒、艺术、戏剧、社交、情爱和新体验。
- 当前 Attribute：Insight 3、Prowess 2、Resolve 2；最低值并列 Prowess / Resolve，都是 **2d**。
- 当前Stress（Vice修正前）：5/9。
- Vice使用2d6并取最高骰面；零骰取低规则不适用。

## 5. Acquire Asset｜获取临时资产或服务

- 典型 Crew 规则使用 Crew Tier 掷骰：
  - 1–3：Tier -1；
  - 4/5：Tier；
  - 6：Tier +1；
  - Critical：Tier +2。
- 若规则/情境允许，支付 Coin 可逐级提高结果。
- 资产可包括物品、装备组、Cohort、载具或服务；记录可用时长、品质、限制和费用。
- 重复获取同一资产可依规则 +1d；持续租用/长期取得需按相应规则处理。
- **单人尚无 Crew 时：** 没有官方 PC Tier 可直接代替 Crew Tier。不得自动以 PC Action rating、Lifestyle 或任意虚构 Tier 代掷。按具体联系人、市场、关系和交易处理；必要时先向玩家说明这是情境判定而非标准 Crew Acquire Asset 规则。

## 6. Long-Term Project｜长期项目

- 明确项目目标、方法、所需条件和完成后改变的状态。
- 基础项目通常使用 8 格钟；复杂目标可拆成多个有因果关系的钟。
- 掷适用 Action：
  - 1–3：推进 1 格；
  - 4/5：推进 2 格；
  - 6：推进 3 格；
  - Critical：推进 5 格。
- 记录每次使用的方法与新进度；若项目方法、条件或局势发生变化，应重新评估钟，而非机械重复原骰池。
- 需要的资源/访问权限尚不存在时，先处理前置条件。
- **项目成果契约（强制）：** 建钟前必须明确并向玩家说明预期成果及其机制/战役用途轮廓、前提和边界；完成后必须兑现为可实际调用的行动方法、机制权限、资产/知识、Score 机会或持续世界变化。不得默认以纯叙事知识作为唯一奖励。详见 [LONG_TERM_PROJECT_REWARDS_RUNTIME.md](../../../Rule_Reference/LONG_TERM_PROJECT_REWARDS_RUNTIME.md)。
- 项目成果不得绕过正式成长与奥术规则：不得用普通项目免费授予 Playbook Special Ability、Action dot、XP 或 Ritual；仪式、配方/发明、制作和永久资产分别按对应规则流程处理。研究产生的有限新应用权限必须明确标注为 Campaign Table Adaptation，并写明触发、效果、范围、成本、限制和反制。

## 7. Reduce Heat｜减少 Heat

- 这是 Crew Heat 机制；角色说明具体减少组织 Heat 的方法，再掷适用 Action。
- 1–3：减少 1；4/5：减少 2；6：减少 3；Critical：减少 5。
- 通过 [CREW_STATE.md](../CREW_STATE.md) 确认当前激活和 Heat 账本。已激活且本次规则条件成立时按 Crew Heat 结算；尚未激活或相关字段待核实时，暂缓依赖该字段的活动。奥兰仍使用本桌现行个人资源规则。

## 8. Train｜训练

- 选择一个 Attribute XP Track 或 Playbook XP Track，标记 1 XP。
- 有适用 Crew Training Upgrade 时再依其明文增加 XP。
- 每次 Downtime 不可在同一个 XP Track 重复训练。
- Training 不是自动提升 Action rating；XP Track 填满后才按角色成长规则获得提升。

### 会话结束时的 PC XP 结算

- 每次严峻 Threat Dice：在该行动所属的 Attribute XP Track 标记 1 XP；若该次行动由多人同步应对，按 Deep Cuts 对同步行动的规则处理，不重复发放同一角色的 XP。
- 会话结束时，逐项检查 Playbook XP Trigger、信念/驱力/出身/背景与其他仍有效的 V1.3 触发项。Deep Cuts 创伤叙事牵动已替代原本的 Trauma XP 检查：玩家主动让创伤造成有意义麻烦时 +1 Playbook XP，每 Session 最多一次；不得再对同一创伤表现重复发放 V1.3 Trauma XP。
- 会话结束 XP 可由玩家分配到任意 Attribute Track 或 Playbook Track；分配前先列出每一项触发证据，由玩家确认分配。
- 奥兰 Whisper 专属触发项：运用知识或奥术力量应对挑战。
- XP Track 填满时清空该轨并获得 Advance：Attribute Track 提供对应 Attribute 下任一 Action +1；Playbook Track 获得一项新的 Playbook Special Ability。
- 普通 Action Rating 上限 3；达到 4 需要 Crew Mastery。
- **当前数据缺口：** Campaign 仓库尚无奥兰可回读的角色卡 XP 轨道进度。不得猜测既有格数；在会话结算时先核对已记录的角色资料与历史事件，确认后建立 XP Ledger。

## 9. 自由幕间与招募核心成员

- 日常会面、普通对话、与联系人联络、低风险社交和关系互动不自动消耗正式 Downtime Activity。
- 若行动目标涉及明确风险、稀缺机会、长期投入或可量化成果，再考虑 Threat Dice、Fortune Roll 或 Long-Term Project。
- **寻找新核心成员不是一项自动扣除活动的通用标准动作。** 可以从 Free Play 的人脉接触、旧关系、工作现场和 NPC 主动来访开始；若需要系统性寻找、筛选与试用，可用合适的 Long-Term Project 或实际行动处理。不能保证目标人物一定愿意加入。
- 角色正式加入与否、组织何时成立，均由玩家决定；一笔新 Score 成功不自动成立 Crew。

## 10. L3 半 PC 的 Downtime 与成长

本战役 L3 是自主半 PC，不等同于完整 PC，也不等同于 Cohort。

- 每名 L3 每轮最多执行 **1 项正式 Downtime Activity**（完整 PC 常规预算的二分之一）。
- L3 有 Harm 时，优先判断 Recover 是否合理；若没有伤势，再按其目标、资源、关系与现实机会决定一项活动。
- L3 的活动骰池只用其简化人物卡上实际存在的 Action/能力；不补满 Action、不假设全套 Playbook 机制。
- **Vice（恶欲）：** 每张 L3 简化人物卡都必须有一项属于自己的 Vice，体现其独特欲望、习惯、执念或满足方式；不能只填一个抽象标签，应记录其具体表现、吸引力与可能影响的行为。Vice 不必是享乐，也不应复制 PC 或其他 NPC 的选择。
- L3 Vice 当前先作为人物塑造与行为驱动力；不自动赋予完整 PC 的 Vice Roll、Indulge Vice 活动、Stress 恢复或 Overindulgence 机制。若未来需要机械化，依据实际运行反馈再逐步迭代。
- 沿用各人物卡明确写定的简化 Stress 规则；不自动引入完整 PC 的 Trauma、个人 Stash、XP 与退休机制。
- 没有风险的普通生活直接叙述，不为日常起居强行耗费这唯一活动。
- L3 成长优先体现为关系、目标、信念、习惯、资源与经验；机械能力只有在反复实践、明确训练或重大经历有充分依据时才小幅调整。
- **Attribute（属性）配置：** 每名 L3 简化人物卡默认拥有 **5 点属性**，由 GM 按角色定位分配到 Insight、Prowess、Resolve 三项；不要求属性值由其 Action Ratings 自动求和。这是 L3 半 PC 的简化约定，不改变 PC 的官方属性计算方式。
- PC 的 Attribute 组骰池用于 Deep Cuts Push Yourself（以及其他明确指定属性的规则）；危险行动的基础骰池仍使用玩家选择的 Action Rating。L3 的 Attribute 简化配置只在其简化卡/对应规则明确允许时使用，不把 L3 属性当作 PC Action 的额外骰池。
- 分配时应反映人物能力重心，避免所有 L3 都采用相同模板。除非人物卡有特别说明，属性总点数为 5；具体分配写入人物卡并保持稳定，只有经历或训练提供依据时才调整。
- L3 可以主动提出要求、联系 PC、接工作、拒绝安排、照顾自己或追逐个人目标；不要求每轮都发生大事件。
- L3 的主动性不能夺走玩家角色的主导权，也不能替玩家决定建团、组织方向或成员任命。

## 11. NPC / Faction 世界推进

- Downtime 是世界人物与派系行动的时间窗口，但不是全城模拟。
- 只有实际经过的虚构时间、存在行动机会且符合既有因果时，才处理本轮世界行动；Score Closeout 本身不自动让时间前进。
- 若本次子 Scope 后立即进入下一阶段，没有休整时间，不执行一轮例行 NPC/Faction Downtime；立即触发的反应仍按其自身因果处理。
- 只选择对本次 Score、PC 关系、已知线索、活跃 NPC 或近期事件有因果联系的世界行动。
- 正常 Downtime 窗口可处理 1–2 个有依据的相关世界行动；压缩 Downtime 窗口优先处理最重要的一项，或在没有合适机会时不推进；不能把短暂间隔模拟成完整一轮世界变化。
- 每项行动内部先核对：行动者、目标、动机、可用资源、行动机会、时间依据、可能结果。
- 不确定行动效果时，使用合适 Fortune Roll；骰面与骰池透明记录。
- 通过联系人、消息、公开事件、市场变化或实际遭遇，让 PC 得知有资格知道的变化。
- 不因“必须有世界事件”而无中生有地生成新敌人、派系钟、Heat 或追杀。

## 12. Downtime 结束检查

当玩家完成/放弃当轮活动并表示结束时，检查：

- [ ] PC 正式活动使用数与余额准确；
- [ ] PC Stress、Harm、Healing Clock、XP、Coin/Rep 准确；
- [ ] L3 每人至多一项活动，Stress/Harm/关系变化更新；
- [ ] 相关 NPC 与派系行动落实，未相关对象保持不动；
- [ ] 新线索、承诺、机会、威胁和关系变化区分已知/GM-only；
- [ ] Campaign State 与人物卡回读验收；
- [ ] 给玩家一个自然的 Downtime 收束场景，之后才转入下一阶段。

## 12.1 GM 主动 Scope 与 Downtime 收束

Downtime 收束不是等待玩家提出下一份任务的空白阶段，而是 GM 主动检查战役局势、准备后续行动机会的节点。完成 PC/L3 活动与相关世界行动后、正式转回 Free Play 前，执行：

1. 回读当前任务事实锚点与最新 Campaign State，确认当前任务是否已完成、失败、放弃，或仍有未解决阶段/承诺。
2. **优先处理现有任务连续性。** 若当前 Score/委托仍有玩家认可的待办阶段，先基于现有事实准备该阶段的轻量 Scope；不要为了展示主动性而另造无关任务、覆盖当前目标或把未接受的后续方案当成既定计划。
3. 若当前任务已关闭，扫描 PC 目标与关系、L3 伙伴自主行动、NPC/Faction 动态、债务与行动余波，判断是否自然产生新的 Score 机会。
4. 发现值得追求的机会时，必须先读取系统级 [SCORE_DESIGN_SKILL.md](../../../SCORE_DESIGN_SKILL.md)，再结合战役 [SCORE_SEEDS.md](./SCORE_SEEDS.md)、[SCORE_DESIGN_GUIDELINES.md](./SCORE_DESIGN_GUIDELINES.md) 与事实锚点完成准备。
5. 区分 GM-only 准备、角色可知信息与玩家已选择的目标。只向玩家呈现当前角色有资格察觉的机会、利益和风险；不替玩家接受委托、选择目标或决定行动方式。
6. 若没有自然机会，明确允许本轮没有新 Score。不要机械生成任务，不要一次倾倒整个机会池。

**当前战役特别约束：** 从 [战役入口](../README.md) 与 [CAMPAIGN_STATE.md](../CAMPAIGN_STATE.md) 定位当前活动及其权威记录。Free Play 沿当前现场查证，正式 Score 沿该 Score 记录执行。需开启新的阶段时先核对实际授权，准备范围沿已知事实与未知项。旧 [维斯珀 Score](../CURRENT_SCORE_RECORD.md) 供该案历史回查。

## 13. 历史 Downtime 快照｜维斯珀结案

> 以下是该次结案时点。当前阶段和资源入口见 [CAMPAIGN_STATE.md](../CAMPAIGN_STATE.md)，历史经过见 [Session 04](../Sessions/SESSION_04_LOG_2026-11-30_VESPER_CLOSEOUT_AND_AGENCY_SETUP.md)。

- 当前阶段为 **Free Play**；上轮 Downtime 已正式收束。
- 奥兰：Stress **0/9**；无 Harm；Healing Clock 0/4；个人 Coin **3.7**；Whisper Playbook XP **6/8**。当前无待结算 Downtime 活动。
- 《风暴的本质》8/8 已完成；成果仅为专注时察觉 Tempest 发动过程中的环境扰动顺序，不授予主动区域感知、空气操纵或追踪移动物体能力。
- 薇拉、罗文、莉莎各自一项 L3 Downtime Activity 均已完成；未记录新的资源、伤害、压力变化、债务或能力提升。
- 三人的关系判断已更新至人物卡与 [NPC_RELATIONSHIP_NETWORK.md](../World/NPC_RELATIONSHIP_NETWORK.md)；其自主性与成员身份边界保持不变。
- 维斯珀仓库调查已关闭；玩家不再承接后续，未知事实保留但不自动重启。
- 该时点的建团待确认事项参见同一 Session 记录。现场 Crew 状态与账本入口见 [CREW_STATE.md](../CREW_STATE.md)。

## 14. 长期项目成果兑现规范

本 Campaign 的项目设计与结算统一调用系统级 [LONG_TERM_PROJECT_REWARDS_RUNTIME.md](../../../Rule_Reference/LONG_TERM_PROJECT_REWARDS_RUNTIME.md)。任何研究/建设项目开始前，玩家必须知道完成后预期能获得的实际用途；项目完成后要将成果写入角色、世界或行动运行记录。奥兰《风暴的本质》已完成，只确立 Tempest 的环境响应观察；区域风场感知仍是未开始的后续研究方向。


## 15. 历史结算核验｜2026-11-30 · Downtime 收束

以下是该次收束核验的值。更早的过程快照包括活动尚未收束、Coin 4.6、Whisper XP 3/8。当前状态按 [CAMPAIGN_STATE.md](../CAMPAIGN_STATE.md) 和各自权威账本读取。

- Downtime 已收束，当前阶段 **Free Play**。
- 奥兰：Coin **3.7**；Whisper Playbook XP **6/8**；Stress 0/9；无 Harm；Healing Clock 0/4。
- 《风暴的本质》8/8 完成；成果及能力边界以 Campaign State 为准。
- 薇拉、罗文、莉莎的本轮 L3 活动均已完成，关系评估已落档。
- 维斯珀调查已关闭。当前阶段与后续独立活动沿战役入口确认；组织激活以 [CREW_STATE.md](../CREW_STATE.md) 为准。

## 10. Trauma Recovery｜Deep Cuts 战役适配

本 Campaign 已采用 Deep Cuts 的创伤长期项目恢复，但**没有整体采用 Deep Cuts 的休整期模块**。现行 Downtime 活动预算、活动成本、Coin/Rep 约定与活动骰流程继续按本 Campaign 既有 V1.3 规则执行。

### 10.1 适用范围
- 普通创伤状态可通过个性化 Long-Term Project 恢复。
- 项目完成时，移除对应的一项创伤状态并擦除一格创伤记录。
- 奥兰实际死亡累计的“偏执”计数与普通创伤分开保护；除非玩家另行确认，不由此流程清除。

### 10.2 项目设计与难度
建项前与玩家共同确认：
1. 这项创伤源自什么经历，当前如何影响角色；
2. 角色希望改变的是行为模式、情绪反应、关系还是生活状态；
3. 角色会采取什么具体行动，谁能提供帮助；
4. 项目完成后会发生什么可观察、可持续的改变；
5. 需要投入的时间、材料、关系、金钱与可能代价。

普通复杂 Long-Term Project 的 8 格钟仅作为难度参考，不是固定恢复门槛。根据创伤深度、可用支持、角色主动投入和预期改变逐案确定项目规模；既不能一项日常活动轻易清除，也不能把恢复设成近乎不可能。玩家确认项目规模后才建立时钟。

### 10.3 活动与记录
- 使用现行 Downtime Activity 预算推进项目；不新增“创伤恢复专属免费活动”。
- 记录项目方法、每次推进、遇到的阻力与角色变化。
- 项目完成后立即兑现创伤状态与创伤格变化，并更新角色卡、Campaign State 与 XP/成长台账（若有 XP 变化）。
- 创伤主动牵动不做每轮检查；只有玩家在叙事中主动让创伤造成有意义麻烦时，才按 Deep Cuts 运行手册记录 +1 XP（每 Session 最多一次）。

### Deep Cuts 伤害与休整的边界

- Downtime 开始时清除所有 1级伤害，是本 Campaign 已启用的 Harm 模块效果。
- 不采用 Deep Cuts Downtime 模块中的“安全场所额外推进 Healing Clock 1格”、全体护甲在 Downtime 恢复、花 1 Coin 清除全部 Stress、以及其他整套恶棍阶段改动。
- 2–4级 Harm 仍按本文件现有 Recover / Healing Clock 处理；伤害牵动与咬紧牙关按 [DEEP_CUTS_V1_RUNTIME.md](../../../Rule_Reference/DEEP_CUTS_V1_RUNTIME.md) §2 执行。