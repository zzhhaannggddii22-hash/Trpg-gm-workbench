"""Local GM check entry and the player-facing projection of committed roll events."""

import json
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError


OperationId = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{1,128}$")]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class RollRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    operation_id: OperationId
    expected_state_revision: int = Field(ge=0)
    action: ShortText
    input: dict


class DaggerheartAction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    trait: ShortText
    modifier: int = Field(ge=-99, le=99)
    difficulty: int = Field(ge=0, le=999)
    show_difficulty: bool = False

    def runtime_input(self, action):
        return {
            "actor_id": "test_pc",
            "description": action,
            "trait_name": self.trait,
            "trait_value": self.modifier,
            "difficulty": self.difficulty,
            "difficulty_visible": self.show_difficulty,
        }


def _object(value):
    return value if isinstance(value, dict) else {}


def _items(value):
    return value if isinstance(value, list) else []


def _scalar(value):
    return type(value) in (str, int, float, bool)


def _fields(values):
    return [{"label": label, "value": value} for label, value in values if _scalar(value)]


def _view(action, outcome, phase, metrics=(), details=(), dice=(), changes=(), notice=None, choices=()):
    return {
        "version": 1,
        "action": action if isinstance(action, str) and action else "系统检定",
        "outcome": outcome if _scalar(outcome) else None,
        "phase": phase,
        "metrics": _fields(metrics),
        "details": _fields(details),
        "dice": list(dice),
        "resource_changes": list(changes),
        "choices": list(choices),
        "notice": notice if isinstance(notice, str) else None,
    }


# Match the already adjudicated player-facing labels, including saved rolls.
_DAGGERHEART_VERDICTS = {
    "希望成功": ("success", "成功", "带希望"),
    "恐惧成功": ("success", "成功", "带恐惧"),
    "希望失败": ("failure", "失败", "带希望"),
    "恐惧失败": ("failure", "失败", "带恐惧"),
    "暴击成功": ("critical", "暴击成功", None),
    "反应成功": ("success", "反应成功", None),
    "反应失败": ("failure", "反应失败", None),
    "反应暴击": ("critical", "反应暴击", None),
    "命中": ("success", "命中", None),
    "未命中": ("failure", "未命中", None),
}


def _with_daggerheart_verdict(view):
    outcome = view["outcome"]
    verdict = _DAGGERHEART_VERDICTS.get(outcome) if isinstance(outcome, str) else None
    if verdict:
        tone, label, qualifier = verdict
        view["verdict"] = {"tone": tone, "label": label, "qualifier": qualifier}
    return view


def _daggerheart_view(data):
    kind = data.get("kind")
    selection = _object(data.get("choices"))
    delta = _object(data.get("resource_changes"))
    balances = _object(data.get("current_resources"))
    damage = kind in {"damage_draft", "damage_result"}
    resources = (("hp", "hp_marked", "标记生命"), ("armor_slots", "armor_slots_marked", "标记护甲")) if damage else (
        ("hope", "hope", "希望"), ("stress", "stress", "压力"),
    )
    changes = [
        {"label": label, "delta": delta[key], "current": balances.get(balance)
         if type(balances.get(balance)) is int else None}
        for key, balance, label in resources if type(delta.get(key)) is int and delta[key]
    ]
    dice = []
    trait = _object(selection.get("trait"))
    details = [("公式", selection.get("formula")), ("属性", trait.get("name")), ("属性修正", trait.get("value"))]
    result = data.get("result")
    if damage:
        for i, group in enumerate(_items(data.get("dice")), 1):
            group = _object(group)
            faces = [str(face) for face in _items(group.get("dice")) if type(face) is int]
            for face in faces:
                dice.append({"label": f"伤害骰组 {i}", "raw": int(face), "sides": group.get("sides")})
        details.extend([("伤害类型", selection.get("damage_type_label")),
                        ("固定修正", selection.get("flat_modifier")), ("暴击加值", selection.get("critical_bonus"))])
    else:
        faces = _object(data.get("dice"))
        for label, face, sides, tone in (
            ("希望骰", faces.get("hope"), 12, "hope"),
            ("恐惧骰", faces.get("fear"), 12, "fear"),
            (faces.get("situational_die_type") or "情境骰", faces.get("situational_die"), 6, "neutral"),
        ):
            if type(face) is int:
                dice.append({"label": label, "raw": face, "sides": sides, "tone": tone})
        for i, face in enumerate(_items(faces.get("help")), 1):
            if type(face) is int:
                dice.append({"label": f"协助骰 {i}", "raw": face, "sides": 6})
        details.extend([("采用的加值骰", faces.get("selected_bonus_die")),
                        ("劣势扣值", faces.get("disadvantage_penalty")),
                        ("经历希望花费", delta.get("experience_hope_cost"))])
        for key, label, name in (("modifiers", "修正", "source"), ("experiences", "经历", "name")):
            for modifier in _items(selection.get(key)):
                modifier = _object(modifier)
                details.append((f"{label} · {modifier[name]}" if isinstance(modifier.get(name), str) else label,
                                modifier.get("value")))
    phase = {"roll_draft": "declared", "damage_draft": "declared", "roll_cancelled": "cancelled",
             "damage_result": "resolved" if "hp" in delta else "rolled"}.get(kind, "resolved")
    if kind == "damage_result" and type(result) is int:
        result_text = "伤害已结算" if phase == "resolved" else "待确认伤害"
    else:
        result_text = result
    view = _view(data.get("headline"), result_text, phase,
                 (("总值", result if damage else selection.get("total")), ("难度", selection.get("difficulty"))),
                 details, dice, changes, data.get("pending_notice"))
    if damage:
        view["kind"] = "damage"
    return _with_daggerheart_verdict(view)


def _daggerheart_attack_view(data):
    choices = _object(data.get("choices"))
    dice = _object(data.get("dice"))
    faces = _items(dice.get("d20"))
    selected = dice.get("selected_d20")
    used = faces.index(selected) if selected in faces else -1
    view = _view(data.get("headline"), data.get("result"),
                 "resolved" if dice else "declared",
                 (("攻击总值", choices.get("total")),),
                 (("采用的骰面", dice.get("selected_d20")), ("攻击修正", choices.get("attack_modifier"))),
                 [{"label": f"攻击骰 {i + 1}", "raw": face, "sides": 20,
                   "used": i == used if len(faces) > 1 else None}
                  for i, face in enumerate(faces) if type(face) is int],
                 notice=data.get("pending_notice"))
    return _with_daggerheart_verdict(view)


def project_player_card(card):
    """Adapt an existing authorized card to the shared display contract."""
    card = _object(card)
    if not card:
        return None
    data = _object(card.get("data"))
    if card.get("component") == "TriangleAgencyDiceCard":
        return project_triangle_player_view(data)
    if card.get("component") == "MothershipCheckCard":
        return _view(data.get("title"), data.get("result"), "resolved",
                     metrics=data.get("metrics", ()),
                     details=((item["label"], item["value"]) for item in data.get("details", ())),
                     dice=data.get("dice", ()))
    if card.get("component") == "BladesCheckCard":
        view = _view(data.get("title"), data.get("result"), "resolved",
                     details=((item["label"], item["value"]) for item in data["details"]),
                     dice=data["dice"])
        return {**view, "view_id": data["view_id"], "revision": data["revision"]}
    if card.get("component") == "DaggerheartAdversaryAttackCard":
        return _daggerheart_attack_view(data)
    if card.get("component") in ("DaggerheartRollCard", "DaggerheartDamageCard") and data.get("kind") in (
        "roll_result", "roll_draft", "roll_cancelled", "damage_result", "damage_draft",
    ):
        return _daggerheart_view(data)
    if not data:
        data = card
    outcome = next((data[key] for key in ("result", "outcome", "summary", "result_text", "narrative")
                    if _scalar(data.get(key))), None)
    if outcome is None and isinstance(data.get("success"), bool):
        outcome = "成功" if data["success"] else "失败"
    difficulty = None if data.get("difficulty_visible") is False else data.get("difficulty")
    return _view(data.get("headline") or data.get("action") or data.get("title") or data.get("description"),
                 outcome, "recorded",
                 (("总值", data.get("total")), ("难度", difficulty)),
                 notice=data.get("pending_notice"))


def legacy_player_card(card):
    if not isinstance(card, dict):
        return None
    if not isinstance(card.get("data"), dict):
        return {key: card[key] for key in ("action", "headline", "summary", "result", "outcome",
                                           "total", "difficulty", "success", "result_text")
                if _scalar(card.get(key)) and (key != "difficulty" or card.get("difficulty_visible") is not False)}
    view = project_player_card(card)
    return {"headline": view["action"], "result": view["outcome"]}


def workspace_rolls(events):
    rolls = []
    for event in events:
        if event["type"] != "system_operation":
            continue
        payload = event["payload"]
        for view in (payload["roll_view"], payload["damage_view"]):
            if view:
                rolls.append({"id": event["id"], "created_at": event["created_at"],
                              "operation": payload["operation"], "card": payload["player_card"], "view": view})
    return rolls


def project_triangle_player_view(data):
    """Adapt an authorized Triangle Agency v22 Dice UI payload."""
    result = _object(data.get("result"))
    phase = {
        "DECLARED": "declared", "ROLLED": "rolled", "AWAITING_PLAYER_CHOICE": "awaiting_choice",
        "RESOLVED": "resolved", "PENDING": "pending",
    }[data["phase"]]
    dice = [
        {"label": f"骰位 {die['slot']}", "raw": die.get("raw_value"), "sides": 4,
         "final": die.get("current_value"), "removed": die["status"] == "REMOVED",
         "steps": [
             {"label": step.get("label") or step["kind"], "before": step["before"], "after": step["after"]}
             for step in die.get("modifications", [])
         ]}
        for die in data["dice"]
    ]
    changes = [
        {"label": change["resource_label"], "delta": change["delta"],
         "current": change.get("current_value") if change["current_value_status"] == "VERIFIED" else None,
         "current_pending": change["current_value_status"] == "PENDING"}
        for change in data.get("resource_changes", [])
    ]
    outcome = result.get("summary")
    if not outcome and isinstance(result.get("success"), bool):
        outcome = "成功" if result["success"] else "失败"
    view = _view(data.get("title"), outcome, phase, (("Chaos", result.get("chaos")),),
                 [("特殊结果", label) for key, label in (
                     ("natural_triscendence", "自然三重升华"), ("stability", "Stability")
                 ) if result.get(key)] + [("奖励", result.get("reward")), ("追加的 3", result.get("additional_threes"))],
                 dice, changes, data.get("display_notice"),
                 [choice["label"] for choice in data.get("player_choices", [])])
    return {**view, "view_id": data["view_id"], "revision": data["revision"]}


def _receipt(db_connect, session_id, operation_id, *, details=False):
    receipt_id = f"{session_id}:{operation_id}"
    with db_connect() as conn:
        row = conn.execute(
            "SELECT r.status,r.result_json,e.state_revision FROM gm_operation_receipts r "
            "LEFT JOIN gm_events e ON e.session_id=r.session_id AND e.idempotency_key=? "
            "WHERE r.session_id=? AND r.operation_id=? AND r.operation_type='quick_roll'",
            (f"daggerheart:{receipt_id}", session_id, receipt_id),
        ).fetchone()
    if not row:
        raise HTTPException(404, "查无该检定收据")
    if row["status"] != "completed":
        return {"operation_id": operation_id, "status": row["status"]}
    result = json.loads(row["result_json"])
    view = project_player_card(result.get("player_card"))
    receipt = {"operation_id": operation_id, "status": "completed", "committed_revision": row["state_revision"]}
    if view:
        receipt.update(action=view["action"], outcome=view["outcome"], phase=view["phase"], metrics=view["metrics"],
                       resource_changes=view["resource_changes"], notice=view["notice"])
        if details:
            receipt["view"] = view
    return receipt


def create_router(check_auth, db_connect, run_daggerheart_operation):
    router = APIRouter(prefix="/api/gm/sessions/{session_id}/rolls")

    @router.post("")
    def submit(session_id: str, body: RollRequest, authorization: str | None = Header(default=None)):
        check_auth(authorization)
        with db_connect() as conn:
            binding = conn.execute(
                "SELECT s.mode, r.system_id, r.ruleset_version FROM gm_sessions s "
                "LEFT JOIN gm_system_states r ON r.session_id=s.id WHERE s.id=?", (session_id,),
            ).fetchone()
        if not binding:
            raise HTTPException(404, "会话不存在")
        if (binding["mode"], binding["system_id"], binding["ruleset_version"]) != (
            "daggerheart_test", "daggerheart", "Chinese 1.3",
        ):
            raise HTTPException(409, "当前会话没有可执行的检定适配器")
        try:
            action = DaggerheartAction.model_validate(body.input)
        except ValidationError as exc:
            raise HTTPException(422, "请检查属性、修正、难度和难度可见性") from exc
        result = run_daggerheart_operation(session_id, {
            "operation_id": body.operation_id,
            "operation": "quick_roll",
            "expected_state_revision": body.expected_state_revision,
            "input": action.runtime_input(body.action),
        })
        receipt = _receipt(db_connect, session_id, body.operation_id)
        return {**receipt, "status": result["status"]}

    @router.get("/{operation_id}")
    def read(session_id: str, operation_id: OperationId, details: bool = False,
             authorization: str | None = Header(default=None)):
        check_auth(authorization)
        return _receipt(db_connect, session_id, operation_id, details=details)

    return router
