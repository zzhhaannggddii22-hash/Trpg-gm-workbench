# Daggerheart Runtime Hardening — 2026-12-02

## Implemented

- Production Bridge rejects `test_mode=true` and injected dice fields. Test-only deterministic dice remain available to isolated tests.
- Attack drafts persist the exact weapon profile selected from the bound sheet. Damage preparation reads that profile instead of silently reverting to the primary weapon. Older snapshots without a profile retain a compatibility fallback.
- A resolved damage result can be applied independently to multiple targets. Idempotency is scoped to `(damage_id, target_id)`; each target receives its own application event.
- Damage host events carry explicit `death_move_required` and `adversary_defeated` trigger signals.
- The CLI emits the complete cost/outcome host event sequence for committed rolls. The private Bridge returns `host_events` to the GM caller and stores them for duplicate-request replay.
- Runtime snapshots retain unresolved drafts and a bounded recent history (12 recent roll/damage records; 24 recent damage-application idempotency records). Snapshot serialization copies values and does not mutate live Runtime state. The CLI rejects snapshots above 192 KiB before returning them.
- Bridge self-tests were removed from the live player-request workflow. Code-only pushes no longer replay the current campaign request; tests run in the separate validation workflow alongside Runtime regression tests. The live workflow triggers only on a new request file; receipt / campaign persistence retries safe fetch-rebase-push up to three times and never force-pushes.
- Character-sheet migration refreshes derived HP maximum (when explicitly supplied), Armor Slots, per-slot reduction, per-hit Armor Slot limit, major/severe thresholds, and the Evasion projection from the new static sheet. Existing HP and Armor marks are preserved; migration is rejected rather than silently discarding marks when a new maximum is lower.
- Character state now includes the live Hope maximum (reduced permanently by Scars), Scar records, Vulnerable, and death status. Automatic Hope gains respect the reduced maximum.
- Stress operations now maintain Vulnerable correctly. When Stress is already full, additional Stress marks HP instead; reaching the last HP raises the pending Death Move signal. Clearing at least 1 Stress removes Vulnerable.
- Death Move is now an executable state transition. Damage or Stress overflow can set `awaiting_death_move`; the three choices resolve through a dedicated operation, with bound character Level supplied by the Bridge. Avoid Death records the d12 Scar check and Hope Slot loss, Risk It All resolves Duality Dice and recovery allocation, and Blaze of Glory requires explicit GM approval, emits an automatic-Critical final-action handoff, then requires a separate completion event to mark the PC dead. Unconscious PCs cannot act or be targeted; healing at least 1 HP or completing a Long Rest wakes them.
- Short / Long Rest now resolve as one transaction: at most two Downtime Moves per PC (plus explicit environment-granted moves), bound Tier for recovery rolls, Prepare participation, GM Fear gain, and the consecutive-Short-Rest limit. Interrupted Long Rest accepts Short Rest move choices, not Long Rest move choices. The rest counter and any unresolved interrupted-Long-Rest counter ruling persist in the Runtime snapshot.
- Interrupted Short Rest grants no PC benefits; interrupted Long Rest grants only Short Rest equivalents. Per DH-I-019, interrupted-rest GM Fear / Countdown consequences remain an explicit table-ruling handoff rather than being silently applied or treated as zero.
- Rest events expose free Domain Loadout / Vault adjustment availability, refresh triggers, environment overrides, pending project decisions, separate Fear / wake events, and the Long-term Countdown choice. Work on a Project records its description and waits for GM approval. Domain Loadout / Vault changes and actual Countdown progression remain host / GM responsibilities. Interrupted Long Rest counter handling is explicitly deferred to a DH-I-019 table ruling; no subsequent rest can begin until that ruling is recorded.

## Verified

The private GitHub Actions validation run completed successfully ([run 46817251738](https://github.com/zzhhaannggddii22-hash/personal-context-archive/actions/runs/46817251738)):
- Bridge suite: 33/33 tests passed, covering bound-sheet resolution, production dice-injection rejection, derived combat migration, Hope / Stress / Vulnerable / Death Move status projection, and bound Tier / PC count for rest.
- Runtime suite: 35/35 tests passed, covering multi-target damage, target-scoped idempotency across snapshot restore, weapon profile persistence, bounded snapshots, resource events, Stress overflow, all three Death Moves including two-stage Blaze of Glory, Scar-reduced Hope, Short / Long Rest, interruption choices and counter rulings, Fear / wake events, group Prepare, Work on a Project handoff, and rest-state persistence through the CLI.

The live request workflow also completed successfully after removal of the test step. These checks validate the committed code paths; they do not constitute a full campaign playthrough.

## Deliberately still outside this adapter

The current Runtime remains a roll, damage, and resource-event adapter—not a complete campaign-state engine. The following operations are not yet executable Runtime APIs and must not be represented as automated:

- General condition application/removal and arbitrary temporary / special condition lifecycle.
- Spotlight / GM Turn scheduling, Countdown progression, and generic adversary Action / Reaction / Passive feature dispatch.
- Actual Long-term Countdown selection / advancement and Work on a Project countdown creation; the Rest event exposes these as explicit GM decisions.
- Domain Loadout / Vault changes and per-card usage refresh; the Rest event exposes the applicable refresh triggers.
- Evolution / phase-change lifecycle execution and Minion / Horde-specific damage handling.

These need separate, rule-accurate interfaces. They should be added only when their exact Chinese 1.3 procedure and state ownership are established; narrative-only GM decisions should remain outside the mechanical adapter.

## Open audit items

- Multi-target adversary attack semantics still need confirmation against the Chinese 1.3 rules before implementation. Multi-target damage application is now supported, but this does not imply that one adversary attack roll automatically hits every target.
- The snapshot history window is intentionally bounded. Long-term campaign history belongs in the campaign archive, not in every live Runtime request.
