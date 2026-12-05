import json

from test_gm_runtime import AUTH, appmod, client, isolated_database, make_conversation


def test_runtime_resource_only_turn_is_anchored_and_survives_archive():
    conversation = make_conversation()
    session = appmod.ensure_gm_session(conversation)["id"]
    assert client.post(f"/api/gm/sessions/{session}/systems/daggerheart/test-bind", headers=AUTH).is_success
    with appmod.db_connect() as conn:
        state = json.loads(conn.execute("SELECT state_json FROM gm_system_states WHERE session_id=?",
                                        (session,)).fetchone()[0])
        state["damage_targets"]["test_pc"] = {
            "target_id": "test_pc", "kind": "pc", "hp_marked": 0, "hp_max": 6,
            "major_threshold": 6, "severe_threshold": 12, "armor_slots": 0,
        }
        conn.execute("UPDATE gm_system_states SET state_json=? WHERE session_id=?", (json.dumps(state), session))
    message = client.post(f"/api/conversations/{conversation}/messages", headers=AUTH,
                          json={"role": "user", "content": "使用能力，标记压力"}).json()["message_id"]
    operation = {"operation": "mark_stress", "operation_id": "stress-only", "expected_state_revision": 0,
                 "input": {"character_id": "test_pc", "amount": 1}}
    url = f"/api/gm/sessions/{session}/systems/daggerheart/operations"
    first = client.post(url, headers=AUTH, json=operation)
    assert first.is_success, first.text
    assert client.post(url, headers=AUTH, json=operation).json()["status"] == "replayed"
    conversation_url = f"/api/conversations/{conversation}"
    cards = client.get(conversation_url, headers=AUTH).json()["resource_cards"]
    assert len(cards) == 1 and cards[0]["message_id"] == message
    assert cards[0]["changes"] == [
        {"owner": "测试角色", "label": "压力", "before": 0, "after": 1, "delta": 1, "tone": "cost"}
    ]
    archive = client.get(conversation_url + "/archive", headers=AUTH).json()
    new_id = client.post("/api/conversations/import", headers=AUTH, json=archive).json()["conversation_id"]
    restored = client.get(f"/api/conversations/{new_id}", headers=AUTH).json()
    assert restored["resource_cards"][0]["message_id"] == restored["messages"][0]["id"] != message


def test_resume_cards_use_latest_save_and_exclude_gm_directions():
    conversation = make_conversation()
    session = appmod.ensure_gm_session(conversation)["id"]
    campaign = "Daggerheart_The_Unfinished_Journey"
    bound = client.post(f"/api/gm/sessions/{session}/campaign-bind", headers=AUTH,
                        json={"campaign_id": campaign})
    assert bound.is_success
    url = "/api/conversations?resume=true"
    assert client.get(url, headers=AUTH).json()["data"][0]["resume"]["saved_at"] is None
    for pending in ("旧行动", "等看守回话"):
        appmod.append_gm_event(session, "campaign_session_saved", "gm", "confirmed_turn",
                               {"campaign_id": campaign, "scene": {"location_name": "旧渡口"},
                                "pending_actions": [pending], "possible_directions": ["GM-only direction"]})
    response = client.get(url, headers=AUTH)
    card = response.json()["data"][0]["resume"]
    assert card["saved_at"] and card["scene"] == "旧渡口"
    assert card["pending_actions"] == ["等看守回话"]
    assert "GM-only direction" not in response.text


def test_continue_campaign_rejects_unsaved_changes_and_already_confirmed_checks():
    conversation = make_conversation()
    session = appmod.ensure_gm_session(conversation)["id"]
    campaign = "Daggerheart_The_Unfinished_Journey"
    assert client.post(f"/api/gm/sessions/{session}/campaign-bind", headers=AUTH,
                       json={"campaign_id": campaign}).is_success
    assert appmod._initialize_campaign_quick_state(session, start_authorized=True)["initialized"]
    revision = appmod.ensure_gm_session(conversation)["state_revision"]
    messages_url = f"/api/conversations/{conversation}/messages"
    next_url = f"/api/conversations/{conversation}/continue-campaign"
    decision = appmod.append_gm_event(session, appmod.gm_turn.EVENT, "gm", "test",
                                      {"pending": {"wait": "roll"}}, revision)
    appmod.append_gm_event(session, appmod.campaign_checks.EVENT, "player", "test",
                           {"decision_id": decision}, revision)
    saved_message = client.post(messages_url, headers=AUTH, json={"role": "assistant", "content": "本场已保存。"})
    save_id = appmod.append_gm_event(
        session, "campaign_session_saved", "gm", "test",
        {"campaign_id": campaign, "message_id": saved_message.json()["message_id"]}, revision,
    )
    body = {"save_id": save_id}
    for role, content in [("user", "初始化会话"), ("assistant", "预检完成。")]:
        assert client.post(messages_url, headers=AUTH, json={"role": role, "content": content}).is_success
    response = client.post(next_url, headers=AUTH, json=body)
    assert response.status_code == 409 and "等待裁定" in response.json()["detail"]
    assert client.post(messages_url, headers=AUTH, json={"role": "user", "content": "我尝试开门。"}).is_success
    response = client.post(next_url, headers=AUTH, json=body)
    assert response.status_code == 409 and "保存后还有新消息" in response.json()["detail"]
    assert len(client.get("/api/conversations", headers=AUTH).json()["data"]) == 1
