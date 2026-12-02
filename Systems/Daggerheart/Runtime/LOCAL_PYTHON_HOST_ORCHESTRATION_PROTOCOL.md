# Daggerheart Local Python Host Orchestration Protocol

> Scope: Daggerheart Core / 中文版 1.3.
> Purpose: one lightweight, repeatable host path for Python execution and Campaign persistence.
> The GitHub connector and Python kernel are separate environments; ChatGPT Host explicitly transfers data between them.

## 1. Architecture

Three components only:

1. **GitHub connector** — reads the current Campaign state and persists the resulting state + receipt.
2. **Current Python kernel** — holds the already-loaded canonical Runtime modules and executes `process_request(request)`.
3. **Chat renderer** — renders only committed player-safe payloads using the canonical dice-result template.

Do not introduce a second database, event ledger, queue, distributed lock, background worker, Actions workflow, or parallel campaign state store.

## 2. One-time bootstrap

On a new conversation, Python kernel reset, or Runtime source update:

1. Resolve the active Campaign and its exact ruleset / expansion binding.
2. Read the required Runtime protocols and the system dice-result template.
3. Load the complete `chat_runtime_cli.py` and `roll_runtime.py` from one exact Workbench `main` commit.
4. Verify source Git Blob SHA and byte length once, then import and retain both modules for the life of the kernel.
5. Run only the required non-mutating import / health check.
6. Cache immutable modules, static binding data and rule lookup data for the kernel lifetime.

Do not repeat bootstrap, source hashing, byte-length checks, imports or health checks on ordinary player actions. Dynamic Campaign resources are never treated as permanently cached truth.

## 3. Per-action hot path

### A. Read current state

1. Read Workbench `main` HEAD.
2. Read `Campaigns/<Campaign>/Runtime/state/campaign.json` at that exact commit SHA.
3. Keep the two GitHub reads inside one Host tool invocation. Do not read the state from a moving `main` ref after obtaining the base commit.
4. Do not re-read static PC sheets, rules documents, Session Logs or NPC files unless this action requires uncached information from them.

### B. Route and execute

1. Route the declared action through `Rule_Reference/ACTION_QUICK_INDEX.md`.
2. Expand only the relevant Rule ID / card text when the quick index identifies an exception or unresolved detail.
3. Decide whether a roll is actually required; if not, narrate without calling Runtime.
4. Resolve all mechanics inputs before rolling: flow, Trait, Difficulty, target, Experience, Help, situational dice and costs.
5. Call `chat_runtime_cli.process_request(request)` once for a no-pre-cost `quick_roll`, or use the explicit prepare / confirm sequence when the player must approve a cost.
6. For successful attacks, continue through the required damage stages; never roll damage after a failed attack.

### C. Persist atomically

After Python returns a candidate state and receipt:

1. Preserve the complete Campaign document and every existing top-level field, including `binding`, `bound`, `revision`, `runtime_state`, `last_request_id`, `last_operation`, `last_player_card`, `last_host_events`, `last_character_status`, `last_archived_campaign`, `adaptability_rerolls`, `processed_requests`, `schema` and `schema_version`. Update only fields owned by this operation.
2. Use Git Tree API entries with `path`, `mode: "100644"`, `type: "blob"`, and inline `content` for both `campaign.json` and `last_response.json`. This creates both blobs within one Tree operation; do not make separate `create_blob` calls for each file.
3. Create one commit whose sole parent is the exact base commit from §3A.
4. Move `main` with `force=false`. The parent relationship provides fast-forward-only protection; if main has moved, the update must fail rather than overwrite it.
5. The receipt must carry the request_id / fingerprint, operation, source commit, base commit, resulting revision, Runtime response, player_card and character_status. Read `last_response.json` exactly once after the ref update. Verify request_id, `runtime.ok=true`, `exit_code=0` and the returned revision.
6. The committed receipt already contains `player_card` and `character_status`; use those projections directly. Do not re-read `campaign.json`, run `read_status`, or inspect successful jobs / logs.
7. For damage, call `apply_damage` only when the target exists in Runtime `damage_targets`. Unregistered adversaries / Minions remain under their stat-block-specific GM state handling; roll damage through Runtime, then apply the returned damage under the relevant enemy rule and update Session State. Do not create a second HP ledger.

Run the GitHub sequence in one Host orchestration invocation, with dependent calls awaited in order. Do not split Tree, commit, ref update and receipt read-back into separate model tool turns.

## 4. Request identity and idempotency

For each logical state-changing request:

- Create one unique `request_id`.
- Compute the canonical request fingerprint once:
  `sha256(json.dumps(request, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()`.
- Store the fingerprint and committed result in `processed_requests[request_id]`, retaining the latest 100 records as defined by the Runtime contract.
- Same ID + same fingerprint returns the committed result without re-executing.
- Same ID + different fingerprint is rejected.
- A retry uses the same request_id and identical payload. Never create a new ID to reroll an uncertain action.

The request fingerprint is an idempotency key, not a source-code integrity check. It is calculated once per logical request, not repeatedly during tool orchestration.

## 5. Concurrency and failure handling

- Same-Campaign mutations are serial: finish and confirm one transaction before starting another.
- The Runtime `expected_revision` protects Campaign state; the Git commit parent protects the repository version.
- If the ref update fails, the Runtime errors, the receipt mismatches, or the result is uncertain, stop. Read the latest branch head and receipt/state only for targeted recovery.
- Never force-push, blindly retry a commit, re-run the dice, or apply the same event twice.
- A successful commit is the only point at which the result may be shown as committed.

## 6. Narrative and mechanics separation

While the Runtime / persistence transaction is pending, prepare only result-independent scene prose and NPC actions grounded in their motives, knowledge, location and opportunity.

Do not preselect success/failure, Hope/Fear, damage, resource changes, target state, NPC compliance or outcome-dependent events. After the receipt is confirmed, narrate from the committed result.

## 7. Player-safe rendering

- Render only the committed `player_card` / `player_cards` and `character_status`.
- Preserve the returned component type, dice faces, formula, total, result, modifiers and resource deltas exactly.
- Keep GM-only data, host_events, internal IDs, runtime snapshots and binding metadata private.
- Use `Systems/Daggerheart/Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md` v1.0 for every Daggerheart result.
- Never calculate or “correct” the result in the presentation layer.

## 8. Activation status

The Runtime execution core and the Host persistence path are separate capabilities. A local import / health check proves only that the rule engine can execute. Production state changes are permitted only when the current kernel has the canonical modules loaded and the Host can complete the read → execute → atomic commit → receipt verification sequence above.

This protocol describes the required lightweight manual Host orchestration; it does not claim that a native MCP tool or persistent background executor exists. If any required stage cannot be completed, block only the affected mechanics operation and explain the specific failure. Do not fall back to manual dice or GitHub Actions.
