# Resource Ledger｜泉源永恒

- Campaign: `triangle_agency_zafa`
- Module: `springs_eternal`
- Status: EMPTY / NOT INITIALIZED
- Authority: 本模组内实际资源交易与余额流水；角色资源的开场基线以正式人物卡及 Session Preflight 对账结果为准。
- Runtime boundary: 本账本建立不代表任务已初始化。当前没有 Chaos Pool、任务资源交易或游戏事件。

## 1. 初始化边界

| 项目 | 当前状态 | 初始化时机 / 权威来源 |
|---|---|---|
| Chaos Pool | NOT CREATED | 仅在用户授权开始后，按 v22 Chaos Runtime Protocol 的任务初始化流程创建 |
| Starting Chaos | 0（当前 Branch Loose Ends = 0 对应 0–10 行） | 任务初始化时重新读取 Campaign State 并查表；不得在此提前发放 |
| Weather Events | 0（当前 Branch Loose Ends = 0 对应 0–10 行） | 任务初始化时按 v22 与 Campaign Binding 执行 |
| 扎法 Harm / QA / 其他角色资源 | NOT RECONCILED FOR THIS MISSION | Preflight 从扎法正式人物卡读取并核对 |
| 程乐言 Harm / QA / 其他角色资源 | NOT RECONCILED FOR THIS MISSION | Preflight 从程乐言正式人物卡读取并核对 |
| Branch Loose Ends | 0 | Campaign State 是唯一权威；本账本不复制或修改该累计值 |

## 2. 资源交易流水

当前无记录。只追加实际发生、已按规则结算的资源变化；不得把备团推演、未触发事件或预测值写成交易。

| Event ID | 时间 / 场景 | 持有人 | 资源 | Before | Delta | After | 规则 / 事件依据 | 状态 |
|---|---|---|---|---:|---:|---:|---|---|

## 3. Chaos Pool 流水

当前 Chaos Pool 尚未创建，无余额、收入或支出记录。任务初始化时建立初始记录，Starting Chaos 与池创建分开记账；之后每次增减均追加事件。

| Event ID | 触发 / 来源 | Before | Delta | After | 依据 / 备注 |
|---|---|---:|---:|---:|---|

## 4. 资源对账规则

- 不在本账本重复维护人物卡权威字段；仅记录任务内实际变化及对账引用。
- Campaign Branch Loose Ends 只读自 `Campaigns/Triangle_Agency_Zafa/CAMPAIGN_STATE.md`。
- 任务开始前不创建 Chaos Pool，不执行 Weather Events，不发放 Starting Chaos。
- 任务结束时按 v22 及模组 Closeout Adapter 逐项核对任务资源重置、跨任务保留项与 Campaign 级变化。
- 每笔更正采用追加记录，保留原始交易与更正依据；不得静默覆盖历史。
