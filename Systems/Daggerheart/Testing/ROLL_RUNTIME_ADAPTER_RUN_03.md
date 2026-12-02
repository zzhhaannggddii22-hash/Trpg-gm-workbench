# Daggerheart Roll Runtime Adapter — Automated Run 03

- Date: 2026-12-02
- Branch: main
- Implementation commit: 821689152047d5d3d7a7c015dcf0d13a052aa1c7
- Projection and test commit: 07d8559f8985a5258319ad00a57198d83e68d95a
- GitHub Actions: [Run 46797507688](https://github.com/zzhhaannggddii22-hash/Trpg-gm-workbench/actions/runs/46797507688)

## Results

| Suite | Result | Scope |
|---|---:|---|
| Daggerheart Roll Adapter | 54 / 54 PASS | Action / Reaction / Attack / Spellcast, Experience and Help costs, damage roll/application, snapshot restore, player projection filtering |
| Daggerheart Core reference executor | 109 / 109 PASS | Independent Core rules regression oracle |
| Repository-wide validation | Separate check | RT-16 reports three broken relative links in the archived Blades legacy README snapshot; unrelated to Daggerheart files |

## New coverage since Run 02

- Runtime snapshots preserve roll drafts, dice results, resource-cost events, damage results and application events.
- Hope / Fear / Stress balances are deliberately not duplicated in the snapshot. Restore requires the host to hydrate the current character and GM balances from the authoritative Resource Ledger / runtime state.
- Player-facing roll and damage projections use the generic GM Runtime allowlist: `kind`, `headline`, `result`, `dice`, `choices`, `resource_changes`, `current_resources`, `narrative`, `pending_notice`.
- Player projections exclude GM Fear, internal roll/event IDs, and hidden target identifiers. Hidden Difficulty can be omitted while the GM payload retains it.
- GM and player rendering paths are now separate; tests explicitly inspect GM-only payloads through the GM viewer.

## Boundary

The Python adapter and safe projection contract are implemented and tested. The repository still has no Daggerheart front-end application or production ChatGPT UI connector. The payload is ready for a host renderer, but it is not itself a rendered interactive card. A host must still load the active Campaign Binding, hydrate state from the existing Runtime / Resource Ledger, call the adapter, commit the resulting event envelope through the existing runtime, and render only the authorized player projection.
