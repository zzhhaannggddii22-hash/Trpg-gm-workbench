# Daggerheart Roll Runtime Adapter — Automated Run 07

- Date: 2026-12-02
- Branch: main
- Implementation commit: dd510e290b2841e862eb8e937a725c2d0880e8de
- Regression test commit: 5f40c0e6283534181aacf1e399fd5faea5ae1c75
- GitHub Actions: [Run 46798524552](https://github.com/zzhhaannggddii22-hash/Trpg-gm-workbench/actions/runs/46798524552)

## Results

| Suite | Result | Scope |
|---|---:|---|
| Daggerheart Roll Adapter | 64 / 64 PASS | Roll, damage, Help cancellation, host event mapping, snapshots, player projection and Armor Slot constraints |
| Daggerheart Core reference executor | 109 / 109 PASS | Independent Core rules regression oracle |
| Repository-wide validation | FAIL (RT-16) | Three known broken relative links in the archived Blades legacy README snapshot; Daggerheart suites pass |

## New coverage since Run 06

- Damage application now enforces the SRD 2.0 limit of marking at most one Armor Slot per incoming attack.
- Attempting to mark two or more Armor Slots for a single incoming attack is rejected before target state changes.
- Runtime documentation now states the damage application order: Resistance / Immunity before thresholds; Direct Damage cannot be reduced by Armor Slots.

## Rule source

Official Daggerheart SRD v2.0, August 25, 2026:
https://www.daggerheart.com/srd/

Relevant sections:
- Advantage & Disadvantage / Help an Ally
- Hit Points & Damage Thresholds
- Reducing Incoming Damage

## Boundary

The adapter and host event / player projection contracts are automated-tested. Production Resource Ledger persistence and read-back, interactive UI rendering and live-play validation remain NOT TESTED.
