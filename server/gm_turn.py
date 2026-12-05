"""Contracts for a live GM turn. The host validates order and commits the receipt."""

from copy import deepcopy
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from server.campaign_journal import Entry as JournalEntry


PLAN = "plan_gm_turn"
FINISH = "finish_gm_turn"
EVENT = "gm_turn_decision"
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=320)]
Prose = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=6000)]
Outcome = Literal["completed", "failed", "accepted", "refused"]
Wait = Literal["clarification", "rule_review", "choice", "roll", "condition"]


class TurnModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Condition(TurnModel):
    action: Annotated[int, Field(ge=1, le=6)]
    outcome: Outcome


class Action(TurnModel):
    quote: ShortText = Field(description="玩家原话中的行动片段，保留原文。")
    target: ShortText | None = None
    method: ShortText | None = None
    when: Condition | None = Field(default=None, description="仅当前置行动达到指定结果才做。行动编号从 1 开始。")


class Plan(TurnModel):
    intent: Literal["question", "tentative", "action", "continue_scene", "pause"] = Field(description=(
        "询问 GM 已知情况用 question，试探可行性用 tentative，明确执行或已说出口的角色台词用 action，"
        "只让环境推进一拍用 continue_scene，暂停或单独撤回待续行动用 pause。"
    ))
    goal: ShortText
    actions: Annotated[list[Action], Field(max_length=6)]
    npc_ids: Annotated[list[ShortText], Field(max_length=3)]
    wait: Wait | None = None
    resume: bool = False
    abandon_pending: bool = False
    drop_pending_from: Annotated[int, Field(ge=2, le=6)] | None = Field(default=None, description=(
        "明确撤回待续行动的后半段时，填写第一个撤回步骤的编号（从 1 开始）。"
        "仅调整待续计划用 pause，同轮继续裁定剩余步骤则设 resume=true。"
        "撤回整个待续计划用 abandon_pending。"
    ))

    def check(self, player_text, pending, available_actors):
        if self.resume and self.abandon_pending:
            raise ValueError("续接与放弃未决行动只能选一项。")
        if self.resume and not pending:
            raise ValueError("当前没有可续接的未决行动。")
        if self.intent == "pause" and (not pending or self.resume or self.wait):
            raise ValueError("暂停须有待续行动，本轮只回应调整，不结算原行动。")
        if self.drop_pending_from is not None and (
            self.abandon_pending or not (self.resume or self.intent == "pause")
            or self.drop_pending_from > len(pending["actions"])
        ):
            raise ValueError("部分撤回须从一个存在的待续步骤开始，不能同时撤回全部。")
        if self.intent == "action" and not self.actions:
            raise ValueError("已承诺行动须登记行动原话。")
        if self.intent != "action" and self.actions:
            raise ValueError("提问、试探和继续观察不登记玩家行动。")
        if self.wait not in (None, "clarification", "rule_review", "choice"):
            raise ValueError("计划阶段可停在澄清、核验或选择。")
        if (len(set(self.npc_ids)) != len(self.npc_ids)
                or not set(self.npc_ids).issubset(available_actors)):
            raise ValueError("请选择本轮可用且不重复的 L3 NPC。")
        if self.npc_ids and (self.wait or self.intent in ("question", "tentative", "pause")):
            raise ValueError("暂停、提问和试探阶段不征询人物行动。")
        prior_actions = pending["actions"] if self.resume else []
        if self.drop_pending_from is not None:
            prior_actions = prior_actions[:self.drop_pending_from - 1]
        carried = [(item["quote"], item["when"]) for item in prior_actions]
        submitted = [(item.quote, item.when.model_dump() if item.when else None) for item in self.actions]
        if submitted[:len(carried)] != carried:
            raise ValueError("续接时须保持保留行动的原话、顺序与条件。")
        for number, action in enumerate(self.actions, 1):
            if number > len(carried) and action.quote not in player_text:
                raise ValueError("新增行动须引用本轮玩家原话。")
            if action.when and action.when.action >= number:
                raise ValueError("条件只能引用已经排在前面的行动。")


class Check(TurnModel):
    name: ShortText
    rule: ShortText = Field(description="所依据的当前桌规则或约定。")
    result: ShortText = Field(description="经裁定的玩家可见检定结果。")
    source: Literal["player", "gm_quick"]

    def player_card(self):
        source = "玩家提供骰面" if self.source == "player" else "GM 快速随机"
        return {"headline": self.name, "result": self.result, "pending_notice": source}


class RollRequest(TurnModel):
    action: Annotated[int, Field(ge=1, le=6)]
    name: ShortText
    rule: ShortText
    reason: ShortText
    system_input: dict | None = Field(default=None, description=(
        "有已核验的规则参数时登记自动掷骰输入。匕首心使用 trait（角色卡属性原名）、difficulty（整数）、"
        "show_difficulty（默认公开，仅明确暗置目标时设 false），多玩家时加 actor_id。可填 flow（action、reaction、spellcast、attack），"
        "situation（normal、advantage、disadvantage）以及 abilities（本轮已核对条件、同时需要玩家确认的能力，"
        "每项填角色卡原名 name、resource 为 hope 或 stress、cost 和 modifier）。"
        "经核实的额外固定修正填 confirmed_modifier。不得猜测属性、难度或能力代价。"
    ))


class ResolvedAction(TurnModel):
    action: Annotated[int, Field(ge=1, le=6)]
    outcome: Outcome
    narration: Prose
    ruling: ShortText = Field(description="为什么直接处理或需要检定。")
    check: Check | None = None
    world_change: ShortText | None = Field(default=None, description=(
        "只有发生值得持续记忆的变化时填写。逐字摘录本段叙事中实际发生的公开事实。"
    ))


class WakeTarget(TurnModel):
    target_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    cause: Literal["damage", "fear"] = Field(description="受伤，或在该目标的轮次花费 1 恐惧。")
    evidence: ShortText = Field(description="逐字摘录本轮叙事中已经发生的受伤或醒来片段。")


class NPCCombatFollowup(TurnModel):
    recovered: list[ShortText] = Field(default_factory=list, max_length=8, description=(
        "已经完成有休息收益的短休或长休、尚待刷新灵巧机动的同伴，填写资源 ID。"
    ))
    rest_benefits: Literal["short", "long"] | None = Field(default=None, description=(
        "填写已经实际取得的短休或长休收益。未完成的短休没有收益。"
    ))
    rest_evidence: ShortText | None = Field(default=None, description="逐字摘录本轮叙事中已完成休息的片段。")
    wake: list[WakeTarget] = Field(default_factory=list, max_length=8)


class Pause(TurnModel):
    reason: Wait
    prompt: Prose = Field(description="玩家此刻需要回答的问题、提供的骰面或等待核对的事项。")


class BattlefieldUpdate(TurnModel):
    target_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)] | None = None
    actor_id: ShortText | None = None
    reach: Literal["melee", "adjacent", "close", "far", "out_of_range"] | None = None
    departed: bool = False
    evidence: ShortText = Field(description="逐字摘录本轮叙事中目标的出现、位置变化或离场。")


class NPCCommitment(TurnModel):
    recipient: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)] | None = Field(
        default=None, description="承诺的对象。",
    )
    trigger: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)] | None = Field(
        default=None, description="兑现的期限或触发条件。",
    )
    status: Literal["open", "fulfilled", "cancelled"] = "open"
    id: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{16}$")] | None = Field(
        default=None, description="兑现或撤回时引用已召回条目的 ID，新增承诺时省略。",
    )


class NPCMemory(TurnModel):
    actor_ids: Annotated[list[ShortText], Field(min_length=1, max_length=4, description="明确亲历的在场 NPC。")]
    kind: Literal["observation", "commitment"]
    excerpt: Annotated[str, StringConstraints(strip_whitespace=True, min_length=8, max_length=160)] = Field(
        description="最终正文的连续原文，记重要的亲历、亲耳听见的交代或已经做出的承诺。"
    )
    commitment: NPCCommitment | None = Field(
        default=None, description="仅用于 NPC 自己的承诺。登记对象和期限，兑现或明确撤回时更新原条目。",
    )


class Finish(TurnModel):
    actions: Annotated[list[ResolvedAction], Field(max_length=6)]
    scene_changed: bool | None = Field(default=None, description="已发生换景或人物登离场填 true，先登记移动。现场不变填 false。")
    wait: Wait | None = None
    prompt: Prose | None = Field(default=None, description="告知玩家下一步的必要问题、所需骰面或待核依据。")
    narration: Prose | None = Field(default=None, description=(
        "仅计划没有玩家行动且未暂停时使用。计划有行动时留空，每项叙述写入对应的 actions[].narration。"
    ))
    roll_request: RollRequest | None = Field(default=None, description="等待骰面时登记行动编号、检定和规则。")
    journal: list[JournalEntry] = Field(default_factory=list, max_length=4, description=(
        "仅当玩家已确认新的任务、任务进展或线索时填写。相同事项沿用标题。"
        "任务用 open、waiting（说明等待谁或什么）或 resolved，线索用 confirmed。"
        "每条 excerpt 必须来自玩家可见答复的逐字原文。"
    ))
    npc_combat_steps: int | None = Field(default=None, ge=0, le=6, description=(
        "收到 NPC 战斗暂算时，填写采纳的连续步骤数，从第一步起。0 表示全部撤回。"
        "后半段取消时只叙述仍采纳的动作与骰面。跳过的条件动作不计入步骤。"
    ))
    npc_combat_followup: NPCCombatFollowup | None = Field(default=None, description=(
        "登记前几轮已暂算的睡眠解除或本轮确认完成休息后的同伴能力刷新。"
    ))
    battlefield_updates: list[BattlefieldUpdate] = Field(default_factory=list, max_length=8, description=(
        "更新当前地点已发生的敌人登离场或相对距离变化。距离用在场 NPC ID 和 reach。"
        "优先沿用账本 ID，新敌人可给独立 ID 和名字。"
    ))
    npc_memories: list[NPCMemory] = Field(default_factory=list, max_length=4, description=(
        "只登记值得下次继续用的亲历。只列正文能确认亲眼见到、亲耳听到或亲口承诺的角色。"
        "在场不等于知情。独处时的耳语或秘密仅登记给实际知情者。"
    ))

    @model_validator(mode="before")
    @classmethod
    def unpack_pause(cls, fields):
        if not isinstance(fields, dict) or "pause" not in fields:
            return fields
        fields = dict(fields)
        pause = fields.pop("pause")
        if pause is None:
            return fields
        parsed = Pause.model_validate(pause)
        if fields.get("wait") or fields.get("prompt"):
            raise ValueError("在 pause 内填写暂停原因和给玩家的提示。")
        return {**fields, "wait": parsed.reason, "prompt": parsed.prompt}

    def resolve(self, plan, prior=None):
        outcomes = {}
        skipped = set()
        by_action = {item.action: item for item in self.actions}
        if list(by_action) != [item.action for item in self.actions] or list(by_action) != sorted(by_action):
            raise ValueError("依行动顺序提交各项结果，每项只提交一次。")
        if any(action > len(plan.actions) for action in by_action):
            raise ValueError("结果引用了计划以外的行动。")
        if plan.wait and (self.actions or self.wait != plan.wait):
            raise ValueError("请按已登记的暂停原因给出玩家需要的下一步。")
        prompt = self.prompt
        if self.wait == "choice" and not prompt:
            prompt = "你接下来怎么做？"
        if bool(self.wait) != bool(prompt):
            raise ValueError("暂停须提供玩家可见的下一步。")
        if (self.wait == "roll") != bool(self.roll_request):
            raise ValueError("等待骰面时须登记本次检定的名称、规则和理由。")
        if plan.resume and prior.get("roll_request") and by_action:
            roll = prior["roll_request"]
            check = by_action.get(roll["action"]).check if roll["action"] in by_action else None
            if check is None or (check.name, check.rule) != (roll["name"], roll["rule"]):
                raise ValueError("请沿用待结算的检定；若裁定前提变化，暂停说明原因。")
        if plan.actions and self.narration:
            raise ValueError("把行动发生的部分写在对应的行动结果中。")
        if plan.wait and self.narration:
            raise ValueError("暂停时只呈现玩家需要知道的问题。")

        remaining = []
        for index, action in enumerate(plan.actions, 1):
            result = by_action.get(index)
            condition = action.when
            if condition and (condition.action in skipped or (
                    condition.action in outcomes and outcomes[condition.action] != condition.outcome)):
                if result:
                    raise ValueError("前置结果不满足条件，不能结算该行动。")
                skipped.add(index)
                continue
            if result and (remaining or (condition and condition.action not in outcomes)):
                raise ValueError("请先结算前置行动，再处理条件行动。")
            if result:
                if result.check and result.check.result not in result.narration:
                    raise ValueError("行动叙事须如实呈现同一段检定结果。")
                if result.world_change and result.world_change not in result.narration:
                    raise ValueError("持续变化须有对应的已发生叙事。")
                outcomes[index] = result.outcome
            else:
                remaining.append((index, action))

        if remaining and not self.wait:
            raise ValueError("仍有待处理行动，请给出暂停原因和下一步。")
        if plan.intent == "pause" and self.wait:
            raise ValueError("暂停时只说明保留或撤回了哪些待续行动。")
        if self.wait in ("roll", "condition") and not remaining:
            raise ValueError("等待骰面或条件时须关联未决行动。")
        if self.roll_request:
            index, action = remaining[0]
            if self.roll_request.action != index or (action.when and action.when.action not in outcomes):
                raise ValueError("请为当前已触发且尚未结算的行动登记检定。")

        parts = [result.narration for result in self.actions]
        if self.narration:
            parts.append(self.narration)
        if prompt:
            parts.append(prompt)
        if not parts:
            raise ValueError("回合须提供玩家可见的回应。")
        pending = None
        if self.wait:
            positions = {index: position for position, (index, _) in enumerate(remaining, 1)}
            continuation = []
            for _, action in remaining:
                entry = action.model_dump()
                dependency = action.when
                entry["when"] = None
                if dependency and dependency.action in positions:
                    entry["when"] = {"action": positions[dependency.action], "outcome": dependency.outcome}
                continuation.append(entry)
            pending = {"wait": self.wait, "prompt": prompt, "actions": continuation}
            if self.roll_request:
                pending["roll_request"] = {**self.roll_request.model_dump(), "action": 1}
        if (prior and not plan.resume and not plan.abandon_pending
                and plan.intent in ("question", "tentative", "pause")):
            pending = prior
            if plan.drop_pending_from is not None:
                pending = {**prior, "actions": prior["actions"][:plan.drop_pending_from - 1]}
        return "\n\n".join(parts), pending


class TurnSubmission(Plan):
    outcome: Finish | None = Field(default=None, description=(
        "本轮依现有上下文可以完成时，直接填完整结果。只有需要先调用资料、人物或换景工具时才留空。"
    ))


def tool(name, model, description):
    return {"type": "function", "name": name, "description": description, "strict": False,
            "parameters": model.model_json_schema()}


RESULT_INSTRUCTIONS = (
    "先依规则判断是否检定，每项记录裁定依据，已检定才填 check。"
    "检定结果和需要持续记录的世界变化用对应叙事片段的原文。"
    "只提交实际触发的行动。需要暂停时用 pause 同时给出 reason 和 prompt。"
    "普通的交棒问句写在正文。会影响裁定的来源冲突仍未解决时用 rule_review，需玩家澄清时用 clarification。"
)
PLAN_TOOL = tool(PLAN, TurnSubmission,
    "默认一次提交意图和 outcome，包括可直接提出的澄清、玩家选择或骰面请求。"
    "如须先取工具结果，可在同批提交不带 outcome 的计划及独立工具调用，拿到结果后用 finish_gm_turn。"
    "接受自由描述，逐项保留玩家原话并登记条件。建议仅供参考，可接受玩家自拟办法。"
    "只追问会改变裁定的意图、目标或方法。清楚且可独立处理的步骤可以先完成。"
    "日常对话和小动作由 GM 演绎，npc_ids 留空。"
    "重大自主行动、复杂战斗和需要角色经历或关系支撑的较长发言，按需登记 L3。"
    "续接用 resume 并保留原行动。新声明的后续行动放在保留的步骤之后。"
    "只在玩家明确撤回时用 drop_pending_from 或 abandon_pending。"
    "如果玩家只是暂停或撤回后半段，使用 pause，说明哪些步骤仍待处理。"
    "不要替玩家执行暂缓的行动。"
    + RESULT_INSTRUCTIONS)
FINISH_TOOL = tool(FINISH, Finish, "提交玩家可见回合结果。" + RESULT_INSTRUCTIONS)

for parameters, finish in ((PLAN_TOOL["parameters"], PLAN_TOOL["parameters"]["$defs"]["Finish"]),
                           (FINISH_TOOL["parameters"], FINISH_TOOL["parameters"])):
    properties = finish["properties"]
    properties.pop("wait")
    properties.pop("prompt")
    parameters["$defs"]["Pause"] = Pause.model_json_schema()
    properties["pause"] = {"$ref": "#/$defs/Pause"}

SCENE_PLAN_TOOL = deepcopy(PLAN_TOOL)
SCENE_FINISH_TOOL = deepcopy(FINISH_TOOL)
for schema in (SCENE_PLAN_TOOL["parameters"]["$defs"]["Finish"], SCENE_FINISH_TOOL["parameters"]):
    schema["required"].append("scene_changed")


def live_tool(tool_schema, *, combat_followup=False, battlefield=False, memory_actors=()):
    schema = deepcopy(tool_schema)
    parameters = schema["parameters"]
    definitions = parameters["$defs"]
    finish = definitions["Finish"] if schema["name"] == PLAN else parameters
    if not combat_followup:
        finish["properties"].pop("npc_combat_followup")
        definitions.pop("NPCCombatFollowup")
        definitions.pop("WakeTarget")
    if not battlefield:
        finish["properties"].pop("battlefield_updates")
        definitions.pop("BattlefieldUpdate")
    if memory_actors:
        field = definitions["NPCMemory"]["properties"]["actor_ids"]["items"]
        field["enum"] = list(memory_actors)
    else:
        finish["properties"].pop("npc_memories")
        definitions.pop("NPCMemory")
        definitions.pop("NPCCommitment")
    return schema


DISPATCH_PLAN_TOOL = tool(
    PLAN, Plan, "登记玩家行动或由在场人物推进的一拍。"
    "需要人物判断时，同批调用 simulate_l3_npcs。需要核对事实时，同批查阅或搜索。",
)
