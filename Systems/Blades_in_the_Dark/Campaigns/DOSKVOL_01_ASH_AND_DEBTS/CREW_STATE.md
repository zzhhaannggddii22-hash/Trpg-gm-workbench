# Agency Crew State｜灰烬与欠账

> **状态：SETUP_IN_PROGRESS**（创建选项已基本确定；尚未正式激活）  
> 工作名称：Agency（正式名称可在游戏中命名）  
> 规则：Blades in the Dark V1.3 + Campaign 已启用的 Deep Cuts 适配  
> 设计规则：[AGENCY_CREW_TYPE.md](./Operations/AGENCY_CREW_TYPE.md)

## 1. Crew 身份

| 字段 | 当前值 |
|---|---|
| Crew Type | Agency（Campaign Custom） |
| Crew Name | Agency（工作名称） |
| Tier | 0（激活基线） |
| Hold | Strong（激活基线） |
| Rep | 0（激活基线） |
| Turf | 0（激活基线） |
| Crew XP | 0/8（激活基线；XP Trigger 待确认） |
| Heat | 0（激活基线；未启用） |
| Wanted Level | 0（激活基线；未启用） |
| Claims | 0（激活基线） |
| Cohort | 无 |
| Reputation | Professional |
| Preferred Operation | Investigation |
| Special Ability | No Traces |
| Favorite Contact | 洛克（Lord Scurlock） |

## 2. Lair 与 Hunting Grounds

- **Lair District：Charhollow。** 选择不起眼、隐蔽的场所；具体建筑、地址、出入口和取得过程留待游戏中确定。
- **Hunting Grounds：Charterhall 南侧—Charhollow 北缘交界处，约 3–4 个相邻街区。** 这是玩家此前已确认的选址，与 Cyphers 的局部活动范围相邻。不是 Nightmarket，也不是待重新选择的商业区候选。
- **区域控制派系：Cyphers（密送人行会，Tier II / Strong Hold）。**
- **建团处理：** 已选择在 Crew 激活时支付起始 2 Coin，换取 Cyphers 对该 Hunting Grounds 的容忍，并获得 +1 Status。
- 本区域按标准 Hunting Grounds 规则运作；Agency 的 Preferred Operation 为 Investigation。仅当 Score 位于此 Hunting Grounds 且业务属于 Investigation 时，相关 Gather Information +1d，并获得一项专用于该 Score 准备的免费 Downtime Activity。

## 3. 起始 Upgrades

| 来源 | Upgrade | 状态 |
|---|---|---|
| Agency 预设 | Insight Training | 已选；激活后生效 |
| Agency 预设 | Documents Quality | 已选；激活后生效 |
| 玩家追加 | Public Office | 已选；激活后生效，实际办公室地址、租赁与人员待游戏中落实 |
| 玩家追加 | Client Registry | 已选；激活后生效，维护客户身份、联系方式、委托历史、专业领域与引荐关系 |

四项升级符合标准 Crew 创建数量。Public Office 与 Client Registry 各占一个 Upgrade 格；其自定义规则边界见 Agency Crew Type 文档。

## 4. 起始资金与资产边界

- 标准起始 Crew Coin：2。
- 已选定激活时支付 Cyphers：2 Coin。
- **激活后 Crew Coin 余额：0。** 当前尚未启用 Crew 金库账本。
- Lair Vault 容量：4 Coin。
- 奥兰个人 Coin：3.7，完全独立；不从个人账户支付上述 2 Coin，也不把个人余额并入 Crew。
- 个人资产、个人 Stash 与 Crew Coin / Vault 分账。个人垫付、借款、报销或注资必须单独记账。

## 5. 建团派系关系

以下均为 Crew 组织 Status，不等同于奥兰个人关系；数值为建团时已选定、待 Crew 激活时写入的初始关系：

| Faction | Crew Status | 来源 |
|---|---:|---|
| City Council | +2 | Public Office 升级帮助 +1；Favorite Contact 洛克的友好派系 +1 |
| The Wraiths | -2 | Client Registry 建立专业客户情报网络，损害其秘密情报与勒索优势；替代原拟定的 Inspectors -2 |
| Spirit Wardens | -1 | Favorite Contact 洛克的敌对派系 |
| Cyphers | +1 | Hunting Grounds 支付 2 Coin |
| Inspectors | 无变化 | 不设为建团敌对派系 |

以上变化按中立 0 起算；City Council 两次 +1 来源不同，合计 +2。Favorite Contact 使用标准 +1 / -1 关系强度，不提高为 +2 / -2。

## 6. Agency XP Trigger

草案待玩家确认；建议沿用标准 Crew Advancement 的四项检查结构：

1. 成功执行 Agency 擅长的业务：以调查、情报搜集、追踪、寻人、秘密调查或专业私人调查为核心的 Score。
2. 挑战更高地位：与高于 Crew 当前 Tier / 地位的挑战或更危险的对手周旋。
3. 发展声望：巩固既有组织声望或建立新的声望。
4. 体现组织本质：在行动中展现 Agency 的目标、驱力、内部冲突或核心特质。

每项按标准规则检查：发生一次记 1 XP；多次发生或以重大方式发生记 2 XP。仅仅赚到 Coin 不触发第一项；合法、灰色或黑色不是判断标准。纯战斗或纯护卫 Score 若没有调查/情报核心，不触发第一项业务 XP。详细规则见 [AGENCY_CREW_TYPE.md](./Operations/AGENCY_CREW_TYPE.md) 第 6 节。

## 7. 人员与治理

- 奥兰：组织发起者与最终决策者。
- 罗文：愿意承担日常经营与账目工作；尚未正式任命职务或确定正式成员身份。
- 薇拉：愿意参与根据地安全与实用建设；尚未正式任命职务或确定正式成员身份。
- 莉莎：愿意参与装备管理与行动准备；尚未正式任命职务或确定正式成员身份。
- 三位 L3 合作者均有独立生活、目标、判断、资源与拒绝权；不自动转化为 Cohort、免费骰池或服从性员工。
- 公开办公室与秘密 Lair 分离；公开文职人员不承担枪火风险，也不自动知悉秘密业务。

### 组织财务约定

- Crew 公账对核心成员开放，组织收入、支出与用途保持透明。
- Score 收益：50% 进入 Crew 基金，另外 50% 由该次实际参与者平分。
- 资产分红：50% 进入 Crew 基金，另外 50% 由核心成员平分；具体资产净收益、维护成本、税费与成员名单在实际产生分红前明确。
- Crew 基金优先投入组织运营、办公室、据点、装备、客户关系与长期发展。
- 组织资产属于 Crew，不自动成为个人财产；个人 Coin、Stash 与资产独立。

## 8. 后续可在游戏中处理（不阻碍激活）

- Crew 正式名称。
- Charhollow Lair 的具体建筑、地址、入口与取得过程。
- Public Office 的租赁地址、布局、文职人员与对外名义。
- 罗文、薇拉、莉莎是否正式加入，以及各自职务。
- Claim Map：暂不预制，随实际业务、客户网络、社会关系与组织成长逐步设计。

Agency 尚未正式激活。当前唯一待玩家确认的自定义规则项是 Agency XP Trigger；用户没有明确下达正式激活指令，因此不提前运行 Crew 级账本。上述其余事项不阻碍后续激活。