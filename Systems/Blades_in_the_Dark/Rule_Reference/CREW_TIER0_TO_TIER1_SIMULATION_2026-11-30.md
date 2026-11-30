# Crew Tier 0 → Tier 1｜六类 Crew 前两次 Claim 与晋层模拟

> 日期：2026-11-30  
> 规则基准：中文《暗夜刀锋》V1.3 / 英文 Full Player's Kit v8.2。  
> 本文为规则压力测试，不是官方规则补充，不代表《灰烬与欠账》已经建立 Crew。  
> 本轮目标：用统一的 Score 收益假设，检查六类 Crew 的前两次 Claim、Rep/Turf、Coin、Vault、Faction Status 与第一次 Tier Advancement 是否能闭环。

## 1. 模拟边界与统一假设

为了比较不同 Crew，固定以下输入：

| 输入 | 本轮假设 | 说明 |
|---|---|---|
| 起始 Crew | Tier 0 / Strong Hold / Rep 0 / Turf 0 / Coin 2 | 规则起始基线 |
| 起始 Vault | 容量 4 Coin | 不默认购买 Vault Upgrade |
| 起始 Faction Status | Claim 控制派系均为 0 | 每次夺取不同派系控制的 Claim |
| Score 目标 Tier | Tier 1 | 高于 Crew Tier 0，因此成功 Score 基础 Rep = 3 |
| Score Payoff | 每次 6 Coin | 常规 Score；不计额外 Tithe |
| Score 业务 | 与所选 Crew 的专长 / Claim 条件匹配，且非完全静默 | 使 Claim Payoff 能力按条件生效；完全静默时默认 Rep 为 0，本轮不模拟 No Traces 等例外 |
| Heat | 不影响本轮 Rep/Coin 基础演算；经营收入例子单独设 Heat 0 | 不把不同 Crew 的风险差异伪装成相同事实 |
| War | 无 | War 会额外 +1 Score Heat，并使产生 Coin 的 Claim 收入减半 |
| Claim | 先夺取 1 个 Turf，再夺取 1 个与该 Crew 发展路线匹配的专属 Claim | 两次普通 Score；第二个 Claim 在第二次 Score 结算后才生效 |
| Claim 控制派系 | 两个 Claim 分别由不同的中立派系控制 | 每次成功夺取后，原控制派系通常 Status -2；不假设有受益敌对派系自动 +1 |
| Tier Advancement | 达到 Rep 阈值后，按 Strong Hold 支付新 Tier × 8 Coin | Tier 0 → Tier 1 标准成本 8 Coin |

不纳入骰子成败概率：表格假设两次 Claim Score 和后续 Score 均成功。它测试的是成功后的资源与成长结算，不预测 Score 是否能成功。

**重要规则顺序：**
1. 每次 Score 先按目标 Tier 计算基础 Rep 与 Payoff。
2. 结算在 Score 开始前已持有的 Claim / Ability。
3. 成功夺取的 Claim 在该 Score 结束后才生效，不追溯加成刚完成的 Score。
4. Turf 只在 Turf Claim 成功转移后改变 Rep 晋升阈值。
5. Rep 达阈值后，Strong Hold 可支付 Coin 晋 Tier；晋层后 Rep 清零、Hold 变 Weak。
6. Claim Coin Payoff、Downtime 收入、Crew Coin 容量与 PC 个人 Coin 分开记账。

## 2. 六类 Crew 的前两次 Claim 路线

为尽量让六类路线可比较，本轮采用“一个 Turf + 一个与业务相符的专属 Claim”。Assassins 的 Victim Trophies 经 Turf 连接；Bravos 的 Terrorized Citizens、Cult 的 Offertory、Hawkers 的 Surplus Caches、Shadows 的 Loyal Fence、Smugglers 的 Luxury Fence 均为 Lair 直接邻接节点。具体路线仍以锁定 Crew Sheet 的地图连线为准；如要跳过地图连接路径，仍须先发现机会并承担额外难度。

| Crew | Claim 1 | Claim 2 | 第二个 Claim 的效果 |
|---|---|---|---|
| Assassins | Turf | Victim Trophies | 每次后续 Score +1 Rep |
| Bravos | Turf | Terrorized Citizens | Battle / Extortion Score Payoff +2 Coin |
| Cult | Turf | Offertory | Occult Score Payoff +2 Coin |
| Hawkers | Turf | Surplus Caches | Sale / Supply Score Payoff +2 Coin |
| Shadows | Turf | Loyal Fence | Burglary / Robbery Score Payoff +2 Coin |
| Smugglers | Turf | Luxury Fence | 高阶层目标 Score Payoff +2 Coin |

选择依据：
- Turf 提供实际地盘标记，直接降低晋层所需 Rep。
- Assassins 的 Victim Trophies 是 Rep 加速型 Claim，能检验 Rep 收益的触发时点。
- 其余五类选择可与各自业务匹配的 Payoff Claim，检验“先夺取、后生效”与额外 Coin 结算。
- Bravos 的 Barracks、Cult 的 Cloister、Smugglers 的 Fleet 等组织能力 Claim 仍很重要，但本轮先把“经济晋层闭环”作为主路线；这些组织型 Claim 作为替代路线另行比较。

## 3. Rep 模拟：何时达到 Tier 1 门槛？

两个 Claim 分别夺自不同的中立控制派系：Score 1 后派系 A 从 0 变为 -2；Score 2 后派系 B 从 0 变为 -2。若同一派系控制两项 Claim，或初始 Status 不是 0，应按真实派系账本逐次结算，不可直接套用本表。

Tier 0 Crew 对 Tier 1 目标完成 Score，基础 Rep = 2 + 1 = 3。夺取 1 个 Turf 后，晋层门槛由 12 降为 11。

### Assassins：Turf + Victim Trophies

| 事件 | 基础 Rep | 已持有 Claim 奖励 | 累计 Rep | 阈值 |
|---|---:|---:|---:|---:|
| Score 1：夺取 Turf | +3 | 无 | 3 | 11 |
| Score 2：夺取 Victim Trophies | +3 | Turf 已有；Victim Trophies 尚未生效 | 6 | 11 |
| Score 3：普通 Murder / 相关 Score | +3 | Victim Trophies +1 | 10 | 11 |
| Score 4：普通合格 Score | +3 | Victim Trophies +1 | 11（达到门槛；超出部分不继续累计） | 11 |

注意：这里的累计在 Score 3 后为 10，不是 11；Assassins 仍需要第 4 次成功 Score 才能达到 11。第 4 次 Score 的基础 +3 与 Claim +1 共 +4，但只需补足 1 Rep，超出的 3 Rep 不保留。Victim Trophies 从取得后的下一次 Score 才生效，因此本轮 4 次 Score 达标。

### 其他五类：Turf + Payoff Claim

| 事件 | 基础 Rep | 已持有 Claim Rep 奖励 | 累计 Rep | 阈值 |
|---|---:|---:|---:|---:|
| Score 1：夺取 Turf | +3 | 无 | 3 | 11 |
| Score 2：夺取专属 Payoff Claim | +3 | 无 | 6 | 11 |
| Score 3：匹配业务的 Score | +3 | Payoff Claim 不增加 Rep | 9 | 11 |
| Score 4：匹配业务的 Score | +3 | Payoff Claim 不增加 Rep | 11（达到门槛；超出部分不继续累计） | 11 |

**模拟结果：** 在目标均为 Tier 1、每次 Score 都成功的假设下，六类 Crew 都在第 4 次 Score 达到 Tier 1 的 Rep 门槛。Assassins 的 Victim Trophies 在第 3 次 Score 后把累计推至 10，仍差 1；因此在这组高于 Crew 一 Tier 的目标假设下，它没有让首次晋层少打一场 Score，只减少最后一次 Score 需要补足的 Rep。不能把 +1 Rep 自动等同于少一次 Score。

若目标与 Crew 同为 Tier 0，每次 Score 只有 2 Rep；拥有 1 Turf 后门槛仍为 11，普通路线至少需要 6 次成功 Score。Assassins 在 Victim Trophies 生效后每次 +1 Rep：Score 1–2 累计 4，Score 3–4 累计 10，Score 5 增加 3 Rep 达到门槛 11（超出部分不保留），因此需要 5 次成功 Score。

## 4. Coin 模拟：Payoff Claim 与 Vault 容量

### 4.1 统一现金流

不计 Tithe、Downtime 经营收入、额外资产成本与玩家主动支出：

| 时点 | Assassins（无 Coin Payoff Claim） | 其他五类（第二 Claim 已取得后的匹配 Score） |
|---|---:|---:|
| 起始 | 2 | 2 |
| Score 1：Turf Claim | +6 | +6 |
| Score 2：专属 Claim | +6 | +6 |
| Score 3：匹配业务 | +6 | +8 |
| Score 4：匹配业务 | +6 | +8 |
| 晋层前累计可支配 Coin | 26 | 30 |

Assassins 选择 Victim Trophies 而非 Fixer / Envoy，因此牺牲了 +2 Coin Payoff，换取每次 Score +1 Rep。若选择 Fixer / Envoy 并持续满足客户层级条件，则可改用经济路线：每次符合条件的后续 Score +2 Coin，但不获得 Victim Trophies 的 Rep 加速。

### 4.2 Vault 容量不是可忽略字段

- Crew 起始 Coin 为 2；Crew Treasury / Vault 默认容量为 4。
- 超过容量的 Coin 必须在下一次 Score 前花费，或按规则分发给 Crew 成员；不能让 Crew Coin 账面无限堆积。
- Vault Upgrade 将 Crew Coin 储存容量提高至 8，再次升级提高至 16。
- Score Payoff 可以记在 Crew 金库，也可以按玩家选择分配给 Crew 成员；分配后的 Coin 记录在对应 PC 个人账户，不再占用 Crew Vault 容量。
- PC 个人 Coin 与 Crew Coin 必须分账记录，但它们仍是可支出的 Coin。Tier Advancement 的 Coin 成本可以由 Crew / PC 持有的 Coin 支付；结算时记录具体出资账户，不要求先把 PC Coin 重新存入 Vault。
- PC 个人 Coin 超过 4 时，应将超额存入个人 Stash，或按规则处理；Crew Vault 超额则花费或分配给成员。不要把 Vault 容量误当作整个组织的总财富上限。
- 若使用 Patron，Tier Advancement 成本减半为 4 Coin；它降低总支出，而非单纯解决储存问题。

### 4.3 单人 Crew 的 Coin 分配演算

以一个 PC 的 Crew 为例，按官方默认规则，不使用 Campaign 4:1 Stash 适配：

| 时点 | Crew Vault | PC Coin | PC Stash | 说明 |
|---|---:|---:|---:|---|
| 起始 | 2 | 0 | 0 | 起始 Crew 资金 |
| Score 1 后 | 4 | 4 | 0 | 6 Coin Payoff 分配：Crew Vault 存 2 至容量 4，另 4 分给 PC |
| Score 2 后 | 4 | 4 | 6 | 再得 6 Coin；个人 Coin 超过 4 的部分进入 Stash（官方默认 1:1） |
| Score 3 后（Assassins） | 4 | 4 | 12 | 再得 6 Coin；溢出进入 Stash |
| Score 4 后（Assassins） | 4 | 4 | 18 | 再得 6 Coin；溢出进入 Stash |
| Score 4 后（其他五类） | 4 | 4 | 22 | 第二 Claim 对 Score 3、4 各 +2 Coin，溢出进入 Stash |
| Tier 1 Advancement 后（标准成本） | 0 | 0 | 保留 | 由 Crew Vault 4 + PC Coin 4 支付 8 Coin |
| Tier 1 Advancement 后（Patron） | 0 | 4 | 保留 | 由 Crew Vault 支付 4 Coin；PC Coin 4 保留 |

这张账表只展示账户如何分配，不代表玩家必须采用这种分配方式。Crew Coin 与 PC Coin 仍分别记账，但官方规则允许 Score 收益分配给 PC，且 Coin 用途包括 Crew Tier Advancement；晋层时可从实际持有 Coin 的账户扣除，不必先存回 Vault。

**Campaign 适配提醒：** 《灰烬与欠账》采用的 4 Coin → 1 Stash 是战役约定，不是本节的官方默认 1:1 Stash 存入规则。若在该战役使用本模拟，PC 超额 Coin 的 Stash 转换按战役 4:1 处理；例如 6 Coin 溢出时，4 Coin 可换 1 Stash，剩余 2 Coin 仍须花掉或分配，不能按官方 1:1 全部存入 Stash。Crew Vault 容量、Crew Coin 与 PC Coin 的分账、Tier Advancement 费用仍按各自规则记录。不得把 Crew Coin 直接按 4:1 转成 PC Stash，除非玩家明确进行分配并记录账户转移。

### 4.4 Tier 1 晋层后的账面状态

| 项目 | 标准晋层 | 拥有 Patron |
|---|---:|---:|
| Tier Advancement 成本 | 8 Coin | 4 Coin |
| Rep | 清零 | 清零 |
| Hold | Strong → Weak | Strong → Weak |
| Turf | 保留 1 | 保留 1 |
| Tier | 0 → 1 | 0 → 1 |
| Vault 默认容量 | 4（若无 Vault Upgrade） | 4 |
| 支付账户 | Crew Vault 4 + PC Coin 4；分账记录后直接支付 | Crew Vault 支付 4，PC Coin 可保留 |

**规则边界：** Patron 只折扣 Tier 晋升成本，不折扣 Claim Score 成本、普通 Upgrade、Cohort 替换或其他 Coin 支出。Coin 可以由 Crew 金库或成员个人账户支付；记录出资人及对应账户即可。

## 5. Tier 0 的 Downtime Claim 收入：0d 不等于 0 Coin

收入型 Claim 通常要求“掷等于 Crew Tier 数量的骰子，赚取等于最高骰结果减去 Heat 的 Coin”。

- Tier 0：掷 0d。核心规则的 0d 处理是掷 2d、取较低结果，因此仍可能产生收入。
- Tier 1：掷 1d；Heat 会进一步减少实际收入。
- War：产生 Coin 的 Claim 收入按 War 规则减半，向下取整。
- 不能把 Tier 0 收入写成自动 0，也不能把 0d 偷换成 1d。
- 若骰结果减去 Heat 后没有正收益，不应创造负 Coin；本地运行按 0 Coin 处理，不额外创造债务。

例：Tier 0、Heat 0，0d 掷两枚骰取低值，若结果为 3，则该 Claim 产生 3 Coin；若 Crew 正处于 War，按收入减半规则向下取整为 1 Coin。例子只演示计算，不代表固定收益。

**Tier 0 的期望值比较（模型估算）：** Heat 0 时，0d = 2d 取低的期望值为 91/36 ≈ 2.53 Coin；Tier 1 的 1d 期望值为 3.5 Coin。若每轮 Downtime 都能使用一次收入 Claim，Tier 0 的平均收益略高于“每次匹配 Score +2 Coin”的 Claim；但收入 Claim 会随 Heat 下降，并在 War 中减半，Payoff Claim 则在符合业务条件的 Score 中给出固定 +2。此比较假设每次 Score 后都有 Downtime、每次收入 Claim 可用一次、Heat 0、无 War，不是保证收益。

**策略影响：** 收入型 Claim 在 Tier 0 仍有现金价值；但它们的收入受到 0d 低值规则、Heat 与 War 的影响，不能当作稳定工资。Payoff +2 Coin Claim 则只在匹配业务的 Score 中产生收益，两类 Claim 的现金流时点不同。

常见收入 Claim 入口：Assassins（Vice Den / Protection Racket）、Bravos（Fighting Pits / Protection Racket）、Cult（Vice Den）、Hawkers（Foreign Market / Vice Den）、Shadows（Gambling Den / Drug Den）、Smugglers（Side Business / Vice Den）。具体是否能在当前路线取得，仍按 Claim Map 连接路径判断。

## 6. 六种 Crew 的路线自查结果

### Assassins
- Turf + Victim Trophies 是 Rep 成长路线，不是现金路线。
- Victim Trophies 在取得后的下一次 Score 才加 Rep；不能追溯给夺取它的 Score。
- Fixer / Envoy 是替代经济路线，必须持续满足目标客户层级条件。
- 需在 Crew Sheet 上明确选择“Rep 加速”还是“客户 Payoff”作为早期 Claim 方向。

### Bravos
- Turf + Terrorized Citizens 适合 Battle / Extortion 业务；只有符合条件的 Score 才 +2 Coin。
- 若主要执行 Sabotage / Smash & Grab，Terrorized Citizens 不会自动提高所有业务的 Payoff；可考虑 Street Fence、Warehouses 或 Cohort 路线。
- Barracks 是组织能力路线：Thugs Cohort +1 Scale；Blood Brothers 可赋予 Thugs Type，但不会自动把 Claim 变成现金收益。

### Cult
- Turf + Offertory 只在 Occult Score 中兑现 +2 Coin。
- 若主要 Score 是普通 Acquisition / Consecration，Offertory 可能长期无法兑现；应评估 Cloister、Sanctuary 或其他场所 Claim。
- Ancient Obelisk 的 Stress 减免是持续成本优势，不应与 Coin Payoff 直接等价。

### Hawkers
- Turf + Surplus Caches 只在 Sale / Supply Score 中 +2 Coin。
- Show of Force / Socialize 是 Crew 的其他偏好业务，但 Surplus Caches 的收益文字并不覆盖它们；Local Graft 才针对 Show of Force / Socialize。
- Market 与 Accord 的虚拟 Turf 计数不能代替真实 Turf Claim 的地理收益。

### Shadows
- Turf + Loyal Fence 只在 Burglary / Robbery Score 中 +2 Coin。
- 若 Crew 主要跑 Espionage / Sabotage，应优先考虑 Covert Drops；不能因为 Shadow 的 XP Trigger 覆盖四类业务，就假定同一个 Fence 覆盖全部。
- Informants 的 Gather Information +1d 是准备效率，不是直接 Coin 收入；它能间接降低 Score 信息成本与不确定性。

### Smugglers
- Turf + Luxury Fence 只在涉及高阶层目标的 Score 中 +2 Coin；普通底层目标不适用。
- 货物类别影响业务和 XP Trigger，但不能替代 Luxury Fence 的目标层级条件。
- Fleet 提供 Cohort 载具，改变组织运输能力；它的价值不直接体现在 Coin 收支表中。

## 7. 规则问题、修正与运行时优化

### Finding F-01｜Tier 0 收入型 Claim 被误读为“没有收入”
- **发现：** 简化速查表只写“Tier Roll”，容易让 GM 把 Tier 0 误当作 0 个结果/0 Coin。
- **核验：** 核心规则明确 0d 时掷 2d 取较低结果；Claim 的收入公式仍可结算。
- **修正：** 在 Claim Reference、Campaign Quick Reference 与回归测试中加入 0d 处理提示。

### Finding F-02｜Claim 收益时点容易追溯错误
- **发现：** 如果 Score 本身夺取一个 +2 Coin / +1 Rep Claim，容易错误地把收益加在夺取该 Claim 的 Score 上。
- **核验：** Claim 在 Score 成功后才由 Crew 持有，收益从持有后适用。
- **修正：** 将“先结算当前 Score Payoff，再转移 Claim，再启用收益”加入标准流程。

### Finding F-03｜Crew Coin 与 PC Coin 的支付账户边界需要明确
- **发现：** 简化速查容易把 Crew Vault 容量误当成整个组织的总财富上限，或误以为 Tier Advancement 只能从 Crew Vault 支付。
- **核验：** 官方 Coin 规则允许 Score Payoff 记入 Crew Sheet，或分配给 Crew 成员；Coin 用途明确包括支付 Crew Tier Advancement。个人 Coin 与 Crew Coin 是不同账目，但分配给成员的 Coin 仍可用于规则允许的支出。
- **修正：** 晋层成本可由 Crew 或成员持有的 Coin 支付；记录每笔出资来源，不需要先把 PC Coin 存回 Crew Vault。Vault 只决定 Crew 金库储存容量，不是组织全部可动用资金的上限。
- **边界：** 本模拟不将个人 Stash 自动视为 Coin；若要从 Stash 取现，按核心规则每移除 2 Stash 获得 1 Coin。Campaign 采用的 4 Coin → 1 Stash 约定属于个人财富处理的战役适配，不改变 Crew Vault 容量。

### Finding F-04｜Payoff Claim 的业务条件需要写进 Score 结算表
- **发现：** Claim 摘要只列“+2 Coin”，容易在不匹配的 Score 上误加。
- **修正：** 每次 Score 结算前按 Claim 的业务类型、目标阶层和触发条件检查；不满足时不加 Coin。

### Finding F-05｜Assassins 的 Rep Claim 不是立即加速夺取它的 Score
- **发现：** 若 Victim Trophies 在第二次 Score 结束后取得，不能把 +1 Rep 回填到第二次 Score。
- **修正：** 从下一次 Score 开始生效；本模拟因此仍需第四次 Score 才到 11 Rep。

### Finding F-06｜Victim Trophies 是否缩短晋层周期取决于目标 Tier
- **发现：** 对 Tier 1 目标，基础每次 +3 Rep，拥有 1 Turf 后 11 Rep 即可晋层；四次 Score 本来就能达标，Victim Trophies 不会把四次缩短为三次。
- **对照：** 对 Tier 0 目标，基础每次 +2 Rep；普通路线需要 6 次 Score，而 Victim Trophies 从取得后的下一次 Score 起 +1 Rep，模拟可在第 5 次达标。
- **修正：** 不把 Victim Trophies 宣传为无条件缩短晋层时间。目标层级较低、Rep 获取偏慢时价值更高；面对高于自身 Tier 的目标时，Fixer / Envoy 的 Coin 路线可能更有吸引力。

## 8. 回归用例

| ID | 输入 | 预期 |
|---|---|---|
| CT1-01 | Tier 0 拥有 income Claim，进行 Tier Roll | 0d → 2d 取低；不是自动 0 Coin |
| CT1-02 | Tier 0 income Claim，2d 结果 5 / 3，Heat 0 | 取 3，按 Claim 收入公式结算 |
| CT1-03 | Tier 0 income Claim，0d 结果结算后处于 War | 先按 Claim 公式计算收入，再按 War 规则减半并向下取整 |
| CT1-04 | Score 成功夺取 +2 Coin Payoff Claim | 当前 Score 不获得新 Claim 的 +2；后续匹配 Score 才生效 |
| CT1-05 | Score 成功夺取 Victim Trophies | 当前 Score 不获得 +1 Rep；后续 Score 才获得 |
| CT1-06 | Crew Tier 0、Rep 10、Turf 1，成功完成 Tier 1 目标 Score | 基础 +3 Rep 后达到门槛 11；触发晋层选择 |
| CT1-07 | Crew Tier 0、Rep 9、Turf 1，完成 Tier 1 目标 Score | 获得 +3 Rep，达到 11 Rep 晋层门槛；多出的 Rep 不继续累计 |
| CT1-08 | Tier 0 Strong Hold 晋 Tier 1 | 支付 8 Coin；Rep 清零；Hold 变 Weak |
| CT1-09 | Tier 0 Strong Hold 拥有 Patron 晋 Tier 1 | 成本减半为 4 Coin；其他支出不折扣 |
| CT1-10 | Tier 0 默认 Vault 4，Crew Coin 超过 4 | 处理超额：花费或分配给 Crew 成员；不得无记录保留超额 Crew Coin |
| CT1-11 | PC 个人 Coin 与 Crew Coin 混合支付 Tier Advancement | 可使用已分配给 PC 的 Coin 支付；保留账户分账，并记录出资来源，不要求先存回 Crew Vault |
| CT1-12 | Bravos Terrorized Citizens，执行 Sabotage Score | 不获得该 Claim 的 +2 Coin |
| CT1-13 | Hawkers Surplus Caches，执行 Show of Force Score | 不获得该 Claim 的 +2 Coin；若持有 Local Graft 再按其条件判断 |
| CT1-14 | Shadows Loyal Fence，执行 Espionage Score | 不获得该 Claim 的 +2 Coin；Covert Drops 才覆盖 Espionage / Sabotage |
| CT1-15 | Smugglers Luxury Fence，目标为同阶或低阶 | 不获得高阶层目标的 +2 Coin |
| CT1-16 | Assassins Victim Trophies 已持有，完成后续 Score | +1 Rep；若刚取得则不追溯当前 Score |
| CT1-17 | Crew 持有 Turf Claim 与普通 Claim | Turf 增加 Turf 并降低 Rep 阈值；普通 Claim 只提供自身收益 |
| CT1-18 | Score 夺取 Claim，原控制派系 Status 0 | 按 Claim 夺取规则通常 -2 Status；只对明确受益的敌对派系考虑 +1 |

## 9. 本轮验收

- 六种 Crew 均完成统一输入的前两次 Claim 与 Tier 0 → Tier 1 成长模拟。
- Rep 计算已按“目标 Tier 比 Crew 高 1 → 每次成功 Score +3 Rep”执行。
- 所有新 Claim 均从夺取 Score 结束后生效，没有追溯奖励。
- Coin 模拟使用常规 Score Payoff 6 Coin；Payoff Claim 只在后续匹配 Score 中加 +2。
- 0d 收入 Claim 已核对：Tier 0 不等于自动零收入。
- Tier 0 → Tier 1 的标准成本 8 Coin；Patron 折半为 4 Coin。Coin 可以分配给 PC 并用于 Tier Advancement，不要求全部留在 Crew Vault。
- Crew Vault 与 PC Coin 分账；Score Payoff 分配给 PC 后仍可用于 Tier Advancement，不需要先存回 Crew Vault。
- 每次 Claim 夺取通常使其原控制派系 Status -2；本模拟采用两个不同的中立派系，因此最终分别为 -2。
- 人工场景追踪 18/18 完成；自动化引擎验证与真人实战尚未执行。
- 本文不改变任何正式 Campaign 的 Crew 状态；《灰烬与欠账》仍未建立 Crew。
