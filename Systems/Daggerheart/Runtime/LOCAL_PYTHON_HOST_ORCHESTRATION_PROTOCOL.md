# Daggerheart Local Python Host Orchestration Protocol

> Status: LOCAL PYTHON RULE EXECUTION VERIFIED; HOST TRANSACTION ORCHESTRATION SPECIFIED.
> Scope: Daggerheart Core / Chinese 1.3 campaign operations in ChatGPT conversations.
> Authority: the pinned Workbench Runtime source plus the active Campaign Runtime state.
> This protocol replaces GitHub Actions as the normal execution transport. It does not replace the rule Runtime or create a second resource ledger.

## 1. Execution architecture

The ChatGPT host coordinates three separate capabilities:

1. GitHub connector: read the exact Campaign Runtime state and persist the resulting state/receipt to the Workbench repository.
2. Python kernel: execute the canonical `chat_runtime_cli.py` and `roll_runtime.py` source.
3. ChatGPT response renderer: render only the committed player-safe `player_card` and `character_status` using the prescribed Daggerheart presentation contract.

The Python kernel and GitHub connector are separate tool environments. The host must explicitly marshal the request/state into Python and marshal the resulting response back to the GitHub connector. Never claim that Python directly calls GitHub or that the connector directly writes into the Python kernel.

GitHub Actions is not the normal execution path and must not be used as a silent fallback.

## 2. Bootstrap and source pinning

For a new conversation or Python kernel reset:

1. Read `REPOSITORY_RESOURCE_RETRIEVAL_PROTOCOL.md` first.
2. Resolve the Daggerheart entry and read `CHAT_RUNTIME_CALL_PROTOCOL.md`, `ROLL_RUNTIME_SPEC.md`, this protocol, `HOST_INTEGRATION.md`, and the cross-system Python bootstrap protocol.
3. Read the current Workbench `main` commit and obtain the two Python files from that same commit using Git Tree → exact path → Blob SHA.
4. Transfer the complete source bytes into the active Python kernel. Accept either verified conversation uploads or a complete connector-to-kernel transfer. A filename or a partial/truncated excerpt is not sufficient.
5. Verify Git Blob SHA and byte length after transfer. Load the modules from the same pinned commit; `chat_runtime_cli.py` must import the matching `roll_runtime.py`.
6. Cache immutable modules for the lifetime of that kernel. Do not reload source for every roll.
7. On a new conversation/kernel reset, repeat source/version verification. Never assume Python module memory survives.

The canonical source manifest is:
- `Systems/Daggerheart/Runtime/chat_runtime_cli.py`
- `Systems/Daggerheart/Runtime/roll_runtime.py`

## 3. Per-request read / execute / commit transaction

All production state-changing requests follow this sequence:

### A. Read and bind

1. Read the Workbench repository `main` ref and record its exact commit SHA (`base_commit_sha`).
2. From that same commit, read `Campaigns/<Campaign>/Runtime/state/campaign.json` and `Campaigns/<Campaign>/Runtime/state/last_response.json` as required for recovery.
3. Validate campaign_id, bound character identity, binding/sheet revision, Runtime revision, and the request's `expected_revision`.
4. Reuse the current kernel's verified Runtime modules. Build the CLI request from the current authoritative state. Resolve Traits, Experiences, weapon profiles, Proficiency, target Evasion and other bound inputs from the formal static binding; do not trust duplicate caller-supplied mechanical values.
5. Assign one stable `request_id` and canonical request fingerprint. A retry of the same logical operation retains the same request_id and payload.

### B. Execute

1. Execute the canonical `process_request(request)` in Python.
2. Production requests must omit `test_mode` and injected dice. The Runtime's secure random source is authoritative.
3. Keep the returned response private until persistence succeeds.
4. Do not run tests, healthchecks, full repository scans or repeated status reads on the live request path.

### C. Persist atomically

Persist the complete resulting campaign document and execution receipt in one Git commit:

1. Create Git blobs for the new `campaign.json` and `last_response.json` (and any archive required by the operation).
2. Create one tree based on the exact base commit's tree, replacing only the intended paths.
3. Create one commit whose parent is exactly `base_commit_sha`.
4. Move `main` with a fast-forward-only ref update (`force=false`, the default). The new commit's sole parent is `base_commit_sha`; if another writer advances `main` first, this candidate is no longer a fast-forward and GitHub rejects it. Never use `force=true` for Runtime state writes.
5. Only after the ref update succeeds may the host report success or render the result.

The Campaign Runtime idempotency contract must be preserved exactly: compute `request_fingerprint = sha256(json.dumps(request, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()`. Store `processed_requests[request_id]` with `request_fingerprint`, `revision`, `operation`, `player_card`, `host_events`, and `character_status`; retain only the latest 100 entries as the existing Bridge does. Same ID + same fingerprint returns the stored result without executing; same ID + different fingerprint is rejected. The committed campaign document must preserve all existing top-level fields (`binding`, `bound`, `revision`, `runtime_state`, `last_request_id`, `last_operation`, `last_player_card`, `last_host_events`, `last_character_status`, `last_archived_campaign`, `adaptability_rerolls`, `processed_requests`) rather than reconstructing a reduced state object. The receipt must include request_id, request fingerprint, operation, source commit, base commit, resulting revision, Runtime response, player_card and character_status.

## 4. 单会话串行执行

正常跑团由当前 ChatGPT 会话逐个接收并处理玩家行动。同一 Campaign 的状态变更按顺序执行：上一笔请求完成并确认结果后，才开始下一笔。无需建立多会话调度器、分布式锁、并行队列或后台冲突协调机制。

每次状态变更只保留以下保护：

1. 请求开始时读取一次最新 main 与 campaign state，取得当前 revision。
2. 请求必须携带该 revision 作为 expected_revision；Host 不接受基于旧状态的行动。
3. Python 在当前状态副本上执行一次，随后将完整 campaign state 与 receipt 放入同一个 Git commit。
4. commit 以读取状态时的 main HEAD 为 parent，并以 fast-forward-only 更新 main（force=false）。这是轻量的陈旧写入保护，不是并发调度系统。
5. 写入成功后回读一次 receipt，确认 request_id、revision 与 player-safe 结果一致，再向玩家展示。
6. 若 revision 不匹配或 main 更新失败，停止本次提交并读取最新状态；不自动重掷、不强制覆盖，也不启动复杂重试流程。

不要在一笔状态变更尚未确认时启动下一笔状态写入。叙事准备可以并行，但同一 Campaign 的 Runtime 写入保持串行。

## 5. 幂等与失败处理

- 每笔状态变更使用唯一 request_id，并按 Bridge 既有算法计算 request_fingerprint。
- 同 request_id + 同 fingerprint：返回已提交结果，不重复执行。
- 同 request_id + 不同 fingerprint：拒绝请求。
- Python 执行失败：不修改正式状态。
- Git commit / ref 更新失败或结果不明：先核对 main 与 receipt；不得假设失败后重新掷骰。
- 只有已提交 receipt 能证明的结果，才可展示给玩家。

## 6. Narrative and Runtime parallelism

While Python or GitHub transaction work is pending, the GM may prepare only content independent of the unresolved result:

- ongoing environment and sensory details;
- NPC independent thought, goals and preparations grounded in their knowledge, resources, location and opportunity;
- neutral connective prose and scene continuity;
- consequence categories that remain possible regardless of the dice result.

Do not preselect success/failure, Critical, damage, resource changes, target condition, NPC compliance or any outcome-dependent event. After the committed result returns, select, revise or discard the prepared material and present one coherent scene.

Narrative preparation may run in parallel with a Runtime request. State-changing Runtime transactions may not.

## 7. Player result rendering

- Render only the committed `player_card` returned by the canonical Runtime/host flow.
- Dice faces, modifiers, formula, total, result label and resource deltas must be copied from the player-safe payload; never reroll or recalculate in the presentation layer.
- Preserve the card type and stage: roll, damage, adversary attack, healing, rest, death move, countdown or other supported payload.
- Render all returned `player_cards` in their declared order.
- Keep GM-only fields, internal IDs, snapshots, host events and private binding data out of the player view.
- Refresh the resource display only from the committed `character_status` projection in that receipt.
- The canonical Daggerheart dice-result visual template is `Systems/Daggerheart/Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md` v1.0. Read and apply it for tests and every actual-play result. Do not substitute the PC character-sheet template, Triangle Agency Dice UI, or an improvised layout.

## 8. Activation status

The local rule execution core is verified when both canonical modules are loaded from one pinned commit and a non-mutating import check succeeds. The full campaign executor is ACTIVE only when the host can also:
- read the current Campaign Runtime state;
- serialize same-campaign writes;
- enforce expected_revision and fast-forward-only Git ref updates;
- atomically commit campaign state and receipt;
- recover idempotently from conflicts and unknown commit outcomes;
- render the committed player-safe payload with `Systems/Daggerheart/Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md` v1.0.

A successful local roll test alone does not satisfy the full activation gate.
