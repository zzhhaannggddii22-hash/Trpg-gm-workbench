# Campaign Runtime｜未竟之旅

本目录是「未竟之旅」战役动态状态的唯一权威位置。

- `state/campaign.json`：正式绑定、角色动态资源、Runtime Snapshot、revision 与幂等记录。
- `state/last_response.json`：最近一次已提交操作的执行回执。
- `archives/`：正式 close_campaign 生成的不可覆盖归档。

正常检定由 ChatGPT Host 协调本地 Python 内核执行 `Systems/Daggerheart/Runtime/` 中的权威 Runtime，再将完整状态与回执作为同一个 Git commit 写回本目录。遵循 `Systems/Daggerheart/Runtime/LOCAL_PYTHON_HOST_ORCHESTRATION_PROTOCOL.md`。GitHub Actions 不作为正常路径，也不静默回退。

资源所有权：Hope / Stress 在 `runtime_state.characters.<id>`；HP / Armor Slots 在 `runtime_state.damage_targets.<id>`；GM Fear 在 `runtime_state.gm.fear`。Session State 只保存只读投影和未纳入 Runtime 的状态。

2026-12-02 迁移：从 `personal-context-archive/TRPG/Daggerheart_Runtime_Bridge/` 迁入本目录。保留人物卡绑定；清除测试/错误检定历史与请求去重历史；藏法恢复初始资源 Hope 2、Stress 0、HP 0、Armor Slots 0、GM Fear 0。revision 从 12 递增至 13。Session 01 仍未开始。
