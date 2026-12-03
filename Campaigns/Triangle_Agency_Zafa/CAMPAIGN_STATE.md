# Campaign State｜triangle_agency_zafa

> Authority: Campaign-level persistent state. This file is the sole source for Branch identity and cumulative Branch Loose Ends in this Campaign.
> System: Triangle Agency / 中文 v22
> Current phase: PREP — no mission has started.
> Do not inherit any values from Campaigns/Zarek.

## 1. Branch identity and persistent pressure

**Branch identity ruling:** In this Campaign, “Branch” refers to the Agency headquarters in the major city. It does not refer to Central City. This identity is confirmed; it must not be conflated with the separate numerical Branch Loose Ends total.

| Field | Current value | Evidence |
|---|---|---|
| Agency Branch | **Main City Headquarters（主要城市总部；非 Central City／中心城）** | Player-confirmed Campaign setting, 2026-12-03 |
| Branch Loose Ends total | UNKNOWN — not yet established | No Campaign-owned starting value or ledger found |
| Last verified event / time anchor | NONE | No mission or prior Campaign event |
| Weather Event history | NONE RECORDED | No mission initialization has occurred |
| Cumulative Branch restrictions | UNKNOWN / NOT INITIALIZED | Depends on verified Branch Loose Ends threshold |

**Important:** UNKNOWN is not 0. The system's printed-page-165 table requires the current Branch Loose Ends total before each mission. No mission Pool may be initialized with assumed zero while this field remains unknown.

## 2. Mission setup dependency

For each new mission, use Systems/Triangle_Agency/Rule_Reference/03_CHAOS_RUNTIME_PROTOCOL.md §5:

1. Verify the current Branch identity and Branch Loose Ends total from an authoritative Campaign source.
2. Resolve the exact threshold row.
3. Record Starting Chaos, Weather Event count, and cumulative Branch restrictions as separate outputs.
4. Create that mission's Chaos Pool at 0, then apply Starting Chaos as a separate grant.
5. Run Weather Events according to v22 and the active Campaign Binding.
6. Preserve persistent Branch state separately from the mission Pool.

If the Branch value remains unavailable, only dependent outputs stay PENDING. Do not invent a value, interpolate a threshold, or substitute a prior Campaign's value.

## 3. Campaign history

No missions completed. No Branch Loose Ends have been added or removed in this Campaign. No Weather Events have been resolved. No historical value is implied by the absence of events.

## 4. Source and update rules

- Current value must come from a verified Campaign/Branch record, not from system-wide rules, a different Campaign, an old mission snapshot, or a model inference.
- An escaped Anomaly adds 7 Loose Ends to this Campaign's Branch total when such an event actually occurs.
- Every other increase/decrease must cite its actual v22 rule/event and preserve before/delta/after.
- Corrections are append-only and must preserve the previous value and evidence.
