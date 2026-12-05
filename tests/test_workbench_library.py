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


def test_triangle_playwall_tracks_campaign_access_and_flags_spoilers(monkeypatch, tmp_path):
    from server import rules_desk, triangle_playwall

    campaign = "Test_Triangle"
    campaign_folder = tmp_path / "Campaigns" / campaign
    campaign_folder.mkdir(parents=True)
    (campaign_folder / "PLAYWALL_UNLOCK_LEDGER.md").write_text(
        "| Authorized Playwall documents | A3 |\n| Unmarked boxes | D4 |\n", encoding="utf-8",
    )
    monkeypatch.setattr(appmod, "_discover_campaigns", lambda: [
        {"id": campaign, "title": "Test campaign", "system_id": "triangle_agency"},
    ])
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", tmp_path)
    (tmp_path / "Systems" / "Triangle_Agency").mkdir(parents=True)
    for relative in appmod.GM_FILES.values():
        file = tmp_path / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()
    sections = triangle_playwall.parse_sections(
        f"<!-- source-file: 07_playwalled_documents/{triangle_playwall.BY_CODE['D4']['sections'][0]}.md -->\r\n"
        "# D4\r\n(TEST-SPOILER)\r\n"
        "<!-- source-file: private_example.md -->\r\nPRIVATE\r\n"
    )
    monkeypatch.setattr(triangle_playwall, "source_sections", lambda: sections)

    async def answer(question, sources, extract, role, unavailable):
        assert "(TEST-SPOILER)" in sources[0]["excerpt"]
        return {"answer": "Test answer", "sources": sources[:1]}

    monkeypatch.setattr(rules_desk, "answer_from_sources", answer)
    route = f"{BASE}/rules/triangle_agency"
    archive = f"{route}/playwall"
    initial = client.get(archive, headers=AUTH).json()
    assert len(initial["entries"]) == len({entry["code"] for entry in initial["entries"]}) == 206
    assert client.get(f"{archive}/document/D4", headers=AUTH).status_code == 403
    assert client.get(f"{archive}/document/D4", headers=AUTH, params={"scope": "missing"}).status_code == 404
    search = client.get(f"{route}/search", headers=AUTH, params={"q": "D4怎么用"}).json()
    hit = next(result for result in search["results"] if result.get("code") == "D4")
    assert hit["locked"] and "(TEST-SPOILER)" in hit["excerpt"] and "PRIVATE" not in hit["excerpt"]
    ask = {"question": "D4怎么用？"}
    assert client.post(f"{route}/ask", headers=AUTH, json=ask).json()["spoiler_codes"] == ["D4"]
    assert client.patch(archive, headers=AUTH, json={"unlocked": True, "code": "D4"}).json()["manual"] == ["D4"]
    assert "(TEST-SPOILER)" in client.get(f"{archive}/document/D4", headers=AUTH).json()["content"]
    assert client.post(f"{route}/ask", headers=AUTH, json=ask).json()["spoiler_codes"] == []

    conversation = client.post("/api/conversations", headers=AUTH, json={"title": "Ongoing campaign"}).json()["id"]
    appmod.ensure_gm_session(conversation)
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode='campaign', binding_json=?, state_json=? WHERE conversation_id=?",
                     (json.dumps({"campaign_id": campaign}), json.dumps({"playwall": {"unlocked_codes": ["g3"]}}),
                      conversation))
    scope = {"conversation_id": conversation}
    scoped = client.get(archive, headers=AUTH, params=scope).json()
    assert scoped["scope"] == campaign and scoped["manual"] == [] and scoped["earned"] == ["A3", "G3"]
    assert client.get(f"{archive}/document/D4", headers=AUTH, params=scope).status_code == 403
    assert len(client.patch(archive, headers=AUTH, params=scope, json={"unlocked": True}).json()["manual"]) == 206
    cleared = client.patch(archive, headers=AUTH, params=scope, json={"unlocked": False}).json()
    assert cleared == {"manual": [], "earned": ["A3", "G3"]}
    assert client.get(archive, headers=AUTH).json()["manual"] == ["D4"]

    archive_campaign = f"/api/gm/campaigns/{campaign}/archive"
    assert client.patch(archive_campaign, headers=AUTH, json={"ended": True}).is_success
    scoped = client.get(archive, headers=AUTH, params=scope).json()
    assert scoped["campaigns"] == [] and scoped["scope"] == "" and scoped["earned"] == []
    assert client.get(archive, headers=AUTH, params={"scope": campaign}).status_code == 404
    assert client.patch(archive_campaign, headers=AUTH, json={"ended": False}).is_success
    scoped = client.get(archive, headers=AUTH, params=scope).json()
    assert scoped["campaigns"] == [{"id": campaign, "title": "Test campaign"}]
    assert scoped["scope"] == campaign and scoped["earned"] == ["A3", "G3"]


def test_daggerheart_chinese_question_finds_rest_sources():
    response = client.get(f"{BASE}/rules/daggerheart/search", headers=AUTH,
                          params={"q": "连续三次短休之后还可以短休吗？"})
    assert response.is_success
    assert any("长休" in hit["excerpt"] and "短休" in hit["excerpt"] for hit in response.json()["results"])


def test_daggerheart_domain_browser_uses_core_cards():
    endpoint = f"{BASE}/rules/daggerheart/domains"
    assert client.get(endpoint).status_code == 401
    response = client.get(endpoint, headers=AUTH)
    assert response.is_success
    cards = response.json()["cards"]
    assert len(cards) == 189 and len({card["domain"] for card in cards}) == 9
    assert all(card["domain"] != "Dread" for card in cards)
    assert any(card["name"] == "Rune Ward" and str(card["recall"]) == "0" and card["text"] for card in cards)


def test_blades_search_uses_first_column_and_keeps_variants_explicit():
    endpoint = f"{BASE}/rules/blades_in_the_dark/search"
    hits = client.get(endpoint, headers=AUTH, params={"q": "抵抗掷骰用了哪些行动点？"}).json()["results"]
    assert any("首列" in hit["excerpt"] for hit in hits)
    assert all("DEEP_CUTS_" not in hit["path"] for hit in hits)
    optional = client.get(endpoint, headers=AUTH, params={"q": "Deep Cuts 威胁骰"}).json()["results"]
    assert any("DEEP_CUTS_" in hit["path"] for hit in optional)


def test_cairn_rules_find_player_procedures_and_serve_lessons():
    for filename in ("cairn-lessons.js", "cairn-tables.js"):
        assert client.get(f"/{filename}").is_success
    endpoint = f"{BASE}/rules/cairn/search"
    response = client.get(endpoint, headers=AUTH, params={"q": "幕间研究没有知识来源时怎么办？"})
    assert response.is_success
    assert any(hit["path"].endswith("/PLAYER_DESK_NOTES.md") and "里程碑" in hit["excerpt"]
               for hit in response.json()["results"])
    response = client.get(endpoint, headers=AUTH, params={"q": "伤害恰好归零会留下伤疤吗？"})
    assert response.is_success
    assert any("Scars" in hit["title"] or "伤疤" in hit["title"] for hit in response.json()["results"])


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

def test_registered_sheets_are_shared_between_campaign_and_rule_pool():
    campaign_id = "Daggerheart_The_Unfinished_Journey"
    path = "/api/workbench"
    rule = client.get(path + "/rules/daggerheart", headers=AUTH).json()
    assert campaign_id in {item["id"] for item in rule["campaigns"]}
    campaign = client.get(path + f"/campaigns/{campaign_id}", headers=AUTH).json()
    sheets = campaign["registered_sheets"]
    assert {sheet["name"] for sheet in sheets if sheet["role"] == "pc"} == {"藏法"}
    assert {sheet["name"] for sheet in sheets if sheet.get("is_l3")} == {"艾妮娅·洛温", "莉赛特·维兰"}
    cards = client.get(path + "/rules/daggerheart/cards", headers=AUTH).json()["registered_cards"]
    assert [card["sheet"] for card in cards if card["campaign_id"] == campaign_id] == sheets

def test_triangle_companion_and_mounted_crew_use_registered_sources():
    triangle = client.get(f"{BASE}/campaigns/Triangle_Agency_Zafa", headers=AUTH)
    assert triangle.is_success, triangle.text
    sheets = triangle.json()["registered_sheets"]
    lauren = next(sheet for sheet in sheets if sheet["name"] == "程乐言")
    assert lauren["role"] == "npc" and lauren["is_l3"]
    assert any("編目" in item["title"] or "编目" in item["title"] for item in lauren["groups"]["能力"])
    assert "Campaign 隔离与连续性" not in str(lauren)
    crew_page = client.get(f"{BASE}/campaigns/Blades_Greybar_Company", headers=AUTH)
    assert crew_page.is_success, crew_page.text
    campaign = crew_page.json()
    assert "灰栅事务所" in campaign["crew"]["title"]
    benefit = next(sheet for sheet in campaign["registered_sheets"] if sheet["name"] == "藏法")["crew_benefit"]
    assert (benefit["action"], benefit["base"], benefit["effective"]) == ("Attune", 2, 3)
    created = client.post("/api/conversations", headers=AUTH,
                          json={"purpose": "campaign", "campaign_id": "Blades_Greybar_Company"})
    assert created.is_success, created.text
    conversation_id = created.json()["id"]
    workspace = client.get(f"/api/gm/workspace/{conversation_id}/character-sheets", headers=AUTH).json()
    assert workspace["crew"]["title"] == campaign["crew"]["title"]
    assert workspace["crew"]["markdown"] == campaign["crew"]["markdown"]


def test_cairn_sheet_preserves_backpack_and_petty_inventory():
    response = client.get(f"{BASE}/campaigns/CA01_Zaf", headers=AUTH)
    assert response.is_success, response.text
    zaf = next(item for item in response.json()["registered_sheets"] if item["name"] == "Zaf")
    inventory = next(item["body"] for item in zaf["groups"]["装备"] if "当前携带" in item["title"])
    assert "8 / 10 格" in inventory and "3 / 6 格" in inventory
    assert "Petty 随身物品" in inventory and "驱避剂" in inventory

