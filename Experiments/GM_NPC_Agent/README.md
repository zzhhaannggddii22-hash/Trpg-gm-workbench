# GM / NPC Agent 实验

> 状态：实验准备 / 前端 P0 验证
> 性质：独立实验，不属于正式 GM Runtime，不改变任何 Campaign CANON。
> 运行目标：Android 手机本地运行前端与后续编排服务；模型推理通过用户配置的 API 完成。

## 目标

验证一种最小可行架构：GM Agent 保持世界主控权，重要 NPC 拥有独立的角色上下文、记忆与行为决策；两者在同一场景中协作，但不互相覆盖职责。

本实验复用现有工程资产，不重新设计 GM 或 NPC 准则：

- GM 基线：`GM_Training/SKILL.md`、`GM_Training/01_CORE_GM_PRINCIPLES.md` 及现有 GM 能力架构。
- NPC 基线：`GM_Training/CHARACTER_SIMULATION_SKILL.md` 与具体 Campaign 的 NPC 正式资料。
- 世界事实：现有 Campaign CANON、Runtime State 和系统规则仍是权威来源。
- 研究参考：LoreKit 的独立 NPC Agent / NPC 生命周期；TaleMate 的角色视角、知识隔离和记忆；SillyTavern 作为现成前端。

## 明确边界

1. 这是单人、单主持人的个人实验，不设计多人协作或商业部署。
2. 只使用仓库现有 `main`，不创建实验分支或 PR。
3. 实验文件集中在本目录；不改正式 GM Skill、Campaign、Runtime、QA 规范。
4. 不复制整套规则书或模组全文；优先引用现有权威资料。
5. 不把多角色群聊等同于独立 Agent。
6. 不让所有 NPC 常驻运行。沿用现有能力架构：持续自主模拟只针对当前 Campaign 登记的 L3 NPC；在场/相关时按需激活，离场时只维护低成本连续性锚点。
7. API Key 只能保存在本机服务/客户端的本地配置中，不得提交 GitHub、写入前端源码或实验文档。

## 最小验证路线

### P0 — 先跑通 SillyTavern 前端

只安装官方 SillyTavern，不开发自定义前端、不写 Agent 后端。先验证 Android Termux 安装、手机浏览器访问、OpenAI API 连接、角色卡/聊天基本操作和重启后的数据持久性。

具体步骤与通过标准见 [FRONTEND_P0.md](FRONTEND_P0.md)。

### P1 — 最小 GM 单 Agent 基线

前端稳定后，再用最少的配置验证一次 GM 请求是否能通过本地 API 服务转发到模型并返回。暂不导入正式战役，不实现复杂记忆、自动化和后台任务。

### P2 — 单 NPC 独立调用

只选一个测试 NPC。验证其独立人物指令、独立会话历史、独立知识边界；GM 能调用它，NPC 的公开回应能返回前端。先验证单次调用闭环，再考虑多 NPC。

### P3 — GM / NPC 场景协作

验证 GM 的场景主控、NPC 自主回应、信息权限、状态更新和连续性。通过后才扩展并发或更多 Agent。

## 性能原则

性能不是最后再优化的项目，而是从第一个可运行版本就记录的验收指标。详见 [ORCHESTRATION_AND_PERFORMANCE.md](ORCHESTRATION_AND_PERFORMANCE.md)。

- 先建立 SillyTavern 单模型调用基线。
- 不因使用 Agent 架构就默认每轮调用多个模型。
- 普通互动尽可能一次模型调用完成；只有确实需要 NPC 自主判断时才激活 NPC。
- NPC 数量、并发和记忆复杂度按真实收益增加。
- 记录端到端耗时、首 token 时间、模型调用次数、输入/输出 token 和失败率；不凭主观感觉宣称更快。

## 当前不做

- 不重写 GM 准则、NPC 模拟准则或现有 Runtime。
- 不迁移正式 Campaign 状态。
- 不开发新的 React 前端。
- 不先搭建复杂数据库、队列、向量库、后台常驻 Agent 或多服务部署。
- 不预设一定采用 Agents SDK；先从 LoreKit / TaleMate 的真实实现与最小测试结果决定。
