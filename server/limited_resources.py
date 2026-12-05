"""Player-facing limited-use counters stored with the workspace."""

import json
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator


NOTE_TYPE = "resource"


class Counter(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    owner: str = Field(min_length=1, max_length=100)
    kind: Literal["ability", "item"]
    recovery: Literal["session", "long_rest", "manual"]
    remaining: int = Field(strict=True, ge=0, le=999)
    maximum: int = Field(strict=True, ge=1, le=999)
    detail: str = Field(default="", max_length=400)

    @field_validator("name", "owner", "detail", mode="before")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def check_remaining(self):
        if self.remaining > self.maximum:
            raise ValueError("剩余次数不能超过上限。")
        return self


class Change(BaseModel):
    expected_revision: int = Field(strict=True, ge=0)
    action: Literal["save", "delete", "long_rest"]
    counter_id: str | None = Field(default=None, max_length=120)
    counter: Counter | None = None


def templates(campaign_id, root):
    if not isinstance(campaign_id, str):
        return {}
    folder = (root / campaign_id).resolve()
    if folder.parent != root.resolve():
        return {}
    path = (folder / "PLAYER_LIMITED_RESOURCES.json").resolve()
    if path.parent != folder:
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    result = {}
    for key, payload in list(data.items())[:100]:
        if not key or len(key) > 100:
            continue
        try:
            result["template:" + key] = Counter.model_validate(payload).model_dump()
        except ValidationError:
            continue
    return result


def _records(conn, session_id):
    records = {}
    for row in conn.execute(
        "SELECT id,note_json FROM gm_workspace_notes WHERE session_id=? AND note_type=? ORDER BY created_at,id",
        (session_id, NOTE_TYPE)
    ):
        try:
            payload = json.loads(row["note_json"])
            counter = Counter.model_validate(payload).model_dump()
        except (TypeError, ValueError):
            continue
        key = payload.get("template_id")
        if not isinstance(key, str) or not key.startswith("template:"):
            key = row["id"]
        records[key] = (row["id"], counter)
    return records


def read(conn, session_id, defaults):
    records = _records(conn, session_id)
    values = {**defaults, **{key: value for key, (_, value) in records.items()}}
    return [{"id": key, **value, "preset": key in defaults} for key, value in values.items()]


def _save(conn, session_id, row_id, key, value, stamp):
    payload = dict(value)
    if key.startswith("template:"):
        payload["template_id"] = key
    conn.execute(
        "INSERT INTO gm_workspace_notes(id,session_id,note_type,note_json,created_at,updated_at) "
        "VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET note_json=excluded.note_json,updated_at=excluded.updated_at",
        (row_id, session_id, NOTE_TYPE, json.dumps(payload, ensure_ascii=False), stamp, stamp),
    )


def change(conn, session, defaults, body, stamp, new_id):
    session_id = session["id"]
    revision = int(session["workspace_revision"])
    if revision != body.expected_revision:
        raise HTTPException(409, "资源记录已更新，请刷新后再试。")
    records = _records(conn, session_id)
    key = body.counter_id
    if body.action == "long_rest":
        for counter in read(conn, session_id, defaults):
            if counter["recovery"] != "long_rest" or counter["remaining"] == counter["maximum"]:
                continue
            key = counter["id"]
            row_id = records[key][0] if key in records else new_id()
            value = Counter.model_validate({**counter, "remaining": counter["maximum"]}).model_dump()
            _save(conn, session_id, row_id, key, value, stamp)
    elif body.action == "delete":
        if key in defaults:
            raise HTTPException(400, "预设资源可以编辑。")
        if key not in records:
            raise HTTPException(404, "找不到这项资源。")
        conn.execute("DELETE FROM gm_workspace_notes WHERE id=?", (records[key][0],))
    else:
        if body.counter is None:
            raise HTTPException(400, "请填写资源资料。")
        if key and key not in records and key not in defaults:
            raise HTTPException(404, "找不到这项资源。")
        if not key and len(records) >= 200:
            raise HTTPException(409, "此会话最多可记录 200 项资源。")
        row_id = records[key][0] if key in records else new_id()
        _save(conn, session_id, row_id, key or row_id, body.counter.model_dump(), stamp)
    conn.execute("UPDATE gm_sessions SET workspace_revision=?,updated_at=? WHERE id=?",
                 (revision + 1, stamp, session_id))


def continue_session(conn, previous_id, next_id, stamp, new_id):
    for key, (_, counter) in _records(conn, previous_id).items():
        if counter["recovery"] == "session":
            counter["remaining"] = counter["maximum"]
        _save(conn, next_id, new_id(), key, counter, stamp)


def start_session(conn, session_id, stamp):
    refreshed = False
    for key, (row_id, counter) in _records(conn, session_id).items():
        if counter["recovery"] == "session" and counter["remaining"] != counter["maximum"]:
            counter["remaining"] = counter["maximum"]
            _save(conn, session_id, row_id, key, counter, stamp)
            refreshed = True
    if refreshed:
        conn.execute("UPDATE gm_sessions SET workspace_revision=workspace_revision+1 WHERE id=?", (session_id,))
