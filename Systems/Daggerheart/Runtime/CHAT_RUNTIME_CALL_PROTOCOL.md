# Daggerheart Chat Runtime 调用协议

> 玩家界面：当前 ChatGPT 对话。ChatGPT Host 通过本地 Python Runtime 执行规则，并将权威状态保存到当前 Campaign。
> 权威实现：`Systems/Daggerheart/Runtime/chat_runtime_cli.py` 与 `roll_runtime.py`。
> 战役状态：`Campaigns/<Campaign>/Runtime/state/campaign.json`；未竟之旅的实际路径为 `Campaigns/Daggerheart_The_Unfinished_Journey/Runtime/state/campaign.json`。
> 本协议规定 GM 如何稳定调用，不改变 Daggerheart 规则。

## 1. 运行前提

## 新对话快速恢复（默认路径）

继续既有 Campaign 的新对话恢复，必须执行战役 Preflight 与人物卡审计；这两项属于正常游戏恢复，不属于工程验收。检查应限定在当前 Campaign、正式角色卡及其 Runtime 绑定，不扩展为全仓库检查：

1. 读取该 Campaign 的 ROLL_INTEGRATION、当前 SESSION_STATE，以及最近一次 Session Log / 交接记录；只补读当前场景直接相关的 GM Prep 与 NPC 私有档案。
2. 按 GM_Training/15_PYTHON_RUNTIME_BOOTSTRAP_PROTOCOL.md 检查本地 Python Runtime 初始化状态。当前执行器仍为 BLOCKED 时，不进行机制结算；只读获取当前 Campaign 的 `Runtime/state/campaign.json`，核对 campaign_id、revision、角色身份和当前资源投影，并明确标记为仓库状态快照，不冒充本次 Python Runtime 执行回执。
3. 对照 Session State 的非 Runtime 投影，确认场景、时间、位置、领域卡指示物和待处理事项；只修正明确过期的只读快照。
4. 恢复叙事，不重复介绍已经发生的事实，不重新打开已打开的场景，不重掷、不重结算。

快速恢复的默认边界：
- 必须执行本战役 Preflight 与正式人物卡 / Runtime 绑定审计；不得省略这两项正常开团检查。
- 不执行规则回归测试、自动化测试、全仓库审计或 Actions 测试日志检查；只有用户明确提出专门测试 / 工程验收时才执行。
- 不重新读取整本规则书；只在当前行动涉及具体规则时，从仓库 / 私人规则库读取对应条目。
- 不搜索外部网页。只有用户明确要求外部研究、规则库缺失关键来源，或需要核验最新官方勘误时才进行网页搜索。
- 不为恢复游戏而修改代码、更新工程文档或触发 Actions。普通恢复不使用 Actions；只读检查直接读取当前 Campaign 的最新 Runtime 状态文件。若本地 Python 权威执行器未启用，恢复只限于叙事与静态资料，任何需要检定或写入 Runtime 的行动都暂停。
- 若 read_status 失败、campaign_id 不匹配、revision 冲突或资源状态不完整，只调查这个具体故障，不扩大成全项目审计。

只有以下情况才升级到完整人物卡 / Runtime 绑定复审：
- 用户明确要求复审或修改人物卡；
- 正式人物卡的 sheet_revision / source_ref 发生变化；
- Runtime 资源上限、角色身份或机制映射出现不一致；
- 当前行动依赖的关键特性、装备或数值在绑定快照中缺失。

### 既有 Campaign 的 Runtime 人物卡复审（按需执行）

仅在上述升级条件成立时，才执行完整复审。不能只执行 read_status 并照抄资源栏；必须同时检查静态角色卡与绑定快照：

1. 执行 read_status，读取活动 campaign_id、revision、每名角色的 character_id、sheet_id、sheet_revision、资源上限与当前值。
2. 按绑定 manifest 中的 source_ref 读取唯一正式角色卡；核对文件路径、角色姓名、character_id、sheet_id、sheet_revision。角色名或来源不匹配时，不得因为属性和数值相似就认定是同一角色。
3. 将正式角色卡与 binding.character_bindings[id].static_sheet 逐项比对，识别遗漏字段、过期快照、错误映射和派生值不一致。
4. 执行完整性复审清单，尤其检查种族的两项特性、社群特性、职业物品、领域卡完整效果、武器/护甲、背景问题与关系字段。
5. 比对静态上限与 Runtime 状态：HP max、Stress max、Armor Slots、阈值、Hope 上限、Evasion、Proficiency 等。注意种族或其他角色特性可能增加资源槽；例如人类「精力充沛」会使基础压力槽额外 +1。当前 Stress 数值不能代替 Stress 上限核验。
6. 核对每种动态资源的权威路径与所有权：Hope / Stress、HP / Armor Slots、GM Fear，以及未纳入 Bridge 的领域卡指示物或其他计数器。不得将静态快照中的初始值误当实时值。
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
- 静态角色卡记录构建数据和资源上限；当前 Hope、Stress、HP 标记、护甲槽标记、GM Fear 等动态值只由其指定 Runtime 路径管理。
- 领域卡指示物等若未纳入 Bridge，必须标注其独立权威来源，不能假称已自动同步。
- 初始资源值、当前资源值、资源上限三者分别核对，不可互相替代。

每项结果必须标为「通过」「错误需修正」「来源缺失」「有意留白/暂缓」「不适用」。身份、资源上限、机制效果和权威来源未通过时，不得完成绑定或继续依赖该数据的机制结算。

### 新 Campaign 的固定启动顺序

新 Campaign 不得通过第一条 Action / Attack / Spellcast 请求隐式绑定。必须先完成 Preflight 的角色卡核验，再执行独立的 `bind_campaign` 事务：

1. 调用 `read_status`。若已有活动 Campaign，先确认玩家明确结束当前战役，再执行 `close_campaign` 归档；不得直接覆盖。
2. 确认正式角色卡 canonical source、`sheet_id`、`sheet_revision`，按下方「人物卡完整性复审清单」逐项核验；不得只检查资源总值。
3. 生成静态 `static_sheet` 与初始 Runtime `state`。静态卡片不包含当前 Hope / Stress / HP / Armor Slots / Fear；这些实时资源只进入 Runtime State。
4. 生成 `binding` manifest：`campaign_id`、`campaign_name`、`ruleset=daggerheart`、`ruleset_version=zh-CN-1.3`，以及每名 PC 唯一的角色卡来源和静态快照。
5. 向玩家展示角色卡和初始资源摘要，核对确认后，使用 `operation=bind_campaign`、新的 `request_id`、当前 `expected_revision`，一次提交 `binding` 与完整初始 `state`。
6. 等待 Actions 完成，确认 `campaign_bound=true`、campaign_id、revision 和每名 PC 的 `character_status`。
7. 再执行一次只读 `read_status`，独立核对角色身份、Hope / Stress / HP / Armor Slots、GM Fear 和 revision。
8. 只有写入结果与独立回读一致，才能进入第一幕。任一步失败都停止开团，不用聊天记录或旧卡片数值补洞。

`bind_campaign` 只建立正式 Campaign 与初始资源，不掷骰、不推进时间、不触发 GM Move。Bridge 已绑定时再次调用会拒绝；普通游戏操作在未绑定时也会拒绝。继续既有 Campaign 不重新绑定，只需 `read_status` 恢复状态。

既有活动 Campaign 的人物卡静态快照更新使用独立的 `migrate_character_binding` 事务：请求必须携带当前 `expected_revision`，并精确匹配当前 `sheet_id`、`sheet_revision`、`source_ref` 作为迁移前置条件；同时提交完整的新 `static_sheet`、目标 `sheet_revision` / `source_ref` 和经人物卡复核确认的资源上限。事务只更新指定角色的静态绑定快照及明确列出的派生上限（例如 Stress max），自动递增 revision；必须保留 Hope、Stress 当前值、HP 标记、Armor Slots 标记、GM Fear、Runtime Snapshot、未完成草稿和其他角色状态。该操作不关闭/重开 Campaign、不重置资源、不掷骰、不推进剧情。迁移失败时原状态保持不变。结束 Campaign 时使用 `close_campaign`，必须提供 `confirm_close=true`、完全匹配的 `campaign_id` 和最新 `expected_revision`；Bridge 先保存不可覆盖的完整归档，再清空活动槽并递增 revision。归档成功后才允许绑定下一场 Campaign。

如果绑定缺失、revision 冲突、角色或目标身份不清、状态损坏，阻断依赖该状态的机制行动，先恢复或核对。不得用默认角色、旧聊天数值或推测补齐。

## 2. 每次请求的固定协议

每次状态变更请求必须包含：
- `schema = daggerheart-chat-runtime-request`
- `schema_version = 1`
- 新的唯一 `request_id`
- `expected_revision`：本轮已确认的最新 revision
- `operation` 与操作参数 `input`

只有独立的 `bind_campaign` 请求携带完整 `state` 与 `binding`。普通游戏操作不得隐式绑定；绑定后，**请求不得再携带 state 或 binding**，由 Bridge 自动恢复保存状态和 Runtime snapshot。

提交后（实时游戏热路径）：
1. 等待本次 Python 执行与 Git 状态提交完成；不要额外触发 healthcheck、read_status 或测试。
2. **只读取一次** `state/last_response.json`，核对 `request_id`、`runtime.ok=true`、`exit_code=0` 和返回 revision。若 receipt 尚未更新，只查询本次 run 状态并等待；不要反复读取多个文件。
3. 成功的状态变更操作会在同一 Git commit 中保存 receipt 与 `campaign.json`。receipt 已含由提交后权威状态生成的 `character_status`，直接用它刷新聊天资源栏；**不再读取 campaign.json，不再执行 read_status，不查成功任务的 jobs / logs**。
4. 只有 receipt 不匹配、Actions 失败、结果不明、revision 冲突或发现状态异常时，才升级为恢复诊断：读取 campaign.json，并按需检查 workflow run / logs。
5. 只向玩家呈现 `player_card`（或批量流程返回的 `player_cards`）允许字段与 `character_status` 投影；不呈现 host_events、内部快照、绑定元数据、内部 ID 或 GM-only 数据。
6. 失败时停止推进，不猜测是否提交成功；按第 4 条进行定向恢复。
7. 同一请求重试必须复用原 request_id；不得生成新 ID 重掷。Bridge 保留最近 100 个成功请求的幂等记录。`close_campaign` 的请求记录也保留在活动状态与归档快照中，重试不会重复关闭或生成第二份归档。
8. `STATE_CONFLICT` 表示请求基于旧 revision。只在此时回读最新状态，判断原操作是否已提交；不可直接覆盖或盲目重发。

生产调用不得设置 `test_mode`，不得向 Runtime 注入骰面。测试模式仅用于自动化 / 合成战斗验收。

## 3. 自然语言与快捷入口路由

快捷入口只是路由别名；自然语言与快捷入口必须最终走相同操作序列。先判断玩家是在询问、表达意图，还是已明确承诺执行。不要因玩家询问“能不能”就自动掷骰。

| 玩家行动 | Runtime 流程 |
|---|---|
| 普通有风险行动（无预付 Hope 成本，玩家已明确决定行动且赌注已说明） | `quick_roll(flow=action)`；单次桥接调用完成掷骰与自动结果结算 |
| 需要支付 Experience / Help Hope 成本，或玩家需要先检查准备卡 | `prepare_roll(flow=action)` → 展示成本 → 玩家确认 → `confirm_roll` |
| 玩家攻击（无预付 Hope 成本且已明确承诺行动） | `quick_roll(flow=attack, target_id=...)` → 成功才 `prepare_damage` → `roll_damage` → 处理目标防护选择 → `apply_damage` |
| 玩家攻击（使用 Experience / Help 或需先确认资源成本） | `prepare_roll(flow=attack, target_id=...)` → 确认 → `confirm_roll` → 成功才 `prepare_damage` → `roll_damage` → 处理目标防护选择 → `apply_damage` |
| 需要检定的施法 | `prepare_roll(flow=spellcast)` → 确认 → `confirm_roll`；只有规则 / 卡牌要求伤害时接 Damage 流程 |
| 反应检定 | `prepare_roll(flow=reaction)` → 确认 → `confirm_roll`；按 Reaction 规则处理，不产生普通 Hope / Fear 资源结算 |
| 敌人攻击 | `prepare_adversary_attack` → 如需支付 Fear 加 Experience，先展示成本 → `roll_adversary_attack` → 命中才 `prepare_adversary_damage` → `roll_damage` → 询问/处理 Armor Slot → `apply_damage` |
| 使用治疗药剂（玩家明确选择消耗物品） | `roll_healing(source=..., die_sides=4)`；Runtime 随机掷 1d4 并减少 HP 标记，随后在 Session State 消耗对应物品数量 |
| 取消准备 | `cancel_roll`；不得留下已提交资源变化 |

规则裁定决定是否需要掷骰、Difficulty、Trait、武器伤害骰、敌人攻击修正、Evasion、伤害类型、目标防护和玩家选择。Runtime 负责执行已确认的机制，不负责替 GM 选取不在输入中的规则数据。


### 休整、死亡与资源状态

- **Stress：** 用 `mark_stress` / `clear_stress` 结算。Vulnerable 随 Stress 是否填满自动同步；额外 Stress 溢出至 HP，并可能触发 Death Move。普通卡牌效果需要改变 Hope / Stress 时，使用有明确原因的资源调整，不手改人物卡展示值。
- **Death Move：** PC 标记最后一个 HP 时进入 `awaiting_death_move`，立即让玩家选择并调用 `resolve_death_move`。等级由 Bridge 从绑定人物卡读取。Avoid Death 的 Scar 会永久减少 Hope 上限；Risk It All 按 Duality Dice 结算；Blaze of Glory 需要 GM 同意，先进入待完成状态，角色完成最后行动后再调用 `complete_blaze_of_glory`。未解决 Death Move 前，不允许用休整或治疗绕过。
- **休整：** 一次调用 `resolve_rest` 提交休整类型、中断状态和每名 PC 的两项 Downtime Moves；Tier 与 PC 数量由 Bridge 从绑定数据补入。正常休整的 Fear、休整计数与刷新信号由 Runtime 结算；Long-term Countdown 仍由 GM 选择是否推进。
- **中断休整：** 中断 Short Rest 不给 PC 休整收益；中断 Long Rest 只给 Short Rest 收益，因此必须选择 Short Rest Moves。中断时 GM Fear / Long-term Countdown 后果按 DH-I-019 显式裁定，不自动假设为 0。中断 Long Rest 后还必须通过 `resolve_interrupted_long_rest_counter` 选择 `count_as_short`、`reset_as_long` 或 `preserve`，完成裁定前不得开始下一次休整。
- **领域卡：** Runtime 返回免费 Loadout / Vault 调整与用途刷新信号；当前卡牌装载与单卡使用次数仍由 Session State 维护，不要把“刷新信号”误认为 Runtime 已修改卡牌库存。


### Runtime 与 GM / Session State 的职责边界

Runtime 自动提交的是有明确规则输入与状态所有权的机械结果：PC Hope / Stress / HP / Armor、GM Fear、已注册目标的伤害应用、多目标幂等、Death Move 与休整资源结算。GM 仍负责判断何时触发行动、选择目标与卡牌效果，并把结果叙述成虚构世界中的变化。

以下机制当前不由通用 Runtime 引擎自动调度，继续由 GM 按中文版 1.3 卡面 / 规则处理，并记录在 Session State：
- Spotlight / GM Turn 的推进、打断与行动顺序；
- Countdown 的创建、触发条件、推进选择与到零后的叙事后果；Long Rest 的 Long-term Countdown 推进仍由 GM 选择；
- Adversary Stress、Conditions、Feature Action / Reaction / Passive 的卡面特定触发与效果；
- Evolution、Phase Change、Minion / Horde 等依赖具体敌人数据的生命周期或特殊伤害处理。

这不是把规则交给即兴叙事：GM 必须逐条遵守对应卡面与规则；但不要为这些差异巨大的机制建立一个臆测性的通用状态引擎。若 Feature 改变了 Runtime 管理的 Hope / Stress / HP / Armor / Fear，仍须通过对应 Runtime / Bridge 操作提交，不能只改 Session State 的展示值。已注册目标的伤害应用会返回 `death_move_required` 或 `adversary_defeated` 信号，GM 据此继续处理对应规则流程。

## 4. 关键事务边界

- **Prepare 不等于 Roll**：准备卡先呈现行动、属性、难度、成本和可见风险；玩家确认前不得掷骰。
- **Roll 不等于 Damage**：攻击失败不掷普通伤害；成功后沿用同一攻击结果，不重复攻击检定。
- **Damage 不等于 Apply**：伤害骰完成后，先按规则处理 Resistance / Immunity、Threshold、Armor Slot 选择，再应用。
- **Adversary 使用 d20**：不得套用 PC Duality Dice。Fear 仅在明确选择支付敌人 Experience 时扣除。
- **资源边界**：Hope / Fear 变化来自 Runtime 结果；Fear 是公开资源，但 GM 的选择与隐藏后果仍按权限处理。Hope / Stress / HP / Armor Slots / Fear 均只从私有 Bridge Runtime State 读取和写入，不向第二份角色卡账本重复应用差分。
- **目标状态**：当前 Bridge 将 PC / Adversary HP 标记与 PC Armor Slot 标记保存在 damage_targets 中；这些字段与角色卡 / 通用 Resource Ledger 的外部自动同步尚未实现。绑定战役时必须把此事实纳入状态所有权约定，不能同时从另一份表格读写相同字段。
- **Host events**：Bridge 私有保存返回的 host_events 供审计 / 后续 Ledger 适配。保存 event envelope 不等于通用 Resource Ledger 已应用；未接通外部 Ledger 前，以 Bridge campaign state 为本桥接字段的权威状态。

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

GitHub Bridge 返回的是 UI-ready 数据契约，不是可以直接显示的原生组件。ChatGPT 对话必须把 `player_card` 转换为当前支持的 DIL 原生组件；不得把整张卡退化成普通段落，也不得声称已调用一个不存在的自定义组件。

- `component = DaggerheartRollCard`：使用结果卡布局，至少展示行动标题、Hope / Fear 独立骰面、Trait 与各项修正、总值公式、难度（仅在玩家可见时）、结果标签、资源变化和 pending_notice。
- `component = DaggerheartDamageCard`：使用伤害卡布局，展示伤害骰面 / 分组、固定加值、伤害类型、总伤害、阈值结果及下一步待决事项。
- `component = DaggerheartAdversaryAttackCard`：展示 d20、攻击修正、Evasion 对比、命中结果和伤害阶段。
- 其他卡型按其 `component` 与同一 player-safe 数据结构呈现；未知卡型使用简洁结构化回退，并保留原始结果含义。
- 结果卡的骰面、公式、总值、标签、资源变化全部直接取自 `player_card.data`；禁止在聊天层重新掷骰、复算或自行改写结果。
- 成功回执中的 `character_status` 是资源栏唯一刷新依据；不为渲染卡片额外读取状态文件。
- 玩家有真实选择时才显示待决卡 / 问题。没有待决选择时，不制造确认步骤。
- 每次结果先渲染卡片，再用简短叙事呈现世界后果；卡片不能替代场景叙事，叙事也不能替代骰子卡。
- 若一次 Runtime 操作返回多个阶段的 `player_cards`，按返回顺序连续渲染；不得只展示最后一张而丢弃前序检定结果。

默认使用 DIL 的 `card`、`row`、`grid`、`title`、`text`、`badge`、`divider` 等原生组件组合实现。仅在当前界面确实不支持组件渲染时，才使用上一条规定的文本回退。Daggerheart 正式骰子结果必须读取并使用 [DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md](../Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md) v1.0；该系统级模板同时适用于测试与所有正式跑团。不得拿人物卡模板、其他系统 Dice UI 或临时自创布局替代。

本地 Python 与 GitHub 状态读写的事务编排、CAS 并发保护、失败恢复及叙事并行规则见 [LOCAL_PYTHON_HOST_ORCHESTRATION_PROTOCOL.md](./LOCAL_PYTHON_HOST_ORCHESTRATION_PROTOCOL.md)。


## 6. 恢复与连续性

- 新对话恢复：必须先完成当前 Campaign 的 Preflight 与正式人物卡审计，再调用 `read_status` 读取权威人物资源栏与 revision，恢复当前未完成的 Draft / Result / Damage 阶段。该流程只覆盖当前战役、正式人物卡及其 Runtime 绑定；不执行回归测试、全仓库检查或工程验收。
- 当前对话继续：复用已核验状态与 revision；只在提交后更新 revision。
- 中断发生在提交前：查看 workflow 是否完成。未完成且无状态变化时，用同一 request_id 重试。
- 中断发生在提交后：读取保存状态与 processed_requests，恢复已有结果，不重掷。
- 已有结果等待玩家选择：继续该选择，不创建新 Roll。
- 角色卡静态数据来自已绑定的 `static_sheet` 快照；实时资源必须来自 Bridge Runtime State。装备、卡牌、Countdown 或其他尚未纳入 Bridge 的系统状态继续使用其既有权威来源，不得将其伪装成已自动同步。

## 7. 当前能力边界

已端到端验证：玩家 Attack → Damage → Adversary HP；Adversary d20 Attack → Fear Experience 成本 → Incoming Damage → Armor Slot / PC HP；状态跨多次 Actions 恢复；Fear / HP / Armor 变化持久化。

正式角色卡绑定、迁移与状态所有权已完成并通过验证。当前《未竟之旅》活动绑定：campaign_id=`daggerheart-the-unfinished-journey`，Runtime revision=9，sheet_id=`unfinished-journey-cangfa-v1`，sheet_revision=`PC_CANGFA:ce01683ba47b80a48293b3da8a6a9d25a0317816`。藏法的 Stress max 已校准为 7（包含人类「精力充沛」）；迁移保留 Hope、Stress、HP、Armor Slots、Fear 与 Runtime Snapshot。当前资源只由私有 Bridge Runtime State 管理。新对话默认恢复：执行当前战役 Preflight 与正式人物卡审计，读取战役说明 / Session State，并调用一次 `read_status`。这属于正常游戏恢复，不属于工程验收；不执行回归测试、全仓库检查或 Actions 测试日志检查。Bridge 已提供 `adjust_gm_fear`、`adjust_character_resource`、`mark_stress`、`clear_stress`、`resolve_death_move`、`complete_blaze_of_glory`、`resolve_rest`、`resolve_interrupted_long_rest_counter`、`adaptability_reroll`、`volatile_magic_reroll` 与 `roll_healing` 等主持层操作；物品数量仍由 Session State 维护。原生 MCP / 更低延迟调用、完整卡牌 / 子职业效果自动化、完整战斗叙事与 GM 后果自动衔接仍可继续迭代。

这份协议是 GM 的调用入口，不代表系统规则核验或实际战役 Preflight 可以省略。


## 8. 低延迟检定路径

为了减少一次普通检定的等待，增加 `quick_roll` 快速路径：

- 适用条件：玩家已经明确决定执行该行动；GM 已说明足以支持决策的赌注；Trait、Difficulty、目标与修正已确定；本次没有预付 Hope 成本。
- 快速路径在单次 Bridge 请求中完成 Draft、Roll 与自动结果结算，不再为无成本准备卡额外执行多次 Host / GitHub 往返。
- 只要选择 Experience 或 Help（会在投掷前支付 Hope），就必须回到 `prepare_roll` → 玩家确认 → `confirm_roll`，不能用快速路径绕过资源成本确认。
- Reaction 仅在规则 / Feature 明确要求时才使用；快速路径不改变 Reaction 的骰子与资源规则。
- 快速路径不自动决定叙事后果，也不自动应用 Armor Slot、目标选择或其他需要玩家决定的结果。
- 不需要每次操作后额外调用 `read_status`：继续使用上一次成功响应返回的 revision 与 `character_status`。只有新会话恢复、提交结果不确定、revision 冲突或状态异常时才回读。
- 同一时刻只提交一个状态变更请求；沿用 `request_id` 幂等重试和 `expected_revision` 冲突保护，不并行写状态。

此路径减少的是远程往返，不减少规则检查，也不更改中文版 1.3 的任何机制。


## 人物卡显示固定入口（强制）

当用户说「显示人物卡」「查看人物卡」「刷新人物卡」时，使用系统级模板，不得将模板定义成藏法或任何单一角色的专属规范。

### 适用范围
- 《匕首之心》所有 PC。
- PC 级别 L3 NPC。
- 不适用于普通 NPC / 敌方卡，除非用户明确要求使用 PC 卡结构。

### 固定读取流程
1. 根据当前战役 manifest / roster，确定目标角色的 canonical sheet source、角色类型（PC 或 PC 级别 L3 NPC）、character_id、sheet_id 与 sheet_revision。
2. 读取该角色最新正式人物卡，核对身份、构建、资源上限、能力、领域卡、装备和物品。
3. 读取当前活动战役 Runtime 的 read_status，取得该角色 Runtime 管理的当前 HP / Hope / Stress / Armor 状态及对应上限。不要读取或展示 GM Fear 作为玩家角色资源。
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

- 等待本地 Python Runtime 与 GitHub Host 事务提交期间，可以同步准备与本次 Roll / Damage / Apply 结果无关的场景描写、环境反馈、NPC 独立行动素材和后续叙事衔接。
- 不得提前确定 Hope / Fear、检定结果、伤害、Armor Slot、HP / Stress 变化、目标状态或 NPC 对结果的最终反应；不得提前写入 Session State 或 CANON。
- 只有 GitHub 原子提交成功、receipt 与最新 revision 核验完成后，才依据真实结果筛选和整合叙事；与结果不符的预备内容必须丢弃或修订。
- NPC 反应仍由其知识、目标、动机、能力、资源和机会决定，不因玩家检定结果或 GM 等待便利而自动配合。
- 同一 Campaign 的状态变更请求严格串行；叙事准备可并行。GitHub main 写入必须使用以读取时 HEAD 为 parent 的单一 commit，并以 `force=false` fast-forward-only 更新；冲突或提交结果不明时先回读核验，不得覆盖、盲目重试或重掷。详见 LOCAL_PYTHON_HOST_ORCHESTRATION_PROTOCOL.md。

此项为默认执行要求，不需要玩家在每次行动前重复提出。



## 10. 本地 Python 权威 Runtime 执行状态（用户指定，优先于旧 Actions 热路径）

用户已明确指定：正式游戏中的检定应由当前对话 Python 内核直接执行已验证的权威 Daggerheart Runtime；不要每次行动触发 GitHub Actions。首次装载并核验后，在同一 Python 内核生命周期内复用模块与绑定数据，不重复读取源码。此要求同时受通用协议 `GM_Training/14_ROLL_RESOLUTION_ROUTING_PROTOCOL.md` §8 约束。

### 10.1 启用条件

本地 Daggerheart Runtime 只有在以下条件全部满足后才可标记为 ACTIVE：
- 完整 `chat_runtime_cli.py`、`roll_runtime.py` 及必要依赖已实际装载进 Python 内核，且源码 commit SHA 与 Workbench `main` 的权威版本一致；
- 当前 Campaign Binding、正式人物卡静态快照、Runtime revision 和所有动态资源来源已核对；
- Python 执行结果可通过安全、幂等、串行的事务写回私人 Runtime 状态，不能只在聊天或 Python 内存里改变 Hope / Fear / HP / Stress / Armor；
- `player_card` 与 `character_status` 从同一次权威执行回执生成，并按 `Systems/Daggerheart/Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md` v1.0 渲染骰子结果卡；
- 已完成端到端验证并分别测量意图识别、规则/参数路由、Runtime、事务提交、玩家投影与页面输出阶段。

### 10.2 当前状态与阻断行为

当前已验证：权威 Python 源码在当前内核按 Git Blob SHA 完整装载；`process_request` 已通过 Hope 成功/失败、Fear 成功/失败、Critical、Attack → Damage 和 Adversary d20 的合成状态 Runtime 测试；player_card、host_events 与 snapshot 输出均已检查。系统级骰子结果模板 v1.0 已建立并写入 GitHub，测试和正式跑团统一使用。

GitHub Connector 与 Python 内核仍是隔离工具环境，必须由 ChatGPT Host 显式搬运请求/状态与结果。本地 Host 编排协议定义了同一 Campaign 单写者、expected_revision、Git main expected-head compare-and-swap、campaign state + receipt 单一 Git commit、幂等恢复和未知提交结果核验。已完成隔离 Host 事务验证：从迁移前的实际战役 revision 12 读取状态并在 Python 副本上执行 Runtime；将候选状态与 receipt 通过单个 Git commit 写入 Workbench 测试路径，回读字段一致后清理测试文件。并发测试以同一 base commit 创建两个 sibling commits：第一个 fast-forward 更新成功，第二个被 GitHub 以 HTTP 422 `Update is not a fast forward` 拒绝，main 未被覆盖；测试文件已清理。**真实战役状态已于 2026-12-02 迁移至 Campaign Runtime 目录并重置为 revision 13；该迁移不是玩家行动，尚未执行真实玩家行动的生产提交。** 当前状态为 `BLOCKED_LIVE_CAMPAIGN_TRANSACTION_ON_FIRST_AUTHORIZED_ACTION`；不得把隔离测试冒充真实战役写入。

GitHub Actions 不得作为正常游戏检定路径或静默回退。若正式行动需要检定，而本地 Host 事务仍未就绪，暂停该次机制结算；只有用户明确批准某一次临时回退时，才可使用旧 Bridge。

### 10.3 缓存与恢复

新对话初始化必须执行 GM_Training/15_PYTHON_RUNTIME_BOOTSTRAP_PROTOCOL.md 中的 Daggerheart manifest：读取本协议、ROLL_RUNTIME_SPEC.md，完整载入同一 Workbench commit 下的 chat_runtime_cli.py 与 roll_runtime.py，并核对私人 Bridge 的 binding/state。不得只凭记忆或上次对话摘要声称已加载。

- 同一 Python 内核存活期间，首次成功装载的权威模块、依赖、源码 SHA、Campaign Binding 和只读静态数据可缓存复用。
- 每次行动仍须读取/确认最新的动态 revision 或通过安全事务接口取得当前状态；不得缓存 Hope、Fear、HP、Stress、Armor 等动态余额作为长期权威值。
- 新对话或内核重置后，Python 内存不保证存在；从 canonical source 重新装载一次并核验，不得声称跨对话常驻。
- 本地执行 ACTIVE 后，原 §2 中等待 Actions 的步骤及 §9 中等待 Bridge/Actions 的叙事并行说明，仅在用户明确批准临时回退时适用；正常路径改为等待本地 Runtime 与权威事务回执。
