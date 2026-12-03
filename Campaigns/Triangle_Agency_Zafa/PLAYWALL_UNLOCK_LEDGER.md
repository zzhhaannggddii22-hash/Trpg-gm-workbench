# 扎法 Campaign｜Playwall 解锁与幕间成长账本

> Campaign: `triangle_agency_zafa`
> System: Triangle Agency /《三角机构》中文 v22
> Status: INITIAL BASELINE — 尚无任务结团或轨迹标记
> Information class: GM-only
> Authority: 中文 v22 + `Systems/Triangle_Agency/Rule_Reference/02_PLAYWALL_UNLOCK_AND_INTERMISSION_PROTOCOL.md`
> Scope: 仅记录扎法在本 Campaign 的 Work/Life Balance 标记、Playwall 授权、Time 与幕间成长事务。不得继承 Zarek Campaign 的任何记录。

## 1. 当前基线

| 项目 | 当前确认状态 |
|---|---|
| 已完成正式任务 | 0 |
| 当前幕间 | NONE — 尚未发生首次结团 |
| 可用 Time | 0（尚未完成任务，没有发放任务间 Time） |
| Competency 标记 | 0 |
| Reality 标记 | 0 |
| Anomaly 标记 | 0 |
| Playwall 授权 | NONE |
| 已读取 Playwall 文档 | NONE |
| Time 支出次数 | 0 |
| Time 支出产生的跨轨迹划除 | 0 |
| 当前幕间状态 | NOT OPENED |

扎法正式人物卡是角色 QA、轨迹与资源快照的权威入口。本账本只承担 Campaign 级标记事件与 Playwall 授权审计，不复制人物卡的全部状态。

## 2. Time 分配政策（Campaign GM Adaptation）

- 每次正式任务结团后，扎法获得 **1 Time**。
- 这是本 Campaign 对 v22 开放的“每次任务之间可用 Time 数量”的具体配置；任务结团前不提前发放，结团后单独记录奖励与可用余额。
- 初始可用 Time 为 0。第一次任务结团后发放 1；之后每次结团再发放 1。未使用的 Time 可以保留，直到实际支出或 Campaign 结束；若 v22 其他规则要求调整，则按其规则处理。
- 先按 Mission Superlatives 等规则处理免费轨迹标记，再按玩家选择逐笔花费可用 Time。免费标记与 Time 支出分开记录。
- 这是当前战役的初始节奏配置；完成两次正式任务后，在幕间复盘成长节奏是否合适。任何调整只对未来结团生效，不追溯改动既有奖励或消费。

## 3. 轨迹与代码定位边界

- 三条 Work/Life Balance 轨迹的标记与划除必须按中文 v22 的实际表单路径处理。
- Competency 轨迹代码位置已由系统协议核实：第 3、6、9、12、15、18、21、24、27 格分别为 A3、D4、G3、J3、N3、Q3、T3、W8、Y2。
- Reality 与 Anomaly 的代码位置必须在实际标记涉及对应格位时，按 v22 表单视觉和角色实际表单核验；不得从无序代码清单推测格位。
- Anomaly 轨迹的主要 Time 收益已由 v22 可读规则正文核实，详见模组 GM Prep。当前三条轨迹均无标记、无 Playwall 授权，因此尚无需要定位或读取的 Anomaly 代码文档。未来实际标记 Anomaly 格时，再依据角色实际表单的精确格位检查代码；只读取该格实际授权的文档。
- 当前三条轨迹均无标记，尚无 Playwall 文档授权。角色卡或问卷上出现的代码不构成解锁；未发生标记时，无需预先核对或读取对应代码文档。
- 每次 Time 支出都必须标记所选轨迹最早可用格，并按规则划除另外两条轨迹各一个末端可用格；免费 Mission MVP、Probation 等标记不执行 Time 支出的跨轨划除，除非具体规则另有规定。
- 每一次标记（包括免费标记）都必须检查该格是否印有 Playwall 代码。

## 4. 首次结团后的幕间事务顺序

依照系统专题协议执行，不把本节当作额外规则：

1. 确认模组结团结果、奖励、处分及适用的自动重置。
2. 对账跨任务持续资源与任务结束重置资源。
3. 确认本 Campaign 适用的 Time 奖励与可用余额。
4. 结算适用的 Mission Superlatives 与免费轨迹标记。
5. 玩家决定是否支出可用 Time、选择哪条轨迹；逐笔执行轨迹标记、跨轨划除、轨迹收益。
6. 每次标记后检查精确格位的 Playwall 代码；仅读取刚刚获得授权的文档，处理满足条件的效果。
7. 结合任务后果与角色生活，邀请玩家选择是否展开 Life Scene、Work Scene、Power Scene；NPC 可按自身目标主动联系或行动，但不替玩家作决定。
8. 更新人物卡、此账本、模组 Runtime / Session 记录及玩家便笺中适用的投影。
9. 读回核对每笔 Time、标记、划除、代码、解锁、效果和余额。
10. 所有强制事务均已完成，或有明确 BLOCKED / DEFERRED 原因后，才关闭幕间并允许进入下一模组 Preflight。

**幕间可以有叙事场景，也可以简洁快进；机械事务不能漏。** Life / Work / Power 不要求每次全部出现，不设固定场景数量。场景本身不自动消耗 Time、改变关系数值、购买物品或恢复资源。

## 5. 追加式标记事件记录

当前没有历史事件。未来每一笔轨迹标记单独追加，不覆盖原记录：

```yaml
mark_event_id: "triangle_agency_zafa/playwall/<module>/<sequence>"
module_id: ""
source_event_id: ""
mark_source: TIME_SPEND | MISSION_MVP | PROBATION | OTHER_RULE
track: COMPETENCY | REALITY | ANOMALY
box_position: null
box_state_before: AVAILABLE_UNMARKED
box_state_after: MARKED
time_spent: false
time_balance_before: null
time_balance_after: null
cross_outs:
  - track: ""
    box_position: null
track_benefit:
  description: ""
  status: APPLIED | PARTIAL | DEFERRED | UNKNOWN
playwall:
  code: NONE
  authorization: NO_CODE | UNLOCKED | BLOCKED_OR_UNKNOWN
  source_ref: null
  retrieval_status: NOT_APPLICABLE | RETRIEVED | BLOCKED_OR_UNKNOWN
  effect_status: NOT_APPLICABLE | APPLIED | PARTIAL | DEFERRED | UNKNOWN
evidence_refs: []
notes: ""
```

历史更正必须追加更正记录并指向原事件，不删除或静默覆盖原始记录。缺少表单坐标、来源或文档版本时保留 UNKNOWN。

## 6. 幕间场景记录边界

Life / Work / Power 场景的实际发生记录进入对应 Session Log / Campaign 交接，不在此账本复制完整剧情。此账本只引用相关事件，并记录影响轨迹、Time、Playwall 授权或成长状态的正式事务。

- Life：住所、关系人物、朋友、社区、个人义务、休息与生活。
- Work：部门、同事、管理层、报告、评估、机构文化、资源申请与工作压力。
- Power：扎法与梦境异常、能力、Reality、身份及力量后果的关系。

普通生活不必伪装成线索或任务钩子；NPC 主动行为是机会，不是玩家必须接受的任务。

## 7. 首次幕间关闭检查

- [ ] 任务奖励、处分与自动重置完成核算。
- [ ] Time 奖励与可用余额有明确来源。
- [ ] Mission Superlatives 逐项核验。
- [ ] 所有免费轨迹标记已检查精确代码。
- [ ] 每笔 Time 支出均已完成两条其他轨迹的末端划除。
- [ ] 每个新标记的轨迹收益已应用。
- [ ] 所有新授权 Playwall 文档均已读取并处理适用效果，或明确阻塞/延期。
- [ ] 玩家明确选择的成长、购买与场景决定已记录；未决定的选项保持开放。
- [ ] 扎法人物卡、账本、Runtime 与玩家便笺的相关状态已读回对账。
- [ ] 下一模组 Preflight 所需的时间锚点、关系变化、NPC 承诺、资源和未结事项已交接。

幕间关闭不等于自动启动下一模组；下一模组仍须独立满足 READY 与 Session Preflight 条件。
