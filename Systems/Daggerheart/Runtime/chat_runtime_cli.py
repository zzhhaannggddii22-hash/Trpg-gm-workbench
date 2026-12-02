"""JSON command-line host for ChatGPT-facing Daggerheart roll operations.

This is a transport-neutral adapter: a ChatGPT host, MCP server, or CI bridge
can submit one JSON request and receive a player-safe card plus private state.
It does not provide a UI or connect itself to ChatGPT.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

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
    "healthcheck",
    "prepare_roll", "quick_roll", "confirm_roll", "cancel_roll",
    "prepare_damage", "roll_damage", "apply_damage",
    "prepare_adversary_attack", "roll_adversary_attack",
    "prepare_adversary_damage",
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


def process_request(request):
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

    runtime = _load_runtime(request.get("state"))
    args = dict(_require_object(request.get("input", {}), "input"))
    test_mode = request.get("test_mode", False)
    if not isinstance(test_mode, bool):
        raise ValueError("test_mode must be boolean")
    host_events = []
    roll_id = None
    damage_id = None
    attack_id = None

    if operation == "prepare_roll":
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

    runtime_snapshot = runtime.to_snapshot()
    snapshot_size = len(json.dumps(runtime_snapshot, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    if snapshot_size > 192 * 1024:
        raise ValueError(f"Runtime snapshot exceeds 192 KiB safety budget ({snapshot_size} bytes)")
    response = {
        "schema": RESPONSE_SCHEMA, "schema_version": SCHEMA_VERSION,
        "request_id": request_id, "ok": True, "operation": operation,
        "player_card": player_card, "host_events": host_events,
        "state": _export_state(runtime), "runtime_snapshot": runtime_snapshot,
    }
    return response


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
