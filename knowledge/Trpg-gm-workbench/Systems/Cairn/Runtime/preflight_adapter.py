"""Cairn Second Edition checks, loaded only for a campaign that declares them."""

from copy import deepcopy
import hashlib
from pathlib import Path
import secrets
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, model_validator


SYSTEM_ID = "cairn"
VERSION = "Cairn Second Edition"
SCHEMA = "cairn.quick_resources.v1"
RULE_PATH = "Systems/Cairn/Rule_Reference/CHECK_QUICK_REFERENCE.md"
GM_PREFLIGHT_SOURCES = (
    {"path": RULE_PATH, "sections": ["## 运行摘编"], "purpose": "Cairn 2e 自动结算边界"},
)
ATTRIBUTES = {"str": "力量", "dex": "敏捷", "wil": "意志"}
LABEL = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
SCORE = Annotated[int, Field(ge=0, le=20)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Actor(StrictModel):
    display_name: LABEL
    role: Literal["player", "party_member"]
    str: SCORE
    dex: SCORE
    wil: SCORE
    hp: int = Field(ge=0)
    max_hp: int = Field(ge=1)
    armor: int = Field(ge=0, le=3)
    slots: int = Field(ge=0, le=10)
    deprived: bool = False
    condition: Literal["ready", "critical", "stabilized", "dead"] = "ready"
    scar_due: int | None = Field(default=None, ge=1, le=12)

    @model_validator(mode="after")
    def consistent_resources(self):
        if self.hp > self.max_hp or (self.slots == 10 and self.hp):
            raise ValueError("HP 与最大 HP 或库存状态不一致。")
        if (self.str == 0) != (self.condition == "dead"):
            raise ValueError("STR 与死亡状态不一致。")
        return self


def _opening(campaign_root, manifest, checkpoint):
    binding = checkpoint["binding"]
    if binding["ruleset_version"] != VERSION or binding["test_only"] is not manifest.get("test_only", False):
        raise ValueError("Cairn 检查点需要绑定 2e 及正确的战役类型。")
    sheets = binding["character_bindings"]
    actors = {key: Actor.model_validate(value) for key, value in checkpoint["runtime_state"]["characters"].items()}
    if actors.keys() != sheets.keys() or sum(actor.role == "player" for actor in actors.values()) != 1:
        raise ValueError("Cairn 角色资源须逐一绑定人物卡，且其中一人是玩家角色。")
    declared = {entry["path"] for entry in manifest["preflight_read"]}
    for sheet in sheets.values():
        relative = Path(sheet["sheet_path"])
        path = (campaign_root / relative).resolve()
        if relative.is_absolute() or ".." in relative.parts or not path.is_relative_to(campaign_root.resolve()):
            raise ValueError("Cairn 人物卡必须位于当前战役。")
        if sheet["sheet_path"] not in declared:
            raise ValueError("Cairn 人物卡必须在当前预检清单登记。")
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        digest = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        if digest != sheet["sheet_blob"]:
            raise ValueError("Cairn 人物卡已变化，请重新核对开团检查点。")
    return {"schema": SCHEMA, "ruleset_version": VERSION, "test_only": binding["test_only"],
            "characters": {key: actor.model_dump() for key, actor in actors.items()}}


def validate_preflight(campaign_root, manifest, checkpoint, system_binding):
    if system_binding.get("ruleset_version") != VERSION:
        return ["请核对工作台战役绑定中的 Cairn 2e 规则版本。"]
    if (system_binding.get("canon_status") == "TEST_ONLY_NON_CANON") != manifest.get("test_only", False):
        return ["Cairn 战役类型与绑定不一致。"]
    try:
        _opening(campaign_root, manifest, checkpoint)
    except (OSError, KeyError, ValueError) as exc:
        return [str(exc)]
    return []


def build_quick_resource_state(campaign_root, manifest, checkpoint, checkpoint_sha256, created_at):
    state = _opening(campaign_root, manifest, checkpoint)
    if not state["test_only"]:
        state["opening_key"] = checkpoint["revision"]
    return state


class ResourceUpdate(StrictModel):
    reason: LABEL
    str: SCORE | None = None
    dex: SCORE | None = None
    wil: SCORE | None = None
    hp: Annotated[int, Field(ge=0)] | None = None
    max_hp: Annotated[int, Field(ge=1)] | None = None
    armor: Annotated[int, Field(ge=0, le=3)] | None = None
    slots: Annotated[int, Field(ge=0, le=10)] | None = None
    deprived: bool | None = None
    clear_scar: Literal[True] | None = None


class Request(StrictModel):
    mechanic: Literal["save", "damage", "rest", "aid", "update"]
    actor_id: LABEL
    trait: Literal["str", "dex", "wil"] | None = None
    sides: Literal[4, 6, 8, 10, 12] | None = None
    damage_dice: list[Literal[4, 6, 8, 10, 12]] = Field(default_factory=list, max_length=12)
    applicable_armor: int | None = Field(default=None, ge=0, le=3)
    update: ResourceUpdate | None = None


def _die(sides):
    return secrets.randbelow(sides) + 1


def _passes(face, threshold):
    return face == 1 or (face != 20 and face <= threshold)


class CairnCheck:
    compatible_checkpoint_revisions = frozenset({
        "8110070a5d8b94c76aecd386a13e56dd1d66e6d63fe8871be152a7e26a06985c",
        "c7d0bac3736b47d896823a0197e4c21f99b1b9a525b8d6e05e1b656ba134b099",
    })
    RESOURCE_FIELDS = {"hp": "HP", "str": "STR", "dex": "DEX", "wil": "WIL"}

    GM_OFFER = (
        "从当前 quick_resource_state.characters 取 actor_id。仅有风险且结果未定时登记 wait=roll "
        "和 system_input={mechanic:'save',actor_id,trait:'str'|'dex'|'wil'}。"
        "针对账本角色的常规攻击直接登记 mechanic=damage、受伤方 actor_id、已按位置裁定的 sides=4/6/8/10/12。"
        "双持或多人同一目标取高时，用 damage_dice 列出每枚骰的面数，省略 sides。"
        "先说清伤害来源和确实生效的护甲，护甲只有部分或完全不适用时，填写 applicable_armor。勿加命中骰。"
        "服务器应用护甲、扣 HP、溢出扣 STR 并立即处理重伤豁免。"
        "救助需在角色重伤的一小时内且确有成功的援助，用 mechanic=aid 登记受助者。"
        "满足安全休息、饮水和当前场景时长等条件后，用 mechanic=rest 恢复 HP。aid/rest 只填 actor_id，无骰。"
        "玩家必须确认登记。重伤倒计时使用虚构时间，记在本场冒险时间线上。"
        "伤疤先查 CR-SCARS，以 scar_due 查表并裁定。涉及账本资源的人工裁定，"
        "用 mechanic=update、actor_id 与 update={reason,只包含变化字段} 交玩家确认。"
        "可登记 str、dex、wil、hp、max_hp、armor、slots、deprived，伤疤当下效果裁定完成时用 clear_scar=true。"
        "伤疤或装备的长期效果、计时和具体库存另在战役中记录。重伤耗尽一小时的死亡记为 str=0。"
        "爆炸、多目标及怪物例外、库存及法术用已绑定资料现场裁定。模块和本桌例外优先。"
    )

    def __init__(self, request, actor, revised_actor=None):
        self.request = request
        self.actor = actor
        self.revised_actor = revised_actor
        self.applicable_armor = actor.armor if request.applicable_armor is None else request.applicable_armor

    @classmethod
    def prepare(cls, parameters, resources, scene):
        if resources.get("schema") != SCHEMA or resources.get("ruleset_version") != VERSION:
            raise ValueError("请先核对当前 Cairn 2e 资源检查点。")
        try:
            request = Request.model_validate(parameters)
            actor = Actor.model_validate(resources["characters"].get(request.actor_id))
        except ValidationError as exc:
            raise ValueError("请核对 Cairn 检定参数及当前战役的角色。") from exc
        mechanic = request.mechanic
        damage_fields = (request.sides is not None) + bool(request.damage_dice)
        if (request.trait is not None) != (mechanic == "save") or damage_fields != int(mechanic == "damage"):
            raise ValueError("属性豁免指定 trait；伤害指定 sides 或 damage_dice 其中一项。")
        if actor.condition == "dead":
            raise ValueError("角色已经死亡。")
        if request.applicable_armor is not None and (mechanic != "damage" or request.applicable_armor > actor.armor):
            raise ValueError("适用护甲只能用于伤害，且不能超过角色的护甲。")
        if (request.update is not None) != (mechanic == "update"):
            raise ValueError("资源登记需要给出原因和具体变更。")
        if mechanic == "update":
            values = request.update.model_dump(exclude={"reason", "clear_scar"}, exclude_none=True)
            if request.update.clear_scar:
                if actor.scar_due is None:
                    raise ValueError("角色没有待处理的伤疤。")
                values["scar_due"] = None
            if values.get("str") == 0:
                values.update(condition="dead", hp=0)
            if values.get("slots") == 10:
                values["hp"] = 0
            revised = Actor.model_validate({**actor.model_dump(), **values})
            if revised == actor:
                raise ValueError("本次资源登记没有变更。")
            return cls(request, actor, revised)
        if actor.scar_due and mechanic != "aid":
            raise ValueError("请先查表裁定该角色待处理的伤疤，并登记结果。")
        if mechanic == "save" and (actor.condition == "critical" or not actor.dex or not actor.wil):
            raise ValueError("请按该角色现有状态裁定可进行的行动。")
        if mechanic == "aid" and actor.condition != "critical":
            raise ValueError("救助登记适用于尚未稳定的重伤角色。")
        if mechanic == "rest" and (actor.condition == "critical" or actor.deprived or actor.slots == 10):
            raise ValueError("须先处理重伤、剥夺或满库存才能恢复 HP。")
        return cls(request, actor)

    def player_options(self):
        request = self.request
        options = {"system_id": SYSTEM_ID, "character": self.actor.display_name, "mechanic": request.mechanic}
        if request.mechanic == "save":
            options.update(trait=ATTRIBUTES[request.trait], threshold=getattr(self.actor, request.trait), sides=20)
        if request.mechanic == "damage":
            options.update(sides=request.sides, damage_dice=request.damage_dice, armor=self.applicable_armor)
        if request.mechanic == "update":
            changes = self._resource_update_details()
            options["summary"] = " · ".join(f"{key} {value}" for key, value in changes)
        return options

    def _resource_update_details(self):
        labels = {**self.RESOURCE_FIELDS, "max_hp": "最大 HP", "armor": "护甲", "slots": "库存格",
                  "deprived": "剥夺", "scar_due": "待查伤疤", "condition": "状况"}
        states = {"ready": "可行动", "critical": "重伤", "stabilized": "稳定", "dead": "死亡"}
        yes_no = {True: "是", False: "否"}
        details = [("原因", self.request.update.reason)]
        for field, label in labels.items():
            before, after = getattr(self.actor, field), getattr(self.revised_actor, field)
            if before != after:
                if field == "deprived":
                    before, after = yes_no[before], yes_no[after]
                elif field == "scar_due":
                    before, after = before or "无", after or "无"
                elif field == "condition":
                    before, after = states[before], states[after]
                details.append((label, f"{before} → {after}"))
        return details

    def _damage(self, actor, dice, details, evidence):
        sides = self.request.damage_dice or [self.request.sides]
        faces = [_die(size) for size in sides]
        face = max(faces)
        chosen = faces.index(face)
        for index, (size, value) in enumerate(zip(sides, faces)):
            dice.append({"label": "伤害", "raw": value, "sides": size,
                         **({"used": index == chosen} if len(faces) > 1 else {})})
        damage = max(0, face - self.applicable_armor)
        remaining_hp = actor.hp - damage
        overflow = max(0, -remaining_hp)
        evidence.update(armor=self.applicable_armor, damage=damage, hp_before=actor.hp, str_before=actor.str, overflow=overflow)
        details.extend([("护甲", self.applicable_armor), ("减伤后", damage)])
        if not damage:
            return "护甲吸收全部伤害"
        actor.hp = max(0, remaining_hp)
        if remaining_hp > 0:
            return "扣除 HP"
        if remaining_hp == 0:
            actor.scar_due = evidence["hp_before"]
            details.append(("伤疤查表", actor.scar_due))
            return "触发伤疤"
        actor.str = max(0, actor.str - overflow)
        if not actor.str:
            actor.condition = "dead"
            return "STR 归零，角色死亡"
        critical = _die(20)
        dice.append({"label": "重伤豁免", "raw": critical, "sides": 20})
        details.append(("重伤豁免目标（新 STR）", actor.str))
        if _passes(critical, actor.str):
            return "通过重伤豁免"
        actor.condition = "critical"
        details.append(("重伤", "只能爬行，须在一小时内获得救助"))
        return "重伤豁免失败"

    def resolve(self, resources, raw_choices, note, name, _roll_id, _load_runtime):
        if raw_choices:
            raise ValueError("这个 Cairn 操作的参数已在确认前确定。")
        request = self.request
        updated = deepcopy(resources)
        actor = self.actor.model_copy()
        dice, details = [], []
        evidence = {"system_id": SYSTEM_ID, "ruleset_version": VERSION, "rule_source": RULE_PATH,
                    "actor_id": request.actor_id, "mechanic": request.mechanic, "note": note}
        if request.mechanic == "save":
            face = _die(20)
            threshold = getattr(actor, request.trait)
            dice.append({"label": ATTRIBUTES[request.trait], "raw": face, "sides": 20})
            details.append(("当前属性", threshold))
            evidence.update(trait=request.trait, threshold=threshold, success=_passes(face, threshold))
            result = "豁免成功" if evidence["success"] else "豁免失败"
        elif request.mechanic == "damage":
            result = self._damage(actor, dice, details, evidence)
        elif request.mechanic == "aid":
            actor.condition = "stabilized"
            result = "已稳定"
        elif request.mechanic == "rest":
            actor.hp = actor.max_hp
            result = "HP 已恢复"
        else:
            actor = self.revised_actor
            details.extend(self._resource_update_details())
            evidence["update"] = request.update.model_dump(exclude_none=True)
            result = "已登记资源变更"
        details.extend([("角色", actor.display_name), ("当前 HP", actor.hp)])
        evidence.update(result=result, dice=dice, hp=actor.hp, str=actor.str, condition=actor.condition,
                        scar_due=actor.scar_due, new_aid_window_minutes=(
                            60 if actor.condition == "critical" and self.actor.condition != "critical" else None))
        updated["characters"][request.actor_id] = actor.model_dump()
        return updated, {"component": "CairnCheckCard", "data": {
            "title": name, "result": result, "details": details, "dice": dice,
        }}, evidence


CAMPAIGN_CHECK = CairnCheck
