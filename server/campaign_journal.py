"""Persist public task and clue changes alongside their delivered narration."""

import json
import re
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


def _search_terms(text):
    words = re.findall(r"[a-z0-9]{3,}|[\u3400-\u9fff]+", text)
    terms = {word for word in words if word.isascii()}
    terms.update(word[i:i + 3] for word in words if not word.isascii() for i in range(len(word) - 2))
    return terms - {"怎么办", "是什么", "有没有", "怎么样", "的任务", "的线索"}


def matching_entries(entries, query, scene="", *, limit=4):
    query = unicodedata.normalize("NFKC", query[:500]).casefold().strip()
    scene = unicodedata.normalize("NFKC", scene).casefold().strip()
    listing = re.fullmatch(
        r"(?:(?:还有|查看|看看|查一下)?(?:什么|哪些|所有)?(?:没完成|未完成|待办)?的?)?(任务|线索)(?:列表)?[？?。!！]?",
        query,
    )
    if listing:
        kind = "task" if listing[1] == "任务" else "clue"
        open_only = any(word in query for word in ("没完成", "未完成", "待办"))
        return [item for item in entries if item["kind"] == kind
                and (not open_only or item["status"] in {"open", "waiting"})][:limit]

    terms = _search_terms(query)
    ranked = []
    for item in entries:
        title = _key(item)[1]
        excerpt = unicodedata.normalize("NFKC", item["excerpt"]).casefold()
        exact_title = int(len(title) >= 2 and title in query)
        title_matches = len(terms & _search_terms(title))
        excerpt_matches = len(terms & _search_terms(excerpt))
        scene_match = int(len(scene) >= 2 and (scene in title or scene in excerpt))
        if exact_title or title_matches or excerpt_matches or scene_match:
            ranked.append(((exact_title, title_matches, excerpt_matches, scene_match), item))
    ranked.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in ranked[:limit]]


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
