# P0：SillyTavern 前端最小验证

> 目标：先在 Android 手机上跑通现成前端。此阶段不开发后端，不导入正式战役，不修改 SillyTavern 源码。

## 采用方式

使用 SillyTavern 官方 Android Termux 安装路径，在手机本地启动服务，再用手机浏览器访问本机地址。模型推理仍通过云端 API 完成；手机负责运行界面和本地服务。

官方指南：
- [Android (Termux) Installation](https://github.com/SillyTavern/SillyTavern-Docs/blob/main/Installation/Android.md)
- [Quick Start: OpenAI](https://docs.sillytavern.app/usage/quick-start/)
- [OpenAI / Custom API Connections](https://docs.sillytavern.app/usage/api-connections/openai/)

## 安装

1. 从 F-Droid 或 Termux GitHub Releases 安装 Termux；不要使用已停止维护的 Google Play 版本。
2. 在 Termux 中执行：

```bash
termux-change-repo
pkg update && pkg upgrade
pkg install git nodejs-lts nano
git clone https://github.com/SillyTavern/SillyTavern -b release
cd ~/SillyTavern
bash start.sh
```

首次启动会安装项目依赖。启动后按终端提示，在手机浏览器打开本机地址，官方默认地址通常为：

```text
http://127.0.0.1:8000/
```

以后启动：

```bash
cd ~/SillyTavern
bash start.sh
```

更新按官方指南执行；实验初期不要频繁追逐 staging 版本，先固定在 release 分支，避免把版本变化混入前端验证。

## 连接 OpenAI API

在 SillyTavern 的 API Connections 中：

1. API 选择 Chat Completion。
2. Source 选择 OpenAI。
3. 输入 OpenAI API Key 并连接。
4. 选择可用模型，发送一条最简单的测试消息。

注意：ChatGPT Go 订阅不等于 API 额度。API 使用按 API 账户的计费规则单独结算；测试前确认 API 账户和预算。API Key 不得贴进聊天、GitHub、截图或实验文件。只在本机 SillyTavern 的 API 配置界面输入。

## P0 验收清单

- [ ] Termux 能成功安装并启动 SillyTavern。
- [ ] 手机浏览器能访问本机页面；刷新页面后仍可重新连接。
- [ ] OpenAI API 连接状态有效，简单测试消息成功返回。
- [ ] 能创建一个临时测试角色并完成至少 5 轮往返。
- [ ] 能导入一张兼容角色卡（可用无版权风险的自制测试卡）。
- [ ] 关闭并重新启动 SillyTavern 后，角色和聊天记录仍存在。
- [ ] 手机竖屏下输入框、角色切换、设置页可正常使用，没有阻断操作的布局问题。
- [ ] Termux 切到后台后服务能维持一段正常使用时间；若系统杀后台，记录现象，不立即引入额外守护服务。

## 手机资源设置

先观察默认体验。如果确实出现内存或存储压力，再按官方 Android 指南考虑：

- `performance.lazyLoadCharacters: true`
- `performance.useDiskCache: false`

不要一开始就关闭聊天备份；先确认持久化和恢复体验。

## 本阶段记录

完成后只记录以下信息即可：

- 手机 Android 版本、Termux 来源与 Node.js 版本
- SillyTavern 版本/commit
- 安装是否成功、首次启动耗时
- 手机浏览器访问和后台运行情况
- API 测试是否成功、首 token 时间和完整回复耗时
- 角色卡导入、聊天保存和重启恢复是否成功
- 影响日常使用的 UI 问题

**通过标准：** 手机上可重复启动 SillyTavern、稳定访问、完成 API 对话，并能保存与恢复聊天。P0 通过之前不开始自建前端或 Agent 后端。
