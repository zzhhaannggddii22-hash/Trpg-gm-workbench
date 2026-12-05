import json

from test_gm_runtime import AUTH, appmod, client, isolated_database


BASE = "/api/workbench"


def test_triangle_rules_library_exposes_only_player_reference():
    route = f"{BASE}/rules/triangle_agency"
    response = client.get(f"{route}/search", headers=AUTH, params={"q": "花QA凑三个3会不会三重升华"})
    assert response.is_success
    hit = response.json()["results"][0]
    assert "稳定性" in hit["excerpt"]
    assert hit["path"].startswith("Rule_Reference/Player_Desk/")
    assert client.get(f"{route}/document", headers=AUTH, params={"path": hit["path"]}).is_success
    assert client.get(f"{route}/document", headers=AUTH, params={
        "path": "Rule_Reference/02_PLAYWALL_UNLOCK_AND_INTERMISSION_PROTOCOL.md"
    }).status_code == 404


def test_campaign_cards_share_the_rules_pool_and_survive_deletion():
    assert client.get(f"{BASE}/rules").status_code == 401
    campaign = client.post(f"{BASE}/campaigns", headers=AUTH,
                           json={"title": "Test draft", "system_id": "daggerheart", "summary": "First session"})
    assert campaign.status_code == 201, campaign.text
    campaign_id = campaign.json()["id"]
    path = f"{BASE}/campaigns/{campaign_id}"
    card = client.post(f"{path}/cards", headers=AUTH,
                       json={"name": "Keeper", "kind": "npc", "profile": "## Goal\nProtect the ledger."})
    assert card.status_code == 201, card.text
    card_id = card.json()["id"]
    pool = f"{BASE}/rules/daggerheart/cards"
    assert client.get(pool, headers=AUTH).json()["cards"][0]["id"] == card_id
    assert client.delete(f"{pool}/{card_id}", headers=AUTH).status_code == 409
    assert client.put(path, headers=AUTH, json={"title": "New title", "system_id": "mothership"}).status_code == 409

    other = client.post(f"{BASE}/campaigns", headers=AUTH,
                        json={"title": "Other", "system_id": "mothership"}).json()["id"]
    assert client.put(f"{BASE}/campaigns/{other}/cards/{card_id}", headers=AUTH).status_code == 404

    card_path = f"{path}/cards/{card_id}"
    assert client.put(f"{card_path}/l3", headers=AUTH, json={"loaded": True}).status_code == 204
    attached = client.get(path, headers=AUTH).json()["cards"][0]
    assert attached["l3"] == 1 and attached["cast_id"] is None
    edit = {"name": "Keeper", "kind": "pc", "profile": "Updated profile"}
    assert client.put(f"{pool}/{card_id}", headers=AUTH, json=edit).status_code == 409
    assert client.delete(path, headers=AUTH).status_code == 204
    assert client.put(f"{pool}/{card_id}", headers=AUTH, json=edit).status_code == 200
    assert client.delete(f"{pool}/{card_id}", headers=AUTH).status_code == 204


def test_authoring_conversations_load_their_workflow_on_followup():
    create_path = f"{BASE}/authoring-conversations"
    response = client.post(create_path, headers=AUTH,
                           json={"system_id": "daggerheart", "workflow": "character_creation"})
    assert response.status_code == 201, response.text
    conversation = response.json()["id"]
    _, report = appmod.build_gm_context(conversation, [{"role": "user", "content": "继续，选第二项"}])
    assert report["context_route"]["profile"] == "character_creation"
    assert any(item["path"] == "Systems/Daggerheart/AUTHORING.md" and item["loaded"] for item in report["sources"])

    card = client.post(f"{BASE}/rules/daggerheart/cards", headers=AUTH,
                       json={"name": "Keeper", "kind": "pc", "profile": "EDITABLE_PROFILE_123"}).json()["id"]
    response = client.post(create_path, headers=AUTH, json={
        "system_id": "daggerheart", "workflow": "character_card", "card_id": card,
    })
    assert response.status_code == 201, response.text
    conversation = response.json()["id"]
    payload = client.get(f"/api/conversations/{conversation}", headers=AUTH).json()
    assert payload["turn_tools"]["authoring_workflow"] == "character_card"
    messages, report = appmod.build_gm_context(conversation, [{"role": "user", "content": "刷新"}])
    assert report["context_route"]["profile"] == "character_card"
    assert "EDITABLE_PROFILE_123" in json.dumps(messages)
    assert any(item["path"].endswith("/Templates/CHARACTER_CARD_DISPLAY_STANDARD.md") and item["loaded"]
               for item in report["sources"])


def test_attached_l3_cards_only_load_for_the_selected_registered_actor():
    campaign = "Daggerheart_The_Unfinished_Journey"
    path = f"{BASE}/campaigns/{campaign}"
    details = client.get(path, headers=AUTH).json()
    first, second = details["cast"][:2]
    card_id = client.post(f"{path}/cards", headers=AUTH,
                          json={"name": "Actor profile", "kind": "npc", "profile": "Private cue"}).json()["id"]
    l3_path = f"{path}/cards/{card_id}/l3"
    assert client.put(l3_path, headers=AUTH, json={"loaded": True, "cast_id": "unknown"}).status_code == 400
    assert client.put(l3_path, headers=AUTH, json={"loaded": True, "cast_id": first["id"]}).status_code == 204
    with appmod.db_connect() as conn:
        result = appmod.workbench_library.loaded_profiles(conn, campaign)
        assert set(result) == {first["id"]} and second["id"] not in result
        assert result[first["id"]]["profile"] == "Private cue"
    assert client.put(l3_path, headers=AUTH, json={"loaded": False}).status_code == 204
    with appmod.db_connect() as conn:
        assert appmod.workbench_library.loaded_profiles(conn, campaign) == {}
