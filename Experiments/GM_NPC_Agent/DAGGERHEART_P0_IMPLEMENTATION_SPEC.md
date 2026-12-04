# Daggerheart P0 Implementation Specification

> Status: implementation specification; local v0.8-dev prototype in progress  
> Scope: GM Agent backend P0, using Daggerheart /《匕首之心》中文版 1.3 as the first system integration  
> Repository: `zzhhaannggddii22-hash/Trpg-gm-workbench`, `main`  
> Runtime baseline: Windows v0.7 FastAPI + SQLite + existing web test client  
> Related review: `GM_AGENT_TARGET_ARCHITECTURE.md` and the independent review supplied on 2026-12-04

## 1. Decision and boundaries

Daggerheart is the first **engineering validation system**, not the permanent center of the multi-system GM Runtime.

- Keep FastAPI, SQLite, the current web client, and the single-GM orchestration model.
- Do not build a mobile client, PWA expansion, multiplayer room system, microservices, vector database, or always-on NPC agent pool in P0.
- Preserve Workbench `GM_Training/` as the authority for generic GM behavior.
- Preserve `Systems/Daggerheart/` as the authority for Daggerheart mechanics and runtime contracts.
- Preserve Campaign files as the authority for campaign facts, approved adaptations, character bindings, and current campaign state.
- The backend owns request identity, trusted conversation history, execution receipts, persistence, recovery, and player delivery.
- The model does not own authoritative dice, resource writes, event IDs, or commit decisions.
- Never let the client submit trusted assistant/tool history as authoritative server history.

This spec does not authorize changes to formal GM Skills, Daggerheart rules, canonical character sheets, or existing Campaign CANON. Backend experiment code and its tests belong in the GM Agent experiment workspace.

## 2. Daggerheart-specific integration constraint

The current Daggerheart runtime contract explicitly defines ordinary Action Rolls, attacks, and routine resource increments as a fast path. Ordinary checks do **not** invoke the Python Runtime by default. The Python Runtime is reserved for declared exceptions such as complex linked effects, state conflicts, recovery/reconciliation, mechanics that require its transaction state machine, or an explicit runtime test.

Therefore:

1. Do not route every ordinary check through `roll_runtime.py` merely to demonstrate integration.
2. Do not silently replace the established fast path or invent a second Daggerheart rules implementation in the generic backend.
3. Integrate the existing `chat_runtime_cli.py` / `roll_runtime.py` pair as a system adapter for the operations that genuinely require it.
4. Keep the adapter in-process with the FastAPI backend; do not revive the deprecated GitHub Actions, Vercel Queue, Host, or Bridge architecture.
5. Respect the existing player-choice pauses: Hope/Help pre-costs, Armor Slot selection, Death Move, and other explicit choices cannot be auto-confirmed by the backend.
6. The backend must persist the result of an executed operation and its idempotency receipt. A retry must return the same result and must not re-roll or re-apply effects.
7. Player output uses the existing Daggerheart result-card contract and only player-visible fields. Runtime snapshots, host events, binding metadata, and GM-only data remain private.

The checked-in CLI advertises a bounded operation set including `prepare_roll`, `quick_roll`, `confirm_roll`, `prepare_damage`, `apply_damage`, `resolve_pc_attack`, `resolve_adversary_attack`, resource operations, Death Move, Rest, and Countdown operations. The backend must expose only the subset authorized by the bound Campaign and current trigger; the existence of an operation is not permission to invoke it.

**Version gate:** before wiring the adapter, compare the exact deployed `chat_runtime_cli.py` and `roll_runtime.py` pair against the current Workbench sources and their documented compatibility. The Runtime documentation notes a prior paired-file delivery where the adapter and core file must not be mixed across versions. Do not assume the repository CLI is interchangeable with a separately delivered optimized pair. Record the chosen source revision and file hashes in the experiment manifest, not in each live request.

## 3. P0 playable slice

The first acceptance slice is a small, synthetic Daggerheart scene, not a formal campaign import.

It must exercise:

1. A bound Daggerheart Core Set / Chinese 1.3 system context and one isolated test Campaign.
2. One player character with a validated static sheet binding and dynamic resource snapshot.
3. One present L3 companion/NPC with a constrained speaker-knowledge projection.
4. Natural conversation and exploration with no forced check, no forced clue, and no state write when none is warranted.
5. A triggered Daggerheart resolution path. Ordinary checks stay on the documented fast path; at least one Runtime-backed exception operation is used to validate adapter execution, receipt persistence, and recovery.
6. One explicitly authorized state change, with an approval boundary where the action genuinely requires player choice.
7. Client disconnect, duplicate retry, backend restart, and replay of the same committed result.
8. Player-visible result delivery separated from private audit/runtime data.

The test Campaign must be isolated from all live Campaigns and must not modify any formal character sheet or canonical material.

## 4. Backend modules and responsibilities

Keep these as cohesive modules in the existing FastAPI application initially. Do not split them into services in P0.

| Module | P0 responsibility |
|---|---|
| Turn Service | Own one player action from acceptance through commit and delivery. Enforce a stable client idempotency key and server-generated turn ID. |
| Session / Binding | Resolve conversation to one explicit test Campaign, system ID, ruleset version, character binding, and source manifest. Reject unknown or ambiguous bindings. |
| Context Builder | Rebuild trusted history from server storage. Assemble only the current GM context and approved source excerpts. Never trust client-supplied assistant/tool history. |
| Speaker / Audience Projection | Filter knowledge before generation. GM context, each NPC speaker context, player response, and debug/audit response are distinct projections. |
| Model Gateway | Reuse HTTP connection pools; enforce timeout, request budget, protocol adaptation, usage capture, cancellation, and genuine upstream streaming where supported. |
| Tool Registry / Executor | Register a minimal allowlist. Validate structured arguments and authorization. Separate protocol tool-call IDs from stable business operation IDs. |
| Daggerheart Adapter | Invoke only documented Daggerheart operations when their trigger and preconditions are met. Return typed result data; no narrative generation and no DB access. |
| Turn Transaction | Persist turn lifecycle, operation receipt, typed events, state projection changes, and delivery records using short SQLite transactions. Model calls remain outside DB transactions. |
| Delivery | Produce player-safe response chunks/cards with stable IDs and resumable delivery position. Debug traces use a separate authorized endpoint. |
| Observability | Record request count, input/output/cache tokens when reported, unknown usage, tool count, context build time, upstream TTFT, browser-visible TTFT, total time, commit time, and delivery state. |

## 5. Turn lifecycle and idempotency

Use a small explicit lifecycle:

- `accepted`: input and idempotency key durably recorded.
- `processing`: one worker owns the turn under a lease/fencing token.
- `awaiting_choice`: a real player choice is required; no dependent effects are committed.
- `committed`: authoritative effects and result receipt are committed exactly once.
- `delivering`: player-safe output is available for streaming/replay.
- `completed`: client has acknowledged the final delivery.
- `failed_retryable` / `failed_terminal`: failure is classified; no ambiguous partial success is silently discarded.

Requirements:

1. Unique constraint on `(conversation_id, client_turn_key)`.
2. A duplicate submission returns the existing turn status/result; it does not start another model request or tool loop.
3. A lease/fencing token prevents two workers from committing the same turn concurrently.
4. Every state-changing operation has a stable operation ID derived from the accepted turn and semantic step, not from the model's transient tool-call ID.
5. A committed Daggerheart operation stores the exact result payload, random faces if applicable, rule/runtime version, source binding, and resulting typed events.
6. A retry after commit replays the stored result. It never calls the Runtime again.
7. A crash after an operation result is produced but before commit must be recoverable without silently generating a new random result. If the adapter cannot provide a durable result before commit, add a durable operation receipt boundary around the adapter call and verify the exact crash semantics with fault injection.
8. A pending player choice is durable and resumes the same operation. It must not create a new roll.
9. SQLite transactions are short. Never hold a write transaction open during an LLM or Runtime call.

Do not introduce a generic event-sourcing framework. Use typed event records and a rebuildable projection only where required by the current slice.

## 6. Context, permissions, and memory

### Context layers

- Session invariants: system/Campaign binding, player agency, hard constraints, source versions.
- Active scene: location, time, present actors, current scene facts, active unresolved choices.
- Turn context: current player input, bounded server-owned recent history, relevant state changes.
- Retrieved context: only source excerpts needed for the current action, each with source ID/version and visibility.

Cache immutable source material by source-manifest revision. Cache scene projections by their dependency revision. Do not cache a speaker projection across changes to that speaker's knowledge or scene presence.

### Knowledge rules

- A received statement is evidence that the statement was made, not proof that its content is true.
- NPC knowledge is derived from permitted starting knowledge and their own witnessed/communicated events.
- GM-only facts and other NPC private material must be filtered before prompt assembly, not hidden after generation.
- Player recap is derived from information actually delivered to the player and permitted direct perception.
- Summaries and retrieved passages are supporting memory, not canonical facts.
- Unknown or conflicting source data stays explicitly unresolved.

### Output rules

- Store one canonical generated response/event record; use references from message, event, and delivery rows instead of duplicating large payloads in nested tool snapshots.
- Tool observations are bounded and must never recursively embed prior observations or full session snapshots.
- Tool output has a per-result byte/token budget and a per-turn aggregate budget.
- Keep player output, private audit, and GM-only output physically or logically separated by authorization checks.

## 7. Daggerheart adapter contract

The adapter is a narrow wrapper around the existing Daggerheart Runtime, not a new rules engine.

Input envelope:

- `operation_id` (stable business identity)
- `campaign_id` / `session_id`
- `ruleset_id` and exact ruleset version
- `runtime_adapter_revision`
- `operation` (allowlisted)
- `validated_input`
- `expected_state_revision`
- `visibility` and authorized recipient

Output envelope:

- `operation_id`
- `status`: completed / awaiting_choice / rejected / failed
- `result_payload` (typed)
- `player_cards` (only if permitted)
- `host_events` (private)
- `state_delta` (typed, allowlisted)
- `random_receipt` (if randomization occurred)
- `runtime_version` / source revision

Adapter rules:

- No direct DB writes.
- No model calls.
- No arbitrary Python operation names from model output.
- No generic field merge from model-supplied JSON.
- Validate character/target IDs against the bound Campaign.
- Validate operation preconditions and current state revision.
- Preserve all required player choice pauses.
- Reject production requests that attempt test-only dice injection or `test_mode`.
- Keep rule calculations pure where possible; commit state changes only through the turn transaction.
- If Runtime currently mutates an in-memory session, isolate the instance per Campaign/session and ensure failed operations cannot leave an uncommitted mutation in the live instance. Prefer copy/validate/commit or snapshot/restore around the call, with tests proving rollback.

## 8. Performance requirements

P0 optimizes measured work, not narrative quality.

- Ordinary green interaction: one upstream model call in the common case, no Daggerheart Runtime call, no repeated GitHub reads, no full Campaign reload.
- Local hot-path context assembly target: P95 <= 50 ms after warm-up.
- Local retrieval target: P95 <= 30 ms for the initial indexed source set.
- Short SQLite write transaction target: P95 <= 25 ms under the defined local test load.
- Upstream first token and browser-visible first token are measured separately.
- True upstream streaming must be passed through as chunks; do not synthesize SSE after full generation.
- Tool observations are bounded and non-recursive.
- Do not add a fixed model classifier or a mandatory second NPC model call to ordinary interactions.
- Token budgets are measured from the final serialized provider request, not estimated from character count alone.
- Missing provider usage is recorded as unknown, never treated as zero.
- Compare the same prompts/model/parameters/network window between direct passthrough and GM mode.
- Preserve scene detail, NPC voice, natural pauses, and player agency during performance optimization.

## 9. P0 implementation sequence

### P0.1 — Freeze and reproduce baseline

- Freeze v0.7 package and Workbench main revision used for the run.
- Keep the existing 22 v0.7 tests.
- Add regression tests for duplicate turns, proposal atomicity, recursive tool output, and current post-generation SSE behavior.
- Record direct passthrough and GM-mode baseline timings with a mock gateway; separately prepare real-provider acceptance.

### P0.2 — Turn ownership and durable receipts

- Add turn records, client idempotency key, lease/fencing, operation receipts, and delivery records.
- Make proposal creation plus its event atomic.
- Reproduce crash points: after accept, after model response, after Runtime result, before commit, after commit, during delivery, after client disconnect, and after process restart.
- Verify duplicate request and concurrent duplicate request return one committed result.

### P0.3 — Trusted context and audience projections

- Rebuild history from server-owned messages/events.
- Remove client authority over assistant/tool history.
- Implement GM and player projections; add speaker-scoped NPC projection for the test companion.
- Add secret-marker tests across player response, NPC input, recap, inspect/debug, and export routes.

### P0.4 — Daggerheart adapter and playable test scene

- Verify the deployed adapter/core file pair and source revision.
- Add in-process adapter invocation behind the Daggerheart binding.
- Start with one representative Runtime-backed operation that already exists and has tests; do not invent a new mechanic.
- Persist result receipt and typed state delta; replay after disconnect/restart without a second operation.
- Preserve ordinary check fast path and all player-choice pauses.
- Render the existing Daggerheart player result card format when applicable.

### P0.5 — Real upstream stream and performance acceptance

- Verify actual streaming behavior for the selected upstream protocol(s).
- Measure provider TTFT, browser-visible TTFT, total response time, token usage, tool count, and cost.
- Run at least 30 turns across three scenes in the synthetic test Campaign, including ordinary conversation, exploration, one Runtime-backed resolution, one approval, and two cold restarts.
- Complete blind narrative evaluation for NPC distinction, scene continuity, natural response, and player agency.

## 10. Acceptance tests

Blocking tests:

- [ ] Existing v0.7 suite remains green.
- [ ] Same client turn key submitted twice produces one turn, one upstream orchestration, and one delivery payload.
- [ ] Concurrent duplicate submissions cannot both commit.
- [ ] Proposal and proposal event are atomic.
- [ ] Tool observations do not recursively grow across repeated inspection.
- [ ] Client-supplied assistant/tool history cannot override server history.
- [ ] GM-only marker never reaches player response or NPC context.
- [ ] NPC A's private knowledge never reaches NPC B's prompt unless a valid communication event exists.
- [ ] Ordinary Daggerheart fast-path action does not invoke the Python Runtime.
- [ ] A declared Runtime exception invokes the bound adapter exactly once.
- [ ] Runtime result, random receipt, and state delta survive backend restart.
- [ ] Replaying a committed operation returns the same result and does not re-roll/re-apply.
- [ ] Player choice pauses remain pending across restart and resume the same operation.
- [ ] Production path rejects test-only dice injection.
- [ ] True upstream streaming is observable at the browser before generation completes.
- [ ] Player result cards contain only permitted fields; GM-only host events and snapshots remain private.
- [ ] Daggerheart binding cannot leak into another system's session.
- [ ] Ordinary interaction retains narrative quality and does not gain mandatory extra model calls.

Performance targets are acceptance goals, not current measurements. Report P50/P90/P95 and sample counts; distinguish mock gateway from real provider results.

## 11. Explicit non-goals

- No mobile client or PWA work.
- No formal campaign migration or import in this milestone.
- No always-on multi-NPC agent orchestration.
- No vector database before retrieval failure is measured.
- No broad generic rules plugin framework.
- No full world simulator or universal state schema.
- No second Hope/Fear/HP/Stress/Armor ledger.
- No routine GitHub writes during play.
- No change to the existing Daggerheart fast-path policy.
- No automatic approval of meaningful player choices.


## 12. Implementation progress — 2026-12-04

The local Windows prototype has advanced to **v0.8-dev**. This section records verified local implementation facts, not a claim that the entire P0 acceptance suite is complete.

Implemented in the local backend package:
- Durable `gm_turns` records with a unique conversation/client-turn key; completed turns replay their stored response.
- GM context history is reconstructed from server-owned SQLite messages up to the persisted player-message boundary. Client-supplied message arrays are not authoritative in GM mode.
- Turn completion, assistant message persistence, delivery payload, and narration event are committed in one SQLite transaction.
- Turn status lookup and delivery acknowledgement endpoints.
- Proposal row and provenance event creation share one SQLite transaction; per-session request-key uniqueness is enforced.
- Tool observations are stored as compact metadata and excluded from subsequent session snapshots; model-facing tool outputs have per-result and per-turn character budgets.
- A single HTTPX connection pool is reused across one bounded tool loop. Upstream call duration and provider usage are captured when available.
- An isolated Daggerheart test binding loads the paired Workbench `chat_runtime_cli.py` / `roll_runtime.py`, records their combined source revision, persists Runtime state/checkpoints, and stores operation receipts before execution.
- Runtime operation IDs are bound to a request fingerprint and expected state revision. Completed operations replay; uncertain operations become indeterminate and are never automatically re-rolled.
- Player-facing Runtime responses contain only the approved player card projection; host events and runtime snapshots remain server-side.

Local verification:
- 33 pytest tests pass against isolated SQLite databases and mocked provider/Runtime boundaries.
- Python compilation and browser JavaScript syntax checks pass.
- A clean extracted Windows package also passes the same 33 tests.
- A legacy draft receipt-schema migration test confirms old uncertain receipts are retained as indeterminate rather than replayed.

Still open and explicitly not accepted:
- GM-mode SSE is currently buffered after generation; true upstream token streaming and resumable chunk cursors are not implemented.
- The narrow crash window after Runtime execution begins but before its checkpoint/receipt transaction commits is blocked from re-roll, but the original unpersisted random result cannot yet be reconstructed.
- The Daggerheart binding is a synthetic fixture only; no formal Campaign or canonical character sheet has been imported.
- Strict isolated L3 NPC speaker generation / pre-generation knowledge projection is not yet implemented.
- No real relay request, provider TTFT/usage benchmark, 30-turn playthrough, or blind narrative evaluation has been performed in this environment.

The next engineering work should close the durable random-result receipt gap, implement strict speaker-scoped NPC generation, then add genuine upstream streaming/resumable delivery. Real-provider and narrative acceptance must remain separate gates.
