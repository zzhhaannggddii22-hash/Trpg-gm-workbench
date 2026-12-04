# GM / NPC Agent 实验

> 当前重点：在不重写现有 GM/NPC Skill 的前提下，建设能够可靠使用它们的后端 GM Runtime。
> 当前客户端：现有网页端，作为开发与最终验收界面；手机端/PWA 暂停。
> 性质：独立实验，不属于正式 GM Runtime，不改变任何 Campaign CANON。

## 目标

让现有 GM Workbench 能力在新的后端架构中得到正确、稳定、按需的使用：

- GM 基线：`GM_Training/SKILL.md`、`GM_Training/01_CORE_GM_PRINCIPLES.md` 及现有 GM 能力架构。
- NPC 基线：`GM_Training/CHARACTER_SIMULATION_SKILL.md` 与具体 Campaign 的 NPC 正式资料。
- 叙事基线：`GM_Training/NARRATIVE_PRESENTATION_SKILL.md`。
- 世界事实：现有 Campaign CANON、Runtime State 和系统规则仍是权威来源。
- 研究参考：DiceFrame 与 Longniang TRPG 的状态权威、上下文装配、记忆溯源和有界工具循环设计。

**不重写这些 Skill，不把其他项目的设计搬来替代它们。** 后端负责 Session、上下文、检索、工具执行、状态与记忆管理。

## 明确边界

1. 单人、单 GM、个人实验。
2. 只使用仓库现有 `main`，不创建实验分支或 PR。
3. 实验文件集中在本目录；不改正式 GM Skill、Campaign、Runtime、QA 规范。
4. 不复制规则书或模组全文；优先引用现有权威资料。
5. 当前先实现单一 GM Runtime；NPC 模拟仍由现有 GM 能力架构调用，不预设独立 NPC Agent。
6. Sandbox 未明确绑定前，只能使用通用 GM 资料，不得自动检索本地其他 Campaign 的秘密资料。
7. API Key 只能保存在本机配置中，不得提交 GitHub、写入前端源码或实验文档。

## 当前研发阶段：GM Backend Runtime

保留现有网页端和 API 网关，后端重点见 [GM_BACKEND_ARCHITECTURE.md](GM_BACKEND_ARCHITECTURE.md)。

本地 v0.7 已实现 Session、事件溯源、Context Inspector、只读工具循环、历史摘录和 Responses / Chat Completions 协议适配。当前自动化测试通过情况及尚未开放的能力，以架构文档中的实施状态为准。

## 后续执行

1. 完成完整自动化回归与故障注入测试。
2. 验证上下文预算、检索来源可追溯性、Session 重启恢复和普通聊天兼容。
3. 完成 Windows 部署包安全检查。
4. 最后才进行真实中转站工具调用验证和一次统一人工体验验收。

## 性能原则

- 普通互动尽量一次模型调用完成；仅在需要资料时调用只读工具。
- 不因 Agent 架构而默认每轮调用多个模型。
- 记录耗时、模型调用次数、工具调用数、上下文大小和失败率。
- 不凭主观感觉宣称更快；以日志和测试结果为依据。

## 暂不实施

- 手机端/PWA 新功能。
- 独立 NPC Agent、多 NPC 并发。
- 向量数据库、常驻后台 Agent、多服务部署。
- 正式 Campaign 写回、自动改动权威规则或战役文件。
