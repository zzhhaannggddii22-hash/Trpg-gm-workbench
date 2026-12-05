"""Triangle Agency v22 campaign start and the standard Ask the Agency roll."""

from copy import deepcopy
import re
import secrets
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError


SYSTEM_ID = "triangle_agency"
VERSION = "中文 v22"
SCHEMA = "triangle_agency.quick_resources.v1"
RULE_PATH = "Systems/Triangle_Agency/Rule_Reference/02_DICE_RESOLUTION_PROTOCOL.md"
GM_PREFLIGHT_SOURCES = (
    {"path": RULE_PATH, "sections": ["## 运行摘编", "## 权威入口"], "purpose": "检定入口与桌规作用域"},
)
QUALITIES = {
    "Attentiveness": "缜密", "Duplicity": "欺瞒", "Dynamism": "活力", "Empathy": "共情",
    "Initiative": "主动", "Persistence": "坚持", "Presence": "气质",
    "Professionalism": "专业", "Subtlety": "低调",
}
REWARDS = {
    "all_hands": "全员上阵", "circle_back": "回头跟进", "employee_of_the_moment": "当刻最佳员工",
}
LABEL = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
QUALITY = Literal["Attentiveness", "Duplicity", "Dynamism", "Empathy", "Initiative", "Persistence",
                  "Presence", "Professionalism", "Subtlety"]


def _source(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("资源权威文件必须位于当前战役内。")
    return path.read_text(encoding="utf-8")


def _opening_resources(campaign_root, checkpoint):
    mission = checkpoint["runtime_state"]["mission"]
    runtime = _source(campaign_root, mission["runtime_path"])
    if (f"- Mission：{mission['id']}" not in runtime
            or "- State：MISSION INITIALIZED / NOT ENTERED" not in runtime):
        raise ValueError("任务已有开场进度，请先对账并导入当前检查点。")
    ledger = _source(campaign_root, mission["ledger_path"])
    if f"Mission Pool identity: `{mission['id']}`" not in ledger:
        raise ValueError("资源流水与当前任务不一致。")
    # An existing Markdown run must be reconciled before bootstrapping a new workbench run.
    opening = re.search(r"(?m)^- Current public balance: \*\*(\d+)\*\*$", ledger)
    if not opening or int(opening[1]) != mission["opening_chaos"]:
        raise ValueError("任务混沌池与开场检查点不一致。")
    if "当前无角色资源变化记录。" not in ledger:
        raise ValueError("已有角色资源交易，请先对账并导入当前检查点。")
    characters = {}
    for actor_id, info in checkpoint["binding"]["character_bindings"].items():
        card = _source(campaign_root, info["sheet_path"])
        qa = {}
        for key, label in QUALITIES.items():
            match = re.search(rf"(?m)^\| {label}（{key}） \| (\d+) \| (\d+) \|$", card)
            if not match or int(match[2]) > int(match[1]):
                raise ValueError(f"{info['name']} 的{label} QA 无法从角色卡确认。")
            qa[key] = {"max": int(match[1]), "current": int(match[2])}
        commendations = re.search(r"(?m)^\| 嘉奖（Commendations） \| (\d+) \|$", card)
        if not commendations:
            raise ValueError("角色卡嘉奖余额未核实。")
        characters[actor_id] = {"display_name": info["name"], "role": "player",
                                "qa": qa, "commendations": int(commendations[1])}
    return {"schema": SCHEMA, "ruleset_version": VERSION, "characters": characters, "opening_key": mission["id"],
            "mission": {"id": mission["id"], "chaos": mission["opening_chaos"], "location_burnout": {}}}


def validate_preflight(campaign_root, manifest, checkpoint, system_binding):
    if ((system_binding.get("ruleset_version") or system_binding.get("edition")) != VERSION
            or checkpoint["binding"]["ruleset_version"] != VERSION):
        return ["Triangle Agency 开团必须绑定中文 v22。"]
    if not checkpoint["binding"].get("character_bindings"):
        return ["未登记当前战役的玩家角色。"]
    _opening_resources(campaign_root, checkpoint)
    return []


def build_quick_resource_state(campaign_root, manifest, checkpoint, checkpoint_sha256, created_at):
    return _opening_resources(campaign_root, checkpoint)


def _die():
    return 1 + secrets.randbelow(4)


class AbilityEffect(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    label: LABEL
    min_threes: int = Field(ge=1, le=99)


class AskRequest(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    mechanic: Literal["ask_the_agency", "anomaly_ability"]
    effect: LABEL
    causality_chain: LABEL | None = None
    quality: QUALITY
    ignore_burnout: bool = False
    ability: LABEL | None = None
    extra_effects: list[AbilityEffect] = Field(default_factory=list, max_length=8)


class Adjustment(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    slot: int = Field(ge=1, le=6)
    face: int = Field(ge=1, le=4)


class Settlement(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    adjustments: list[Adjustment] = Field(default_factory=list, max_length=6)
    reward: Literal["all_hands", "circle_back", "employee_of_the_moment"] | None = None
    additional_threes: int | None = Field(default=None, ge=0, le=9_007_199_254_740_988)
    recover: dict[QUALITY, Annotated[int, Field(ge=1, le=3)]] = Field(default_factory=dict)
    ability_effect: LABEL | None = None


class AskTheAgency:
    GM_OFFER = (
        "只在玩家明确提出请求机构且已核验中文 v22 时，提交 wait=roll。"
        "roll_request.system_input 使用 mechanic=ask_the_agency、effect、causality_chain、quality"
        "（英文素质名称）。仅在已核验力竭释放时填写 ignore_burnout=true。"
        "需要补足效果或因果链时先澄清。改写既定事实、干涉自由意志、Playwall 特殊骰"
        "或其他本流程未涵盖规则，沿适用规则处理。玩家点击掷骰并选择 QA 或三重升华奖励。"
        "异常能力若经核对已解锁、触发与费用已处理，且适用标准 6d4 与普通 QA/混沌结算，"
        "可用 mechanic=anomaly_ability、ability（原名）、effect、quality，勿填 causality_chain。"
        "只有条文明确允许玩家选择的额外效果才填 extra_effects（每项 label、min_threes 为所需总 3 数）。"
        "能力有独立骰型、结算例外或次数/费用尚待核对时，沿原文手动处理。"
    )

    def __init__(self, request, actor_id, actor, mission, location, burnout):
        self.request = request
        self.actor_id = actor_id
        self.actor = actor
        self.mission = mission
        self.location = location
        self.burnout = burnout

    @classmethod
    def prepare(cls, parameters, resources, scene):
        try:
            request = AskRequest.model_validate(parameters)
        except ValidationError as exc:
            raise ValueError("请 GM 核对效果、相关素质和检定类型。") from exc
        if request.mechanic == "ask_the_agency":
            if not request.causality_chain or request.ability or request.extra_effects:
                raise ValueError("请求机构需要因果链；额外能力效果只用于异常能力。")
        elif (not request.ability or request.causality_chain
              or len({item.label for item in request.extra_effects}) != len(request.extra_effects)):
            raise ValueError("请核对异常能力原名与可选效果，并清除请求机构因果链。")
        if resources.get("schema") != SCHEMA or resources.get("ruleset_version") != VERSION:
            raise ValueError("当前资源记录与三角机构中文 v22 不一致。")
        players = [(key, value) for key, value in resources["characters"].items() if value.get("role") == "player"]
        if len(players) != 1:
            raise ValueError("当前自动结算需要唯一的玩家特工。")
        actor_id, actor = players[0]
        location = scene.get("scene_id") or scene.get("location_name")
        if not location:
            raise ValueError("请先确认当前地点，以便记录请求失败造成的力竭。")
        # v22 pp. 34–35 determine Quality burnout when rolling, before spending QA on the result.
        burnout = int(actor["qa"][request.quality]["current"] == 0)
        if request.mechanic == "ask_the_agency":
            burnout += int(location in resources["mission"]["location_burnout"].get(actor_id, []))
        return cls(request, actor_id, actor, resources["mission"], location, 0 if request.ignore_burnout else burnout)

    def player_options(self):
        return {"system_id": SYSTEM_ID, "character": self.actor["display_name"],
                "effect": self.request.effect, "causality_chain": self.request.causality_chain,
                "quality": QUALITIES[self.request.quality], "ability": self.request.ability,
                "extra_effects": [item.model_dump() for item in self.request.extra_effects]}

    def cast(self):
        faces = [_die() for _ in range(6)]
        return {"faces": faces, "view_id": uuid4().hex, "basis": self._basis()}

    def _basis(self):
        request = self.request.model_dump(exclude_none=True)
        if not request["extra_effects"]:
            request.pop("extra_effects")
        return {"request": request, "actor_id": self.actor_id, "actor": self.actor,
                "mission": self.mission, "location": self.location, "burnout": self.burnout}

    def _dice(self, roll):
        if roll["basis"] != self._basis():
            raise ValueError("投掷后相关场景或资源已变化，请先核对这次检定。")
        faces = roll["faces"]
        natural = faces.count(3) == 3
        removed = set([i for i, face in enumerate(faces, 1) if face == 3][:self.burnout]) if not natural else set()
        return [
            {"slot": slot, "raw_value": face, "current_value": None if slot in removed else face,
             "status": "REMOVED" if slot in removed else "ACTIVE",
             "modifications": [{"kind": "BURNOUT", "label": "力竭", "before": face, "after": None}]
             if slot in removed else []}
            for slot, face in enumerate(faces, 1)
        ]

    def settlement_options(self, roll):
        dice = self._dice(roll)
        natural = sum(die["raw_value"] == 3 for die in dice) == 3
        available = {key: profile["max"] - profile["current"] for key, profile in self.actor["qa"].items()}
        rewards = {key: label for key, label in REWARDS.items()
                   if key != "circle_back" or sum(available.values()) >= 3}
        return {"stage": "settle", "dice": dice,
                "qa": self.actor["qa"][self.request.quality]["current"] if not natural else 0,
                "rewards": rewards if natural else {},
                "recoverable": [{"key": key, "label": QUALITIES[key], "max": min(value, 3)}
                                for key, value in available.items() if value] if natural else []}

    def settle(self, resources, roll, raw_choices, name, _roll_id, revision):
        try:
            choice = Settlement.model_validate(raw_choices)
        except ValidationError as exc:
            raise ValueError("请核对骰位、素质保证调整或三重升华奖励。") from exc
        updated = deepcopy(resources)
        actor = updated["characters"][self.actor_id]
        mission = updated["mission"]
        dice = self._dice(roll)
        natural = roll["faces"].count(3) == 3
        changes = []

        def record(owner, label, before, after, tone):
            if before != after:
                changes.append({"owner": owner, "label": label, "before": before,
                                "after": after, "delta": after - before, "tone": tone})

        def change_qa(quality, delta):
            qa = actor["qa"][quality]
            before = qa["current"]
            qa["current"] += delta
            record(actor["display_name"], f"{QUALITIES[quality]} QA", before, qa["current"],
                   "gain" if delta > 0 else "cost")

        if natural:
            if (choice.adjustments or choice.reward is None
                    or (choice.reward == "all_hands") != (choice.additional_threes is not None)
                    or (choice.reward == "circle_back") != bool(choice.recover)):
                raise ValueError("自然三重升华需要选择一项奖励并填写对应内容。")
            if choice.reward == "circle_back":
                if sum(choice.recover.values()) != 3 or any(
                    amount > actor["qa"][key]["max"] - actor["qa"][key]["current"]
                    for key, amount in choice.recover.items()
                ):
                    raise ValueError("请选择合计 3 点已消耗的 QA。")
                for quality, amount in choice.recover.items():
                    change_qa(quality, amount)
            elif choice.reward == "employee_of_the_moment":
                before = actor["commendations"]
                actor["commendations"] += 3
                record(actor["display_name"], "嘉奖", before, actor["commendations"], "gain")
        else:
            if choice.reward or choice.additional_threes is not None or choice.recover:
                raise ValueError("此次没有触发自然三重升华。")
            slots = {item.slot for item in choice.adjustments}
            if len(slots) != len(choice.adjustments) or len(slots) > actor["qa"][self.request.quality]["current"]:
                raise ValueError("素质保证不足，或同一骰位被重复选择。")
            for item in choice.adjustments:
                die = dice[item.slot - 1]
                before = die["current_value"]
                if before is None or (before == 3) == (item.face == 3):
                    raise ValueError("QA 只能把有效骰改为 3，或把有效的 3 改为其他面。")
                die["current_value"] = item.face
                die["modifications"].append({"kind": "QA", "before": before, "after": item.face})
            change_qa(self.request.quality, -len(slots))

        threes = sum(die["current_value"] == 3 for die in dice) + (choice.additional_threes or 0)
        if choice.ability_effect and not any(item.label == choice.ability_effect and threes >= item.min_threes
                                             for item in self.request.extra_effects):
            raise ValueError("请选本能力可用、且符合最终 3 数的额外效果。")
        success = threes > 0
        stability = not natural and threes == 3
        chaos = 0 if natural or stability else self.burnout + sum(
            die["current_value"] not in (3, None) for die in dice
        )
        location_burnout = not success and self.request.mechanic == "ask_the_agency"
        if location_burnout:
            locations = mission["location_burnout"].setdefault(self.actor_id, [])
            if self.location not in locations:
                locations.append(self.location)
        before = mission["chaos"]
        mission["chaos"] += chaos
        record("任务", "混沌", before, mission["chaos"], "neutral")
        result = {"success": success, "chaos": chaos, "natural_triscendence": natural, "stability": stability,
                  "threes": threes, "reward": REWARDS.get(choice.reward), "additional_threes": choice.additional_threes}
        card = {"component": "TriangleAgencyDiceCard", "data": {
            "title": name, "phase": "RESOLVED", "view_id": roll["view_id"], "revision": revision,
            "recipient_scope": "PLAYER", "system_id": SYSTEM_ID, "ruleset_version": VERSION,
            "mechanic": self.request.mechanic.upper(),
            "dice": dice, "result": result,
            "resource_changes": [{"resource_label": item["label"], "delta": item["delta"],
                                  "current_value": item["after"], "current_value_status": "VERIFIED"}
                                 for item in changes],
        }}
        evidence = {"system_id": SYSTEM_ID, "ruleset_version": VERSION, "rule": "中文 v22 印刷页 33–43",
                    "effect": self.request.effect, "causality_chain": self.request.causality_chain,
                    "quality": self.request.quality, "result": "成功" if success else "失败",
                    "mechanics": result, "dice": dice,
                    "location_burnout": location_burnout, "location": self.location}
        if self.request.ability:
            evidence.update(ability=self.request.ability, ability_effect_requested=choice.ability_effect)
        return updated, card, evidence, changes


CAMPAIGN_CHECK = AskTheAgency
