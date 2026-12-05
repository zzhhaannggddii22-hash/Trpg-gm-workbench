"""Store and retrieve committed experiences for their explicitly named witnesses."""

import json
import unicodedata

from server.campaign_journal import search_terms


EVENT = "npc_experience_recorded"
MAX_RECALL = 3
MAX_RECALL_CHARS = 480


def from_narration(entries, narration, cast, location):
    by_actor = {}
    for entry in entries:
        if entry.excerpt not in narration:
            continue
        for actor_id in sorted(cast.intersection(entry.actor_ids)):
            payload = by_actor.setdefault(actor_id, {"location": location, "memories": []})
            memory = {"kind": entry.kind, "excerpt": entry.excerpt}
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


def read(conn, session_id, actor_id=None, *, through=None):
    rows = conn.execute(
        "SELECT e.actor,e.payload_json,e.created_at FROM gm_events e "
        "WHERE e.session_id=? AND e.event_type=? AND (? IS NULL OR e.actor=?) "
        "AND (? IS NULL OR e.id<?) AND e.id>COALESCE((SELECT MAX(id) FROM gm_events "
        "WHERE session_id=e.session_id AND event_type='campaign_bound'),0) "
        "AND NOT EXISTS (SELECT 1 FROM gm_events r WHERE r.session_id=e.session_id "
        "AND r.event_type='campaign_state_rolled_back' AND r.id>e.id "
        "AND json_extract(r.payload_json,'$.invalidated_decisions_from')<=json_extract(e.payload_json,'$.decision_id')) "
        "ORDER BY e.id DESC LIMIT ?",
        (session_id, EVENT, actor_id, actor_id, through, through, 100 if actor_id else 400),
    )
    return [dict(row) for row in rows]


def recall(conn, session_id, actor_id, query, location="", *, max_chars=MAX_RECALL_CHARS):
    terms = search_terms(unicodedata.normalize("NFKC", query[:1500]).casefold())
    ranked = []
    seen = set()
    for row in read(conn, session_id, actor_id):
        entry = json.loads(row["payload_json"])
        if not isinstance(entry, dict) or not isinstance(entry.get("memories"), list):
            continue
        for item in entry["memories"]:
            if not isinstance(item, dict) or item.get("kind") not in ("observation", "commitment"):
                continue
            excerpt = item.get("excerpt")
            if not isinstance(excerpt, str) or not excerpt:
                continue
            if excerpt in seen:
                continue
            seen.add(excerpt)
            matches = len(terms & search_terms(unicodedata.normalize("NFKC", excerpt).casefold()))
            same_location = bool(location and entry.get("location") == location)
            if matches or same_location:
                ranked.append(((matches, same_location, item["kind"] == "commitment"), item))
    ranked.sort(key=lambda candidate: candidate[0], reverse=True)
    memories = []
    chars = 0
    for _, item in ranked:
        cost = len(item["excerpt"]) + len(item["kind"])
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
