"""Campaign records that persist independently of the dialogue window."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


STATE_KEY = "campaign_world"
RecordId = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}$")]
Detail = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=350)]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class NPC(Record):
    name: Detail
    goal: Detail | None = None
    activity: Detail | None = None
    relationships: dict[RecordId, Detail] = Field(default_factory=dict, max_length=30)


class Event(Record):
    kind: Literal["player_action", "npc_action", "world_event"]
    description: Detail
    actors: list[RecordId] = Field(default_factory=list, max_length=30)
    causes: list[RecordId] = Field(default_factory=list, max_length=30)
    thread: RecordId | None = None
    observation: Detail | None = None


class Consequence(Record):
    trigger: RecordId
    description: Detail
    due: Detail | None = None
    resolved_by: RecordId | None = None


class WorldUpdate(Record):
    reason: Detail
    npcs: dict[RecordId, NPC] = Field(default_factory=dict, max_length=30)
    events: dict[RecordId, Event] = Field(default_factory=dict, max_length=30)
    consequences: dict[RecordId, Consequence] = Field(default_factory=dict, max_length=30)


def apply_update(current, change):
    before = current or {}
    npcs = dict(before.get("npcs", {}))
    events = dict(before.get("events", {}))
    consequences = dict(before.get("consequences", {}))
    npcs.update({key: item.model_dump() for key, item in change.npcs.items()})
    for key, item in change.events.items():
        if key in events or not set(item.causes) <= events.keys():
            raise ValueError(f"事件 {key} 需使用新 ID，且只能引用此前已确认的事件。")
        events[key] = item.model_dump(exclude_none=True)
    for key, item in change.consequences.items():
        if key in consequences and consequences[key]["trigger"] != item.trigger:
            raise ValueError(f"后果 {key} 的起因已确立。")
        if item.trigger not in events:
            raise ValueError(f"后果 {key} 缺少已确认的触发事件。")
        prior_resolution = consequences.get(key, {}).get("resolved_by")
        if prior_resolution and prior_resolution != item.resolved_by:
            raise ValueError(f"后果 {key} 已结算。")
        if item.resolved_by and item.trigger not in events.get(item.resolved_by, {}).get("causes", []):
            raise ValueError(f"后果 {key} 的结算事件必须引用其触发事件。")
        consequences[key] = item.model_dump()
    after = {"npcs": npcs, "events": events, "consequences": consequences}
    if after == before or not (change.npcs or change.events or change.consequences):
        raise ValueError("请至少提交一项实际变化。")
    return after


def records(world):
    for group in ("npcs", "events", "consequences"):
        for key, item in world.get(group, {}).items():
            yield f"{group}.{key}", item
