import json

import pytest

from test_gm_runtime import AUTH, appmod, client, isolated_database, make_conversation


@pytest.mark.parametrize("structured", [True, False])
def test_live_gm_registers_only_delivered_evidence_and_links_it_after_archive(monkeypatch, structured):
    conversation_id = make_conversation()
    session_id = appmod.ensure_gm_session(conversation_id)["id"]
    campaign = "Daggerheart_The_Unfinished_Journey"
    assert client.post(f"/api/gm/sessions/{session_id}/campaign-bind", headers=AUTH,
                       json={"campaign_id": campaign}).is_success
    assert appmod._initialize_campaign_quick_state(session_id, start_authorized=True)["initialized"]
    evidence = "看守答应等到潮水退去再捎信。"
    task = {"kind": "task", "title": "等看守的回信",
            "status": "waiting", "excerpt": evidence}
    clue = {"kind": "clue", "title": "未呈现的线索",
            "status": "confirmed", "excerpt": "暗门确实位于桥下的壁龛。"}
    requests = []
    player_text = "调查石道，并登记这里确认的任务。"

    async def upstream(_client, _url, **kwargs):
        body = kwargs["json"]
        requests.append(body)
        first = len(requests) == 1
        if structured:
            name = appmod.gm_turn.PLAN
            arguments = {"intent": "action", "goal": "查看石道", "npc_ids": [], "actions": [{"quote": "调查石道"}],
                         "outcome": {"scene_changed": False, "actions": [{"action": 1, "outcome": "completed", "narration": evidence,
                                                   "ruling": "询问看守"}], "journal": [task, clue]}}
        elif first:
            name, arguments = "stage_campaign_journal", {"entries": [task, clue]}
        else:
            return appmod.httpx.Response(200, json={"output_text": evidence})
        assert name in {tool["name"] for tool in body["tools"]}
        return appmod.httpx.Response(200, json={"output": [{
            "type": "function_call", "call_id": f"journal-{len(requests)}", "name": name,
            "arguments": json.dumps(arguments),
        }]})

    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", structured)
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fake")
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    conversation_url = f"/api/conversations/{conversation_id}"
    message = client.post(conversation_url + "/messages", headers=AUTH,
                          json={"role": "user", "content": player_text}).json()
    headers = {**AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": str(message["message_id"])}
    body = {"conversation_id": conversation_id, "messages": []}
    response = client.post("/v1/chat/completions", headers=headers, json=body)
    assert response.is_success, response.text
    assert response.json()["trpg_runtime"]["campaign_journal_items"] == 1
    assert client.post("/v1/chat/completions", headers=headers, json=body).is_success
    assert len(requests) == (1 if structured else 2)

    def journal(cid):
        return client.get(f"/api/gm/workspace/{cid}", headers=AUTH).json()["journal"]

    entries = journal(conversation_id)
    assert [item["title"] for item in entries] == [task["title"]]
    assert entries[0]["status"] == "waiting"
    archive = client.get(conversation_url + "/archive", headers=AUTH).json()
    new_id = client.post("/api/conversations/import", headers=AUTH, json=archive).json()["conversation_id"]
    restored = client.get(f"/api/conversations/{new_id}", headers=AUTH).json()["messages"]
    assert journal(new_id)[0]["message_id"] == restored[-1]["id"] != entries[0]["message_id"]
