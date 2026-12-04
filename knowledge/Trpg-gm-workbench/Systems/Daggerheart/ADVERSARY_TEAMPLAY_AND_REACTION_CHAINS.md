# Daggerheart｜敌人协同与多单位触发审计

> 规则基准：用户指定的中文版 1.3；仅将中文 HTML SRD 可直接定位的卡面文本列为已核验。
> 范围：多单位 Spotlight、盟友协同、跨敌人 Reaction 与共享伤害事件。目标是确保规则不漏结算、不重复收费；不在本文件中优化战术 AI 或战斗节奏。
> 核对日期：2026-12-02。
> 来源：中文版敌人数据页 https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/；主持规则 https://www.daggerheart.cn/SRD/running-a-game/

## 1. 本轮核心结论

1. **多名盟友被一次 Feature 聚焦，不等于多次独立 GM Action。** 以卡面明示的整项 Feature 作为成本单位；按其目标数量与范围执行，不按被聚焦盟友人数重复收取 Feature 成本或额外 GM Action 成本。
2. **被聚焦的每名敌人仍是独立的 Spotlight 对象。** 对每名实际获得 Spotlight 的敌人，分别检查其 Relentless (X) 次数、以 Spotlight 为触发条件的 Feature、状态限制和可执行行动。
3. **聚焦盟友可能触发其他敌人的 Reaction。** 例如 Secret-Keeper 的 Our Master’s Will。检查必须覆盖“被聚焦的盟友”，而不只是发起 Feature 的领袖。
4. **Reaction 可以修改另一个敌人造成的伤害，而不产生第二次攻击。** Vault Guardian Turret 的 Concentrate Fire 将炮台普通攻击伤害加到原伤害掷骰；这属于同一伤害事务的附加伤害，不应虚构一次炮台攻击掷骰或额外 Spotlight。
5. **一个战场事件可以触发多个敌人各自的 Reaction。** 逐个检查符合条件的敌人和各自资源；同一 Reaction 对同一触发事件不得重复结算。
6. **卡面明确的集体攻击与伤害合并规则优先。** Head Guard 的 On My Signal 触发时，所有符合条件的弓箭手各自发动普通攻击；若多名弓箭手命中同一目标，将其伤害合并计算。
7. **规则没有明确的多重 Reaction 先后时，不擅自把卡面列表顺序解释为优先级。** 先识别所有符合条件的 Reaction，再按已确认的规则处理；若顺序会改变结果且资料未定义，记录待核并使用明确的 Campaign Binding 裁定。

## 2. 已核验卡面

| 卡面 | 明确文本与规则含义 | 运行边界 |
|---|---|---|
| Jagged Knife Lieutenant / Tactician | 当 Lieutenant 获得 Spotlight 时，可标记 1 Stress，同时聚焦 Close 范围内两名盟友 | 一次 Feature 成本；Lieutenant 与两名盟友都要纳入 Spotlight 检查。不要把盟友聚焦误算成两次额外 GM Action |
| Head Guard / Rally Guards | 花费 2 Fear，聚焦 Head Guard 与 Far 范围内最多 2d4 名盟友 | 2 Fear 是整项 Feature 的明示成本；对每个实际被聚焦的盟友检查各自触发器。不得按盟友数量重复收取 2 Fear |
| Spellblade / Move as a Unit | 花费 2 Fear，聚焦 Far 范围内最多五名盟友 | 同上；卡面授予的多目标 Spotlight 本身不是五笔普通额外 Spotlight 购买 |
| Secret-Keeper / Seize Your Moment + Our Master’s Will | Seize Your Moment 花费 2 Fear，聚焦 1d4 名盟友；这些盟友以此方式被聚焦时，其攻击造成一半伤害。Our Master’s Will：当你聚焦 Far 范围内盟友时，标记 1 Stress 获得 1 Fear | Seize Your Moment 的成本与半伤效果按卡面处理。Our Master’s Will 的触发对象是被聚焦的盟友，而不是仅限 Secret-Keeper 自身；多目标聚焦时 Reaction 的触发次数/一次性边界，公开卡面未明确，见待核项 |
| Secret-Keeper / Fallen Hounds | 每场景一次；Secret-Keeper 标记至少 2 HP 时，可标记 1 Stress 召唤 Demonic Hound Pack，且该群立即获得 Spotlight | 召唤、Stress 成本和即时 Spotlight 都是 Reaction 文本效果；不另加普通聚焦费用。继续检查新敌人的 Spotlight 触发器与行动限制 |
| Giant Beastmaster / Two as One | Beastmaster 获得 Spotlight 时，可同时聚焦其控制中的一只 Tier 1 动物敌人 | 这是 Passive 对聚焦结果的扩展；不另收 Feature 成本。动物仍是独立敌人，检查其自身状态、限制与 Spotlight 触发器 |
| Giant Beastmaster / Deadly Companion | 每场景两次，召唤一只受其控制的 Tier 1 动物；动物出现在 Close 范围并立即获得 Spotlight | 每次召唤按卡面次数限制；动物的即时 Spotlight 继续触发其自身的 Spotlight 相关规则 |
| Master Assassin / Strike as One | 标记 1 Stress，聚焦数量等于其未标记 Stress 的其他刺客 | 数量由发动时的未标记 Stress 决定；只计算一次并记录实际被聚焦者。每名刺客分别检查其自身规则 |
| Head Guard / On My Signal | Countdown (5)；Head Guard 首次获得 Spotlight 时启动；PC 每次进行 Attack Roll 时推进。触发时所有 Far 范围内弓箭手，对各自攻击范围内最近目标进行具有 Advantage 的普通攻击；多名弓箭手命中同一目标时合并伤害 | Countdown 触发是环境/敌人卡面规定的效果，不需要再为每名弓箭手购买 Spotlight 或支付 Fear。每名弓箭手的攻击仍须各自按卡面与攻击规则结算 |
| Vault Guardian Turret / Concentrate Fire | 当另一名敌人对 Turret Far 范围内目标造成伤害时，可标记 1 Stress，将 Turret 的普通攻击伤害加到该伤害掷骰 | 是对原伤害掷骰的附加伤害，不是炮台另做一次攻击；不额外产生攻击掷骰、命中判定或 Spotlight。对原伤害事务继续执行适用的伤害类型、阈值与防护检查；若伤害类型组合或其他防护交互未被规则明确覆盖，记录待核 |
| Hellwing / Bloodbath | Hellwing 受到 Major 或更高伤害时，区域内其他生物受到 3d10 魔法伤害；其在后续 GM Turn 获得 Spotlight 时，区域内其他生物受到 3d6 魔法伤害 | 首次受伤触发与后续 Spotlight 触发是两个不同事件。不要把后续 GM Turn 的 Spotlight 伤害提前到首次触发，也不要把一次 Spotlight 同时重复套用两段效果 |

## 3. 多单位 Spotlight 的统一检查

每次 Feature 或 Passive 使多个敌人获得 Spotlight：

1. 记录发起者、Feature、整项资源成本、目标数量和实际目标名单。
2. 对每名被聚焦敌人分别建立 Spotlight 事件记录；同一 Feature 的整项成本只支付一次，除非卡面明确规定逐目标收费。
3. 对每名敌人分别检查：
   - 本 GM Turn 内已被 Spotlight 次数及 Relentless (X) 上限；
   - 以“被聚焦 / 获得 Spotlight”为触发条件的 Countdown、Reaction 或 Passive；
   - Slow / Slow Firing、Temporary 状态清除、Token、Evolution 等会改变其本次行动的规则；
   - 位置、范围、视线、目标合法性与自身资源。
4. 只执行 Feature 实际授予的聚焦和行动，不把“被聚焦”扩张成卡面未授予的额外攻击、移动或 Feature 使用。
5. 记录所有由这些 Spotlight 新触发的事件；若事件又触发 Reaction 或召唤新单位，继续逐项检查。
6. 完成规则结算后，再把协同表现写进叙事。玩家看到的是指挥、掩护、包抄、齐射或召唤，不需要看到内部成本账目。

**次数与成本分开记账：** Feature 的 Fear / Stress 成本按 Feature 文本结算；Relentless (X) 是每 GM Turn 内单个敌人被聚焦次数上限，不能拿来替代成本判断。一个多目标 Feature 可能让多个敌人各自获得 Spotlight，因此应逐个更新每名敌人的次数；不把一个敌人的次数错误地记到整个敌方阵营共享池中。

## 4. 跨敌人 Reaction 与共享事件

当一个 PC / NPC / 敌人事件发生时：

1. 识别事件类型：Attack、Damage、DamageGrade、HPMarked、Spotlight、Movement、Defeated、FearResult 等。
2. 扫描战场中所有可能受该事件影响、且当前仍在场/有效的敌人；按各自卡面检查触发条件、范围、目标、每场景次数和资源。
3. 逐个登记符合条件的 Reaction。一个 Reaction 已经触发，不代表其他敌人的 Reaction 自动失效。
4. 处理 Reaction 的明确成本与效果；若产生新事件（伤害、移动、状态、召唤、Spotlight），为新事件建立新的事件记录并再次检查。
5. 对同一 Reaction、同一触发事件只结算一次；但同一事件可以合法触发多个不同敌人的不同 Reaction。
6. 若多个 Reaction 会修改同一伤害事务，先明确它们是“修改同一伤害掷骰”“替代承伤”“抵消伤害”还是“产生新的独立伤害”。不得把不同机制粗略合并成一个伤害数字后丢失各自触发条件。
7. 若规则没有给出同时触发的 Reaction 顺序，且先后会改变结果，标记为未决顺序；不要凭叙事先后创造规则优先级。

## 5. 伤害协同的特别区分

- **追加到同一伤害掷骰：** 如 Concentrate Fire。仍是一项原始攻击/伤害事务，按卡面将伤害骰加入原掷骰。
- **多名攻击者命中同一目标并合并伤害：** 如 On My Signal。先分别按各弓箭手攻击规则判断是否命中，再按卡面将同一目标所受伤害合并后进行阈值处理；不要对每名弓箭手分别判定一次伤害等级。
- **独立产生的新伤害：** Reaction 明确造成另一段伤害时，建立独立 Damage event，并按其来源和目标结算。
- **替代承受 / 抵消：** 如 Guard Dog 类效果，应先确定最终承受者或伤害是否被抵消，再更新实际受伤对象；不要同时给原目标和代伤者重复标记同一份伤害。
- **区域持续伤害：** 明确区分进入区域、区域产生伤害、后续 Spotlight 再次触发等事件，不把每个描述句都当作一次伤害，也不漏掉卡面明确的重复触发。

## 6. 规则与叙事的边界

内部执行顺序：
- 先识别真实发生的虚构事件；
- 再检查对应规则触发器与成本；
- 结算资源、行动、伤害和状态；
- 最后选择最贴合角色动机与战场事实的叙事呈现。

不要为了“让所有敌人都参与”而让未被聚焦的敌人擅自行动；不要为了战斗节奏而延迟即时 Reaction；不要为了突出技能而向玩家展示规则清单。叙事可以压缩、转场、蒙太奇，但不能省略会改变结果的规则结算。

## 7. 待核项

- **Our Master’s Will 的多目标触发频率：** 卡面写“当你聚焦一名 Far 范围内盟友时”，但没有明确说明一次 Feature 同时聚焦多名盟友时，是每名盟友分别触发，还是整次聚焦行为只触发一次。运行时先登记每名符合条件的盟友，不擅自按人数重复获得 Fear；需要完整中文版 1.3 Core Rulebook / 官方澄清或 Campaign Binding 裁定。
- **多个伤害修改 Reaction 的先后：** 当前样本确认了对同一伤害掷骰追加伤害、代替承伤、抵消伤害等不同效果，但公开中文规则未提供覆盖所有叠加情形的统一先后表。不要把本文的检查顺序当成规则优先级。
- **集中火力的混合伤害防护：** Turret 普通攻击为魔法伤害，若其伤害骰被加到另一种伤害类型的伤害掷骰中，公开卡面没有完整解释最终伤害类型如何标记。保留待核，不自行设定。
- **代表性样本而非全量穷尽：** 本文只核验上述可定位卡面；其他敌人的协同特性仍须回到具体 Stat Block。

## 8. 来源定位

- 敌人数据：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/
  - Jagged Knife Lieutenant / Tactician
  - Head Guard / Rally Guards、On My Signal
  - Spellblade / Move as a Unit
  - Secret-Keeper / Seize Your Moment、Our Master’s Will、Fallen Hounds
  - Giant Beastmaster / Two as One、Deadly Companion
  - Master Assassin / Strike as One
  - Vault Guardian Turret / Concentrate Fire
  - Vampire Lord / Hellwing、Bloodbath
- 主持规则：https://www.daggerheart.cn/SRD/running-a-game/
  - GM Turn、GM Action、Fear 支出、以虚构为始以虚构为终、将机制结果与虚构叙事联系起来。

## 8. Minion / Horde / Group Attack 的伤害边界

- Minion (X) 是独立的被动规则：Minion 受到任何伤害即被击败；PC 每造成 X 点伤害，可额外击败一个位于攻击范围内且该次攻击本可命中的 Minion。
- 额外击败按同一次 PC 攻击实际造成的伤害计算；额外目标必须逐个满足范围与攻击可命中条件，不能只按场上 Minion 总数自动扣除。
- Horde 类型的 X/HP 是群体规模换算；Horde (X) 特性是 HP 达到半数标记后改变普通攻击伤害。需要分别读取 Stat Block。
- Group Attack 是一次共享攻击掷骰；成功后每名参与者按卡面造成伤害，同一目标的同时伤害合并后再比较阈值。
- 当前 Roll Adapter 不会自动选择 Minion (X) 的额外合法目标；这是 GM / 场景状态层需要执行的目标选择，不应伪装成 Runtime 已自动应用。
