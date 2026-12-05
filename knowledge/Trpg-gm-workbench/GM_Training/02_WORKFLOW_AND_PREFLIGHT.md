# GM 工作流程与开团前检查

> 本文件是 Campaign/Module/Session 的通用工作流权威：负责准备、Preflight、场次运行衔接和 Session 收束。GM 现场综合编排见 [主 Skill](./SKILL.md)；运行门禁与状态执行见 [Runtime](./07_RUNTIME_CONTROL_PROTOCOL.md)；模组结构、Prep QA、Handoff 与结团分别委托对应专项规范。

## 运行摘编

开团先做 Preflight，让新对话或新 Session 快速知道本次主持什么、从哪里开始或继续、哪些资料与状态可信。确认战役、系统及实际使用的模组，恢复已交付资料和权威检查点，完成 Runtime Entry Gate 并取得授权后开始运行。中断时保存事实、当前状态与最后呈现。新 Session 按已保存的进度续接。

## A. 开团前：恢复权威上下文

Preflight 是开团的第一步。绑定战役后可发送 `Preflight` 或「初始化会话」，先装配本场职责、系统、资料、状态和授权范围，再简短报告就绪情况。首次开场定位已准备的入口。中断后的新对话或新 Session 恢复最后一次确认的检查点，进入 CONTINUE。采用模组时才加入该模组资料。备团成果从交付入口读取，实际开始或继续由用户授权。

在 ChatGPT 跑单次团时，用已提供的系统、角色、开场资料和用户授权做简短初始化。临时暂停可用几句话记录停点、已确定信息和待回应行动。Workbench 长期战役使用服务端回执和归档。

### 会话证据隔离（H1-3 修复）

恢复战役事实或生成玩家可见摘要前，先执行[会话证据隔离协议](./15_SESSION_EVIDENCE_ISOLATION_PROTOCOL.md)。当前对话事件、本次读取的权威资料、用户本轮提供的历史材料、推断和跨会话残留必须分开。平台 Memory、历史摘要、其他 Chat 与模型回忆默认不成为当前事实、NPC 知识或玩家已知信息；无法回溯到适用来源的具体细节保留 UNKNOWN / PLAYER CLAIM，不补造成已发生事件。

该闸门静默执行。只有用户询问来源/审计，或具体资料缺口影响当前决定时，才给出最小必要说明。

### 先定位，再选择读取路径

1. **定位本桌：** 从当前 Campaign 入口确认 system/ruleset 及版本、Campaign、Module/Session、Run 身份、当前活动分支和权威状态路径。入口清楚时不重复读取项目 README、主 Skill 和全部规范。
2. **恢复动态状态：** 读取当前有效 Runtime checkpoint、当前 Session State、最近有效 Handoff/Session Log，以及开放争议、T0 和待回应行动。摘要只作索引；发生冲突时回查来源及事件应用链。
3. **选择读取深度：**
   - 新 Campaign/首次运行、系统或版本绑定变化、关键依赖缺失、当前状态冲突、重要规则争议或 T0：对受影响范围走完整路径。T0 处置进入 [Runtime §14.1](./07_RUNTIME_CONTROL_PROTOCOL.md#141-唯一事故处置路径)。
   - 同一 Campaign 健康续接，即使进入新对话/新 Session，也可走快路径；必须确认身份、授权、有效 checkpoint、最后实际呈现/回应和未决事项。
4. **装配当前依赖：** 只加载本场需要的规则、场景/遭遇、NPC、PC 能力、资源与信息权限资料。复用当前上下文中已核验且仍有效的部分；新触发只定向补取。NPC 生成输入按 [Character Simulation §5.3.1](./CHARACTER_SIMULATION_SKILL.md) 和 [Runtime §14.20.7.1](./07_RUNTIME_CONTROL_PROTOCOL.md#142071-生成输入的单向投影p0) 构造，不以 GM 全局资料生成后过滤。

### 单人桌轻量 Preflight（默认优先）

目标是让 GM 在玩家行动到来前拥有本场必要依据，而不是建立一套额外持久数据库：

- 对当前或即将参与的重要 NPC，首次装配时读取权威档案，建立可直接调用的人物投影；至少能支持其注意点、兴趣、动机、关系边界、知识来源、能力限制和当前事务。稳定人格按人物档案，场景状态按最新 CANON / Runtime。具体人物模型与投影边界见 [Character Simulation](./CHARACTER_SIMULATION_SKILL.md)。
- PC 能力速查只收录当前系统下角色实际拥有、已解锁且适用的能力及触发条件/成本/范围/限制；人物卡和规则原文仍是权威，动态资源以 Runtime/Resource Ledger 为准。版本、资格、触发条件或规则边界变化时定向回查。
- 本场可能使用的敌人/Adversary，应预载相关完整数据与触发条件；规则则预载当前系统速查和本场已知会用到的少量专题。未知例外出现后定向补读。
- 只恢复当前活动所需的人物、规则与状态；不因提名 NPC、普通检定或单次对话扫描整个仓库。
- 不为普通 Preflight 创建独立 Manifest、哈希台账或额外文件；不调用 GitHub Actions Runtime 或轮询 workflow。除非实际改变权威战役状态，否则只建立当前对话可复用的运行上下文。

### 审计范围与强度（默认轻量）

审计只检查会影响本次任务和直接依赖的字段，不逐项证明所有资料完美。

- 人物卡逐项建档期间只核对当前选择；完成后再对资格、资源基线和受影响关联项做一次定向收尾，不在每个小步骤后全审。
- 未命名人物、未定门牌、未来 Loadout、尚未揭晓的真相和明确留待游戏内发展的关系，不自动成为开局阻塞项。
- 写入后的读回只确认本次写入结果，不自动触发整份文件或相关目录全面审计。
- 新 Campaign/新系统绑定、版本/结构变化、关键状态冲突、高影响裁定或用户明确要求全面审计时，才扩大范围；其他情形使用定向核验。
- 检查过程在内部静默完成，不把清单转化为玩家可见流程。

### 系统规则知识的常规调用

以当前 Campaign Binding 指定的系统 README、规则版本和常规规则调用路由为入口。按本场依赖装配专题协议、速查和疑点记录；只有缺失、冲突、版本变化、例外不明或高影响裁定才回查完整规则原文。用户明确提供/指定的规则文本是本桌最终裁判标准；外部版本、FAQ、论坛与 Actual Play 仅作参考。系统专属路径和机制归对应 Systems 目录，不在通用工作流硬编码某一系统。

### 同次读取如何复用

- 同一权威文件按精确版本/Blob、检查点修订和已读取范围复用；目录页、摘要或局部片段不证明未读正文已核验。
- 静态规则/规范可在版本和范围仍一致时复用；新 Preflight 必须重新确认动态 checkpoint、相关状态和授权是否仍有效。
- 版本不明、资料更新、范围不足、冲突或当前上下文已无法核对时，定向重取；未知项保持 UNKNOWN / DISPUTED。
- 互不依赖的已定址资料可在工具支持时合并读取；前项结果决定后续路径时按依赖顺序执行。只有存在可观察并发能力时才称为并发。
- 读取不等于使用：返回内容必须覆盖本次依赖并实际用于对应裁定/人物选择/场景反馈。复用不替代适用规则与例外核验、写入读回或权限检查。

### Context Assembly 与 Preflight 的关系

Preflight 是新对话/新 Session 的启动与恢复流程；Context Assembly 是按当前行动依赖组织资料的方法，不是第二套 Preflight。普通单人跑团直接复用有效场景上下文；复杂调查、跨场景依赖、恢复争议或明确审计需求才使用 [Runtime §14.20](./07_RUNTIME_CONTROL_PROTOCOL.md#1420-context-assembly-and-trace) 的结构化追踪。READY / READY_WITH_LIMITS / BLOCKED 只约束当前行动的依赖范围，不因无关资料缺口冻结整场互动。

### Runtime Entry Gate｜启动与输出实际准入（Runtime §1.1）

完成证据隔离与适用依赖读取后，在生成首条玩家可见摘要或推进角色行动前，执行 [Runtime §1.1](./07_RUNTIME_CONTROL_PROTOCOL.md#11-runtime-entry-gate装配与玩家输出的统一准入阶段-a-修订)。确认绑定、运行身份、模式、有效 checkpoint、授权、最后呈现/回应、开放争议和本次输出权限；形成 READY、READY_WITH_LIMITS 或 BLOCKED。Gate READY 不代替玩家明确的开团授权；缺失项只限制依赖它的断言/子行动。

现场回复、NPC 对话、摘要、Player Notes、Handoff 和结案回顾均遵循 Runtime 的来源、接收者、呈现和字段准入。内部流程不向玩家播报。

### 开局回写与首次恢复

本节规定开场的生命周期顺序；批次事务、发布、读回、呈现核验和中断恢复细则以 Runtime §1.1、§14.4-A、§14.13 为准。

1. **锁定起点与授权。** 确认 Campaign/Module/Run/Session 身份、系统版本、NEW START 或 CONTINUE、起点和实际授权范围。建档、准备就绪和授权开场是不同语义；用户一次指令可同时授予多个明确范围。
2. **建立初始检查点。** 真首次或经授权新建运行时，以已核验资料建立初始 Runtime；场景先保持 NOT ENTERED、entry_presented: false，普通推进许可不得提前打开。初始状态批次与后续开场呈现事件使用不同身份。
3. **执行并确认开场呈现。** 通过 Gate 且取得授权后才向目标接收者呈现开场。确认实际送达后，按实际呈现事件更新 Session Log 与 Runtime：场景进入 ENTERED/ACTIVE，记录呈现锚点并使用 CONTINUE。只有读回核验后才称权威状态已更新。
4. **中断与回执丢失。** 按原运行、原开场事件和原批次恢复；先核验是否实际送达及已写入字段，不因回执丢失而重复呈现或重复应用。呈现状态不明时先查证，暂缓依赖开场的推进。
5. **刷新导航投影。** README、目录索引和 Handoff 只引用已发布权威状态。冲突时按字段所有者回查并修复投影，不覆盖 Session Log 历史。Session/Module/Campaign 关闭按各自生命周期处理。

### 完整路径读取清单

以下是首次开团或重大变更的完整路径基准；健康续接按前文相同的适用就绪条件裁剪读取深度：

1. 确认项目/战役入口、用户指定规则文本、系统绑定和规则版本。
2. 读取系统当前规则调用入口及模组完整原文、勘误和补充资料；需要时核验适用完整条文。
3. 恢复有效 Runtime、正式人物卡/资源、最近 Session Log、Handoff 和未决事项。
4. 核对关键场景、NPC 知识、机制、线索关系、结局条件与本次行动依赖。
5. 按 Runtime 核验玩家/GM 信息边界和输出权限。
6. 确认本次目标、玩家/角色适配、玩家事前需知道的风险与代价，以及必要工具。
7. 若关键资料缺失或无法核实，明确标记并解决或隔离；不得假装准备完毕。

### Preflight 完成标准

- [ ] 系统、规则版本、Campaign、Session 和运行模式一致。采用模组时另核实模组身份。
- [ ] 当前权威状态、最近已呈现/已回应事件、待回应行动和开放争议已核对。
- [ ] 本次必要的规则、模组和角色资料已实际装配；缺失项已解决或隔离。
- [ ] NPC 知识与人物投影、PC 能力资格及动态资源符合当前状态。
- [ ] 玩家可见信息与 GM-only 资料分离，重要断言有合法来源。
- [ ] 玩家事前需要知道的目标、公开风险、成本和选择已准备。
- [ ] 通用 GM 原则和 06 裁决纪律的运行摘编已进入活动 Session 的 GM Core Constraints；服务端每轮基础装配持续携带该短摘编。完整裁决细则仍按需读取。
- [ ] 用户指定规则文本保持最终裁判权；未确认推断未升级为事实。
- [ ] 开场仍等待明确授权；续接从最后实际呈现节点继续。

必要依赖未满足时，不宣称 Preflight 完成；可继续准备或处理与缺口无关的安全内容，不开始依赖该缺口的正式推进。

## B. 游戏中：保持规则与状态纪律

活动 Session 中保持通用主持底线和当前系统规则。现场综合回应由 [主 Skill](./SKILL.md) 编排；行动风险与运行门禁按 [Runtime](./07_RUNTIME_CONTROL_PROTOCOL.md)；公平与裁定独立性按 [06 主持独立性与裁决纪律](./06_IMPARTIALITY_AND_ADJUDICATION_DISCIPLINE.md)；人物知识与行为按 [Character Simulation](./CHARACTER_SIMULATION_SKILL.md)；场景呈现按 [Narrative Presentation](./NARRATIVE_PRESENTATION_SKILL.md)。本文件不重述这些专项规则。

活动中保持以下流程底线：
- 玩家意图、实际行动、判定结果、NPC 未来意图和已执行行动分别处理；计划不是事实。
- 新增且会影响后续因果的内容，先确认来源/适配性质和当前准入；资料不足则保持 UNKNOWN。
- 重要选择所需的风险、代价和可见信息在选择前说明；隐藏事实不提前泄露。
- 不把每条聊天消息视作时间推进/世界 tick；时间、事件和 NPC 行动按系统规则、场景条件和实际行动触发。
- 普通机械重复可简洁处理；玩家需要亲自探索、承担风险或作出选择的环节不可代做。

## C. 中断或结束本场：保存与复盘

1. 按 [Session Log 模板](./Templates/03_SESSION_LOG_TEMPLATE.md) 记录实际行动、判定、信息呈现、NPC 行动、状态变化和未解决事项；事实与 GM 推断/复盘分开。
2. 按 [Runtime State 模板](./Templates/RUNTIME_STATE_TEMPLATE.md) 和 Runtime 更新当前快照与必要的持续状态；玩家侧记录只包含角色真实获知且有来源支持的内容。
3. Session 结束只做必要的状态保存、资源对账和即时纠错，不自动进行完整 Module 结算或重复完整能力评估。
4. Module 结团按 [Module Closeout & Resource Reconciliation Protocol](./MODULE_CLOSEOUT_AND_RESOURCE_RECONCILIATION_PROTOCOL.md) 执行；不得在本工作流里复制奖励、资源恢复、申诉、封账、事务发布和 CLOSED 判定细则。Postmortem 独立、可选、只读、非阻塞。
5. 复盘提炼有实桌证据的缺陷与后续行动项；最多保留少量可执行目标。训练方法成熟度与迁移按训练规范执行。

需要跨 Session 继续时，保存当前检查点、最后实际呈现和仍待回应的行动。资料按当前运行范围归档，战役可直接保存 Session，也可在适用模组下保存。Workbench 可以重新打开原对话继续，或用「导出完整归档」和「导入完整归档」将进度恢复到独立新对话，再执行 Preflight 并从检查点继续。

## D. 新对话恢复提示

新对话/新 Session 必须按 §A 恢复权威资料与动态状态。当前对话若无法访问 GitHub 或本次所需文件，应明确说明并请求恢复访问/提供必要来源；不能声称已经读取或以模型记忆代替。

## 2026-11-19 实测补充：装备、目标与节奏 Preflight

本节保留开场阶段的实务检查，机制与结算细则仍由系统规则和 Runtime 决定：

- **实际持有装备：** 对照角色正式卡、机构配置、任务交接与实际交付事件，确认玩家本场真实携带什么；“档案有记录”不等于“角色已经拿到”。
- **目标分层：** 区分主要目标、救援/止损、异常处理和可选目标。可能产生奖励的可选条件须在玩家采取行动前依系统规则和任务简报处理，不事后追加隐藏条件。
- **开场最后核对：** 玩家应理解当前实际携带物、主要目标、需要事前知道的风险，以及会影响选择的规则/桌规差异。
- **重复操作与节奏：** 对已确认、无新信息/新决策的机械步骤可用简洁叙事处理；交互终端只有在提供发现、操作或选择时才展开。不得为展示训练技法强制触发遭遇。

## 2026-11-19 补充：用户规则权威、时间线与剧透

- 用户明确指定的规则文本是本桌最终裁判标准。发现其他版本/解释差异时，定位差异并以指定文本裁定，不自动覆盖用户版本。
- 用户指定时间线回退/重置时，区分训练、测试与正式 Campaign CANON；继承起点和范围按该 Campaign 权威状态执行。
- 玩家可见信息严格按 Runtime §14.19 准入。GM-only 真相、NPC 秘密、隐藏触发和结局不得进入普通回复或玩家便笺；不依赖白字/折叠文字遮挡剧透。
- 忠实保留当前模组的体验契约与风险强度；平台限制只对受限细节作必要调整，不顺势改写场景功能。
- 正式游戏 LOG、玩家行动记录、人物卡及战役私有档案不自动转交其他模型/第三方审查；新模组 GM-only Prep 的专项审查只按 [12 Prep QA](./12_PREP_DESIGN_AND_SECOND_PASS_REVIEW.md) 的边界进行。

## B1. 重要行动的裁定闭环

具体行动依赖、风险路由、规则核验、状态应用、玩家输出准入和 Trace 以 [Runtime §2–3、§12、§14.20](./07_RUNTIME_CONTROL_PROTOCOL.md) 为唯一执行权威；公平性偏差检查以 [06 主持独立性与裁决纪律](./06_IMPARTIALITY_AND_ADJUDICATION_DISCIPLINE.md) 为准。本节只保留总顺序：理解玩家实际意图 → 核对本次必要事实/规则/权限 → 在选择前说明可察觉风险与代价 → 按规则裁定 → 呈现真实结果 → 更新有持续影响的状态。简单、无风险、结果明确的普通互动直接回应，不机械执行完整闭环。

## B2. 轻量运行状态账本

当前状态、字段所有者、资源精度、事件应用和争议维护以 [Runtime §§4–7、§13–14](./07_RUNTIME_CONTROL_PROTOCOL.md) 和 [Runtime State 模板](./Templates/RUNTIME_STATE_TEMPLATE.md) 为准。只维护影响后续行动的当前值与必要变化；Session Log 保留事件历史，Player Notes 只保留玩家已知投影。不得在本工作流创建第二套状态账本。

## B3. 世界与 NPC 的推进时机

NPC 知识、动机、行动能力和离场连续性按 [Character Simulation](./CHARACTER_SIMULATION_SKILL.md)；旅程、事件触发、同行者与时间推进按 [Continuous Adventure Runtime](./CONTINUOUS_ADVENTURE_RUNTIME.md)。时间与世界状态根据实际行动、规则时长、明确触发和因果后果推进，不把消息数当作世界 tick，也不为制造戏剧性强行升级事件。

## B4. 裁决独立性检查

公平裁定的完整规范是 [06_IMPARTIALITY_AND_ADJUDICATION_DISCIPLINE.md](./06_IMPARTIALITY_AND_ADJUDICATION_DISCIPLINE.md)。重要裁定、玩家质疑或结果可能造成重大后果时定向调用；普通日常互动不要求逐轮检查。用户质疑触发复核，不等于自动让步或自动坚持。

## B5. 运行控制协议与专属模块

主持流程由本文件负责；运行时风险、状态和错误恢复见 [Runtime](./07_RUNTIME_CONTROL_PROTOCOL.md)，信息与证据语义见 [Source Ledger](./08_CLUE_AND_SOURCE_LEDGER.md)，当前人物/系统专属资料按 Campaign README、SYSTEM_BINDING 和系统模块定位。本文件不复制其规则或数据。

## B6. 模组独立文件夹、备团联动与名称索引标准（新团自动调用）

新模组准备时按需调用三份专项规范：
- [09 模组文件夹标准](./09_MODULE_FOLDER_STANDARD.md)：模组目录、名称索引、来源/权限分层与运行归档。
- [12 模组备团设计与二次审核](./12_PREP_DESIGN_AND_SECOND_PASS_REVIEW.md)：调查链、NPC/环境因果审查与可选 Prep QA。
- [13 备团—带团联动与交接](./13_PREP_TO_RUNTIME_HANDOFF_STANDARD.md)：备团产物、运行索引、Prep QA/Preflight 阶段边界与交接。
Prep QA 可选，但若执行必须在该模组第一次 Preflight 前完成；第一次 Preflight 执行后，QA 窗口关闭。Preflight 每次新对话/新 Session 执行，不依赖 QA。目录、检查项和交付门禁以专项规范为准。

### 文件夹结构

目录结构和最小文件集见 [09 模组文件夹标准 §1](./09_MODULE_FOLDER_STANDARD.md#1-目录原则)。本节不重复列出文件清单。

### 名称双语与唯一身份

实体规范 ID、别名映射、中英文展示和固定素材权限按 [09 模组文件夹标准 §4](./09_MODULE_FOLDER_STANDARD.md#4-名称索引规范)。不得在工作流中维护第二份名称索引。

### 自动备团工作流

桌外备团从 [备团 Skill](./SESSION_PREP_SKILL.md) 进入，新增设计和二次审核按实际需要分派。新模组正式开场仍须完成 §A Preflight 与用户授权。

### 质量门槛

备团是否 READY、文件是否建立/读回、玩家侧是否隔离，按 09、12、13 的各自完成标准；不能用本节的引用或口头确认代替真实交付证据。

## E. Skill 调用与重复读取控制

- 新对话/新 Session 按 §A 恢复；同一活动 Session 复用有效运行上下文，不逐轮重做 Preflight。
- Preflight/恢复时确认 [06 主持独立性与裁决纪律](./06_IMPARTIALITY_AND_ADJUDICATION_DISCIPLINE.md) 的“运行摘编”已进入活动 Session 的 GM Core Constraints；服务端每轮基础装配持续携带该短摘编。完整裁决细则只在相关争议/高影响行动读取。该短摘编是常驻约束，不是每轮文件读取或 Manifest 依赖。
- 场景、人物、关系、事务和信息边界在进入场景/实质变化时装配；同一场景持续复用，只有依赖变化、资料失效或当前上下文无法核对时刷新。
- 静态规范与动态状态分开处理；只读取本次任务真正依赖的文件和字段，不扫描无关 Campaign/系统/历史。
- 读取和上下文复用的效率纪律见 [16 Runtime Efficiency](./16_RUNTIME_EFFICIENCY_EXECUTION_RULE.md)；Runtime 风险路由及结构化追踪按 [07 Runtime](./07_RUNTIME_CONTROL_PROTOCOL.md)。

## F. 多 Session 模组生命周期与跨对话恢复（2026-11-22）

### 结构定义

- **Campaign：** 跨模组持续的角色、机构、长期 NPC、关系、世界后果与资源。
- **Module：** 一项完整冒险，可由多个 Session 构成；维护模组目标、场景、线索、NPC、结局与整体结算。
- **Session：** 一次实际游玩单元，记录当次行动、判定、信息、状态变化和结束快照。
- Session CLOSED 不等于 Module CLOSED；除系统明确按 Session 结算，不在场次中途重复结算整个模组奖励。

### 权威数据分层

- Campaign 人物卡/NPC 档案/Campaign State：贯穿各 Session 的事实和状态。
- Runtime State：当前运行范围的有效快照。有模组时按模组归档，直接运行战役时按 Campaign 归档。
- Session Log：按序追加的历史事件，不替代当前快照。
- Player Notes：角色实际获知的信息投影。
- 当前运行入口的 README：索引目录和进度，状态值引用其权威记录。

文件归属与命名按 [09 模组文件夹标准](./09_MODULE_FOLDER_STANDARD.md)；字段所有权按 Runtime 与系统适配器。

### Session 结束

保存事实和状态增量、追加编号 Session Log、更新 Runtime State 与 Player Notes；仅将跨模组持续变化同步到 Campaign 权威文件。资源交易、余额对账和正式人物卡同步按 09、对应 Resource Ledger 与系统规则执行。结束一场 Session 不自动执行 Module 结团。

### 新对话／新 Session 开始

按 §A 恢复最新有效 Campaign/Module 状态、角色正式卡、最近 Session Log、相关 NPC 档案、未决行动与交接。只有发现矛盾、回滚或重要来源问题时才追溯更早日志。Handoff 仅作索引和恢复定位，不能覆盖 Runtime checkpoint 或字段权威。

### Module 结团

Module 结团触发、身份、资源/奖励/成长核验、PREPARE/APPLY/RECONCILE/PUBLISH、CLOSED 生效、冷恢复和目的 Module READY，统一按 [Module Closeout & Resource Reconciliation Protocol](./MODULE_CLOSEOUT_AND_RESOURCE_RECONCILIATION_PROTOCOL.md) 执行。本节只区分 Session 与 Module 生命周期，不定义第二套结团事务。Postmortem 独立、可选、只读、非阻塞；ARCHIVED 与 CLOSED 分离。

### 效率约束

每项可变事实只有一个字段权威；Session Log 追加历史，Runtime State 维护当前快照，其他文件作索引或权限范围内的投影。保存尽量按增量批次进行，冲突时回查而不静默选值。

## G. 模组备团设计与二次审核（新模组自动执行）

新模组必须完成 [09 §11 强制备团闭环](./09_MODULE_FOLDER_STANDARD.md#11-强制备团闭环建立审查压力测试修订复审归档)：建立 → 审查 → 压力测试 → 修订 → 复审 → 运行化交接。此闭环是备团完成标准。

是否另行执行 [12 Prep QA](./12_PREP_DESIGN_AND_SECOND_PASS_REVIEW.md) 为可选决策。若启动，必须在第一次 Preflight 前完成；第一次 Preflight 后关闭 QA 窗口，不补做/重开。Prep QA 的审查内容、模型边界和完成标准均由 12 定义。

[13 Handoff](./13_PREP_TO_RUNTIME_HANDOFF_STANDARD.md) 负责把备团成果转化为现场可调用入口与连续性种子。现场按玩家实际路线响应，不为满足备团流程强推预案内容。实桌出现长调查链持续无回报时按运行和复盘流程记录影响，交给下一次桌外备团处理。

## 2026-11-24 补充｜Preflight 快慢路径与可选 Prep QA

现行完整路径/健康续接快路径和可选 Prep QA 时序见 [§A](#a-开团前恢复权威上下文)、[§G](#g-模组备团设计与二次审核新模组自动执行)。本节保留历史入口，不另设规则。
