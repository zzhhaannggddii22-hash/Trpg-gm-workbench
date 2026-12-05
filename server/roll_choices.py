"""Player controls for the synthetic Daggerheart test table."""

import hashlib
import json
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from server.roll_workflow import DaggerheartAction, OperationId, RollRequest, compatible_daggerheart_checkpoint, project_player_card
from server.roll_narration import TURN_PREFIX


class DamageExample(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    operation_id: OperationId
    expected_state_revision: int = Field(ge=0)


class PlayerChoice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    revision: int = Field(ge=1)
    choice: Literal["roll", "accept_damage", "mark_armor"]


def _stored(conn, session_id, operation_id):
    receipt_id = f"{session_id}:{operation_id}"
    return conn.execute(
        "SELECT r.result_json,r.operation_type,e.state_revision FROM gm_operation_receipts r "
        "JOIN gm_events e ON e.session_id=r.session_id AND e.idempotency_key=? "
        "WHERE r.operation_id=? AND r.session_id=? AND r.status='completed'",
        (f"daggerheart:{receipt_id}", receipt_id, session_id),
    ).fetchone()


def _command_id(offer):
    return "player-choice-" + offer.removeprefix("offer-").removeprefix("damage-example-")


def _display(offer, row, *, choices=(), use_damage=False):
    result = json.loads(row["result_json"])
    card = result.get("damage_card") if use_damage else result.get("player_card")
    view = project_player_card(card) or project_player_card({"result": "已完成"})
    return {"id": offer, "revision": row["state_revision"], "view": view, "choices": list(choices)}


def conversation_rolls(conn, conversation_id):
    """Read public roll views in message order, keeping each offer in its initial position."""
    session = conn.execute(
        "SELECT s.id,s.mode,r.state_revision FROM gm_sessions s "
        "LEFT JOIN gm_system_states r ON r.session_id=s.id WHERE s.conversation_id=?", (conversation_id,),
    ).fetchone()
    if not session:
        return None
    events = conn.execute(
        "SELECT id,payload_json,state_revision,created_at FROM gm_events "
        "WHERE session_id=? AND event_type='system_operation' ORDER BY id", (session["id"],),
    )
    cards = {}
    for event in events:
        try:
            payload = json.loads(event["payload_json"])
        except (TypeError, ValueError):
            continue
        if not isinstance(payload, dict):
            continue
        operation_id = payload.get("operation_id")
        operation = payload.get("operation")
        key = f"event-{event['id']}"
        parent = None
        if isinstance(operation_id, str):
            if ((operation == "prepare_roll" and operation_id.startswith("offer-"))
                    or (operation == "resolve_adversary_attack" and operation_id.startswith("damage-example-"))):
                key = operation_id
            elif operation in ("confirm_roll", "apply_damage") and operation_id.startswith("player-choice-"):
                prefix = "offer-" if operation == "confirm_roll" else "damage-example-"
                parent = cards.get(prefix + operation_id.removeprefix("player-choice-"))
        view = project_player_card(payload.get("player_card"))
        damage = project_player_card(payload.get("damage_card"))
        if parent and view:
            if operation == "confirm_roll":
                parent["view"] = view
                parent["view_event_id"] = event["id"]
            else:
                parent["damage"] = view
                parent["damage_event_id"] = event["id"]
            parent["revision"] = event["state_revision"]
        elif view or damage:
            cards[key] = {"id": key, "message_id": payload.get("message_id"), "created_at": event["created_at"],
                          "revision": event["state_revision"], "view": view, "damage": damage,
                          "view_event_id": event["id"] if view else None,
                          "damage_event_id": event["id"] if damage and not view else None}
    if session["mode"] == "daggerheart_test":
        turns = conn.execute(
            "SELECT client_turn_key,status FROM gm_turns WHERE session_id=? "
            "AND client_turn_key LIKE ? AND status IN ('processing','failed_retryable')",
            (session["id"], TURN_PREFIX + "%"),
        )
        for turn in turns:
            card = cards.get(turn["client_turn_key"].removeprefix(TURN_PREFIX))
            if card:
                card["narration"] = turn["status"]
    return {**dict(session), "cards": list(cards.values())}


def create_router(check_auth, db_connect, run_operation, load_runtime, narrator):
    router = APIRouter(prefix="/api/gm/sessions/{session_id}/rolls/player")

    def read_table(conn, session_id):
        row = conn.execute(
            "SELECT r.* FROM gm_system_states r JOIN gm_sessions s ON s.id=r.session_id "
            "WHERE r.session_id=? AND s.mode='daggerheart_test' "
            "AND r.system_id='daggerheart' AND r.ruleset_version='Chinese 1.3'", (session_id,),
        ).fetchone()
        if not row:
            raise HTTPException(409, "请先启用匕首心测试桌")
        return row

    def armor_choices(table, result):
        state = json.loads(table["state_json"])
        state["runtime_snapshot"] = json.loads(table["runtime_snapshot_json"])
        damage_id = result["resolution"]["damage_id"]
        module = load_runtime()
        if not compatible_daggerheart_checkpoint(module, table["runtime_source_revision"]):
            raise HTTPException(409, "Runtime 版本已变，请核对测试桌")
        choices = []
        target = state["damage_targets"]["test_pc"]
        slots = target.get("armor_slots", 0) - target.get("armor_slots_marked", 0)
        for choice, armor, label in (("accept_damage", 0, "承受"), ("mark_armor", 1, "标记 1 护甲")):
            if armor > slots:
                continue
            # Use the Runtime against a disposable copy of the same authoritative
            # checkpoint so the option text agrees with the real application.
            runtime = module._load_runtime(state)
            try:
                preview = runtime.apply_damage(damage_id, "test_pc", armor_slots_to_mark=armor)
            except ValueError:
                if not armor:
                    raise
                continue
            choices.append({"id": choice, "label": f"{label} · 标记 {preview['hp_delta']} 生命"})
        return choices

    @router.get("/current")
    def current(session_id: str, authorization: str | None = Header(default=None)):
        check_auth(authorization)
        with db_connect() as conn:
            table = read_table(conn, session_id)
            event = conn.execute(
                "SELECT payload_json FROM gm_events WHERE session_id=? AND event_type='system_operation' "
                "AND state_revision=? ORDER BY id DESC LIMIT 1", (session_id, table["state_revision"]),
            ).fetchone()
            if not event:
                return None
            offer = json.loads(event["payload_json"]).get("operation_id", "")
            row = _stored(conn, session_id, offer)
        if not row:
            return None
        if row["operation_type"] == "prepare_roll" and offer.startswith("offer-"):
            return _display(offer, row, choices=[{"id": "roll", "label": "掷骰"}])
        if row["operation_type"] == "resolve_adversary_attack" and offer.startswith("damage-example-"):
            result = json.loads(row["result_json"])
            if result.get("damage_card"):
                return _display(offer, row, choices=armor_choices(table, result), use_damage=True)
            return _display(offer, row)
        if row["operation_type"] in {"confirm_roll", "apply_damage"} and offer.startswith("player-choice-"):
            suffix = offer.removeprefix("player-choice-")
            parent = "offer-" if row["operation_type"] == "confirm_roll" else "damage-example-"
            return _display(parent + suffix, row)
        return None

    @router.post("/offer")
    def offer(session_id: str, body: RollRequest, authorization: str | None = Header(default=None)):
        check_auth(authorization)
        try:
            action = DaggerheartAction.model_validate(body.input)
        except ValidationError as exc:
            raise HTTPException(422, "请检查属性、修正和难度") from exc
        offer_id = "offer-" + hashlib.sha256(body.operation_id.encode()).hexdigest()
        with db_connect() as conn:
            read_table(conn, session_id)
        displayed = current(session_id, authorization)
        if displayed and displayed["choices"] and displayed["id"] != offer_id:
            raise HTTPException(409, "请先完成当前玩家选择")
        run_operation(session_id, {
            "operation_id": offer_id, "expected_state_revision": body.expected_state_revision,
            "operation": "prepare_roll", "input": {**action.runtime_input(body.action), "roll_id": offer_id},
        })
        return current(session_id, authorization)

    @router.post("/damage-example")
    def damage_example(session_id: str, body: DamageExample, authorization: str | None = Header(default=None)):
        check_auth(authorization)
        offer_id = "damage-example-" + hashlib.sha256(body.operation_id.encode()).hexdigest()
        with db_connect() as conn:
            table = read_table(conn, session_id)
            state = json.loads(table["state_json"])
        if not state.get("damage_targets", {}).get("test_pc"):
            raise HTTPException(409, "请新建一张匕首心测试桌，载入带护甲的合成人物。")
        if state["characters"]["test_pc"].get("death_status", "alive") != "alive":
            raise HTTPException(409, "合成人物已无法承受下一次攻击，请新建测试桌。")
        displayed = current(session_id, authorization)
        if displayed and displayed["choices"] and displayed["id"] != offer_id:
            raise HTTPException(409, "请先完成当前玩家选择")
        run_operation(session_id, {
            "operation_id": offer_id, "expected_state_revision": body.expected_state_revision,
            "operation": "resolve_adversary_attack", "input": {"attack": {
                "attacker_id": "fixture_guard", "target_id": "test_pc",
                "description": "守卫的攻击 · 测试", "attack_modifier": 12, "target_evasion": 10,
                "damage_groups": [{"count": 2, "sides": 8}],
            }},
        })
        return current(session_id, authorization)

    @router.post("/{offer_id}/choose")
    def choose(session_id: str, offer_id: OperationId, body: PlayerChoice, tasks: BackgroundTasks,
               authorization: str | None = Header(default=None)):
        check_auth(authorization)
        with db_connect() as conn:
            table = read_table(conn, session_id)
            row = _stored(conn, session_id, offer_id)
            prior = _stored(conn, session_id, _command_id(offer_id))
        if not row or body.revision != row["state_revision"]:
            raise HTTPException(409, "检定版本已变，请刷新")
        if not prior and table["state_revision"] != body.revision:
            raise HTTPException(409, "检定版本已变，请刷新")
        if row["operation_type"] == "prepare_roll" and offer_id.startswith("offer-") and body.choice == "roll":
            operation = "confirm_roll"
            inputs = {"roll_id": offer_id}
        elif row["operation_type"] == "resolve_adversary_attack" and offer_id.startswith("damage-example-"):
            result = json.loads(row["result_json"])
            if not result.get("damage_card") or body.choice not in {"accept_damage", "mark_armor"}:
                raise HTTPException(409, "当前没有这项选择")
            if not prior and body.choice not in {option["id"] for option in armor_choices(table, result)}:
                raise HTTPException(409, "当前无法选择这项护甲")
            operation = "apply_damage"
            inputs = {"damage_id": result["resolution"]["damage_id"], "target_id": "test_pc",
                      "armor_slots_to_mark": int(body.choice == "mark_armor")}
        else:
            raise HTTPException(409, "当前没有这项选择")
        outcome = run_operation(session_id, {
            "operation_id": _command_id(offer_id), "expected_state_revision": body.revision,
            "operation": operation, "input": inputs,
        })
        with db_connect() as conn:
            saved = _stored(conn, session_id, outcome["operation_id"])
        display = _display(offer_id, saved)
        if display["view"]["phase"] == "resolved":
            views = [display["view"]]
            if operation == "apply_damage":
                attack = project_player_card(json.loads(row["result_json"]).get("player_card"))
                if attack:
                    views.insert(0, attack)
            narration_status = narrator.start(tasks, session_id, offer_id, display["revision"], views)
            if narration_status:
                display["narration"] = narration_status
        return {**display, "status": outcome["status"]}

    @router.get("/{offer_id}/narration")
    def narration(session_id: str, offer_id: OperationId, authorization: str | None = Header(default=None)):
        check_auth(authorization)
        return narrator.read(session_id, offer_id)

    return router
