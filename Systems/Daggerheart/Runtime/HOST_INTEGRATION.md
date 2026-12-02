# Daggerheart Roll Runtime — Host Integration Contract

> Status: CHAT HOST CLI IMPLEMENTED / HISTORICAL PRIVATE ACTIONS BRIDGE VERIFIED / LOCAL PYTHON HOST ORCHESTRATION SPECIFIED / NO NATIVE MCP CONNECTOR
>
> The GitHub Actions Bridge described below is retained as historical transport and one-time fallback only. The normal target is the local Python Runtime coordinated by ChatGPT Host under `LOCAL_PYTHON_HOST_ORCHESTRATION_PROTOCOL.md`; do not route ordinary game rolls through Actions.

## Purpose

This document binds the Daggerheart-specific roll resolver to the repository's existing system-neutral GM Runtime and Resource Ledger contracts. It does not create a second ledger, event store, campaign database, or UI application.

## Chat host entrypoint

`chat_runtime_cli.py` is the transport-neutral JSON entrypoint for a chat host. It is deliberately not a standalone game UI and does not claim to connect to ChatGPT by itself.

Supported operations in v1 (the private Bridge additionally provides a read-only `read_status` operation):
- `healthcheck` — report the CLI contract and supported operations;
- `prepare_roll` / `quick_roll` / `confirm_roll` / `cancel_roll` — player Action, Attack, Spellcast and Reaction roll lifecycle; `quick_roll` resolves an explicitly committed no-pre-roll-cost check in one host operation;
- `prepare_damage` / `roll_damage` / `apply_damage` — player damage lifecycle, including thresholds, Armor Slots and host-ledger mapping;
- `prepare_adversary_attack` / `roll_adversary_attack` — adversary d20 attack lifecycle;
- `prepare_adversary_damage` — prepare damage for a successful adversary attack.

Request envelope:
- `schema`: `daggerheart-chat-runtime-request`;
- `schema_version`: `1`;
- `request_id`: stable caller-supplied request identifier;
- `operation`: one supported operation;
- `state`: authoritative character/GM/target balances plus optional runtime snapshot;
- `input`: operation-specific arguments.

The response separates:
- `player_card`: allowlisted data suitable for the chat UI;
- `host_events`, `state` and `runtime_snapshot`: private host-side data that must not be copied into player-visible output.

Injected dice are rejected unless the request explicitly enables `test_mode`; production hosts should omit that flag. A host must persist the returned state/snapshot and re-load them for the next operation. The CLI does not provide persistence, authentication, transport, or a ChatGPT tool registration layer.

The private GitHub Actions Bridge now returns a `character_status` projection built from the same persisted Runtime state after every successful mutation. It also exposes read-only `read_status` for session recovery; this operation does not change revision or roll dice.

The private GitHub Actions Bridge is now an end-to-end chat execution path: it restores a private campaign state, checks the expected revision, invokes this CLI, commits the new state after success, and returns a player-safe card. It is a low-frequency single-user bridge, not a native MCP tool; each operation incurs a Git commit and Actions run. The player-facing interface remains the ChatGPT conversation.

Authoritative cross-system references:
- `GM_Training/14_ROLL_RESOLUTION_ROUTING_PROTOCOL.md`
- `GM_Training/07_RUNTIME_CONTROL_PROTOCOL.md` — especially the player_reply_payload allowlist and §14.14 / §14.19
- `GM_Training/GITHUB_RUNTIME_SAVE_QUICK_PATH.md`
- `GM_Training/Testing/Fixtures/ROLL_RUNTIME_APPLICATION_ADAPTER_v1/README.md`

Daggerheart-specific authority:
- `Systems/Daggerheart/Runtime/ROLL_RUNTIME_SPEC.md`
- `Systems/Daggerheart/Runtime/roll_runtime.py`

## Host call sequence

1. Resolve the active Campaign Binding and verify Core Set / expansion scope.
2. Load the authoritative current character, GM, target and scene fields from existing Runtime State / Resource Ledger. Do not hydrate Hope or Fear from a stale roll snapshot.
3. Prepare the Daggerheart Roll Draft using the bound character / scene facts.
4. Render only `render_payload(roll_id, viewer="player")` for player confirmation. Keep `viewer="gm"` on the GM side.
5. After confirmation, call `roll()`. This applies pre-roll Experience and Help costs in the adapter's in-memory working state and records a separate cost event.
6. Resolve the automatic result with `commit()`. The result event is separate from the pre-roll cost event.
7. If an Attack / damaging Spellcast succeeds, prepare and roll damage. Resolve target damage only after any player Armor Slot choice is made.
8. Call `host_event_payloads()` with canonical Resource Ledger field paths. It returns separate pre-cost, outcome and optional damage-application event payloads in order.
9. The existing host adds its event revision, batch, base/target revision and payload-version metadata, then applies the events through the existing Runtime / Resource Ledger flow.
10. Render the returned `player_reply_payload` only after the host has applied and verified the relevant event batch. Do not expose the internal event envelope to the player.

## Host event mapping

Example mapping (illustrative field paths; the active Campaign must supply real IDs):

```python
events = runtime.host_event_payloads(
    roll_id,
    resource_fields={
        "actor_hope": "characters.zarek.hope",
        "actor_stress": "characters.zarek.stress",
        "gm_fear": "gm.fear",
        "helpers": {
            "ally_01": "characters.ally_01.hope",
        },
    },
    damage_id="damage_01",
    damage_fields={
        "adversary_01": {
            "hp": "adversaries.adversary_01.hp",
        },
        "zarek": {
            "hp": "characters.zarek.hp",
            "armor_slots": "characters.zarek.armor_slots_marked",
        },
    },
)
```

The adapter emits an ordered list. It works on deep copies of all injected state, so the host's authoritative objects are not mutated before ledger application. Each item contains:
- `event_id`: stable event identity from the Daggerheart adapter;
- `event_type`: pre-roll cost, roll resolution or damage application;
- `resource_deltas`: canonical field-path deltas for the host ledger;
- `player_reply_payload`: allowlisted player-facing projection only.

The host remains responsible for `event_revision_id`, `batch_id`, `base_revision`, `target_revision`, `payload_version`, persistence proof and independent read-back. The adapter does not claim that an event is saved merely because it returned an envelope. The private Bridge now retains returned host event envelopes in its private campaign state for audit and future integration; this does not mean the external generic Resource Ledger has applied them.

## Resource ownership and recovery

- For the current private chat bridge, the single live authority for managed resources is `state/campaign.json` → `runtime_state`: Hope / Stress at `characters.<id>`, HP / Armor Slots at `damage_targets.<id>`, and GM Fear at `gm.fear`. Do not maintain a second current-value ledger in the character sheet.
- A formal binding manifest stores campaign identity, ruleset version, source sheet IDs/revisions and static sheet snapshots. Static snapshots must exclude current Hope, Stress, HP, Armor Slots and Fear. The binding validator generates canonical resource paths and requires each Runtime character to have a sheet binding and each PC to have a matching PC damage target.
- The character card shown in chat is a projection: bound static sheet + current values read from the same authoritative Runtime state. The source card is not re-read for live resource balances.
- Hope, Fear and Stress balances are owned by the active Runtime State.
- `to_snapshot()` stores roll drafts, resolved dice, idempotency events, damage rolls and damage application records. It deliberately omits character and GM resource balances.
- `from_snapshot(..., characters=..., gm=..., damage_targets=...)` requires the host to inject authoritative current balances and current target HP / Armor Slot state. These are copied into a working state and are not mutated in the host.
- DamageTargetState stores current HP and Armor Slot state only in the working adapter. The default limit is one Armor Slot per incoming attack; explicit armor / card features may override `armor_slots_per_hit_limit` and `armor_reduction_per_slot`, after the host has validated any required costs (such as Stress). These fields are never written into the roll snapshot; the host must hydrate them from authoritative Campaign Runtime State / character data.
- A duplicate event is a verify/read operation. The host must not apply the same `event_id` twice.
- If host persistence fails or read-back disagrees, keep the batch INCOMPLETE / DISPUTED according to the generic Runtime protocol. Do not continue as though the player-facing state is committed.

### Lightweight GM Fear updates

The authoritative Fear balance remains the existing `gm.fear` field in Campaign Runtime State. Do not introduce a second Fear ledger or require a full transaction history for routine GM decisions.

For a manual GM gain or spend that is not already applied by the roll adapter:
1. Read the current `gm.fear` value when the Fear-triggered decision occurs.
2. Apply the rule-authorized delta directly, respecting the 0–12 bounds and checking affordability before a spend.
3. Write the resulting current value back to the same authoritative state field.
4. Add a short reason to the same state update / existing event note (for example, `Fear 6→5: paid 1 for adversary Fear Feature`).

Do not poll or re-read the balance after every ordinary GM Move, and do not reconstruct it by summing old notes. Routine changes need only the current value plus their concise reason. Reconcile or perform an independent read-back only when a write fails, state conflicts, or a Session is being recovered. Existing roll-adapter events continue through the existing host commit path; this instruction does not bypass their commit contract or create a parallel persistence mechanism.

For an adversary attack, no PC Hope is generated and no GM Fear is generated. Use `render_adversary_attack_payload()` for the player-safe incoming attack card. If the GM spends 1 Fear to add an adversary Experience, map that separate cost with `host_adversary_attack_event_payload()`. Then use `host_damage_event_payload()` after damage has been applied to map HP / Armor Slot deltas into the host ledger.

## Player projection security

The adapter's player projection uses only the generic Runtime allowlist:
`kind`, `headline`, `result`, `dice`, `choices`, `resource_changes`, `current_resources`, `narrative`, `pending_notice`.

It excludes:
- GM Fear balance;
- internal roll / event / batch / ledger / manifest IDs;
- GM-only consequence drafts;
- hidden Difficulty when `difficulty_visible=False`;
- internal target IDs from damage cards.

The GM payload is a separate explicit path. The renderer must never receive the GM payload and attempt to hide fields with CSS or client-side filtering.

## Current UI boundary

The repository contains rule documents, Python runtime components, test harnesses and a private Actions execution bridge. The ChatGPT conversation is the player-facing interface; there is no separate Daggerheart frontend package or native ChatGPT MCP connector. `DaggerheartRollCard` and `DaggerheartDamageCard` are structured renderer contracts only. A future host renderer must display the Hope and Fear dice distinctly, list each modifier and Experience, show actual resource deltas, and expose only player-approved fields.

Until a native renderer is connected and independently tested, status remains:
- Roll / damage mechanics: implemented and automated-tested.
- Player-safe projection contract: implemented and automated-tested.
- Existing Runtime / Resource Ledger host mapping: contract implemented; production host call not yet connected.
- Interactive chat UI: not integrated.
- Live play validation: not started.

## Low-latency check path

For an explicitly committed check with known stakes and no pre-roll Hope costs, the host may use `quick_roll` to execute Draft → Roll → Commit in one CLI / Bridge operation. If Experience or Help is selected, retain the normal prepare → show Hope cost → confirm flow. This is a transport optimization only; it does not alter the roll rules or remove state validation.

See [RUNTIME_PERFORMANCE_FAST_PATH.md](./RUNTIME_PERFORMANCE_FAST_PATH.md) for the call-count and recovery policy.

