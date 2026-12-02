# Python Runtime Bootstrap Protocol

> Purpose: load the current system's Python code when a task actually needs it. Python state is reusable only inside the current kernel lifetime.
> Scope: lightweight cross-system loading guidance. Each game system may keep an independent Runtime; this file does not require a shared Host or common code interface.

## 1. When to load

Load or initialize Python code when:
- a new conversation continues a campaign and the current task needs Python execution;
- the Python kernel has reset and a later action needs the Runtime;
- the current system's code or rules version has changed.

Do not load Python merely because a TRPG conversation has started. Read the current system entry and follow its declared Runtime path only when the task requires it.

## 2. Basic loading procedure

1. Resolve the active Campaign, system ID, exact rules version and the system's authoritative entry.
2. Read REPOSITORY_RESOURCE_RETRIEVAL_PROTOCOL.md and follow its repository/path verification requirements.
3. Read the current system's own Runtime instructions and only the source files needed for the current execution.
4. Load the complete required source and dependencies into the current Python kernel. Do not replace executable source with summaries or hand-written approximations.
5. Keep already loaded static modules available for the current kernel lifetime. Do not reload or re-parse them for every roll.
6. Read dynamic Campaign state from its designated authority when an operation depends on it. Do not treat old in-memory values as current truth.
7. If the source, version, dependency or kernel changes, reload the affected code before relying on it.

This is a loading procedure, not a requirement to run unit tests or a full regression suite during ordinary game recovery.

## 3. Lightweight system-specific declaration

A system that uses Python should document, in its own directory:
- its Runtime entry file(s);
- how to load and call them;
- required dependencies;
- which rules/version they implement;
- where any dynamic Campaign state comes from;
- how results are saved, if the Runtime changes persistent state;
- known limitations.

This can be a short README section or a small manifest. No fixed schema is required. A system that does not need Python does not need a manifest.

## 4. Daggerheart bootstrap notes

### Canonical repository and state

- Rules, Runtime source, Campaign Binding, and mutable Campaign state are all authoritative in `zzhhaannggddii22-hash/Trpg-gm-workbench`, branch `main`.
- The active Campaign declares its exact state path. For 《未竟之旅》:
  - `Campaigns/Daggerheart_The_Unfinished_Journey/Runtime/state/campaign.json`
  - `Campaigns/Daggerheart_The_Unfinished_Journey/Runtime/state/last_response.json`
- Do not redirect state reads to `personal-context-archive` or the retired Actions Bridge.

### Required source loading

For a new conversation or reset Python kernel, pin all source to one exact Workbench `main` commit. Read the repository retrieval protocol at the repository root, then:

1. `Systems/Daggerheart/Runtime/CHAT_RUNTIME_CALL_PROTOCOL.md`
2. `Systems/Daggerheart/Runtime/ROLL_RUNTIME_SPEC.md`
3. `Systems/Daggerheart/Runtime/HOST_INTEGRATION.md`
4. `Systems/Daggerheart/Runtime/LOCAL_PYTHON_HOST_ORCHESTRATION_PROTOCOL.md`
5. `Systems/Daggerheart/Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md`
6. `Systems/Daggerheart/Runtime/chat_runtime_cli.py`
7. `Systems/Daggerheart/Runtime/roll_runtime.py`

The two Python modules are the canonical execution core and adapter. Load both complete files from the same pinned commit; verify their Git Blob SHA and byte length after transfer into the active Python kernel. `chat_runtime_cli.py` imports the matching `roll_runtime.py`. Do not substitute excerpts, summaries, or hand-written approximations. The source declares standard-library dependencies only. Consult `RUNTIME_PERFORMANCE_FAST_PATH.md` only for performance constraints; it is not executable code.

### Host and transaction boundary

The GitHub connector and Python kernel are separate environments. ChatGPT Host must explicitly marshal the authoritative Campaign state into Python, execute `process_request(request)`, then persist the complete resulting `campaign.json` and `last_response.json` atomically through GitHub Git Data APIs. The commit must be parented to the exact base `main` commit and update `main` fast-forward-only (`force=false`). Preserve expected_revision, request fingerprint, idempotency, and serialized same-Campaign writes.

GitHub Actions and the retired Actions Bridge are not normal execution paths and must not be silent fallbacks. The host protocol is the authority for request shape, commit construction, recovery and player-safe rendering.

### Read-only recovery versus live execution

A read-only `read_status` projection may be reconstructed from the latest authoritative Campaign Runtime state and checked against the latest receipt; this does not change revision or roll dice. If the Python modules have not been completely loaded and verified in the current kernel, do not execute rolls or state-changing operations. Never describe a repository snapshot as a Python execution receipt.

### Activation gate and current limitation

The Daggerheart rules system is `active` with `ACTIVE_WITH_LIMITS` for explicitly bound Core Set / Chinese 1.3 Campaigns. This system admission status is separate from the live Python executor status.

The local Python rule execution is verified and the Host transaction orchestration is specified. A production operation is executable only after the complete modules are loaded from the pinned commit in the current kernel and the Host can complete the state+receipt transaction under the protocol above. Until then, read-only recovery and narrative preparation are allowed; any action requiring a roll or Runtime mutation is BLOCKED. Do not use manual dice, injected dice, GitHub Actions, or a second resource ledger as a workaround.

## 5. Other systems

Other systems are independent. They may implement their own Python Runtime, reuse a small helper when it genuinely reduces duplication, use Python only for complex or error-prone calculations, or perform simple rolls without a dedicated Runtime. Each system documents only the loading, rule, state and persistence details it actually needs.

Do not require another system to copy Daggerheart's classes, CLI, state schema, Bridge, transaction flow or activation gate. Reuse only what is useful and safe for that system.
