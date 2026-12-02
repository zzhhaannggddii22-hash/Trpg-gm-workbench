# Daggerheart Roll Runtime Adapter — Automated Run 08

- Date: 2026-12-02
- Branch: main
- Armor feature override implementation: 78446b98ecd613e687c7b767703e084a502f93fd
- Tests: b3e466cdbb8b9b1748c28896ea45ee393c7be795
- GitHub Actions: [Run 46798667757](https://github.com/zzhhaannggddii22-hash/Trpg-gm-workbench/actions/runs/46798667757)

## Results

| Suite | Result | Scope |
|---|---:|---|
| Daggerheart Roll Adapter | 66 / 66 PASS | Roll, damage, projection, host events, snapshots, Help cancellation and Armor feature overrides |
| Daggerheart Core reference executor | 109 / 109 PASS | Independent Core rules regression oracle |
| Repository-wide validation | FAIL (RT-16) | Three known broken relative links in the archived Blades legacy README snapshot; Daggerheart suites pass |

## New coverage since Run 07

- Default damage application allows one Armor Slot per incoming attack.
- The host can explicitly supply a higher per-hit slot limit when an active feature permits additional Armor Slots (for example, a card feature).
- The host can explicitly supply a higher severity-reduction value when the equipped armor grants it (for example, Full Fortified Armor).
- These overrides are opt-in data from active character equipment / features; the adapter does not infer them from card names or silently relax the default rule.
- Feature-specific costs (such as Stress required to use an extra Armor Slot) must be validated and paid by the host before the override is supplied.

## Boundary

This is automated adapter conformance, not live play. Production character-sheet hydration, card-feature interpretation, Resource Ledger persistence/read-back, UI rendering and short-scene validation remain NOT TESTED.
