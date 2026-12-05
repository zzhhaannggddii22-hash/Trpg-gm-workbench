## v0.8.17-dev · 任务化上下文与本地 Preflight 门禁

- 常驻 GM 上下文由短 Runtime Context、人物模拟 Skill 关键运行章节和叙事呈现 Skill 关键运行章节组成；其他规范全文仍按需读取。`read_knowledge_source` 受路径和系统绑定约束。
- Preflight 请求不再装配 Campaign/GM 大上下文，也不要求上游模型在线；只读核验由后台执行。首次“开始”仍须上游可用、后台核验通过后才初始化，并在初始化后重新装配正式场景上下文。
- 普通上游上下文硬上限为 48,000 字符；GM 核心运行资料预算为 20,000 字符。修正 `.env` 中 100,000 字符的全局覆盖，Preflight 使用独立后台读取与工具预算。
- 上下文查看页修复换行显示，并展示本地别名、上游配置/返回模型和可用的供应商用量。
- 正式开场改为注入短 Runtime Opening Card，突出角色空间位置、视线边界和玩家行动停顿；完整 GM-only 场景资料仍作为后续按需依据。上下文查看页逐项显示人物模拟与叙事呈现来源的装入/截断状态。
- “测试”/“测试开始”作为测试开场命令，沿用正常门禁、资源和叙事流程，并在响应后附加 Skill 文件名、实际读取章节标题、装入/截断状态、后台步骤、模型用量及真实工具调用；不输出 Skill 正文或隐藏思维链。

## v0.8.1-dev — Local-first Knowledge Retrieval

# v0.8-dev — 2026-12-04

## Backend changes

- Added durable GM turn records with a unique `(conversation_id, client_turn_key)` constraint.
- GM-mode context now comes from server-owned SQLite messages up to the persisted user-message boundary; browser-supplied history is ignored as an authority.
- Completed turns replay the exact stored response. Reusing a turn key for different persisted input returns HTTP 409.
- Added turn status lookup and delivery acknowledgement endpoints.
- GM assistant narration, message persistence, delivery record, and turn completion are committed in one SQLite transaction.
- State proposal and its provenance event are now created atomically; per-session request-key uniqueness is enforced.
- Session snapshots exclude tool observations; stored tool observations are compact metadata rather than nested full tool payloads.
- Tool results are bounded to 6,000 characters each and 12,000 characters per turn.
- Reused one HTTPX connection pool across the bounded tool loop and added provider usage / upstream call timing fields where available.
- Added a Daggerheart synthetic-test binding for Core Set / Chinese 1.3, including paired Workbench Runtime loading, state checkpoint persistence, operation receipts, optimistic state revisions, and player-safe result projection.
- Runtime operations with an uncertain outcome are marked indeterminate and are never automatically re-rolled.
- GM web client acknowledges delivery after receiving the committed stream.
- GM-mode final narration now streams from upstream SSE through the API to the browser; the completed turn is committed after streamed delivery finishes.
- Formal Campaign Preflight and explicit Session start now have a backend-owned gate: the server validates manifest files, checkpoint bindings, ruleset, character cards, and resource readiness before initializing a session or sending a start narration request.
- Simple Preflight commands return a deterministic read-only report without sending the large GM-training bundle to the model. A failed start gate returns its blockers and sends no upstream request.
- The exact canonical GM-only opening source is injected on start/restart. The model no longer owns the required initialization step; optional rule and campaign-source reads remain available through scoped tools.
- Added a local context inspector that shows a rebuilt first-request context preview, loaded/deferred sources, and character-count budget. Later tool-call rounds are identified separately; the inspector does not yet show their full transient payloads or per-block tokenizer counts.

## Verification

- 33 local pytest tests pass.
- Python compilation passes.
- Browser JavaScript syntax check passes.
- Tests use isolated SQLite databases and mock upstream/runtime gateways.
- For the current Campaign-gate/context-inspector edits, Python and inline JavaScript syntax parsing passed; the full regression suite was not run.

## Known limitations

- Tool-call rounds remain buffered until the provider returns the completed tool call; final narration streams incrementally. Delivery is committed after generation, so disconnect recovery during an active stream is not guaranteed.
- No real provider / relay request was made in this environment. Provider usage and latency fields are populated only when the upstream reports them.
- A crash after a Daggerheart Runtime operation begins but before its result checkpoint commits leaves an `indeterminate` receipt. The system blocks re-rolls but cannot reconstruct an unpersisted random result in that narrow window.
- Daggerheart binding is a synthetic test fixture, not a formal Campaign or canonical character-sheet import.
- Context limits are still character-based rather than provider-tokenizer-based; ordinary turn context uses fixed core GM sources plus bounded recent history, while situational document reads remain model-triggered. The inspector currently shows the first request, not every post-tool round payload.
- Isolated L3 NPC speaker generation / strict pre-generation knowledge projection is not yet implemented.


### Knowledge 检索修正
- 本地 Workbench 与部署目录 `knowledge/` 优先；正常读取不访问 GitHub。
- 本地仓库/文件不可读时记录警告，并按配置尝试 GitHub Contents API 在线回退。
- `search_knowledge` 扩展到本地知识库和 Workbench 的 Markdown、文本、JSON、YAML 文件，不再只搜索六份 GM Skill。
- 检索结果携带来源、路径、行号、摘录与 SHA256；明确标注为参考摘录，不自动视为 Campaign CANON。
- GM 提示词要求在回答规则、战役、人物、模组问题前主动检索知识库。
- 增加本地优先与在线回退失败测试。


## v0.8.4-dev · 浅色主题控件对比度修正

- 修正浅色主题下主按钮沿用深色主题强调色，导致按钮背景与文字对比度不足的问题。
- 为主按钮、发送按钮、GM 模式标识、工具栏开关分别提供浅色主题专用颜色。
- 增加浅色主题下按钮 hover / active / keyboard focus 状态。
- 深色主题配色与行为保持不变。


## v0.8.12-dev · Workbench 规范文件完整性修复

- 启动脚本逐一核验六份必需 GM Training 文件；不完整时仅补齐缺失文件，保留现有文件。
- GM 状态接口返回逐文件读取结果，避免将单个失败笼统报告为全部六份缺失。
- 服务端版本号更新至 0.8.12-dev，Service Worker 缓存键更新。
- 验证：40 项自动化测试通过，Python 编译通过。

## v0.8.13-dev · Knowledge 加载架构修正

- 启动器不再把 Workbench 检查/下载作为服务启动硬门槛。
- 删除启动阶段 GitHub ZIP 自动下载、解压、复制和补齐流程；`setup-workbench.bat` 改为无副作用说明脚本。
- Knowledge Loader 统一解析本地根目录，支持 `knowledge/Trpg-gm-workbench/` 与 `knowledge/` 本身为仓库根目录等布局；保留显式 `GM_WORKBENCH_PATH` 配置。
- GM 权威规范默认只读本地资料；GitHub 在线回退改为显式 opt-in（`GM_ALLOW_GITHUB_FALLBACK=true`）。
- `/api/gm/status` 增加配置路径、解析结果和候选目录诊断。
- 不会修改、下载、覆盖或迁移用户现有 knowledge 内容。

- 版本号更新至 0.8.13-dev，Service Worker 缓存键更新。
- 升级包排除运行时 SQLite 数据库、日志、Python 字节码和 pytest 缓存，避免覆盖用户数据。
- 回归验证：45 项自动化测试通过。

## v0.8.14-dev · Workbench 根目录与 Campaign 路径解析修正

- 有限递归发现本地 Workbench 根目录，支持仓库被额外套一层目录的情况。
- GM_Training 与 Campaigns 独立解析，允许既有本地目录布局分离。
- Campaign 列表缺失时优雅降级；GM 源读取错误使用 503 并携带路径诊断。
- Service Worker 缓存键更新。
- 验证：49 项自动化测试通过。


## v0.8.15-dev · GM 上下文预算与上游 413 修复

- Campaign 上下文从全目录预载改为入口文件预载 + 按需读取。
- GM 核心规范和最近对话增加分层字符预算。
- 增加上下文预算诊断字段，Service Worker 缓存键更新。
- 自动化回归测试通过。


## v0.8.16-dev · GM 请求体预算与 413 诊断

- 实际修正上一版未进入交付包的上下文预算代码。
- 限制 GM 规范、Campaign 入口文件、历史消息、摘要和工具输出的上下文占用。
- 只预载关键 Campaign 入口文件与 GM_ONLY 文件，其他文件按需工具读取。
- 增加上游请求 JSON 字符数/字节数日志及 413 明确诊断。
- 本地预算保护与上游 413 分开处理。
- Service Worker 缓存键更新。

## GM 规范预算诊断修复

- 默认 GM 核心规范预算从 26,000 提高到 30,000 字符，覆盖当前六份规范的实际装配长度。
- 规范文件均可读取但装配失败时，不再将它们误报为缺失文件；状态接口显示装配错误原因。
- .env.example 与 README 增加 GM_GM_SOURCE_MAX_CHARS 配置项。

## GM Preflight 上下文与工具预算修正

- 六份常驻 GM 规范的总装配预算从 30,000 降为 23,000 字符，减少每轮固定注入内容。
- 单轮工具输出预算从 8,000 提高到 12,000 字符；单项结果上限从 4,000 提高到 6,000，并扩展截断预览。
- 工具循环默认从 4 轮提高到 6 轮；本机 `.env` 同步更新。
- Campaign 绑定核验仅返回四份必要入口文件的摘要字段，不再把整份 Campaign 文件清单塞进工具结果。
- `read_campaign_source` 增加 offset 与 next_offset，支持按片段继续读取；GM 提示要求被截断后继续可完成的只读核验。
## 专用 Campaign Preflight 快照

- 新增 `PREFLIGHT_RUNTIME_MANIFEST.json`，将本次 Preflight 必读、开始后读取和游玩中按需读取分开。
- 新增 `inspect_campaign_preflight` 只读工具：一次返回 Manifest 指定文件可读性、检查点 Revision、规则绑定、人物绑定键与动态资源摘要；避免把多份完整资料清单注入模型。
- GM 在 Campaign 模式优先使用该工具；仅在报告缺项或冲突时读取对应原文。
- 开场 GM-only 场景资料被标记为开始授权后读取；活动 Quick Resource State 在游玩中复用。
- 校验：服务端 Python 编译通过；Manifest JSON 解析通过。未运行完整测试套件。
## Preflight 预算与 Campaign 预载修正

- Campaign 准备阶段使用独立有界预算：默认最多 16 轮、40 次工具调用、32,000 字符结果；普通游玩继续使用较低预算。
- Campaign 上下文只预载根目录 README、CAMPAIGN_STATE、PREFLIGHT、PC_CANGFA；不再打开或注入所有 GM_ONLY 文档。
- Manifest 区分 Campaign 目录 ID 与 Runtime 检查点内部 ID，Preflight 工具分别验证两者。
- Preflight 检查点由服务端解析并返回 Revision/绑定/资源摘要，避免把 11 KB JSON 原文送进模型。
- 后续修正：Campaign 每轮预载从四份入口资料缩到 README 与 CAMPAIGN_STATE；Preflight Manifest 一次返回规则绑定/Session 摘要，并避免普通游玩回合反复重跑 Preflight。
- 修复 Campaign 文件夹 ID 与检查点内部 Runtime ID 分离；检查点由服务端 JSON 解析，不再以原文方式送入模型。
- 准备阶段采用独立工具预算（16 轮 / 40 次调用 / 32K 输出），高于普通游玩回合。

## 正式 Campaign Quick Resource State 初始化

- 新增显式“开始”授权保护的 `initialize_campaign_quick_state` 工具；仅在当前用户消息明确表达开始时允许初始化。
- 从 Revision 0 检查点恢复藏法动态资源，并从独立伙伴人物卡读取艾妮娅与莉赛特的初始资源；每名角色使用独立 Runtime ID 和资源字段。
- 初始化只写当前 GM Session SQLite 状态与审计事件，不写 Campaign 文件或跨会话检查点。
- 初始化具备重复请求幂等保护，不覆盖已存在的活动资源；同时核验 Campaign/Runtime ID、规则版本、Core-only 扩展、Session 未开始状态和开场资料。
- 初始化后将 Session 绑定状态切换为 active，后续回合注入活动 Quick Resource State，不重复执行开场 Preflight。
## Web Client P0 · 手机与长战役会话体验

- 手机端保持原生网页客户端；本轮未引入前端框架、运行时或第三方依赖。
- 增加按会话保存的输入草稿、阅读位置恢复、消息时间与日期分隔、生成耗时和本地服务健康状态。
- 增加 GM Turn 恢复流程：断线后检查服务端回合，完成回合重新读取并确认交付；`failed_retryable` 使用原玩家消息 key 安全重试；`processing` 持续轮询，不重复发送玩家输入。
- 服务启动时将上次进程遗留的 `processing` GM Turn 标记为 `failed_retryable`，保留相同幂等 key 以便显式重试。
- 增加当前会话消息全文搜索、命中定位、Markdown 表格/引用/列表/链接/代码块展示、代码复制、长消息折叠及日期定位。
- 增加完整会话归档导出/导入：包括会话消息、GM Session、事件、摘要、提案、Turn 与交付、系统状态和 Runtime checkpoint；导入创建独立新会话并重映射关联 ID。
- 归档导入时，未完成 GM Turn 转为 `failed_retryable`；源会话仍处于 `executing` 的 Runtime 操作收据转为 `indeterminate`，禁止自动重放。
- 完整归档不复制 `knowledge/` 中的规则、模组和 Campaign 源文件；这些资料继续由独立知识库管理。
- Service Worker 缓存键更新至 `trpg-gm-shell-v9`。
- 验证：当前内嵌 JavaScript 语法检查通过；76 个 HTML 控件 ID 无重复，脚本引用无缺失。新增后端归档与重启恢复测试；本轮执行环境无法连接 GitHub 下载仓库，因此未运行完整 pytest 或真机浏览器测试。
## v0.8.24-dev · TRPG 专属工作区

- 新增独立工作区入口与单独客户端模块 `web/trpg_workspace.js`，与聊天消息渲染隔离。
- 人物页读取 Campaign Quick Resource State / 已绑定系统 Runtime 的公开资源投影。
- NPC 与世界页仅读取 Session `player_visible` 投影，不读 GM_ONLY 文件、不将叙事文本自动转成事实。
- 新增 NPC 个人观察与世界个人笔记：存于 GM Session `player_notes`，带 Revision 乐观锁和独立事件来源；明确不是 Campaign CANON，也不自动进入 GM 上下文。
- 记录页过滤工具观察、Preflight 内部记录和 Runtime host events，只保留经筛选的玩家可见事件/结果。
- 新增安全投影 API 与个人记录 API；导入完整归档时，个人笔记随 GM Session state 一并保留。
- 增加只读地图与检定视图：地图只展示 `player_visible.world.map` 的 0–100 归一化公开坐标标记；检定视图只使用 Runtime 玩家可见 `player_card`，不会从叙事内容猜测骰点。
- 新增地图越界标记过滤与玩家可见检定投影测试。
- 更新服务端版本至 `0.8.24-dev`，Service Worker 缓存键更新至 `trpg-gm-shell-v12`。
- 静态验证：两个前端脚本语法通过，106 个 HTML ID 无重复，脚本 DOM 引用无缺失；新增 5 项后端工作区/笔记/地图/检定测试。本轮没有运行完整 pytest 或真实浏览器端到端测试。
