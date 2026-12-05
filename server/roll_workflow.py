"""Local GM check entry and the player-facing projection of committed roll events."""

import json
import re
from secrets import randbelow
from typing import Annotated, Literal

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
    show_difficulty: bool = True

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


def _project_direct_check(data, system):
    outcome = data.get("result")
    details = _items(data.get("details"))
    values = dict(details)
    metrics = list(_items(data.get("metrics")))
    dice = [dict(die) for die in _items(data.get("dice"))]
    comparison = None
    qualifier = None
    tone = None
    if system == "mothership" and dice:
        limits = dict(metrics)
        panic = "压力" in limits
        for die in dice:
            die.setdefault("sides", 20 if panic else 100)
        adopted = next((die["raw"] for die in dice if die.get("used")), None)
        if adopted is not None:
            if panic:
                comparison = {"label": "惊恐骰", "value": adopted, "rule": ">",
                              "target_label": "压力", "target": limits["压力"]}
            elif "目标" in limits:
                comparison = {"label": "采用点数", "value": adopted, "rule": "<",
                              "target_label": "目标值", "target": limits["目标"]}
        tone = {"关键成功": "critical", "成功": "success", "失败": "failure",
                "关键失败": "failure", "通过惊恐检定": "success", "触发惊恐效果": "failure"}.get(outcome)
        notes = []
        if adopted == "00":
            notes.append("00 自动成功")
        elif isinstance(adopted, str) and adopted.isdigit() and int(adopted) >= 90:
            notes.append("90–99 自动失败")
        if outcome == "关键失败":
            notes.append("待掷惊恐")
        qualifier = " · ".join(notes) or None
    elif system == "cairn" and dice:
        threshold = values.get("重伤豁免目标（新 STR）", values.get("当前属性"))
        if threshold is not None:
            face = dice[-1]["raw"]
            comparison = {"label": "重伤骰" if len(dice) > 1 else "骰面", "value": face, "rule": "≤",
                          "target_label": "新 STR" if len(dice) > 1 else "目标值", "target": threshold}
            qualifier = {1: "自然 1 自动成功", 20: "自然 20 自动失败"}.get(face)
        tone = {"豁免成功": "success", "豁免失败": "failure", "通过重伤豁免": "success",
                "重伤豁免失败": "failure", "STR 归零，角色死亡": "failure",
                "护甲吸收全部伤害": "success", "触发伤疤": "warning"}.get(outcome)
        if outcome == "重伤豁免失败":
            qualifier = " · ".join(filter(None, (qualifier, "一小时内须获救助")))
    view = _view(data.get("title"), outcome, "resolved", metrics, details, dice)
    view["system_id"] = system
    if comparison:
        view["roll_comparison"] = comparison
    if tone:
        view["verdict"] = {"tone": tone, "label": outcome, "qualifier": qualifier}
    if system == "cairn" and "减伤后" in values:
        damage_die = next((die for die in dice if die.get("used")), dice[0])
        stages = [("伤害骰", damage_die["raw"]), ("护甲", values["护甲"]), ("有效伤害", values["减伤后"])]
        if "当前 HP" in values:
            stages.append(("当前 HP", values["当前 HP"]))
        if "重伤豁免目标（新 STR）" in values:
            stages.append(("当前 STR", values["重伤豁免目标（新 STR）"]))
        elif outcome == "STR 归零，角色死亡":
            stages.append(("当前 STR", 0))
        if "伤疤查表" in values:
            stages.append(("伤疤查表", values["伤疤查表"]))
        view["damage_steps"] = _fields(stages)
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
    details = [("公式", selection.get("formula")), ("属性", trait.get("name")), ("属性修正", trait.get("value")),
               ("重投", selection.get("reroll"))]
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
    view["system_id"] = "daggerheart"
    if damage:
        view["kind"] = "damage"
        if phase == "resolved":
            armor = delta.get("armor_slots")
            if type(armor) is int:
                view["selected"] = f"标记 {armor} 护甲格后承受伤害" if armor else "直接承受伤害"
            if delta.get("hp") == 0:
                view["selected"] = (view.get("selected", "伤害已应用") + " · 未标记生命")
        if comparison := _object(data.get("threshold_comparison")):
            view["threshold_comparison"] = comparison
            severity = {0: "无伤害", 1: "轻度伤害", 2: "重度伤害", 3: "严重伤害"}
            level = comparison["initial_severity"]
            qualifier = f"标记 {comparison['hp']} 生命" if phase == "resolved" else None
            view["verdict"] = {"tone": "failure" if level else "neutral",
                               "label": severity[level], "qualifier": qualifier}
    elif isinstance(selection.get("reroll"), str) and selection["reroll"]:
        view["selected"] = "重投 · " + selection["reroll"]
    return _with_daggerheart_verdict(view)


def _daggerheart_attack_view(data):
    choices = _object(data.get("choices"))
    dice = _object(data.get("dice"))
    faces = _items(dice.get("d20"))
    selected = dice.get("selected_d20")
    used = faces.index(selected) if selected in faces else -1
    view = _view(data.get("headline"), data.get("result"),
                 "resolved" if dice else "declared",
                 (("攻击总值", choices.get("total")), ("目标闪避", choices.get("target_evasion"))),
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
    if card.get("component") == "FreeRollCard":
        faces = _items(data.get("faces"))
        return _view(data.get("headline"), "自由投掷", "resolved", (("总值", data.get("total")),),
                     dice=[{"label": f"骰位 {i}", "raw": face, "sides": data.get("sides")}
                           for i, face in enumerate(faces, 1)])
    if card.get("component") == "TriangleAgencyDiceCard":
        return project_triangle_player_view(data)
    if card.get("component") == "MothershipCheckCard":
        return _project_direct_check(data, "mothership")
    if card.get("component") == "CairnCheckCard":
        return _project_direct_check(data, "cairn")
    if card.get("component") == "BladesCheckCard":
        view = _view(data.get("title"), data.get("result"), "resolved",
                     details=((item["label"], item["value"]) for item in data["details"]),
                     dice=data["dice"])
        view["system_id"] = "blades_in_the_dark"
        outcome = view["outcome"]
        label, tone = {
            "大成功": ("大成功", "critical"), "成功": ("成功", "success"),
            "成功但有后果": ("部分成功", "success"),
            "玩家选择退让或承受轻微后果后行动": ("部分成功", "success"),
            "1–3 · GM 裁定后果": ("失败", "failure"),
            "威胁已避免": ("威胁已避免", "success"),
            "有待处理的威胁后果": ("威胁后果待处理", "neutral"),
        }.get(outcome, (outcome, "neutral"))
        if label:
            qualifier = "多枚 6 · 效果提升" if tone == "critical" else (
                outcome if label != outcome and tone != "neutral" else None
            )
            view["verdict"] = {"label": label, "tone": tone,
                               "qualifier": qualifier}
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
                view = _with_history_verdict(view, payload["player_card"])
                rolls.append({"id": event["id"], "created_at": event["created_at"],
                              "operation": payload["operation"], "card": payload["player_card"], "view": view})
    return rolls


def _with_history_verdict(view, card):
    if view.get("verdict") or view.get("phase") not in {"resolved", "recorded"}:
        return view
    outcome = view.get("outcome")
    tone = {"成功": "success", "失败": "failure", "大成功": "critical", "暴击成功": "critical",
            "部分成功": "warning", "成功但有后果": "warning", "关键失败": "failure",
            "命中": "success", "未命中": "failure"}.get(outcome)
    if tone:
        return {**view, "verdict": {"label": outcome, "tone": tone}}
    success = _object(card).get("success")
    if view.get("phase") == "recorded" and type(success) is bool:
        return {**view, "verdict": {"label": "成功" if success else "失败",
                                    "tone": "success" if success else "failure",
                                    "qualifier": outcome if isinstance(outcome, str) else None}}
    return view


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
    for die in dice:
        die["tone"] = "three" if (die["raw"] if die["removed"] else die["final"]) == 3 else "miss"
    if phase == "resolved" and isinstance(result.get("success"), bool):
        if result.get("natural_triscendence") and sum(die["raw"] == 3 for die in dice) == 3:
            view["verdict"] = {"tone": "critical", "label": "三重升华"}
        elif result["success"]:
            view["verdict"] = {"tone": "success", "label": "成功"}
            if result.get("stability"):
                view["verdict"]["qualifier"] = "稳定 · 0 混沌"
        else:
            view["verdict"] = {"tone": "failure", "label": "失败"}
    return {**view, "view_id": data["view_id"], "revision": data["revision"],
            "system_id": "triangle_agency"}


def compatible_daggerheart_checkpoint(module, revision):
    # The assist correction leaves the persisted Runtime format unchanged.
    return revision == module._workbench_source_revision or revision in {
        "6bee6b4e6bf8d0c5ae7cbde1e009ba0ca22d9eb48243483a22093625aa4fb816",
        "4883d7889c6af655bf67be55e4afe12b21479d34a484cbc58a0cc26a601a02e8",
        "7b967597ade32ec712705b90c8d784b9d357a1816885e0933b059366a5faaa98",
        "da9d1a9c85b88a517ca45cd474fe34150c9723de45917135dd6b2f7ef2c50d19",
    }


def add_daggerheart_damage_comparison(result, module, operation, inputs):
    """Add comparison for player targets using the exact operation checkpoint."""
    card = result.get("damage_card") or result.get("player_card") or {}
    data = _object(card.get("data"))
    if card.get("component") != "DaggerheartDamageCard" or data.get("kind") != "damage_result":
        return
    snapshot = result["runtime_snapshot"]
    damage_id = (result.get("resolution") or {}).get("damage_id") or inputs.get("damage_id")
    damage = snapshot["damage_results"].get(damage_id, {})
    target_id = inputs.get("target_id") if operation == "apply_damage" else damage.get("target_id")
    checkpoint = result["state"]
    target = checkpoint.get("damage_targets", {}).get(target_id)
    if not target or target.get("kind") != "pc":
        return
    application = damage.get("applications", {}).get(target_id)
    if application is None:
        preview = module._load_runtime({**checkpoint, "runtime_snapshot": snapshot})
        try:
            application = preview.apply_damage(damage_id, target_id)
        except ValueError:
            # A pending roll may have a target that can no longer take damage.
            return
    data["threshold_comparison"] = {
        "major": target["major_threshold"], "severe": target["severe_threshold"],
        "effective": application["damage_after_resistance"],
        "initial_severity": application["initial_severity"], "final_severity": application["final_severity"],
        "hp": application["hp_delta"], "armor": application["armor_slots_marked_now"],
    }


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


class FreeRoll(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    operation_id: OperationId
    expression: str = Field(max_length=32)
    purpose: str = Field(default="", max_length=200)


class PracticeRoll(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    system: Literal["mothership", "cairn"]
    mechanic: Literal["stat", "save", "panic", "damage"]
    edge: Literal["normal", "advantage", "disadvantage"] = "normal"


def create_practice_router(check_auth, load_adapter):
    router = APIRouter()

    @router.post("/api/gm/roll-practice")
    def roll_practice(body: PracticeRoll, authorization: str | None = Header(default=None)):
        check_auth(authorization)
        parameters = {"mechanic": body.mechanic}
        if body.system == "mothership" and body.mechanic in ("stat", "save", "panic"):
            directory = "Mothership"
            request_fields = {"stat": {"trait": "intellect"}, "save": {"trait": "fear"}, "panic": {}}
            parameters.update(request_fields[body.mechanic], edge=body.edge)
            names = {"stat": "智力检定", "save": "恐惧豁免", "panic": "惊恐检定"}
            actor = {"display_name": "练习船员", "stress": 8, "attributes": {"intellect": 38},
                     "saves": {"fear": 35}, "skills": {}}
        elif body.system == "cairn" and body.mechanic in ("save", "damage") and body.edge == "normal":
            directory = "Cairn"
            request_fields = {"save": {"trait": "dex"}, "damage": {"sides": 8}}
            parameters.update(request_fields[body.mechanic], actor_id="practice")
            names = {"save": "敏捷豁免", "damage": "受到伤害"}
            actor = {"display_name": "练习旅人", "role": "player", "str": 12, "dex": 11, "wil": 10,
                     "hp": 4, "max_hp": 4, "armor": 1, "slots": 4}
        else:
            raise HTTPException(422, "该规则系统不支持此试投。")
        try:
            module, _ = load_adapter(body.system, f"Systems/{directory}/Runtime/preflight_adapter.py")
            resources = {"schema": module.SCHEMA, "ruleset_version": module.VERSION,
                         "characters": {"practice": actor}, "test_only": True}
            if body.system == "mothership":
                resources["module_id"] = module.MODULE
            check = module.CAMPAIGN_CHECK.prepare(parameters, resources, {})
            result = check.resolve(resources, {}, "", names[body.mechanic], "practice", None)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except OSError as exc:
            raise HTTPException(503, "试投所需的规则适配器暂时无法读取。") from exc
        return project_player_card(result[1])

    return router


def create_free_router(check_auth, db_connect, ensure_session, now):
    router = APIRouter()

    @router.post("/api/conversations/{conversation_id}/free-roll")
    def free_roll(conversation_id: str, body: FreeRoll, authorization: str | None = Header(default=None)):
        check_auth(authorization)
        match = re.fullmatch(r"([0-9]{0,2})\s*[dD]\s*([0-9]{1,3})", body.expression.strip())
        if not match:
            raise HTTPException(422, "请填写骰式，例如 3d6。")
        count, sides = int(match[1] or 1), int(match[2])
        if not 1 <= count <= 30 or not 2 <= sides <= 100:
            raise HTTPException(422, "自由投掷支持 1–30 枚、每枚 2–100 面。")
        session = ensure_session(conversation_id)
        key = "free-roll:" + body.operation_id
        with db_connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            prior = conn.execute("SELECT payload_json FROM gm_events WHERE session_id=? AND idempotency_key=?",
                                 (session["id"], key)).fetchone()
            if prior:
                return {"message_id": json.loads(prior["payload_json"])["message_id"]}
            if conn.execute("SELECT 1 FROM gm_turns WHERE session_id=? AND status='processing'", (session["id"],)).fetchone():
                raise HTTPException(409, "请等当前 GM 回合处理完成。")
            faces = [randbelow(sides) + 1 for _ in range(count)]
            stamp = now()
            purpose = body.purpose.strip()
            message = f"自由投掷 {count}d{sides}" + (f" · {purpose}" if purpose else "")
            message_id = conn.execute("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
                                      (conversation_id, "user", message, stamp)).lastrowid
            card = {"component": "FreeRollCard", "data": {"headline": f"{count}d{sides}", "total": sum(faces),
                                                            "sides": sides, "faces": faces}}
            conn.execute(
                "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                "SELECT id,'system_operation','player','free_roll',?,state_revision,?,? FROM gm_sessions WHERE id=?",
                (json.dumps({"operation": "free_roll", "message_id": message_id, "player_card": card}, ensure_ascii=False),
                 key, stamp, session["id"]),
            )
            conn.execute("UPDATE conversations SET updated_at=? WHERE id=?", (stamp, conversation_id))
        return {"message_id": message_id}

    return router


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
