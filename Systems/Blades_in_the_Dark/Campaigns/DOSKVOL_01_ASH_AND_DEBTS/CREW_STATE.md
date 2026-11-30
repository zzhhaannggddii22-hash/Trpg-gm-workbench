# Agency Crew State｜灰烬与欠账

> 状态：**SETUP_IN_PROGRESS**（主要创建选择已确定；尚未正式激活）  
> 权威设计： [AGENCY_CREW_TYPE.md](./Operations/AGENCY_CREW_TYPE.md)  
> 本文件区分玩家已确认选择、按规则推导的初始账目与尚待确定的细节。

## 1. 身份与定位

| 字段 | 当前记录 |
|---|---|
| Crew Type | Agency（自定义 Crew Type / Campaign Table Adaptation） |
| Crew 名称 | 未命名 |
| 组织定位 | 专业调查、情报、秘密行动与武装事务所 |
| Reputation | Professional |
| Preferred Operation | Investigation |
| Operating Domain | Hunting Grounds（自定义 Agency 采用标准 Hunting Grounds 规则） |
| Lair District | Charhollow |
| Lair 形态 | 不起眼、隐蔽的场所；具体建筑待取得/确定 |
| Special Ability | No Traces |
| Favorite Contact | 洛克（Lord Scurlock） |

## 2. 起始升级

| 类型 | Upgrade | 状态 |
|---|---|---|
| Agency 预设 | Insight Training | 已选 |
| Agency 预设 | Documents Quality | 已选 |
| 玩家追加 | Public Office | 已选；小型公开办公室，具体地址待定 |
| 玩家追加 | Client Registry | 已选；客户身份、联系方式、委托历史与引荐关系名录 |

四项升级总数符合 Crew 创建规则；Public Office 与 Client Registry 各占一个 Upgrade 格。两项 Agency 预设升级不重复触发额外的建团派系关系结算。

## 3. 经营区域与资金

- Hunting Grounds：**Charterhall 南侧—Charhollow 北缘交界处**，约 3–4 个相邻街区。此区域已由玩家确认；它是 Charterhall / Charhollow 的边界地带，不是 Nightmarket。
- 区域记录：Charterhall 南侧—Charhollow 北缘交界处，约 3–4 个相邻街区；此前已确认，不是 Nightmarket。具体街道名称不补造，后续如需精确地图标注再以场景/地图资料为准。
- 区域控制派系：Cyphers（密送人行会，Tier II / Strong Hold；城市信使行会，宣称以誓言保密消息内容与客户身份）。本 Campaign 选择其作为该局部区域控制派系；不推断其控制整个 District。
- 已选处理方式：Crew 激活时从起始 2 Coin 中支付 2 Coin，换取 Cyphers 对活动区域的容忍，并取得 +1 Status。
- 标准 Crew 起始资金：2 Coin；按已选方案在激活时支付后，Crew Coin 余额为 **0**。
- 默认 Lair Vault 容量：4 Coin。
- 激活时的标准初始基线：Tier 0、Strong Hold、Rep 0、Turf 0、Crew XP 0/8、Heat 0、Wanted 0、Claims 0、无 Cohort。Crew 尚未激活，不运行这些账本。
- Crew Coin、Crew Vault 与奥兰个人 Coin / Stash 分账；已选择从 Crew 起始 2 Coin 中支付 2 Coin，作为激活预算预留，激活后余额为 0；不从奥兰个人 Coin 3.7 再扣一次。

## 4. 创建时派系关系

以下为 Crew 创建时的组织 Status 结果，按中立 0 起算；不代表奥兰个人关系变化。

| Faction | Status | 来源 |
|---|---:|---|
| City Council | +2 | 协助取得 Public Office +1；Favorite Contact 洛克的友好派系 +1 |
| The Wraiths | -2 | Client Registry 使事务所建立专业客户情报网络，削弱其秘密情报与勒索优势；替代原拟定的 Inspectors -2 |
| Spirit Wardens | -1 | Favorite Contact 洛克的敌对派系 |
| Cyphers | +1 | Hunting Grounds 选择支付 2 Coin |
| Inspectors | 0 / 无变化 | 不再设为建团敌对派系 |

City Council 的两次 +1 来自不同规则来源，合计 +2；不重复支付 Coin。Favorite Contact 采用标准 +1 / -1 强度，没有选择额外提高关注至 +2 / -2。

## 5. 人员与治理

- 奥兰：组织发起者与最终决策者；其个人 Coin、Stash 与个人资产不自动成为 Crew 资产。
- 罗文：表达了愿意承担日常经营与账目工作；尚未正式任命。
- 薇拉：表达了愿意参与根据地安全与实用建设；尚未正式任命。
- 莉莎：表达了愿意参与装备管理与行动准备；尚未正式任命。
- 三位 L3 合作者有独立生活、目标、判断、资源与拒绝权；不自动转化为 Cohort、免费骰池或从属员工。
- 公开办公室与秘密 Lair 分离；文职人员不承担枪火风险，也不自动知悉秘密业务。

### 组织财务原则（已讨论，作为建团治理约定）

- Crew 公账对核心成员开放；组织收入、支出与用途保持透明。
- Score 收益按已讨论原则：**50% 进入 Crew 基金，另外 50% 由该次实际参与者平分**。
- 资产分红按已讨论原则：**50% 进入 Crew 基金，另外 50% 由核心成员平分**；具体资产的净收益口径、维护成本、税费与成员名单在实际产生分红前明确。
- Crew 基金优先投入组织运营、办公室、据点、装备、客户关系与长期发展，不以成员个人消费为主要用途。
- 个人 Coin、个人 Stash、个人资产与 Crew Coin / Vault 严格分账；个人垫付、借款、报销或注资必须单独记账，不自动视为捐赠。
- 核心成员共享团队成长所取得的组织资源与工作条件，但组织资产仍属于 Crew，不自动变为个人财产；具体使用按职责、任务需要与团队约定执行。

## 6. 激活前仅需确认的事项

1. Agency Crew XP Trigger 草案待玩家确认，见 Operations/AGENCY_CREW_TYPE.md 第 6 节。

Hunting Grounds 已确定为 Charterhall 南侧—Charhollow 北缘交界处约 3–4 个相邻街区，Cyphers 为局部控制派系；不再将 Nightmarket 作为候选。Crew XP Trigger 确认后，可进行 Crew 激活验收。以下事项**不阻碍激活**，可在游戏中逐步落实：

- Crew 正式名称（暂以 Agency 作为工作名称，之后可在游戏中命名）。
- Charhollow Lair 的具体建筑、地址、入口与取得过程；Lair 区域和隐蔽性质已经选定。
- Public Office 的租赁地址、布局、人员与对外名义；Upgrade 已选定，具体场景细节可在建立办公室时确定。
- 罗文、薇拉、莉莎的正式职务及其是否以核心成员身份入组；在任命前继续按自主 L3 合作者运行。
- Agency Claim Map 暂不制作，待实际成长需要时再做。

## 7. 激活时初始账本（预设基线；尚未启用）

Crew 正式激活后，初始状态应为：
- Tier 0；Hold Strong；Rep 0；Turf 0；Crew XP 0/8。
- Heat 0；Wanted Level 0；Claims 0；无 Cohort。
- Crew Coin 0；Lair Vault 容量 4 Coin。
- Hunting Grounds 为 Charterhall 南侧—Charhollow 北缘交界处约 3–4 个相邻街区；Cyphers +1（按已选 2 Coin 支出方案激活时结算）。
- 个人资产不并入 Crew；奥兰个人 Coin 3.7 保持独立。
