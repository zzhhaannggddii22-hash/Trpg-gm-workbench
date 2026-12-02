# Daggerheart Runtime｜轻量性能优化约定

> 目标：降低单次检定等待，不以牺牲规则正确性、玩家选择或状态安全换速度。
> 状态：本文中的 GitHub Actions 优化记录属于历史链路资料；用户已指定本地 Python 权威 Runtime 为正常执行目标，Actions 不得作为常规执行路径或静默回退。
> 适用：历史 Actions Bridge 性能记录与本地 Python Runtime 迁移约束。

## 1. 延迟来源与实测基线

> 当前执行状态以 CHAT_RUNTIME_CALL_PROTOCOL.md §10 和 GM_Training/15_PYTHON_RUNTIME_BOOTSTRAP_PROTOCOL.md 为准。此前 12/15/20 秒及 14 秒数据仅描述旧 Actions 链路；Python 模拟微基准不是权威 Runtime 端到端成绩。

主要延迟来自每次状态变更都要启动 GitHub Actions、准备代码运行环境、执行 Python 并提交持久化状态；骰子计算本身不是主要瓶颈。

2026-12-02 最近三次实际 Actions 执行，从 run started 到 completed 分别约为 12 秒、15 秒、20 秒。它们不是用户端完整等待时间：聊天宿主额外串行查询 run、jobs、日志和多个状态文件，会继续放大等待。当前传输层仍有 GitHub Actions 的冷启动下限，不能承诺瞬间完成。

实时游戏请求不运行单元测试、回归测试、全仓库扫描或绑定测试；这些是工程维护任务，不是每次投掷的安全检查。

## 2. 快速检定

对已经明确承诺、赌注已说明、所有机械输入已确定且**没有预付 Hope 成本**的行动，使用 `quick_roll`：

- 在一个 Bridge 请求内完成 Draft → Roll → Commit。
- 不额外提交一个仅用于等待确认的 Draft。
- 适用于无 Experience、无 Help 支付的普通 Action / Attack / Spellcast / Reaction；Reaction 仍必须由规则或 Feature 明确要求。
- 若使用 Experience 或 Help，必须回到 `prepare_roll` → 展示 Hope 成本 → 玩家确认 → `confirm_roll`。
- 快速路径不自动决定 GM 后果、Armor Slot、目标选择或其他需要玩家决定的事项。

预期收益：普通无预付成本的单次检定从两个 Bridge 操作降为一个。该收益是减少一次远程往返，不是对实际秒数作未经测量的承诺。

## 3. Bridge 热路径

- 使用上一次成功响应返回的 `revision` 与 `character_status`；不要在同一对话中每次操作后额外调用 `read_status`。
- 只在新会话恢复、提交结果不确定、revision 冲突或状态异常时调用 `read_status`。
- 每次只提交一个状态变更请求。保留现有串行执行、`request_id` 幂等重试与 `expected_revision` 冲突保护。
- 不重复提交相同的状态快照，不在普通叙事或 GM Move 后进行无必要的完整回读。

## 4. 将验证从热路径移出

私有 Bridge 的绑定数据解析测试不需要在每次玩家操作时执行。已从实时请求 Workflow 移除该测试步骤，并独立放入 `.github/workflows/daggerheart-bridge-validation.yml`：

- Bridge 脚本或验证 Workflow 改动时执行；
- 可手动触发；
- 实际游戏请求不再重复运行同一套自检。

公共 Runtime 的单元测试仍由 Workbench 的回归 Workflow 在代码推送时执行。

## 5. 每次游戏请求的必要检查与明确移除项

### 必须保留（直接保护游戏状态与规则正确性）
- `request_id` 幂等与请求指纹：防止重复投掷、重复扣费和同 ID 不同载荷。
- `expected_revision`：防止旧状态覆盖新状态；同一战役写入继续串行。
- Campaign 已绑定、角色 / 目标身份、必要输入和资源边界校验。
- 绑定人物卡提供 Trait、Experience、武器、熟练值等机械数据；不信任调用方重复传入的伪造数值。
- Runtime 规则结算、成功后的伤害阶段、玩家必须作出的真实选择。
- 成功后原子保存 Runtime State 与 receipt；只有持久化成功才向玩家报告成功。

这些不是“额外检查”，而是防止骰子结果与人物状态分离的最低安全条件。

### 已从实时热路径移除 / 不得重复执行
- 第二次 `actions/checkout`：已改为一次 `git ls-remote` 获取 Workbench main SHA，再下载同一 SHA 下的两个权威 Runtime Python 文件；receipt 记录该 source SHA，确保可追溯。
- `actions/setup-python`：固定使用 `ubuntu-24.04` 预装的 Python 3.12，避免每次重复安装 / 配置。
- 每次操作后的 `read_status`、额外读取 `campaign.json`：成功 receipt 已含最新 `character_status`，直接使用。
- 成功请求的 jobs / logs 检查：只核对 request_id、Runtime 成功标记和 revision；仅失败、回执不匹配或结果不明时定向调查。
- 日常操作中的 healthcheck、自动化测试、绑定审计、全仓库检查：全部移出实时游戏路径。

### 当前工作流执行步骤
1. Checkout 私有 Bridge（一次）。
2. 读取 Workbench main 的单一 commit SHA，并下载 `chat_runtime_cli.py` 与 `roll_runtime.py`（同一 SHA）。
3. 用 Runner 预装 Python 3.12 执行 Bridge + Runtime。
4. 在一个 Git commit 中保存 receipt 与成功后的 campaign state / archive。
5. 优先直接 push；只有发生 main 并发更新时才 fetch / rebase / retry。

此改动减少一次完整 checkout 和一次 Python setup；它不能移除 GitHub Actions 启动、Runtime 源下载、状态提交这些必要传输。优化后的实际耗时尚未测量，不提前宣称已经达到某个秒数。

## 5. 安全边界与后续

- 快速路径只合并没有玩家决策边界的机械步骤；需要付费确认或玩家选择时必须停下来。
- 不跳过规则来源、目标合法性、伤害与资源校验。
- 不使用跨请求内存缓存作为权威状态；私有 Bridge Runtime State 仍是唯一实时权威源。
- 不并行提交写请求，不缩短幂等窗口，不省略持久化。
- 当前每个状态变更仍需要 GitHub Actions 与 Git 提交，传输延迟仍然存在。若未来接入原生低延迟工具传输，只替换传输层，保留 Runtime、状态格式、revision 与幂等契约。
- 在没有性能剖析证据前，不对 `deepcopy`、骰子生成或 JSON 序列化做微优化；它们不是当前已证实的主要瓶颈。

## 相关文档

- [CHAT_RUNTIME_CALL_PROTOCOL.md](./CHAT_RUNTIME_CALL_PROTOCOL.md)
- [HOST_INTEGRATION.md](./HOST_INTEGRATION.md)
- [ROLL_RUNTIME_SPEC.md](./ROLL_RUNTIME_SPEC.md)


## 6. Local Python Runtime host path (current target)

The local Python Runtime supersedes GitHub Actions as the normal rule-execution path. The ChatGPT host explicitly coordinates GitHub reads, Python execution and GitHub writes; the tools remain separate environments.

- Load and verify both canonical Python modules once per kernel; reuse imports for later rolls.
- For each mutation, read the latest private campaign state and Git main head, execute the canonical Runtime locally, then atomically commit campaign state + receipt using Git Data APIs and expected-head compare-and-swap.
- Serialize mutations per Campaign. The Runtime `expected_revision` protects domain state; the Git ref lease protects repository state. Both are mandatory.
- Do not poll Actions, start workflows, or perform extra read_status calls on the normal local path.
- Narrative preparation independent of the unresolved result may run while Python/commit work is pending. No outcome-dependent narration may be committed or shown early.
- A CAS conflict or unknown commit result requires a fresh receipt/state read. Never overwrite a newer state or blindly reroll.

### Local execution microbenchmark (2026-12-02)

A 1,000-iteration synthetic `quick_roll` benchmark ran the actual loaded `chat_runtime_cli.process_request` and Daggerheart Runtime in the current Python kernel with `test_mode=true` and fixed test dice:

- Mean: 0.2715 ms
- Median: 0.2456 ms
- P95: 0.4041 ms
- Maximum: 2.0184 ms

This measures only in-kernel Runtime execution over a synthetic state. It excludes model intent recognition, GitHub state reads, source transfer, transaction commit, response transfer and DIL rendering. It is not an end-to-end campaign latency result and does not satisfy the executor activation gate.

The complete host and concurrency contract is defined in [LOCAL_PYTHON_HOST_ORCHESTRATION_PROTOCOL.md](./LOCAL_PYTHON_HOST_ORCHESTRATION_PROTOCOL.md).


## 7. Canonical dice-result card template

All Daggerheart runtime result payloads must be rendered using `Systems/Daggerheart/Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md` v1.0. This applies to synthetic tests, integration verification, resumed conversations and actual play. The renderer consumes only the committed player-safe payload and never calculates mechanics.
