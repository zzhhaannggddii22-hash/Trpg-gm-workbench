# 高级 AI 架构评审任务书：GM Agent

请先完整阅读同目录 GM_AGENT_TARGET_ARCHITECTURE.md，再开展独立评审。不要只看摘要，也不要直接附和提案。

## 一、先复述项目情况

这是一个长期单人 TRPG 战役 GM Agent 项目：
- 现有网页端已经可用，手机端/PWA 暂停，重点是后端。
- 当前原型为 FastAPI + SQLite + 上游 OpenAI-compatible API 网关。
- GitHub 仓库 zzhhaannggddii22-hash/Trpg-gm-workbench 的 main 是权威工程线。
- GM Skill、Character Simulation Skill、Narrative Presentation Skill、Runtime Control Protocol、系统规则和 Campaign CANON 是行为/规则/战役权威，后端不得重写或取代。
- 当前实验文档记录本地 Runtime v0.7 已有 Session、事件来源账本、revision、Context Inspector、有界工具循环、状态提案审批、Responses/Chat Completions 适配；22 项自动化测试通过的记录使用模拟网关，不等于真实中转站验收。
- 目标不是普通聊天机器人、多人跑团平台或通用世界模拟器，而是可靠、自然、低延迟、低成本的长期单人 GM Runtime。

如认为这些情况有误，逐项指出证据和修正，不要悄悄替换项目假设。

## 二、明确说明参考项目和借鉴点

必须具体说明研究了：
1. DiceFrame：https://github.com/diceframe/diceframe
   - RoundProcessor、Context Builder、WorldState、Ruleset Runtime/Capabilities、Check Planner/Dice Resolver、Memory provenance、Lore retrieval、事务与恢复。
2. Longniang TRPG：https://github.com/bwxnQAQ/longniang-trpg
   - 语义工具、ResolutionContext 工作副本、工具执行与原子提交、纯规则函数/可注入 RNG、NPC 知识边界、快照撤回、工具 trace。

逐项列出借鉴什么、不借鉴什么、为什么。指出其多人/剧本/规则绑定模型与本项目单人长期战役目标的差异。不得只写“参考了两个项目”。

## 三、评审范围

1. 架构完整性：模块遗漏、职责重叠、依赖方向。
2. Authority/State：规范源、Campaign CANON、Session Event、Projection、Proposal、Summary、NPC 私人记忆、检索片段和推断的边界。
3. Agent orchestration：单次普通调用、工具循环、NPC 独立模拟路由；是否能更简单。
4. Context engineering：四层上下文、Token budget、按需检索、缓存、压缩、失效策略。
5. Tool system：语义工具、权限、schema、幂等、风险等级、并行与写入审批。
6. Ruleset adapter：跨系统接口是否过度抽象/不足，如何避免模型自创规则。
7. NPC runtime：L3 激活、知识隔离、连续性和多 Agent 成本。
8. Persistence/recovery：SQLite、事件账本、投影、revision、turn transaction、断连/取消/重试/重启、随机数幂等。
9. Performance/cost：TTFT、P50/P95、Token、调用次数、缓存、检索、本地 IO 瓶颈。
10. Security/privacy：工具越权、Campaign 隔离、GM-only 泄漏、路径/SQL 注入、API Key 和本地资料。
11. Licensing/reuse：AGPL-3.0 对复制、修改、公开发布、网络服务的义务；代码复用与仅借鉴架构的成本。
12. Implementation sequencing：Phase A-F、P0 必做与延后。
13. Test strategy：单元、集成、故障注入、权限、上下文、端到端体验、性能基准。
14. Narrative quality：是否可能退化成状态报告、流程清单、线索提示器或工具调用代理；如何保护自然叙事、鲜活 NPC、玩家行动权。

## 四、必须输出

A. 项目理解与参考项目说明：复述目标、现状、边界，说明 DiceFrame/Longniang 具体模块和借鉴点；未查源码要标注。

B. 总体结论：可接受/有条件可接受/不建议；最重要的 5 个判断。

C. 模块审查矩阵：模块、当前状态（已实现/部分实现/仅文档/缺失/未核验）、设计问题、建议（保留/修改/合并/删除/延后/新增）、优先级、证据来源。

D. 逐项设计审查：逐项回答上述 14 项，不要只给笼统建议。

E. 参考项目复用决策：逐模块说明直接复用代码是否值得、仅借鉴架构是否更好、AGPL/依赖/维护成本、哪些应完全自研以适配本项目规范。

F. 性能预算与基准方案：给可执行指标、测试输入、比较方法；不能只说“优化上下文/做好缓存”。

G. 修订后推荐架构：简化模块图、职责表、关键数据流、authority 边界，指出相对原提案的修改。

H. 实施路线与 P0：依赖顺序、首个可交付里程碑、验收条件，避免大爆炸重构。

I. 强反对意见：至少 5 条对本提案的强反对意见及理由，不要迎合作者。

J. 最终决策：必须修改、建议修改、可保留、暂缓事项，以及需要项目作者作出的明确选择。

## 五、评审纪律

- 先读提案，再核验本项目和两个参考项目。
- 区分源码事实、文档声明、外部知识和推断。
- 不虚构参考项目模块/能力。
- 不把 DiceFrame 多人平台复杂度或 Longniang 具体规则/剧本模型直接移植。
- 不重写现有 GM Skill，不把它们压成通用 Prompt。
- 不默认需要向量数据库、微服务、Agent 群或复杂图数据库。
- 不因非商业就认定 AGPL 没有义务。
- 不把 22 项模拟网关测试说成真实中转站验收。
- 必须给模块级结论、优先级、依赖和验收标准。
- 若方案过度设计，大胆删减；若缺关键能力，给最小可行实现。
