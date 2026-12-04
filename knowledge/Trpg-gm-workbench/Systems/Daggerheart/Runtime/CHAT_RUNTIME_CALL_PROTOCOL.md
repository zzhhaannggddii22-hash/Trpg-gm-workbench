# Daggerheart Chat Runtime 调用协议

> 玩家界面：当前 ChatGPT 对话。普通检定与资源增量按快速路径处理；只有明确触发 Runtime 例外时，才在本地 Python 环境调用 Daggerheart Runtime。不使用 Host / Bridge 服务。
> 权威实现：`Systems/Daggerheart/Runtime/chat_runtime_cli.py` 与 `roll_runtime.py`。
> 战役状态：`Campaigns/<Campaign>/Runtime/state/campaign.json`；未竟之旅的实际路径为 `Campaigns/Daggerheart_The_Unfinished_Journey/Runtime/state/campaign.json`。
> 本协议规定 GM 如何稳定调用，不改变 Daggerheart 规则。

## 运行摘编

普通行动按 RUNTIME_PERFORMANCE_FAST_PATH §7 的当前默认路径处理。需要 Runtime 的请求先核对活动实例和角色绑定，按作用域调用已支持操作。需要玩家选择就暂停，重试检查已提交事件与阶段。用回执和字段读回核对真实变化。

## 1. 运行前提

## 新对话快速恢复（默认路径）

新对话只执行一次轻量 Preflight，恢复当前 Campaign 的可继续状态；不把完整人物卡审计、Runtime 测试或工程验收作为每次续团的固定步骤。

1. 批量读取当前 Campaign Runtime State、当前 SESSION_STATE、最近有效交接/Session Log，以及当前场景 GM Prep / Quick Encounter。
2. 载入本场直接相关的敌人数据、重要 NPC 私有档案和规则快速索引。已准备的敌人 Stat Block 必须直接进入当前上下文；游戏中不得因为玩家开始攻击才重新查找。
3. 核对 Campaign ID、角色身份、绑定版本标识和当前动态资源。正式人物卡沿用已确认的静态绑定；只有 sheet_revision/source_ref 变化、身份或资源上限不一致、关键字段缺失、或用户明确要求时，才执行完整人物卡复审。
4. 普通检定不装载 Python。只有本次行动满足 `RUNTIME_PERFORMANCE_FAST_PATH.md` §7 的 Runtime 例外条件时，才在当前 Python 内核装载本地 Runtime 一次并复用；不调用 GitHub Actions Runtime，不执行 healthcheck、测试、源码 SHA/字节长度核验。
5. 恢复当前场景、时间、位置、领域卡指示物、待处理行动和 NPC 独立状态；不重新开场、不重掷、不重结算。

快速恢复边界：
- 不执行规则回归测试、自动化测试、全仓库审计或 Actions 日志检查；只有用户明确提出专门测试/工程验收时才执行。
- 不重新读取整本规则书；常用行动使用快速规则索引，只有真实例外或高影响裁定才定向回查。
- 同一活动对话持续维护已恢复的静态资料和当前动态状态；不按消息数重复读取协议、人物卡、遭遇资料或 NPC 档案。
- 活动对话中以 Quick Resource State 维护普通行动后的当前资源；Runtime 例外成功结果并回同一记录。普通行动不提交 GitHub，也不等待远程保存。
- 在 Session 结束、用户要求保存、对话交接/切换或重大状态变化时，才将最新状态写入 Campaign 检查点。
- 不调用 read_status、workflow、Actions 或任何远程 Host / Bridge 接口。

### 既有 Campaign 的 Runtime 人物卡复审（按需执行）

仅在上述升级条件成立时，才执行完整复审。不能只抄录 Campaign Runtime State 中的资源栏；必须同时检查静态角色卡与绑定快照：

1. 读取当前 Campaign 的 campaign.json，取得 campaign_id、revision、每名角色的 character_id、sheet_id、sheet_revision、资源上限与最近检查点值；当前对话已有 Quick Resource State 时，以其已核验的后续增量恢复当前值。
2. 按绑定 manifest 中的 source_ref 读取唯一正式角色卡；核对文件路径、角色姓名、character_id、sheet_id、sheet_revision。角色名或来源不匹配时，不得因为属性和数值相似就认定是同一角色。
3. 将正式角色卡与 binding.character_bindings[id].static_sheet 逐项比对，识别遗漏字段、过期快照、错误映射和派生值不一致。
4. 执行完整性复审清单，尤其检查种族的两项特性、社群特性、职业物品、领域卡完整效果、武器/护甲、背景问题与关系字段。
5. 比对静态上限与 Runtime 状态：HP max、Stress max、Armor Slots、阈值、Hope 上限、Evasion、Proficiency 等。注意种族或其他角色特性可能增加资源槽；例如人类「精力充沛」会使基础压力槽额外 +1。当前 Stress 数值不能代替 Stress 上限核验。
6. 核对每种动态资源的权威路径与所有权：Hope / Stress、HP / Armor Slots、GM Fear，以及未纳入 Runtime 的领域卡指示物或其他计数器。不得将静态快照中的初始值误当实时值。
7. 将发现的问题分为：规则/数值错误、正式卡遗漏、Runtime 快照过期、身份/来源不匹配、未确认或有意留白。影响角色身份、资源上限或机制结算的问题未解决前，阻断依赖该字段的正式行动；不静默改写 Runtime。

若正式角色卡已更新而 Runtime 绑定快照仍旧，必须明确报告版本差异并走经过验证的迁移/重新绑定流程。不得直接手改 campaign.json，不得在活动战役中用新人物卡覆盖旧绑定，也不得以重新绑定来绕过归档与启动门槛。

### 人物卡完整性复审清单

**A. 身份与来源**
- 角色姓名、曾用名/原主身份（如适用）、角色 ID、等级、位阶。
- 种族、社群、职业、子职业、施法属性。
- canonical source、文件路径、sheet_id、sheet_revision 与 Runtime character_id 一一对应。

**B. 传承与职业构建**
- 种族的两项特性；检查其对属性、HP、Stress、Armor 等槽位或派生值的影响。
- 社群的机械特性及六项社群描述词；描述词不得误当作数值能力。
- 职业可用领域、初始 HP / Evasion、职业物品、全部职业特性与希望特性。
- 子职业施法属性、已解锁基础特性；明确标注未解锁的进阶/精通特性。
- 六项属性、所有经历及加值。

**C. 卡牌与装备**
- 每张已配置领域卡的名称、领域、等级、类型、回想费用、完整效果、触发条件、持续时间、指示物/充能与重置方式。
- 武器的装备状态、位阶、攻击属性、范围、伤害类型、伤害骰、固定加值、熟练值换算、负荷与特性。
- 护甲的装备状态、位阶、基础阈值、基础护甲值、特性、施法属性等加值、等级加值、最终阈值和护甲槽。
- 职业物品、普通装备、消耗品数量与效果、金币/货币、传家宝、魔法物品及充能规则。

**D. 角色叙事字段**
- 外貌、性格、背景、家族/组织/重要关系等已确认事实。
- 职业背景问题、社群描述/提示、关系/羁绊问题：记录回答，或明确标为未回答/有意留白/暂缓。
- 不将未回答字段填成默认事实，也不因暂缓而伪装成已完成。

**E. 数值与 Runtime 所有权**
- 复算 HP 上限、Hope 上限、Stress 上限（含种族加成）、Evasion、Armor Score/Slots、伤害阈值、Proficiency 与武器伤害公式。
- 静态角色卡记录构建数据和资源上限；活动对话中的 Hope、Stress、HP 标记、护甲槽标记、GM Fear 等动态值由 Quick Resource State 管理；Python Runtime 只在例外事务期间管理其执行快照。
- 领域卡指示物等若未纳入 Runtime，必须标注其独立权威来源，不能假称已自动同步。
- 初始资源值、当前资源值、资源上限三者分别核对，不可互相替代。

每项结果必须标为「通过」「错误需修正」「来源缺失」「有意留白/暂缓」「不适用」。身份、资源上限、机制效果和权威来源未通过时，不得完成绑定或继续依赖该数据的机制结算。

### 新 Campaign 的固定启动顺序

新 Campaign 不得通过第一条 Action / Attack / Spellcast 请求隐式创建。开始前完成以下准备即可，不调用独立绑定接口：

1. 确认这是新 Campaign，或明确继续哪一场既有 Campaign；新 Campaign 使用独立目录和状态，不覆盖旧战役。
2. 确认正式角色卡 canonical source、sheet_id、sheet_revision，并按本文件的人物卡完整性复审清单核验。
3. 根据中文版 1.3 与正式人物卡建立初始 Quick Resource State 和跨会话检查点基线：PC Hope / Stress、HP / Armor Slots / Thresholds、GM Fear，以及本场敌人与可伤害目标状态。初始值与旧战役当前值严格隔离。
4. 不为普通快速路径初始化 Python。只有实际触发 Runtime 例外时，才按 `LOCAL_PYTHON_RUNTIME_EXECUTION.md` 装载模块，并从当前 Quick Resource State / 检查点构建该事务的 Runtime state。
5. 建立 Campaign 入口、初始 Session State 与存档检查点；完成场景资料准备和玩家授权后进入第一幕。

不存在需要调用的 `bind_campaign`、`read_status`、`migrate_character_binding` 或 `close_campaign` 接口。Campaign 初始化、归档与检查点维护属于 GM 的战役资料管理，不是骰子 Runtime 操作。

既有 Campaign 的人物卡静态数据发生变化时，先核对 canonical sheet 与当前状态；只更新确实变化的静态字段，不重置动态资源。

## 2. Runtime 例外请求的固定协议

本节只适用于 GM 已按快速路径判定必须使用 Python Runtime 的例外行动，不覆盖普通检定、普通攻击或普通资源增量。每个活动 Campaign 使用稳定的 `runtime_session_id`。首次例外请求在当前 Python 环境中初始化 Runtime，并提供由最新 Quick Resource State 与权威检查点重建的完整初始 `state`；后续请求只有在缓存仍与活动资源记录一致时才复用该实例。

- 默认 `response_mode="compact"`，仅返回玩家卡片、事件和复合行动结果，不返回完整 state / runtime_snapshot。
- 在 Session 结束、用户要求保存、对话交接/切换或重大状态变化时，使用 `response_mode="checkpoint"` 导出完整 state 与 runtime_snapshot。
- Python 环境重置后，使用最近一次存档检查点恢复；如需替换当前缓存状态，显式传入新 state 并设置 `reset_runtime_session=true`。
- 不传 `runtime_session_id` 的旧式请求仍保持 stateless/full 兼容行为。

一次玩家行动默认只发起一次 Python 工具调用。自动阶段优先使用复合 operation：PC 攻击成功后在同一请求内完成伤害骰与敌方伤害应用；敌人攻击在同一请求内完成攻击与伤害骰，并在玩家 Armor Slot 决策处暂停。需要玩家确认的预付 Hope、Help、Armor Slot、Death Move 等步骤不得自动越过。

### Runtime 结果与存档

1. Runtime 返回成功并核验后，将该逻辑动作实际改变的字段并回同一 Quick Resource State；仅当没有被快速路径更新的字段被覆盖风险时，才同步使用返回的 `state`、`runtime_snapshot` 更新例外执行快照。
2. 玩家只看到 `player_card` / `player_cards` 和允许公开的资源投影；不展示 `host_events`、内部快照、绑定元数据或 GM-only 数据。
3. 不为每次检定写 GitHub，不要求 commit、receipt、revision 更新或远程 read-back 才承认掷骰结果。
4. 在 Session 结束、用户明确要求保存、对话交接/切换或重大状态变化时，将最新状态保存为 Campaign 检查点。
5. 若 Runtime 调用失败，不宣布结果、不伪造骰面、不盲目重掷；只暂停依赖该次调用的机制结算。

生产调用不得设置 `test_mode`，不得向 Runtime 注入骰面。

## 3. 自然语言与快捷入口路由

快捷入口只是路由别名；自然语言与快捷入口必须最终走相同操作序列。先判断玩家是在询问、表达意图，还是已明确承诺执行。不要因玩家询问“能不能”就自动掷骰。以下表格只映射**已经按快速路径 §7 判定进入 Runtime 例外**后的 operation；普通检定、攻击与资源增量不走本表，直接使用 Quick Resource State 快速路径。

| 玩家行动 | Runtime 流程 |
|---|---|
| Runtime 例外中确需执行单次 Action Roll（无预付 Hope 成本，行动已明确且赌注已说明） | `quick_roll(flow=action)`；仅在该例外事务内调用本地 Python Runtime |
| 需要支付 Experience / Help Hope 成本，或玩家需要先检查准备卡 | `prepare_roll(flow=action)` → 展示成本 → 玩家确认 → `confirm_roll` |
| 玩家攻击（无预付 Hope 成本且已明确承诺行动） | 使用 `resolve_pc_attack`：一次请求完成攻击检定、命中后的伤害骰与敌方伤害应用；对 PC 目标则停在 Armor Slot 选择 |
| 玩家攻击（使用 Experience / Help 或需先确认资源成本） | `prepare_roll(flow=attack, target_id=...)` → 玩家确认；随后在一次 Python 工具调用内执行 `confirm_roll`，并在成功时连续完成 `prepare_damage` → `roll_damage` → `apply_damage` |
| 需要检定的施法 | `prepare_roll(flow=spellcast)` → 确认 → `confirm_roll`；只有规则 / 卡牌要求伤害时接 Damage 流程 |
| 反应检定 | `prepare_roll(flow=reaction)` → 确认 → `confirm_roll`；按 Reaction 规则处理，不产生普通 Hope / Fear 资源结算 |
| 敌人攻击 | 无预付 Fear 成本时使用 `resolve_adversary_attack` 一次完成攻击与伤害骰；在玩家 Armor Slot 选择处暂停，选择后调用 `apply_damage`。若支付敌人 Experience，保留原 prepare/confirm 流程 |
| 使用治疗药剂（玩家明确选择消耗物品） | `roll_healing(source=..., die_sides=4)`；Runtime 随机掷 1d4 并减少 HP 标记，随后在 Session State 消耗对应物品数量 |
| 取消准备 | `cancel_roll`；不得留下已提交资源变化 |

规则裁定决定是否需要掷骰、Difficulty、Trait、武器伤害骰、敌人攻击修正、Evasion、伤害类型、目标防护和玩家选择。Runtime 负责执行已确认的机制，不负责替 GM 选取不在输入中的规则数据。


### 休整、死亡与资源状态

- **Stress：** 用 `mark_stress` / `clear_stress` 结算。Vulnerable 随 Stress 是否填满自动同步；额外 Stress 溢出至 HP，并可能触发 Death Move。普通卡牌效果需要改变 Hope / Stress 时，使用有明确原因的资源调整，不手改人物卡展示值。
- **Death Move：** PC 标记最后一个 HP 时进入 `awaiting_death_move`，立即让玩家选择并调用 `resolve_death_move`。等级由 GM 根据正式人物卡提供。Avoid Death 的 Scar 会永久减少 Hope 上限；Risk It All 按 Duality Dice 结算；Blaze of Glory 需要 GM 同意，先进入待完成状态，角色完成最后行动后再调用 `complete_blaze_of_glory`。未解决 Death Move 前，不允许用休整或治疗绕过。
- **休整：** 一次调用 `resolve_rest` 提交休整类型、中断状态和每名 PC 的两项 Downtime Moves；Tier 与 PC 数量由 GM 根据当前队伍资料提供。正常休整的 Fear、休整计数与刷新信号由 Runtime 结算；Long-term Countdown 仍由 GM 选择是否推进。
- **中断休整：** 中断 Short Rest 不给 PC 休整收益；中断 Long Rest 只给 Short Rest 收益，因此必须选择 Short Rest Moves。中断时 GM Fear / Long-term Countdown 后果按 DH-I-019 显式裁定，不自动假设为 0。中断 Long Rest 后还必须通过 `resolve_interrupted_long_rest_counter` 选择 `count_as_short`、`reset_as_long` 或 `preserve`，完成裁定前不得开始下一次休整。
- **领域卡：** Runtime 返回免费 Loadout / Vault 调整与用途刷新信号；当前卡牌装载与单卡使用次数仍由 Session State 维护，不要把“刷新信号”误认为 Runtime 已修改卡牌库存。


### Runtime 与 GM / Session State 的职责边界

Runtime 自动提交的是有明确规则输入与状态所有权的机械结果：PC Hope / Stress / HP / Armor、GM Fear、已注册目标的伤害应用、多目标幂等、Death Move 与休整资源结算。GM 仍负责判断何时触发行动、选择目标与卡牌效果，并把结果叙述成虚构世界中的变化。

以下机制当前不由通用 Runtime 引擎自动调度，继续由 GM 按中文版 1.3 卡面 / 规则处理，并记录在 Session State：
- Spotlight / GM Turn 的推进、打断与行动顺序；
- Countdown 的创建、触发条件、推进选择与到零后的叙事后果；Long Rest 的 Long-term Countdown 推进仍由 GM 选择；
- Adversary Stress、Conditions、Feature Action / Reaction / Passive 的卡面特定触发与效果；
- Evolution、Phase Change、Minion / Horde 等依赖具体敌人数据的生命周期或特殊伤害处理。

这不是把规则交给即兴叙事：GM 必须逐条遵守对应卡面与规则；但不要为这些差异巨大的机制建立一个臆测性的通用状态引擎。若 Feature 改变 Hope / Stress / HP / Armor / Fear，普通快速路径按已核验规则更新 Quick Resource State；只有该行动已进入 Runtime 例外且相关机制由 Runtime 管理时，才通过对应本地 Runtime 操作提交。已注册目标的伤害应用会返回 `death_move_required` 或 `adversary_defeated` 信号，GM 据此继续处理对应规则流程。

## 4. 关键事务边界

- **Prepare 不等于 Roll**：准备卡先呈现行动、属性、难度、成本和可见风险；玩家确认前不得掷骰。
- **Roll 不等于 Damage**：攻击失败不掷普通伤害；成功后沿用同一攻击结果，不重复攻击检定。
- **Damage 不等于 Apply**：伤害骰完成后，先按规则处理 Resistance / Immunity、Threshold、Armor Slot 选择，再应用。
- **Adversary 使用 d20**：不得套用 PC Duality Dice。Fear 仅在明确选择支付敌人 Experience 时扣除。
- **资源边界**：普通快速行动的 Hope / Stress / HP / Armor Slots / GM Fear 变化，按规则结果增量更新 Quick Resource State；Fear 是公开资源，但 GM 的选择与隐藏后果仍按权限处理。Runtime 例外结果核验后并回同一记录。不得同时维护第二份活动账本，也不得从旧 Runtime 缓存覆盖 Quick Resource State。
- **目标状态**：当前 Runtime 的 damage_targets 保存 PC / Adversary HP 标记与 PC Armor Slot 标记；这些字段与角色卡 / 通用 Resource Ledger 的外部自动同步尚未实现。绑定战役时必须把此事实纳入状态所有权约定，不能同时从另一份表格读写相同字段。
- **Runtime events**：`host_events` 是 CLI 返回的内部事件数据；当前流程不依赖外部 Resource Ledger，也不要求单独保存或应用事件 envelope。

## 5. 玩家投影

只呈现 CLI 返回的 `player_card`。至少保证：
- Hope d12 / Fear d12 分开展示；
- 适用 Trait、Experience、修正、公式与总值清楚；
- 成功 / 失败 / Critical 与后续阶段明确；
- Hope、Fear、Stress、HP、Armor Slot 显示实际变化与当前值；
- 玩家必须选择的事项（例如是否标记 Armor Slot）明确暂停等待；
- 不向玩家展示内部事件 ID、snapshot、字段路径、调试信息或 GM-only 数据。

如果 UI 卡片不能渲染，使用同一 player_card 数据生成简洁文本回退；不得重新计算或改写规则结果。

### 5.1 ChatGPT 对话中的固定骰子卡渲染（强制）

本地 Python Runtime 返回的是 UI-ready 数据契约，不是可以直接显示的原生组件。ChatGPT 对话必须把 `player_card` 转换为当前支持的 DIL 原生组件；不得把整张卡退化成普通段落，也不得声称已调用一个不存在的自定义组件。

- `component = DaggerheartRollCard`：使用结果卡布局，至少展示行动标题、Hope / Fear 独立骰面、Trait 与各项修正、总值公式、难度（仅在玩家可见时）、结果标签、资源变化和 pending_notice。
- `component = DaggerheartDamageCard`：使用伤害卡布局，展示伤害骰面 / 分组、固定加值、伤害类型、总伤害、阈值结果及下一步待决事项。
- `component = DaggerheartAdversaryAttackCard`：展示 d20、攻击修正、Evasion 对比、命中结果和伤害阶段。
- 其他卡型按其 `component` 与同一 player-safe 数据结构呈现；未知卡型使用简洁结构化回退，并保留原始结果含义。
- 结果卡的骰面、公式、总值、标签、资源变化全部直接取自 `player_card.data`；禁止在聊天层重新掷骰、复算或自行改写结果。
- 本地 CLI 返回的 `state` 是当前资源栏的权威输入；GM 只从中提取玩家可见字段。
- 玩家有真实选择时才显示待决卡 / 问题。没有待决选择时，不制造确认步骤。
- 每次结果先渲染卡片，再用简短叙事呈现世界后果；卡片不能替代场景叙事，叙事也不能替代骰子卡。
- 若一次 Runtime 操作返回多个阶段的 `player_cards`，按返回顺序连续渲染；不得只展示最后一张而丢弃前序检定结果。

默认使用 DIL 的 `card`、`row`、`grid`、`title`、`text`、`badge`、`divider` 等原生组件组合实现。仅在当前界面确实不支持组件渲染时，才使用上一条规定的文本回退。Daggerheart 正式骰子结果必须读取并使用 [DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md](../Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md) v1.0；该系统级模板同时适用于测试与所有正式跑团。不得拿人物卡模板、其他系统 Dice UI 或临时自创布局替代。

本地 Python 环境装载、调用、状态传递与存档检查点规则见 [LOCAL_PYTHON_RUNTIME_EXECUTION.md](./LOCAL_PYTHON_RUNTIME_EXECUTION.md)。


## 6. 恢复与连续性

- 新对话恢复：按本协议的轻量 Preflight 恢复 Campaign State、Session State、当前场景资料和未完成的玩家选择；人物卡完整审计只在版本或字段异常时执行。
- 当前对话继续：复用 Quick Resource State，不重复读取 GitHub 状态文件。
- Python 内核重置：只有当前行动确实进入 Runtime 例外时，才重新加载两个 Runtime 文件一次，并以当前 Quick Resource State / 权威检查点建立最新完整输入；若对话也已切换，则从最近存档检查点和有证据的交接增量恢复。
- 对话中断：优先使用已返回的操作结果；只有调用结果确实未知时才定向恢复，不重掷。
- 已有结果等待玩家选择：继续该选择，不创建新 Roll。
- 角色卡静态数据来自已绑定的 `static_sheet` 快照；活动对话中的实时资源来自 Quick Resource State，跨会话起点来自 Campaign 检查点。装备、卡牌、Countdown 或其他尚未纳入 Runtime 的系统状态继续使用其既有权威来源，不得将其伪装成已自动同步。

## 7. 当前执行边界

普通检定、攻击和资源增量按 `RUNTIME_PERFORMANCE_FAST_PATH.md` §7 执行，由 GM 使用已核验规则和 Quick Resource State 完成；Python Runtime 仅用于明确的例外事务。Host / Bridge / Actions 均已废弃，不属于游戏流程，也不作为故障回退。Campaign Runtime State 只作为跨会话存档检查点；Python Runtime 返回的状态仅在例外事务中使用，并在核验后并回 Quick Resource State。Session State 管理尚未纳入活动资源记录或 Runtime 的独立状态（例如领域卡指示物）。

本文件不宣称当前活动 Campaign 已完成新的端到端性能验收。当前活动状态、角色绑定和资源值，以本次 Preflight 读取的权威 Campaign/Session 状态为准；不得沿用旧文档中 revision 9、revision 13 或旧测试历史作为当前值。

## 8. 低延迟检定路径

每次行动按 `RUNTIME_PERFORMANCE_FAST_PATH.md` 执行；不得将 Bootstrap / Preflight 重复搬入实时行动。

- 常用规则先查 ACTION_QUICK_INDEX.md；索引覆盖的普通行动不重读整份 CORE_RULES_RUNTIME.md。
- 普通检定默认不调用 Python：由 GM 按快速路径生成/接收 Hope 与 Fear 骰面，并使用 Quick Resource State 处理增量；骰面来源如实标注。
- 只有快速路径 §7 明确列出的 Runtime 例外才调用 `process_request()`；进入例外后，才使用本协议中的 operation、prepare/confirm、复合攻击和玩家选择暂停流程。
- Attack 成功才进入伤害流程；失败不掷普通伤害。Armor Slot 等玩家选择必须保留。
- 例外 Runtime 在当前内核只装载一次；不执行源码 SHA、字节长度、healthcheck 或每轮重新导入。
- 活动对话中复用 Quick Resource State，不为每个行动重新读取 GitHub HEAD、campaign.json、人物卡或 Session State。
- Runtime 例外返回状态变化后，核验并将受影响字段并回 Quick Resource State；GitHub 存档留到明确检查点，不进入普通行动。
- 每个 Runtime 逻辑状态变更使用一个稳定 request_id；不额外计算请求哈希。

## 人物卡显示固定入口（强制）

当用户说「显示人物卡」「查看人物卡」「刷新人物卡」时，使用系统级模板，不得将模板定义成藏法或任何单一角色的专属规范。

### 适用范围
- 《匕首之心》所有 PC。
- PC 级别 L3 NPC。
- 不适用于普通 NPC / 敌方卡，除非用户明确要求使用 PC 卡结构。

### 固定读取流程
1. 根据当前战役 manifest / roster，确定目标角色的 canonical sheet source、角色类型（PC 或 PC 级别 L3 NPC）、character_id、sheet_id 与 sheet_revision。
2. 读取该角色最新正式人物卡，核对身份、构建、资源上限、能力、领域卡、装备和物品。
3. 读取当前活动战役的 campaign.json，取得该角色 Runtime 管理的当前 HP / Hope / Stress / Armor 状态及对应上限。不要读取或展示 GM Fear 作为玩家角色资源。
4. 读取 Runtime 未管理的卡牌指示物等独立 Session State，取得当前 Session 标识和计数器状态。
5. 新 Chat 继续同一 Session 时沿用 Session State；只有明确开始一场新游戏时，才按卡牌规则初始化该场 Session 的指示物。Session State 不可读取时明确显示不可用，不得将初始值冒充当前值。
6. 显示请求本身不触发 bind、migrate、roll、资源写入或剧情推进。

### 固定渲染顺序
1. 角色身份与标题。
2. 核心战斗数值。
3. 独立完整的「战斗资源」区块，严格复刻系统级展示标准的截图布局，保持在分页之外。
4. 五个分页，固定顺序与名称：**属性经历 / 职业能力 / 领域卡 / 装备物品 / 背景**。
5. 分页切换只改变分页内容，不得隐藏或重排资源区。

### 战斗资源区 — 不得近似重画
必须遵循私人角色库 `TRPG/CHARACTERS/Daggerheart/CHARACTER_CARD_DISPLAY_STANDARD.md` v1.8：
- 顺序固定为：生命 HP → 希望 Hope → 压力 Stress → 护甲槽 Armor → 释放混沌 · 指示物（或其他适用的卡牌计数器）。
- 每行包含左侧标题、右侧当前值/上限、独立圆形记录控件、控件下方语义说明和分隔线。
- HP / Hope / Stress 使用横向单行槽位；Armor / 指示物使用带名称的双列槽位。
- 卡牌定义了补充操作时，在计数器说明下方显示全宽操作按钮；Unleash Chaos 的角色专属操作标签为「标记 1 压力，补满指示物」。
- 记录控件点击后必须只触发一次状态变化，并同步更新当前值/上限；不得嵌套交互控件。
- 压力、HP、Hope、Armor 上限和卡牌容量均从目标角色正式卡及规则派生，禁止写死藏法数值。
- 玩家人物卡不显示 GM Fear。
- 未经独立授权 Runtime 事务，所有 UI 标记和补充按钮只更新本地快照，不能声称已持久化。

### 分页视觉验收
- **属性经历**：两列属性 tile；属性名中性色，正数正向色、负数警示色、零中性色；经历独立边框列表，名称加粗，加值以右侧 Tag 显示。
- **职业能力**：按职业/子职业分组。每项能力独立卡片，必须显示来源类别 Tag、资源消耗 Tag、触发 Tag（适用时）、效果；多选效果使用列表；未解锁能力明确标记。
- **领域卡**：每张独立卡片；标题醒目，领域/等级 Tag 置右上；类型与回想费用作为次级元数据；突出骰式、伤害、范围或其他关键机制；资源消耗和触发使用独立 Tag；指示物容量、恢复、持续和重置规则独立分区。
- **装备物品**：武器、护甲、普通装备、消耗品、传家宝、魔法物品分组。治疗药剂等消耗品必须将实际效果突出显示，例如「恢复 1d4 HP」，并显示数量与消耗品 Tag。
- **背景**：背景、外貌/性格/兴趣、关系、已回答与有意留白项目分区展示。

### 渲染前强制检查
- [ ] 使用的是系统级 PC / PC 级别 L3 NPC 模板，不是某个角色的专属布局。
- [ ] 战斗资源区结构、顺序、槽位、计数、说明、分隔线和补充操作与截图一致。
- [ ] 资源记录控件确实可操作、计数联动，且每次点击只触发一次。
- [ ] 角色上限来自目标角色正式卡，不使用模板常量。
- [ ] 没有 Fear 玩家资源栏。
- [ ] 五个分页名称和顺序正确。
- [ ] 职业能力和领域卡具备类别、消耗、触发 Tag 及机制重点可视化。
- [ ] 消耗品的效果被突出显示。
- [ ] 当前资源来自其权威状态源；本地标记不冒充持久化。
- [ ] 新对话与旧对话使用同一模板。

如任一检查不通过，不得声称已呈现最终版本；应指出具体缺失并修正后再展示。不得用普通 Markdown 摘要或自行设计的近似资源卡替代。


## Canonical character-card render source (mandatory)

Before rendering any Daggerheart PC or PC-grade L3 NPC card, retrieve and apply both:
- System standard: `personal-context-archive/TRPG/CHARACTERS/Daggerheart/CHARACTER_CARD_DISPLAY_STANDARD.md`
- Reusable render source: `personal-context-archive/TRPG/CHARACTERS/Daggerheart/templates/DAGGERHEART_PC_L3NPC_CARD_TEMPLATE.md`

The reusable render source is the single layout/component reference. Character-specific sheets provide data only. Do not rebuild the UI from memory, do not fork a character-specific layout, and do not claim exact template compliance unless the final response passes the source file's complete visual acceptance checklist. The template is a source blueprint that must be expanded into supported DIL primitives in the current response; it is not a runtime-importable component.

## 9. Runtime 等待期间的叙事并行准备

遵循通用协议 [GM Runtime Control §15](../../../GM_Training/07_RUNTIME_CONTROL_PROTOCOL.md#15-runtime-等待期间的叙事并行准备跨系统强制)。《匕首之心》调用时具体执行如下：

- 等待本地 Python Runtime 执行期间，可以同步准备与本次 Roll / Damage / Apply 结果无关的场景描写、环境反馈、NPC 独立行动素材和后续叙事衔接。
- 不得提前确定 Hope / Fear、检定结果、伤害、Armor Slot、HP / Stress 变化、目标状态或 NPC 对结果的最终反应；不得提前写入 Session State 或 CANON。
- Runtime 返回后，只依据真实结果筛选和整合叙事；与结果不符的预备内容必须丢弃或修订。
- NPC 反应仍由其知识、目标、动机、能力、资源和机会决定，不因玩家检定结果或 GM 等待便利而自动配合。
- 同一场景内的状态变化按玩家行动顺序处理；叙事准备可并行。存档只在明确检查点执行，不进入普通检定热路径。

此项为默认执行要求，不需要玩家在每次行动前重复提出。



## 10. 本地 Python Runtime 执行方式（仅限 Runtime 例外）

本节只处理已经按快速路径 §7 选定的 Runtime 例外事务，不是正式游戏的默认检定路径。不要调用 GitHub Actions Runtime、旧 Actions Bridge 或 workflow。

### 10.1 装载与复用

- 只有进入 Runtime 例外时，才装载配套 `chat_runtime_cli.py` 与 `roll_runtime.py`；在当前 Python 内核导入一次并持续复用。
- 不做源码 SHA/字节长度核验，不运行 healthcheck 或自动化测试；这些不属于正常 Preflight 或游戏行动。
- 内核重置或 Runtime/规则版本确实变化时，才重新装载。

### 10.2 执行与保存

- Preflight 恢复 Campaign 检查点与 Quick Resource State；活动对话中持续维护唯一 Quick Resource State。
- 仅当本次行动满足 Runtime 例外条件时，才在本地 Python 调用 `process_request(request)`；普通行动按快速路径处理。
- Runtime 状态发生变化并经核验后，只将实际改变字段并回 Quick Resource State；不为单次行动提交 GitHub。
- 到达明确存档点时，将当前 Quick Resource State 保存到 Campaign 检查点；Runtime 快照仅在仍有效且不存在快速路径造成的过期状态时一并保存。
- 如果本地 Python 执行或保存失败，只暂停依赖该操作的机制结算，进行针对性恢复；不得改用 Actions 或手工编造骰面。

### 10.3 状态边界

Quick Resource State 是活动对话的动态资源权威；Campaign Runtime State 是跨对话恢复检查点。Python Runtime 仅在例外事务期间作为执行器，不与 Quick Resource State 并列成为第二份活动账本。Session State 管理未纳入资源记录的其他状态。


## 11. 当前默认调用策略覆盖（2026-12-03）

普通游戏行动不再默认调用本地 Python Runtime。优先遵循 [快速路径第 7 节](./RUNTIME_PERFORMANCE_FAST_PATH.md)：

- 普通检定：玩家提供「Hope，Fear」骰面时直接裁定；未提供时 GM 直接生成两个 D12。快速路径不调用 Runtime。
- PC 攻击：同一轮完成攻击检定、命中判定、伤害骰和适用的伤害/资源结算；不把攻击与伤害拆成多轮。需要玩家作出的 Armor Slot 等选择才暂停。
- 资源变化：只更新活动对话 Quick Resource State 中受影响的字段，并追加增量事件；不为每次变化读取人物卡、重建 Runtime 或写 GitHub。
- Runtime 仅用于复杂联动、状态冲突/恢复/对账、必须依赖 Runtime 事务状态机的机制，或用户明确要求使用 Runtime。
- 不使用 Runtime 时，不得声称骰面来自 Python 或 Runtime。叙事质量保持原标准，不因快速路径而缩短。

本节覆盖本文第 2、3、4、5、8、10 节中“普通检定/攻击/资源变化默认必须调用 Runtime”的旧默认；Runtime 例外路径的原有技术规范继续有效。