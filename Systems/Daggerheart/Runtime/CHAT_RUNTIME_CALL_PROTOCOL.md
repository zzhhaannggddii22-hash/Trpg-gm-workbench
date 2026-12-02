# Daggerheart Chat Runtime 调用协议

> 玩家界面：当前 ChatGPT 对话。GitHub Actions 只是私有执行桥，不是第二个游戏客户端。
> 权威实现：`Systems/Daggerheart/Runtime/chat_runtime_cli.py` 与 `roll_runtime.py`。
> 私有状态：`personal-context-archive/TRPG/Daggerheart_Runtime_Bridge/state/campaign.json`。
> 本协议规定 GM 如何稳定调用，不改变 Daggerheart 规则。

## 1. 运行前提

新战役 / 新对话首次进入行动前：
1. 确认 Campaign Binding、Core Set / 扩展范围、中文术语版本和角色卡来源。
2. 读取私人 Bridge 的 `state/campaign.json`，确认 `bound`、`revision` 和当前战役身份。
3. 绑定角色、GM Fear、敌人 HP / Threshold、PC HP / Armor Slots。初次绑定由首个状态变更请求提交 `state`。
4. 绑定成功后，`campaign.json` 是本 Bridge 所管理字段的当前权威快照；不得另从聊天旧记录重建 Hope / Fear / HP / Armor。
5. 当前对话中缓存最新 revision 与待处理 roll / damage / attack IDs；普通行动不反复读取全仓。

如果绑定缺失、revision 冲突、角色或目标身份不清、状态损坏，阻断依赖该状态的机制行动，先恢复或核对。不得用默认角色、旧聊天数值或推测补齐。

## 2. 每次请求的固定协议

每次状态变更请求必须包含：
- `schema = daggerheart-chat-runtime-request`
- `schema_version = 1`
- 新的唯一 `request_id`
- `expected_revision`：本轮已确认的最新 revision
- `operation` 与操作参数 `input`

只有首次绑定请求携带完整 `state`。绑定后，**请求不得再携带 state**，由 Bridge 自动恢复保存状态和 Runtime snapshot。

提交后：
1. 等待对应 GitHub Actions run 完成。
2. 读取其结果和私人 `campaign.json`。
3. 成功时确认 revision 恰好递增 1，且最后处理的 request_id 与本次一致。
4. 只向玩家呈现 `player_card` 的允许字段；不呈现 host_events、内部快照、ID 或 GM-only 数据。
5. 失败时停止推进，不自行猜测是否提交成功；先查 state 和 workflow 日志。
6. 同一请求重试必须复用原 request_id；不得生成新 ID 重掷。Bridge 保留最近 100 个成功请求的幂等记录。
7. `STATE_CONFLICT` 表示请求基于旧 revision。先读取最新状态，再判断原操作是否已提交；不可直接覆盖或盲目重发。

生产调用不得设置 `test_mode`，不得向 Runtime 注入骰面。测试模式仅用于自动化 / 合成战斗验收。

## 3. 自然语言与快捷入口路由

快捷入口只是路由别名；自然语言与快捷入口必须最终走相同操作序列。先判断玩家是在询问、表达意图，还是已明确承诺执行。不要因玩家询问“能不能”就自动掷骰。

| 玩家行动 | Runtime 流程 |
|---|---|
| 普通有风险行动 | `prepare_roll(flow=action)` → 玩家确认 → `confirm_roll` |
| 玩家攻击 | `prepare_roll(flow=attack, target_id=...)` → 确认 → `confirm_roll` → 成功才 `prepare_damage` → `roll_damage` → 处理目标防护选择 → `apply_damage` |
| 需要检定的施法 | `prepare_roll(flow=spellcast)` → 确认 → `confirm_roll`；只有规则 / 卡牌要求伤害时接 Damage 流程 |
| 反应检定 | `prepare_roll(flow=reaction)` → 确认 → `confirm_roll`；按 Reaction 规则处理，不产生普通 Hope / Fear 资源结算 |
| 敌人攻击 | `prepare_adversary_attack` → 如需支付 Fear 加 Experience，先展示成本 → `roll_adversary_attack` → 命中才 `prepare_adversary_damage` → `roll_damage` → 询问/处理 Armor Slot → `apply_damage` |
| 取消准备 | `cancel_roll`；不得留下已提交资源变化 |

规则裁定决定是否需要掷骰、Difficulty、Trait、武器伤害骰、敌人攻击修正、Evasion、伤害类型、目标防护和玩家选择。Runtime 负责执行已确认的机制，不负责替 GM 选取不在输入中的规则数据。

## 4. 关键事务边界

- **Prepare 不等于 Roll**：准备卡先呈现行动、属性、难度、成本和可见风险；玩家确认前不得掷骰。
- **Roll 不等于 Damage**：攻击失败不掷普通伤害；成功后沿用同一攻击结果，不重复攻击检定。
- **Damage 不等于 Apply**：伤害骰完成后，先按规则处理 Resistance / Immunity、Threshold、Armor Slot 选择，再应用。
- **Adversary 使用 d20**：不得套用 PC Duality Dice。Fear 仅在明确选择支付敌人 Experience 时扣除。
- **资源边界**：Hope / Fear 变化来自 Runtime 结果；Fear 是公开资源，但 GM 的选择与隐藏后果仍按权限处理。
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

## 6. 恢复与连续性

- 新对话恢复：读取一次权威 campaign state 和当前未完成的 Draft / Result / Damage 阶段。
- 当前对话继续：复用已核验状态与 revision；只在提交后更新 revision。
- 中断发生在提交前：查看 workflow 是否完成。未完成且无状态变化时，用同一 request_id 重试。
- 中断发生在提交后：读取保存状态与 processed_requests，恢复已有结果，不重掷。
- 已有结果等待玩家选择：继续该选择，不创建新 Roll。
- 角色卡、装备、卡牌、Countdown 或其他系统状态尚未纳入当前 Bridge 时，继续使用既有权威来源；不得将其伪装成已自动同步。

## 7. 当前能力边界

已端到端验证：玩家 Attack → Damage → Adversary HP；Adversary d20 Attack → Fear Experience 成本 → Incoming Damage → Armor Slot / PC HP；状态跨多次 Actions 恢复；Fear / HP / Armor 变化持久化。

仍未完成：原生 MCP / 低延迟工具调用、角色卡导入与双向同步、外部通用 Resource Ledger 自动应用与独立 read-back、全部卡牌 / 子职业专属效果、完整战斗叙事与 GM 后果自动衔接。

这份协议是 GM 的调用入口，不代表系统规则核验或实际战役 Preflight 可以省略。
