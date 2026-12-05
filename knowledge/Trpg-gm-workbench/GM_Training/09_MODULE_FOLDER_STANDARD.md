# 模组文件夹与备团标准

> 唯一职责：定义单个 Module 的目录与文件组织、实体名称索引、模组资料来源/权限分层，以及强制备团完成标准。通用 Preflight 由 [02 Workflow](./02_WORKFLOW_AND_PREFLIGHT.md) 管理；可选 Prep QA 由 [12 Prep QA](./12_PREP_DESIGN_AND_SECOND_PASS_REVIEW.md) 管理；备团交接由 [13 Handoff](./13_PREP_TO_RUNTIME_HANDOFF_STANDARD.md) 管理；资源结团事务由 [Module Closeout](./MODULE_CLOSEOUT_AND_RESOURCE_RECONCILIATION_PROTOCOL.md) 管理。

## 运行摘编

一个 Module 使用独立目录；固定来源事实、GM 适配、运行状态和玩家投影分层保存。Name Index 是模组实体名称与规范 ID 的唯一映射。备团必须完成建立、审查、压力测试、修订、复审和归档；Prep QA 另为可选流程。动态字段只在其指定权威处维护，Handoff 和 README 不另造状态副本。

## 1. 目录原则

采用正式 Module 时，为它使用独立文件夹。模组级备团、名称索引、运行状态、Session 历史、玩家便笺、资源账本和复盘放在该目录。跨模组人物档案与 Campaign 交接留在 Campaign 层。

战役可以直接组织 Session，按实际需要在 Campaign 下安排备团素材、Session 日志、当前检查点和玩家记录。启用独立模组时再应用本文件的模组目录和生命周期。

推荐最小结构：

- README.md：模组入口、索引、生命周期投影和保密边界。
- 01_GM_PREP.md：GM-only 来源摘要、场景、线索、NPC、威胁/异常、触发、分支和结局。
- 02_NAME_INDEX.md：模组实体名称与规范 ID 的唯一映射。
- 03_RUNTIME_STATE.md：当前模组场景/状态快照，按 [Runtime State 模板](./Templates/RUNTIME_STATE_TEMPLATE.md) 维护；不复制资源流水或余额。
- 09_RESOURCE_LEDGER.md：仅当模组有跨 Session 可追踪资源或用户要求独立管理时建立；作为本模组资源流水唯一权威。
- 04_SESSION_LOG.md：实际发生的桌面事件；资源交易引用 Ledger Entry ID，不重复维护余额。
- 05_PLAYER_NOTES.md：玩家角色实际获知的信息，不含隐藏真相。
- 06_POSTMORTEM.md：模组结束后的证据、复盘与后续行动（可选）。
- 07_SOURCE_AND_RULE_CROSSCHECK.md：需要独立整理原文定位、版本、规则核验与差异时建立。

复杂模组可按需增加 NPC 卡、线索账本、地图/地点索引或遭遇表；不把所有资料堆入一个巨型文件。各文件的当前字段权威以 Runtime、Campaign 资料和系统适配器为准。

## 2. 来源与事实分层

重要内容按性质标记：

- **SOURCE**：模组/规则原文明确提供。
- **TABLE CANON**：本桌已实际发生并确认。
- **GM ADAPTATION**：为本桌人数、人物或体验所作的明确适配。
- **GM INFERENCE**：基于来源与既有事实作出的推断，不得伪装成来源事实。
- **UNKNOWN**：尚未核实，保持开放。

外部评测、论坛、Actual Play 和其他桌即兴内容可作体验参考，不得冒充模组原文或本桌 CANON。

## 3. GM-only 与玩家侧分离

- GM Prep 保存隐藏真相、线索答案、触发条件、NPC 秘密、异常动机和结局条件。
- Player Notes 只记录角色实际获知的信息及其来源、精度和必要承诺。
- 玩家简报只提供角色合理获知的任务目标、公开风险和必要操作信息。
- 混合公开/隐藏资料应拆分字段或记录；不得依靠折叠、同色文字或预览遮挡防剧透。
- 玩家文件的正文、名称、链接标题、图片和预览均按 Runtime §14.19 的接收者权限核验。

## 4. 名称索引规范

每个需持续识别的 NPC、地点、组织、阵营、关键事件、线索及关键物品建立稳定规范 ID。推荐前缀：NPC、LOC、ORG、FACTION、EVENT、CLUE、ITEM。

名称规则：

- 首次向玩家呈现使用“中文名（English Original）”；之后可用中文简称，GM 记录仍保留规范 ID。
- 中文名、英文原名、拼写变体、简称、昵称和称谓映射到同一 ID；名称变更时将旧名保留为别名，不另建身份。
- 原文未命名者使用角色称谓（English Role Label）；新增专名必须明确标为 GM ADAPTATION，不能冒充原作名称。
- 街道地址、建筑、房间、区域及系统定义的特殊场域若代表不同实体或空间层级，应分别建 ID。
- 每次正式开团前，中文名和英文名双向检索都应命中同一 ID；未确认的专名不向玩家呈现。

**道具范围：** 仅为关键任务道具、具机制意义的奖励/嘉奖道具和重要资源道具建立长期 ITEM 记录。普通可替代日用品、临时杂物和常规消耗品不进入长期库存。重要道具记录持有人、状态、规则效果与来源；弹药、充能、次数等数值只写入对应 Resource Ledger。

### 固定配图与参考图

一般选本和氛围图只是参考，不确立人物外观、重要地点布局或线索事实。正式 NPC、重要场景和线索图按对象规范 ID 绑定固定素材路径/稳定链接、适用版本与接收者范围；每种正式视图只保留一个当前权威指向。变体需先核定适用情境并保留旧版本指向。固定图缺失、无法读回或权限不明时，使用已获准的文字信息并保留待核状态；图片、标题、链接和预览均不得越过玩家已知范围。

## 5. 模组原文准备步骤

1. 核实模组名称、作者/来源、版本、完整性、勘误与可访问性。
2. 完整阅读原文并记录页码/章节/段落定位；摘要不能替代原文。
3. 建立固定事实和关键因果：场景、时间线、空间关系、调查/探索、遭遇、分支、结局与后果。
4. 为重要 NPC 整理目标、动机、能力、知识边界、资源、行动条件和与 PC 的关系；按需建立地点、威胁/现象和线索卡。
5. 按 §2 区分 SOURCE、TABLE CANON、GM ADAPTATION、GM INFERENCE 和 UNKNOWN。
6. 按当前 System Binding 的规则调用路由，核验模组实际涉及的判定、资源、伤害/压力、装备、特殊能力、奖励和结算；优先使用系统专题协议/速查，必要时回查完整规则原文。系统专属检查归对应 Systems 目录，不在本文件复述。
7. 评估时长与节奏风险，不为时长目标擅自删改原文；完成名称索引、运行状态基线、玩家便笺模板、无剧透开场材料和运行入口。

## 6. 开团前 Preflight（每次新对话/新 Session 执行）

本节是模组特有的补充项，属于 [02 Workflow §A](./02_WORKFLOW_AND_PREFLIGHT.md#a-开团前恢复权威上下文) 同一次 Preflight，不另建第二套启动流程。一般身份、状态恢复、授权、Gate 和读取深度以 02 / Runtime 为准。

- [ ] 当前模组原文、版本、勘误及本场所需章节/规则依赖已核实；不以旧摘要替代原文。
- [ ] 本场重要 NPC/遭遇的权威资料已装配；知识、目标、能力和行动条件与当前状态一致。
- [ ] 关键威胁/现象机制、触发、效果、风险提示和收束条件有对应原文或规则依据；未知项已隔离。
- [ ] 关键道具、初始持有人、资源作用域及跨 Session 限制已按正式人物卡/Resource Ledger 核对；普通日用品不做库存盘点。
- [ ] Name Index 已完成中文/英文双向检索，实体身份没有重复档案。
- [ ] GM-only 与玩家侧材料分离；玩家简报不含隐藏真相、答案、秘密触发条件或结局。
- [ ] 该模组强制备团闭环已达 §11 规定的 READY；若可选 Prep QA 被执行，其窗口已在第一次 Preflight 前关闭。
- [ ] 开团仍等待用户明确授权，不因备团或 Preflight 完成自动开始。

## 7. 运行与归档

- Session Log 追加实际发生的行动、陈述和结果；Runtime State 维护当前场景状态，不以历史日志代替最新快照。
- NPC 获得信息须有实际来源；长期 NPC 的跨模组经历、关系和状态归 Campaign 人物档案，模组文件通过规范 ID 引用。
- 模组启用 Resource Ledger 时，资源交易按对应 Entry 即时记录；Session Log 只引用 Entry ID。Session 结束的核对、人物卡边界快照和跨模组资源同步按 Resource Ledger、系统规则及 Module Closeout 执行，不在多个文件维护独立余额。
- Module 结团、最终发布、CLOSED/ARCHIVED 和目的 Module READY 按 [Module Closeout Protocol](./MODULE_CLOSEOUT_AND_RESOURCE_RECONCILIATION_PROTOCOL.md)；交接入口与批次证据按 [13 Handoff](./13_PREP_TO_RUNTIME_HANDOFF_STANDARD.md)。
- 模组结束后 Postmortem 独立、可选、只读、非阻塞；将有证据的复盘行动项带入后续工作，不把推测写成 CANON。

## 8. 验证与修订

修订只解决可复现问题或明确的维护缺陷；说明是补充、细化、修订还是替代，以及影响和回退条件。验证范围限于本次变更的权威字段、来源/权限边界、目录索引和直接依赖，不做无差别全库复读。未执行的检查不得标记通过。

## 9. 多 Session 模组结构补充（2026-11-22）

一个 Module 可由多个 Session 构成。建议使用 Sessions 子目录和编号日志；已完成 Session Log 作为历史追加保留。目录与单文件职责沿用 §1，不在本节重复列出。

### 文件职责

多 Session 仅增加 Sessions/SESSION_XX 编号历史；Session Log 追加事件，Runtime State 保持当前快照，Player Notes 为累计玩家已知投影。其余目录角色见 §1。

### NPC 归属

- 一次性/模组局部 NPC 归 Module。
- 跨模组反复出现、对机构或战役有持续影响的 NPC 归 Campaign/NPC。
- 核心长期搭档保留独立人物档案，并由 Campaign NPC 索引登记入口；不复制完整设定。
- NPC 从 Module 级升为 Campaign 级时保留原 ID 和首次出现来源，原模组索引只留引用。

### Session 生命周期

- Session 开始按 02 / Runtime 恢复正式人物卡、最新 Runtime State、最近日志及适用 Resource Ledger。
- Session 内资源交易只写 Resource Ledger；Session Log 引用 Entry ID；Runtime State 不复制余额。
- Session 结束按权威账本对账，再同步适用的人物卡边界快照；模组公共资源继续归模组账本。
- Session CLOSED 不等于 Module CLOSED；只有系统明确按 Session 结算时才执行相应结算。模组整体奖励、后续威胁/未决状态和结团归 Module Closeout 管理。

## 10. 运行状态文件与场景续接标记

每个多 Session 模组只维护一份当前有效的 Runtime State，按 [RUNTIME_STATE_TEMPLATE.md](./Templates/RUNTIME_STATE_TEMPLATE.md) 建立/更新，不在每份 Session Log 中另造当前状态格式。快照覆盖 NEW START/CONTINUE、场景进入/呈现、时间地点、在场者、最近回应/待处理行动、关键物品位置、玩家/NPC 知识和活跃事件；资源余额归 Resource Ledger。

CONTINUE 从最新有效 Runtime State 和最近 Session Log 恢复最后实际呈现节点，不重演开场。新对话、上下文重建或模型切换本身不是 NEW START。冲突按 Runtime 的事件应用证明与字段权威处理；具体恢复见 [02 Workflow §A](./02_WORKFLOW_AND_PREFLIGHT.md#a-开团前恢复权威上下文) 和 [Runtime §13](./07_RUNTIME_CONTROL_PROTOCOL.md#13-运行连续性与上下文恢复锚点)。

## 2026-11-24｜模组关闭与只读归档状态

Module 生命周期与结团发布以 [Module Closeout Protocol](./MODULE_CLOSEOUT_AND_RESOURCE_RECONCILIATION_PROTOCOL.md) 为唯一权威；本节只保留归档纪律：关闭时追加最终检查点，不覆盖旧 Session、Runtime 或 Handoff 历史。未执行计划仍标未执行，未知后续保留 UNKNOWN；不为补完整故事虚构空白过程。ARCHIVED 是归档/入口退役，不等于 CLOSED，也不改写既有事件或发布批次。

## 11. 强制备团闭环：建立—审查—压力测试—修订—复审—归档

本节是每个新 Module 的强制备团完成标准，不等同于可选 Prep QA／跨模型审查。即使跳过 Prep QA，也必须完成本节；不得把第一稿或一次自查称为 READY。

### 11.1 完整执行顺序

1. **来源与边界：** 确认模组版本、原文完整性、规则版本、Campaign 绑定、角色基线、既有跑团经历和不能继承的测试内容；已体验模组不得当作未玩新模组。
2. **第一轮建档：** 建立独立目录与最小文件集；按 §2 分层；整理地点、场景、调查链、NPC、威胁/异常、线索、分支、结局和后果。
3. **规则与数值核验：** 对照当前系统和模组原文核验适用的资源、能力触发、判定、伤害/压力、装备、特殊机制、奖励和结算；无依据数字保持 UNKNOWN。
4. **一致性审查：** 检查时间线、空间、人物动机/知识/能力、物品状态、异常因果、线索来源/获取路径、结局条件和信息权限，排除跨模组/跨系统污染。
5. **玩家路径压力测试：** 检查跳过地点、错过/拒绝 NPC、错误假设、非预设能力/顺序、分头行动、暴力/非暴力方案、撤离后返回、破坏关键物件、绕过触发、提前解决或失败等适用路线；找出软锁、单点线索依赖、无回报长支线、NPC 全知和无法收束。真正不适用的路径注明原因，不为打勾制造内容。
6. **修订：** 区分必须修复、建议优化、原作刻意保留的风险和未知缺口；改编明确标 GM ADAPTATION，不改写 SOURCE。
7. **第二轮复审：** 对修订后的完整资料重查受影响链路，并复核关键事实、规则数值、玩家权限、路线可行性和收束条件；发现问题回到修订。至少完成一轮实质修订与复审。
8. **运行化交接：** 完成 Name Index 双向检索、Runtime State 基线、玩家便笺空白模板、无剧透开场材料和快速调用入口；Handoff 按 13 执行。
9. **归档与回读：** 保存到对应 Campaign/Module 目录；回读关键文件，核对路径、链接、状态、版本、权限和交叉引用。记录轮次、范围、修订、未解决项及实际验证结果。

### 11.2 完成状态定义

- **DRAFT：** 只有第一轮草稿，不得称备团完成。
- **REVIEWED：** 已检查但未完成实质修订与复审，不得称备团完成。
- **READY：** 至少完成一轮实质修订与第二轮复审；开团必要资料可调用、关键规则/数值有来源、玩家侧无剧透、运行交接齐备。
- **READY WITH OPEN ITEMS：** 剩余项不影响公平运行、核心规则裁定、玩家选择或安全边界；明确记录限制和现场处理方式。
- **BLOCKED：** 原文、规则、角色基线或关键机制缺失，无法可靠运行；列明阻塞项，不得假装 READY。

### 11.3 对用户的汇报边界

选本、比较、推荐及备团进度默认面向玩家，只使用有出处的公开人数、时长、规则门槛、玩法倾向和无剧透提示。公开属性缺失时写 UNKNOWN，不用 GM-only Prep 补齐。用户授权阅读公开简介不等于授权读取完整模组或隐藏信息；只有用户选定模组并转入主持准备后，才按备团流程读取 GM-only 资料。备团正文、核心真相、NPC 秘密、线索答案、触发条件、遭遇解法和结局不在普通进度汇报中展示。玩家输出、链接标题、附件和预览按 Runtime §14.17 / §14.19 核验。

### 11.4 反形式主义

- 审查与压力测试针对模组真实结构，不为打勾制造无关测试。
- 不要求每个模组都有庞大独立报告；简短结果可放 GM Prep / Source Crosscheck。
- 未执行的测试不得写成通过；同模型自审不得描述成独立审查。
- 不为追求完整而臆造原文没有的机制、数值、NPC 知识或场景后果。
- 备团服务自由行动，不将玩家锁进预设路线。

## 12. 资源作用域与模组结团自动恢复（通用规范）

本节只定义资源作用域分类与账本边界；结团的资源核算、奖励/成长/恢复顺序、事务身份、冷恢复与发布均按 [Module Closeout Protocol](./MODULE_CLOSEOUT_AND_RESOURCE_RECONCILIATION_PROTOCOL.md)。具体资源名称和恢复规则由当前 System Binding、系统规则、Campaign 桌规、模组原文和物品规则定义。

### 12.1 资源分类

- **Session-scoped：** 单次 Session 内有效，按系统规定节点消耗/恢复。
- **Module-scoped：** 当前模组内有效；清零/重置必须有规则依据。
- **Campaign-persistent：** 跨模组持续，不因 Module 结团自动清零。
- **Character snapshot：** 规定边界上的角色状态快照，不是 Session 交易流水。
- **Equipment / item state：** 归属具体物品和持有人；数量、充能、次数及转交按其唯一权威记录。
- **Cumulative campaign metric：** 保存 Campaign 基线与模组增量；适用时零增量也要明确记录。
- **Derived / display value：** 从唯一权威流水计算/展示，不另立可独立编辑的余额来源。

### 12.2 结团时执行

资源交易发生时即时记录到对应唯一账本；结团时按适配器核验作用域、持有人、恢复节点、规则来源、已发生增减和期末字段。不得删除历史消耗、把恢复写成“从未消耗”，或用默认值填补未知余额。当前值与历史流水的完整性分开标注；未知值只阻塞依赖它的结算或后续交易。

### 12.3 运行纪律

- Preflight 恢复当前系统已声明的资源作用域和权威账本，不从其他系统借用资源名称或生命周期。
- 即时交易当轮记账；结团对账不替代实时记账。
- 自动恢复只追加恢复事件，不抹除历史消耗。
- 历史流水不完整时，分开说明当前状态是否有权威依据及历史过程是否完整。

## 12.4 Module 结团事务与跨模组交接（v0.3）

结团事务、PREPARE Manifest 发现、部分写入恢复、最终 CLOSED 发布以及源/目的 Module 交接，统一按 [Module Closeout Protocol](./MODULE_CLOSEOUT_AND_RESOURCE_RECONCILIATION_PROTOCOL.md)。本节保留资源作用域和唯一账本原则；不另建资源账本、结团事务、余额副本或生命周期权威。PREPARE 未发布时，旧检查点仍是读者的正式状态，但恢复时必须查询活动 Operation/Manifest，不能把旧检查点当作“没有待结团事务”的证明。

## 13. 备团交付门禁与防止“口头完成”（2026-11-27）

本节明确模组 READY 的声明必须有可验证仓库证据；交付批次、原子写入、并发保护与发布契约由 [13 Handoff §12](./13_PREP_TO_RUNTIME_HANDOFF_STANDARD.md) 定义，本节不复制第二份 Delivery Manifest 规范。

### 13.1 状态必须有仓库证据

模组 README 的状态必须与对应文件实际存在、内容、Commit 和回读证据一致。Campaign README 与模组索引是投影，不创造新的 READY/CLOSED 事实。“已阅读/已设计/已自审”不等于已归档；“文件已创建”不等于内容已复核；“QA 通过”不等于 Preflight 通过。无 Commit 或其他可读交付物时，不得向用户宣称状态已升级。

### 13.2 完成前强制验收

备团 READY 前必须确认：
1. 必需目录/文件存在，GM-only 与玩家侧权限明确。
2. 关键事实、规则和数值能定位来源；SOURCE / CANON / ADAPTATION / INFERENCE / UNKNOWN 分层。
3. README、Runtime、Session Log、名称索引、玩家便笺和适用 Resource Ledger 职责不冲突、字段权威唯一。
4. Campaign README、模组索引和 Handoff 均反映已发布权威状态，不各自维护生命周期事实。
5. 玩家侧文件、链接标题和预览不泄露 GM-only 内容。
6. Name Index、运行入口、Preflight 交接和首次接触资料可实际调用。
7. 未执行的 QA/压力测试/真实运行明确标记未执行；写入后的关键文件从目标 Commit 独立回读。

具体内容与阶段标准由 §11、13 Handoff 负责；本清单不替代专项验收矩阵。

### 13.3 生命周期与结团并行

- 源 Module 结团与下一 Module 固定 Prep 可以并行；依赖源模组最终资源/成长/持有人状态的目的模组字段须等最终发布后核对。
- 结团增量先进入其权威记录；新模组不得用旧快照覆盖。
- 用户选定新模组后，Campaign 入口和模组索引按 13 Handoff 的同一交付批次契约更新。
- main 已有其他提交时，先重新读取 HEAD、比较差异，在最新基线上整合；不得覆盖已合并的有效记录。

### 13.4 交付声明模板

用户可见汇报至少区分：**已落库**（Commit/路径）、**已回读**（目标版本与文件）、**已验证**（实际执行检查）、**未执行**（QA/压力测试/Preflight/真实跑团）、**当前状态**（DRAFT / REVIEWED / READY / READY WITH OPEN ITEMS / BLOCKED）。只说明玩家有权知道的状态，不披露主持资料。
