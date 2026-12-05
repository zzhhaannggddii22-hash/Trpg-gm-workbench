"""Mothership 1E rules for the isolated Black Dog workbench table."""

from copy import deepcopy
import hashlib
import secrets
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError


from server.campaign_sources import mounted_source


SYSTEM_ID = "mothership"
VERSION = "Mothership 1E"
SCHEMA = "mothership.quick_resources.v1"
MODULE = "the_black_dog"
RULE_PATH = "Systems/Mothership/Rule_Reference/CHECK_QUICK_REFERENCE.md"
GM_PREFLIGHT_SOURCES = (
    {"path": RULE_PATH, "sections": ["## 运行摘编"], "purpose": "母舰属性、豁免、压力和惊恐"},
)
ATTRIBUTES = {"strength": "力量", "speed": "速度", "intellect": "智力", "combat": "战斗"}
SAVES = {"sanity": "理智", "fear": "恐惧", "body": "身体"}
SKILL_TIERS = {10, 15, 20}
LABEL = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
SCORE = Annotated[int, Field(ge=1, le=99)]
ROLL_LABELS = ("关键失败", "失败", "成功", "关键成功")


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Actor(StrictModel):
    display_name: LABEL
    role: Literal["player"]
    attributes: dict[str, SCORE]
    saves: dict[str, SCORE]
    skills: dict[str, int]
    stress: int = Field(ge=0, le=20)
    hp: int = Field(ge=0)
    wounds: int = Field(ge=0)


def _opening(campaign_root, manifest, checkpoint):
    if manifest.get("test_only") is not True or checkpoint["binding"].get("test_only") is not True:
        raise ValueError("当前母舰适配器仅用于独立测试桌。")
    if checkpoint["binding"]["ruleset_version"] != VERSION:
        raise ValueError("测试检查点须锁定 Mothership 1E。")
    bindings = checkpoint["binding"]["character_bindings"]
    actors = {key: Actor.model_validate(actor) for key, actor in checkpoint["runtime_state"]["characters"].items()}
    if actors.keys() != bindings.keys():
        raise ValueError("测试资源与角色卡登记不一致。")
    for sheet in bindings.values():
        raw = mounted_source(campaign_root, sheet["sheet_path"], manifest).read_bytes().replace(b"\r\n", b"\n")
        source = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        if source != sheet["sheet_blob"]:
            raise ValueError("测试人物卡已变化，请先核对工作台检查点。")
    if len(actors) != 1:
        raise ValueError("《黑犬》工作台测试入口需要一名已核对的测试角色。")
    for actor in actors.values():
        if actor.attributes.keys() != ATTRIBUTES.keys() or actor.saves.keys() != SAVES.keys():
            raise ValueError("测试角色须有四项属性和三项豁免。")
        if set(actor.skills.values()) - SKILL_TIERS:
            raise ValueError("技能加值必须来自角色卡上已核对的技能等级。")
    module = checkpoint["runtime_state"]["module_id"]
    if module != MODULE:
        raise ValueError("此检查点需绑定黑犬模块。")
    return {"schema": SCHEMA, "ruleset_version": VERSION, "test_only": True, "module_id": module,
            "characters": {key: actor.model_dump() for key, actor in actors.items()},
            "panic_due": False, "source_repaired": False}


def validate_preflight(campaign_root, manifest, checkpoint, system_binding):
    if system_binding.get("ruleset_version") != VERSION or system_binding.get("canon_status") != "TEST_ONLY_NON_CANON":
        return ["请核对母舰 1E 规则版本和测试桌绑定。"]
    try:
        _opening(campaign_root, manifest, checkpoint)
    except (KeyError, ValueError) as exc:
        return [str(exc)]
    return []


def build_quick_resource_state(campaign_root, manifest, checkpoint, checkpoint_sha256, created_at):
    return _opening(campaign_root, manifest, checkpoint)


class Repair(StrictModel):
    day: int = Field(ge=1, le=6)
    fixes_source: bool = False


class CheckRequest(StrictModel):
    mechanic: Literal["stat", "save", "panic"]
    trait: Literal["strength", "speed", "intellect", "combat", "sanity", "fear", "body"] | None = None
    skill: LABEL | None = None
    edge: Literal["normal", "advantage", "disadvantage"] = "normal"
    repair: Repair | None = None


def _die(sides):
    return secrets.randbelow(sides) + 1


def _percentile_result(face, target):
    success = face == 0 or (face < target and face < 90)
    doubles = face % 11 == 0
    if success:
        return 3 if doubles else 2
    return 0 if doubles else 1


class MothershipCheck:
    compatible_checkpoint_revisions = frozenset({
        "93883165a9edabb8607b21a0e13094dc2955df6d4572b4ce9ad689d2ccb3c626",
        "805e1dc71604648627d3feace9c2a982fa473c20f6154ec3a2adfd207529410e",
    })
    GM_OFFER = (
        "仅当行动有真实失败代价时登记 wait=roll。"
        "system_input 用 mechanic=stat（trait 为 strength/speed/intellect/combat，可填角色卡上的 skill）"
        "或 mechanic=save（trait 为 sanity/fear/body，可填确实适用的已习得 skill）。"
        "edge 只填已裁定的 normal/advantage/disadvantage，双方都有则用 normal。"
        "询问玩家并确认行动后交还掷骰按钮。惊恐使用 mechanic=panic，无 trait 或 skill。"
        "只要待处理惊恐为真，就先给玩家惊恐检定。惊恐可用已确认的优劣势；职业次数和持续效果由监守按速查核对。"
        "黑犬明确适用修理程序且当前任务日为 1–6 时，stat 可加 repair={day,fixes_source}；"
        "先核对已公开的危险与修理目标，只有确实修理源头才能设 fixes_source=true。近距离与黑犬互动或经过它时给劣势。"
        "提交的额外故障编号属于监守信息，依当前备团索引在实际发生时呈现。只按本次结果推进时间，压力已由服务端结算。"
    )

    def __init__(self, request, actor_id, actor, target, modifier):
        self.request = request
        self.actor_id = actor_id
        self.actor = actor
        self.target = target
        self.modifier = modifier

    @classmethod
    def prepare(cls, parameters, resources, scene):
        try:
            request = CheckRequest.model_validate(parameters)
        except ValidationError as exc:
            raise ValueError("请核对母舰检定、属性或豁免，以及实际适用的优劣势。") from exc
        if (resources.get("schema") != SCHEMA or resources.get("ruleset_version") != VERSION
                or resources.get("test_only") is not True or resources.get("module_id") != MODULE):
            raise ValueError("母舰检定需要已锁定的测试桌检查点。")
        [(actor_id, actor)] = resources["characters"].items()
        if request.mechanic == "panic":
            if request.trait or request.skill or request.repair:
                raise ValueError("惊恐检定只使用压力和已确认的优劣势。")
            return cls(request, actor_id, actor, actor["stress"], 0)
        if resources.get("panic_due"):
            raise ValueError("上一笔关键失败已登记惊恐，请先完成惊恐检定。")
        if actor["stress"] >= 20:
            raise ValueError("压力已到上限；请按角色当前状态手动处理超出压力的规则。")
        scores = actor["saves"] if request.mechanic == "save" else actor["attributes"]
        if request.mechanic == "save" and request.repair:
            raise ValueError("修理只适用于属性检定。")
        if request.trait not in scores or (request.skill and request.skill not in actor["skills"]):
            raise ValueError("请使用当前测试角色已有的属性和技能。")
        if request.repair and request.repair.fixes_source and resources["source_repaired"]:
            raise ValueError("该测试任务的初始故障已经修复。")
        modifier = actor["skills"].get(request.skill, 0)
        return cls(request, actor_id, actor, scores[request.trait] + modifier, modifier)

    def player_options(self):
        request = self.request
        trait = (ATTRIBUTES | SAVES).get(request.trait, "惊恐")
        return {"system_id": SYSTEM_ID, "character": self.actor["display_name"], "trait": trait,
                "threshold": self.target, "mechanic": request.mechanic, "edge": request.edge,
                "skill": request.skill, "modifier": self.modifier, "repair": request.repair is not None}

    def resolve(self, resources, raw_choices, note, name, _roll_id, _load_runtime):
        if raw_choices:
            raise ValueError("当前检定的参数已在投掷前确认。")
        request = self.request
        updated = deepcopy(resources)
        actor = updated["characters"][self.actor_id]
        details = []
        evidence = {"system_id": SYSTEM_ID, "ruleset_version": VERSION, "rule_source": RULE_PATH, "note": note,
                    "mechanic": request.mechanic}
        if request.mechanic == "panic":
            faces = [_die(20) for _ in range(1 if request.edge == "normal" else 2)]
            face = min(faces) if request.edge == "disadvantage" else max(faces)
            chosen = faces.index(face)
            success = face > self.target
            result = "通过惊恐检定" if success else "触发惊恐效果"
            updated["panic_due"] = False
            evidence.update(panic_table_roll=face if not success else None, stress_threshold=self.target)
            metrics = [("压力", self.target)]
        else:
            faces = [_die(100) - 1 for _ in range(1 if request.edge == "normal" else 2)]
            ranks = [_percentile_result(face, self.target) for face in faces]
            if request.edge == "advantage":
                chosen = max(range(len(faces)), key=lambda index: (ranks[index], -faces[index]))
            else:
                chosen = min(range(len(faces)), key=lambda index: (ranks[index], -faces[index]))
            rank = ranks[chosen]
            success = rank >= 2
            result = ROLL_LABELS[rank]
            if not success:
                actor["stress"] += 1
            updated["panic_due"] = rank == 0
            if updated["panic_due"]:
                details.append(("后续", "进行惊恐检定"))
            if request.skill:
                details.append(("技能", f"{request.skill} +{self.modifier}"))
            if request.repair:
                hours = _die(5)
                details.append(("耗时" if success else "追加耗时", f"{hours} 小时"))
                if success and request.repair.fixes_source:
                    updated["source_repaired"] = True
                extra_fault = _die(5 if request.repair.day <= 3 else 10) if rank == 0 else None
                evidence["repair"] = {"day": request.repair.day, "hours": hours,
                                      "time_kind": "duration" if success else "extra_delay",
                                      "worsens_current_fault": not success,
                                      "source_repaired": success and request.repair.fixes_source,
                                      "extra_fault": extra_fault}
            metrics = [("目标", self.target)]
        dice = [{"label": f"骰位 {position + 1}", "raw": f"{face:02d}" if request.mechanic != "panic" else face,
                 "used": position == chosen} for position, face in enumerate(faces)]
        evidence.update(result=result, success=success, dice=faces, chosen_index=chosen, panic_due=updated["panic_due"],
                        consequences_pending=not success)
        card = {"component": "MothershipCheckCard", "data": {
            "title": name, "result": result, "details": details, "metrics": metrics, "dice": dice,
        }}
        return updated, card, evidence


CAMPAIGN_CHECK = MothershipCheck
