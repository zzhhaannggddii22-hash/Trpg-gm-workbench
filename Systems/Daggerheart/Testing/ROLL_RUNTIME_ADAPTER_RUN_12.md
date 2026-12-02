# Daggerheart Roll Runtime Adapter — Automated Run 12

- Date: 2026-12-02
- Branch: main
- Adversary dice / Experience implementation: f6e62aea7d17b2d9193f3597be3075f971995495
- Player projection and validation: 702a2384bc724c0c14b6a33ce7bb67f4e0a67de5
- Tests: 2fde1cad1bc14b75b055efcb9620471d3041d2b6
- GitHub Actions: [Run 46799484631](https://github.com/zzhhaannggddii22-hash/Trpg-gm-workbench/actions/runs/46799484631)

## Results

| Suite | Result | Scope |
|---|---:|---|
| Daggerheart Roll Adapter | 83 / 83 PASS | PC / Adversary rolls, d20 advantage/disadvantage, Fear-paid Experience, damage, safe projections, host events and snapshot recovery |
| Daggerheart Core reference executor | 109 / 109 PASS | Independent Core rules regression oracle |
| Repository-wide validation | FAIL (RT-16) | Three known broken relative links in archived Blades legacy README snapshot; Daggerheart suites pass |

## New coverage since Run 11

- Adversary Advantage rolls an additional d20 and keeps the higher result.
- Adversary Disadvantage rolls an additional d20 and keeps the lower result.
- Adversary Advantage / Disadvantage sources cancel one-for-one; only one extra d20 is ever rolled.
- The GM can spend 1 Fear before the attack roll to add a relevant Adversary Experience modifier.
- Fear cost is a separate idempotent event mapped through the existing Resource Ledger; it does not leak GM Fear balance into the player projection.
- Fear-paid adversary Experience events survive snapshot restore without re-spending Fear.

## Boundary

The Python adapter and its host event contracts are automated-tested. Full adversary stat-block / feature interpretation, production host persistence/read-back, interactive UI and live-scene validation remain NOT TESTED.
