"""Player-facing search and turn status for the chat client."""

import json
import re


REISSUE_CHECK = "请按本战役规则重新发起上一次检定。"


def search_campaign(conn, campaign_id, query, history_scope, message_content):
    return search_messages(conn, [query], history_scope, message_content, campaign_id=campaign_id)


def search_terms(question):
    words = re.findall(r"[\u3400-\u9fff]+|[a-zA-Z0-9_-]+", question.casefold())
    terms = [question]
    for word in words:
        if re.fullmatch(r"[\u3400-\u9fff]+", word):
            terms.extend(word[i:i + 2] for i in range(len(word) - 1)
                         if word[i:i + 2] not in {"什么", "哪里", "怎么", "我们", "他们", "之前", "那个", "是否"})
        elif len(word) >= 2:
            terms.append(word)
    return list(dict.fromkeys(terms))[:24]


def search_messages(conn, terms, history_scope, message_content, *, campaign_id=None, conversation_id=None, limit=120):
    pattern = re.compile("|".join(re.escape(term) for term in terms), re.IGNORECASE)
    if campaign_id:
        clause = "s.mode='campaign' AND json_extract(s.binding_json,'$.campaign_id')=?"
        scope = campaign_id
    else:
        clause = "s.conversation_id=?"
        scope = conversation_id
    related = conn.execute(
        "SELECT s.id,s.conversation_id,s.mode FROM gm_sessions s WHERE " + clause, (scope,),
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
        "WHERE " + clause + " AND m.role IN ('user','assistant') "
        "AND campaign_message_match(m.conversation_id,m.id,m.created_at,m.role,m.content) "
        "ORDER BY m.id DESC LIMIT ?", (scope, limit + 1),
    ).fetchall()
    results = []
    for row in rows[:limit]:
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
    return results, len(rows) > limit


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
