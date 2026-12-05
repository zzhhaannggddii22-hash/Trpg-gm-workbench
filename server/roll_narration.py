"""Run one tool-free GM continuation for a finalized player check."""

import json

import httpx
from fastapi import HTTPException


TURN_PREFIX = "roll-narration:"


def _summary(view):
    return {field: view[field] for field in ("action", "outcome", "metrics", "resource_changes") if field in view}


class RollNarrator:
    def __init__(self, db_connect, claim_turn, finish_turn, stream, config, now):
        self.db_connect = db_connect
        self.claim_turn = claim_turn
        self.finish_turn = finish_turn
        self.stream = stream
        self.config = config
        self.now = now
        self.partial_text = {}

    def start(self, tasks, session_id, offer_id, revision, summary):
        config = self.config()
        if not config:
            return
        key = TURN_PREFIX + offer_id
        with self.db_connect() as conn:
            session = conn.execute("SELECT conversation_id FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
            event = conn.execute(
                "SELECT payload_json FROM gm_events WHERE session_id=? AND idempotency_key=?",
                (session_id, f"daggerheart:{session_id}:{offer_id}"),
            ).fetchone()
            if not session or not event:
                return
            anchor = json.loads(event["payload_json"]).get("message_id")
            dialogue = conn.execute(
                "SELECT role,content FROM messages WHERE conversation_id=? AND role IN ('user','assistant') "
                "AND (? IS NULL OR id<=?) ORDER BY id DESC LIMIT 6",
                (session["conversation_id"], anchor, anchor),
            ).fetchall()
        try:
            turn, replay = self.claim_turn(session["conversation_id"], session_id, key, {
                "kind": "roll_narration", "offer": offer_id, "revision": revision,
            })
        except HTTPException as exc:
            if exc.status_code == 409:
                return self.read(session_id, offer_id)["status"]
            raise
        if not replay:
            tasks.add_task(self.generate, turn, key, config, [_summary(view) for view in summary], dialogue)
        return "completed" if replay else "processing"

    async def generate(self, turn, key, config, summary, dialogue):
        base, token, mode, model, effort = config
        messages = [{"role": "system", "content": (
            "你是这张匕首心测试桌的 GM。用简短中文叙述已结算行动的眼前后果。"
            "采用服务端给出的判定与资源变化。保留所有未公开的难度。"
            "不要替玩家选择能力、再掷骰、扣除资源或决定下一步行动。"
        )}]
        messages.extend({"role": row["role"], "content": row["content"][-700:]} for row in reversed(dialogue))
        messages.append({"role": "user", "content": "已结算检定 " + json.dumps(summary, ensure_ascii=False)})
        if mode == "responses":
            url = base + "/responses"
            payload = {"model": model, "input": messages, "tool_choice": "none", "store": False}
            if effort:
                payload["reasoning"] = {"effort": effort}
        else:
            url = base + "/chat/completions"
            payload = {"model": model, "messages": messages, "tool_choice": "none"}
            if effort:
                payload["reasoning_effort"] = effort
        turn_id = turn["id"]
        chunks = []

        async def on_delta(delta):
            chunks.append(delta)
            self.partial_text[turn_id] = "".join(chunks)

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(120, connect=20)) as client:
                result = await self.stream(client, url, {"Authorization": f"Bearer {token}"}, payload, on_delta)
            answer = "".join(chunks).strip()
            if not answer:
                raise ValueError("No narration text")
            self.finish_turn(turn_id, turn["conversation_id"], turn["session_id"], answer, {
                "rounds": 1, "upstream_calls": 1, "tool_calls": [],
                "provider_usage": [result["usage"]] if isinstance(result.get("usage"), dict) else [],
                "delivery_mode": "roll_narration",
            }, f"{turn['session_id']}:{key}")
        except Exception:
            with self.db_connect() as conn:
                conn.execute("UPDATE gm_turns SET status='failed_retryable',error_text=?,updated_at=? WHERE id=?",
                             ("GM 续叙未完成。", self.now(), turn_id))
        finally:
            self.partial_text.pop(turn_id, None)

    def read(self, session_id, offer_id):
        with self.db_connect() as conn:
            turn = conn.execute(
                "SELECT id,status,response_json FROM gm_turns WHERE session_id=? AND client_turn_key=?",
                (session_id, TURN_PREFIX + offer_id),
            ).fetchone()
        if not turn:
            return {"status": "unavailable"}
        if turn["status"] == "completed":
            text = json.loads(turn["response_json"])["choices"][0]["message"]["content"]
        else:
            text = self.partial_text.get(turn["id"], "")
        return {"status": turn["status"], "text": text}
