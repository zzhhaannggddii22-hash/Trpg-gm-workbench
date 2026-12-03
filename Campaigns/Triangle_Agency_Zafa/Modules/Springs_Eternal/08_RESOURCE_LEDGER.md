# Resource Ledger｜泉源永恒

- Campaign: `triangle_agency_zafa`
- Module: `springs_eternal`
- Session: `SESSION_01`
- Mission: `springs_eternal/mission_01`
- Status: INITIALIZED / ACTIVE MISSION
- Authority: 本模组内实际资源交易与 Chaos Pool 流水；角色资源基线以正式人物卡为权威。本账本中的开场数值仅为本任务对账引用，不替代人物卡。

## 1. Mission Setup

| 项目 | 已核验结果 | 依据 |
|---|---|---|
| Branch identity | Main City Headquarters（主要城市总部；非 Central City） | Campaign State |
| Branch Loose Ends | 0 | Campaign State，唯一权威 |
| v22 table row | 0–10 | v22 中文印刷页 165 |
| Starting Chaos | 0 | 0–10 row |
| Weather Event count | 0 | 0–10 row |
| Cumulative Branch restrictions | Only restrictions in the Agency employment contract | 0–10 row |
| Weather Event execution | 无天气骰、无 Weather Event | 因 count = 0 |

## 2. Opening Character Resource Baseline (reference only)

| 角色 | Harm | QA 当前 / 上限 | 其他任务资源 | 初始装备 / 补给 | 权威来源 |
|---|---:|---|---|---|---|
| 扎法（Zafa） | 0 | 9/9：Empathy 3、Professionalism 3、Subtlety 3；其余 0 | Commendations 0；Demerits 0；Self-Made 0/4 | Rubber Duck ×1；Normal Briefcase ×1；Ripple Gun ×1（1 charge） | 扎法正式人物卡 §7–9 |
| 程乐言（Lauren Cheng） | 0 | 9/9：Attentiveness 3、Empathy 3、Presence 3；其余 0 | Commendations 0；Demerits 0；Something Gives 0/4 | Inherited Nametag ×1 | 程乐言同行特工人物卡 §6–7 |

以上为本任务启动时从正式人物卡核对的初始基线。后续角色资源变化先按规则结算，再更新各自正式人物卡；本账本只记录任务交易与必要引用。

## 3. Resource Transactions

当前无角色资源变化记录。只追加实际发生、已按规则结算的资源变化；不得把备团推演、未触发事件或预测值写成交易。

| Event ID | 时间 / 场景 | 持有人 | 资源 | Before | Delta | After | 规则 / 事件依据 | 状态 |
|---|---|---|---|---:|---:|---:|---|---|

## 4. Chaos Pool Ledger

- Mission Pool identity: `springs_eternal/mission_01`
- Current public balance: **0**
- Pool lifecycle: CREATED / ACTIVE
- Setup batch: `triangle_agency_zafa/springs_eternal/session_01/batch/mission_setup_001`

| Event ID | 触发 / 来源 | Before | Delta | After | 依据 / 备注 |
|---|---|---:|---:|---:|---|
| `triangle_agency_zafa/springs_eternal/mission_01/chaos_pool_created_001` | NEW_MISSION_POOL_CREATED | N/A | +0 | 0 | 按 v22 Chaos Runtime Protocol §5 新建独立任务池 |
| `triangle_agency_zafa/springs_eternal/mission_01/branch_starting_chaos_granted_001` | BRANCH_STARTING_CHAOS_GRANTED | 0 | +0 | 0 | Branch Loose Ends 0 → 0–10 row，Starting Chaos 0；与创建池分开记录 |
| `triangle_agency_zafa/springs_eternal/mission_01/weather_setup_001` | WEATHER_EVENT_COUNT_RECORDED | N/A | N/A | 0 events | 表格输出 Weather Event count 0；没有天气骰或天气事件 |

## 5. Resource Reconciliation Rules

- 不在本账本建立与正式人物卡竞争的角色资源余额；角色卡是角色资源快照权威。
- Campaign Branch Loose Ends 只读自 `Campaigns/Triangle_Agency_Zafa/CAMPAIGN_STATE.md`。
- 本任务 Chaos Pool 独立于 Campaign Branch Loose Ends；任务结团时清零并关闭，不跨任务继承。
- 任务结束时按 v22 及模组 Closeout Adapter 逐项核对任务资源重置、跨任务保留项与 Campaign 级变化。
- 每笔更正采用追加记录，保留原始交易与更正依据；不得静默覆盖历史。
