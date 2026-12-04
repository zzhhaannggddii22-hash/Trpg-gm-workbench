# P0：轻量 TRPG 手机客户端

> 状态：网页端作为测试界面保留；手机端/PWA 开发暂停
> 目标：电脑运行后端与数据，Android 手机通过同一 Wi-Fi 使用浏览器访问；不在手机 Termux 中部署后端。

## 当前定位

本文件保留早期轻量客户端方案记录。当前网页端已经可用于测试，手机端适配、PWA 安装与移动端专属功能暂停，不属于当前后端迭代验收范围。当前研发优先级见 [GM_BACKEND_ARCHITECTURE.md](GM_BACKEND_ARCHITECTURE.md)。

## 采用方式

采用自建轻量 Web 客户端，参考 SillyTavern 已验证的交互思路，但不复制其源码，也不追求完整复刻。前端由现有 FastAPI 服务同源提供，手机访问：

    http://电脑局域网IPv4:8787/

## 当前实现范围

- 手机竖屏优先的聊天界面与会话侧栏。
- 新建、切换、重命名、删除会话；历史记录保存在电脑 SQLite。
- 流式输出、停止生成、自动滚动、Markdown 基础呈现。
- 模型标识与本地 API Key 设置；Key 只保存在当前浏览器 localStorage。
- GM 主持模式开关与 GM 规范连接状态。
- 会话 JSON 导出。
- PWA manifest 与 service worker；部分 Android 浏览器要求 HTTPS 才启用完整安装/离线能力，局域网 HTTP 下仍可作为普通移动网页使用；离线缓存仅覆盖静态界面，不缓存聊天 API。

## SillyTavern 功能借鉴路线

后续按实际使用价值逐步补充，不在 P0 一次做完：

1. **角色卡 / Persona**：导入导出角色卡，区分玩家身份、GM 配置和 NPC 档案。
2. **Prompt / Context 面板**：可查看本轮实际装配的规范、系统、战役和场景资料；允许用户检查而非盲信模型。
3. **Lorebook / World Info**：按关键词或实体触发资料，不把整个仓库每轮塞进上下文。
4. **预设与采样设置**：保存模型参数与 GM 输出配置。
5. **多角色与群聊**：待 GM 单 Agent 稳定后，再接入独立 NPC Agent；不把群聊外观误当成独立 Agent。

## 安装与运行

1. 保留现有 Windows P0 目录与 .env，用新版部署包覆盖程序文件，不覆盖 .env、.venv 和 data/。
2. 首次运行 setup-workbench.bat，将 Trpg-gm-workbench 的 main 克隆到本地 knowledge/ 目录；后续需要同步规范时再次运行该脚本。
3. 运行 start.bat，电脑浏览器访问 http://127.0.0.1:8787/。
4. 在设置中填写 .env 的 LOCAL_API_KEY。
5. 确认工具栏显示 GM 规范已载入，再打开 GM 主持模式。
6. 手机与电脑处于同一 Wi-Fi 时访问 http://电脑局域网IPv4:8787/；如浏览器支持，可添加到主屏幕。

## P0 验收

- [ ] Windows 服务启动，/health 正常。
- [ ] /api/gm/status 显示 6 份通用 GM 规范已连接。
- [ ] GM Sandbox 请求成功，日志标记 gm_mode=true。
- [ ] 手机浏览器可访问，聊天布局适配竖屏。
- [ ] 流式输出、停止生成、连续对话正常。
- [ ] 新建/切换/重命名/删除会话正常，重启后历史仍在。
- [ ] 会话 JSON 导出正常。
- [ ] API Key 不出现在请求正文、日志、仓库或导出文件中。

**边界：** 当前 Sandbox 只装配通用 GM 能力，不绑定任何正式 Campaign、规则系统或模组；不写回 GitHub，不修改正式 CANON。正式战役接入必须另做定向 Preflight、系统绑定和 GM-only / 玩家信息权限处理。