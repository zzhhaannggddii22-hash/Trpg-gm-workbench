# Daggerheart｜本地 Python Runtime 执行规范

> 适用：Daggerheart Core Set /《匕首之心》中文版 1.3。
> 用途：仅在快速路径明确触发 Runtime 例外时，当前 ChatGPT Python 环境加载配套的 `chat_runtime_cli.py` 与 `roll_runtime.py` 并调用 `process_request()`；不是普通检定的默认路径。
> 本规范彻底取代旧 Host / Bridge / Actions / Vercel Queue 架构。

## 运行摘编

Python 仅用于快速路径无法安全完成、需事务联动或明确要求的动作。沿本地适配器读取绑定和修订，选择适用操作，验证结果与活动状态。工具中断时保留待决阶段，恢复先检查已提交内容。

## 1. 明确废弃的方案

以下方案全部停止使用，不是备用路径，也不得作为 Preflight 门槛或故障回退：

- GitHub Actions Runtime / Actions Bridge / workflow polling；
- Vercel Bridge、浏览器轮询页、pending request queue、BRIDGE_ACCESS_TOKEN；
- 独立 Host / Bridge 服务、宿主集成契约、远程状态注入与远程回执协议；
- `bind_campaign`、`close_campaign`、`read_status` 等旧 Bridge 生命周期接口；
- 以 GitHub Tree / Commit / ref 更新作为每次骰子检定的前置条件。

旧实现和测试记录不再构成运行依赖。游戏中不得尝试调用或等待这些接口。

## 2. 每个 Python 环境只装载一次（仅限 Runtime 例外）

1. 只有本次行动已满足快速路径 §7 的 Runtime 例外条件，才在当前 ChatGPT Python 环境加载配套的 `chat_runtime_cli.py` 与 `roll_runtime.py`；普通检定、普通攻击和普通资源增量不启动 Python。
2. 首次装载时先将 `roll_runtime` 注册到 `sys.modules`，再导入 `chat_runtime_cli`，确保 CLI 能找到依赖模块。
3. 当前环境存续期间复用已导入模块；不因新一轮行动重新加载。
4. 只有 Python 环境重置，或 Runtime 源码/规则版本确实变化时，才重新加载。
5. 正常 Preflight 和普通游戏中不运行 healthcheck、源码哈希/字节长度核验或自动化测试。

用户上传的 Runtime 文件是当前会话执行来源。仓库中的同名源码用于版本与维护参考；不得悄悄换用不同版本。

> **执行文件版本边界：** 本次优化交付的是一组配套文件 `chat_runtime_cli.py` + `roll_runtime.py`。其中 `roll_runtime.py` 保持用户本次上传版本原样；`chat_runtime_cli.py` 增加了常驻 Session 与复合行动入口。正式运行必须使用这组配套文件，不得将优化版 adapter 与其他版本的 roll_runtime.py 混搭。仓库中的同名文件若尚未包含 `runtime_session_id`、`resolve_pc_attack` 与 `resolve_adversary_attack`，只能作为历史维护参考，不得替代本次交付的执行文件。

## 3. Runtime 例外行动的调用方式

仅对已选定的 Runtime 例外行动使用本节。每个活动 Campaign 使用一个稳定的 `runtime_session_id`。在当前 Python 环境中，adapter 会保留该 Session 的活动 Runtime 实例；例外行动之间只有在缓存与当前 Quick Resource State 一致时才直接复用。

### 首次请求
- 提供 `runtime_session_id`、完整初始 `state`（characters、gm、damage_targets 与必要的 runtime_snapshot）及 operation/input。
- Runtime 初始化一次，并在当前 Python 环境内保留。

### 后续请求
- 继续提供相同的 `runtime_session_id`；不再传入 state 或 runtime_snapshot。
- 默认使用 `response_mode="compact"`：只返回 player_card、host_events 和复合行动结果，不导出完整 state / runtime_snapshot。
- 需要存档或交接时使用 `response_mode="checkpoint"`，取得完整 state 与 runtime_snapshot。
- `response_mode="full"` 保留旧式完整返回兼容性。
- 若 Python 环境重置，使用最近一次存档检查点初始化新 Session。若要主动替换当前缓存状态，传入新 state 并设置 `reset_runtime_session=true`。

### 一次行动的自动阶段
- `resolve_pc_attack`：在一次 Runtime 请求中完成 PC 攻击检定；成功后掷伤害，并对敌方目标自动应用伤害。
- `resolve_adversary_attack`：在一次 Runtime 请求中完成敌方攻击与伤害骰；对 PC 的伤害应用暂停在玩家 Armor Slot 选择处。
- 需要玩家真实决策的预付 Hope、Help、Armor Slot、Death Move 等步骤仍然暂停，不得替玩家决定。
- 其他已有 operation 继续可用。未提供 `runtime_session_id` 的旧式请求保持 stateless/full 行为，便于兼容旧调用。

`process_request()` 的调用入口不变。普通行动不重新导入模块、不运行 healthcheck、不序列化完整快照，也不重复传输历史状态。

## 4. 状态与存档

- 普通快速路径以当前对话中的 Quick Resource State 作为动态资源活动权威；每次只应用已核验的字段增量。
- Runtime 例外期间，Python 实例只管理该事务的执行状态。成功返回后，将核验过的变化并回同一 Quick Resource State；如果快速行动期间相关字段已变化，旧实例不得直接复用。
- `campaign.json` 是跨会话恢复用的存档检查点，不是每次检定都必须读写的远程账本。
- 不为每次普通检定提交 GitHub，不等待 GitHub 写入后才叙事。
- 在明确的存档点更新 Campaign：Session 结束、用户要求保存、准备交接/切换对话，或发生需要立即长期保留的重大状态变化时。
- 存档时将 Quick Resource State 中的当前动态资源写入 Campaign 检查点，并与对应 Session State、Log 一并保存。只有存在仍有效的 Runtime 例外事务快照时才保存该快照；若 Python 缓存已落后于快速路径增量，不得把旧 state / runtime_snapshot 当作当前值写入。
- 新对话恢复时，从最近一次有效存档检查点及有证据的后续增量建立 Quick Resource State；只有实际触发 Runtime 例外时，才据此初始化或安全刷新 Python 实例。不得把旧缓存或无证据的聊天记忆当作更新值。
- 未存档的会话内变化不能被声称已经写入 GitHub。若会话意外中断且没有交接/存档，只能恢复最后一次存档，不得猜测丢失的骰面或资源变化。

不建立第二套 Hope / Fear / HP / Stress / Armor 账本。Session State 只管理 Runtime 未覆盖的状态，例如领域卡指示物、场景位置、NPC 状态、Countdown 与剧情事实。

## 5. 失败处理与玩家呈现

- Python 调用失败、返回结构缺失或状态无法继续时，只暂停受影响的机制结算；不改用 Host / Bridge / Actions，也不临时手掷替代。
- 不重复执行已成功返回的同一逻辑行动，不因叙事需要重掷。
- 玩家只看到 Runtime 返回的 `player_card` / `player_cards` 与允许公开的资源投影。
- 不展示 `runtime_snapshot`、内部事件、GM-only 数据或内部标识。
- Daggerheart 骰子结果必须使用 `Systems/Daggerheart/Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md`。


## 6. 常驻 Runtime 与复合行动快速路径

活动 Python 环境内通过 `runtime_session_id` 复用同一个 Runtime 对象；缓存最多保留 8 个活动 Session。普通请求使用 compact 返回，不传输完整快照。检查点、环境重启恢复和明确交接才使用 checkpoint/full。

复合行动的暂停边界必须由规则和玩家选择决定：
- PC 攻击敌人：攻击 → 命中才掷伤害 → 自动应用敌人伤害。
- 敌人攻击 PC：攻击 → 命中才掷伤害 → 停在 Armor Slot 决策；玩家选择后再调用 apply_damage。
- 任何涉及玩家预付 Hope、Help、或其他明确选择的行动，不得被复合操作绕过确认。

底层规则骰子与资源结算仍由 DaggerheartRollRuntime 负责；优化只减少 Runtime 恢复、快照导出和 Python 请求往返，不改变规则结果。


## 7. 当前默认策略覆盖（2026-12-03）

本节由 `RUNTIME_PERFORMANCE_FAST_PATH.md` 设定，优先于本文件前文中将 Runtime 作为默认骰子执行器的表述。

- 普通检定默认走快速路径：玩家提供骰面时直接使用；否则 GM 直接生成 Hope / Fear 两个 D12 数值。不调用 Python Runtime。
- 普通攻击在同一轮完成命中与伤害处理，不拆成多轮；只有真实玩家选择处暂停。
- 资源使用活动对话中的 Quick Resource State 与增量事件维护，只更新受影响字段，不重读/重写整张人物卡，不全量重算。
- Python Runtime 仅用于复杂联动、状态冲突/恢复/对账、必须依赖 Runtime 事务状态机的机制，或用户明确要求 Runtime 测试。
- 进入 Runtime 例外路径时，本文件原有的模块装载、Session 复用、复合行动、快照和失败处理规范仍然有效。
- GitHub 仍只用于明确检查点和交接，不进入普通行动热路径。

详见 [快速路径第 7 节](./RUNTIME_PERFORMANCE_FAST_PATH.md)。