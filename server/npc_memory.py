"""Store and retrieve committed experiences for their explicitly named witnesses."""

import json
import re
import unicodedata
from hashlib import sha256

from server.campaign_journal import search_terms


EVENT = "npc_experience_recorded"
MAX_RECALL = 3
MAX_RECALL_CHARS = 480
COMMITMENT_QUERY = re.compile(
    r"答应|承诺|约定|说好|约好|说过要|兑现|赴约|答允|应承|说话算|失约|还欠|"
    r"\b(?:promis\w*|pledge\w*|commitment\w*|vow\w*|appointment\w*)\b", re.I,
)


def _commitment(item):
    detail = item.get("commitment") or {}
    key = detail.get("id") or sha256(item["excerpt"].encode("utf-8")).hexdigest()[:16]
    return {**detail, "id": key, "status": detail.get("status", "open")}


def from_narration(entries, narration, cast, location, *, open_commitments=None):
    by_actor = {}
    for entry in entries:
        if entry.excerpt not in narration:
            continue
        for actor_id in sorted(cast.intersection(entry.actor_ids)):
            memory = {"kind": entry.kind, "excerpt": entry.excerpt}
            if entry.kind == "commitment":
                detail = entry.commitment.model_dump(exclude_none=True) if entry.commitment else {}
                if detail.get("status", "open") != "open":
                    original = (open_commitments or {}).get(actor_id, {}).get(detail.get("id"))
                    if not original:
                        continue
                    detail = {**original["commitment"], "status": detail["status"]}
                else:
                    detail.pop("id", None)
                memory["commitment"] = _commitment({**memory, "commitment": detail})
            payload = by_actor.setdefault(actor_id, {"location": location, "memories": []})
            if memory not in payload["memories"]:
                payload["memories"].append(memory)
    return by_actor


def add_combat_experiences(by_actor, results, location, action_names):
    for result in results:
        action = action_names[result["action"]]
        if result["action"] == "deft_maneuvers":
            description = f"用{action}移动到{result['target']}。"
        else:
            outcome = "成功" if result["result"] == "success" else "失败"
            description = f"对{result['target']}使用{action}，结果{outcome}。"
        current = by_actor.setdefault(result["actor_id"], {"location": location, "memories": []})
        current["memories"].append({"kind": "observation", "excerpt": description})


def read(conn, session_id, actor_id=None, *, through=None, commitments=False):
    rows = conn.execute(
        "SELECT e.actor,e.payload_json,e.created_at FROM gm_events e "
        "WHERE e.session_id=? AND e.event_type=? AND (? IS NULL OR e.actor=?) "
        "AND (? IS NULL OR e.id<?) AND e.id>COALESCE((SELECT MAX(id) FROM gm_events "
        "WHERE session_id=e.session_id AND event_type='campaign_bound'),0) "
        "AND NOT EXISTS (SELECT 1 FROM gm_events r WHERE r.session_id=e.session_id "
        "AND r.event_type='campaign_state_rolled_back' AND r.id>e.id "
        "AND json_extract(r.payload_json,'$.invalidated_decisions_from')<=json_extract(e.payload_json,'$.decision_id')) "
        "AND (? = 0 OR EXISTS (SELECT 1 FROM json_each(e.payload_json,'$.memories') item "
        "WHERE json_extract(item.value,'$.kind')='commitment')) ORDER BY e.id DESC LIMIT ?",
        (session_id, EVENT, actor_id, actor_id, through, through, commitments, 100 if actor_id else 400),
    )
    return [dict(row) for row in rows]


def _items(rows):
    for row in rows:
        entry = json.loads(row["payload_json"])
        if not isinstance(entry, dict) or not isinstance(entry.get("memories"), list):
            continue
        for item in entry["memories"]:
            if not isinstance(item, dict) or item.get("kind") not in ("observation", "commitment"):
                continue
            excerpt = item.get("excerpt")
            if not isinstance(excerpt, str) or not excerpt:
                continue
            yield entry.get("location"), item


def open_for_actor(conn, session_id, actor_id):
    seen = set()
    opened = {}
    for location, item in _items(read(conn, session_id, actor_id, commitments=True)):
        if item["kind"] != "commitment":
            continue
        detail = _commitment(item)
        key = detail["id"]
        if key not in seen and detail["status"] == "open":
            opened[key] = {**item, "commitment": detail, "location": location}
        seen.add(key)
    return opened


def recall(conn, session_id, actor_id, query, location="", *, max_chars=MAX_RECALL_CHARS):
    query = unicodedata.normalize("NFKC", query[:1500]).casefold()
    terms = search_terms(query)
    asks_about_promises = bool(COMMITMENT_QUERY.search(query))
    ranked = []
    seen = set()
    for item in open_for_actor(conn, session_id, actor_id).values():
        detail = item["commitment"]
        cue = " ".join((item["excerpt"], detail.get("recipient", ""), detail.get("trigger", "")))
        matches = len(terms & search_terms(unicodedata.normalize("NFKC", cue).casefold()))
        same_location = bool(location and item["location"] == location)
        if asks_about_promises or matches or same_location:
            ranked.append(((asks_about_promises, matches, True, same_location),
                           {key: value for key, value in item.items() if key != "location"}))
    for origin, item in _items(read(conn, session_id, actor_id)):
        if item["kind"] == "observation":
            excerpt = item["excerpt"]
            if excerpt in seen:
                continue
            seen.add(excerpt)
            matches = len(terms & search_terms(unicodedata.normalize("NFKC", excerpt).casefold()))
            same_location = bool(location and origin == location)
            if matches or same_location:
                ranked.append(((False, matches, False, same_location), item))
    ranked.sort(key=lambda candidate: candidate[0], reverse=True)
    memories = []
    chars = 0
    for _, item in ranked:
        cost = len(json.dumps(item, ensure_ascii=False, separators=(",", ":")))
        if chars + cost <= max_chars:
            memories.append(item)
            chars += cost
        if len(memories) == MAX_RECALL:
            break
    return memories


def commit(conn, session_id, entries, decision_id, message_id, revision, stamp):
    conn.executemany(
        "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) "
        "VALUES(?,?,?,'confirmed_turn',?,?,?)",
        [(session_id, EVENT, actor_id, json.dumps({**payload, "decision_id": decision_id, "message_id": message_id},
          ensure_ascii=False), revision, stamp) for actor_id, payload in entries.items()],
    )


def carry_forward(conn, source_session, new_session, through, revision):
    rows = read(conn, source_session, through=through)
    conn.executemany(
        "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) "
        "VALUES(?,?,?,'campaign_continuation',?,?,?)",
        [(new_session, EVENT, row["actor"], json.dumps({key: value for key, value in json.loads(row["payload_json"]).items()
          if key not in {"message_id", "decision_id"}}, ensure_ascii=False), revision, row["created_at"])
         for row in reversed(rows)],
    )
