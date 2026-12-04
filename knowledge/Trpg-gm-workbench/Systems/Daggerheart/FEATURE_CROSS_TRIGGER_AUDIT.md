# Daggerheart｜Feature 交叉触发审计：Countdown × Spotlight × Reaction × Damage

> 规则基准：用户指定的中文版 1.3；只将中文 HTML SRD 可直接定位的卡面文本列为已核验。
> 范围：Core Set 中可定位的代表性敌人卡面。本文重点不是再列 Countdown，而是检查同一事件如何同时触发 Reaction、伤害状态变化、Countdown 与 Spotlight。
> 核对日期：2026-12-02。
> 来源：中文版敌人数据页 https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/
> 相关运行文件：[GM_SPOTLIGHT_ADVERSARY_RUNTIME.md](./GM_SPOTLIGHT_ADVERSARY_RUNTIME.md)、[GM_COMBAT_RESOLUTION_RUNTIME.md](./GM_COMBAT_RESOLUTION_RUNTIME.md)、[COUNTDOWN_AND_PROJECT_RUNTIME.md](./COUNTDOWN_AND_PROJECT_RUNTIME.md)、[FEATURE_COUNTDOWN_AUDIT.md](./FEATURE_COUNTDOWN_AUDIT.md)

## 1. 本轮核心结论

1. **Countdown 的推进事件不等于 GM Action，也不等于 PC Action Roll。** 卡面可以指定“敌人被聚焦”“敌人受到攻击”“敌人标记 HP”“PC 掷出 Fear”等完全不同的事件。
2. **Reaction 不需要敌人先获得 Spotlight。** 如果同一事件满足 Reaction 的触发条件，应立即检查；之后仍要独立检查是否推进 Countdown。
3. **一个事件可以同时触发多个 Feature。** 例如 Secret-Keeper 标记 HP，既可能推进 Summoning Ritual，也可能满足 Fallen Hounds 的触发条件；不能因为先处理了一个就漏掉另一个。
4. **“受到攻击”与“受到伤害”不是同一触发条件。** Gorgon 的 Petrifying Gaze 明确以“受到近距离攻击伤害”为 Reaction 触发，但石化 Countdown 以“Gorgon 被攻击”为推进触发；攻击未命中也可能推进后者。
5. **Spotlight 既可能是资源付费事件，也可能是 Feature 直接授予的结果。** 只要卡面写的是“当敌人被聚焦时”，就要检查该敌人实际获得 Spotlight 的每次事件；不能因为该 Spotlight 是 Feature 授予而漏掉推进。
6. **伤害事件中的特性可能存在顺序歧义。** Masterwork Armor 同时以 Major / Severe damage 作为推进条件、又在触发前减伤；当前卡面没有把同一击的伤害等级判定与倒计时触发顺序写成独立步骤。不要自行声称已解决。

## 2. 已核验卡面交叉表

| 敌人 / Feature | 触发事件 | 交叉触发与结算要点 |
|---|---|---|
| 无头骑士 Dullahan / Death Glare | Action：花费 1 Fear 指定 Far 范围 PC；目标进行 Presence Reaction Roll (19) | 成功：目标标记 1 Stress。失败：目标标记 1 HP，并启动 Doom Countdown (4)。每当 Dullahan 获得 Spotlight，倒计时 -1；触发时目标执行 Death Move。Dullahan 被击败或 PC 休整时，所有 Doom Countdown 结束 |
| 戈尔贡 Gorgon / Petrifying Gaze | Reaction：戈尔贡受到 Close 范围内攻击造成的伤害时，可花费 1 Fear，令攻击者进行 Instinct Reaction Roll | 失败：攻击者标记 1 HP，并启动 Petrification Countdown (4)。每当 Gorgon 被攻击，倒计时 -1；触发时目标执行 Death Move。Gorgon 被击败时，所有石化倒计时结束。注意“被攻击”推进与“受攻击伤害”触发 Reaction 是两个条件 |
| 守密人 Secret-Keeper / Summoning Ritual + Fallen Hounds | 首次获得 Spotlight 时启动 Summoning Ritual Countdown (6)；标记 HP 时按标记数量推进 | 倒计时触发：近距离召唤 Minor Demon。另一个 Reaction：每场景一次，当守密人标记至少 2 HP 时，可标记 1 Stress 召唤 Demonic Hound Pack，且该群立即获得 Spotlight。同一次 HP 事件可同时满足倒计时推进和召唤 Reaction；逐项检查，不互相替代 |
| 时序执法者 Temporal Enforcer / Time Looper | 首次出现时启动 Loop Countdown (2d6) | 每次 Temporal Enforcer 获得 Spotlight，倒计时 -1；触发时清除其全部已标记 HP、Stress 与 Conditions。受到 Severe damage 时重掷倒计时，这是独立重掷事件，不是 Spotlight 推进。其 Relentless (2) 允许每 GM Turn 最多两次 Spotlight；每次实际聚焦都要检查倒计时 |
| 火焰泰坦 Fire Titan / Masterwork Armor | 首次出现时启动 Countdown (3) | 受到 Major 或 Severe damage 时推进。倒计时触发前，受到的伤害减少 1d12；触发后 Difficulty 与攻击掷骰 +1。推进触发与减伤效果发生在同一伤害事务中，具体同一击是否仍减伤及伤害等级按减伤前还是减伤后判断，当前卡面没有给出独立时序说明，标记为顺序待核 |
| 火焰泰坦督军 Fire Titan Warlord / Colossus Crafter | 进入场景时启动 Countdown (6) | 每次 Warlord 获得 Spotlight，倒计时 -1；触发时召唤 Gargantuan War Machine，它出现在战场边缘并立即获得 Spotlight。该新敌人的即时 Spotlight 是召唤特性的效果，不是一次由 GM 额外购买的普通聚焦 |
| 幻影 Phantom / Lingering Haunt | Phantom 被击败时，GM 可花费 1 Fear 启动 Countdown (1d6) | 每当 PC 掷出 Fear 结果，倒计时 -1；触发时清除 Phantom 已标记 HP，并立即聚焦 Phantom。它是“击败后可启动”的反应式复归流程；启动与触发均需单独记录 |
| 命定猎手 Mortal Hunter / Rampage | 第一次获得 Spotlight 时启动 Loop Countdown (1d6) | 触发时猎手沿直线移动到 Far 范围内某点，并攻击路径上的所有目标。该卡面没有在特性正文中列出独立推进触发器；Loop 的通用推进 / 重置语义仍受 DH-I-025 限制，不能仅凭标签补写 |
| 鲨鱼 Shark / Blood in the Water | Reaction：Close 范围内生物因另一生物的攻击而标记 HP | GM 可标记 1 Stress，立即聚焦 Shark，将其移动到受伤目标的 Melee 范围并进行一次普通攻击。该 Reaction 本身授予 Spotlight；若其他特性以 Shark 被聚焦为触发器，也要检查这次聚焦 |
| 龙兽 Drake / Guard Dog | Reaction：PC 将对 Close 范围内生物造成伤害时 | Drake 可标记 1 Stress 移动并代替目标承受伤害；若攻击者位于 Drake 新位置的 Melee 范围内，可立即聚焦 Drake，且不花费 Fear。该 Spotlight 可能触发其他“被聚焦时”特性；不得把它当成普通 Fear 付费聚焦 |

## 3. 关键事件链

### A. Spotlight 事件链

当任何敌人获得 Spotlight（自然转移、GM 支付 Fear、Feature 授予、Reaction 直接授予）时：

1. 确认被聚焦的具体敌人，以及这次 Spotlight 的来源。
2. 检查该敌人所有以“被聚焦 / 获得 Spotlight”为触发条件的 Countdown 和 Reaction / Passive。
3. 对每条 Countdown 分别推进一次，除非卡面按其他单位推进（例如按标记 HP 数量）。
4. 若 Countdown 触发，立即结算其效果；如果效果又授予其他敌人 Spotlight，继续检查新敌人的触发器。
5. 记录 Spotlight 来源、Fear 成本、Relentless 次数消耗，以及本次触发的倒计时。

**不要将聚焦来源混为一谈：**
- 普通 GM 聚焦：按通用规则检查 Fear 成本。
- Relentless 允许额外聚焦：仍照常花费 Fear；每次实际聚焦仍是一个 Spotlight 事件。
- Feature 明确授予的 Spotlight：按 Feature 的完整成本处理，不重复收取通用 Fear；但仍检查被聚焦敌人的 Spotlight 触发器。
- Reaction 明确授予的即时 Spotlight（如 Drake / Guard Dog、Shark / Blood in the Water）：先按 Reaction 成本处理，再检查该敌人的 Spotlight 触发器。

### B. 伤害 / HP 标记事件链

当敌人受到攻击、伤害或标记 HP 时，不要只做一个“受伤”判断：

1. **Attack event**：检查以“被攻击”为触发条件的效果（例如 Gorgon 石化倒计时）。
2. **Damage event**：检查以“受到伤害 / 某范围内攻击造成伤害”为触发条件的 Reaction（例如 Gorgon / Petrifying Gaze）。
3. **Damage grade**：按适用规则确定 Major / Severe 等伤害等级，检查阈值与伤害相关 Feature（例如 Masterwork Armor）。
4. **HP marking event**：记录实际标记 HP 数量，检查以“标记 HP”为触发条件的 Countdown / Reaction（例如 Secret-Keeper / Summoning Ritual、Fallen Hounds）。
5. 检查由 Reaction 产生的新攻击、伤害、移动、状态与 Spotlight；这些是新事件，继续进入事件队列。
6. 对同一来源事件只应用一次；若卡面明确按 HP 数量推进，则按实际标记数量，而不是按“这次攻击”固定推进 1。

### C. 失败 / Fear 结果事件链

PC 掷出 Fear 结果时，至少独立检查：
- 以 Fear 结果推进的 Countdown（例如 Phantom / Lingering Haunt）。
- 由失败结果触发的 GM Move 或环境 Reaction。
- 已启动且明确以 PC Fear 结果推进的敌人 / 环境 Countdown。

同一骰面结果可以推进多条独立倒计时；但每条倒计时只按自己的触发规则推进一次。不要把“Fear 结果”误当成“Fear Failure”：卡面明确写 Fear result 时，Hope / Fear 结果中的 Fear 均适用；明确写 Failure with Fear 时才仅适用于恐惧失败。

## 4. 顺序与冲突处理

- **Reaction 不等 Spotlight。** 事件满足触发条件时立即检查，不等该敌人回合。
- **Countdown 不等 Reaction。** 即使本事件触发了 Reaction，仍须独立检查倒计时推进。
- **攻击与伤害分离。** “被攻击”可以在攻击未造成伤害时成立；“受到伤害”则需要实际伤害事件。
- **伤害与 HP 标记分离。** 护甲、抗性、免疫或伤害阈值可能改变最终 HP 标记数量；按卡面使用“伤害等级”“受到伤害”还是“标记 HP”来选择触发点。
- **同一事件触发多个 Reaction 时，全部列出。** 若规则文本没有规定相互顺序，使用 Campaign 已确认的统一顺序裁定，并记录；不要擅自吞掉其中一个。
- **触发后新产生的事件要重新检查。** 例如 Countdown 召唤敌人并立即聚焦，需继续检查新敌人的 Spotlight 触发器。
- **取消 / 结束条件优先记录。** Dullahan 被击败或 PC 休整、Gorgon 被击败等卡面条件会清除关联倒计时；不能让它们继续留在状态表中。
- **重掷不等于推进。** Time Looper 受到 Severe damage 时重掷 Countdown，不应再因为同一伤害事件额外按 Spotlight 推进；只有该事件本身同时满足另一明确触发器时才另行推进。

## 5. 运行状态最小字段

每个同时涉及交叉触发的事件，记录：

- `event_id`：本次攻击 / 伤害 / Spotlight / Fear 结果 / HP 标记事件的唯一标识。
- `event_kind`：Attack / Damage / DamageGrade / HPMarked / Spotlight / PCFearResult / Rest / Defeated。
- `source` 与 `target`：事件发起者和受影响对象。
- `spotlight_source`：GM paid / Relentless / Feature / Reaction / other。
- `feature_triggers_checked`：已检查的 Reaction / Passive / Countdown 触发器。
- `countdown_delta`：每条倒计时的变化值与原因；按 HP 数量推进时记录实际数量。
- `reactions_resolved`：触发、未触发、成本支付、效果结果。
- `follow_up_events`：Reaction 或倒计时效果产生的新事件。
- `cancelled_or_rerolled`：清除、取消、重掷与原因。
- `unresolved_ordering`：规则未定义的同一事件顺序问题及 Campaign 裁定。

**防重规则：** 一个 `event_id` 对同一倒计时只应用一次；但同一 `event_id` 可以合法触发多条不同倒计时或多个 Reaction。不能用“事件已经处理过”作为跳过其他 Feature 的理由。

## 6. 本轮明确保留的待核点

- **Masterwork Armor 同一击的时序：** Major / Severe damage 触发倒计时，与触发前 1d12 减伤发生在同一伤害事务中。当前公开中文卡面未把判定顺序写清；需要完整中文版 1.3 规则书 / 官方说明或明确 Campaign 裁定。
- **Loop Countdown 的通用推进与重置：** Mortal Hunter / Rampage、Phantom / Lingering Haunt 等卡面显示 Loop 标签，但公开中文核心机制页未给出完整通用定义，继续受 DH-I-025 约束。
- **多个 Reaction 的精确先后：** 中文卡面列出了多个同时满足的触发条件，但若没有明确先后语句，不将表格排列顺序解释为规则优先级。
- **范围、伤害、状态与 Countdown 的卡面外例外：** 本审计覆盖代表性样本，不代表所有敌人和环境条目已穷尽。

## 7. 来源定位

- 中文敌人数据：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/
  - Phantom / Lingering Haunt
  - Mortal Hunter / Rampage
  - Secret-Keeper / Summoning Ritual、Fallen Hounds、Our Master’s Will
  - Shark / Blood in the Water
  - Drake / Guard Dog
  - Gorgon / Petrifying Gaze
  - Dullahan / Death Glare
  - Fire Titan / Masterwork Armor
  - Temporal Enforcer / Time Looper
  - Fire Titan Warlord / Colossus Crafter
- 中文 Countdown 通用规则：https://www.daggerheart.cn/SRD/core-mechanics/
- 中文 Spotlight / GM Turn 主持规则：https://www.daggerheart.cn/SRD/running-a-game/

## 8. 多单位协同扩展

多目标 Spotlight、盟友聚焦触发、跨敌人 Reaction 与共享伤害事务，另见 [ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md](./ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md)。本文件继续负责 Countdown × Spotlight × Reaction × Damage 的交叉事件；两份审计互补，不将代表性样本视为全量穷尽。
