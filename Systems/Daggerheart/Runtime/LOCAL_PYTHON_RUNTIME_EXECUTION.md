# Daggerheart｜本地 Python Runtime 执行规范

> 适用：Daggerheart Core Set /《匕首之心》中文版 1.3。
> 唯一正式骰子执行方式：当前 ChatGPT Python 环境直接加载用户提供的 `chat_runtime_cli.py` 与 `roll_runtime.py`，调用 `process_request()`。
> 本规范彻底取代旧 Host / Bridge / Actions / Vercel Queue 架构。

## 1. 明确废弃的方案

以下方案全部停止使用，不是备用路径，也不得作为 Preflight 门槛或故障回退：

- GitHub Actions Runtime / Actions Bridge / workflow polling；
- Vercel Bridge、浏览器轮询页、pending request queue、BRIDGE_ACCESS_TOKEN；
- 独立 Host / Bridge 服务、宿主集成契约、远程状态注入与远程回执协议；
- `bind_campaign`、`close_campaign`、`read_status` 等旧 Bridge 生命周期接口；
- 以 GitHub Tree / Commit / ref 更新作为每次骰子检定的前置条件。

旧实现和测试记录不再构成运行依赖。游戏中不得尝试调用或等待这些接口。

## 2. 每个 Python 环境只装载一次

1. 在新的 ChatGPT Python 环境中，加载本次提供的完整 `chat_runtime_cli.py` 与 `roll_runtime.py`。
2. 先将 `roll_runtime` 注册到 `sys.modules`，再导入 `chat_runtime_cli`，确保 CLI 能找到依赖模块。
3. 当前环境存续期间复用已导入模块；不因新一轮行动重新加载。
4. 只有 Python 环境重置，或 Runtime 源码/规则版本确实变化时，才重新加载。
5. 正常 Preflight 和普通游戏中不运行 healthcheck、源码哈希/字节长度核验或自动化测试。

用户上传的 Runtime 文件是当前会话执行来源。仓库中的同名源码用于版本与维护参考；不得悄悄换用不同版本。

## 3. 每次行动的调用方式

每次需要机制结算时，直接在当前 Python 环境调用：

```python
response = chat_runtime_cli.process_request(request)
```

请求必须按 CLI 契约提供：

- `schema = "daggerheart-chat-runtime-request"`
- `schema_version = 1`
- 本次逻辑行动唯一的 `request_id`
- `operation` 与对应的 `input`
- 当前完整 `state`，包括 characters、gm、damage_targets 与 runtime_snapshot

执行后：

- 以返回的 `state` 和 `runtime_snapshot` 替换当前活动快照；
- 后续操作必须传入最新快照，不使用旧聊天记录中的资源数值；
- 同一玩家行动中的自动阶段（例如攻击成功后的伤害掷骰与伤害应用）在一次 Python 工具调用内顺序执行，并将前一阶段返回的状态传给下一阶段；
- 只有真实玩家选择或规则缺口才暂停；
- 生产游戏不设置 `test_mode`，不注入骰面，不手算或伪造 Runtime 结果。

GM 负责判断是否需要检定、选择 Trait / Difficulty / 目标、核对卡牌时机与说明风险。Python Runtime 负责骰面、公式、资源变化和已实现的伤害结算。普通行动不需要检定时，直接叙事，不调用 Python。

## 4. 状态与存档

- 当前对话中的最新 Runtime 返回状态，是本场游戏的实时状态权威；在当前会话持续复用。
- `campaign.json` 是跨会话恢复用的存档检查点，不是每次检定都必须读写的远程账本。
- 不为每次普通检定提交 GitHub，不等待 GitHub 写入后才叙事。
- 在明确的存档点更新 Campaign：Session 结束、用户要求保存、准备交接/切换对话，或发生需要立即长期保留的重大状态变化时。
- 存档时将最新 Runtime state / runtime_snapshot 与对应 Session State、Log 一并保存；不需要为每个行动单独创建 receipt 或 commit。
- 新对话或新 Python 环境恢复时，读取最近一次存档与最近交接记录；若当前对话中已有更新的 Runtime 返回状态，应优先使用该状态，不回退到旧检查点。
- 未存档的会话内变化不能被声称已经写入 GitHub。若会话意外中断且没有交接/存档，只能恢复最后一次存档，不得猜测丢失的骰面或资源变化。

不建立第二套 Hope / Fear / HP / Stress / Armor 账本。Session State 只管理 Runtime 未覆盖的状态，例如领域卡指示物、场景位置、NPC 状态、Countdown 与剧情事实。

## 5. 失败处理与玩家呈现

- Python 调用失败、返回结构缺失或状态无法继续时，只暂停受影响的机制结算；不改用 Host / Bridge / Actions，也不临时手掷替代。
- 不重复执行已成功返回的同一逻辑行动，不因叙事需要重掷。
- 玩家只看到 Runtime 返回的 `player_card` / `player_cards` 与允许公开的资源投影。
- 不展示 `runtime_snapshot`、内部事件、GM-only 数据或内部标识。
- Daggerheart 骰子结果必须使用 `Systems/Daggerheart/Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md`。
