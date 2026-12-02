# Daggerheart Runtime Hardening — 2026-12-02

## Implemented

- Production Bridge rejects `test_mode=true` and injected dice fields. Test-only deterministic dice remain available to isolated tests.
- Attack drafts persist the exact weapon profile selected from the bound sheet. Damage preparation reads that profile instead of silently reverting to the primary weapon. Older snapshots without a profile retain a compatibility fallback.
- A resolved damage result can be applied independently to multiple targets. Idempotency is scoped to `(damage_id, target_id)`; each target receives its own application event.
- Damage host events carry explicit `death_move_required` and `adversary_defeated` trigger signals.
- The CLI emits the complete cost/outcome host event sequence for committed rolls. The private Bridge returns `host_events` to the GM caller and stores them for duplicate-request replay.
- Runtime snapshots retain unresolved drafts and a bounded recent history (12 recent roll/damage records; 24 recent damage-application idempotency records). Snapshot serialization copies values and does not mutate live Runtime state. The CLI rejects snapshots above 192 KiB before returning them.
- Bridge self-tests were removed from the live player-request workflow. They now run in the separate validation workflow, alongside Runtime regression tests.
- Character-sheet migration refreshes derived HP maximum (when explicitly supplied), Armor Slots, per-slot reduction, per-hit Armor Slot limit, major/severe thresholds, and the Evasion projection from the new static sheet. Existing HP and Armor marks are preserved; migration is rejected rather than silently discarding marks when a new maximum is lower.

## Verified

The private GitHub Actions validation run completed successfully:
- Bridge validation and bound-sheet regression tests: passed.
- Runtime regression tests for multi-target damage, target-scoped idempotency across snapshot restore, selected weapon profile persistence, bounded snapshots, and cost/outcome event emission: passed.

The live request workflow also completed successfully after removal of the test step. These checks validate the committed code paths; they do not constitute a full campaign playthrough.

## Deliberately still outside this adapter

The current Runtime remains a roll, damage, and resource-event adapter—not a complete campaign-state engine. The following operations are not yet executable Runtime APIs and must not be represented as automated:

- General Stress marking/clearing, HP healing, rest/downtime recovery, and general condition application/removal.
- Full PC Death Move resolution after the signal is raised.
- Spotlight / GM Turn scheduling, Countdown progression, and generic adversary Action / Reaction / Passive feature dispatch.
- Evolution / phase-change lifecycle execution and Minion / Horde-specific damage handling.

These need separate, rule-accurate interfaces. They should be added only when their exact Chinese 1.3 procedure and state ownership are established; narrative-only GM decisions should remain outside the mechanical adapter.

## Open audit items

- Multi-target adversary attack semantics still need confirmation against the Chinese 1.3 rules before implementation. Multi-target damage application is now supported, but this does not imply that one adversary attack roll automatically hits every target.
- Multi-target adversary attack semantics still need confirmation against the Chinese 1.3 rules before implementation. Multi-target damage application is now supported, but this does not imply that one adversary attack roll automatically hits every target.
- The snapshot history window is intentionally bounded. Long-term campaign history belongs in the campaign archive, not in every live Runtime request.
