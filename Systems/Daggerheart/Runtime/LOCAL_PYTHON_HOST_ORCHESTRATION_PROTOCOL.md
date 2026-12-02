# Daggerheart Local Python Host Orchestration Protocol

> Scope: Daggerheart Core / 中文版 1.3.
> Purpose: a lightweight local execution and persistence path for a single-player ChatGPT session.

## 1. Architecture

Three parts only:

1. **Current ChatGPT Python kernel** — loads the canonical Runtime modules once and executes process_request(request).
2. **GitHub repository** — stores the durable Campaign state and the matching result receipt.
3. **Chat renderer** — displays only the player-safe result from the successful operation.

Do not use GitHub Actions Runtime or the retired Actions Bridge. Do not add a second database, queue, worker, distributed lock, event ledger, or parallel campaign state store.

## 2. One-time local setup

When a new conversation or reset Python kernel actually needs Daggerheart rolls:

1. Resolve the active Campaign and its exact ruleset.
2. Load the complete chat_runtime_cli.py and roll_runtime.py into the current Python kernel.
3. Import them once and reuse them for the rest of the kernel lifetime.
4. Do not calculate source hashes, compare byte lengths, run health checks, or run tests as part of normal Preflight or ordinary play.
5. Reload only after a kernel reset or an actual Runtime source/rules version change.

## 3. Per-action execution

### A. Use the active snapshot

- Use the Campaign state and revision already restored during Preflight or returned by the previous successful operation.
- Do not re-read GitHub HEAD or campaign.json before every action.
- The local Python Runtime receives the current active state; after execution, replace the active snapshot with the returned state.
- Never use stale chat-history resource values when a newer active snapshot exists.

### B. Execute once

- Route through Rule_Reference/ACTION_QUICK_INDEX.md and the already loaded encounter/NPC context.
- Expand a rule/card source only for a real exception, missing detail, or high-impact ruling.
- Decide whether a roll is needed before calling Python.
- Resolve all mechanics inputs before rolling.
- Use one Python tool invocation per declared player action. Within it, call process_request(request) sequentially for the required mechanics stages, passing each response's state and runtime_snapshot into the next request.
- Chain automatic stages (for example a successful attack's damage roll and target damage application) inside that invocation. Pause only at a real player choice or unresolved rule dependency, such as a pre-roll Hope cost, Armor Slot choice, or Death Move choice.
- Persist once after the action's automatic stages finish, or at the genuine choice boundary when a pending result must be preserved. Do not split one action into several model/tool rounds just because it contains several Runtime operations.

### C. Save only actual state changes

When Runtime state changes:

1. Preserve all Campaign fields not owned by this operation; update only the relevant Runtime state, revision and receipt.
2. Write campaign.json and last_response.json together in one Git Tree using inline content, after the action's automatic Runtime stages have been chained.
3. Create one commit based on the active known main commit.
4. Update main with fast-forward-only semantics. If the known base is stale, stop and reconcile; never force-push.
5. Use the Python player_card/state/runtime_snapshot and successful ref-update response as the operation result. Derive the player resource projection from state; do not perform an extra readback when the write response already confirms success.
6. If no authoritative state changed, do not write GitHub.

The dependent GitHub operations must be awaited in order inside one Host orchestration call. Do not expose Tree, Commit, ref update and receipt handling as separate rounds of conversation.

## 4. Request identity and failure handling

- Assign one request_id to each logical state-changing action.
- Keep the action's expected_revision; do not execute against an older active snapshot.
- A retry after an uncertain result must first determine whether the original commit succeeded. Never reroll or apply the same result twice.
- If Runtime execution fails, the branch update fails, or the saved state is uncertain, pause only the affected mechanics operation and perform targeted recovery.
- Same-Campaign state changes remain sequential. This is a single-player session; do not introduce distributed coordination infrastructure.

## 5. Narrative and mechanics separation

While Python executes, prepare only result-independent scene prose and NPC actions grounded in their motives, knowledge, location and opportunity. Do not preselect dice results, resource changes, damage, target state or outcome-dependent NPC reactions.

After the operation succeeds, narrate from its actual result. GM-only data and internal runtime details never enter player-facing output.

## 6. Player-safe rendering

- Render only the returned player_card / player_cards and a player-safe resource projection derived from returned state. The CLI does not return character_status or read_status.
- Preserve dice faces, formula, result, modifiers and resource deltas exactly.
- Keep GM-only data, internal IDs, snapshots and binding metadata private.
- Use Systems/Daggerheart/Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md for Daggerheart dice results.
