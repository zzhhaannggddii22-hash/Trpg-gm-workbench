# Daggerheart Runtime｜轻量性能优化约定

> 目标：降低单次检定等待，不以牺牲规则正确性、玩家选择或状态安全换速度。
> 适用：当前 ChatGPT → 私有 GitHub Actions Bridge → Python Runtime 链路。

## 1. 延迟来源

当前主要延迟来自每次状态变更都要启动 GitHub Actions、检出私有 Bridge 与权威 Runtime、执行 Python 并提交持久化状态。骰子计算本身不是主要瓶颈。

因此不先优化骰子算法，也不为了省毫秒删除输入校验、规则检查、revision 检查、幂等记录或状态提交。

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
