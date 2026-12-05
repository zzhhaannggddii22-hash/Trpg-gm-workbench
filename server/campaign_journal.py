"""Persist public task and clue changes alongside their delivered narration."""

import json
import unicodedata
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


EVENT = "campaign_journal_updated"
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Excerpt = Annotated[str, StringConstraints(strip_whitespace=True, min_length=8, max_length=220)]


class Entry(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    kind: Literal["task", "clue"]
    title: Title
    status: Literal["open", "waiting", "resolved", "confirmed"]
    excerpt: Excerpt

    def visible_status(self):
        return (self.kind == "clue") == (self.status == "confirmed")


class Update(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    entries: list[Entry] = Field(min_length=1, max_length=4)


TOOL = {
    "type": "function", "name": "stage_campaign_journal",
    "description": "仅在新任务成立、进展变化或发现已确认的线索时登记，沿用同条目标题。只写玩家已知的事实。最终答复必须逐字包含每条 excerpt，作为公开原文依据。一次最多四条。",
    "parameters": {
        "type": "object", "additionalProperties": False, "required": ["entries"],
        "properties": {"entries": {
            "type": "array", "minItems": 1, "maxItems": 4,
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["kind", "title", "status", "excerpt"],
                "properties": {
                    "kind": {"type": "string", "enum": ["task", "clue"]},
                    "title": {"type": "string", "minLength": 1, "maxLength": 80},
                    "status": {"type": "string", "enum": ["open", "waiting", "resolved", "confirmed"],
                               "description": "任务用 open、waiting（在 excerpt 说明等谁或什么）或 resolved。线索仅用 confirmed。"},
                    "excerpt": {"type": "string", "minLength": 8, "maxLength": 220,
                                "description": "会在本轮玩家可见答复里原样出现的文字。"},
                },
            },
        }},
    },
}


def stage(arguments):
    entries = Update.model_validate(arguments).entries
    if any(not item.visible_status() for item in entries):
        raise ValueError("线索使用 confirmed，任务使用 open、waiting 或 resolved。")
    return [item.model_dump() for item in entries]


def with_known_entries(tool, entries):
    if not entries:
        return tool
    return {**tool, "description": tool["description"] +
            " 已登记条目（相同事项沿用标题）：" + json.dumps(entries, ensure_ascii=False)}


def _key(item):
    return item["kind"], unicodedata.normalize("NFKC", item["title"]).casefold()


def read(conn, session_id, campaign_id):
    if not campaign_id:
        return []
    rows = conn.execute(
        "SELECT event_type,payload_json,created_at FROM gm_events WHERE session_id=? "
        "AND event_type IN ('campaign_session_continued', ?) "
        "AND id>COALESCE((SELECT MAX(id) FROM gm_events WHERE session_id=? AND event_type='campaign_bound'),0) ORDER BY id",
        (session_id, EVENT, session_id),
    )
    current = {}
    for row in rows:
        payload = json.loads(row["payload_json"])
        if not isinstance(payload, dict) or payload.get("campaign_id") != campaign_id:
            continue
        if row["event_type"] == "campaign_session_continued":
            inherited = payload.get("journal")
            if isinstance(inherited, list):
                for item in reversed(inherited):
                    if isinstance(item, dict) and all(isinstance(item.get(field), str) for field in
                                                      ("kind", "title", "status", "excerpt")):
                        current[_key(item)] = item
            continue
        try:
            entries = stage({"entries": payload.get("entries")})
        except ValueError:
            continue
        message_id = payload.get("message_id")
        for item in entries:
            key = _key(item)
            current.pop(key, None)
            current[key] = {**item, "message_id": message_id if type(message_id) is int else None,
                            "updated_at": row["created_at"]}
    return list(reversed(current.values()))


def commit(conn, session_id, campaign_id, entries, answer, message_id, revision, request_key, stamp):
    existing = {_key(item): item for item in read(conn, session_id, campaign_id)}
    accepted = {}
    for item in entries:
        if item["excerpt"] not in answer:
            continue
        key = _key(item)
        previous = existing.get(key)
        if previous and all(previous[field] == item[field] for field in ("status", "excerpt")):
            continue
        accepted[key] = item
    if not accepted:
        return 0
    payload = {"campaign_id": campaign_id, "message_id": message_id, "entries": list(accepted.values())}
    conn.execute(
        "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (session_id, EVENT, "gm", "confirmed_turn", json.dumps(payload, ensure_ascii=False),
         revision, request_key + ":campaign_journal", stamp),
    )
    return len(accepted)
