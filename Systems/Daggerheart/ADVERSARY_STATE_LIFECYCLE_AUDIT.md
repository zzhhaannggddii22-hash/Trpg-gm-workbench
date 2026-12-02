# Daggerheart｜敌人状态生命周期审计：Defeat × Re-entry × Evolution × Phase Change

> 规则基准：用户指定的中文版 1.3；仅将中文版 HTML SRD 可直接定位的通用规则与卡面列为已核验。
> 范围：敌人被击败、重新激活、重组、召回、进化、转阶与召唤后的状态处理。重点是 HP / Stress / Conditions / Spotlight / 位置 / 场景次数的正确继承，不做战斗表现优化。
> 核对日期：2026-12-02。
> 来源：
> - 敌人机制：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-mechanics/
> - 敌人数据：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/

## 1. 通用规则基线

中文版敌人机制页明确：

- 敌人标记最后一个 HP 时即被击败。
- “被击败”描述的是失去战斗能力；具体表现可以是失能、被绑缚、溃散、死亡，或桌上共同认可的其他合理结果。
- Evolution 是改变敌人状态的特殊机制；触发后通常会恢复 HP 或清除 Stress、修改普通攻击数据并获得新特性。
- **同一敌人的 Evolution 在同一场景中不能触发超过一次。**
- 敌人特性类型仍是 Action / Reaction / Passive；Evolution 是单独说明的状态改变机制，不应误当成第四种普通 Feature 类型。

### 运行结论

1. Defeated 是规则状态，不自动等于死亡或从故事中永久删除。
2. 当卡面以 Defeated 为触发条件时，先识别最后 HP 标记导致的击败事件，再执行该 Reaction / Evolution。
3. 重新激活、重组、召回和转阶都必须按卡面逐项重置；不得统一套用“恢复全状态”或“保留所有状态”。
4. 只有卡面明确恢复 / 清除的状态才重置。没有提到的 Stress、Condition、Token、Countdown 或场景次数，不自行清除。
5. Evolution 的“每场景一次”限制只按 Evolution 规则执行；标记为 Reaction 的 Phase Change 不应自动套用该限制，除非其本身也明确属于 Evolution。
6. 敌人返回或替换后，只有卡面明确授予 Spotlight 时才立即聚焦；“召回战场”或“召唤出现”本身不自动等于 Spotlight。

## 2. 已核验的状态生命周期案例

| 敌人 / Feature | 触发与明确状态变化 | 不得擅自补写的内容 |
|---|---|---|
| 咒缚铠甲 Spellbound Armor / Clatter & Recombobulate | 每场景一次；被击败时可花费 1 Fear 重新激活，恢复 2 HP，并立即获得 Spotlight | 卡面没有说清除其他状态或重置场景次数以外的状态；只恢复 2 HP，不擅自清除 Condition / Token。Stress 为 None，不产生 Stress 账目 |
| 骷髅战士 Skeleton Warrior / Won’t Stay Dead | 被击败时可聚焦它并掷 d6；掷出 6 且战场上仍有其他敌人时，骷髅重组且不再带有已标记 HP | Spotlight 与掷骰发生在重组判定前；成功重组明确清除 HP，但未写清除 Stress。不能把它扩大成完整状态重置 |
| 幻影 Phantom / Lingering Haunt | 被击败时可花费 1 Fear 启动 Countdown (1d6)；PC 掷出 Fear 结果时推进；触发后清除 Phantom 的 HP 并立即聚焦 | 只明确清除 HP；不擅自清除 Stress、其他状态或已消费的场景资源 |
| 幽灵队长 Spectral Captain / Unending Battle | 花费 2 Fear，将最多 1d4+1 名已被击败的幽灵盟友送回它们首次出现的战场位置；这些盟友不带任何已标记 HP 和 Stress | 卡面明确清除 HP 与 Stress，但没有写立即 Spotlight；不要把“返回战场”当成免费行动或聚焦 |
| 凤凰 Phoenix / Fireseed | 凤凰每标记 1 HP，就在 Very Close 范围召唤 1 个 Minor Fire Elemental | 按实际标记的 HP 数量触发，不按攻击次数固定触发；召唤本身没有授予新元素立即 Spotlight |
| 凤凰 Phoenix / Resurrection | 凤凰被击败后化为灰烬并显露 Smoldering Egg；卵免疫所有伤害，触碰者受到 3d4 Direct Magic Damage；7 天后孵化为新凤凰，恢复全部 HP、清除全部 Stress | 卵是阶段中的对象，不是可继续行动的 Phoenix 敌人；孵化有明确 7 天时间门槛；不要把它改成即时复活或即时 Spotlight |
| 山地巨魔 Mountain Troll / Stolen Armor → Enraged Mountain Troll | 战斗开始启动等于 PC 数量的 Countdown；每当巨魔受到伤害，先将伤害等级降低一级，再推进倒计时；触发时 Evolution：失去 Stolen Armor 与 Flail Swipe，Difficulty +1，获得 Double Swipe，并替换普通攻击 | “先降低伤害等级，再推进倒计时”是卡面明文顺序；触发 Evolution 的同一击仍先经过该次减伤。Evolution 每场景至多一次 |
| 火山巨龙等 Phase Change 案例 | Entombed Empress、Guahalan Fang Lord、Shapeshifting Fiend、Volcanic Dragon 等：满足卡面触发条件时，以指定新敌人替换旧敌人并立即聚焦新敌人 | Phase Change 在卡面上标为 Reaction；不得与 Evolution 的通用重置规则混为一谈。未写明的旧 HP / Stress / Condition / Token 继承规则仍需按具体卡面或桌面裁定 |
| 恶堕巨像 / 其他 Evolution 样本 | Evolution 可能清除所有 HP、清除 Stress、替换攻击或新增特性；具体效果由该敌人 Evolution 文本决定 | “Evolution 通常会恢复 HP 或清除 Stress”是通用描述，不是每次都清空全部资源；必须读具体卡面，且同场景不能触发第二次 |

## 3. 状态更新的统一流程

每次敌人标记最后 HP、被击败、复归、进化、转阶或返回战场时：

1. **锁定触发事件**：记录造成最后 HP 标记的事件 ID、敌人、当前 Stat Block、场景与当前状态。
2. **识别击败结果**：确认该敌人进入 Defeated；叙事上可表现为死亡、倒地、逃离、被束缚或其他合理失能结果。
3. **扫描击败触发器**：检查该敌人的 Reaction / Evolution，以及其他敌人或环境以“盟友被击败”为触发条件的效果。
4. **区分状态转换类型**：
   - Reactivate：重新激活同一敌人；
   - Reform：重组同一敌人；
   - Return：将已击败盟友召回战场；
   - Evolution：同一敌人状态演化；
   - Phase Change：以另一 Stat Block 替换；
   - Resurrection / Object phase：敌人变为卵、遗骸或其他非敌人对象，经过条件后再出现。
5. **逐项应用卡面明文**：只更新明确指定的 HP、Stress、Difficulty、攻击、Feature、位置、对象形态和 Spotlight。
6. **继承未提及状态**：若同一实体继续存在，未明确清除的状态先保留并标记；若 Stat Block 被替换，旧状态是否转移没有通用明确规则时，标记待裁定，不静默全清或全继承。
7. **检查场景次数限制**：记录 Evolution 是否已在本场景触发；记录每场景一次 / 每场景 N 次的 Reaction 是否已消费。复归不自动重置这些限制。
8. **处理新聚焦**：只有卡面写明立即聚焦时才创建 Spotlight 事件；新 Spotlight 继续检查 Relentless、Countdown、Reaction 和其他触发器。
9. **更新权威状态**：移除已不在场的实体或将其转换为卵 / 替代 Stat Block；同步位置、HP、Stress、Condition、Token、Countdown 和可用特性。
10. **叙事呈现**：描述玩家能观察到的变化。不要把状态表清零过程讲成规则播报，也不要把没有发生的复活、转阶或行动写出来。

## 4. 伤害与状态 Reaction 的边界

### HP 标记触发 vs Damage 触发

- Phoenix / Fireseed：按每个 HP 标记触发；实际标记 2 HP，按卡面检查两次召唤。
- Soul-Shattered Mage / Feel My Pain：标记 HP 时触发；伤害骰数量等于其当前已标记 Stress 数量。按触发时的 Stress 状态计算。
- Construct / Death Quake：标记最后 1 HP 时触发；这是 Defeated 前的明确最后 HP 事件。
- Bugboar / Warheart：Condition 即将施加时可花费 1 Fear 将其清除；处理为该 Condition 未能生效，不先让它持续存在再另行移除。
- Spellbound Armor / Tireless：若效果会令其标记 Stress，铠甲忽略效果中与标记 Stress 有关的部分；效果的其他独立部分仍按原文处理。
- Mountain Troll / Stolen Armor：触发条件是受到伤害，不是标记 HP；即使伤害等级经降低后没有标记 HP，也仍满足“受到伤害”的触发描述，倒计时照常推进。

### 反射伤害

- Minor Chaos Elemental / Magical Reflection：当它受到 Close 范围内攻击造成的伤害时，对攻击者造成相当于攻击者造成伤害一半的伤害。
- Atototl / Archer’s Bane：当 Very Close 范围外生物以武器攻击并对其造成伤害时，可花费 1 Fear 攻击该攻击者；成功时将攻击者的伤害原样反射回去。
- 两者均应建立反向伤害结果并重新检查目标的抗性、免疫、阈值与其他触发器。卡面未写 Direct Damage 时，不擅自将反射伤害标记为 Direct Damage。
- 若卡面未说明反射伤害类型，保留为类型待核；不能为了快速结算而默认继承或改变伤害类型。

## 5. 最小状态字段扩展

只在出现对应机制时记录：

- `adversary_instance_id`：具体实体实例 ID；同一 Stat Block 的多个敌人不能共用状态。
- `stat_block_id`：当前使用的 Stat Block。
- `lifecycle_state`：Active / Defeated / Reactivated / Reformed / Returned / Evolved / Replaced / ObjectPhase / Hatched。
- `defeated_event_id`：进入 Defeated 的来源事件。
- `hp_marked` / `stress_marked`：当前标记数量。
- `conditions`：当前状态、来源、持续与解除条件。
- `tokens_and_pools`：实体 Token 与共享 Pool 分开记录。
- `scene_evolution_used`：本场景是否已触发 Evolution。
- `scene_feature_uses`：每场景一次 / N 次 Feature 的已使用次数。
- `position_anchor`：首次出现位置或卡面要求的返回位置。
- `replacement_source`：若发生 Phase Change，记录旧实体、新 Stat Block 与未决状态继承。
- `spotlight_event`：是否由卡面授予 Spotlight、事件来源、当前 GM Turn 次数。

## 6. 明确待核问题

- **DH-I-026：Phase Change 的状态继承。** 多张卡面只写“替换为 X 并立即聚焦”，没有在卡面中统一说明旧 Stat Block 的 Stress、Conditions、Tokens、Countdown 是否转移。不能将 Evolution 的通用规则套到 Phase Change；需完整中文版 1.3 Core Rulebook 或明确桌面裁定。
- **DH-I-027：反射伤害类型。** Magical Reflection 与 Archer’s Bane 的中文卡面只写造成伤害 / 反射伤害，没有明确伤害类型，也未标 Direct Damage。未取得官方说明前不推断。
- **DH-I-028：多 HP 标记触发 Reaction 的逐点频率。** Fireseed 明确“每标记 1 HP 召唤一个”，可逐 HP 计数；其他只写“当标记 HP 时”的 Reaction 不自动推广为每个 HP 各触发一次，须看卡面措辞。
- **DH-I-029：同一场景内复归后的 Feature 使用次数。** Spellbound Armor 明确每场景一次；Skeleton Warrior、Phantom 等卡面未对每场景次数作同样限制。不得将某一张卡的次数规则推广到所有复归敌人；对无明确限制的重复触发仍需按其触发事件和整体规则裁定。

## 7. 来源定位

- 敌人机制：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-mechanics/
  - Feature 类型、Evolution 通则、Defeated 定义。
- 敌人数据：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/
  - Spellbound Armor / Tireless、Clatter & Recombobulate。
  - Skeleton Warrior / Only Bones、Won’t Stay Dead。
  - Phantom / Lingering Haunt。
  - Spectral Captain / Unending Battle、Hold Fast。
  - Phoenix / Fireseed、Resurrection。
  - Mountain Troll / Stolen Armor、Enraged Mountain Troll。
  - Bugboar / Warheart。
  - Minor Chaos Elemental / Magical Reflection。
  - Atototl / Archer’s Bane。
  - Entombed Empress / Final Transformation。
  - Guahalan Fang Lord / Feral Form。
  - Shapeshifting Fiend / Exposed!。
  - Volcanic Dragon / Phase Change examples.
