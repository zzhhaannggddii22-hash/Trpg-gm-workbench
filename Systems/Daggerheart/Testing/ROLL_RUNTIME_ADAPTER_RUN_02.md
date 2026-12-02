# Daggerheart Roll Runtime Adapter — Automated Run 02

- Date: 2026-12-02
- Branch: main
- Implementation commit: a89e4f574fd2dcd37ef790f9cf8c69ab3afeb39a
- Test commit: f9e46f5eeac2166d19fe8624f02b7e12488ad961
- GitHub Actions: [Run 46797178372](https://github.com/zzhhaannggddii22-hash/Trpg-gm-workbench/actions/runs/46797178372)

## Results

| Suite | Result | Scope |
|---|---:|---|
| Daggerheart Roll Adapter | 47 / 47 PASS | Roll, resource costs, damage roll and damage application |
| Daggerheart Core reference executor | 109 / 109 PASS | Independent Core rules regression oracle |
| Repository-wide validation | Separate check | RT-16 currently reports three broken relative links in an archived Blades legacy README snapshot; not caused by Daggerheart changes |

## New coverage since Run 01

- Help an Ally dice stack correctly with the acting PC's own Disadvantage; Help dice compete with the acting PC's own Advantage, with only the highest applicable advantage die added.
- Experience modifiers are itemized and each costs 1 Hope; costs are paid at roll confirmation, before the result is exposed.
- Pre-roll costs are recorded as a separate idempotent event, and retrying a roll does not pay again.
- Spellcast success routes to effect resolution by default; only explicitly damaging Spellcasts open a damage roll.
- Weapon damage dice scale with Proficiency while flat modifiers apply once.
- Critical attacks add the maximum possible value of the damage dice, not the flat modifier.
- Damage application resolves resistance, immunity, thresholds, Armor Slot severity reduction, direct damage restrictions and idempotent HP application.

## Explicit limitations

- Damage application operates on an in-memory DamageTargetState; it is not yet synchronized with persistent character sheets or campaign snapshots.
- The adapter does not yet interpret weapon / domain-card text to construct damage groups automatically. The host supplies the groups and modifiers.
- Group Action and Tag Team are not yet implemented.
- No production chat UI is connected. The roll and damage card payloads are structured rendering contracts, not rendered UI components.
- Damage application records HP and Armor Slot state, but does not itself choose narrative consequences, Death Moves, enemy reactions or Countdown changes.
