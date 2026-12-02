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
SUPPORTED_OPERATIONS = ("healthcheck", "prepare_roll", "confirm_roll", "cancel_roll")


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
    if operation not in {"prepare_roll", "confirm_roll", "cancel_roll"}:
        raise ValueError(f"Unsupported operation: {operation}")

    runtime = _load_runtime(request.get("state"))
    args = _require_object(request.get("input", {}), "input")
    host_events = []

    if operation == "prepare_roll":
        draft = runtime.prepare(**args)
        roll_id = draft["roll_id"]
        player_card = runtime.render_payload(roll_id, viewer="player")
    elif operation == "confirm_roll":
        roll_id = args.get("roll_id")
        if not isinstance(roll_id, str) or not roll_id:
            raise ValueError("input.roll_id is required")
        test_mode = request.get("test_mode", False)
        if not isinstance(test_mode, bool):
            raise ValueError("test_mode must be boolean")
        dice = args.get("dice")
        if dice is not None and not test_mode:
            raise ValueError("Injected dice are allowed only in test_mode")
        result = runtime.roll(roll_id, dice=dice)
        host_events.append(runtime.commit(roll_id))
        player_card = runtime.render_payload(roll_id, viewer="player")
    else:
        roll_id = args.get("roll_id")
        if not isinstance(roll_id, str) or not roll_id:
            raise ValueError("input.roll_id is required")
        outcome = runtime.cancel(roll_id)
        player_card = {
            "component": "DaggerheartRollCard",
            "data": {
                "kind": "roll_cancelled",
                "headline": "已取消本次投掷",
                "result": "未消耗资源",
                "pending_notice": "可以重新描述行动",
            },
        }
        host_events.append(outcome)

    response = {
        "schema": RESPONSE_SCHEMA, "schema_version": SCHEMA_VERSION,
        "request_id": request_id, "ok": True, "operation": operation,
        "player_card": player_card,
        "host_events": host_events,
        "state": _export_state(runtime),
        "runtime_snapshot": runtime.to_snapshot(),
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
