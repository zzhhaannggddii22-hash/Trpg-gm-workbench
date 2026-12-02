# Daggerheart Runtime｜实时行动快速路径

> 目标：把普通行动的等待压到最低，同时保留规则正确性、玩家选择与状态持久化。
> 适用：Core Set / 中文版 1.3；Hope & Fear 扩展默认关闭。
> 原则：初始化一次、规则按需查、每次行动只执行必要事务。

## 1. 三种工作阶段必须分离

### A. Bootstrap（仅新对话 / Python 内核重置 / 源码更新）

- 确认当前 Campaign、规则版本、扩展范围和角色绑定。
- 按 Bootstrap Protocol 装载 Runtime 模块；在本内核生命周期内复用。
- 源码 Git Blob SHA / 文件长度核验只在首次装载或源码变更时执行一次。
- 读取本地快速规则索引和当前 Session 必要状态。
- 不运行全套回归、全仓库扫描或无关健康检查。

### B. Session Resume（新对话恢复时一次）

- 读取当前 Campaign Runtime 状态、当前 Session State 和必要的 GM Prep。
- 对照角色身份、绑定与资源上限；只有发现版本变化或不一致时才升级完整人物卡复审。
- 恢复后不重复介绍已发生事实；不重开场景、不重掷、不重结算。
- 不将游戏恢复升级成工程验收。

### C. Live Action（每个玩家行动）

1. 识别玩家真实意图：询问、意图、明确承诺行动必须区分。
2. 从 `Rule_Reference/ACTION_QUICK_INDEX.md` 快速定位常见规则；特殊能力或例外才展开一个对应 Rule ID / 卡面。
3. 确认是否真的需要检定；无风险或结果确定的行动直接叙事。
4. 一次确定 Trait、Difficulty、目标、Experience、Help、修正、Range 与风险；不要先掷再补参数。
5. 无预付 Hope 成本且玩家已明确行动时，调用一次 `quick_roll`。
6. 只有规则要求时进入 Damage / Apply Damage 后续阶段；必须保留玩家的 Armor Slot 等选择。
7. 事务提交并核对 receipt 后，按系统骰子结果模板呈现，继续叙事。

## 2. 单次行动的最小 Host 往返

**读取阶段：**
- 读取 Workbench `main` HEAD。
- 使用该 HEAD 读取当前 Campaign `campaign.json`。
- 两项操作放在同一个 Host 工具调用中；Campaign 文件必须固定到刚读取的 commit SHA，避免 HEAD 与状态文件来自不同版本。
- 不读取整套规则、静态人物卡、Session Log 或 NPC 档案，除非本次行动确实依赖其中尚未缓存的字段。

**Python 阶段：**
- 在当前已加载的 Python 内核中调用一次 `chat_runtime_cli.process_request(request)`。
- 使用本次读取的最新动态状态；不使用聊天历史中的旧资源值。
- 生产请求不注入骰面、不设置 `test_mode`。
- 同一 Campaign 的状态变更严格串行。

**持久化阶段：**
- 只对本次操作涉及的 Runtime 状态和 receipt 做原子提交。
- 用一次 Git Tree 创建同时写入 `campaign.json` 与 `last_response.json`；Tree entry 直接使用 `content`，避免为两个文件额外调用两次 `create_blob`。
- 再创建一个以读取时 HEAD 为唯一 parent 的 commit，并以 fast-forward-only 更新 `main`（`force=false`）。
- 最后只读取一次 `last_response.json`，核对 request_id、Runtime 成功标记、exit_code 和 revision。
- 成功 receipt 已包含 player-safe card 与 character_status；成功后不再重复读取 campaign.json、read_status、jobs 或 logs。

以上 GitHub 步骤由一次 Host 编排调用串行执行；不要把每个 Git Data API 子步骤拆成多轮模型工具调用。

## 3. 必须保留的安全条件

- `request_id` 与请求指纹：每个逻辑请求只计算一次，用于幂等去重；重试沿用同一 request_id 和完全相同的 payload。
- `expected_revision`：防止使用旧的 Runtime 状态。
- Git commit parent：防止覆盖读取状态之后出现的 main 更新。
- 单一原子 commit：Campaign State 与 receipt 必须一起成功或一起失败。
- 玩家投影只读取提交后的 `player_card` / `character_status`；GM payload、host_events、内部快照和 ID 不进入玩家界面。
- 结果不明、提交失败或 revision 冲突时暂停，不重新掷骰；只做定向恢复。

## 4. SHA 与版本核验边界

三种东西不要混淆：

1. **源码 Git Blob SHA**：证明加载的是哪份代码。仅 Bootstrap / 源码更新时核验，不在每次行动重新核验。
2. **Git commit SHA**：标识一次仓库版本；每次提交需要以本轮读取的 commit 为 parent，这是并发写保护，不是重复计算源码哈希。
3. **请求指纹 SHA-256**：每笔状态变更只计算一次，防止相同 request_id 被不同请求内容复用。它不能代替 revision 或 Git parent 检查。

不要为了“保险”在一次行动里反复计算或展示这些值；玩家不需要看到任何 SHA。

## 5. 不得进入实时行动路径的工作

- 全仓库 / 全规则书扫描；
- 回归测试、单元测试、Actions、healthcheck；
- 重读 Runtime 源码、重复导入 Python 模块；
- 重读角色卡、NPC 设计档或与本行动无关的 GM Prep；
- 成功提交后的第二次状态回读；
- 为普通 GM Move 建立额外 Fear Ledger；
- 重建历史流水、重复计算已由 Runtime 返回的骰子和资源差分。

## 6. 性能目标与诚实报告

Runtime 本身的骰子计算不是主要延迟来源；真实等待主要由模型路由、GitHub 网络往返和多轮工具编排构成。优化重点是减少不必要的文件读取、工具轮次与 Git API 子调用。

不承诺未经端到端测量的固定秒数。若某次行动仍明显缓慢，应记录实际耗时阶段（规则检索 / 状态读取 / Python / Git 提交 / 回执 / 渲染），只优化实测瓶颈，不做无证据的骰子算法微优化。

## 相关文件

- `Rule_Reference/ACTION_QUICK_INDEX.md`
- `Runtime/LOCAL_PYTHON_HOST_ORCHESTRATION_PROTOCOL.md`
- `Runtime/CHAT_RUNTIME_CALL_PROTOCOL.md`
- `Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md`
