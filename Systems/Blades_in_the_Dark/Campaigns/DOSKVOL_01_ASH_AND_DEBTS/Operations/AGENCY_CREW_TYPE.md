# Agency｜自定义 Crew Type 设计

> Campaign Table Adaptation · 灰烬与欠账专用  
> 版本：v0.1  
> 状态：创建选项已锁定；Crew XP Trigger 草案待玩家确认；Claim Map 暂缓。  
> 本文件不是官方 Crew Type，不得用于其他 Campaign，除非另行适配。

## 1. 组织定位

**Agency（事务所）** 是以专业调查、情报搜集、追踪、寻人、秘密行动与武装保护为核心的私人事务组织。

它不是单纯的黑帮，也不是只做合法业务的传统侦探社。组织可以承接合法、灰色或黑色委托，包括贵族不便公开处理的事务；判断是否接受委托时，报酬、风险、客户、责任与组织底线都重要，不能只看钱。

长期目标是建立稳定、可持续、能在多斯科沃权力结构中存在的事务所，争取被官方容忍甚至接受，同时保留与商业组织、贵族、犯罪势力及其他机构合作的空间。暴力用于自保、保护客户与执行必要行动，不是组织唯一或主要的业务价值。

### 组织结构原则

- 公开办公室与秘密 Lair 分离。
- 公开文职人员只承担接待、文书与正常经营，不承担枪火风险，也不自动知悉秘密据点或秘密业务。
- 组织应有足够能力保护自己与委托人，但不以无止境扩张地盘为目标。
- 核心成员有独立判断、个人生活与拒绝权；不得把合作伙伴当作 Cohort 或随叫随到的工具。
- 合法性与道德性分开判断：合法不自动等于正当，秘密不自动等于犯罪。

## 2. Crew Type 规则身份

- 类型：**Agency**（自定义 Crew Type）。
- 主要业务：Investigation。
- 起始经营领域：Hunting Grounds（Campaign Custom；Agency 采用标准 Hunting Grounds 规则）。
- Crew Type 不禁止其他业务；它定义组织的常见业务、XP 方向与发展特色。
- 经济、Tier、Hold、Rep、Turf、Coin、Vault、Heat、Wanted、Claims、Cohort 与 Downtime 继续使用《暗夜刀锋》V1.3；本 Campaign 已启用的 Deep Cuts 覆盖只按现有规则绑定处理。

### Preferred Operation：Investigation

当 Score 同时满足以下条件：
1. 位于 Agency 自己的 Hunting Grounds；
2. 业务类型属于 Investigation；

则按标准 Hunting Grounds 规则：
- 相关 Gather Information Rolls +1d；
- 获得一项免费的额外 Downtime Activity，且必须用于该 Score 的准备。

此奖励不适用于 Hunting Grounds 之外的调查，也不自动适用于单纯护卫、战斗或商业委托。

### Hunting Grounds 领域适配

Agency 是自定义 Crew Type，采用标准 Hunting Grounds 模型：约三至四个城市街区。当前已选“商业区”作为概念区域，并选 Cyphers 为区域控制派系。按地区索引，Nightmarket（夜市）是最符合商业市场、新富阶层与地下俱乐部的候选 District；此映射仍待玩家确认，3–4 个街区边界也尚未确定。Cyphers 为 Tier II / Strong Hold 的城市信使行会，Crew 选择其作为局部区域控制派系，不代表其控制整个 District。

创建时已选择在 Crew 激活时支付 2 Coin，取得 Cyphers +1 Status。标准 Crew 起始 2 Coin 扣除此项后，激活时 Crew Coin 余额为 0。

## 3. 初始声望与 Lair

- Reputation：**Professional**。
- Lair District：**Charhollow**。
- Lair 形态：不起眼、隐蔽的场所；具体建筑、地址、出入口与取得过程留待游戏中确定。
- Lair 与 Public Office 分离；奥兰在辉石区的私人住宅不是 Crew Lair。

## 4. 起始 Upgrades

标准 Crew 创建时，两项 Crew Type 预设升级 + 玩家额外选择两项，共四项。

| 来源 | Upgrade | 规则效果 / 边界 |
|---|---|---|
| Agency 预设 | Insight Training | 在相应 Training 活动中，Insight XP 按 Training Upgrade 规则结算 |
| Agency 预设 | Documents Quality | 提高 PC 文件类物品的 Quality；不自动提供文件、档案或官方访问权 |
| 玩家追加 | Public Office（自定义） | 提供一个小型公开营业办公室：接待空间、办公桌、基础文书与客户会面环境。可作为真实商业地址使用；不自动提供官方关系、政府保护、员工、额外安全或秘密业务掩护能力 |
| 玩家追加 | Client Registry（自定义） | 建立持续维护的客户名录，记录客户身份、联系方式、委托历史、专业领域与引荐关系；可用于重新联系旧客户、追溯委托来源、识别重复客户与业务关系。它提供信息检索基础，不额外给予固定 +1d 或自动新客户 |

Public Office 与 Client Registry 各占一个标准 Upgrade 格。未选购的其他 Upgrade 不视为已拥有。

## 5. 起始 Special Ability 选项

Agency 的七项能力选项为自定义清单。当前选择 **No Traces**；其余能力仅作为未来可选项，不同时生效。

### No Traces（不留痕迹）｜已选择

沿用 Assassins Crew Ability 原规则：当 Crew 将行动完全处理得悄无声息、无人知晓时，原本会获得 0 Rep；拥有此能力时改为获得该 Score 原本 Rep 的一半，向上取整。Downtime 结束时若 Crew Heat 为 0，额外获得 +1 Rep。

### Casebook（案件档案）

当 Crew 对已有正式调查档案/案件卷宗所涉及的目标执行 Score 时，该 Score 第一次 Gather Information Roll +1d。档案必须先通过游戏中的调查、委托或合法取得建立；不能凭空拥有目标资料。与 Hunting Grounds 的 +1d 来自不同来源，若未来选取此能力，应按实际触发条件逐项判断，不把同一次奖励重复计算。

### High Society（上流社会）

Downtime 结束时减少 1 Heat；针对城市上层社会、贵族与精英圈层 Gather Information 时 +1d。只在相关人物、地点与信息渠道确实涉及上层社会时生效。

### Professional Network（专业网络）

通过已经建立的专业关系 Acquire Asset 时 +1d。仅适用于确有关系基础的资产或服务，例如调查设备、专业工具、文件、车辆或特殊专业服务；仍需正常支付成本与满足虚构前提，不自动取得永久资产。

### Bodyguards（保镖）

当 Crew 成员保护客户、同伴或撤离对象，且面临直接威胁人身安全的后果时，获得 +1d 对应防护检定。Campaign Deep Cuts 适配：若该规则情境使用 Push Yourself 代替 Resistance Roll，则转为对应属性的 Push Yourself +1d；只适用于保护目标，不适用于主动攻击或一般调查风险。

### All Hands（全员出动）

Downtime 期间，一名 Crew Cohort 可替 Crew 执行一项 Acquire Asset、Reduce Heat 或 Long-Term Project 活动。没有 Cohort 时此能力没有可用对象；不把 L3 合作者自动视为 Cohort。

### Patron（赞助者）

Crew 提升 Tier 时，所需 Coin 成本减半。需要实际存在并能提供支持的赞助关系；Favorite Contact 洛克不会自动让 Crew 获得此能力。Agency 当前未选择 Patron。

## 6. Crew XP Trigger｜已锁定

Agency 使用标准 Crew Advancement 的四项检查结构；第一项业务触发按 Agency 的核心业务定义：

1. **执行适合 Agency 的业务：** 当 Crew 成功完成以调查、情报搜集、追踪、寻人、秘密调查或专业私人调查为核心的 Score 时，获得 Crew XP。此业务触发不要求 Score 位于 Hunting Grounds；Hunting Grounds 的额外 Gather Information 与准备活动奖励仍只在该领域内执行 Investigation 时生效。
2. **挑战更高地位：** 与高于 Crew 当前 Tier / 地位的挑战或更危险的对手周旋时，获得 Crew XP。
3. **发展声望：** 巩固 Crew 的既有声望，或建立新的组织声望时，获得 Crew XP。
4. **体现组织本质：** 在行动中展现 Agency 的目标、驱力、内部冲突或组织核心特质时，获得 Crew XP。

每项触发按标准 Crew Advancement 规则结算：发生一次记 1 XP；多次发生或以重大方式发生记 2 XP。仅仅赚到 Coin 不触发第一项；合法、灰色或黑色不是 XP 判断标准，核心在于 Score 是否体现 Agency 的调查业务。纯战斗或纯护卫委托若没有调查/情报核心，不触发第一项业务 XP。

本规则是本 Campaign 对自定义 Agency Crew Type 的锁定适配；不改变标准 Crew 的 XP 结算时点、进度阈值或其他升级规则。
## 7. Claim Map 与后续成长

- Agency 没有官方 Claim Map；当前不预先制作完整地图。
- Crew 正式激活后，按实际经营、客户网络、专业服务、社会关系与组织需求逐步设计可发现的 Claim。
- 不因为自定义 Crew Type 而新增资源轨道或改写 Claim、Turf、Tier 与经济规则。
- Claim 的地点、原控制派系、夺取 Score、Status 变化和收益必须逐项记录；未取得的 Claim 不提供收益。

## 8. 已确认派系关系（建团时）

| 派系 | Status 变化 | 原因 |
|---|---:|---|
| City Council | +2 | +1：协助取得 Public Office；+1：Favorite Contact 洛克的友好派系 |
| The Wraiths | -2 | Client Registry 建立专业客户情报网络，削弱其依靠秘密信息与情报勒索形成的优势；替代原拟定的 Inspectors -2 |
| Spirit Wardens | -1 | Favorite Contact 洛克的敌对派系 |
| Cyphers | +1 | Hunting Grounds 选择支付 2 Coin，换取其容忍与 +1 Status |
| Inspectors | 无变化 | 用户决定不以官方督察机构作为建团敌对派系 |

以上为 Crew 创建时的组织 Status 变化，不与奥兰个人私人关系混记。当前基于中立 0 起算；如激活前发现既有 Crew Status 来源，先核对再合并。

## 9. 当前状态与待定项

- Agency 创建状态：**SETUP_IN_PROGRESS**；尚未标记 CREW_ACTIVE。
- Crew 工作名称暂用 Agency；正式名称可在游戏中决定，不阻碍激活。
- Hunting Grounds：已选 Charterhall 南侧—Charhollow 北缘交界处，范围约 3–4 个相邻街区；Cyphers 为该局部区域控制派系。此为已确认选址，不再待选 District。
- Lair：Charhollow 与隐蔽、不起眼的性质已选；具体建筑与地址可在游戏中确定，不阻碍激活。
- Public Office：已选为起始 Upgrade；实际地址、租赁细节与日常人员可在游戏中确定，不阻碍激活。
- Favorite Contact：洛克（Lord Scurlock）；不自动等于 Patron Ability。
- 正式核心成员与职务：尚未任命；罗文、薇拉、莉莎保留自主性。
- Crew XP Trigger：第 6 节已锁定。
- Crew Claim Map：暂缓，按实际成长需要逐步建立。
