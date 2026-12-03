# Campaign State｜triangle_agency_zafa

> Authority: Campaign-level persistent state. This file is the sole source for Branch identity and cumulative Branch Loose Ends in this Campaign.
> System: Triangle Agency / 中文 v22
> Current phase: MISSION INITIALIZED / NOT ENTERED — SESSION_01 opening pending.
> Do not inherit any values from Campaigns/Zarek.

## 1. Branch identity and persistent pressure

**Branch identity ruling:** In this Campaign, “Branch” refers to the Agency headquarters in the major city. It does not refer to Central City. This identity is confirmed; it must not be conflated with the separate numerical Branch Loose Ends total.

| Field | Current value | Evidence |
|---|---|---|
| Agency Branch | **Main City Headquarters（主要城市总部；非 Central City／中心城）** | Player-confirmed Campaign setting, 2026-12-03 |
| Branch Loose Ends total | **0** | Player-confirmed initial Campaign value, 2026-12-03; no missions or mutations have occurred |
| Last verified event / time anchor | NONE | No mission or prior Campaign event |
| Weather Event history | NONE RECORDED | No mission initialization has occurred |
| Cumulative Branch restrictions | **Only restrictions in the Agency employment contract** | v22 printed-page-165 table, 0–10 row |

**Mission-start table result (v22 printed page 165):** Current Branch Loose Ends = 0, so the 0–10 row applies: Starting Chaos 0; Weather Events 0; cumulative restriction is only the Agency employment contract. Re-check the current total at every future mission boundary.

## 2. Mission setup dependency

For each new mission, use Systems/Triangle_Agency/Rule_Reference/03_CHAOS_RUNTIME_PROTOCOL.md §5:

1. Verify the current Branch identity and Branch Loose Ends total from this Campaign's authoritative state.
2. Resolve the exact threshold row.
3. Record Starting Chaos, Weather Event count, and cumulative Branch restrictions as separate outputs. Current verified result: 0–10 row → Starting Chaos 0; Weather Events 0; only Agency employment contract restrictions.
4. Create that mission's Chaos Pool at 0, then apply Starting Chaos as a separate grant.
5. Run Weather Events according to v22 and the active Campaign Binding.
6. Preserve persistent Branch state separately from the mission Pool.

If the Branch value becomes unavailable or disputed, only dependent outputs return to PENDING. Do not interpolate a threshold or substitute a prior Campaign's value.

## 3. Campaign history

- SESSION_01 / Springs Eternal mission_01：已完成任务初始化（Chaos Pool created at 0; Starting Chaos +0 applied; Weather Event count 0），但开场尚未呈现，尚无游戏内事件或时间推进。

No missions completed. Initial Branch Loose Ends was explicitly set to 0 by the player. No Branch Loose Ends have been added or removed in this Campaign. No Weather Events have been resolved.

## 4. Source and update rules

- Current value must come from a verified Campaign/Branch record, not from system-wide rules, a different Campaign, an old mission snapshot, or a model inference.
- An escaped Anomaly adds 7 Loose Ends to this Campaign's Branch total when such an event actually occurs.
- Every other increase/decrease must cite its actual v22 rule/event and preserve before/delta/after.
- Corrections are append-only and must preserve the previous value and evidence.
