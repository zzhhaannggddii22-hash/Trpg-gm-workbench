# Daggerheart Roll Runtime — 流程规范 v0.1

> 适用规则集：Daggerheart Core Set  
> 规则参考：Official Daggerheart SRD 2.0（2026-08-25），并以本目录 Rule_Reference / Errata Crosscheck 为本地裁定基准  
> 状态：LOCAL PYTHON ROLL ADAPTER IMPLEMENTED / CHAT UI RENDERED IN CURRENT CONVERSATION  
> 目的：把高频投掷转化为可复用、可暂停的本地执行流程；不改变规则。Runtime 在当前 Python 环境中执行，返回状态由当前对话持续维护；不依赖 Host / Bridge 服务。

## 运行摘编

中文版 1.3 Core Set。卡面、特定规则及 Runtime 事务采用下文对应章节。需精确数值或例外时先读取相关原文。

### 常规裁定

由虚构与规则触发区分 Action、Reaction、Attack、Spellcast 与敌人行动。Action 用 Hope/Fear 各 d12 加适用修正与已选优势/劣势骰；保留两颗原骰，总值达到难度即成功，Hope 高则玩家 Hope +1，Fear 高则 GM Fear +1。双骰相同为自动暴击，玩家 Hope +1 并清除 1 Stress。Reaction 比难度，双骰相同为暴击反应；不产生 Hope/Fear 或额外 GM Move，也不能用 Help。只有命中才进入通常伤害。PC 攻击与敌人 d20 的判定分开。相关经历在投掷前声明，每项花 1 Hope 加其修正；通常不能见骰后补报，除非能力明示时机。未指定难度时，按障碍、时间压力与失败代价取值；5 到 30 的难度表是基准，GM 可按具体处境取中间值。

### 资源与事务

核对谁付成本、谁承受变化和当前余额。伤害先应用抗性/免疫，再按阈值标记；直接伤害不走护甲减伤。玩家可以选择护甲或预付成本时保留选择节点。同一 Roll ID 和已应用事件在重试时复用。前值缺失按相关事务回读。

### 版本与例外

跟随绑定的版本、扩展、卡面和状态。普通投掷使用性能快速路径 §7。优势、Help、暴击伤害、敌人自然骰和特殊卡面的精确边界分别核对 §3–5。事务、API 输入和恢复见 §6–7。

## 0. 版本边界与术语

- 默认 Campaign Binding：Core Set only。
- Hope 与 Fear 是 Core Set 的基础资源；名为 **Hope & Fear** 的扩展内容（额外职业、Dread 领域等）默认关闭。不得把“关闭扩展”误解为关闭基础 Hope / Fear 机制。
- 中文界面沿用项目术语表与用户确认的中文 1.3 译名；英文规则术语保留在数据字段中，便于逐项回查。
- 当前 chat_runtime_cli.py 与 roll_runtime.py 构成本地 Python 规则执行 Runtime。每个新的 Python 环境加载两份文件一次；每次调用传入当前 state，Runtime 返回更新后的 state 与 runtime_snapshot，由当前对话继续传递和维护。

## 1. 设计目标

1. 常规投掷通过自然语言或快捷入口快速调用，不要求玩家重复提供角色卡上已有的数据。
2. 一次投掷只结算一次；骰面、修正、结果、资源变化和后果可追溯。
3. 规则计算自动化，叙事裁量与玩家资源选择仍由 GM / 玩家掌握。
4. 投掷流程可以暂停、恢复和组合；例如 Attack Roll 成功后转入 Damage Roll，再转入 Incoming Damage。
5. 不为无真实风险的行动强制投掷；不把所有场景变化都机械转换为检定。
6. 所有写入状态的动作采用事务式提交与事件去重，避免重复扣费、重复加资源、重复推进 Countdown。

## 2. 投掷类型注册表

| Flow ID | 中文入口 | 规则类型 | 骰子 | Hope / Fear 结算 | 备注 |
|---|---|---|---|---|---|
| DH-ROLL-ACTION | /行动 | Action Roll | Hope d12 + Fear d12 | 正常结算 | 通用 PC 行动 |
| DH-ROLL-ATTACK | /攻击 | Attack Roll（Action Roll 子类） | Hope d12 + Fear d12 | 正常结算 | 成功后进入伤害流程 |
| DH-ROLL-SPELLCAST | /施法 | Spellcast Roll（Trait Roll） | Hope d12 + Fear d12 | 正常结算 | 仅卡牌/特性要求时调用；造成伤害时同时遵循 Attack |
| DH-ROLL-REACTION | /反应 | Reaction Roll | Hope d12 + Fear d12 | 不结算 Hope / Fear | 不触发额外 GM Move；暴击忽略本次本会承受的影响 |
| DH-ROLL-GROUP | /协同行动 | Group Action | 协助者 Reaction + Leader Action | 仅 Leader Action 正常结算 | 每名协助者成功 +1、失败 -1 |
| DH-ROLL-TAG-TEAM | /联手 | Tag Team Roll | 两组 Action Roll | 按最终选用结果结算 | 3 Hope；两名参与者各掷一组，选一组结果应用于共同动作 |

注意：敌人标准攻击不是 Duality Dice，而是 d20 + Attack Modifier 对比 PC Evasion；敌人 Reaction 也按敌人规则执行。不能为了 UI 统一而强行让所有掷骰都走同一个骰型。

## 3. 标准 Action Roll 生命周期

### A. 准备（PREPARE）

创建一个尚未投掷的 Roll Draft，读取角色与场景已有信息：

- actor / character ID、当前 Trait 与数值；
- roll purpose、目标、Difficulty 及其来源；
- 当前武器 / 卡牌 / 能力及其指定 Trait；
- 当前条件状态与适用的 Advantage / Disadvantage；
- 可用 Experiences；
- 可用协助者及其 Help 资格；
- 已声明的额外骰、能力和资源成本；
- 规则版本、Campaign Binding、唯一 roll_id。

准备阶段必须完成：
1. **行动与风险确认**：先确定虚构行动是否真的需要掷骰。
2. **Trait 确认**：能力有指定 Trait 时必须遵从；否则按行动方式选择合理 Trait。
3. **Difficulty 确认**：攻击敌人时读取目标 Adversary Difficulty；一般行动由 GM 根据阻碍、风险、压力和目标防备确定。
4. **前置资源确认**：Experience 通常在投掷前花费 Hope；Hope Feature 等能力按其卡面时机处理。不能看到骰面后追补通常应在投掷前声明的加值。
5. **优势 / 劣势归并**：行动者的普通来源先一对一抵消；剩余优势或劣势最多产生一枚 d6。Help an Ally 是独立的协助：每名协助者支付 1 Hope 并掷自己的 d6。行动者在自身优势骰与协助骰中取最高值相加，并照常扣除自身适用的劣势骰。
6. **向玩家展示赌注**：显示 Difficulty（若桌面决定隐藏则不显示数值）、资源成本和可理解的主要风险。玩家确认后才能投掷。

准备阶段不得提前改变角色资源。若支付 Hope，应产生独立的已确认成本事件；投掷取消时按事务规则回滚未提交的成本。

### B. 投掷（ROLL）

基础计算：

`total = hope_d12 + fear_d12 + trait_modifier + applicable_experience + other_flat_modifiers + selected_d6`

- Hope Die 与 Fear Die 必须分别保存原始骰面，不能只保存总值。
- 普通 Advantage / Disadvantage 最多应用一枚 d6；Advantage 加骰，Disadvantage 减骰。
- 多个 Help 骰各自保留骰面，但只取符合规则的最高优势骰加入行动者总值。
- 每项修正都要有来源标签；不允许把 Experience、Trait、卡牌修正合并成无法解释的单一数字。
- 对规则明确使用其他骰型的效果，走对应子流程，不得强行套用此公式。

### C. 判定（RESOLVE）

判定顺序：

1. 若 Hope Die = Fear Die：Critical Success，自动成功；不再用总值与 Difficulty 判断成败。
2. 否则，若 total >= Difficulty：成功（与 Difficulty 相等也成功）。
3. 否则：失败。
4. 非暴击时，Hope Die > Fear Die 为 Hope 结果；Fear Die > Hope Die 为 Fear 结果。

五种标准结果：

| Result ID | 判定 | 资源变化 | 叙事 / Spotlight |
|---|---|---|---|
| critical_success | 双骰相同 | PC Hope +1；清除 1 Stress | 自动成功、额外收益；视为 Hope 结果 |
| success_with_hope | 成功且 Hope Die 较高 | PC Hope +1 | 成功；玩家侧继续掌握焦点 |
| success_with_fear | 成功且 Fear Die 较高 | GM Fear +1 | 成功必须保留；附带代价/复杂状况；GM 接管焦点 |
| failure_with_hope | 失败且 Hope Die 较高 | PC Hope +1 | 未达成意图；较轻后果；GM 接管焦点 |
| failure_with_fear | 失败且 Fear Die 较高 | GM Fear +1 | 未达成意图；重大后果；GM 接管焦点 |

资源上限：
- PC Hope：0 至当前可用 Hope Slot 上限；基础上限为 6，Scar 永久划去 Hope Slot 后降低。
- GM Fear：0–12。Fear 是 GM 的资源，但资源池默认向玩家公开显示。
- 达到上限时，新增资源被截断；事件记录实际变化量，不储存隐藏溢出。
- Critical Success 只按暴击分支结算一次 Hope，不再叠加普通 Hope 分支。
- Action Roll 的结果资源变化与 GM Move 是两个相关但独立的处理阶段；不能把每个 Fear 结果固定解释为攻击，也不能把每个 GM Move 都收费。

### D. 结果处理（AFTERMATH）

Roll Resolver 只返回结构化判定结果，不替 GM 选择叙事后果：

- success_with_hope：玩家描述成果，GM 呈现世界回应。
- success_with_fear：先确认玩家目标成功，再确定与当前局势相符的代价 / 复杂状况。
- failure_with_hope：目标未达成，产生较轻后果或新的局势变化。
- failure_with_fear：目标未达成，局势显著恶化。
- critical_success：自动成功并给予额外收益；若是攻击，追加暴击伤害规则。

后果可以改变信息、位置、时间、关系、危险、资源或机会；不得默认等同于 HP 伤害。GM Move 的 Soft / Hard、严重度与回应窗口按 GM Runtime Field Guide 处理。

### E. 提交（COMMIT）

每次状态变化作为独立事件提交，最少包含：

- event_id、roll_id、timestamp / sequence；
- event_type、actor_id、target_id（若有）；
- rule_id、rule_version、campaign_binding；
- before、delta、after；
- source / reason；
- visibility（player / GM / private）；
- status（draft / committed / reverted）。

提交要求：
- 同一 event_id 重放不得重复应用。
- Roll 已提交后恢复对话不得重新掷骰。
- 失败或取消的准备阶段不得留下 Hope / Fear 变化。
- 同次 Roll 的资源变化、Countdown 推进、卡牌消耗等必须各自拥有明确事件来源，不能依靠聊天文本推断是否已经结算。
- 事件日志与当前快照不一致时，以已提交事件重建快照，并报告冲突；禁止静默覆盖。

## 4. Reaction Roll 专用分支

Reaction Roll 使用 Duality Dice 与适用 Trait / 修正，但不是 Action Roll 的资源结算：

- total >= Difficulty 为成功；否则失败。
- 双骰相同为 Critical Success。
- Hope / Fear 哪颗骰子更高不产生资源变化。
- 不增加 PC Hope 或 GM Fear。
- 不触发额外 GM Move，也不因 Reaction Roll 结果自动转移 Spotlight。
- Critical Reaction：忽略该次成功时本会承受的影响（例如伤害或标记 Stress）；不获得 Hope，不清除 Stress。
- 不能通过 Help an Ally 协助 PC Reaction Roll。
- Reaction Roll 不应推进“每次 Action Roll”触发的 Countdown，除非特定规则明确要求。

UI 必须将 Reaction Roll 标为“反应”，并明确显示“本次不产生 Hope / Fear 资源变化”，防止玩家将其误认为普通行动判定。

## 5. Attack / Spellcast 的组合规则

### Attack Roll

- Attack 是以造成伤害为目的的 Action Roll。
- 使用武器或法术指定 Trait；徒手攻击由 GM 在 Strength / Finesse 中选择。
- 对 Adversary 攻击时 Difficulty 等于目标 Adversary Difficulty。
- 成功后才进入 Damage Roll；失败不进行普通伤害，除非能力另有规定。
- 武器伤害骰数量 = Proficiency；固定伤害修正只加一次。
- 暴击：正常掷伤害骰，再加伤害骰可取得的最高总值；固定修正不倍增。
- 伤害应用顺序：Resistance / Immunity 先于 Damage Threshold；Direct Damage 不可通过 Armor Slot 降低。
- 默认每次 incoming attack 最多标记 1 个 Armor Slot，将伤害严重度降低一个阈值。若装备 / 特性明确允许额外 Armor Slot 或更高减伤幅度，宿主必须从当前卡牌效果显式提供 `armor_slots_per_hit_limit` / `armor_reduction_per_slot`；不得默认放宽。
- 一次能力攻击多个目标时，按能力文本决定一次或多次伤害结算；默认不擅自重复掷骰。

### Spellcast Roll

- 只有卡牌 / 特性明确要求 Spellcast Roll 时才调用。
- 使用 Subclass 指定的 Spellcast Trait。
- 造成伤害的 Spellcast 同时属于 Attack，成功后进入对应伤害流程。
- 施法效果、目标数量、持续时间、失败后果以卡牌文本为准；Runtime 不得自行推导一个通用“施法失败惩罚”。

### 敌人攻击

- Adversary 标准攻击使用 d20 + Attack Modifier 对比 PC Evasion。
- 命中后按 Stat Block 掷伤害骰。
- 自然 20 的自动命中与额外伤害按敌人攻击规则处理。
- 不使用 PC Duality Dice UI，不生成 PC Hope / GM Fear 的 Duality Dice 结果。
- Adversary attack Runtime 使用 d20 + Attack Modifier 对比目标 PC Evasion；自然 20 自动命中并触发伤害骰最大值加成，自然 1 不自动失败。
- Adversary Advantage / Disadvantage：有优势时额外掷 1d20 取高，有劣势时额外掷 1d20 取低；多个同类来源不叠加，优势与劣势一对一抵消。
- GM 可在投掷前支付 1 Fear，加入 Adversary Stat Block 中相关 Experience 修正；该 Fear 成本独立记录并由宿主 Resource Ledger 提交。
- 命中后进入 Incoming Damage Roll；未命中不掷伤害。敌人攻击本身不改变 PC Hope / GM Fear。只有 Stat Block / 特性明确要求时才额外调用 Reaction Roll。

## 5.1 低延迟快速检定

`quick_roll` 将无预付 Hope 成本的明确行动合并为单次 Runtime 操作：prepare → roll → commit。

适用条件：
- 玩家已明确决定行动，GM 已说明赌注；
- 所有机械输入已确定；
- `experiences` 与 `help_character_ids` 均为空。

若使用 Experience 或 Help，必须使用常规 Draft / Confirmation 流程，让玩家先看到 Hope 成本并确认。快速检定不绕过规则核验、资源上限、幂等或持久化提交；它只减少一次远程调用和一次等待。

## 6. UI 交互契约

### 常驻状态栏

至少显示：
- 当前玩家角色 Hope（数值 / 6）；
- GM Fear（数值 / 12），默认向玩家公开显示；若某 Campaign 明确采用 GM-only 可见性，必须由 Campaign Binding 显式配置。
- 当前 PC HP、Stress、Armor Slots；
- 当前活动条件与正在进行的 Roll / pending decision。

Hope 与 Fear 应采用独立颜色和图形语义，但不可只用颜色传递信息；需同时显示文字、数值和变化方向。

### 投掷卡片：必须展示的字段

1. 投掷类型（Action / Attack / Spellcast / Reaction / Group / Tag Team）。
2. 行动描述、角色、目标、Trait、Difficulty。
3. Hope d12 与 Fear d12 的独立骰面。
4. 若有 Advantage / Disadvantage / Help：显示 d6 骰面、来源和最终采用值。
5. 修正列表：Trait、Experience、卡牌、装备、临时效果分别列出。
6. 总值计算式与最终总值。
7. 成功 / 失败与 Hope / Fear / Critical 结果标签。
8. 资源变化：变化前 → 实际变化 → 变化后；无变化也明确说明。
9. 后续待处理事项：叙事后果、Damage Roll、玩家选择、GM Move、Countdown 等。
10. Roll ID / 状态，供恢复与审计使用。

### 本地 Python 执行入口\n\n每个新的 Python 环境加载 `chat_runtime_cli.py` 与 `roll_runtime.py` 一次，直接调用 `process_request()`。完整调用、状态传递与存档检查点见 [LOCAL_PYTHON_RUNTIME_EXECUTION.md](./LOCAL_PYTHON_RUNTIME_EXECUTION.md)。`host_event_payloads()` 仅是 Runtime 内部兼容数据，不代表外部 Host / Ledger 已应用。\n\n### 玩家投影与 UI 安全边界

- `render_payload(roll_id, viewer="player")` 默认只返回玩家投影；GM 完整数据必须显式调用 `viewer="gm"`。
- 玩家投影字段严格限定为通用 Runtime §14.19 allowlist：`kind`、`headline`、`result`、`dice`、`choices`、`resource_changes`、`current_resources`、`narrative`、`pending_notice`。
- 玩家投影应包含公开 Fear 余额与本次变化；不得包含内部 roll_id / event_id、Ledger / Manifest 标识或 GM-only 后果。隐藏 Difficulty 时不输出其数值。
- 伤害卡使用同一 allowlist；内部目标 ID 不进入玩家投影。
- UI 只渲染获准投影，不负责规则裁定、投骰或修改资源。宿主必须先完成 Roll / Damage 的规则提交，再渲染最新投影。
- 快照仅保存投掷/伤害流程与事件信息，不复制 Hope / Fear / Stress 余额。恢复时从既有 Resource Ledger / Runtime State 注入当前资源，避免建立第二份资源权威。

### 分步显示

- **准备卡**：展示行动、属性、Difficulty、修正来源、预付资源与风险；提供“确认投掷 / 修改 / 取消”。
- **结果卡**：显示骰面、公式、总值、结果标签、自动资源变化。
- **待决卡**：只呈现真正需要玩家或 GM 决策的事项，例如是否使用 Armor Slot、选择哪项能力、目标/范围确认。
- **结算卡**：显示最终状态差分与事件记录。

不应把所有步骤塞入一个巨大表单。默认只显示当前阶段；高级细节可展开。无歧义且已绑定角色卡的数据自动填入。

### 可见性

- 玩家可见：自己的骰面、修正、行动结果、自己角色资源变化、公开 Fear 池和公开场景状态。
- GM 可见：隐藏 Difficulty（若启用隐藏难度）、GM-only 后果草案、隐藏敌人状态，以及完整的 GM 资源审计信息。
- 共享视图：可由 Campaign Binding 显式指定。
- UI 不得因渲染同一 Roll Card 而意外泄露 GM-only 字段。

### 快捷入口与自然语言

快捷入口是别名，不是另一套规则：
- /行动 → DH-ROLL-ACTION
- /攻击 → DH-ROLL-ATTACK
- /施法 → DH-ROLL-SPELLCAST
- /反应 → DH-ROLL-REACTION
- /协同行动 → DH-ROLL-GROUP
- /联手 → DH-ROLL-TAG-TEAM
- /资源 → 状态面板

自然语言识别应优先复用当前场景和角色卡数据。信息不足时只问最关键的一项；不得重复询问已有数据。快捷入口与自然语言必须最终调用同一个流程 ID。

## 7. 状态事务与失败恢复

一次 Roll 至少分成：
1. Draft created；
2. Inputs confirmed；
3. Dice rolled；
4. Result resolved；
5. Automatic resource deltas applied；
6. Player / GM choices resolved；
7. Consequences committed。

规则：
- 投掷后不可因 UI 重绘、网络重试、会话恢复而重新掷骰。
- 资源变化与骰面绑定同一 roll_id，但分别记录独立 event_id。
- 玩家选择 Armor Slot / 能力成本时，先验证资源充足，再原子性提交。
- 同一事件重复调用时返回已提交结果，不再扣费或增加资源。
- 对话中断时保留当前状态与待决事项，恢复后从未完成阶段继续。
- GM 可以撤销尚未向玩家公开、且未导致后续状态依赖的未提交草案；已提交事件只能通过明确的反向事件更正，不直接删除历史。

## 8. 第一阶段自动化验收矩阵

| Test ID | 输入 / 边界 | 必须验证 |
|---|---|---|
| DH-ROLL-001 | Hope 高、成功 | Hope +1，Fear 不变 |
| DH-ROLL-002 | Fear 高、成功 | GM Fear +1，玩家成功保留 |
| DH-ROLL-003 | Hope 高、失败 | Hope +1，Fear 不变 |
| DH-ROLL-004 | Fear 高、失败 | GM Fear +1，Fear 结果与失败均正确 |
| DH-ROLL-005 | 双骰相同且总值低于 Difficulty | 自动 Critical Success；Hope +1、Stress -1 |
| DH-ROLL-006 | 总值等于 Difficulty | 成功 |
| DH-ROLL-007 | Hope 已达 6 后再获得 Hope | 实际增加 0，不溢出 |
| DH-ROLL-008 | GM Fear 已达 12 后再获得 Fear | 实际增加 0，不溢出 |
| DH-ROLL-009 | Stress 为 0 的 Critical | Stress 不得变成负数 |
| DH-ROLL-010 | Stress 满格的 Critical | 清除 1 Stress，并解除由满 Stress 触发的 Vulnerable |
| DH-ROLL-011 | Reaction Hope 较高 | 不改变 Hope / Fear，不触发 GM Move |
| DH-ROLL-012 | Reaction Fear 较高 | 不改变 Hope / Fear，不触发 GM Move |
| DH-ROLL-013 | Reaction Critical | 忽略本次影响；不获得 Hope、不清除 Stress |
| DH-ROLL-014 | 普通 Advantage 与 Disadvantage 同时存在 | 一对一抵消，净状态正确 |
| DH-ROLL-015 | 多个 Help 协助者 | 每人支付 1 Hope 并掷 d6，只采用最高有效优势骰 |
| DH-ROLL-016 | Experience 未在投掷前声明 | 不允许在见骰后追补 |
| DH-ROLL-017 | Roll 取消 / 未确认 | 不产生骰子与状态副作用 |
| DH-ROLL-018 | 同一 roll_id 重试 | 返回同一结果，不重新掷骰 |
| DH-ROLL-019 | 同一资源事件重复提交 | 不重复改变资源 |
| DH-ROLL-020 | GM Fear 可见性为 GM-only | 玩家视图不包含 Fear 数值或隐藏后果 |
| DH-ROLL-021 | Attack 成功 | 进入 Damage Roll；不重复 Action Roll |
| DH-ROLL-022 | Attack 失败 | 不产生普通伤害骰 |
| DH-ROLL-023 | Attack Critical | 伤害骰最大值加成只应用一次 |
| DH-ROLL-024 | Spellcast 造成伤害 | 同时遵循 Attack 与 Damage 流程 |
| DH-ROLL-025 | 任何 Roll Card 重绘 / 恢复 | 已掷骰不重掷，已提交资源不重复变化 |

## 9. 当前实现状态

已实现独立 Python Roll Adapter（`Runtime/roll_runtime.py`）与传输中立的聊天宿主 CLI（`Runtime/chat_runtime_cli.py`），覆盖 Action / Attack / Spellcast / Reaction、Adversary d20 Attack、玩家伤害骰与伤害应用、/行动 /攻击 /施法 /反应快捷入口、Experience 预支付、Help 计入 Advantage 来源并参与一对一抵消；优势骰池仅取最高值、Hope / Fear / Stress 结算、伤害骰、暴击伤害、伤害阈值、Armor Slot、Resistance / Immunity、应用事件去重、可恢复快照和玩家安全投影。玩家投影默认公开显示 Fear 池与本次变化，但不暴露内部 GM 字段。自动化测试位于仓库根目录：Core 参考执行器 109 项、Roll Adapter 83 项、Chat Runtime CLI 9 项，均通过。

Chat Runtime CLI 与 Roll Adapter 在当前 ChatGPT Python 内核中执行；Host / Bridge / GitHub Actions / Vercel Queue 均已废弃。CLI 接收当前对话传入的 state，执行规则并返回更新状态与玩家安全投影；当前对话维护活动快照，Campaign 文件只在明确存档点更新。此实现面向单人 ChatGPT 跑团，不需要远程服务、队列、后台 worker 或分布式协调。

Roll snapshot 不保存独立资源余额；每次执行由当前对话传入最新活动 state，Runtime 返回更新后的状态。Hope / Fear / Stress / HP / Armor Slots 不得建立第二份账本。卡牌专属修正、Group Action / Tag Team、伤害后的完整 GM 后果与 Countdown 事务衔接仍按本规范未实现项处理。

聊天宿主的自然语言 / 快捷入口映射、请求事务、错误恢复和玩家投影调用约定见 [CHAT_RUNTIME_CALL_PROTOCOL.md](./CHAT_RUNTIME_CALL_PROTOCOL.md)。

## 10. 第一阶段交付边界

第一阶段只验收：
- Roll Draft / Roll Resolver / Result Card 的数据契约；
- Action Roll 与 Reaction Roll 的正确差异；
- Hope / Fear 资源结算、上限、事件日志；
- Advantage / Disadvantage 与 Help 的骰子呈现；
- 快捷入口与自然语言共用同一流程；
- Attack / Spellcast 能正确挂接后续流程。

不在本阶段宣称已完成：
- 完整生产 GM Runtime；
- 实时多人同步；
- 完整角色卡编辑器；
- 全部卡牌 / 子职业能力的自动解释；
- 所有战斗、休息、升级与死亡流程 UI；
- 实际桌面 / 玩家短场景验收。

## 11. 已知风险与需继续核验

- 本规范以 SRD 2.0 和现有项目规则摘要为基准；完整 Core Rulebook 的未公开内容仍需合法来源逐项补齐。
- Advantage / Disadvantage、Help、Experience 与特定能力可能存在文本限定；实现时必须保留来源和规则 ID，不能只依赖通用加值逻辑。
- Reaction Roll 的触发条件来自具体攻击 / 危险 / 特性；UI 不得在没有触发依据时主动要求 Reaction。
- 角色状态、装备阈值、领域卡使用次数、临时效果和场景 Countdown 需要与本 Roll 的事务边界明确关联。
- 当前系统保持 candidate；规范完成不代表实际跑团验收通过。

## 12. 官方与项目内核验入口

- Official SRD 2.0: https://www.daggerheart.com/srd/
- Official Downloads / Core Errata: https://www.daggerheart.com/downloads/
- 项目核心运行手册：../Rule_Reference/CORE_RULES_RUNTIME.md
- GM 运行专题：../GM_RUNTIME_FIELD_GUIDE.md
- 规则疑点登记：../Rule_Reference/RULE_ISSUES.md
- 勘误交叉核验：../Rule_Reference/ERRATA_CROSSCHECK.md
- 参考执行器（仅测试 Oracle）：../Testing/daggerheart_reference_engine.py
- Roll Adapter：./roll_runtime.py
- Roll Adapter 自动化测试：../../../tests/test_daggerheart_roll_runtime.py


角色卡静态数据与动态资源边界见 [CHARACTER_BINDING_AND_RESOURCE_OWNERSHIP.md](./CHARACTER_BINDING_AND_RESOURCE_OWNERSHIP.md)。当前活动对话中的最新 Runtime state 是实时资源权威；Campaign 文件是存档检查点。角色卡只提供静态构建数据，不持有第二份实时余额。
