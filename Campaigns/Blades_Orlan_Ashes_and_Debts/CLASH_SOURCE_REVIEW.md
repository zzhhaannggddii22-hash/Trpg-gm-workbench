# CLASH 原文核验与战役适配研究

> 来源：CLASH Supplement [HIGH DEFINITION].pdf，用户提供的私人仓库副本  
> 原文位置：`personal-context-archive/TRPG/SYSTEMS/Blades_in_the_Dark/CLASH Supplement [HIGH DEFINITION].pdf`  
> 核验状态：已读取完整 2 页；以下规则摘要按原文结构整理。  
> 用途：研究参考与 GM 设计，不代表本战役已经启用 CLASH 的独立数值系统。

## 1. CLASH 的定位

CLASH 是为《Blades in the Dark》设计的派系主题补充，新增一个称为 **Faction Turn** 的游戏阶段。活跃派系轮流使用自身资源追求目标，形成传闻与机会，供玩家在 Free Play、Score 和 Downtime 中跟进。

原文把系统拆成以下模块：

1. Faction Turn：选择并轮转少数活跃派系。
2. Faction Roll：派系部署资产，以骰池执行 Clash 或 Development 行动。
3. Faction Actions：对其他派系施加冲突，或推进自身发展。
4. Faction Defeat：通过 Hold 与 Stress Clock 表示派系承压和被击败状态。
5. Player Interference：玩家完成 Score 后，可用一次派系行动代表其影响力。
6. Manifesting Turns：把派系轮次转化为玩家能看到或听到的事件。

## 2. Faction Turn：原文流程

### 2.1 激活派系

- 在一个新 Season 开始时，激活 **3–5 个**参与 Faction Turn 的派系。
- 每个活跃派系按 Tier 获得一个 Stress Clock：

| Tier | Stress Clock |
|---|---:|
| I | 6 格 |
| II | 8 格 |
| III | 10 格 |
| IV | 12 格 |
| V | 14 格 |

### 2.2 何时推进与行动顺序

- 当时间流逝且城市权力格局发生变化时，执行 Faction Turn。
- 从 Tier 最高的活跃派系开始，依次向低 Tier 推进。
- 同 Tier 的派系由 GM 选择先后顺序。
- 每个活跃派系通常执行 **两次 Faction Roll**。
- Weak Hold 的派系每轮只能执行 **一次 Faction Roll**；原文特别说明，处于与其他派系战争中的 Weak Hold 派系也适用这一限制。
- 直到派系恢复 Strong Hold，单次行动限制才解除。
- 同一派系在一次 Faction Turn 中不能重复使用同一种 Action。

原文另在 Manifesting Turns 中指出，Faction Turn 通常发生在 Score 结束后、Downtime 开始前。二者合并理解：Season 开始时确定本季参与者；当时间与权力格局变化到值得推进时，在 Score 与 Downtime 的节奏节点执行轮次。

## 3. Faction Roll：骰池、资产与结果

### 3.1 部署资产

- 派系选择若干 **notable assets**，作为本次 Clash 或 Development 行动的一部分部署。
- 本次部署的资产会 Exhausted，直到下一次 Faction Turn 前不能再次使用。
- 骰池等于本次部署的资产数量。
- 派系掷骰数不得高于自身 Tier。

因此，Tier 同时限制组织规模所能形成的骰池上限；资产则决定当前行动实际投入了多少可用力量。

### 3.2 Overextend

派系可以选择 Overextend：

- Stress Clock 按自身 Tier 的数值推进相应格数；
- 本次 Faction Roll 获得 +1d。

Overextend 是用未来承压换取当前行动优势的明确机制。原文没有为 Overextend 另设独立判定；它直接改变本次骰池并推进 Stress。

### 3.3 Faction Roll 结果

| 结果 | 处理 |
|---|---|
| 6 | 成功，执行所选行动的程序 |
| 4–5 | 按成功程序处理，但选择 1 项后果 |
| 1–3 | 失败，选择 2 项后果 |

如果行动要求推进一个 Clock，则掷派系当前 Tier 数量的骰子，并按最高骰面换算进度：

| Tier Roll 结果 | Clock 进度 |
|---|---:|
| 1–3 | 1 格 |
| 4–5 | 2 格 |
| 6 | 3 格 |
| Critical | 5 格 |

注意：Faction Roll 的骰池和 Clock 进度掷骰是两个不同步骤。前者由部署资产数量决定并受 Tier 上限约束；后者由 Tier 决定。

### 3.4 六项后果

在 4–5 时选择 1 项，在 1–3 时选择 2 项：

1. **落入陷阱：** 敌对派系摧毁或夺取一项资产。
2. **资产暴露弱点：** 一项资产容易遭到敌方攻击；本次 Faction Turn 内针对该资产的 Sabotage 掷骰获得 +1d。
3. **声誉受损：** 派系失去声誉，并改变与另一派系的 Status。
4. **情报泄露：** 行动信息泄露；一个敌对派系立即对其执行一次免费行动。
5. **行动反噬：** 自身 Stress Clock 标记等于自身 Tier 的格数，最少 1 格。
6. **被玩家卷入：** 一个派系看穿了行动，并联系玩家的 Crew 请求帮助。

后果并非全部是直接资源损失：其中包含派系关系变化、对手获得免费行动、行动信息外泄，以及把玩家引入事件的入口。

## 4. Clash Actions

原文总说明：Clash Action 用于改变**另一个派系的 Clock 状态**。

### ATTACK

攻击另一个派系的 Turf：

- 攻击其 Stress Clock；
- 如果目标派系 Stress Clock 已填满且 Hold 为 Weak，则可以尝试击败它。

### SABOTAGE

破坏对手的行动与资产：

- 推进一个 Clock，以摧毁对方的一项资产；
- 或移除敌方某个项目 Clock 上的进度。

### HELP

与另一个派系合作：

- 治疗对方的 Stress Track；
- 或推进对方的一个 Clock。

## 5. Development Actions

原文总说明：Development Action 用于开始或推进一个 Clock。

### LEAD

让派系变得更强：

- 推进一个 Clock，以增强 Hold；
- 或获得一项新资产。

### SEARCH

寻找有用情报，或确定敌方 Scoundrels 的位置：

- 推进一个 Clock 来表示搜索过程。

### DEAL

围绕共同目标建立联盟，或雇佣另一派系替自己做事：

- 开始一个 Clock 表示目标；
- 并改变与另一派系的 Status。

### RETREAT

舔舐伤口：

- 治疗自己的 Stress Clock；
- 但必须失去一部分 Turf；
- 如果已经没有 Turf，则降低 Tier。

原文没有进一步规定“部分 Turf”的统一数值换算，因此不应擅自补写固定格数或资产数量。

## 6. Faction Defeat：Hold 与 Stress Clock

原文将派系的健康状态定义为 **Hold + Stress Clock**：

1. Strong Hold 派系填满 Stress Clock：将 Stress Clock 重置为 0，并获得 Weak Hold。
2. Weak Hold 派系填满 Stress Clock：它进入可被彻底击败的状态。
3. 处于该状态的派系，若再遭受敌对派系一次成功 Attack，即会被完全击败。
4. 派系可在 Retreat 行动中失去 Turf，以换取 Stress Clock 恢复。

关键结构：填满 Stress Clock 本身并不总是等于被击败。Strong Hold 阶段先降为 Weak Hold；只有 Weak Hold 且 Stress 再次填满后，才会进入可被一次成功 Attack 击败的窗口。

原文把 Defeat 设计为戏剧性且有明确终点的结果。被击败不应被误读成所有成员死亡；组织可能退出当前舞台，但其成员可以继续存在、重组或加入其他组织（作者在公开讨论中对此作过解释；这是作者补充说明，不是这两页 PDF 的正文规则）。

## 7. Fiction：资产、行动方式与裁量

原文专门提醒 GM：

- 派系行动必须考虑游戏中的具体 Fiction。
- 并非所有派系都会公开攻击敌人；有些派系更适合 Sabotage 或 Deal 等隐蔽、间接手段。
- 并非每个派系都拥有执行所有行动所需的资产。
- 当 Fiction 在游戏中发生变化时，GM 可以创造新资产，或补充派系细节。
- GM 可根据具体准备或劣势，在 Faction Roll 上给予 +1d 或 -1d。
- 同时必须警惕潜在 Fiction 与已确立 Fiction 之间的冲突。

这部分是 CLASH 的重要约束：行动表提供可选程序，但行动可行性仍由 Fiction 决定。资产不是任意购买的抽象骰子；它必须是派系在故事中确实拥有、能部署且适合当前行动的东西。

## 8. Player Interference

玩家角色经常会被派系雇佣去做脏活，也可能出于自身原因介入派系斗争。

原文程序：

1. 玩家完成一次 Score 后，选择一个 Faction Turn Action，代表玩家的影响力。
2. 使用 Crew 当前 Tier 进行一次掷骰。
3. 按所选行动的正常程序结算。

这是将玩家 Score 的影响纳入派系层行动的正式接口。它不是让玩家在后台自动拥有一个完整派系回合，而是把 Score 的影响映射成一次有明确行动类型的派系行动。

本战役当前 Crew 尚未正式成立，因此不能直接照搬“使用 Crew Tier”这一程序，也不能创建替代的个人 Crew Tier 或 Crew 级账本。

## 9. Manifesting Turns：如何让玩家感知派系轮次

原文要求 GM 考虑玩家如何得知其他派系的行动，并给出六种呈现入口：

1. 角色在城市街头亲眼目睹行动。
2. 朋友邀请角色闲聊，谈到某个派系的行动。
3. 著名报纸报道事件。
4. Crew 联系人向角色概述上一轮发生的事情。
5. 角色在满足 Vice 时听到传闻。
6. 雇主提出与该轮事件有关的工作。

这六种方式不是强制随机表，而是呈现灵感：同一个后台变化可以通过目击、社交关系、媒体、联系人、Vice 场景或委托进入玩家体验。

## 10. 原文示例：Crow’s Foot 战争

原文示例使用 War on Crow’s Foot 的局势，激活 Crows、Lampblacks、Red Sashes 三个派系。由于三者处于紧张局势，均为 Weak Hold，所以每个派系每轮只能执行一次 Faction Roll。

Red Sashes 首先行动：

- 选择 Attack Lampblacks。
- 部署“少量精锐剑士”和“大师级炼金术士”两项资产，因此掷 2d。
- Faction Roll 得到 4，属于部分成功。
- 按 Tier Roll 推进 Lampblacks 的 Stress Clock，结果为 6，推进 3 格。
- GM 再决定部分成功后果；示例掷出 4，Lampblacks 立即进行一次免费反击。
- Lampblacks 反击掷出 5，但其 Tier Roll 较低，只给 Red Sashes 的 Stress Clock 增加 1 格。

示例展示了三个重点：资产决定行动骰池；Clock 进度由 Tier Roll 决定；部分成功的后果可能触发对手立即行动，形成派系间的连续反应。

## 11. 机制设计价值与成本评估

| 机制 | 设计价值 | 运行成本 / 风险 | 本战役判断 |
|---|---|---|---|
| 3–5 个活跃派系 | 控制关注范围，建立明确的当前权力冲突 | 固定名单容易变成必须维护的模拟对象 | 借鉴“少量重点行动者”，不固定轮转 |
| Tier 对应 Stress Clock | 将组织实力与承压容量联系 | 增加一套与原版 Hold / Clock 并行的派系生命值 | 不采用新 Stress Clock |
| 资产部署与耗竭 | 让行动依赖具体资源，避免派系无所不能；制造资源取舍 | 需要维护资产清单、可用状态和恢复时点 | 借鉴 Fiction 检查；仅在具体冲突需要时记资产 |
| Tier 限制行动骰池 | 组织规模限制可投入的力量 | 与现有 Fortune Roll 结算可能重复 | 不另建 Faction Roll |
| Overextend | 以长期承压换取当下行动优势 | 新增 Stress 轨道后才有意义 | 不采用独立机制；必要时用既有成本表达 |
| Clash / Development 行动分类 | 让 GM 快速识别行动类型 | 若每轮强制选行动，会变成模拟任务 | 作为行动意图提示，不作为强制行动菜单 |
| 六项后果 | 让失败产生多方向、可延续的影响 | 可能强迫每次失败都生成复杂派系连锁 | 借鉴后果类型，不强制掷表 |
| Hold + Stress Defeat | 形成清晰的派系衰退与淘汰曲线 | 与原版 Tier / Hold / Faction Clock 有重叠；单人长期战役过于剧烈 | 不采用为通用组织生命系统 |
| Player Interference | 让 Score 影响派系局势有明确机械出口 | 依赖 Crew Tier 与 Crew 成立 | Crew 成立后可按原文评估；当前不适用 |
| Manifesting Turns | 把幕后行动变成玩家可体验的入口 | 若机械随机选择，可能削弱叙事时机 | 强烈采用其呈现思路，不采用随机强制表 |

## 12. 本战役的具体适配结论

### 12.1 保留为 GM 判断工具

- **活跃范围控制：** 每次只选择与当前事件真正相关的少数行动者，通常 0–2 个，不维护固定 3–5 个全季名单。
- **资产 / Fiction 检查：** 行动前确认行动者是否拥有合适资源、渠道、人员、知识和时机；没有就不能任意采取该行动。
- **行动意图分类：** 使用 Attack、Sabotage、Help、Lead、Search、Deal、Retreat 作为 GM 思考的参考动词，但不要求每次响应必须归类或执行一次。
- **失败后果库：** 资产受损、暴露弱点、关系变化、情报泄露、反噬成本、玩家被卷入，可作为后果设计提示。
- **玩家介入接口：** 当玩家 Score 已经改变派系利益时，明确记录影响落在什么目标、关系、资源或机会；Crew 成立后，再研究是否采用原文的 Score 后一次派系行动。
- **呈现入口：** 目击、朋友闲聊、报纸、联系人、Vice 传闻、雇主委托，作为把幕后变化带进玩家场景的优先手段。

### 12.2 不采用为本战役常规规则

- 不建立 CLASH 专用 Stress Clock。
- 不建立全派系资产耗竭 / 恢复账本。
- 不使用资产数量构成的新派系骰池。
- 不使用 Overextend 的固定 Tier 格数代价。
- 不为所有派系建立 Hold + Stress 的 Defeat 轨道。
- 不强制每个 Score 后执行一次派系行动。
- 不以六项后果表替代 Blades 原有 Fortune Roll、Faction Game 或 GM 对 Fiction 的判断。

原因不是这些机制本身无效，而是本战役已经有 Faction Status、Tier、Hold、Faction Clock、Faction Game 与 Fortune Roll。再叠加 CLASH 全套资源模型，会产生重复账本和额外维护成本，偏离“GM 工具而非城市模拟器”的目标。

### 12.3 一个有用的混合流程

在既有事件驱动派系响应程序中，新增三个 CLASH 来源的检查：

1. **行动可行性检查：** 这个行动者是否有足够的 Fiction 与资产执行它？其手段是否符合组织风格？
2. **后果方向检查：** 若行动受挫，是否会导致资产暴露、关系变化、情报泄露、对手获得机会、行动反噬，或玩家被卷入？
3. **呈现渠道检查：** 玩家会通过目击、朋友、媒体、联系人、Vice 传闻还是雇主委托接触到结果？

仍然遵循原运行时程序：只处理有因果关联的行动者；重大且真实不确定时使用现有规则；对玩家可介入的冲突保留回应窗口；只记录持久且有意义的变化。

## 13. 运行时快速卡：CLASH 的 GM 提示，不是新增规则

当一个重要事件确实触及派系利益时，快速问：

- 谁是当前真正活跃的行动者？
- 它的目标是什么，为什么现在采取行动？
- 它有哪些已确立的资产、渠道与行动能力？
- 哪一种手段符合它的 Fiction：正面冲突、破坏、合作、发展、搜索、交易还是撤退？
- 谁会因此获益或受损？
- 如果行动失败，最合理的后果是资源、资产、关系、信息、反噬还是玩家被卷入？
- 玩家会从哪里感知这件事？
- 这次是否真的需要骰子或时钟？

若没有足够的动机、能力、信息或有意义的玩家反馈，就不执行额外步骤。

## 14. 来源边界

- **PDF 原文事实：** 第 1 页包含 Faction Turn、Faction Roll、Overextend、六项后果、Clash / Development Actions、Faction Defeat；第 2 页包含示例、Fiction 提醒、Player Interference 与 Manifesting Turns。
- **公开作者补充：** 关于被击败派系成员可能重组等解释来自作者公开讨论，不属于 PDF 两页正文。
- **本战役推断与适配：** 第 11–13 节的价值评估、保留 / 不采用决定与混合流程，均为《灰烬与欠账》的 Campaign Table Adaptation，不是 CLASH 原规则。
- **规则优先级：** 本战役正式数值结算仍以已绑定的 Blades in the Dark V1.3 与明确启用的扩展为准。本文不能单独授权新增玩家数值规则。

## 15. 版本记录

- **v1.0｜2026-11-30：** 首次完成 2 页 PDF 逐项核验，补齐派系轮次、骰池、资产耗竭、Overextend、行动目录、后果表、Defeat、玩家介入与呈现入口；完成本战役适配评估。
