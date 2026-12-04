# Daggerheart Session State Ledger — Minimal Template

> Copy per session / scene. Use only fields relevant to the scene; this is a lightweight tracking aid, not a new game mechanic.

## 运行摘编

活动资源取最近已验证值。每次状态变化记录明确角色、关联事件、前值、增量、后值与应用阶段。同一事件重放复用结果，缺字段时核对快照和流水。玩家投影只公开当场可知状态。

## Binding
- Rule set / version:
- Expansion scope:
- PC count / Tier:
- Campaign adaptation:

## PC Snapshot
| PC | Level / Tier | HP | Stress / Vulnerable | Hope / available Hope Slots | Armor Slots | Death status / Scars | Traits / Evasion / Proficiency |
|---|---|---|---|---|---|---|

## Loadout / Gear
- Active Domain Cards (usage / refresh triggers):
- Vault:
- Active weapons / inventory weapons:
- Armor / thresholds / Armor Score:
- Gold / consumables:

## Scene
- Spotlight holder / side:
- GM Turn status / entry trigger:
- Adversary Spotlight usage this GM Turn (only relevant enemies; include applicable feature grants / repeat limits):
- Trigger-watch features (only relevant pending Reactions / active Passives; do not duplicate full Stat Blocks):
- Location / scene facts:
- Current objective:
- Range / position relationships (only where relevant):
- NPC motives:
- Enemy stat blocks / current HP-Stress:
- Pools / tokens / Evolution:
- Environment features:
- Fear (0–12): current authoritative balance; on change, append a brief reason beside the update (e.g. 6→5, spend 1: adversary Fear Feature). No separate full Fear transaction ledger or routine balance audit.
- Per PC: Hope maximum (6 minus permanently lost Hope Slots), Vulnerable (true while Stress is full), Death status (Alive / Awaiting Death Move / Unconscious / Dead), and Scar history.

## Adversary lifecycle (only when relevant)
| Instance ID | Stat Block | Lifecycle state | HP marked | Stress marked | Conditions / Tokens | Scene Evolution used? | Scene feature uses | Position anchor | Last transition event |
|---|---|---|---:|---:|---|---|---|---|---|

- Lifecycle states: Active / Defeated / Reactivated / Reformed / Returned / Evolved / Replaced / ObjectPhase / Hatched.
- Track each entity instance separately, even when several use the same Stat Block.
- On transition, apply only explicitly stated HP / Stress / Condition / Token resets; unspecified state inheritance remains pending rather than silently cleared or copied.
- Evolution is limited to once per enemy per scene. Phase Change is tracked separately unless a specific rule says otherwise.
- Returned / reformed / replaced enemies gain Spotlight only when the relevant Feature explicitly grants it.

## Countdown
| Name | Type | Start | Current | Advance trigger | Last advanced by | Outcome at 0 / Reset |
|---|---|---:|---:|---|---|---|

- Standard / Dynamic / Progress / Consequence / Loop / Long-term / Feature-defined：按各自触发器追踪，不默认共用推进规则。
- 每次推进记录触发事件，避免同一 Action Roll 或 Feature Trigger 重复推进。

## Conditions / effects
| Target | Condition / effect | Source | Start event | Clear / refresh trigger |
|---|---|---|---|---|

## Advancement / Death state
- Current Level / Tier per PC:
- Advancement slots selected / remaining:
- Tier Achievement applied (Lv2 / Lv5 / Lv8):
- Damage Threshold increase applied:
- New Domain Card / Vault / Loadout update:
- Death Move choice / outcome (if any):
- Death status / wake condition (if unconscious):
- Scars / Hope Slots permanently crossed out / current Hope maximum:

## Transaction log (only meaningful state changes)
| Event / Rule ID | Roll or trigger | Before | Delta | After | Committed? |
|---|---|---|---|---|---|

## Rest / refresh
- Consecutive completed Short Rests since last completed Long Rest (0–3):
- Interrupted Long Rest counter ruling pending? (count_as_short / reset_as_long / preserve; resolve before next rest):
- Last Rest type / interrupted state:
- Current rest type / interrupted? (Short / Long / no; yes / no):
- Downtime moves used per PC (max 2 each):
- PC rest benefits actually granted (for interrupted-rest resolution):
- GM Fear rest consequence resolved? (yes / no / table ruling pending):
- Interrupted-rest GM Fear ruling resolved? (yes / no / table ruling pending):
- GM Long-term Countdown advancement (chosen countdown / advanced? / table ruling pending):
- Per-rest / per-short-rest / per-long-rest refreshes actually applied:
- Effects ending at next rest / next long rest:
- Pending refresh triggers:

## Session resume integrity
- Last committed transaction:
- Unresolved rule / source issue:
- Never re-roll or re-apply already committed changes.
