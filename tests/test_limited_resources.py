from test_gm_runtime import AUTH, appmod, client, isolated_database, make_conversation


def test_limited_resources_refresh_only_at_their_configured_event():
    first = make_conversation()
    endpoint = f"/api/gm/workspace/{first}/resources"
    for revision, recovery in enumerate(("session", "long_rest", "manual")):
        result = client.post(endpoint, headers=AUTH, json={
            "expected_revision": revision, "action": "save",
            "counter": {"name": recovery, "owner": "Player", "kind": "ability",
                        "recovery": recovery, "remaining": 0, "maximum": 2},
        })
        assert result.status_code == 200, result.text

    second = make_conversation()
    previous = appmod.ensure_gm_session(first)
    following = appmod.ensure_gm_session(second)
    with appmod.db_connect() as conn:
        appmod.limited_resources.continue_session(
            conn, previous["id"], following["id"], appmod.now_iso(), lambda: appmod.uuid.uuid4().hex,
        )

    workspace = f"/api/gm/workspace/{second}"
    data = client.get(workspace, headers=AUTH).json()
    assert {item["name"]: item["remaining"] for item in data["limited_resources"]} == {
        "session": 2, "long_rest": 0, "manual": 0,
    }
    assert client.post(workspace + "/resources", headers=AUTH, json={
        "expected_revision": data["session"]["workspace_revision"], "action": "long_rest",
    }).status_code == 200
    data = client.get(workspace, headers=AUTH).json()
    assert {item["name"]: item["remaining"] for item in data["limited_resources"]} == {
        "session": 2, "long_rest": 2, "manual": 0,
    }
    data = client.get(f"/api/gm/workspace/{first}", headers=AUTH).json()
    assert all(item["remaining"] == 0 for item in data["limited_resources"])


def test_complete_daggerheart_previews_stress_the_live_sheet_projection():
    rules = appmod.workspace_views.character_sheet_previews()
    sheets = next(rule["sheets"] for rule in rules if rule["system_id"] == "daggerheart")
    for sheet in sheets:
        assert {"概览", "能力", "领域卡", "装备"}.issubset(sheet["groups"])
        assert any("随机应变" in section["body"] and "精力充沛" in section["body"]
                   for section in sheet["groups"]["能力"])
    assert sheets[1]["is_l3"] is True
