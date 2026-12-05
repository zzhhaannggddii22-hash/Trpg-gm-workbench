"""Confirmed player checks in the live campaign, dispatched by rule system."""

from copy import deepcopy
from dataclasses import dataclass
import json
from typing import Annotated, Literal

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from server import roll_workflow, session_cards


Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
EVENT = "campaign_check_confirmed"
ROLLED = "campaign_check_rolled"
REISSUE_TOOL = "identify_previous_check"


def bound_system_id(binding, state):
    system = binding.get("system_id")
    if isinstance(system, str) and system.strip():
        return system.strip().lower()
    resources = state.get("quick_resource_state") or {}
    if binding.get("campaign_id") and resources.get("campaign_id") == binding["campaign_id"]:
        return resources.get("schema", "").partition(".")[0].lower()
    return ""


class CheckOptions(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    decision_id: int = Field(gt=0)
    state_revision: int = Field(ge=0)
    stage: Literal["roll", "settle"] | None = None
    input: dict = Field(default_factory=dict)
    note: str = Field(default="", max_length=500)


class DaggerheartAbility(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    name: Label
    resource: Literal["hope", "stress"]
    cost: int = Field(ge=1, le=12)
    modifier: int = Field(ge=-20, le=20)


class DaggerheartReroll(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    name: Label
    trigger: Literal["any", "failure", "experience_failure", "success"]
    scope: Literal["all", "duality", "one"]
    targets: list[Literal["hope", "fear", "advantage"]] = Field(default_factory=list, max_length=3)
    resource: Literal["hope", "stress"] | None = None
    cost: int = Field(default=0, ge=0, le=12)


class DaggerheartRequest(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    trait: Label
    difficulty: int = Field(ge=0, le=999)
    show_difficulty: bool = True
    actor_id: Label | None = None
    flow: Literal["action", "reaction", "spellcast", "attack"] = "action"
    situation: Literal["normal", "advantage", "disadvantage"] = "normal"
    confirmed_modifier: int = Field(default=0, ge=-20, le=20)
    abilities: list[DaggerheartAbility] = Field(default_factory=list, max_length=6)
    experience_relevance: dict[Label, Literal["applicable", "inapplicable"]] = Field(default_factory=dict, max_length=24)
    reroll_abilities: list[DaggerheartReroll] = Field(default_factory=list, max_length=6)


class DaggerheartChoices(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    experiences: list[Label] = Field(default_factory=list, max_length=6)
    abilities: list[Label] = Field(default_factory=list, max_length=6)
    modifier: int = Field(default=0, ge=-20, le=20)


class ReissuedCheck(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    action: Label
    trait: Label
    actor_id: Label


@dataclass
class DaggerheartCheck:
    request: DaggerheartRequest
    actor_id: str
    actor: dict
    modifier: int
    experiences: dict
    abilities: dict
    rerolls: dict[str, DaggerheartReroll]

    @staticmethod
    def player_sheets(resources, sheets):
        players = {}
        for actor_id, actor in resources.get("characters", {}).items():
            sheet = sheets.get(actor.get("runtime_character_id", actor_id), {})
            if actor.get("role") != "player" and (actor.get("role") or not sheet.get("campaign_player")):
                continue
            if (sheet.get("sheet_id") and sheet["sheet_id"] == actor.get("source_sheet_id")
                    and sheet.get("sheet_revision") == actor.get("source_revision")):
                players[actor_id] = sheet["static_sheet"]
        return players

    @classmethod
    def bound_traits(cls, resources, sheets):
        players = {actor_id: [name for name, value in sheet.get("traits", {}).items() if type(value) is int]
                   for actor_id, sheet in cls.player_sheets(resources, sheets).items()}
        return {actor: traits for actor, traits in players.items() if traits}

    @classmethod
    def prepare(cls, parameters, resources, sheets):
        try:
            request = DaggerheartRequest.model_validate(parameters)
        except ValidationError as exc:
            raise ValueError("GM 的检定参数不完整，请确认属性、难度和检定类型。") from exc
        players = cls.player_sheets(resources, sheets)
        actor_id = request.actor_id or (next(iter(players)) if len(players) == 1 else None)
        if actor_id not in players:
            raise ValueError("请 GM 指定本次检定的玩家角色。")
        actor = resources["characters"][actor_id]
        if actor.get("death_status", "alive") != "alive":
            raise ValueError("角色目前无法进行该检定。")
        static = players[actor_id]
        modifier = static.get("traits", {}).get(request.trait)
        if type(modifier) is not int:
            raise ValueError("角色卡里找不到本次检定的属性数值。")
        experiences = {row["name"]: row["value"] for row in static.get("experiences", [])
                       if isinstance(row.get("name"), str) and type(row.get("value")) is int}
        features = [*static.get("class_features", []), *static.get("ancestry_features", []),
                    *static.get("subclass_features", []), *static.get("domain_cards", []),
                    static.get("hope_feature") or {}, static.get("community_feature") or {}]
        names = {row.get("name") for row in features if row.get("unlocked") is not False}
        if (len({ability.name for ability in request.abilities}) != len(request.abilities)
                or any(ability.name not in names for ability in request.abilities)):
            raise ValueError("GM 提供了重复、未解锁或角色卡上没有的能力。")
        rerolls = {item.name: item for item in request.reroll_abilities}
        if (len(rerolls) != len(request.reroll_abilities)
                or any(item.name not in names or bool(item.cost) != bool(item.resource)
                       or (item.targets and item.scope != "one") for item in rerolls.values())):
            raise ValueError("GM 提供的重投能力未解锁、重复或费用不完整。")
        for feature in static.get("ancestry_features", []):
            if feature.get("unlocked") is False:
                continue
            if feature.get("english_name") == "Adaptability" or feature.get("name") == "随机应变":
                name = feature["name"]
                rerolls[name] = DaggerheartReroll(name=name, trigger="experience_failure", scope="all", resource="stress", cost=1)
        return cls(request, actor_id, actor, modifier, experiences, {item.name: item for item in request.abilities}, rerolls)

    def player_options(self):
        request = self.request
        return {
            "system_id": "daggerheart",
            "character": self.actor["display_name"], "trait": request.trait, "modifier": self.modifier,
            "difficulty": request.difficulty if request.show_difficulty else None,
            "confirmed_modifier": request.confirmed_modifier,
            "resources": {"hope": self.actor["hope"], "stress": self.actor["stress"],
                          "stress_max": self.actor["stress_max"]},
            "experiences": [{"name": name, "value": value, "relevance": request.experience_relevance.get(name)}
                            for name, value in self.experiences.items()],
            "abilities": [item.model_dump() for item in self.abilities.values()],
        }

    def resolve(self, resources, raw_choices, note, name, roll_id, load_runtime, *, dice=None, reroll=None):
        try:
            choices = DaggerheartChoices.model_validate(raw_choices)
        except ValidationError as exc:
            raise ValueError("请检查经历、能力和额外修正。") from exc
        for selected, available in ((choices.experiences, self.experiences), (choices.abilities, self.abilities)):
            if len(set(selected)) != len(selected) or not set(selected) <= available.keys():
                raise ValueError("所选经历或能力重复，或本次检定不可用。")
        confirmed_modifier = self.request.confirmed_modifier
        if dice is not None and choices.modifier and not confirmed_modifier:
            # Older saved rolls retain the modifier already shown to the player.
            confirmed_modifier = choices.modifier
        if choices.modifier and choices.modifier != confirmed_modifier:
            raise ValueError("请先让 GM 确认额外修正，再掷骰。")
        if any(self.request.experience_relevance.get(item) == "inapplicable" for item in choices.experiences):
            raise ValueError("所选经历不适用于这次行动。")
        abilities = [self.abilities[item] for item in choices.abilities]
        hope_cost = sum(item.cost for item in abilities if item.resource == "hope")
        stress_cost = sum(item.cost for item in abilities if item.resource == "stress")
        if reroll and reroll.resource == "hope":
            hope_cost += reroll.cost
        if reroll and reroll.resource == "stress":
            stress_cost += reroll.cost
        if self.actor["hope"] < hope_cost + len(choices.experiences):
            raise ValueError("希望不足，无法使用所选经历或能力。")
        if self.actor["stress"] + stress_cost > self.actor["stress_max"]:
            raise ValueError("压力槽不足，无法使用所选能力。")

        actor = {key: self.actor[key] for key in ("hope", "hope_max", "stress", "stress_max")}
        actor["hope"] -= hope_cost
        actor["stress"] += stress_cost
        actor["vulnerable"] = actor["stress"] == actor["stress_max"]
        runtime = load_runtime()._load_runtime({"characters": {self.actor_id: actor}, "gm": {"fear": resources["gm"]["fear"]}})
        modifiers = [{"source": item.name, "value": item.modifier} for item in abilities if item.modifier]
        if confirmed_modifier:
            modifiers.append({"source": "已确认的额外修正", "value": confirmed_modifier})
        request = self.request
        situational = ["GM 已裁定"] if request.situation != "normal" else []
        runtime.prepare(
            roll_id=roll_id, flow=request.flow, actor_id=self.actor_id, description=name,
            trait_name=request.trait, trait_value=self.modifier, difficulty=request.difficulty,
            difficulty_visible=request.show_difficulty, modifiers=modifiers,
            experiences=[{"name": item, "value": self.experiences[item]} for item in choices.experiences],
            advantage_sources=situational if request.situation == "advantage" else [],
            disadvantage_sources=situational if request.situation == "disadvantage" else [],
        )
        result = runtime.roll(roll_id, dice=dice)
        runtime.commit(roll_id)
        updated = deepcopy(resources)
        current = runtime.characters[self.actor_id]
        updated["characters"][self.actor_id].update(hope=current.hope, stress=current.stress, vulnerable=current.vulnerable)
        updated["gm"]["fear"] = runtime.gm.fear
        card = runtime.render_payload(roll_id, viewer="player")
        evidence = {
            "actor": self.actor["display_name"], "name": name, "flow": request.flow, "trait": request.trait,
            "base_modifier": self.modifier, "difficulty": request.difficulty,
            "result": card["data"]["result"], "total": result["total"], "dice": card["data"]["dice"],
            "experiences": choices.experiences, "abilities": choices.abilities, "modifier": confirmed_modifier, "note": note,
        }
        if reroll:
            evidence["reroll"] = reroll.name
            card["data"]["choices"]["reroll"] = self.reroll_label(reroll)
        return updated, card, evidence

    @staticmethod
    def reroll_label(ability):
        cost = {"hope": f"花费 {ability.cost} 希望", "stress": f"标记 {ability.cost} 压力"}.get(ability.resource)
        return ability.name + (f" · {cost}" if cost else "")

    def reroll_options(self, choices, card):
        failed = card["data"]["result"] in ("希望失败", "恐惧失败", "反应失败")
        hope = len(choices.get("experiences", [])) + sum(
            self.abilities[name].cost for name in choices.get("abilities", []) if self.abilities[name].resource == "hope")
        stress = sum(self.abilities[name].cost for name in choices.get("abilities", [])
                     if self.abilities[name].resource == "stress")
        affordable = {"hope": self.actor["hope"] - hope,
                      "stress": self.actor["stress_max"] - self.actor["stress"] - stress, None: 0}
        triggers = {"any": True, "success": not failed, "failure": failed,
                    "experience_failure": failed and bool(choices.get("experiences"))}
        targets = {"hope": "希望骰", "fear": "恐惧骰"}
        if card["data"]["dice"].get("situational_die") is not None:
            targets["advantage"] = "情境骰"
        options = []
        for ability in self.rerolls.values():
            if not triggers[ability.trigger] or affordable[ability.resource] < ability.cost:
                continue
            available = {key: label for key, label in targets.items() if not ability.targets or key in ability.targets}
            if ability.scope == "one" and not available:
                continue
            options.append({"name": ability.name, "label": self.reroll_label(ability),
                            "targets": available if ability.scope == "one" else {}})
        return options


def _check_event(conn, session_id, decision_id, event=EVENT):
    row = conn.execute(
        "SELECT payload_json FROM gm_events WHERE session_id=? AND event_type=? "
        "AND json_extract(payload_json,'$.decision_id')=?", (session_id, event, decision_id),
    ).fetchone()
    return json.loads(row["payload_json"]) if row else None


def _prepare(decision, session, binding, load_sheets, load_adapter):
    if session["mode"] != "campaign" or binding.get("status") != "active":
        return None
    pending = json.loads(decision["payload_json"]).get("pending") or {}
    request = pending.get("roll_request") or {}
    if pending.get("wait") != "roll" or request.get("system_input") is None:
        return None
    state = json.loads(session["state_json"])
    resources = state.get("quick_resource_state") or {}
    system_id = binding.get("system_id") or resources.get("schema", "").split(".", 1)[0]
    adapter = load_adapter(binding, state) if system_id != "daggerheart" else DaggerheartCheck
    if adapter is None:
        return None
    if not resources.get("active") or not resources.get("characters"):
        raise ValueError("当前战役的角色资源尚未准备好。")
    if adapter is DaggerheartCheck:
        prepared = adapter.prepare(request["system_input"], resources, load_sheets(binding["campaign_id"]))
    else:
        prepared = adapter.prepare(request["system_input"], resources, state.get("campaign_play") or {})
    return request, resources, prepared


def project(conn, session, binding, decision, load_sheets, load_adapter):
    if not decision:
        return None
    confirmed = _check_event(conn, session["id"], decision["id"])
    if confirmed:
        return {"message_id": confirmed["message_id"]}
    try:
        prepared = _prepare(decision, session, binding, load_sheets, load_adapter)
        if prepared:
            adapter = prepared[2]
            options = adapter.player_options()
            if hasattr(adapter, "cast"):
                rolled = _check_event(conn, session["id"], decision["id"], ROLLED)
                if rolled:
                    options.update(adapter.settlement_options(rolled["roll"]))
                else:
                    options["stage"] = "roll"
            elif isinstance(adapter, DaggerheartCheck):
                rolled = _check_event(conn, session["id"], decision["id"], ROLLED)
                if rolled:
                    options.update(stage="settle", preview=roll_workflow.project_player_card(rolled["card"]),
                                   rerolls=adapter.reroll_options(rolled["cast_input"], rolled["card"]))
            return {"decision_id": decision["id"], "state_revision": session["state_revision"],
                    **options}
    except (OSError, ValueError, KeyError, TypeError, HTTPException) as exc:
        return {"warning": str(exc) if isinstance(exc, ValueError) and not isinstance(exc, json.JSONDecodeError)
                else "角色卡或资源数据暂时无法读取。"}
    return None


def continuation(conn, session_id, message_id):
    row = conn.execute(
        "SELECT payload_json FROM gm_events WHERE session_id=? AND event_type=? "
        "AND json_extract(payload_json,'$.message_id')=?", (session_id, EVENT, message_id),
    ).fetchone()
    return json.loads(row["payload_json"]) if row else None


def awaiting_settlement(conn, session_id, decision):
    return (decision and _check_event(conn, session_id, decision["id"], ROLLED)
            and not _check_event(conn, session_id, decision["id"]))


def create_router(check_auth, db_connect, latest_decision, load_sheets, load_adapter, load_runtime, now):
    router = APIRouter()

    @router.post("/api/conversations/{conversation_id}/checks/confirm")
    def confirm(conversation_id: str, body: CheckOptions, authorization: str | None = Header(default=None)):
        check_auth(authorization)
        with db_connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            session = conn.execute("SELECT * FROM gm_sessions WHERE conversation_id=?", (conversation_id,)).fetchone()
            if not session or session["mode"] != "campaign":
                raise HTTPException(409, "请在提出该检定的战役会话内确认。")
            replay = _check_event(conn, session["id"], body.decision_id)
            if replay:
                return {"message_id": replay["message_id"]}
            decision = latest_decision(conn, session["id"])
            if not decision or decision["id"] != body.decision_id or session["state_revision"] != body.state_revision:
                raise HTTPException(409, "待检定行动或资源已变化，请刷新后重新确认。")
            if conn.execute("SELECT 1 FROM gm_turns WHERE session_id=? AND status='processing'", (session["id"],)).fetchone():
                raise HTTPException(409, "GM 正在处理当前回合，请稍候。")
            try:
                binding = json.loads(session["binding_json"])
                prepared = _prepare(decision, session, binding, load_sheets, load_adapter)
                if not prepared:
                    raise HTTPException(409, "当前检定未配置自动投掷。")
                request, before, adapter = prepared
                if hasattr(adapter, "cast"):
                    rolled = _check_event(conn, session["id"], decision["id"], ROLLED)
                    cast_with_options = getattr(adapter, "cast_with_options", None)
                    if body.stage == "roll" and not body.note and (cast_with_options or not body.input):
                        if not rolled:
                            roll = cast_with_options(body.input) if cast_with_options else adapter.cast()
                            payload = {"decision_id": decision["id"], "roll": roll, "cast_input": body.input}
                            conn.execute(
                                "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,"
                                "state_revision,idempotency_key,created_at) VALUES(?,?,?,?,?,?,?,?)",
                                (session["id"], ROLLED, "player", "campaign_check", json.dumps(payload),
                                 body.state_revision, f"campaign-check-roll:{decision['id']}", now()),
                            )
                        elif rolled.get("cast_input", {}) != body.input:
                            raise HTTPException(409, "骰面已保存，请沿用投掷时确认的选择。")
                        return {"stage": "settle"}
                    if body.stage != "settle" or not rolled:
                        raise HTTPException(409, "请从已保存的骰面继续当前检定。")
                    after, card, evidence, changes = adapter.settle(
                        before, rolled["roll"], body.input, request["name"], str(decision["id"]), body.state_revision + 1,
                    )
                    evidence["note"] = body.note.strip()
                else:
                    rolled = _check_event(conn, session["id"], decision["id"], ROLLED)
                    if rolled:
                        if rolled.get("state_revision") != body.state_revision:
                            raise HTTPException(409, "投骰后资源已变化，请核对本场状态。")
                        if body.stage != "settle" or "reroll" not in body.input or body.input.keys() - {"reroll", "target"}:
                            raise HTTPException(409, "骰面已保存，请选择重投或确认结算。")
                        faces = rolled["card"]["data"]["dice"]
                        dice = {"hope": faces["hope"], "fear": faces["fear"], "advantage": faces.get("situational_die")}
                        choice = body.input["reroll"]
                        # Support clients that opened the previous Adaptability-only panel.
                        if choice is True:
                            choice = "随机应变"
                        reroll = None
                        target = body.input.get("target")
                        if choice is not None and choice is not False:
                            allowed = {option["name"]: option for option in adapter.reroll_options(rolled["cast_input"], rolled["card"])}
                            if not isinstance(choice, str) or choice not in allowed:
                                raise ValueError("此重投能力目前不可用。")
                            reroll = adapter.rerolls[choice]
                            if reroll.scope == "one":
                                if not isinstance(target, str) or target not in allowed[choice]["targets"]:
                                    raise ValueError("请选择此能力允许重投的骰子。")
                                dice.pop(target)
                            else:
                                if target is not None:
                                    raise ValueError("此能力按指定范围重投。")
                                dice = {} if reroll.scope == "all" else {"advantage": dice["advantage"]}
                        elif target is not None:
                            raise ValueError("请选择重投能力。")
                        after, card, evidence = adapter.resolve(before, rolled["cast_input"], rolled["note"],
                                                                request["name"], str(decision["id"]), load_runtime,
                                                                dice=dice, reroll=reroll)
                        if reroll:
                            evidence["previous_dice"] = faces
                    else:
                        if body.stage is not None:
                            raise HTTPException(409, "请先掷骰。")
                        after, card, evidence = adapter.resolve(before, body.input, body.note.strip(), request["name"],
                                                                str(decision["id"]), load_runtime)
                        if isinstance(adapter, DaggerheartCheck) and adapter.reroll_options(body.input, card):
                            payload = {"decision_id": decision["id"], "card": card, "cast_input": body.input,
                                       "note": body.note.strip(), "state_revision": body.state_revision}
                            conn.execute(
                                "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,"
                                "state_revision,idempotency_key,created_at) VALUES(?,?,?,?,?,?,?,?)",
                                (session["id"], ROLLED, "player", "campaign_check", json.dumps(payload),
                                 body.state_revision, f"campaign-check-roll:{decision['id']}", now()),
                            )
                            return {"stage": "settle"}
                    changes = session_cards.resource_changes(
                        before, after, character_fields=getattr(adapter, "RESOURCE_FIELDS", None),
                    )
            except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
                raise HTTPException(503, "角色卡或资源数据暂时无法读取。") from exc
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            stamp = now()
            revision = body.state_revision + 1
            message = f"确认「{request['name']}」检定。"
            if evidence["note"]:
                message += "\n备注：" + evidence["note"]
            message_id = conn.execute("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
                                      (conversation_id, "user", message, stamp)).lastrowid
            evidence["resource_changes"] = changes
            state = json.loads(session["state_json"])
            state["quick_resource_state"] = after
            conn.execute("UPDATE gm_sessions SET state_json=?,state_revision=?,updated_at=? WHERE id=?",
                         (json.dumps(state, ensure_ascii=False), revision, stamp, session["id"]))
            conn.execute("UPDATE conversations SET updated_at=? WHERE id=?", (stamp, conversation_id))
            events = [(EVENT, f"campaign-check:{decision['id']}",
                       {"decision_id": decision["id"], "message_id": message_id, "result": evidence}),
                      ("system_operation", f"campaign-check-card:{decision['id']}",
                       {"operation": request["name"], "player_card": card, "message_id": message_id,
                        **session_cards.resource_event(message_id, changes)})]
            conn.executemany(
                "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                [(session["id"], event, "player", "campaign_check", json.dumps(payload, ensure_ascii=False),
                  revision, key, stamp) for event, key, payload in events],
            )
        return {"message_id": message_id}

    return router
