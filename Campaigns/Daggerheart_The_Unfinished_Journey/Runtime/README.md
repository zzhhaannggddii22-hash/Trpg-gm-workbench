# Campaign Runtime｜未竟之旅

本目录保存「未竟之旅」的跨会话 Runtime 存档检查点。

- `state/campaign.json`：最近一次存档中的角色动态资源、Runtime Snapshot 与场景目标状态。
- `state/last_response.json`：最近一次存档时保留的结果上下文；不是每轮检定的强制回执。
- `archives/`：Session 归档或明确战役归档。

正式检定由当前 ChatGPT Python 环境直接加载 `Systems/Daggerheart/Runtime/chat_runtime_cli.py` 与 `roll_runtime.py` 并调用 `process_request()`。每个新 Python 环境加载一次，环境存续期间复用。不存在 Host / Bridge 服务，不调用 GitHub Actions、Vercel Queue、远程轮询或生命周期接口。

当前对话中的最新 Runtime 返回状态是实时权威；本目录的 campaign.json 只用于跨会话恢复。普通骰子检定不写 GitHub。Session 结束、用户明确要求保存、对话交接/切换或重大状态变化时，才更新存档检查点及相关 Session State / Log。

资源所有权：Hope / Stress 位于 `state.characters.<id>`；HP / Armor Slots 位于 `state.damage_targets.<id>`；GM Fear 位于 `state.gm.fear`。Session State 只维护 Runtime 未覆盖的独立状态，不建立第二份 Hope / Fear / HP / Stress / Armor 账本。

2026-12-02 迁移记录：Runtime 状态曾从旧 Bridge 目录迁移至本 Campaign。此记录仅作历史说明；旧 Bridge 代码与服务不再属于正式运行架构。
