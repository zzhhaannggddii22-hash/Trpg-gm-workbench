# Python Runtime Bootstrap Protocol

> Purpose: initialize a conversation-local Python execution environment from the current system's canonical Runtime source. Python state is reusable only inside the current kernel lifetime; a new conversation reloads it once.
> Scope: cross-system execution policy. This file does not define game-system mechanics and does not make an unavailable executor ACTIVE. The shared Host / execution / transaction architecture is defined in [16_GENERIC_TRPG_RUNTIME_EXECUTION_ARCHITECTURE.md](./16_GENERIC_TRPG_RUNTIME_EXECUTION_ARCHITECTURE.md); this file defines bootstrap and system-specific manifests.

## 1. Mandatory new-conversation initialization

When a new conversation continues a TRPG campaign, or when the Python kernel has reset:

1. Resolve the active Campaign and its exact system_id, rules edition/version, canonical system_entry, Campaign ID, character bindings, and Runtime revision from authoritative project records. Do not infer the system from character names or recent chat alone.
2. Read `REPOSITORY_RESOURCE_RETRIEVAL_PROTOCOL.md` first and follow its GitHub Tree → exact path → Blob SHA procedure. Then read `SYSTEM_CONTEXT_PROTOCOL.md`, `GM_Training/07_RUNTIME_CONTROL_PROTOCOL.md`, `GM_Training/14_ROLL_RESOLUTION_ROUTING_PROTOCOL.md`, and this file.
3. Read the active system's entry protocol and only the system-specific Runtime/roll specifications and player-render templates it points to. Do not load other systems.
4. Load the exact complete source files listed by that system's Runtime bootstrap manifest into the current Python kernel. Load all required dependencies; do not paste summaries, rewrite algorithms, or substitute a local approximation.
5. Verify each loaded source against its canonical repository, main commit SHA, path, content hash, supported rules version, and declared dependency versions. Record a compact in-kernel manifest (repository, commit, paths, hashes, system/version, load timestamp).
6. Run only a non-mutating import/initialization check. Do not run unit tests, regression suites, repository-wide scans, or synthetic campaign operations during ordinary game recovery.
7. Read the latest authoritative dynamic state/revision through the system's approved state interface. Static code and static character data may be cached; Hope, Fear, HP, Stress, Armor, clocks, counters, pending drafts, idempotency records, and revision must never be treated as permanently cached truth.
8. Mark the system executor ACTIVE only if source loading, rule/version binding, state access, safe transaction commit, idempotency, serialization, and player-safe result projection are all available. Otherwise mark the exact blocker and pause operations that require that executor. Never silently fall back to CI/Actions or a model-written substitute.

## 2. Same-conversation reuse

- Once successfully loaded and verified, reuse the same imported modules and immutable static bindings for subsequent actions in that kernel.
- Do not re-fetch or re-parse source code on every roll.
- For every state-changing operation, obtain the latest revision through the approved transaction interface and enforce the system's expected-revision / idempotency contract.
- Serialize writes for the same Campaign. A conflict must be reconciled against the latest committed state; never overwrite a newer revision.
- If the source commit, rules version, static binding revision, dependency version, or kernel lifetime changes, invalidate the affected cache and reload/reverify.

## 3. Daggerheart bootstrap manifest

Canonical repositories:

- Rules/Runtime source: zzhhaannggddii22-hash/Trpg-gm-workbench, branch main.
- Campaign binding and mutable state: zzhhaannggddii22-hash/personal-context-archive, branch main.

Load and verify these Workbench files:

1. Systems/Daggerheart/Runtime/CHAT_RUNTIME_CALL_PROTOCOL.md
2. Systems/Daggerheart/Runtime/ROLL_RUNTIME_SPEC.md
3. Systems/Daggerheart/Runtime/LOCAL_PYTHON_HOST_ORCHESTRATION_PROTOCOL.md
4. Systems/Daggerheart/Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md
5. Systems/Daggerheart/Runtime/chat_runtime_cli.py
6. Systems/Daggerheart/Runtime/roll_runtime.py

The two Python modules are the rules execution core and its host adapter. chat_runtime_cli.py imports roll_runtime.py; the current source declares Python standard-library dependencies only. Load both from the same pinned Workbench commit. Do not load the performance note as executable code; consult RUNTIME_PERFORMANCE_FAST_PATH.md only for current performance constraints.

Read these private Bridge files as the current persistence/binding contract and state source:

1. TRPG/Daggerheart_Runtime_Bridge/scripts/bridge_runner.py
2. TRPG/Daggerheart_Runtime_Bridge/state/campaign.json
3. The current request/receipt schema and latest receipt when recovery or idempotency reconciliation requires them.

Do not execute the current bridge_runner.py unchanged inside the Python kernel: it is a filesystem/subprocess CLI runner, not an in-memory transaction adapter. Its persistence contract must be implemented through an approved host bridge that can atomically persist Runtime state, receipt, idempotency metadata, and revision to the private repository. Do not hand-edit campaign.json as a substitute for a transaction.

## 4. Daggerheart execution activation gate

The executor is ACTIVE only when all of the following are true:

- Both complete Workbench Python modules are loaded in the current Python kernel and match one pinned main commit.
- The active Campaign Binding and character sheet revisions match the current private Bridge state.
- A supported host bridge supplies current state and safely commits the complete resulting state/receipt with expected-revision protection, idempotency, and serialized writes.
- Production dice use the Runtime's own secure random source; test dice injection is unavailable to ordinary play.
- The returned player-safe payload and character status are generated from the same committed Runtime result.
- The actual ChatGPT response renders the supplied player-safe payload using the prescribed DIL dice-result component without recalculation or omission.

A fast local simulation, a successful import alone, or a result held only in Python memory does not satisfy this gate.

## 5. Current known Daggerheart blocker

The source repositories are readable and writable through the GitHub connector. Canonical source acquisition has been verified with Git Tree → exact path/blob SHA → Blob read; do not report private-repository access as blocked merely because a guessed `fetch_file` path returns 404.

The Python kernel and GitHub connector remain separate tool environments: Python cannot directly call connector actions, and the connector cannot directly write into the Python kernel. The supported host design is explicit orchestration by ChatGPT: read the exact private state through GitHub, marshal it into the verified Python Runtime, execute locally, then atomically persist campaign state and receipt through GitHub Git Data APIs using a single Git commit and a fast-forward-only ref update (`force=false`). Follow `Systems/Daggerheart/Runtime/LOCAL_PYTHON_HOST_ORCHESTRATION_PROTOCOL.md`. Do not execute the old filesystem/subprocess `bridge_runner.py` unchanged inside the Python kernel.

Current status is `BLOCKED_LIVE_CAMPAIGN_TRANSACTION_ON_FIRST_AUTHORIZED_ACTION`. An isolated Host transaction using a read-only copy of the current campaign state, atomic state+receipt commit/read-back, and a sibling-commit concurrency collision test has passed. The live campaign file has deliberately not been modified; production activation awaits the first authorized player action transaction. The Daggerheart dice-result template is now present at `Systems/Daggerheart/Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md` v1.0 and is mandatory for tests and actual play. Local source loading, synthetic Runtime rolls, or isolated fixture commits alone do not make the campaign executor ACTIVE.

Consequences:

- Do not use GitHub Actions as the normal roll executor.
- Do not use the old Actions workflow as a silent fallback.
- Do not describe a local microbenchmark or synthetic roll as an authoritative campaign transaction.
- Serialize same-campaign writes. Require expected_revision plus a candidate commit parented to the exact base main SHA, then update main with `force=false`. A concurrent sibling commit must be rejected as non-fast-forward; recover by rereading the receipt/state, never by overwriting or blind rerolling.
- Pause formal Daggerheart operations requiring a roll or state mutation while the end-to-end host transaction gate is blocked, unless the user explicitly authorizes a one-time fallback.
- Read-only inspection of the latest private state may support recovery context, but it does not authorize a state mutation.

## 6. Other systems

Each other game system must define its own bootstrap manifest under its own Systems/<system_id>/ entry. It must identify canonical rule/version sources, complete executable modules, dependencies, state authority, transaction interface, player-safe projection, and activation tests. The manifest plugs into the shared Host and transaction contract in [16_GENERIC_TRPG_RUNTIME_EXECUTION_ARCHITECTURE.md](./16_GENERIC_TRPG_RUNTIME_EXECUTION_ARCHITECTURE.md); it must not reimplement Python loading, generic request handling, idempotency, revision protection, or persistence orchestration unless a documented system-specific constraint requires an adapter.

Never apply Daggerheart classes, dice, resources, or transaction semantics to another system by default. Daggerheart's manifest below is one adapter profile, not the template for another system's rules.
