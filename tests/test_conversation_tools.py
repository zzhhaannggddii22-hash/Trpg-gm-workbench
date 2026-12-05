from html.parser import HTMLParser

from test_gm_runtime import AUTH, appmod, client, isolated_database, make_conversation


def bind(conversation_id, campaign):
    session_id = appmod.ensure_gm_session(conversation_id)["id"]
    client.post(f"/api/gm/sessions/{session_id}/campaign-bind", headers=AUTH,
                json={"campaign_id": campaign}).raise_for_status()
    return session_id


def post_message(conversation_id, content, role="user"):
    response = client.post(f"/api/conversations/{conversation_id}/messages", headers=AUTH,
                           json={"role": role, "content": content})
    return response.json()["message_id"]


def test_chat_css_and_external_roll_stylesheet_are_inside_document_head():
    class HeadStyles(HTMLParser):
        def __init__(self):
            super().__init__()
            self.in_head = False
            self.in_style = False
            self.styles = []
            self.head_stylesheets = set()
            self.bodies = 0

        def handle_starttag(self, tag, attrs):
            if tag == "head":
                self.in_head = True
            elif tag == "style":
                self.in_style = True
                assert self.in_head
            elif tag == "body":
                self.bodies += 1
            elif tag == "link" and self.in_head:
                attrs = dict(attrs)
                if attrs.get("rel") == "stylesheet":
                    self.head_stylesheets.add(attrs.get("href"))

        def handle_endtag(self, tag):
            if tag == "head":
                self.in_head = False
            elif tag == "style":
                self.in_style = False

        def handle_data(self, data):
            if self.in_style:
                self.styles.append(data)

    page = client.get("/")
    assert page.is_success
    parser = HeadStyles()
    parser.feed(page.text)
    assert parser.bodies == 1
    assert "/trpg-roll-chat.css" in parser.head_stylesheets
    stylesheet = "\n".join(parser.styles)
    for selector in (".bubble .message-table{", ".message-visual{", ".workspace-journal{", ".composer-actions{"):
        assert selector in stylesheet


def test_campaign_search_includes_linked_sessions_and_only_campaign_messages():
    campaign = "Daggerheart_The_Unfinished_Journey"
    first, second, unrelated = (make_conversation() for _ in range(3))
    post_message(first, "钥匙 prebinding")
    bind(first, campaign)
    bind(second, campaign)
    a = post_message(first, "我从钥匙盒里拿出 Copper Key。")
    b = post_message(second, "看守带走了钥匙。", role="assistant")
    post_message(unrelated, "另一场的钥匙")
    post_message(second, "诊断演示。" + appmod.TEST_DIAGNOSTIC_SEPARATOR +
                 "这里只列实际装配、门禁和工具记录：钥匙", role="assistant")
    path = f"/api/conversations/{first}/campaign-search"
    matches = client.get(path, headers=AUTH, params={"q": "钥匙"}).json()["results"]
    assert [item["id"] for item in matches] == [b, a]
    assert [item["conversation_id"] for item in matches] == [second, first]
    assert matches[0]["match"] == "钥匙" and matches[0]["title"]
    assert client.get(path, headers=AUTH, params={"q": "copper key"}).json()["results"][0]["match"] == "Copper Key"
    assert client.get(f"/api/conversations/{unrelated}/campaign-search", headers=AUTH,
                      params={"q": "钥匙"}).status_code == 409


def test_test_mode_records_checks_and_persists_only_in_test_sessions(monkeypatch):
    events = []

    class DiagnosticQueue:
        def handle(self, record):
            events.append(record.diagnostic)

    async def ready(_authorization):
        return {"ready": True, "sources": [{}], "missing": []}

    monkeypatch.setattr(appmod, "gm_status", ready)
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://example.test/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fixture")
    monkeypatch.setattr(appmod.app.state, "gm_diagnostics", DiagnosticQueue(), raising=False)
    sandbox = make_conversation()
    campaign = make_conversation()
    bind(campaign, "Daggerheart_The_Unfinished_Journey")
    assert client.patch(f"/api/conversations/{campaign}/test-mode", headers=AUTH,
                        json={"enabled": True}).status_code == 409
    conversation_url = f"/api/conversations/{sandbox}"
    path = conversation_url + "/test-mode"
    assert client.patch(path, headers=AUTH, json={"enabled": True}).json() == {
        "enabled": True, "gm_ready": True, "available_sources": 1, "missing_sources": 0,
        "upstream_configured": True, "diagnostics_available": True,
    }
    assert client.get(conversation_url, headers=AUTH).json()["turn_tools"]["test_mode"] is True
    assert client.patch(path, headers=AUTH, json={"enabled": False}).json()["enabled"] is False
    assert not client.get(conversation_url, headers=AUTH).json()["turn_tools"].get("test_mode")
    assert [event["event"] for event in events] == ["gm_test_mode_checked", "gm_test_mode_ended"]
    assert all(event["conversation_id"] == sandbox for event in events)
    assert events[0]["available_sources"] == 1


def test_pending_action_and_correction_receipt_follow_the_session():
    conversation_id = make_conversation()
    sid = bind(conversation_id, "Daggerheart_The_Unfinished_Journey")
    message_id = post_message(conversation_id, "先等我确认是否要过去。", role="assistant")
    state = f"/api/gm/sessions/{sid}/state"
    response = client.patch(state, headers=AUTH, json={"expected_revision": 0, "state": {
        "campaign_world": {"reason": "桌上已确认", "events": {
            "entry": {"kind": "player_action", "description": "角色打开门。"},
        }},
    }})
    assert response.is_success, response.text
    revision = response.json()["state_revision"]
    appmod.append_gm_event(sid, appmod.gm_turn.EVENT, "gm", "model_adjudication", {
        "pending": {"wait": "roll", "prompt": "请给出骰面。", "actions": [{"quote": "翻过栏杆"}],
                    "roll_request": {"name": "敏捷"}, "private": "private-plan"},
    }, revision)
    conversation_url = f"/api/conversations/{conversation_id}"
    pending = client.get(conversation_url, headers=AUTH).json()["turn_tools"]["pending"]
    assert pending == {"wait": "roll", "prompt": "请给出骰面。", "actions": ["翻过栏杆"], "roll_name": "敏捷"}
    path = state + "/rollback"
    preview = client.get(path, headers=AUTH).json()
    assert preview["expected_revision"] == revision and preview["world_record_count"] == 1
    body = {"expected_revision": revision, "reason": "角色没有打开门。"}
    assert client.post(path, headers=AUTH, json={**body, "event_id": preview["event_id"] + 1}).status_code == 409
    assert client.post(path, headers=AUTH, json={**body, "event_id": preview["event_id"]}).is_success
    assert client.get(path, headers=AUTH).status_code == 409
    assert client.get(conversation_url, headers=AUTH).json()["turn_tools"]["corrections"] == [
        {"message_id": message_id, "reason": body["reason"]},
    ]
