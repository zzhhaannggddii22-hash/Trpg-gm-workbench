# Daggerheart｜常用行动快速检索

> 运行基准：Core Set / 中文版 1.3；Hope & Fear 扩展默认关闭。
> 用途：玩家声明常见行动时，快速定位已整理规则，避免每次重读整份规则手册。
> 本表是高频规则导航与精简裁定摘要；特殊能力、卡牌例外和敌人特性仍须读取对应原文。

## 1. 高频行动路由

| 玩家行动 / 意图 | 规则入口 | 快速裁定 |
|---|---|---|
| 快跑、冲刺、跳跃、攀爬、跨越障碍 | DH-RANGE；必要时 DH-ACTION | 若在压力/危险中同时进行 Action Roll，通常可在该行动中移动至 Close 范围内的位置；没有同时进行 Action Roll，或要移动超过 Close，才考虑 Agility Roll。 |
| 徒手攻击、拳打脚踢、推撞式攻击 | DH-ATTACK；DH-DAMAGE | 这是以造成伤害为目的的攻击 Action Roll。Trait 由 GM 在 Strength / Finesse 中选择；目标为敌人时 Difficulty 取目标 Adversary Difficulty。成功造成 Proficiency d4 伤害；失败不掷普通伤害。 |
| 使用武器攻击 | DH-ATTACK；DH-DAMAGE；武器索引 | 使用武器指定 Trait 与 Range；Difficulty 取目标 Adversary Difficulty。成功后按武器伤害骰数（等于 Proficiency）和固定修正掷伤害。 |
| 施放造成伤害的法术 | DH-SPELLCAST；DH-DAMAGE；领域卡索引 | 使用角色 Spellcast Trait；Difficulty 按能力文本或情境确定。只有法术/能力要求伤害且检定成功后才进入伤害阶段。 |
| 观察、追踪、辨认、说服、潜行、操作物件 | DH-ACTION；LOOKUP_TABLES | 先按实际做法选 Trait，再判断是否存在不确定且有意义的风险；只有需要掷骰时才设 Difficulty。 |
| 躲避攻击、抵抗迫近危险 | DH-REACTION | 只有规则或具体效果要求时才进行 Reaction Roll；不产生 Hope / Fear，也不触发普通 Action Roll 的 GM Move 资源逻辑。 |
| 帮助队友 / 使用 Experience | DH-GROUP；DH-ACTION；Runtime 调用协议 | 若需要投掷前支付 Hope，必须先准备并展示成本，等待玩家确认；不可走无成本 quick_roll。 |
| 受到伤害、标记 HP、使用 Armor Slot | DH-DAMAGE | 先确认伤害总值与类型，再处理 Resistance / Immunity、阈值与 Armor Slot；不要把伤害骰、HP 标记和护甲选择混为一步。 |

## 2. 徒手攻击：快速裁定

1. 玩家明确要以身体攻击目标时，按 PC Attack 处理，不使用角色已装备武器的攻击属性或伤害公式。
2. GM 在 **Strength 或 Finesse** 中选择与实际动作相符的 Trait；例如用蛮力踢击可选 Strength，灵巧地踢中薄弱部位可选 Finesse。
3. 对 Adversary 的攻击 Difficulty 等于该目标的 Difficulty。
4. 成功后掷 **Proficiency d4** 伤害；失败不掷普通伤害，除非具体能力另有规定。
5. 攻击 Critical Success 时，按 DH-ATTACK 的暴击伤害规则处理。
6. 徒手攻击不自动获得武器的固定伤害加值、武器特性或武器 Range；以当前动作的实际可达范围和场景为准。
7. Runtime 伤害阶段使用 `dice_groups=[{\"count\": Proficiency, \"sides\": 4, \"source\": \"unarmed\"}]`、`flat_modifier=0`、`damage_type=\"physical\"`；不要传入角色主武器的 weapon_profile。

**常见误区**
- 不要把徒手攻击误用为长杖 / 主武器攻击。
- 不要在攻击失败后照常掷普通伤害。
- 不要因为玩家描述“冲过去”就自动增加一次独立移动检定；先判断移动能否作为同一次行动的一部分完成。
- 不要将普通踢击擅自升级为擒抱、击倒、缴械或其他额外效果；若玩家明确追求这些效果，按其实际目标重新判断检定与风险。

## 3. 结果后续路由

- 普通无预付 Hope 成本的 Action / Attack / Spellcast：使用 `quick_roll`。
- 使用 Experience / Help，或存在投掷前 Hope 成本：`prepare_roll` → 展示成本 → 玩家确认 → `confirm_roll`。
- Attack 成功且需要伤害：`prepare_damage` → `roll_damage`。若目标已注册在 Runtime 的 `damage_targets`，再按防护选择执行 `apply_damage`；若目标是未注册的敌人 / Minion，则按敌人卡面与专属规则应用伤害，并更新 Session State，不要对不存在的 Runtime target 调用 `apply_damage`。
- Attack 失败：不进入普通伤害阶段。
- Reaction：使用 Reaction 专属流程，不套用 Hope / Fear 资源变化。
- 无风险、结果确定或只是移动到可达位置：直接叙事，不为掷骰而掷骰。

## 4. 需要展开完整规则的情形

遇到以下情况，不依赖本表摘要，定向读取对应 Rule ID / 卡面：
- 玩家能力、领域卡、武器或护甲特性改变通常规则；
- 多目标攻击、混合伤害、Resistance / Immunity、Direct Damage；
- Advantage / Disadvantage、Help、Experience、额外骰或资源成本；
- 敌人 Reaction、Feature、Minion / Horde、Evolution / Phase Change；
- 规则版本冲突、来源未覆盖或关键细节尚未核验。

## 5. 权威来源定位

- `Rule_Reference/CORE_RULES_RUNTIME.md`：DH-ACTION §5、DH-REACTION §8、DH-SPELLCAST §11、DH-ATTACK §12、DH-DAMAGE §14、DH-RANGE §15。
- `Rule_Reference/CORE_RULE_INDEX.md`：Rule ID 导航。
- `Rule_Reference/LOOKUP_TABLES.md`：Trait Difficulty 基准、Range 与其他常用数值。
- `Runtime/CHAT_RUNTIME_CALL_PROTOCOL.md`：操作路由、成本确认与状态事务。
- `Runtime/RUNTIME_PERFORMANCE_FAST_PATH.md`：每次行动的低延迟执行路径。
