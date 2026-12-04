# GM Agent 目标架构提案与参考项目研究

> 日期：2026-12-04；状态：供高级 AI 独立设计评审的提案，不是正式 Runtime 规范或完成声明。
> 当前客户端：现有网页端保留为测试壳；手机端/PWA 暂停。
> 目标：单人长期战役、单 GM、跨规则系统；叙事体验优先，事实与状态有权威来源，性能/成本为一级约束。

## 0. 评审背景与任务

请把本文视为一份需要被挑战的目标架构提案。评审者必须先理解项目情况和现有工程边界，再给结论。

本项目不是普通聊天机器人、掷骰 Bot、多人房间平台或通用世界模拟器。目标是建设可靠、自然、低延迟、低成本的长期单人 TRPG GM Agent 后端。现有网页端已经可用，本轮重点是后端，不重新设计客户端。

必须参考：
1. 本项目：zzhhaannggddii22-hash/Trpg-gm-workbench，尤其 GM_Training/、SYSTEM_CONTEXT_PROTOCOL.md、Experiments/GM_NPC_Agent/。
2. DiceFrame：https://github.com/diceframe/diceframe
3. Longniang TRPG：https://github.com/bwxnQAQ/longniang-trpg

评审时逐项区分：本项目既有规范、参考项目源码/文档事实、外部知识、评审者推断。不得把参考项目目标默认当作本项目需求。

## 1. 当前工程基线

### 1.1 本项目的行为和事实权威

现有资料已包含 GM 运行入口、核心原则、工作流/Preflight、公正裁定、Runtime Control Protocol、人物模拟、叙事呈现、系统规则和 Campaign CANON。重点文件包括：

- GM_Training/SKILL.md
- GM_Training/00_GM_CAPABILITY_ARCHITECTURE.md
- GM_Training/01_CORE_GM_PRINCIPLES.md
- GM_Training/02_WORKFLOW_AND_PREFLIGHT.md
- GM_Training/06_IMPARTIALITY_AND_ADJUDICATION_DISCIPLINE.md
- GM_Training/07_RUNTIME_CONTROL_PROTOCOL.md
- GM_Training/CHARACTER_SIMULATION_SKILL.md
- GM_Training/NARRATIVE_PRESENTATION_SKILL.md
- SYSTEM_CONTEXT_PROTOCOL.md
- Systems/ 与 Campaigns/ 中对应系统规则和战役权威资料

后端不能重写这些 Skill，也不能另造一套与它们竞争的 GM 规则。常驻约束应在 Session 建立/恢复时形成有效运行上下文；场景上下文在场景变化或依赖失效时更新；专业方法按情境使用。不能每轮全量 Preflight，也不能为了省 Token 把人物、场景和沉浸感压成问答。

### 1.2 当前 Runtime 文档记录的状态

GitHub main 上 Experiments/GM_NPC_Agent/README.md 与 GM_BACKEND_ARCHITECTURE.md 记录：本地 Runtime v0.7 已实现：
- gm_sessions 与现有 conversation 关联；
- gm_events 来源/幂等事件记录；
- 乐观状态 revision 检查；
- Context Inspector（来源、章节、内容修订标记、字符数、历史窗口、摘要状态、事件数）；
- 六份通用 GM Workbench 来源的读取与分章节抽取；
- 有界近期历史、明确标为非 CANON 的确定性历史摘录；
- inspect_session、search_knowledge、propose_state_change 三个受控工具；
- 状态提案需玩家明确批准，按 base revision 拒绝过期审批；
- Responses API 与 Chat Completions 工具协议适配；
- 有界工具轮数、重复调用检测、结构化错误、达到上限后的无工具最终叙述；
- GM 叙述和玩家输入按来源记录；普通聊天路径仍直通；
- 文档记录 22 项自动化测试通过。

核验边界：以上是 GitHub 实验文档的实现状态声明，不等于本轮已审计本机全部源码，也不等于真实中转站工具调用或真实战役体验验收。评审者不得扩大结论。

### 1.3 不能越界

- 不改正式 GM Skill、系统规则、Campaign CANON、正式人物卡。
- 模型不能直接写正式战役文件、GitHub 或任意本地文件。
- Sandbox 未绑定系统/战役时，不检索其他 Campaign 秘密资料。
- 叙事、NPC说法、模型推测、检索候选不得自动升格为权威事实。
- 玩家角色的思想、感受和实质行动由玩家控制。
- 不为多人平台、后台常驻 Agent 群或微服务提前建设复杂度。

## 2. 参考项目研究

### 2.1 DiceFrame：完整自托管跑团引擎

已研究入口：
- docs/ARCHITECTURE_CN.md
- src/commands/round_processor.py
- src/llm/context_builder.py
- src/commands/check_planner.py
- src/commands/dice_resolver.py
- src/rulesets/contracts.py
- src/engine/game_instance.py
- src/engine/world_state.py
- src/memory/delta.py
- src/lorebook/retrieval.py

值得借鉴：
1. GameInstance 聚合一局运行状态，减少多个模块各自维护冲突的当前状态。
2. RoundProcessor 管理回合生命周期、并发保护、取消、失败分类、恢复和回滚；未处理、失败、完成是不同结果。
3. Context Builder 使用分区预算、优先级收缩、状态压缩、近期历史、摘要、记忆、世界书和权威世界状态；还记录命中但未注入 Prompt 的诊断信息。
4. WorldState 有单一写入口，结构化操作校验后原子提交，纯状态计算与 IO/锁/调度分开；带 revision、逻辑时钟和事件容器。
5. Ruleset Runtime / Capabilities 显式声明系统能力，未声明不启用。
6. Check Planner 提出结构化检定意图，服务端校验后由 Dice Resolver 使用服务端 RNG 和规则实现结算。
7. Memory provenance 区分 authoritative world 与 soft memory、来源类型/ID、world revision 和可见性；权威记忆由确定性投影写入，未知类型降级为 soft。
8. Lore Retrieval 负责按权限检索，不拥有规则或世界状态权威。
9. 存档迁移有 schema 版本和 fail-closed 边界。

不应照搬：
- DiceFrame 是功能丰富的多人平台引擎，包含多人行动 barrier、AI 托管 PC、D&D 战斗、经济、图片、语音、Bot、访问控制、插件等本项目不需要的功能。
- 不搬整套 GameInstance、WorldState schema、事件模型和迁移链，避免产生第二套世界状态权威和过早复杂化。
- 多人行动队列、战斗/经济状态机不适用于每个 TRPG 系统或自然对话。
- WorldState 的唯一写入口、原子操作、revision、逻辑时钟值得借鉴；实体/关系/进程完整模型应按真实需求渐进引入。

### 2.2 Longniang TRPG：工具驱动的剧本结算系统

已研究入口：
- server/game/tools.ts
- server/game/world.ts
- server/game/snapshot.ts
- server/game/scenario.ts
- server/game/rules.ts
- server/ai/types.ts
- server/game/prompts.ts

值得借鉴：
1. 语义工具表达游戏动作，如 roll_check、give_clue、move_character、update_npc、trigger_event，而不是万能写接口。
2. ResolutionContext 构造时复制 World、Character 和线索持有关系；工具只修改本轮副本，累积 trace、骰点、私密消息和变化，成功后统一持久化。
3. 纯规则计算与数据库分离，RNG 可注入，适合固定骰值测试。
4. 谁知道什么、谁在场、谁能看到/听到某事有明确边界；私密消息与公共叙事分离。
5. 快照保存结算前后状态、时间、日志、线索与知情记录；撤回受到最近结算和状态一致性限制。
6. 独立工具可批量处理，依赖上一步结果的工具必须串行。
7. 工具输入/输出/错误 trace 便于追查模型行为。

不应照搬：
- Scenario 是特定剧本格式，工具和 Prompt 深度绑定线索、时间线、地图、2d6/5E、多人地点受众等机制。
- 每角色行动一次的结算颗粒度不等于本项目的 GM turn；本项目必须支持闲谈、观察、探索、非检定互动和长期叙事。
- 不复制宠物、地下城、特定战斗、线索卡、多地点广播等具体工具；提取语义工具、受控副本、原子提交、受众过滤原则。
- 其固定长度、第三人称、剧本唯一事实来源等产品选择不能替代本项目既有 Skill。

### 2.3 模块对照

| 能力 | DiceFrame | Longniang | 本项目文档状态 | 建议 |
|---|---|---|---|---|
| Session | GameInstance | 房间/剧本世界 | gm_sessions 关联 conversation | 保留轻量 Session 聚合 |
| Turn 编排 | RoundProcessor | 工具结算循环 | 有界工具循环 | 补生命周期、取消/恢复、幂等 |
| Context | 分区预算与多来源组合 | 分层 Prompt | Inspector、近期历史、历史摘录 | 建 Context Plan、Token budget |
| 权威状态 | WorldState | World 副本 | revision、状态提案审批 | 渐进发展，不复制 CANON |
| 规则系统 | Runtime/Capabilities | 纯规则函数 | 未见完整 Adapter 文档 | 设计最小插件契约 |
| 工具 | Planner + 规则工具 | 语义工具 | 3 个基础工具 | 扩展权限/风险分级注册表 |
| 记忆 | provenance + SQLite | 历史/快照/剧情笔记 | 事件与摘录 | 事件、摘要、私人记忆分层 |
| 检索 | Lorebook + optional embeddings | 剧本资料 | 通用资料关键词检索 | 多来源索引、权限过滤、溯源 |
| NPC | 人物档案/叙事 profile | knows/wants/attitude | 现有 Character Simulation Skill | 先由 GM 模拟，L3 按需独立 |
| 回滚 | Round recovery | Snapshot/undo | proposal revision、事件幂等 | 完善 turn transaction |
| 可观测性 | usage/日志/诊断 | tool trace | Context Inspector、事件 | 加 TTFT、P95、成本、调用链 |
| 多人平台 | 丰富 | 丰富 | 非目标 | 明确排除 |

## 3. 我们自己的设计：Narrative-first, State-grounded GM Runtime

### 3.1 原则

1. 玩家看到自然、具体、连贯的场景与人物回应；后台状态有据、可追溯、可恢复。
2. 一套权威：GM Skill 定义主持行为，规则定义机制，Campaign CANON 定义战役事实，Session Runtime 只拥有本局实际运行状态。
3. 模型负责理解、判断、表达和提出语义操作；程序负责权限、验证、确定性结算和持久化。
4. 普通互动优先一次模型调用；Agent 化不是每轮多跑模型的理由。
5. 按风险路由；普通闲谈快速处理，高影响规则/事实/状态才增加核验。
6. NPC 是人物，不是工具接口；其目标、知识、注意力、关系、表达习惯受现有 Skill 与人物资料约束。
7. 软记忆不升级为事实；摘要、推断、NPC 说法、检索候选和待确认提案保持各自证据类型。
8. 渐进复杂化；先可靠单 GM Session，再根据真实证据引入独立 NPC Agent、语义检索或复杂世界模型。

### 3.2 逻辑架构

```text
现有 Web Client（保留）
  -> API / Protocol Gateway
       - OpenAI-compatible / Responses / Chat Completions / SSE
       - conversation ↔ GM Session
  -> GM Session Runtime
       - lifecycle / binding / revision / idempotency / cancellation
       - risk router: green / yellow / red
  -> Context Planner                 Tool & Capability Registry
       - Session invariants             - schema/version/scope
       - Active scene context           - read/propose/commit
       - Current system/campaign        - permissions/risk/idempotency
       - Relevant NPC profiles          - deterministic validation
       - Recent turns & anchors
       - Retrieved sources & memory
       - Token budget/cache plan
              \                       /
               -> GM Orchestrator <-
                    - one-call narrative path
                    - bounded tool loop
                    - optional NPC invocation
                    - final narrative
               /          |            \
        Model Gateway  Ruleset Adapter  Knowledge Retriever
        - provider     - explicit bind  - scoped search
        - timeout      - capabilities   - provenance
        - usage/cache  - pure resolver  - lexical first
                       - server RNG
                    |
              Turn Transaction
              - staged draft/ops
              - schema + permission validation
              - atomic event/projection commit
              - rollback/recovery
                    |
             Event / State Store
             - append-only events
             - current projection
             - checkpoints/revision
                    |
              Memory Service
              - event-derived facts
              - soft memory candidates
              - summaries / recall
                    |
             Trace / Metrics / Inspector
```

### 3.3 模块职责和权威边界

| 模块 | 负责 | 不负责 |
|---|---|---|
| API Gateway | 协议适配、流式、请求幂等 | GM 规则 |
| Session Runtime | Session 生命周期、绑定、revision、并发控制 | Campaign CANON |
| Risk Router | 决定核验深度 | 改变 GM 原则 |
| Context Planner | 来源选择、Context Plan、预算、缓存 | 状态写入 |
| Knowledge Retriever | 授权范围内检索并返回来源位置/可见性 | 宣告检索内容为真 |
| GM Orchestrator | 主持回合、工具循环、可选 NPC 调用 | 任意直接持久化 |
| Tool Registry | schema、能力、范围、风险、权限 | 自动授予写权限 |
| Tool Executor | 执行已验证语义操作 | 任意 SQL/文件系统 |
| Ruleset Adapter | 系统绑定、检定/资源/战斗纯函数 | Campaign CANON |
| Turn Transaction | 暂存、校验、原子提交/回滚 | 跨外部模型 API 的虚假 ACID |
| Event Store | 实际发生事件、来源、影响范围 | 软记忆 |
| State Projection | 当前运行状态视图 | 覆盖规范源 |
| Memory Service | 摘要、回忆、NPC 私人记忆候选 | 权威事实裁定 |
| Model Gateway | Provider、超时、重试、usage/cache | 业务决策 |
| Observability | trace、Token、成本、延迟、错误 | 改变游戏语义 |

### 3.4 状态类别：不要把一切叫 Memory/World State

| 类别 | 示例 | 权威 | 写入方式 |
|---|---|---|---|
| 规范源 | GM Skill、规则、模组、Campaign CANON | 外部权威 | Runtime 只读 |
| Session 确认事件 | 玩家行动、已结算检定、已发生变化 | 本局历史权威 | 事务提交追加 |
| Session 投影 | 当前场景、时间、在场者、资源、NPC 可观察状态 | 本局当前权威 | 从事件/受控操作投影 |
| 提案 | 关系、状态、物品变化建议 | 未确认 | 审批/规则结算后提交 |
| 软记忆 | 摘要、人物印象、未解决事务 | 辅助认知 | 来源可追踪，可修正 |
| 检索片段 | 规则/模组/NPC 资料节选 | 来源内容 | 只读返回 |
| 推断 | NPC 怀疑、GM 对意图的解释 | 非事实 | 显式标注 |
| UNKNOWN/争议 | 缺资料、来源冲突 | 未知 | 不补成确定事实 |

事件账本保存实际历史；状态投影服务当前读取；摘要压缩叙事历史；NPC 私人记忆只保存其可知且有持续意义的经历。不要强迫每个事件都写成永久记忆。

### 3.5 Context Planner：四层上下文

A. **Session Invariants**：GM 核心原则、规则/事实/权限边界、玩家能动性、连续性和自然叙事约束。Session 初始化/恢复时建立，来源版本变化时刷新，不每轮重读文件。

B. **Active Scene Context**：地点、时间、环境、体验重心、在场人物与关系、正在发生的事务、可感知细节。场景进入、重要事件或依赖失效时更新。

C. **Turn Context**：最新玩家行动、必要近期对话、相关事件、知识过滤后的事实、本轮工具/检定结果、状态变化。只传增量和相关字段。

D. **Retrieved Context**：按需检索规则原文、模组、NPC、地点、组织和记忆；每段带 source ID、位置/版本、可见性、证据类型。

预算应动态按优先级，而非永久固定比例：
1. 常驻硬约束和玩家最新行动不可静默裁掉。
2. 当前场景与必要状态锚点高优先级。
3. 直接相关规则原文/NPC资料高于无关历史。
4. 近期历史高于较早叙事；关键事件锚点不能被摘要抹掉。
5. 软记忆、一般背景、低相关片段优先收缩。
6. 记录压缩/裁剪内容和原因；关键事实/规则来源若缺失，应明确报缺而不是假装完整。

Context Plan 元数据至少包含 section 来源、revision/hash、估算 token、优先级、缓存状态、截断/省略情况。Inspector 同时显示加载了什么、没加载什么及原因。

### 3.6 GM Orchestrator：三种执行模式

**普通互动（默认）**：一次 GM 调用完成理解、人物模拟、场景响应和叙事；无工具即返回。适用于闲谈、日常、简单观察、无实质状态变化探索。

**受控工具回合**：GM 需要检定、查询、状态变化或记录时调用语义工具；服务端验证 schema、权限、Session scope；互不依赖操作可批量，依赖操作串行；工具结果回填模型，有限轮次后完成叙事。工具日志不暴露给玩家。

**NPC 独立模拟（可选）**：仅对 Campaign 登记为 L3 且当前相关的 NPC 考虑。GM 构造最小权限过滤输入；NPC 返回可观察言行/行动提案，不直接写共享状态；GM 负责采纳、世界后果和叙事整合。互不依赖反应可并发；互相影响的对话必须串行。L1/L2/临时 NPC 由 GM 直接模拟。

### 3.7 语义工具与能力注册

不要提供 update_anything、任意 SQL、任意 JSON patch 或任意文件写入。候选工具组：
- Session read：inspect_session、inspect_scene、get_recent_events。
- Knowledge read：search_knowledge、read_source_excerpt、recall_memory。
- Rules：request_check、resolve_check（服务端骰子/规则结算）、查询可用能力。
- World/scene：propose_scene_change、propose_npc_action、advance_time、record_observable_event。
- State proposal：propose_state_change、propose_relationship_change、propose_inventory_change。
- Memory：propose_memory、update_summary（受服务端策略控制）。
- Continuity：create_checkpoint、inspect_continuity_anchor。

工具元数据：name/schema version、input/output schema、scope（session/campaign/system）、permission（read/propose/commit）、risk class、idempotency、side effects、required capability、provenance、max output、timeout。模型提出语义操作，服务端重新验证角色、来源、权限、版本、范围和前置条件。

### 3.8 Ruleset Adapter：最小跨系统契约

借鉴 DiceFrame 显式 Runtime/Capabilities，但保持精简。每个 Adapter 声明 system_id、rules_version、adapter_version，以及 check、resource/condition、combat、character projection、advancement/rest 等能力。

最小接口：
- validate_intent：验证模型提出的规则/检定意图；
- resolve_check：服务端 RNG + 纯规则函数；
- resolve_effect：确定性效果结算；
- project_character_state：生成只读模型/玩家视图；
- migrate_session_state：仅允许显式、可验证迁移。

未绑定系统时 Adapter 不工作；绑定不完整时报告缺失，不允许模型凭通用知识补规则。规则函数纯化、RNG 可注入、固定输入可测试。Adapter 不拥有 Campaign CANON。

### 3.9 NPC Runtime：先不建 Agent 群

现阶段不建议立即建设独立 NPC Agent 群。现有 Character Simulation Skill 是行为权威；独立 Agent 会增加延迟、Token、上下文同步成本。先维护结构化 NPC 上下文：身份/目标/动机/能力、知识及来源/获取事件、关系、注意力、表达习惯、位置/可观察状态、私人记忆/承诺、L1/L2/L3 层级与激活原因。

L3 激活：在场互动、目标/关系受影响、重要事件相关或其自身事务到达需要呈现的时点。离场后只保留连续性锚点，不逐轮后台推演。若综合测试证明 GM 内部模拟无法稳定保持 L3 独立性，再引入 NPC Worker；返回“可观察行为 + 行动提案 + 私有状态提案”，不成为第二个世界权威。

### 3.10 Memory & Continuity

先用 SQLite，不先上向量数据库。
- Event Ledger：已确认事件、玩家输入、检定、工具结果、审批动作；追加式、幂等。
- Session Projection：当前场景、时间、在场者、位置、资源、物品、NPC 可观察状态。
- Continuity Anchors：场景/Session 结束时快照，支持恢复，不替代事件历史。
- Narrative Summary：历史叙事压缩，明确不是新事实。
- NPC Private Memory：只记录 NPC 实际获知/经历/合理推断，并区分事实、误解、怀疑。
- GM Soft Memory：重要偏好、未解决事务和过去场景要点，来源可追踪、可修正。

记忆写入由重要事件触发，不逐轮机械摘要。权威事件可确定性投影；模型生成记忆只能作为候选，校验后按 soft memory 保存。摘要不能覆盖事件账本。

### 3.11 Turn Transaction 与恢复

吸收 Longniang 工作副本和 DiceFrame 恢复边界：
1. 读取 Session revision、状态投影和资料版本。
2. 建立轻量 detached draft / operation buffer，不复制整个资料库。
3. 工具只修改 draft，产生结构化结果。
4. 校验 schema、权限、规则、幂等和 stale revision。
5. 生成最终叙事。必须明确“叙事失败时是否保留已完成的确定性结果”，避免半提交。
6. 单一提交点写事件、更新投影、递增 revision、保存 trace/usage。
7. 区分未开始、可重试、已执行未提交、已提交但客户端断连等失败状态。
8. 同一请求重试使用 idempotency key，避免重复掷骰、扣资源、交线索或推进时间。

模型 API 调用不可能纳入 SQLite 原子事务。应设计持久化 turn 状态、staged operations、commit marker 和 recovery policy，不宣称跨模型 API 的严格 ACID。骰子结果一旦生成，重试必须复用已记录结果或明确作废，不能悄悄重掷。

### 3.12 协议与流式

保留 FastAPI 和现有网页端；协议层继续适配 Chat Completions / Responses API，内部统一 provider-neutral message、tool call、usage 和 stream event。建议 turn.started、assistant.delta、tool.call.started/completed、turn.committed、turn.failed、turn.completed。玩家端默认只显示叙事流和必要状态；工具/Context 事件只给调试器。断线恢复以 turn_id/event sequence 为准，不能重放已提交工具。

## 4. 性能与成本

### 4.1 原则

- 普通互动 1 次模型调用是目标。
- 不每轮读取 GitHub、重新解析全部 Skill/规则或加载所有 NPC/历史。
- 不逐轮摘要；在阈值、场景结束、重要事件或恢复时整理。
- 静态上下文与动态增量分离；缓存按 source revision/hash 失效。
- Prompt Cache 只能作为可选优化，不能假定中转站支持或正确计费。
- 检索先 SQLite FTS/关键词/结构索引；语义检索须由召回质量证据驱动。
- 本地规则纯函数化；独立只读操作并行，因果操作串行。
- 多 Agent 并发仍消耗 Token，且可能破坏人物互动顺序。
- 记录真实 usage、cache tokens、费用、TTFT、总耗时、调用数、工具轮数、上下文大小、失败/重试。

### 4.2 路径预算（目标而非实测承诺）

| 路径 | 调用目标 | 备注 |
|---|---:|---|
| 普通闲谈/日常 | 1 | 无工具、无摘要 |
| 普通探索/观察 | 1 | 本地检索可先完成；只有需执行操作才进工具循环 |
| 一次规则检定 | 1 + 必要工具往返 | 服务端结算骰子 |
| 高影响裁定 | 1 次 GM + 必要工具回合 | 增加确定性核验，不机械多模型复核 |
| 单 L3 NPC 互动 | 候选 1 次 GM 或 NPC | 对照实验决定 |
| GM 计划 + L3 NPC 自主行动 | 通常 2 次 | 只有 NPC 必须独立决策时 |
| 多 NPC 独立反应 | GM 计划 + 并行 NPC | 仅限互不依赖反应 |

### 4.3 指标

TTFT；端到端 P50/P90/P95；每轮模型请求数与串行链路长度；输入/输出/缓存 Token 和费用；Context 分区预算、实际大小、截断与召回命中；工具数/轮数/耗时/失败率/重复率；SQLite 查询/事务/锁等待/恢复耗时；NPC 激活数及原因；超时、重试、取消、幂等命中。

### 4.4 对照测试

同模型、同输入、同上下文、同网络条件，多次重复，报告中位数与 P90/P95：
1. 当前网页端直连模型基线；
2. Runtime 单次生成；
3. Runtime + Context Retrieval；
4. Runtime + 规则工具；
5. GM + 1 L3 NPC；
6. GM + 2 个互不依赖 L3 NPC（前项证明有收益后才测）。

先测真实基线，再决定缓存、模型分工、摘要和向量检索。

## 5. 实施阶段建议

**Phase A：v0.7 差距审计**
逐项核验源码实现、仅文档、部分实现、缺失；重点查事务提交点、请求重试、取消/断连、重启恢复、工具持久化、投影、上下文预算、usage/TTFT。不重写已通过的 Session/event/proposal/protocol。

**Phase B：Turn Lifecycle 与事务恢复**
确认 turn 状态机、幂等；处理中断、工具已执行未提交、提交后断连、重启恢复；工具/骰子/状态变化纳入事件；故障注入测试。

**Phase C：Context Planner v1**
实现四层上下文、Token-aware budget、按需召回、来源溯源、缓存失效；Inspector 显示加载/未加载/压缩原因；不把向量库作为前置依赖。

**Phase D：Semantic Tool Registry + Ruleset Adapter**
扩展只读/提案工具；选一个实际使用系统做最小 Adapter；纯规则、可注入 RNG、schema 验证和确定性测试；不复制参考项目规则代码。

**Phase E：Memory / NPC Continuity**
事件到状态投影、场景摘要、NPC 私人记忆来源边界；建立 L3 NPC 上下文与激活策略，先由 GM 单 Agent 执行；独立 NPC Agent 需体验证据支持。

**Phase F：综合体验与性能验收**
调查、社交、日常；预案外行动、NPC 隐瞒/误解、跨场景时间/位置连续性；验证普通互动不变流程报告、工具不暴露；联合评估体验、P50/P95、TTFT、Token 和成本。

## 6. 评审必须回答的关键问题

1. 轻量 Session/Event/Proposal 模型是否足以长期运行？哪些状态属于 Session projection，哪些必须留在 Campaign 文件？
2. 是否需要立即建立完整 turn transaction 状态机？最小状态和恢复点是什么？
3. 四层 Context 是否合理？常驻约束、场景上下文何时缓存/刷新？
4. SQLite FTS/关键词是否足够起步？什么证据才值得上向量检索？
5. 最小语义工具集是什么？哪些只读、提案、审批、确定性提交？
6. Ruleset Adapter 的最小契约是什么？如何避免规则复杂度泄漏？
7. Event、Projection、Summary、NPC Memory 是否边界清晰？是否重复存储？
8. 是否需要独立 NPC Agent？最小触发条件、权限隔离和返回协议？
9. 如何处理模型 API 不在数据库事务内时的中断、重试、重复工具和随机结果？
10. 最可能的 Token、延迟、重复调用和本地 IO 瓶颈是什么？
11. DiceFrame/Longniang 哪些代码值得直接复用，哪些只借鉴架构？AGPL 与维护成本如何？
12. 是否存在更简单、同样满足长期单人战役的方案？

## 7. 许可证与复用

DiceFrame 与 Longniang 声明 AGPL-3.0。非商业不自动豁免许可证义务；AGPL 允许商业/非商业使用，但修改版分发和网络交互提供源码有相应要求。公开发布复用/修改代码时需保留版权与许可证并按适用条款提供源码；网络服务还涉及 AGPL 第 13 条源码获取要求。

两项目同为 AGPL 不代表可忽略来源、版权、依赖许可或网络服务义务。当前提案只借鉴可观察设计，不复制源码或 Prompt。若决定复制，先做逐文件来源清单、版权头/许可证保留、依赖 SBOM 和发布源码入口。不提交 API Key、个人资料、私人 Campaign、数据库和运行日志。本节为工程风险提示，不是法律意见。

## 8. 研究来源与边界

本项目：Experiments/GM_NPC_Agent/README.md、GM_BACKEND_ARCHITECTURE.md、ORCHESTRATION_AND_PERFORMANCE.md；GM_Training/00_GM_CAPABILITY_ARCHITECTURE.md、07_RUNTIME_CONTROL_PROTOCOL.md、CHARACTER_SIMULATION_SKILL.md、NARRATIVE_PRESENTATION_SKILL.md。

DiceFrame：仓库及 docs/ARCHITECTURE_CN.md、src/commands/round_processor.py、src/llm/context_builder.py、src/commands/check_planner.py、src/commands/dice_resolver.py、src/rulesets/contracts.py、src/engine/world_state.py、src/memory/delta.py、src/lorebook/retrieval.py。

Longniang：仓库及 server/game/tools.ts、world.ts、snapshot.ts、scenario.ts、rules.ts、server/ai/types.ts、server/game/prompts.ts。

研究基于上述文件阅读；没有对两项目完整安装、全量测试、性能基准或逐文件许可证审计。不得据此对运行性能、测试覆盖率或所有依赖许可作无证据断言。
