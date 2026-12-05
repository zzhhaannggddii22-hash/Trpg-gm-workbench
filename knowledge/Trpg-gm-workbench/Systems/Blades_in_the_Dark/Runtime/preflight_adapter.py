"""Version-bound Blades checks for core Action Rolls and Deep Cuts Threat Dice."""

from copy import deepcopy
import hashlib
import secrets
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from server.campaign_sources import mounted_source


SYSTEM_ID = "blades_in_the_dark"
VERSION = "中文核心规则书 V1.3（2017 Digital Release v8.2）"
SCHEMA = "blades_in_the_dark.quick_resources.v1"
RULES = "Systems/Blades_in_the_Dark/Rule_Reference/"
CORE = RULES + "CORE_RULES_RUNTIME.md"
THREAT = RULES + "DEEP_CUTS_V1_RUNTIME.md"
GM_PREFLIGHT_SOURCES = ({"path": CORE, "sections": ["## 运行摘编"], "purpose": "核心行动、资源和后果"},)

Action = Literal["Attune", "Command", "Consort", "Finesse", "Hunt", "Prowl",
                 "Skirmish", "Study", "Survey", "Sway", "Tinker", "Wreck"]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]
Position = Literal["controlled", "risky", "desperate"]
Effect = Literal["zero", "limited", "standard", "great", "extreme"]
POSITIONS = {"controlled": "受控", "risky": "冒险", "desperate": "绝境"}
EFFECTS = {"zero": "无", "limited": "有限", "standard": "标准", "great": "卓越", "extreme": "极强"}
GROUPS = {
    "Hunt": "Insight", "Study": "Insight", "Survey": "Insight", "Tinker": "Insight",
    "Finesse": "Prowess", "Prowl": "Prowess", "Skirmish": "Prowess", "Wreck": "Prowess",
    "Attune": "Resolve", "Command": "Resolve", "Consort": "Resolve", "Sway": "Resolve",
}


def _opening(campaign_root, manifest, checkpoint):
    expected = checkpoint["source_hashes"]
    canonical = {f"source/{name}" for name in manifest["canonical_campaign"]["files"]}
    if not expected or not set(expected) <= canonical:
        raise ValueError("工作台检查点必须引用已登记的权威资料。")
    for relative, digest in expected.items():
        raw = mounted_source(campaign_root, relative, manifest).read_bytes()
        # Git checkouts may use different newline conventions for these Markdown sources.
        if hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != digest:
            raise ValueError(f"{relative} 已更新，请先核对最新战役检查点。")
    state = Opening.model_validate(checkpoint["runtime_state"])
    if len([actor for actor in state.characters.values() if actor.role == "player"]) != 1:
        raise ValueError("当前工作台战役需要明确绑定一名玩家角色。")
    return {"schema": SCHEMA, "ruleset_version": VERSION, "opening_key": checkpoint["revision"],
            **state.model_dump()}


def validate_preflight(campaign_root, manifest, checkpoint, system_binding):
    if system_binding.get("edition") != VERSION or checkpoint["binding"]["ruleset_version"] != VERSION:
        return ["Blades in the Dark 须使用战役绑定的中文版 V1.3。"]
    if system_binding.get("campaign_id") != checkpoint["binding"]["campaign_id"]:
        return ["当前战役权威绑定与工作台检查点不一致。"]
    try:
        _opening(campaign_root, manifest, checkpoint)
    except (ValueError, KeyError, OSError) as exc:
        return [str(exc)]
    return []


def build_quick_resource_state(campaign_root, manifest, checkpoint, checkpoint_sha256, created_at):
    return _opening(campaign_root, manifest, checkpoint)


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Actor(StrictModel):
    display_name: Label
    role: Literal["player", "companion"]
    ratings: dict[Action, Annotated[int, Field(ge=0, le=4)]]
    stress: int = Field(ge=0, le=9)
    blades: int = Field(ge=0)
    xp: dict[Literal["Insight", "Prowess", "Resolve"], Annotated[int, Field(ge=0)]]


class Opening(StrictModel):
    mode: Literal["core_v13", "deep_cuts_v1"]
    characters: dict[str, Actor]


class Threat(StrictModel):
    name: Label
    full: Label
    reduced: Label | None = None
    severe: bool = False
    failure: bool = False


class Request(StrictModel):
    mechanic: Literal["action_roll", "threat_roll"]
    action: Action
    intended_effect: Label
    threats: list[Threat] = Field(default_factory=list, max_length=6)
    position: Position | None = None
    effect: Effect = "standard"


class CastOptions(StrictModel):
    spend_blade: bool = False


class Settlement(StrictModel):
    slots: list[Annotated[int, Field(ge=1, le=11)]] = Field(default_factory=list, max_length=6)
    blade: Literal["bank", "effect"] | None = None


def _die():
    return 1 + secrets.randbelow(6)


class BladesCheck:
    compatible_checkpoint_revisions = frozenset({
        "ec43ae0a6f3940f31b95ffb496b752d13b99211a6c41ac345e60bbf99847965e",
        "557daa32eee0297709711b7c23edb3d2e5bf1861831f1ada305cc40510e5228e",
    })
    GM_OFFER = (
        "自动掷骰须由玩家先声明做法并选定实际使用的 Action。仅在当前战役规则适用、效果和风险向玩家说清后登记 wait=roll。"
        "核心桌：system_input 包含 mechanic=action_roll、action（英文 Action）、intended_effect、position"
        "（controlled/risky/desperate）、effect（zero/limited/standard/great/extreme）。"
        "Deep Cuts 桌：mechanic=threat_roll、action、intended_effect、effect 和公开 threats；每项填 name、full，"
        "普通威胁还需 reduced，只有确有失败风险才设 failure=true，严峻威胁才设 severe=true。"
        "掷骰后保持已公开威胁和实际分配。落实行动效果前给玩家保留适用的逼迫自我或护甲选择。"
        "本入口处理标准骰池、额外威胁和刀锋；其他已约定的加骰、魔鬼交易代价、逼迫自我或特殊能力另按本桌规则处理。"
        "进入休整时按本桌规则对账并清除未用刀锋；余额未核实时沿手动裁定流程。"
    )

    def __init__(self, request, actor_id, actor, location):
        self.request = request
        self.actor_id = actor_id
        self.actor = actor
        self.location = location

    @classmethod
    def prepare(cls, parameters, resources, scene):
        try:
            request = Request.model_validate(parameters)
        except ValidationError as exc:
            raise ValueError("请核对行动评级名称、行动效果和已公开的风险。") from exc
        expected = {"core_v13": "action_roll", "deep_cuts_v1": "threat_roll"}.get(resources.get("mode"))
        if (resources.get("schema") != SCHEMA or resources.get("ruleset_version") != VERSION
                or request.mechanic != expected):
            raise ValueError("该掷骰方式与当前战役绑定的规则不符。")
        if request.mechanic == "threat_roll":
            if not request.threats or request.position is not None or any(
                not threat.severe and not threat.reduced for threat in request.threats
            ):
                raise ValueError("威胁骰需要先公开完整威胁及适用的减轻后果。")
        elif request.threats or request.position is None:
            raise ValueError("核心行动骰需要先定处境和效果。")
        players = [(key, actor) for key, actor in resources["characters"].items() if actor["role"] == "player"]
        if len(players) != 1 or not (location := scene.get("scene_id") or scene.get("location_name")):
            raise ValueError("请先核对本次行动的玩家角色和场景。")
        return cls(request, *players[0], location)

    def player_options(self):
        request = self.request
        rating = self.actor["ratings"].get(request.action, 0)
        return {"system_id": SYSTEM_ID, "mechanic": request.mechanic, "character": self.actor["display_name"],
                "action_name": request.action, "intended_effect": request.intended_effect,
                "effect": EFFECTS[request.effect], "position": POSITIONS.get(request.position),
                "pool": rating + max(0, len(request.threats) - 1), "rating": rating,
                "can_spend_blade": request.mechanic == "threat_roll" and self.actor["blades"] > 0,
                "threats": [threat.model_dump() for threat in request.threats]}

    def _basis(self):
        return {"request": self.request.model_dump(), "actor_id": self.actor_id,
                "actor": self.actor, "location": self.location}

    def cast(self):
        return self.cast_with_options({})

    def cast_with_options(self, raw):
        try:
            selected = CastOptions.model_validate(raw)
        except ValidationError as exc:
            raise ValueError("请核对掷骰前的刀锋选择。") from exc
        options = self.player_options()
        if selected.spend_blade and not options["can_spend_blade"]:
            raise ValueError("没有可用于本次威胁骰的刀锋。")
        pool = options["pool"] + int(selected.spend_blade)
        if not options["rating"] and not selected.spend_blade:
            faces = [_die() for _ in range(pool + 2)]
            lowest_slot = 1 if faces[0] <= faces[1] else 2
            slots = [lowest_slot, *range(3, len(faces) + 1)]
        else:
            faces = [_die() for _ in range(pool)]
            slots = list(range(1, pool + 1))
        return {"faces": faces, "slots": slots, "spent_blade": selected.spend_blade, "basis": self._basis(),
                "view_id": uuid4().hex}

    def settlement_options(self, roll):
        if roll["basis"] != self._basis():
            raise ValueError("投掷后的角色资源或场景改变，请先核对这次骰面。")
        return {"stage": "settle", "faces": roll["faces"], "usable_slots": roll["slots"],
                "earned_blade": bool(self.request.threats and sum(roll["faces"][slot - 1] == 6
                                                                for slot in roll["slots"]) >= 2)}

    def settle(self, resources, roll, raw_choices, name, _roll_id, revision):
        options = self.settlement_options(roll)
        try:
            choice = Settlement.model_validate(raw_choices)
        except ValidationError as exc:
            raise ValueError("请核对骰位分配与刀锋用途。") from exc
        request = self.request
        updated = deepcopy(resources)
        actor = updated["characters"][self.actor_id]
        faces, usable = roll["faces"], roll["slots"]
        changes, outcomes = [], []

        def record(label, before, after, tone):
            if before != after:
                changes.append({"owner": actor["display_name"], "label": label, "before": before, "after": after,
                                "delta": after - before, "tone": tone})

        effect = list(EFFECTS).index(request.effect)
        if request.threats:
            selected = choice.slots or sorted(usable, key=lambda slot: -faces[slot - 1])[:len(request.threats)]
            if len(selected) != len(request.threats) or len(set(selected)) != len(selected) or not set(selected) <= set(usable):
                raise ValueError("必须给每项威胁分配一枚不同的可用骰。")
            if options["earned_blade"] != bool(choice.blade):
                raise ValueError("掷出刀锋后请选择保留或立即提升效果。")
            left = actor["blades"]
            if roll["spent_blade"]:
                actor["blades"] -= 1
                record("刀锋", left, actor["blades"], "cost")
            if choice.blade == "bank":
                left = actor["blades"]
                actor["blades"] += 1
                record("刀锋", left, actor["blades"], "gain")
            if any(threat.severe for threat in request.threats):
                group = GROUPS[request.action]
                before = actor["xp"].get(group, 0)
                actor["xp"][group] = before + 1
                record(f"{group} XP", before, before + 1, "gain")
            if choice.blade == "effect":
                effect = min(effect + 1, len(EFFECTS) - 1)
            failed = False
            for threat, slot in zip(request.threats, selected):
                face = faces[slot - 1]
                status = "避免" if face == 6 else "减轻" if not threat.severe and face >= 4 else "承受"
                consequence = {"避免": None, "减轻": threat.reduced, "承受": threat.full}[status]
                outcomes.append({"name": threat.name, "slot": slot, "status": status, "consequence": consequence})
                if threat.failure and status != "避免":
                    failed = failed or status == "承受"
                    effect = max(0, effect - 1)
            effect = 0 if failed else effect
            result = "威胁已避免" if all(item["status"] == "避免" for item in outcomes) else "有待处理的威胁后果"
        else:
            if choice.slots or choice.blade:
                raise ValueError("核心行动骰不分配威胁或刀锋。")
            best = max(faces[slot - 1] for slot in usable)
            critical = best == 6 and sum(faces[slot - 1] == 6 for slot in usable) >= 2
            if critical:
                result = "大成功"
            elif best == 6:
                result = "成功"
            elif best >= 4:
                result = "玩家选择退让或承受轻微后果后行动" if request.position == "controlled" else "成功但有后果"
            else:
                result = "1–3 · GM 裁定后果"
            effect = min(effect + int(critical), len(EFFECTS) - 1)
            selected = [slot for slot in usable if faces[slot - 1] == best][:2 if critical else 1]
            if request.position == "desperate":
                group = GROUPS[request.action]
                before = actor["xp"].get(group, 0)
                actor["xp"][group] = before + 1
                record(f"{group} XP", before, before + 1, "gain")

        effect_label = EFFECTS[list(EFFECTS)[effect]]
        dice = [{"label": f"骰位 {slot}", "raw": face, "sides": 6, "used": slot in selected}
                for slot, face in enumerate(faces, 1)]
        details = [{"label": "行动", "value": request.action}, {"label": "效果档位", "value": effect_label}]
        details += [{"label": item["name"], "value": f"骰位 {item['slot']} · {item['status']}"
                    + (f" · {item['consequence']}" if item["consequence"] else "")} for item in outcomes]
        if request.position:
            details.append({"label": "处境", "value": POSITIONS[request.position]})
        card = {"component": "BladesCheckCard", "data": {
            "title": name, "result": result, "dice": dice, "details": details,
            "view_id": roll["view_id"], "revision": revision,
        }}
        evidence = {"system_id": SYSTEM_ID, "ruleset_version": VERSION, "mechanic": request.mechanic,
                    "rule_source": THREAT if request.threats else CORE, "result": result, "dice": dice,
                    "intended_effect": request.intended_effect, "effect": effect_label, "position": request.position,
                    "effect_failed": effect == 0, "threat_outcomes": outcomes, "blade": choice.blade,
                    "consequences_pending": any(item["consequence"] for item in outcomes),
                    "spent_blade": roll["spent_blade"]}
        return updated, card, evidence, changes


CAMPAIGN_CHECK = BladesCheck
