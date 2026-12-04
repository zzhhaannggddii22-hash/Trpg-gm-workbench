# GM Client / Runtime P0 实施说明

> 日期：2026-12-04
> 状态：网页端已可用于测试；移动端工作暂停，后端架构进入下一迭代
> 范围：独立实验，不改变正式 GM Runtime、Campaign CANON 或系统规则。

## 1. 目标形态

- Windows 电脑运行 FastAPI、SQLite、GM 规范只读副本与上游 API 代理。
- Android 手机使用同一 Wi-Fi 下的浏览器访问电脑服务；可将 Web 客户端添加到主屏幕。
- 前端为自建轻量客户端，参考 SillyTavern 的会话交互、配置和后续角色卡/Lorebook 功能，不复制其源码。
- 上游仍使用用户配置的 API 中转站；API Key 只留在电脑 .env 或当前浏览器本地设置，不进入 GitHub。

## 2. GM Sandbox P0 已实现

### 前端

- 移动端响应式聊天 UI、会话侧栏、GM 模式开关。
- 会话新建、切换、重命名、删除、JSON 导出。
- SSE 流式输出、停止生成、Markdown 基础显示。
- 本地 API Key / 模型标识设置。
- GM 规范状态和来源清单。
- PWA manifest / service worker；部分浏览器在局域网 HTTP 下会限制安装/离线能力，普通网页聊天不受影响。

### 后端

- 保留现有 OpenAI-compatible Chat Completions 与 Responses API 桥接。
- 新增 GET /api/gm/status：报告 GM 工作台仓库连接和权威文件状态。
- 新增 POST /api/gm/reload：重新读取 GM 规范并返回本轮来源清单。
- 新增 X-TRPG-GM-Mode: true 请求头：启用 GM 上下文装配；普通聊天请求仍保持原行为。
- GM 模式从本地工作台读取规范原文，选择性装配人物模拟与叙事 Skill 章节，并在超过上下文预算时明确报错，不静默丢弃来源，再将其置于用户消息前。
- 数据与对话仍保存在原有 SQLite 数据库，不新增数据库服务。

## 3. 权威来源装配

P0 读取以下通用来源：

1. GM_Training/SKILL.md
2. GM_Training/00_GM_CAPABILITY_ARCHITECTURE.md
3. GM_Training/01_CORE_GM_PRINCIPLES.md
4. GM_Training/06_IMPARTIALITY_AND_ADJUDICATION_DISCIPLINE.md
5. GM_Training/CHARACTER_SIMULATION_SKILL.md
6. GM_Training/NARRATIVE_PRESENTATION_SKILL.md

人物模拟与叙事 Skill 只抽取 P0 需要的完整章节，原文措辞不重写。读取清单和字符数可由 GM 状态接口查看。后续可根据具体请求增加按需规则、Campaign 和 NPC 资料检索；不能把当前节选误称为完整仓库 Preflight。

## 4. 明确限制

- 当前是 GM Sandbox，不绑定正式 Campaign / system_id / ruleset_version / Module。
- 不读取具体战役人物卡、模组或 Runtime State。
- 不执行正式 Session Preflight，不进行规则裁定，不写入 Campaign 文件。
- 没有独立 NPC Agent；所有人物模拟由 GM 单次调用完成。
- 尚未实现角色卡、Lorebook、Prompt 编辑器、正式战役选择、状态事件写回、工具调用和多模态。
- 当前模型请求仍会携带装配后的 GM system prompt；实际 token、TTFT 和质量需用用户配置的中转站测量。

## 5. 本地配置

.env：

    GM_WORKBENCH_PATH=knowledge/Trpg-gm-workbench
    GM_CONTEXT_MAX_CHARS=100000

运行 setup-workbench.bat 克隆或快进同步公开仓库 main。工作台副本放在本地 knowledge/，该目录加入部署包 .gitignore，不会被提交到 Agent 项目。

## 6. 后端迭代状态（2026-12-04）

网页端继续作为测试入口，手机端/PWA 暂停。后端本地原型已迭代至 v0.8-dev，当前实现与边界见 [DAGGERHEART_P0_IMPLEMENTATION_PROGRESS.md](DAGGERHEART_P0_IMPLEMENTATION_PROGRESS.md)。

已实现并本地验证：
1. 服务端拥有 GM 回合身份；使用稳定 client turn key 幂等处理，已完成回合可重放。
2. GM 模式从 SQLite 读取服务端历史，不信任浏览器提交的整段历史。
3. 提案记录与事件原子提交。
4. 工具观察不再递归进入 Session 快照，并设置模型工具输出预算。
5. 回合状态查询、交付确认、SQLite 持久化交付记录。
6. Daggerheart 合成测试绑定，接入 Workbench 当前配套 Runtime adapter/core，保存 checkpoint 和操作收据。
7. Runtime 操作 ID 与输入指纹、state revision 绑定；结果未知时禁止自动重掷。
8. 33 项本地 pytest、Python 编译、前端 JS 语法检查及干净解压包测试通过。

尚未完成的 P0 验收门槛：
- 真正的上游 token 流式输出与可续传 chunk cursor；当前 GM SSE 仍是生成结束后分块交付。
- Runtime 随机结果在“执行已开始、checkpoint 尚未提交”极窄崩溃窗口内的恢复；目前采取 indeterminate + 禁止重掷的安全停机。
- L3 NPC 的独立 speaker projection / 隔离生成与知识边界测试。
- 真实 API 中转站的工具调用、流式、取消、usage、成本和延迟验收。
- 三场景、30 回合合成战役与两次冷重启测试，以及叙事盲评。

下一阶段应按上述缺口继续实现与验收；不得将当前 33 项模拟/本地测试说成完整 P0 通过，也不得导入正式 Campaign 直到这些门槛通过。

## 7. 当前原型的本地测试

- python -m py_compile server/app.py：通过。
- FastAPI 应用导入与路由注册：通过。
- /、/manifest.webmanifest、/sw.js：本地 TestClient 返回 200。
- GM 来源装配：使用六个模拟文件的隔离测试通过。
- 前端 JavaScript 语法检查：通过。
- 尚未在用户 Windows 电脑上验证真实 GitHub clone、真实中转站 GM 请求、Android 安装与 PWA 行为。