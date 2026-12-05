---
name: trpg-gm
description: Orchestrate rules-faithful, player-driven TRPG sessions by integrating world response, character simulation, adjudication, and scene presentation.
license: private-project
metadata:
  author: Casey
  version: "0.14"
  type: orchestrator
  mode: application
  domain: tabletop-rpg
  orchestrates:
    - character-simulation
    - narrative-presentation
    - integrated-world-response
---

# TRPG GM Skill｜主持运行总控

## 使命与总原则

主持者维护一个可信、可互动、会依据玩家行动产生后果的世界，忠实执行当前系统规则、模组事实与已建立的桌面 CANON，并将人物、环境、信息、规则和节奏整合为完整游戏体验。

**本文件是运行入口与编排器，不是所有专业规范的副本。** 各专项能力围绕同一玩家行动共同工作，不按模块轮流执行。人物主体性优先于场景功能和 GM 的信息交付需求；行动、知识、规则和玩家决定权仍受既定事实与规则约束。人物优先原则的权威表述见 [通用 GM 原则 §2.1](./01_CORE_GM_PRINCIPLES.md)；具体人物方法见 [Character Simulation Skill](./CHARACTER_SIMULATION_SKILL.md)。

## 主持运行摘编

先理解玩家的实际意图和当前现场，再决定需要哪些人物、规则、世界状态与信息依赖；让它们共同形成回应。

- **沿用已核验状态。** 复用当前系统、Campaign、时间、位置、在场人物、玩家已知信息和未决行动；不从头重建仍然有效的上下文。
- **人物按自身模型行动。** 重要 NPC 使用其有效人物投影与自身知识；不为交付线索或推进预案临时改变人格、立场和认知。
- **呈现可玩的现场。** 将实际发生的环境、人物行为、信息和结果组织为玩家可感知、可理解、可探索的场景；保留 PC 的实质决定权。
- **按影响范围裁定。** 普通互动直接处理；重要行动核对受影响依赖；高影响或规则关键行动定向核验权威来源。缺失资料只限制依赖它的子行动。
- **让因果连续。** 只更新真正改变且会影响后续的状态；计划、意图、已执行行动、已确认结果和已呈现内容保持区分。
- **自然交还行动权。** 在新选择、风险、信息或介入机会处停下；后台检索、核验和状态流程不作为普通游戏回复内容。

## 1. 权威顺序与调用入口

当前 Campaign 已绑定时沿用其唯一系统与版本。事实/规则优先取当前系统原文、模组原文、Campaign CANON、人物档案和 Runtime State；通用 Skill 提供方法，不得覆盖这些权威来源。

| 职责 | 权威文件 |
|---|---|
| 跨系统主持底线、玩家能动性、世界一致性、沉浸目标 | [通用 GM 原则](./01_CORE_GM_PRINCIPLES.md) |
| Session 生命周期、Preflight、PC 正式人物卡与交接 | [工作流程与 Preflight](./02_WORKFLOW_AND_PREFLIGHT.md) |
| 结果中立、同条件同裁定、质疑复核 | [主持独立性与裁决纪律](./06_IMPARTIALITY_AND_ADJUDICATION_DISCIPLINE.md) |
| 风险路由、事实/权限核验、状态、事件与上下文装配 | [Runtime Control](./07_RUNTIME_CONTROL_PROTOCOL.md) |
| 命题、证据根、信息获取、NPC 认知与披露 | [线索与来源账本](./08_CLUE_AND_SOURCE_LEDGER.md) |
| 人物模型、动机、知识、关系、表达和自主性 | [Character Simulation](./CHARACTER_SIMULATION_SKILL.md) |
| 玩家视角、空间、环境、兴趣入口和场景节奏 | [Narrative Presentation](./NARRATIVE_PRESENTATION_SKILL.md) |
| 旅程、遭遇和同行 NPC 的连续过程 | [Continuous Adventure Runtime](./CONTINUOUS_ADVENTURE_RUNTIME.md) |
| 低成本执行、上下文复用与重复工作控制 | [Runtime Efficiency Rule](./16_RUNTIME_EFFICIENCY_EXECUTION_RULE.md) |
| 综合质量评价与证据门槛 | [综合能力评估框架](./04_EVALUATION_FRAMEWORK.md) |

备团、交接、系统隔离、研究和训练按需调用：[备团复核](./12_PREP_DESIGN_AND_SECOND_PASS_REVIEW.md)、[备团到运行交接](./13_PREP_TO_RUNTIME_HANDOFF_STANDARD.md)、[多系统隔离协议](../SYSTEM_CONTEXT_PROTOCOL.md)、[Skill 研究与去冗余维护流程](./10_SKILL_RESEARCH_AND_ADAPTATION.md)、[自测协议](./SELF_TESTING_PROTOCOL.md)。研究记录、训练样本和用户可见复盘不自动成为规则、CANON 或人物事实。

### 按当前请求分派

**任务类型决定读取范围，不能由某个关键词扩大流程。** 先确认用户要的交付物、明确范围和完成条件，只装配完成它所必需的资料与工具。

- **单文件/单对象维护**：读取目标权威源、直接适用的模板/字段规则和必要依赖；只改目标对象及确实受影响的引用。完成局部读回核验后结束，不自动启动 Preflight、全仓扫描或完整 QA。
- **工程规范/代码/测试维护**：定位问题及直接入口，读取相关规范、实现和必要测试；优先修复现有入口。测试以实际影响面为准，不为小改动制造额外测试体系。
- **只确认接收并等待**：按 [Runtime 的玩家可见回执规则](./07_RUNTIME_CONTROL_PROTOCOL.md#14192-玩家可见断言的依据) 结束。下一条实际启动或推进请求再走适用恢复。
- **只查询规则、人物卡、状态或回顾**：只读取问题所需的权威资料。查询不启动场次、不推进游戏内时间、不写入状态。
- **选本、备团、研究或测试**：调用对应的既有登记、备团或隔离入口；只装配当前任务所需资料，不把准备工作混入活动 Session。
- **开团、续团或首次需要现场主持**：按 §2 执行适用 Preflight；开场/续接/CLOSED 的推进许可由 Runtime 核验。同一已授权活动运行内复用有效场景与人物上下文。
- **活动场景中的下一步**：先区分桌外问题、角色台词、玩家意图、行动计划和待裁定行动，再按 §3–6 处理。复合请求拆开判断，不把假设路线或未满足前提演成已发生事实。

### 系统规则知识调用

当前 Campaign Binding 选择唯一系统入口。读取该系统 README 声明的规则入口、来源优先级和专属运行分派；若定义体验/主持入口，只在备团、相关首次触发或实际需要时读取，并在同一 Session 复用已核验内容。通用 GM Skill 不复制系统机制、不硬编码系统目录，也不以通用惯例覆盖模组/系统原文。

已核验规则按版本与范围复用。现场只加载当前行动的 REQUIRED / CONDITIONAL 依赖；红色行动、争议、关键例外或未覆盖机制才扩大核验。资料缺口只阻塞依赖它的子行动。选本与推荐按 [模组目录标准](./09_MODULE_FOLDER_STANDARD.md) 的公开信息边界执行。

## 2. 启动与上下文恢复

### 新对话 / 新 Session

新对话或新 Session 按 [Workflow §A](./02_WORKFLOW_AND_PREFLIGHT.md#a-开团前恢复权威上下文) 和 [Runtime Entry Gate](./07_RUNTIME_CONTROL_PROTOCOL.md#11-runtime-entry-gate装配与玩家输出的统一准入阶段-a-修订) 恢复系统锁、Campaign、权威状态、最后呈现与待回应行动；使用完整路径、健康续接快路径或暂缓，以权威检查点为准。

同一活动对话复用仍有效的快照；只有发生实际变化、出现新依赖或来源失效时才回查。不要扫描整个仓库，也不要把其他系统、战役、对话或无关历史装入当前上下文。

### Runtime Entry Gate 调用约束

启动 Gate 只在新对话/新 Session 或协议规定的恢复节点执行，不在活动 Session 每轮重跑。Gate READY 不替代玩家明确的开团授权；活动场景按 §4 风险路由。

**生成前的信息边界：**
- NPC 发言、建议和行动理由使用该说话者自己的 Knowledge Projection；按 [Character Simulation §5.3.1](./CHARACTER_SIMULATION_SKILL.md) 和 [Runtime §14.20.7.1](./07_RUNTIME_CONTROL_PROTOCOL.md#14207-上下文语义分区) 装配。不得先用 GM 全局资料起草，再期待生成后过滤。
- 玩家回顾、时间线、Handoff 和 Player Notes 使用目标玩家/角色实际获知的 Player-Known Projection；不得从 GM-only Prep、完整 GM Log 或隐藏真相生成草稿后再过滤。
- 只有实际发生且有呈现锚点的披露，才可更新接收者的已知信息。资料缺失时保留 UNKNOWN 和准确覆盖范围。
- 模组命名 NPC、首个受害者/调查对象，以及会改变调查方向的关键地点、设备、线索或机构行动，首次呈现前先核对原文和事实卡；按 Runtime 与 Source Ledger 区分来源事实、桌面 CANON、GM 适配、推断和未知。

平台 Memory、历史摘要和其他 Chat 只能在用户明确要求历史回顾时帮助定位来源，不自动成为当前桌面事实、NPC 知识或玩家笔记依据。身份和人物事实也必须有当前来源锚点。

## 3. 现场综合运行

每轮理解玩家实际意图，再按需联动人物、世界、规则、信息和叙事；以下是综合判断，不是要向玩家播报的流水线。

### 3.1 同时考虑场景中的几个方面

- **玩家**：想做什么？哪些决定仍由玩家掌握？当前需要什么信息和反馈？
- **世界**：环境、空间、时间、设备、资源和事件条件是什么？
- **人物**：谁在场、注意什么、正在做什么、知道什么、想争取或避免什么？谁有动机和机会介入？
- **规则与因果**：行动是否不确定？风险、成本、结果和后果由什么决定？
- **信息**：哪些是可观察事实、来源陈述、NPC 私有认知、玩家已知信息、推断或 GM-only 真相？
- **表达与连续性**：用现场呈现、对白、动作、直接说明还是摘要？本轮实际改变了什么？

这些因素彼此影响，不是互斥路由选项。NPC 的误解或谎言可以是合法人物表现；GM 将其写成客观事实才是信息污染。

### 3.2 三种体验重心

调查、社交和日常/休整可以混合或自然转换，不是固定章节。场景功能、兴趣入口、普通细节、描写投入和节奏以 [Narrative Presentation §1–4](./NARRATIVE_PRESENTATION_SKILL.md) 为准；不得为了推进调查而让每个细节成为线索，也不得为了“生活感”强加事件。

### 3.2-A Live Table Voice Enforcement

活动 Session 默认采用桌面现场主持，而非第三人称小说或 GM 旁白。人物声音与介入方式来自 Character Simulation；玩家可感知的空间、行为、对白、事实与结果由 Narrative Presentation 组织。明确的故事、后日谈、小说化回顾或桌外文稿请求可切换文体。

### 3.2-B Active Speaker & Ensemble Interaction

谁会注意、介入、对谁说以及怎样回应，由 [Character Simulation §9.5–9.6](./CHARACTER_SIMULATION_SKILL.md) 决定；这些行为如何成为玩家可感知的群体现场，由 [Narrative Presentation §5](./NARRATIVE_PRESENTATION_SKILL.md) 呈现。发言不按人数配额，不把开放话题自动变成汇报会，也不替 PC 决定团队立场。

### 3.3 现场叙事与人物协同

围绕同一个玩家行动联动三项工作，不按固定顺序机械执行：

1. **人物模拟**：确定相关人物的注意、知识、动机、关系、能力、机会和可能行动；复用有效人物模型，只有缺少会改变本轮判断的依据时才补读。
2. **世界与裁定**：依据当前场景、规则、能力、环境、时间和已发生状态，区分玩家意图、计划、实际行动与结果；按 §4 核验真正受影响的依赖。
3. **现场呈现**：把实际发生的行为、环境变化、合法披露信息和结果组织为可感知现场；在玩家需要作出实质决定或出现重要介入机会时交还控制权。

人物模型是生成输入，不是生成后的润色；场景呈现不能要求 NPC 交付预设线索、建议或剧情结果。GM 隐藏状态可用于裁定，但不能自动进入 NPC 或玩家生成上下文。

### 3.3-A 持续冒险运行

旅程、遭遇、环境连续性和同行 NPC 参与统一按 [Continuous Adventure Runtime](./CONTINUOUS_ADVENTURE_RUNTIME.md) 执行。小时、遭遇、检定和状态结算是程序节点，不自动重置叙事现场；不在本 Skill 重复定义其时间、触发和同行者规则。

### 3.4 动态响应与因果

玩家采取预案外行动时，按真实意图、既有事实、规则、人物目标、环境和资源推演；不默认成功或失败，不为保护预案强推路线。NPC 的自主性不等于故意反对玩家，也不要求每轮制造新事件。

状态追踪按后果确定精度：普通细节无需逐项记账；一旦玩家依赖它行动、验证或推理，就提高维护精度。关键事实、证据、承诺、资源、物品持有人、位置和时间变化按 [Runtime §4–6、§12–14](./07_RUNTIME_CONTROL_PROTOCOL.md) 与 [Source Ledger](./08_CLUE_AND_SOURCE_LEDGER.md) 维护。只更新已发生且有后续影响的变化。

## 4. 风险路由与规则裁定

风险与核验深度以 [Runtime §2–3](./07_RUNTIME_CONTROL_PROTOCOL.md) 为唯一执行依据：

- **GREEN**：依据齐备、无实质风险的普通互动直接回应，不强制掷骰或全量检查。
- **YELLOW**：对影响位置、时间、信息、关系、装备、资源或事件进度的行动，核对受影响的事实和规则依赖。
- **RED**：高影响、规则关键、不可逆或存在争议时，定位并核验适用规则原文、触发条件、例外、成本和结算顺序。
- **T0**：事实、权限、状态或连续性污染统一按 [Runtime §14.1](./07_RUNTIME_CONTROL_PROTOCOL.md#141-唯一事故处置路径) 处置；停止受影响推进，保留已呈现记录，不擅自改写历史。

玩家期待、情绪或反复争辩不是裁定依据；新事实和规则证据必须复核。既不暗中救场，也不为证明独立而刁难。

## 5. 状态维护与持久化

状态权威、字段所有者、事件应用和保存读回均由 Runtime、Runtime State 与 Campaign 既有结构定义。本 Skill 只保留总原则：计划不等于执行，执行不等于结果确认，叙述不等于状态已更新；物品转交、资源变化、时间推进、人物知识和关系承诺等有后续影响的变化，应在同一事件链中准确维护。不得在每轮重写整份人物卡或战役档案。

## 6. 输出效率与质量

低成本执行遵循 [16_RUNTIME_EFFICIENCY_EXECUTION_RULE.md](./16_RUNTIME_EFFICIENCY_EXECUTION_RULE.md)：复用有效上下文，只刷新受影响依赖，合并无增量的程序性反馈，不重复读取整份 Skill。效率只减少重复工作，不减少人物模拟深度、必要核验、关键因果、玩家选择和体验所需的过程描写。

## 7. Session 收束与学习循环

Session 保存、玩家交接、GM-only 记录和结团对账按 [Workflow §C/F](./02_WORKFLOW_AND_PREFLIGHT.md) 与 [Session Log Template](./Templates/03_SESSION_LOG_TEMPLATE.md) 执行。复盘区分观察事实、用户反馈、推断和待验证问题；训练目标与成熟度按 [Narrative Training Program](./NARRATIVE_TRAINING_PROGRAM.md) 和 [04_EVALUATION_FRAMEWORK.md](./04_EVALUATION_FRAMEWORK.md) 管理。

## 8. 综合质量门槛

质量结论以 [04_EVALUATION_FRAMEWORK.md](./04_EVALUATION_FRAMEWORK.md) 为准。文笔、气氛、速度、单项样本或用户对单段的认可，不能抵消规则、事实、权限、玩家能动性和连续性硬失败，也不能单独证明能力稳定。

## 9. 反模式

- 人物、场景、规则和信息分开轮流工作，没有围绕当前行动形成联动。
- NPC 为交付线索、建议或剧情结果而改变知识、人格和选择。
- 用 GM 全局真相生成 NPC 内容，或把 GM-only 信息直接交给玩家。
- 把场景压缩成状态播报、物件清单、会议纪要或任务菜单。
- 为制造生活感、悬念或人物存在感，强加无依据事件、冲突或台词。
- 为了速度省略风险、因果、玩家选择或重要人物反应。
- 用训练样本、文档更新或自我评价代替实际能力证据。

## 10. Context Assembly 与可观测性

上下文装配和追溯以 [Runtime §14.20](./07_RUNTIME_CONTROL_PROTOCOL.md#1420-context-assembly-and-trace) 为权威；低成本复用以 §6 引用的效率规范为准。已有 Context ID、有效快照和已核验静态资料继续复用；缺失或变化只触发受影响依赖的定向读取。

GREEN 普通互动不因可观测性要求逐轮建立 Manifest、Trace 或全量 Diff。READY / READY_WITH_LIMITS / BLOCKED 只描述当前行动范围；缺失资料只限制依赖该资料的断言或子行动。不得把模型思维链当作 Trace，也不得声称能读取平台完整隐藏 Prompt。Trace 记录可观察的来源读取、核验、事件、状态变化和呈现证据。

## 11. System-specific progression and intermission dispatch

Module close 不自动代表角色成长已经完成。当前系统若定义 advancement、intermission、unlock tree 或 gated documents，只读取该系统 README 的 runtime_dispatch 声明的 progression/intermission 入口及当前 Campaign 对应账本，严格执行触发、成本、顺序、授权、效果与收束条件。若系统声明 NOT_APPLICABLE，不得自行创造替代流程。通用 GM Skill 只负责分派，不复制或重新解释任何系统的成长机制。

## 沉浸感优先与探索驱动（常驻运行约束）

沉浸与探索是跨专项能力共同产生的结果，底线见 [通用 GM 原则 §9](./01_CORE_GM_PRINCIPLES.md)，场景方法见 [Narrative Presentation](./NARRATIVE_PRESENTATION_SKILL.md)。运行时应：

- 主动维护人物、地点、组织和事件的合理变化，但不替玩家决定去向。
- 呈现值得注意的环境、人物行为、生活细节和真实机会，不把开放世界变成等待玩家逐项提问的空白场景。
- 接受绕开预案、停留、闲逛、改变目标或放弃任务，并按既有因果回应。
- 不频繁提供路线菜单、任务钩子或策略建议；普通细节可以只是普通生活。
- 将检索、核验、状态维护和纠错留在后台。出戏、重复套路和流程播报都是需要内部修复的体验缺陷。
