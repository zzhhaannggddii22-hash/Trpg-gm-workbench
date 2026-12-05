from fastapi import HTTPException

from test_gm_runtime import AUTH, appmod, client, isolated_database, make_conversation


def test_rebuild_replaces_recap_only_after_every_batch_succeeds(monkeypatch):
    conversation_id = make_conversation()
    session_id = appmod.ensure_gm_session(conversation_id)["id"]
    stamp = appmod.now_iso()
    with appmod.db_connect() as conn:
        conn.executemany(
            "INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
            [(conversation_id, "user", f"对话 {index}", stamp) for index in range(65)],
        )
        end = conn.execute("SELECT MAX(id) FROM messages WHERE conversation_id=?",
                           (conversation_id,)).fetchone()[0]
        conn.execute(
            "INSERT INTO gm_summaries(session_id,through_message_id,summary_text,summary_kind,created_at) VALUES(?,?,?,?,?)",
            (session_id, end, "旧总结", "player_recap", stamp),
        )
    monkeypatch.setattr(appmod.workspace_views, "recap_configured", lambda: True)
    fail = True
    batches = []

    async def generate(draft, rows, **kwargs):
        batches.append((draft["text"], len(rows)))
        if len(rows) == 5:
            if fail:
                raise HTTPException(502, "模型暂时不可用")
            with appmod.db_connect() as conn:
                conn.execute("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
                             (conversation_id, "assistant", "重建期间新增一条消息", stamp))
            return "全量总结", rows[-1]["id"]
        return "首批总结", rows[-1]["id"]

    monkeypatch.setattr(appmod.workspace_views, "generate_recap", generate)
    path = f"/api/gm/workspace/{conversation_id}/recap"
    assert client.post(path, headers=AUTH).json()["text"] == "旧总结"
    assert not batches
    assert client.post(path + "?rebuild=true", headers=AUTH).status_code == 502
    assert client.get(path, headers=AUTH).json()["text"] == "旧总结"
    assert batches == [("", 60), ("首批总结", 5)]
    fail = False
    rebuilt = client.post(path + "?rebuild=true", headers=AUTH).json()
    assert rebuilt["text"] == "全量总结"
    assert rebuilt["through_message_id"] == end
    assert rebuilt["pending_messages"] == 1
    assert batches[2:] == batches[:2]
