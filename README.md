# TRPG GM Workspace v0.8.24-dev（Windows 11）

个人使用的轻量 TRPG GM 工作台。Windows 电脑运行后端、模型代理、GM 资料与 SQLite；网页客户端可在电脑和手机浏览器访问，手机通过同一局域网连接电脑服务端，不需要安装原生 App。

## ChatGPT 与 Codex 工作流

[按任务选择入口](knowledge/Trpg-gm-workbench/GM_Training/README.md#模组设计备团与现场运行)。Codex 在仓库项目里可用 [项目 Skills](.agents/skills)。在 ChatGPT 中，把对应工作流的 GitHub 链接和当次任务一起发给助手。

## 网页客户端与手机浏览器

网页客户端使用原生 HTML / CSS / JavaScript，不需要安装独立 App 或额外前端运行时。手机与电脑访问的是同一套服务端和会话数据。

1. 在电脑上运行 `start.bat`，默认监听 `0.0.0.0:8787`；确认 `.env` 中的 `HOST=0.0.0.0`，不要限制为 `127.0.0.1`。
2. 让手机和电脑连接同一个可信的家庭/办公 Wi-Fi。在电脑上查看局域网 IPv4 地址，然后在手机浏览器访问 `http://电脑局域网IPv4:8787/`。例如地址形式为 `http://192.168.x.x:8787/`。
3. 若手机无法连接，先确认 Windows 网络配置为“专用网络”，再以管理员身份运行 `allow-firewall.bat`，允许默认 TCP 端口 8787。若修改了 `PORT`，需要相应调整防火墙规则。
4. 首次在手机浏览器打开时，在“工作台设置”中填写与电脑相同的 `LOCAL_API_KEY` 和模型标识。密钥保存在各自浏览器的本地存储中，因此电脑和手机需要分别设置一次。
5. 聊天、会话、GM Session 和数据库都保存在电脑服务端；手机浏览器只是客户端。手机关闭网页不会清除会话记录。

移动端已适配窄屏布局、侧栏抽屉、软键盘与安全区、消息复制/引用、会话搜索、导出和战役选择面板。建议通过普通浏览器标签页访问；不需要安装原生 App，也不需要把服务端端口映射到公网。当前仅面向可信局域网使用。

### 客户端常用功能

- **草稿恢复**：输入内容按会话保存在当前浏览器；切换会话、刷新或关闭页面后可恢复。草稿属于浏览器本地数据，不会自动在手机和电脑之间同步。
- **回合恢复**：页面重新打开或网络恢复时，客户端查询服务端 GM Turn 状态；已完成回合可重新显示并确认交付，失败回合可使用原玩家消息 key 安全重试，仍在生成的回合会继续显示生成状态。服务端是回合状态的权威来源。
- **连接状态与生成计时**：显示本地服务连接状态、当前生成耗时和已完成回合耗时。
- **历史阅读**：消息时间、日期分隔、阅读位置恢复、长消息折叠、Markdown 表格/引用/列表/代码块。
- **会话内搜索**：搜索当前会话已加载的全部消息文本，并定位到匹配消息；只在浏览器本地检索，不调用模型。
- **会话归档**：完整 JSON 归档包含聊天记录、GM Session、事件账本、摘要、提案、回合与交付记录、系统 Runtime 状态及 checkpoint。导入时恢复为一份独立新会话，不覆盖原会话；单个归档上限 64 MiB。简化的聊天 JSON / Markdown 导出仍可单独使用。

### TRPG 专属工作区

- **人物面板**：从当前 GM Session 的 Campaign Quick Resource State 或已绑定系统 Runtime 读取玩家角色与同行伙伴的生命、希望、压力、护甲格、阈值和其他公开资源；不自行推断缺失属性。
- **NPC 面板**：展示 Session 的 `player_visible.npcs` 明确公开投影。不会扫描 GM_ONLY 人物卡，也不会从叙事文本自动抽取未经确认的人物事实。
- **世界面板**：读取 `player_visible.world.milestones`。每条填写 `kind`、`title` 和可选的 `summary`，类别依次对应 `major_event`、`player_impact`、`completed_task`。也可以手动添加个人大事笔记。
- **资源**自动刷新服务器已保存的角色和 GM 资源。**人物卡**显示建卡时的数值上限、能力和装备。NPC 卡包含已登记的规则机制和基础公开背景。
- **总结面板**：主动点击后，由独立的总结模型把玩家与 GM 的可见对话压缩成速览。结果按会话保存、可复制，后续只总结新增消息并合并进已有速览。在服务端 `.env` 填写 `RECAP_BASE_URL`、`RECAP_API_MODE`（`chat_completions` 或 `responses`）、`RECAP_MODEL`、`RECAP_API_KEY`，保存后重启后端。
- **地图视图**：在战役的 `PREFLIGHT_RUNTIME_MANIFEST.json` 内填写 `player_maps`。例如 `"player_maps": [{"id":"harbor","title":"港口","markers":[{"name":"灯塔","x":35,"y":60}]}]`。备团时只登记可公开的地图。在「其他信息 → 地图」选择地图并点击「调用地图」，选中的坐标网格会保存到本场会话。标记坐标从左上角起算，取值 0–100。
- **笔记**：工具栏可直接打开本场的富文本笔记。保存后可随完整会话归档导出和恢复。
- **检定视图**：从经过玩家安全投影的 Runtime `player_card` 结果中独立展示结构化检定记录；叙事文本不会被自动猜测成检定结果。
- **玩家个人记录**：可添加/编辑/删除 NPC 观察与世界笔记，按 GM Session 独立保存于 `gm_workspace_notes`，使用 `workspace_revision` 乐观锁；不会递增 GM 正式 `state_revision`。个人记录与 Campaign CANON、GM 确认的公开状态分离；不会自动注入 GM 上下文。
- **独立客户端模块**：工作区由 `web/trpg_workspace.js` 提供，后端通过独立的只读投影和个人记录 API 供数；不依赖聊天消息 DOM，也不引入前端框架。

工作区 API：
- `GET /api/gm/workspace/{conversation_id}`
- `POST /api/gm/workspace/{conversation_id}/notes`（NPC / world 个人记录，`expected_revision` 对应 `workspace_revision`）


### 长期战役的保存与续接

- 活动战役中发送「保存本场」或「暂停跑团」。Workbench 保存当前场景、已确认进展、未决行动、潜在方向和后续检索词。交接随完整归档保存。
- 在原对话继续，或导入归档到新对话。发送「初始化会话」核对最后实际呈现、当前状态和战役事实，并按本场可能涉及的内容查阅相关章节。检查完成后继续行动。
- 想把同一战役的下一场放在独立对话时，打开「其他信息 → 读取」，在上一场的存档卡片上选择「从此存档开启下一场」。工作台继承场景、资源、世界事实、任务线索与待处理行动，按战役编号打开新场并执行预检。上一场的对话可通过战役搜索找回；如果保存后继续行动，请在原场重新保存。
- 战役清单的 `gm_preflight_read` 定义首次开团装入的章节。可用 `gm_preflight_resume_read` 定义续接范围，当前场景和在场人物按运行状态补入。中后期内容可登记到 `lookup_sections`，用名称或别名找到原文章节。游玩时明确请求「查看〈章节名或别名〉」，命中唯一可读章节时会在本轮首包交给 GM 核对，玩家可知范围依本桌的披露条件。
- 会话状态中的 `world_facts` 完整保存在原状态和归档中。GM 每轮优先收到与场景、人物或发言相关的事实，并带少量近期记录。更早或较长的事实可用 `inspect_session` 的 `fact_query` 查关键词，再用 `fact_key` 读取完整记录。
- 给新世界事实使用稳定键。记录可包含 `entity_id`、`text`、`aliases`，并可在更新时用 `supersedes` 指向被替代的事实键，两条记录都留在 `world_facts`。普通回合选取当前记录，追溯时可按别名或事实键读取标注了替代关系的历史。战役实体可沿用清单中已有的名称和别名。

归档 API：
- `GET /api/conversations/{conversation_id}/archive`
- `POST /api/conversations/import`

导入时若归档包含尚处于 `processing` 的 GM 回合，会将其标记为 `failed_retryable`；原生成任务不能随归档复活，但可以沿用归档中的玩家消息 key 安全重试。 完整归档保存的是会话及其运行状态，不会把 `knowledge/` 中的规则书、模组和 Campaign 源文件复制进 JSON；这些资料仍由本地知识库独立管理，导入到另一台电脑时也需要同步相应知识库。

## 升级

1. 停止旧服务。
2. 解压新版部署包并覆盖程序文件。
3. **保留原有 `.env`、`.venv`、`data/` 和 `knowledge/`，不要删除或覆盖。**
4. 本版本未增加第三方依赖；若原环境缺少依赖，再运行 `install.bat`。
5. `start.bat` 只负责启动服务，不下载、复制、修复或覆盖 `knowledge/`。Knowledge Loader 会识别 `knowledge/Trpg-gm-workbench/`、`knowledge/`（当其本身就是仓库根目录）等本地布局；也可通过 `.env` 的 `GM_WORKBENCH_PATH` 指定真实根目录。
6. 知识库缺失不会阻断普通 Agent 服务启动；GM 状态接口会逐文件报告路径、可读性和缺失原因。默认不访问 GitHub；只有显式设置 `GM_ALLOW_GITHUB_FALLBACK=true` 才允许在线回退。
7. 运行 `start.bat`，访问 `http://127.0.0.1:8787/`。

## v0.8.24-dev · TRPG 专属工作区

- 新增独立人物、NPC、世界和记录面板；不把 UI 逻辑塞进聊天消息渲染器。
- 人物资源来自当前 Session 的正式 Campaign Quick Resource State 或系统 Runtime 投影。
- NPC / 世界状态只读取明确的 `player_visible` 投影，不扫描 GM_ONLY 文件，不将叙事文本推断升级为人物/世界事实。
- 新增玩家个人 NPC 观察与世界笔记，存于 GM Session 独立 `player_notes` 字段；带状态版本冲突保护和事件来源标记，不自动成为 CANON 或 GM 上下文。
- 面板事件列表过滤主持内部工具观察、Preflight 与 Runtime host events。
- 新增 `GET /api/gm/workspace/{conversation_id}` 和 `POST /api/gm/workspace/{conversation_id}/notes`。
- 新增 `web/trpg_workspace.js` 独立客户端模块；无新增前端框架或第三方依赖。
- Service Worker 缓存版本更新。

## v0.8.1-dev 后端增量

- **回合所有权**：GM 请求以服务端已保存的玩家消息为输入；客户端消息数组不再作为 GM 历史权威。
- **请求幂等**：同一 conversation + client turn key 只创建一个回合；已完成回合重放原始响应，不重复调用模型。相同 key 对应不同输入会返回 409。
- **回合恢复记录**：新增 `gm_turns`、`gm_deliveries`；可查询回合状态并确认交付。GM 模式现将最终叙述的上游 SSE 增量实时转发给浏览器，生成结束后再提交对话与交付记录；已完成回合仍可重放。
- **提案原子性**：状态提案与 `state_proposal` 事件在同一个 SQLite 事务内提交，并对同一 Session 的 request key 建唯一索引。
- **工具观察限界**：Session 快照不再嵌入历史工具观察；工具结果按单次 6,000 字符、全回合 12,000 字符预算截断，审计只保留短预览。
- **连接复用与计量**：一次 GM 工具循环复用同一个 HTTPX 连接池；记录上游调用次数、每次完整请求耗时、provider usage（若上游返回）、上下文装配耗时、工具输出字符数等。尚未测得真实 TTFT。
- **Daggerheart 测试绑定**：可将独立 Sandbox Session 绑定到合成 Daggerheart Core Set / 中文版 1.3 测试夹具；从本地 Workbench 加载成对的 `chat_runtime_cli.py` 与 `roll_runtime.py`，持久化 Runtime checkpoint 和操作收据。普通检定快速路径不因此改成默认调用 Python Runtime。
- **故障安全**：Runtime 操作在执行前先写入 `executing` 收据；成功后状态、事件、结果和 checkpoint 同事务提交。进程在执行中崩溃而结果未知时，操作标记为 `indeterminate`，相同操作 ID 不会自动重掷。

## 正式战役的普通行动回合

正式战役的普通回合默认在一次模型调用中提交行动计划与结果。需要补读资料或征询 NPC 时，先并行发起彼此独立的调用，收到结果后再裁定。提问和试探可直接答复，条件行动依据前序行动的已确认结果依次处理。GM 使用当前桌规则给出检定或直接推进的理由，必要时保存待澄清、待核规则、待玩家选择或待掷骰的行动。已登记的 L3 NPC 在计划选中后走现有独立模拟流程。

服务端校验条件、换场及公开结果，同步提交回合决定、叙事、公开检定卡与已确认的世界事件。重放已提交回合时复用原结果。普通检定沿用当前桌的玩家骰面或明确标注的 GM 快速随机。进入新流程的正文在提交后交付。若需临时切回旧的工具循环，可设置 `GM_STRUCTURED_TURNS=false` 并重启。

### 后台预选资料与检索词

正式战役回合提交后，工作台按当前场景、在场人物和近期已公开线索在后台准备原文章节。换场、检索失败或有新进展时可以刷新，同一场景连续刷新设有间隔。GM 新回合只使用已就绪且与这次输入匹配的少量原文。后台还在运行、来源过期或候选不适用时，GM 继续使用现有检索和裁定流程。

本地预选默认启用，可通过 `GM_RETRIEVAL_ASSIST=false` 关闭。跑团回合使用本地资料和已保存的检索词。此前的 `GM_RETRIEVAL_AI` 配置已停用。

要补检索词，先绑定战役，再打开 **其他信息 → 总结 → 生成一批检索词**。可以填写近期难搜的主题来优先处理相关章节。每批最多 20 节，只在点击时复用总结模型。生成期间仍可继续跑团。模型接收候选标题与现有检索词，原文章节由服务端在本地核对。标为 GM-only 的文件和清单受限文件不参与。

生成结果保存在工作台数据库。同一战役与规则版本的其他会话，以及重启后的服务，都可以复用。再次点击会处理下一批或已改动的资料。源文件改动后，检索会忽略旧版本的词，更新战役清单后可以按新清单重新生成。

### GM 委派后台工作

配置好总结模型后，正式战役的 GM 可在明确的段落或场景收尾、地点切换、保存后的下一轮，或收到明确后台工作指令时，用 `delegate_gm_work` 派发规则摘录或一批检索词。普通回合直接使用已保存的检索词。派单随本轮结果一起提交，按至少 30 秒安排，后续回合照常进行。本轮提到相关主题、给出任务号，或明确提出「查看后台结果」时，GM 可用 `read_gm_work` 读取已完成的任务。两个工具复用现有 `RECAP_*` 配置。

规则摘录限于当前系统指定的规则参考章节，返回经过本地原文核对的短引和版本。关键裁定仍需核对当前原文。检索词任务使用已有的持久索引，结果可在后续会话使用。

## 当前 GM Runtime

- **GM Session**：每个既有 conversation 对应一个 Sandbox Session，不重复建立聊天身份。
- **事件账本**：记录玩家输入、模型叙述、只读工具观察、用户批准的状态变更；模型叙述不会自动成为权威状态。
- **状态投影**：SQLite 保存本地实验状态，使用 `state_revision` 乐观锁；正式 Campaign 文件保持只读。
- **Context Assembler**：装配六份基础 GM 规范（含每轮公平裁定摘编）、按需专项规范、Session 状态、摘要与最近对话窗口。
- **Context Inspector**：查看来源文件、字符数、状态版本、历史窗口、摘要标记与事件数量。
- **受控工具循环**：GM 模式下可调用 `inspect_session`、`search_knowledge` 和 `propose_state_change`；状态提案必须经玩家批准才会应用。支持 Responses API 与 Chat Completions 工具调用协议，限制工具轮数、单回合工具次数和工具输出预算，并阻止重复调用。
- **知识边界**：未绑定 Campaign 的 Sandbox 只检索六份通用 GM 规范，不会因为本地仓库存在其他 Campaign 文件就自动读取。
- **历史压缩**：超过阈值后保留近期对话，并保存确定性摘录；明确标记为非权威摘要，不让模型生成摘要悄悄升级为事实。
- **普通聊天**：不启用 GM Runtime，继续走原有上游转发路径。

## API

- `GET /health`
- `GET /api/gm/status`
- `POST /api/gm/reload`
- `POST /api/gm/sessions`，参数 `{"conversation_id":"..."}`
- `GET /api/gm/sessions/{session_id}`
- `PATCH /api/gm/sessions/{session_id}/state`，参数 `{"expected_revision":0,"state":{...}}`
- `GET /api/gm/context/{conversation_id}`
- `GET /api/gm/turns/{conversation_id}/{client_turn_key}`
- `POST /api/gm/turns/{turn_id}/acknowledge`
- `POST /api/gm/sessions/{session_id}/systems/daggerheart/test-bind`（只绑定合成测试夹具）
- `GET /api/gm/sessions/{session_id}/systems/daggerheart/state`
- `POST /api/gm/sessions/{session_id}/systems/daggerheart/operations`（需 `operation_id`、`expected_state_revision`、`operation`、`input`）

Daggerheart 合成测试的最小流程：先创建普通对话并取得 GM Session ID，再调用 `test-bind`；随后读取 state revision（初始为 `0`），使用 `quick_roll` 发起一次显式 Runtime 测试。请求示例：

```json
{
  "operation_id": "test-roll-001",
  "expected_state_revision": 0,
  "operation": "quick_roll",
  "input": {
    "flow": "action",
    "actor_id": "test_pc",
    "description": "测试一次观察行动",
    "difficulty": 10,
    "trait_name": "敏捷",
    "trait_value": 1
  }
}
```

每次新操作使用新的 `operation_id` 和最新 `expected_state_revision`。重复提交相同 ID 与内容会回放原结果；同 ID 不同内容或过期 revision 会被拒绝。不要向生产请求注入骰面或开启 `test_mode`。
- `POST /api/gm/proposals/{proposal_id}/approve`，参数 `{"expected_revision":0}`
- `POST /api/gm/proposals/{proposal_id}/reject`
- `POST /v1/chat/completions`，GM 模式使用 `X-TRPG-GM-Mode: true`，且必须传 `conversation_id`

## 配置

已有 `.env` 的显式值优先于默认值。上下文和工具输出的字符阈值用于服务器日志告警。超限时，工作台继续发送本轮选中的完整资料与工具结果。工具显式指定 `max_chars` 时仍按请求分页。历史对话继续按 `GM_RECENT_MESSAGES` 装配，较早原话可以按需查找。

```dotenv
LOCAL_MODEL=trpg-gpt6
LOCAL_API_KEY=本地访问密钥
HOST=0.0.0.0
PORT=8787
UPSTREAM_BASE_URL=https://你的中转站域名/v1
UPSTREAM_API_MODE=responses
UPSTREAM_MODEL=你的准确模型ID
UPSTREAM_API_KEY=你的中转站密钥
REQUEST_TIMEOUT_SECONDS=180
GM_WORKBENCH_PATH=knowledge/Trpg-gm-workbench
GM_CONTEXT_MAX_CHARS=256000
GM_GM_SOURCE_MAX_CHARS=128000
GM_CAMPAIGN_CONTEXT_MAX_CHARS=14000
GM_RECENT_CONTEXT_MAX_CHARS=6000
GM_TOOL_MAX_ROUNDS=6
GM_TOOL_OUTPUT_MAX_CHARS=12000
GM_PREFLIGHT_TOOL_MAX_ROUNDS=16
GM_PREFLIGHT_TOOL_OUTPUT_MAX_CHARS=32000
GM_PREFLIGHT_MAX_TOOL_CALLS=40
GM_RECENT_MESSAGES=16
GM_SUMMARY_TRIGGER=32
GM_SUMMARY_KEEP=16
```

在 `logs/server.log` 搜索 `gm_context_size_warning` 或 `gm_upstream_request_size_warning` 可查看超限范围、字符数与阈值。上游请求告警还记录 UTF-8 字节数。旧 `.env` 缺少新增 GM 参数时会使用默认值。密钥不得提交 GitHub，也不要发到聊天里。

### GM 回合诊断日志

日常用 `start.bat` 启动，每次 GM 回合请求自动记录一条摘要。成功记录包含上下文装配、模型调用次数与合计耗时、模型首段流式正文、服务端首段交付时间及保存耗时。两项首段时间都从服务端收到请求开始计时。模型通过工具参数提交正文时，模型首段正文时间为空，可参考调用耗时与交付方式。失败记录包含阶段、已耗时间与异常类型。按窗口中的 `turn_id` 查找同一回合，`attempt_id` 区分首次执行、重试与回放。

需要查看每次模型调用的大小、耗时和首段流式正文时间时，可关闭当前服务，再用 `start-diagnostics.bat` 启动。详细模式也会在回合开始时写一条记录。

诊断事件由后台线程写入控制台和 `logs/gm-diagnostics.jsonl`，约 2 MB 轮转，保留 3 份备份。队列积压时可能丢弃诊断事件。导出文件只含回合与尝试编号、阶段、计数、时间和错误类型等元数据。

随时可以双击 `export-diagnostics.bat`，将 `logs` 下新生成的 `gm-diagnostics-export-*.json` 附到聊天中，并注明大概时间。默认导出最近 200 条。要只导出某个回合，在工作台根目录运行以下命令，将 `TURN_ID` 换成对应编号。

```powershell
.\.venv\Scripts\python.exe -m server.diagnostics --turn-id TURN_ID
```

## GM 知识读取（v0.8.1-dev 更新）

- **本地优先**：先读取 `GM_WORKBENCH_PATH` 指向的本地 Workbench，以及部署目录 `knowledge/` 下的资料。正常情况下不访问 GitHub。
- **在线降级**：本地仓库或具体文件无法读取时，状态页会显示警告，并尝试从 `GM_GITHUB_REPOSITORY` / `GM_GITHUB_REF` 在线读取。私有仓库需要在本机 `.env` 配置有仓库读取权限的 `GM_GITHUB_TOKEN`；不要把 Token 发给他人或提交到仓库。
- **检索范围**：GM 的 `search_knowledge` 工具可检索本地 `knowledge/` 和 Workbench 中的 `.md`、`.txt`、`.json`、`.yaml`、`.yml` 文件；本地资料不可用时才尝试 GitHub 在线检索。
- **检索边界**：检索返回来源路径、行号、摘录和内容哈希。摘录是参考资料，不会自动成为当前 Campaign CANON；GM 必须区分战役、版本、草稿和权威资料。
- **性能保护**：在线回退仅在本地不可用时触发；在线知识检索最多尝试读取 80 个候选文件，并在进程内缓存结果，避免无界请求。

## 当前边界

- Daggerheart 接入目前只支持合成测试夹具；不导入正式 Campaign、角色卡或规则以外的战役事实。
- Daggerheart Runtime 操作 API 是显式测试/例外入口；普通 Action Roll、攻击与资源增量仍遵循 Workbench 的快速路径，不默认调用 Python。
- 若 Runtime 操作已登记为 `executing` 而进程崩溃，系统将其视为结果未知并阻止自动重试；需要人工核验，避免重复掷骰。当前不保证从该极窄故障窗口恢复原始随机结果。
- GM 在仍可能调用工具的轮次缓冲草稿。进入纯叙事轮后，正文随着上游增量发往网页。服务端记录首次正文耗时。
- 尚未完成真实中转站工具调用/流式验收、30 回合叙事盲评、真实 Token/费用基准及完整冷启动故障注入。
- Sandbox 尚未绑定正式 Campaign、系统或模组，不会声称完成正式 Preflight。
- 当前工具均为只读；没有模型自主写入状态、文件或 Campaign 的权限。
- 记忆折叠目前采用确定性摘录，不使用未经核验的模型摘要。
- 已登记的 L3 NPC 默认生成自己的实质对话、日常行动和人物表现。《未竟之旅》已接入艾妮娅与莉赛特。GM 处理简单过场、裁定后果并整合叙事。NPC 使用独立的 `L3_NPC_BASE_URL`、`L3_NPC_API_MODE`、`L3_NPC_MODEL` 和 `L3_NPC_API_KEY`。按角色选用不同上游的方法见[编排与性能](knowledge/Trpg-gm-workbench/Experiments/GM_NPC_Agent/ORCHESTRATION_AND_PERFORMANCE.md)。纯聊天入口见[人物模拟运行摘编](knowledge/Trpg-gm-workbench/GM_Training/CHARACTER_SIMULATION_SKILL.md#人物模拟运行摘编)。
- 语义向量检索和正式 Campaign 写回仍未开放。
- 工具调用是否被上游中转站完整支持，需由统一验收中的真实网关测试确认；不支持时应明确报错，不静默假装执行。

## 安全

- SQLite：`data/trpg_agent.db`
- 日志：`logs/server.log`，不记录 API Key 或完整对话正文。
- 上游密钥只保存在本机 `.env`。
- 仅在可信局域网使用，不做路由器端口映射，不公开暴露到互联网。

## v0.8.11-dev 修复

- 首次启动自动检查并安装 GM Workbench，避免 `knowledge/` 仅有空目录时正式 Campaign 列表不可用。
- 自动安装通过 GitHub main ZIP，不依赖 Git；只清理空的目标目录，不覆盖已有资料。
- Workbench 缺失/下载失败时明确提示并阻止进入误导性的空战役列表。

## 变更记录

详见 [CHANGELOG-v0.8.1-dev.md](CHANGELOG-v0.8.1-dev.md)。

## 自动化测试

开发回归命令（需安装依赖）：

```bash
python -m pytest -q
```

v0.8.1-dev 本地自动化测试（36 项全部通过）覆盖 Session、状态版本冲突、事件来源与幂等、上下文来源摘要、知识检索边界、Responses / Chat Completions 工具调用循环、状态提案审批及事务原子性、回合幂等与服务端历史、交付确认、工具观察递归隔离、Daggerheart 测试绑定/操作收据/故障去重、SSE 格式及普通聊天直通。模拟网关测试不等于真实中转站工具调用验收。


## v0.8.5-dev · 会话切换与 Campaign 自检

- 会话切换改为乐观切换：立即切换当前会话视图，不等待旧会话生成结束；通过打开序号阻止较慢的旧请求覆盖用户刚选择的新会话。
- 切换会话不取消其他会话的上游请求；每个会话仍独立维护生成状态与停止控制。
- Campaign 绑定后立即读取服务端 Session 做读回核验，未核验一致前不显示绑定成功。
- 新增 `inspect_campaign_binding` 只读工具：检查服务端绑定状态、必要战役文件和当前可读取资料。
- 新增 `read_campaign_source` 只读工具：按相对路径读取当前已绑定 Campaign 目录内的单份资料，路径限制在该战役目录内。
- GM 被要求 Preflight 时，应优先检查 Session 绑定；正式战役中不再把当前会话误称为 Sandbox。
- 正式 Campaign 禁用 Sandbox 状态提案工具，避免误将测试状态机制用于正式战役。
- 全局 GM 状态接口不再把所有会话错误标记为 `campaign_bound=false`；绑定状态属于每个 Session。
- 仍未接入《未竟之旅》的正式 Daggerheart Runtime 状态恢复；静态资料可检索/读取不等于实时人物资源已核验。


## v0.8.15-dev：Knowledge 加载架构修正

- 启动检查现在核对六份必需 GM Training 文件，而不再只检查 `Campaigns/` 与 `SKILL.md`。
- Workbench 不完整时，从 GitHub `main` 下载权威归档，仅补齐缺失文件，不覆盖现有本地资料。
- GM 状态接口逐份报告规范文件读取状态和失败原因，不再把一次读取失败误报为六份文件全部缺失。
- 服务端版本号更新，Service Worker 缓存版本递增。
- 验证：40 项现有自动化测试通过；Python 编译通过。真实 Windows PowerShell 下载流程仍需在用户机器验证。


## Knowledge 数据边界

- `knowledge/` 是用户管理的数据目录，不属于程序安装资产。
- 升级包不携带 Workbench 副本，不覆盖 `knowledge/`、`data/`、`.env`、`.venv` 或日志。
- 服务端只解析本地目录并读取资料；启动器不负责下载或修复知识库。
- 默认关闭 GitHub 在线回退。需要时由用户显式在 `.env` 设置 `GM_ALLOW_GITHUB_FALLBACK=true`。
- 推荐 `GM_WORKBENCH_PATH=knowledge/Trpg-gm-workbench`；若你已经把仓库根目录内容直接放在 `knowledge/` 下，路径解析器也会识别该布局。


## v0.8.15-dev · Workbench 根目录与 Campaign 路径解析修正

- Knowledge Loader 在 `knowledge/` 内有限递归发现真实仓库根目录，不再假定仓库固定嵌套在 `knowledge/Trpg-gm-workbench/`。
- GM Training 根目录与 Campaigns 根目录分别解析，兼容两者位于同一仓库或用户已有的分离目录布局。
- Campaign 列表接口在目录缺失时返回空列表和诊断，不会抛出 HTTP 500。
- GM 权威资料读取失败返回明确 HTTP 503 和实际路径，不再出现笼统的 500。
- 新增嵌套仓库、分离目录、缺失目录降级测试。
- 验证：49 项自动化测试通过。


## v0.8.15-dev · GM 上下文预算与上游 413 修复

- 正式 Campaign 预载只注入 README、CAMPAIGN_STATE、PREFLIGHT、PC 人物卡等入口资料；其他文件保留按需读取，不再整目录灌入 Prompt。
- Campaign 预载总预算默认 18,000 字符，单文件最多 7,000 字符。
- 六份 GM 核心规范改为有选择地装配并设置单文件预算，避免三份完整长文无上限进入每轮请求。
- 最近对话总预算默认 10,000 字符，保留最新消息，超预算时从更早消息开始裁剪。
- 总固定上下文预算默认 42,000 字符；预算异常时在发送上游前明确拒绝，避免无意义的 413。
- 完整战役资料仍可通过 read_campaign_source / search_knowledge 按需读取，不因预载裁剪而丢失。


## v0.8.16-dev · GM 请求体预算与 413 诊断

- GM 权威规范逐文件限额并设置总预算，避免完整长文无界注入。
- Campaign 只预载 README、状态、Preflight、PC 人物卡及 GM_ONLY 文件；其他资料按需读取。
- Campaign 预载默认总预算 14,000 字符，单文件 5,000 字符。
- 最近对话默认总预算 6,000 字符；摘要最多 3,000 字符。
- 固定上下文默认总预算 48,000 字符；本地预算保护使用 503 诊断，不再与上游 413 混淆。
- 记录每轮实际上游 JSON 请求的字符数、UTF-8 字节数、历史消息数及工具输出长度；上游 413 错误会带回实际请求体大小。
- 工具输出在一轮内累计默认限制 8,000 字符。
- 不修改用户 knowledge、Campaign、数据库或 .env。
