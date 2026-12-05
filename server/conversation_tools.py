"""Player-facing search and turn status for the chat client."""

import json
import re


REISSUE_CHECK = "请按本战役规则重新发起上一次检定。"


def search_campaign(conn, campaign_id, query, history_scope, message_content):
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    related = conn.execute(
        "SELECT id,conversation_id,mode FROM gm_sessions WHERE mode='campaign' "
        "AND json_extract(binding_json,'$.campaign_id')=?", (campaign_id,),
    ).fetchall()
    scopes = {row["conversation_id"]: history_scope(conn, row) for row in related}

    def match(conversation_id, message_id, created_at, role, content):
        minimum, since = scopes.get(conversation_id, (None, None))
        if minimum is None or message_id <= minimum or created_at <= since:
            return 0
        return int(bool(pattern.search(message_content({"role": role, "content": content}))))

    conn.create_function("campaign_message_match", 5, match)
    rows = conn.execute(
        "SELECT m.id,m.conversation_id,m.role,m.content,m.created_at FROM messages m "
        "JOIN gm_sessions s ON s.conversation_id=m.conversation_id "
        "WHERE s.mode='campaign' AND json_extract(s.binding_json,'$.campaign_id')=? "
        "AND m.role IN ('user','assistant') "
        "AND campaign_message_match(m.conversation_id,m.id,m.created_at,m.role,m.content) "
        "ORDER BY m.id DESC LIMIT 121", (campaign_id,),
    ).fetchall()
    results = []
    for row in rows[:120]:
        content = message_content(row)
        hit = pattern.search(content)
        start, end = max(0, hit.start() - 85), min(len(content), hit.end() + 150)
        results.append({
            "id": row["id"], "conversation_id": row["conversation_id"],
            "role": row["role"], "created_at": row["created_at"],
            "before": ("…" if start else "") + content[start:hit.start()],
            "match": hit.group(),
            "after": content[hit.end():end] + ("…" if end < len(content) else ""),
        })
    return results, len(rows) > 120


def pending_view(decision):
    if not decision:
        return None
    pending = json.loads(decision["payload_json"]).get("pending")
    if not isinstance(pending, dict) or not isinstance(pending.get("prompt"), str):
        return None
    actions = pending.get("actions", [])
    roll = pending.get("roll_request") or {}
    return {
        "wait": pending.get("wait"),
        "prompt": pending["prompt"],
        "actions": [item["quote"] for item in actions if isinstance(item, dict)
                    and isinstance(item.get("quote"), str)],
        "roll_name": roll.get("name"),
    }


def correction_notes(conn, session_id):
    rows = conn.execute(
        "SELECT payload_json FROM gm_events WHERE session_id=? "
        "AND event_type='campaign_state_rolled_back' ORDER BY id ", (session_id,),
    )
    return [{"message_id": item.get("message_id"), "reason": item["reason"]}
            for row in rows if (item := json.loads(row["payload_json"]))
            and isinstance(item.get("reason"), str)]
