# Daggerheart｜角色卡数据与资源所有权

> 本文件定义角色静态数据、当前对话 Runtime 状态与跨会话存档的边界。
> 不使用 Host / Bridge / Actions 生命周期接口。

## 运行摘编

每个持有资源的角色通过稳定 Runtime 身份绑定到权威卡。区分静态机械字段、活动资源、共享 GM 资源与历史快照。支付和增量由真实角色、事件和来源拥有，权限或版本不符暂停相关变更。

## 1. 静态角色卡

- 每名 PC / PC 级 L3 NPC 都有明确的 canonical character sheet。
- 角色身份、六项属性、经历、种族/社群特性、职业/子职业、领域卡、装备、物品与资源上限，以正式人物卡和当前规则版本为准。
- 角色卡保存构建数据与资源上限，不保存当前 Hope、Stress、HP 标记、Armor Slot 标记或 GM Fear 余额。
- 任何静态构建变化都应先更新正式人物卡，并在后续 Preflight 中核对；不在普通行动中隐式修改角色卡。

## 2. 动态资源的实时权威

当前活动对话中的单一 **Quick Resource State** 是动态资源的活动权威，覆盖普通快速检定及其资源增量：

- Hope / Stress：对应角色的当前活动字段。
- HP / Armor Slots：对应伤害目标的当前活动字段。
- GM Fear：当前活动字段。

Python Runtime 仅在已选定的例外事务期间接管该事务所需字段；它的 `state` / `runtime_snapshot` 是例外执行器状态，不是与 Quick Resource State 并列的第二份活动账本。进入例外前必须确认实例与当前活动记录一致；若不一致，按战役 Roll Integration 的恢复条件安全刷新。成功返回后核验并将实际变化字段并回同一 Quick Resource State。不得从旧人物卡、过期 Session State、旧 Runtime 缓存或聊天历史中的旧数值覆盖当前活动值。

## 3. 跨会话存档

- Campaign 的 `Runtime/state/campaign.json` 保存最近一次正式存档检查点。
- 检查点是跨会话恢复材料；活动对话内可能存在尚未存档的更新状态。
- Session 结束、用户明确要求保存、对话交接/切换，或重大状态变化需要长期保留时，更新检查点及相关 Session State / Log。
- 不在每次普通骰子检定后提交 GitHub，不将 GitHub API、commit 或 receipt 作为 Runtime 成功条件。
- 当前对话继续时以 Quick Resource State 为准；新对话从最近有效检查点及其后可证明、尚未持久化的增量恢复。缺少可靠事件证据时保留 UNKNOWN / PENDING，不猜测余额。

## 4. 非 Runtime 状态

领域卡指示物、装备与消耗品数量、位置、NPC 独立状态、Countdown、时间、关系、场景事实等，按 Campaign / Session 文件中各自明确的来源维护。若某个资源没有由当前 Runtime 管理，不得假称它已自动同步。

## 5. 规则与身份安全

- 不存在 `bind_campaign`、`close_campaign`、`read_status` 等必须调用的 Runtime 生命周期操作；不得把它们写入 Preflight 或游戏流程。
- 新 Campaign 的初始状态由 GM 根据已核验人物卡和中文版 1.3 规则建立；不继承其他 Campaign 的动态资源。
- 若角色身份、静态数值或当前状态存在冲突，暂停受影响的机制裁定，定向核对来源；不得通过重置、重绑或覆盖活动存档绕过冲突。
- Runtime 返回的 `host_events` 是代码数据结构，不代表外部 Ledger 已应用；本项目不依赖外部 Resource Ledger。
