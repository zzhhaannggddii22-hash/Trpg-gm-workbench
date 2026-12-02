"""Local Python adapter for ChatGPT-facing Daggerheart Runtime operations.

A persistent Python environment may keep one live Runtime per runtime_session_id.
Compact responses avoid routine full-state and snapshot serialization; checkpoint
responses export them on demand. The adapter does not provide a UI or remote host.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import copy
import hashlib
import json
from pathlib import Path
import sys
from collections import OrderedDict

try:
    from .roll_runtime import (
        CharacterState, DamageTargetState, DaggerheartRollRuntime, GMState,
    )
except ImportError:  # direct script execution
    from roll_runtime import (
        CharacterState, DamageTargetState, DaggerheartRollRuntime, GMState,
    )


REQUEST_SCHEMA = "daggerheart-chat-runtime-request"
RESPONSE_SCHEMA = "daggerheart-chat-runtime-response"
SCHEMA_VERSION = 1
SUPPORTED_OPERATIONS = (
    "healthcheck", "export_checkpoint",
    "prepare_roll", "quick_roll", "confirm_roll", "cancel_roll",
    "prepare_damage", "roll_damage", "apply_damage",
    "prepare_adversary_attack", "roll_adversary_attack",
    "prepare_adversary_damage",
    "resolve_pc_attack", "resolve_adversary_attack",
    "mark_stress", "clear_stress", "resolve_death_move", "complete_blaze_of_glory",
    "resolve_rest", "resolve_interrupted_long_rest_counter",
    "add_countdown", "advance_countdown", "close_countdown",
)


def _require_object(value, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


def _load_runtime(state):
    state = _require_object(state, "state")
    raw_characters = _require_object(state.get("characters"), "state.characters")
    if not raw_characters:
        raise ValueError("state.characters must contain at least one character")
    characters = {}
    for character_id, raw in raw_characters.items():
        raw = dict(_require_object(raw, f"character {character_id}"))
        raw.setdefault("character_id", character_id)
        raw.setdefault("hope_max", 6)
        raw.setdefault("vulnerable", raw.get("stress", 0) == raw.get("stress_max", 6))
        if raw["character_id"] != character_id:
            raise ValueError(f"Character key mismatch: {character_id}")
        characters[character_id] = CharacterState(**raw)

    raw_gm = _require_object(state.get("gm", {}), "state.gm")
    gm = GMState(**raw_gm)
    raw_targets = _require_object(state.get("damage_targets", {}), "state.damage_targets")
    damage_targets = {}
    for target_id, raw in raw_targets.items():
        raw = dict(_require_object(raw, f"damage target {target_id}"))
        raw.setdefault("target_id", target_id)
        if raw["target_id"] != target_id:
            raise ValueError(f"Damage target key mismatch: {target_id}")
        damage_targets[target_id] = DamageTargetState(**raw)

    snapshot = state.get("runtime_snapshot")
    if snapshot is None:
        runtime = DaggerheartRollRuntime(characters, gm)
        runtime.damage_targets = damage_targets
    else:
        runtime = DaggerheartRollRuntime.from_snapshot(
            _require_object(snapshot, "state.runtime_snapshot"),
            characters=characters, gm=gm, damage_targets=damage_targets,
        )
    return runtime



# Persistent in-process sessions: a Python kernel loads the adapter once and
# keeps the live Runtime object between process_request() calls.
_ACTIVE_RUNTIME_SESSIONS = OrderedDict()
_MAX_ACTIVE_RUNTIME_SESSIONS = 8

# Request-level idempotency protects against accidental tool retries. The cache
# is deliberately process-local and bounded; campaign checkpoints remain the
# recovery mechanism after a Python environment restart.
_REQUEST_RESPONSE_CACHE = OrderedDict()
_MAX_CACHED_REQUESTS = 256


def _select_runtime(request):
    session_id = request.get("runtime_session_id")
    reset = request.get("reset_runtime_session", False)
    if not isinstance(reset, bool):
        raise ValueError("reset_runtime_session must be boolean")
    if session_id is None:
        return _load_runtime(request.get("state")), None
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("runtime_session_id must be a non-empty string")

    if session_id in _ACTIVE_RUNTIME_SESSIONS and not reset:
        runtime = _ACTIVE_RUNTIME_SESSIONS.pop(session_id)
        _ACTIVE_RUNTIME_SESSIONS[session_id] = runtime
        return runtime, session_id

    if request.get("state") is None:
        raise ValueError(
            "A new or reset Runtime session requires state; pass state once at session start"
        )
    runtime = _load_runtime(request["state"])
    _ACTIVE_RUNTIME_SESSIONS.pop(session_id, None)
    _ACTIVE_RUNTIME_SESSIONS[session_id] = runtime
    while len(_ACTIVE_RUNTIME_SESSIONS) > _MAX_ACTIVE_RUNTIME_SESSIONS:
        _ACTIVE_RUNTIME_SESSIONS.popitem(last=False)
    return runtime, session_id


def _cache_runtime(runtime, session_id):
    if session_id is None:
        return
    _ACTIVE_RUNTIME_SESSIONS.pop(session_id, None)
    _ACTIVE_RUNTIME_SESSIONS[session_id] = runtime
    while len(_ACTIVE_RUNTIME_SESSIONS) > _MAX_ACTIVE_RUNTIME_SESSIONS:
        _ACTIVE_RUNTIME_SESSIONS.popitem(last=False)


def _export_state(runtime):
    return {
        "characters": {
            key: asdict(value) for key, value in runtime.characters.items()
        },
        "gm": asdict(runtime.gm),
        "damage_targets": {
            key: asdict(value) for key, value in runtime.damage_targets.items()
        },
    }


def _allow_injected_dice(args, test_mode, keys):
    found = [key for key in keys if key in args]
    if found and not test_mode:
        raise ValueError("Injected dice are allowed only in test_mode")
    return found


def _process_request_uncached(request):
    request = _require_object(request, "request")
    if request.get("schema") != REQUEST_SCHEMA:
        raise ValueError("Unsupported request schema")
    if request.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Unsupported request schema version")
    request_id = request.get("request_id")
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("request_id is required")

    operation = request.get("operation")
    if operation == "healthcheck":
        return {
            "schema": RESPONSE_SCHEMA, "schema_version": SCHEMA_VERSION,
            "request_id": request_id, "ok": True,
            "supported_operations": list(SUPPORTED_OPERATIONS),
            "runtime": "DaggerheartRollRuntime",
        }
    if operation not in SUPPORTED_OPERATIONS:
        raise ValueError(f"Unsupported operation: {operation}")

    runtime, runtime_session_id = _select_runtime(request)
    response_mode = request.get(
        "response_mode", "compact" if runtime_session_id is not None else "full"
    )
    if response_mode not in {"compact", "full", "checkpoint"}:
        raise ValueError("response_mode must be compact, full, or checkpoint")
    args = dict(_require_object(request.get("input", {}), "input"))
    test_mode = request.get("test_mode", False)
    if not isinstance(test_mode, bool):
        raise ValueError("test_mode must be boolean")
    host_events = []
    roll_id = None
    damage_id = None
    attack_id = None

    if operation == "export_checkpoint":
        # Explicit read-only checkpoint export. The response mode below adds
        # the authoritative host state and Runtime snapshot.
        player_card = None

    elif operation == "resolve_pc_attack":
        # One committed PC attack action: attack roll -> damage roll -> apply
        # damage to an adversary. PC-target damage deliberately pauses for the
        # player's Armor Slot decision.
        roll_args = dict(_require_object(args.get("roll"), "input.roll"))
        damage_args = dict(_require_object(args.get("damage"), "input.damage"))
        if roll_args.get("flow", "attack") not in {"attack", "spellcast"}:
            raise ValueError("resolve_pc_attack requires an attack or spellcast flow")
        if roll_args.get("experiences") or roll_args.get("help_character_ids"):
            raise ValueError(
                "resolve_pc_attack cannot spend pre-roll Hope; use prepare_roll/confirm_roll"
            )
        roll_dice = args.get("roll_dice")
        damage_dice = args.get("damage_dice")
        _allow_injected_dice(
            {"roll_dice": roll_dice} if roll_dice is not None else {},
            test_mode, ("roll_dice",)
        )
        _allow_injected_dice(
            {"damage_dice": damage_dice} if damage_dice is not None else {},
            test_mode, ("damage_dice",)
        )
        if not damage_args.get("target_id"):
            damage_args["target_id"] = roll_args.get("target_id")
        if not damage_args.get("target_id"):
            raise ValueError("input.damage.target_id or input.roll.target_id is required")

        attack_draft = runtime.prepare(**roll_args)
        roll_id = attack_draft["roll_id"]
        runtime.roll(roll_id, dice=roll_dice)
        runtime.commit(roll_id)
        roll = runtime.drafts[roll_id]
        host_events.extend(runtime.host_event_payloads(
            roll_id,
            resource_fields={
                "actor_hope": f"characters.{roll.actor_id}.hope",
                "actor_stress": f"characters.{roll.actor_id}.stress",
                "gm_fear": "gm.fear",
                "helpers": {key: f"characters.{key}.hope" for key in roll.help_character_ids},
            },
        ))
        player_card = runtime.render_payload(roll_id, viewer="player")
        resolution = {"attack_roll_id": roll_id, "attack": runtime.results[roll_id]}
        if runtime.results[roll_id]["success"]:
            damage_draft = runtime.prepare_damage(attack_roll_id=roll_id, **damage_args)
            damage_id = damage_draft["damage_id"]
            runtime.roll_damage(damage_id, dice=damage_dice)
            damage_card = runtime.render_damage_payload(damage_id)
            target_id = damage_args["target_id"]
            target = runtime.damage_targets[target_id]
            if target.kind == "adversary":
                damage_application = runtime.apply_damage(damage_id, target_id)
                host_events.append(damage_application)
                damage_card = runtime.render_damage_payload(damage_id)
                resolution["damage_application"] = damage_application
            else:
                resolution["damage_application"] = {
                    "status": "pending_player_armor_choice",
                    "damage_id": damage_id,
                    "target_id": target_id,
                }
            resolution["damage_id"] = damage_id
            resolution["damage"] = runtime.damage_results[damage_id]
        else:
            damage_card = None
            resolution["damage"] = None

    elif operation == "resolve_adversary_attack":
        # Adversary attack and damage dice are resolved in one call. Applying
        # damage to a PC pauses for the player's Armor Slot decision.
        attack_args = dict(_require_object(args.get("attack"), "input.attack"))
        d20 = args.get("d20")
        extra_d20 = args.get("extra_d20")
        damage_dice = args.get("damage_dice")
        injected = {}
        if d20 is not None:
            injected["d20"] = d20
        if extra_d20 is not None:
            injected["extra_d20"] = extra_d20
        _allow_injected_dice(injected, test_mode, ("d20", "extra_d20"))
        _allow_injected_dice(
            {"damage_dice": damage_dice} if damage_dice is not None else {},
            test_mode, ("damage_dice",)
        )
        attack_draft = runtime.prepare_adversary_attack(**attack_args)
        attack_id = attack_draft["attack_id"]
        runtime.roll_adversary_attack(
            attack_id, d20=d20, extra_d20=extra_d20
        )
        gm_fear_field = args.get("gm_fear_field")
        if gm_fear_field is not None:
            event = runtime.host_adversary_attack_event_payload(
                attack_id, gm_fear_field=gm_fear_field
            )
            if event is not None:
                host_events.append(event)
        player_card = runtime.render_adversary_attack_payload(
            attack_id, viewer="player"
        )
        resolution = {
            "attack_id": attack_id,
            "attack": runtime.adversary_attack_results[attack_id],
            "damage": None,
        }
        if runtime.adversary_attack_results[attack_id]["success"]:
            damage_draft = runtime.prepare_adversary_damage(attack_id)
            damage_id = damage_draft["damage_id"]
            runtime.roll_damage(damage_id, dice=damage_dice)
            damage_card = runtime.render_damage_payload(damage_id)
            resolution["damage_id"] = damage_id
            resolution["damage"] = runtime.damage_results[damage_id]
            resolution["damage_application"] = {
                "status": "pending_player_armor_choice",
                "damage_id": damage_id,
                "target_id": runtime.damage_results[damage_id]["target_id"],
            }
        else:
            damage_card = None

    elif operation == "prepare_roll":
        draft = runtime.prepare(**args)
        roll_id = draft["roll_id"]
        player_card = runtime.render_payload(roll_id, viewer="player")

    elif operation == "quick_roll":
        # Fast path for an explicitly committed action with no pre-roll Hope costs.
        # Experience and Help require the normal prepare/confirm interaction.
        if args.get("experiences") or args.get("help_character_ids"):
            raise ValueError("quick_roll cannot spend Hope; use prepare_roll then confirm_roll")
        dice = args.pop("dice", None)
        _allow_injected_dice({"dice": dice} if dice is not None else {}, test_mode, ("dice",))
        draft = runtime.prepare(**args)
        roll_id = draft["roll_id"]
        runtime.roll(roll_id, dice=dice)
        runtime.commit(roll_id)
        draft = runtime.drafts[roll_id]
        host_events.extend(runtime.host_event_payloads(
            roll_id,
            resource_fields={
                "actor_hope": f"characters.{draft.actor_id}.hope",
                "actor_stress": f"characters.{draft.actor_id}.stress",
                "gm_fear": "gm.fear",
                "helpers": {key: f"characters.{key}.hope" for key in draft.help_character_ids},
            },
        ))
        player_card = runtime.render_payload(roll_id, viewer="player")

    elif operation == "confirm_roll":
        roll_id = args.get("roll_id")
        if not isinstance(roll_id, str) or not roll_id:
            raise ValueError("input.roll_id is required")
        _allow_injected_dice(args, test_mode, ("dice",))
        result = runtime.roll(roll_id, dice=args.get("dice"))
        runtime.commit(roll_id)
        draft = runtime.drafts[roll_id]
        host_events.extend(runtime.host_event_payloads(
            roll_id,
            resource_fields={
                "actor_hope": f"characters.{draft.actor_id}.hope",
                "actor_stress": f"characters.{draft.actor_id}.stress",
                "gm_fear": "gm.fear",
                "helpers": {key: f"characters.{key}.hope" for key in draft.help_character_ids},
            },
        ))
        player_card = runtime.render_payload(roll_id, viewer="player")

    elif operation == "cancel_roll":
        roll_id = args.get("roll_id")
        if not isinstance(roll_id, str) or not roll_id:
            raise ValueError("input.roll_id is required")
        outcome = runtime.cancel(roll_id)
        host_events.append(outcome)
        player_card = {
            "component": "DaggerheartRollCard",
            "data": {
                "kind": "roll_cancelled",
                "headline": "已取消本次投掷",
                "result": "未消耗资源",
                "pending_notice": "可以重新描述行动",
            },
        }

    elif operation == "prepare_damage":
        draft = runtime.prepare_damage(**args)
        damage_id = draft["damage_id"]
        target_id = draft.get("target_id")
        player_card = runtime.render_damage_payload(
            damage_id, viewer="player", target_id=target_id
        )

    elif operation == "roll_damage":
        damage_id = args.get("damage_id")
        if not isinstance(damage_id, str) or not damage_id:
            raise ValueError("input.damage_id is required")
        _allow_injected_dice(args, test_mode, ("dice",))
        runtime.roll_damage(damage_id, dice=args.get("dice"))
        player_card = runtime.render_damage_payload(damage_id, viewer="player")

    elif operation == "apply_damage":
        damage_id = args.get("damage_id")
        target_id = args.get("target_id")
        if not isinstance(damage_id, str) or not damage_id:
            raise ValueError("input.damage_id is required")
        if not isinstance(target_id, str) or not target_id:
            raise ValueError("input.target_id is required")
        damage_fields = args.pop("damage_fields", None)
        outcome = runtime.apply_damage(**args)
        if damage_fields is not None:
            host_events.append(runtime.host_damage_event_payload(
                damage_id, damage_fields=damage_fields, target_id=target_id
            ))
        else:
            host_events.append(outcome)
        player_card = runtime.render_damage_payload(
            damage_id, viewer="player", target_id=target_id
        )

    elif operation == "mark_stress":
        outcome = runtime.mark_stress(**args)
        host_events.append(outcome)
        player_card = {"component": "DaggerheartResourceCard", "data": {"kind": "stress_marked", **outcome}}

    elif operation == "clear_stress":
        outcome = runtime.clear_stress(**args)
        host_events.append(outcome)
        player_card = {"component": "DaggerheartResourceCard", "data": {"kind": "stress_cleared", **outcome}}

    elif operation == "resolve_death_move":
        _allow_injected_dice(args, test_mode, ("hope_die", "fear_die"))
        outcome = runtime.resolve_death_move(**args)
        host_events.append(outcome)
        player_card = {"component": "DaggerheartDeathMoveCard", "data": outcome}

    elif operation == "resolve_rest":
        _allow_injected_dice(args, test_mode, ("gm_fear_die",))
        outcome = runtime.resolve_rest(**args)
        host_events.append(outcome)
        if outcome.get("fear_event"):
            host_events.append(outcome["fear_event"])
        host_events.extend(outcome.get("wake_events", []))
        player_card = {
            "component": "DaggerheartRestCard",
            "data": outcome,
        }

    elif operation == "resolve_interrupted_long_rest_counter":
        outcome = runtime.resolve_interrupted_long_rest_counter(**args)
        host_events.append(outcome)
        player_card = {
            "component": "DaggerheartRestCard",
            "data": outcome,
        }

    elif operation == "complete_blaze_of_glory":
        outcome = runtime.complete_blaze_of_glory(**args)
        host_events.append(outcome)
        player_card = {
            "component": "DaggerheartDeathMoveCard",
            "data": outcome,
        }

    elif operation == "add_countdown":
        outcome = runtime.add_countdown(**args)
        host_events.append(outcome)
        player_card = {"component": "DaggerheartCountdownCard", "data": outcome}

    elif operation == "advance_countdown":
        outcome = runtime.advance_countdown(**args)
        host_events.append(outcome)
        player_card = {"component": "DaggerheartCountdownCard", "data": outcome}

    elif operation == "close_countdown":
        outcome = runtime.close_countdown(**args)
        host_events.append(outcome)
        player_card = {"component": "DaggerheartCountdownCard", "data": outcome}

    elif operation == "prepare_adversary_attack":
        draft = runtime.prepare_adversary_attack(**args)
        attack_id = draft["attack_id"]
        player_card = runtime.render_adversary_attack_payload(attack_id, viewer="player")

    elif operation == "roll_adversary_attack":
        attack_id = args.get("attack_id")
        if not isinstance(attack_id, str) or not attack_id:
            raise ValueError("input.attack_id is required")
        _allow_injected_dice(args, test_mode, ("d20", "extra_d20"))
        runtime.roll_adversary_attack(
            attack_id, d20=args.get("d20"), extra_d20=args.get("extra_d20")
        )
        gm_fear_field = args.get("gm_fear_field")
        if gm_fear_field is not None:
            event = runtime.host_adversary_attack_event_payload(
                attack_id, gm_fear_field=gm_fear_field
            )
            if event is not None:
                host_events.append(event)
        player_card = runtime.render_adversary_attack_payload(attack_id, viewer="player")

    else:  # prepare_adversary_damage
        draft = runtime.prepare_adversary_damage(**args)
        damage_id = draft["damage_id"]
        player_card = runtime.render_damage_payload(damage_id, viewer="player")

    _cache_runtime(runtime, runtime_session_id)
    response = {
        "schema": RESPONSE_SCHEMA, "schema_version": SCHEMA_VERSION,
        "request_id": request_id, "ok": True, "operation": operation,
        "player_card": player_card, "host_events": host_events,
    }
    if "damage_card" in locals():
        response["damage_card"] = damage_card
    if "resolution" in locals():
        response["resolution"] = resolution
    if runtime_session_id is not None:
        response["runtime_session_id"] = runtime_session_id
    if response_mode in {"full", "checkpoint"}:
        runtime_snapshot = runtime.to_snapshot()
        snapshot_size = len(json.dumps(
            runtime_snapshot, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8"))
        if snapshot_size > 192 * 1024:
            raise ValueError(
                f"Runtime snapshot exceeds 192 KiB safety budget ({snapshot_size} bytes)"
            )
        response["state"] = _export_state(runtime)
        response["runtime_snapshot"] = runtime_snapshot
    return response



def process_request(request):
    """Process a request once per (session, request_id) within this process.

    Replaying the same request returns the original response without repeating
    resource changes. Reusing an id for different content is rejected.
    """
    request = _require_object(request, "request")
    request_id = request.get("request_id")
    if not isinstance(request_id, str) or not request_id.strip():
        # Let the canonical validator produce the standard error.
        return _process_request_uncached(request)
    session_id = request.get("runtime_session_id")
    # Preserve legacy stateless calls and avoid caching potentially large,
    # read-only checkpoint exports.
    if not isinstance(session_id, str) or request.get("operation") == "export_checkpoint":
        return _process_request_uncached(request)
    cache_key = (session_id, request_id)
    try:
        canonical = json.dumps(request, ensure_ascii=False, sort_keys=True,
                               separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Request must contain JSON-compatible values") from exc
    fingerprint = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    cached = _REQUEST_RESPONSE_CACHE.get(cache_key)
    if cached is not None:
        cached_fingerprint, cached_response = cached
        if cached_fingerprint != fingerprint:
            raise ValueError("request_id was already used with different request content")
        _REQUEST_RESPONSE_CACHE.move_to_end(cache_key)
        return copy.deepcopy(cached_response)

    # Session-backed requests are transactional at the adapter boundary. If a
    # composite operation fails after partially mutating the live object, put
    # the prior object back (or discard a newly initialized failed session).
    transactional = request.get("operation") in {"resolve_pc_attack", "resolve_adversary_attack"}
    prior_runtime = None
    if transactional and isinstance(session_id, str) and session_id in _ACTIVE_RUNTIME_SESSIONS:
        prior_runtime = copy.deepcopy(_ACTIVE_RUNTIME_SESSIONS[session_id])
    try:
        response = _process_request_uncached(request)
    except Exception:
        if transactional and isinstance(session_id, str):
            if prior_runtime is None:
                _ACTIVE_RUNTIME_SESSIONS.pop(session_id, None)
            else:
                _ACTIVE_RUNTIME_SESSIONS[session_id] = prior_runtime
                _ACTIVE_RUNTIME_SESSIONS.move_to_end(session_id)
        raise
    _REQUEST_RESPONSE_CACHE[cache_key] = (fingerprint, copy.deepcopy(response))
    while len(_REQUEST_RESPONSE_CACHE) > _MAX_CACHED_REQUESTS:
        _REQUEST_RESPONSE_CACHE.popitem(last=False)
    return response


def call(
    operation: str,
    input: dict | None = None,
    *,
    state: dict | None = None,
    session_id: str = "daggerheart-active-session",
    response_mode: str | None = None,
    test_mode: bool = False,
    **options,
) -> dict:
    """Convenience entry point for one ChatGPT Runtime operation.

    Supply state only when starting or explicitly restoring a session.
    Ordinary play reuses the in-process Runtime for session_id.
    """
    import uuid

    request = {
        "schema": REQUEST_SCHEMA,
        "schema_version": SCHEMA_VERSION,
        "request_id": f"dh-{uuid.uuid4().hex}",
        "operation": operation,
        "runtime_session_id": session_id,
        "input": input or {},
        "test_mode": test_mode,
    }
    if state is not None:
        request["state"] = state
    if response_mode is not None:
        request["response_mode"] = response_mode
    request.update(options)
    return process_request(request)


def start_session(state: dict, *, session_id: str = "daggerheart-active-session") -> dict:
    """Initialize a session from authoritative character and scene state."""
    return call(
        "export_checkpoint", state=state, session_id=session_id,
        reset_runtime_session=True, response_mode="checkpoint",
    )


def checkpoint(*, session_id: str = "daggerheart-active-session") -> dict:
    """Export a read-only checkpoint without mutating game state."""
    return call("export_checkpoint", session_id=session_id, response_mode="checkpoint")


def restore(state: dict, *, session_id: str = "daggerheart-active-session") -> dict:
    """Restore a session from an exported state + runtime_snapshot pair."""
    return call(
        "export_checkpoint", state=state, session_id=session_id,
        reset_runtime_session=True, response_mode="checkpoint",
    )

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request-file", type=Path)
    args = parser.parse_args(argv)
    try:
        raw = args.request_file.read_text(encoding="utf-8") if args.request_file else sys.stdin.read()
        if len(raw.encode("utf-8")) > 262144:
            raise ValueError("Request exceeds 256 KiB")
        request = json.loads(raw)
        response = process_request(request)
        print(json.dumps(response, ensure_ascii=False, sort_keys=True))
        return 0
    except Exception as exc:
        error = {
            "schema": RESPONSE_SCHEMA, "schema_version": SCHEMA_VERSION,
            "ok": False,
            "error": {"type": type(exc).__name__, "message": str(exc)},
        }
        print(json.dumps(error, ensure_ascii=False, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())