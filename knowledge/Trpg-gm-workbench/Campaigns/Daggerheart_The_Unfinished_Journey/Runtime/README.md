# Campaign Runtime｜未竟之旅

本目录保存「未竟之旅」的跨会话 Runtime 存档检查点，以及必要时进行精确结算的状态快照。

- state/campaign.json：最近一次存档中的角色动态资源、Runtime Snapshot 与场景目标状态。
- state/last_response.json：最近一次存档时保留的结果上下文；不是每轮检定的强制回执。
- archives/：Session 归档或明确战役归档。

## 默认运行方式
日常游玩采用快速模式，**默认不调用 Python Runtime**。Hope / Fear 双骰可由 GM 快速生成，也可由玩家直接提供（左 Hope、右 Fear）；GM 使用已绑定的静态角色数据与当前活动资源记录，直接完成检定、命中、伤害和资源增量更新。

当前活动对话维护一份紧凑的 Quick Resource State，作为动态资源的唯一活动账本。每名 PC 级 L3 伙伴各自拥有独立的资源字段和状态，不得复制藏法资源，也不得把三人资源合并为共享余额。普通行动只更新本次明确发生的变化；不从人物卡或聊天历史重新计算余额，不重复读取完整人物卡，不为每轮行动写 GitHub。

## Runtime 例外
仅在复杂多阶段结算、难以可靠手动处理的规则边缘情况、状态冲突恢复、角色绑定/迁移，或玩家明确要求精确/可复现/审计级执行时，才调用 Runtime。

需要调用时，当前 ChatGPT Python 环境可加载 Systems/Daggerheart/Runtime/chat_runtime_cli.py 与 roll_runtime.py 并调用 process_request()。每个新 Python 环境加载一次，环境存续期间复用。不存在 Host / Bridge 服务，不调用 GitHub Actions、Vercel Queue、远程轮询或生命周期接口。

Runtime 成功返回后，以返回状态更新活动 Quick Resource State。当前活动记录是本会话实时资源权威；本目录的 campaign.json 是跨会话存档检查点。Session 结束、明确交接/切换、用户要求保存或重大状态变化时，才更新检查点及必要的 Session State / Log。

## 资源归属
- 每名角色的 Hope / Stress 独立维护。
- 每名 PC 及 PC 级 L3 伙伴的 HP / Armor Slots 独立维护。
- GM Fear 是全场 GM 资源，不属于任何单一角色。
- Session State 只维护 Runtime 未覆盖的独立状态，不建立第二份 Hope / Fear / HP / Stress / Armor 账本。
- 领域卡指示物、物品、位置、NPC 状态等继续由各自明确的 Session State 来源管理。

2026-12-02 迁移记录：Runtime 状态曾从旧 Bridge 目录迁移至本 Campaign。此记录仅作历史说明；旧 Bridge 代码与服务不再属于正式运行架构。
2026-12-03：默认执行协议改为快速模式 + 单一活动资源记录；Runtime 仅作为例外结算与恢复工具。
