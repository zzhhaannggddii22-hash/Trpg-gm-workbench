from concurrent.futures import ThreadPoolExecutor
import json
from threading import Event

import pytest
from fastapi.testclient import TestClient

from server import app as server, roll_workflow


AUTH = {"Authorization": "Bearer test-roll-key"}
ROLL = {
    "operation_id": "shared-roll-1",
    "expected_state_revision": 0,
    "action": "翻过矮墙",
    "input": {"trait": "敏捷", "modifier": 1, "difficulty": 912, "show_difficulty": False},
}


@pytest.fixture
def table(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "DB_PATH", tmp_path / "roll.db")
    monkeypatch.setattr(server, "LOCAL_API_KEY", "test-roll-key")
    server.init_db()
    client = TestClient(server.app)
    conversation = client.post("/api/conversations", headers=AUTH, json={"title": "合成测试"}).json()["id"]
    session = server.ensure_gm_session(conversation)["id"]
    return client, conversation, f"/api/gm/sessions/{session}"


def bind(client, base):
    assert client.post(base + "/systems/daggerheart/test-bind", headers=AUTH).status_code == 200


def test_practice_rolls_use_system_adapters_without_recording_messages(table, monkeypatch):
    client, conversation, _ = table
    path = "/api/gm/roll-practice"
    body = {"system": "mothership", "mechanic": "stat", "edge": "advantage"}
    assert client.post(path, json=body).status_code == 401
    mothership, _ = server._load_system_preflight_adapter(
        "mothership", "Systems/Mothership/Runtime/preflight_adapter.py",
    )
    faces = iter([100, 1, 8])
    monkeypatch.setattr(mothership, "_die", lambda sides: next(faces))
    view = client.post(path, headers=AUTH, json=body).json()
    assert [(die["raw"], die["sides"], die["used"]) for die in view["dice"]] == [
        ("99", 100, False), ("00", 100, True),
    ]
    assert view["verdict"]["label"] == "关键成功"
    assert view["roll_comparison"] == {
        "label": "采用点数", "value": "00", "rule": "<", "target_label": "目标值", "target": 38,
    }
    panic = client.post(path, headers=AUTH, json={"system": "mothership", "mechanic": "panic"}).json()
    assert panic["roll_comparison"]["rule"] == ">"
    assert panic["verdict"]["label"] == "触发惊恐效果"

    cairn, _ = server._load_system_preflight_adapter("cairn", "Systems/Cairn/Runtime/preflight_adapter.py")
    faces = iter([20, 8, 9])
    monkeypatch.setattr(cairn, "_die", lambda sides: next(faces))
    save = client.post(path, headers=AUTH, json={"system": "cairn", "mechanic": "save"}).json()
    assert save["verdict"]["qualifier"] == "自然 20 自动失败"
    assert save["roll_comparison"]["target"] == 11
    damage = client.post(path, headers=AUTH, json={"system": "cairn", "mechanic": "damage"}).json()
    assert damage["roll_comparison"]["target"] == 9
    assert damage["verdict"]["label"] == "通过重伤豁免"
    assert {"label": "有效伤害", "value": 7} in damage["damage_steps"]
    assert client.get(f"/api/conversations/{conversation}", headers=AUTH).json()["messages"] == []


@pytest.mark.parametrize(("result", "face", "label", "tone"), [
    ("成功", 6, "成功", "success"),
    ("大成功", 6, "大成功", "critical"),
    ("成功但有后果", 5, "部分成功", "success"),
    ("有待处理的威胁后果", 6, "威胁后果待处理", "neutral"),
])
def test_blades_card_uses_the_adjudicated_result(result, face, label, tone):
    view = roll_workflow.project_player_card({"component": "BladesCheckCard", "data": {
        "title": "潜行", "result": result, "revision": 1, "view_id": "test",
        "details": [], "dice": [{"raw": face, "sides": 6, "used": True}],
    }})
    assert (view["verdict"]["label"], view["verdict"]["tone"]) == (label, tone)


def test_mothership_applies_save_skill_and_selects_the_panic_die(monkeypatch):
    module, _ = server._load_system_preflight_adapter(
        "mothership", "Systems/Mothership/Runtime/preflight_adapter.py",
    )
    resources = {"schema": module.SCHEMA, "ruleset_version": module.VERSION,
                 "test_only": True, "module_id": module.MODULE,
                 "characters": {"pc": {"display_name": "船员", "stress": 8,
                                       "saves": {"body": 30}, "skills": {"急救": 10}}}}
    faces = iter([36, 8, 15, 15, 8])
    monkeypatch.setattr(module, "_die", lambda sides: next(faces))
    save = module.MothershipCheck.prepare({"mechanic": "save", "trait": "body", "skill": "急救"}, resources, {})
    assert save.player_options()["threshold"] == 40
    assert save.resolve(resources, {}, "", "身体豁免", "save", None)[2]["success"]
    for edge, succeeds, chosen in (("advantage", True, 1), ("disadvantage", False, 1)):
        check = module.MothershipCheck.prepare({"mechanic": "panic", "edge": edge}, resources, {})
        _, card, evidence = check.resolve(resources, {}, "", "惊恐", "panic", None)
        assert evidence["success"] is succeeds
        assert evidence["chosen_index"] == chosen
        assert card["data"]["dice"][chosen]["used"]
        assert evidence["panic_table_roll"] == (None if succeeds else 8)


def test_blades_zero_rating_has_one_usable_die_per_threat(monkeypatch):
    module, _ = server._load_system_preflight_adapter(
        "blades_in_the_dark", "Systems/Blades_in_the_Dark/Runtime/preflight_adapter.py",
    )
    actor = {"display_name": "测试潜行者", "role": "player", "ratings": {}, "stress": 0, "blades": 0, "xp": {}}
    resources = {"schema": module.SCHEMA, "ruleset_version": module.VERSION, "mode": "deep_cuts_v1",
                 "characters": {"pc": actor}}
    request = {"mechanic": "threat_roll", "action": "Prowl", "intended_effect": "潜行",
               "threats": [{"name": "被看见", "full": "惊动守卫", "reduced": "留下踪迹"},
                           {"name": "跌落", "full": "坠落", "reduced": "弄出声响"}]}
    faces = iter([6, 2, 5])
    monkeypatch.setattr(module, "_die", lambda: next(faces))
    check = module.BladesCheck.prepare(request, resources, {"scene_id": "scene.test"})
    roll = check.cast()
    assert roll["faces"] == [6, 2, 5] and roll["slots"] == [2, 3]
    _, _, result, _ = check.settle(resources, roll, {"slots": [3, 2]}, "潜行", "test", 1)
    assert [item["status"] for item in result["threat_outcomes"]] == ["减轻", "承受"]


def test_cairn_multi_damage_uses_highest_die_and_only_applicable_armor(monkeypatch):
    module, _ = server._load_system_preflight_adapter("cairn", "Systems/Cairn/Runtime/preflight_adapter.py")
    actor = {"display_name": "旅人", "role": "player", "str": 12, "dex": 10, "wil": 10,
             "hp": 5, "max_hp": 5, "armor": 2, "slots": 3}
    resources = {"schema": module.SCHEMA, "ruleset_version": module.VERSION, "characters": {"pc": actor}}
    request = {"mechanic": "damage", "actor_id": "pc", "damage_dice": [4, 8], "applicable_armor": 0}
    result = iter([2, 5])
    monkeypatch.setattr(module, "_die", lambda sides: next(result))
    check = module.CairnCheck.prepare(request, resources, {})
    updated, card, evidence = check.resolve(resources, {}, "", "受到伤害", "damage", None)
    view = roll_workflow.project_player_card(card)
    assert evidence["scar_due"] == 5
    assert updated["characters"]["pc"]["armor"] == 2
    assert [die["used"] for die in view["dice"]] == [False, True]
    assert view["damage_steps"][0] == {"label": "伤害骰", "value": 5}


def test_free_roll_records_faces_without_changing_campaign_resources(table, monkeypatch):
    client, conversation, _ = table
    path = f"/api/conversations/{conversation}"
    faces = iter([0, 2, 5])
    monkeypatch.setattr(roll_workflow, "randbelow", lambda sides: next(faces))
    body = {"operation_id": "free-1", "expression": "3d6", "purpose": "决定方向"}
    assert client.post(path + "/free-roll", headers=AUTH, json={**body, "expression": "31d6"}).status_code == 422
    response = client.post(path + "/free-roll", headers=AUTH, json=body)
    assert response.is_success, response.text
    assert client.post(path + "/free-roll", headers=AUTH, json=body).json() == response.json()
    data = client.get(path, headers=AUTH).json()
    view = data["checks"]["cards"][0]["view"]
    assert [die["raw"] for die in view["dice"]] == [1, 3, 6]
    assert view["metrics"] == [{"label": "总值", "value": 10}]
    assert len(data["messages"]) == 1 and data["resource_cards"] == []


@pytest.mark.parametrize(("reroll", "expected_faces"), [
    ("随机应变", [12, 10]), (None, [2, 3]), ("演练重投", [2, 12]),
])
def test_daggerheart_reroll_pauses_before_settlement(table, monkeypatch, reroll, expected_faces):
    client, conversation, base = table
    session = base.rsplit("/", 1)[1]
    assert client.post(base + "/campaign-bind", headers=AUTH,
                       json={"campaign_id": "Daggerheart_The_Unfinished_Journey"}).is_success
    initialized = server._initialize_campaign_quick_state(session, start_authorized=True)
    state = initialized["quick_resource_state"]
    for actor in state["characters"].values():
        actor.pop("role", None)
    with server.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET state_json=?,binding_json=json_set(binding_json,'$.status','active') WHERE id=?",
                     (json.dumps({"quick_resource_state": state}), session))
        revision = conn.execute("SELECT state_revision FROM gm_sessions WHERE id=?", (session,)).fetchone()[0]
    adapter = server.campaign_checks.DaggerheartCheck
    prepare = adapter.prepare

    def prepare_with_test_ability(cls, parameters, resources, sheets):
        sheets["cangfa"]["static_sheet"]["class_features"].append({"name": "演练重投"})
        return prepare(parameters, resources, sheets)

    monkeypatch.setattr(adapter, "prepare", classmethod(prepare_with_test_ability))
    server.append_gm_event(session, server.gm_turn.EVENT, "gm", "test", {"pending": {
        "wait": "roll", "prompt": "请跳过裂缝。", "actions": [],
        "roll_request": {"name": "跳过裂缝", "system_input": {"actor_id": "cangfa", "trait": "敏捷", "difficulty": 15,
            "experience_relevance": {"高城社交礼仪": "inapplicable", "实战自保": "applicable"},
            "reroll_abilities": [{"name": "演练重投", "trigger": "any", "scope": "one", "targets": ["fear"],
                                  "resource": "hope", "cost": 1}]}},
    }}, revision)
    path = f"/api/conversations/{conversation}"
    endpoint = path + "/checks/confirm"
    pending = client.get(path, headers=AUTH).json()["turn_tools"]["check"]
    assert pending["character"] == "藏法" and pending["modifier"] == 0
    assert pending["experiences"][0]["relevance"] == "inapplicable"
    body = {"decision_id": pending["decision_id"], "state_revision": revision}
    lib = server._load_daggerheart_runtime_module()
    faces = iter([2, 3, 12, 10] if reroll == "随机应变" else [2, 3, 12] if reroll else [2, 3])
    monkeypatch.setitem(lib.DaggerheartRollRuntime.roll.__globals__, "_die", lambda _: next(faces))
    assert client.post(endpoint, headers=AUTH, json={**body, "input": {"experiences": ["高城社交礼仪"]}}).status_code == 422
    first = client.post(endpoint, headers=AUTH, json={**body, "input": {"experiences": ["实战自保"]}, "note": "贴低身子。"})
    assert first.json() == {"stage": "settle"}
    preview = client.get(path, headers=AUTH).json()
    assert preview["turn_tools"]["check"]["preview"]["outcome"] == "恐惧失败"
    options = {option["name"]: option for option in preview["turn_tools"]["check"]["rerolls"]}
    assert options["演练重投"]["targets"] == {"fear": "恐惧骰"}
    assert preview["messages"] == [] and preview["resource_cards"] == []
    rejected = {**body, "stage": "settle", "input": {"reroll": "演练重投", "target": "hope"}}
    assert client.post(endpoint, headers=AUTH, json=rejected).status_code == 422
    choice = {"reroll": reroll}
    if reroll == "演练重投":
        choice["target"] = "fear"
    confirm = {**body, "stage": "settle", "input": choice}
    confirmed = client.post(endpoint, headers=AUTH, json=confirm)
    assert confirmed.is_success, confirmed.text
    assert client.post(endpoint, headers=AUTH, json=confirm).json() == confirmed.json()
    resolved = client.get(path, headers=AUTH).json()
    assert "贴低身子" in resolved["messages"][-1]["content"]
    view = resolved["checks"]["cards"][0]["view"]
    assert [die["raw"] for die in view["dice"]] == expected_faces
    with server.db_connect() as conn:
        receipt = server.campaign_checks.continuation(conn, session, confirmed.json()["message_id"])
        assert receipt["result"].get("reroll") == reroll
        assert ("previous_dice" in receipt["result"]) == bool(reroll)
        updated = json.loads(conn.execute("SELECT state_json FROM gm_sessions WHERE id=?", (session,)).fetchone()[0])
    actor = updated["quick_resource_state"]["characters"]["cangfa"]
    original = state["characters"]["cangfa"]
    assert actor["stress"] == original["stress"] + int(reroll == "随机应变")
    assert actor["hope"] == original["hope"] - 1 - int(reroll == "演练重投") + int(reroll == "随机应变")


def test_live_campaign_check_uses_bound_sheet_and_commits_once(table, monkeypatch):
    client, conversation, base = table
    session = base.rsplit("/", 1)[1]
    campaign = "Daggerheart_The_Unfinished_Journey"
    assert client.post(base + "/campaign-bind", headers=AUTH, json={"campaign_id": campaign}).is_success
    server._initialize_campaign_quick_state(session, start_authorized=True)
    with server.db_connect() as conn:
        row = conn.execute("SELECT binding_json,state_json,state_revision FROM gm_sessions WHERE id=?", (session,)).fetchone()
        binding = json.loads(row["binding_json"])
        binding["status"] = "active"
        state = json.loads(row["state_json"])
        state["quick_resource_state"]["characters"]["cangfa"]["hope"] = 1
        conn.execute("UPDATE gm_sessions SET binding_json=?,state_json=? WHERE id=?",
                     (json.dumps(binding), json.dumps(state), session))
    action = {"quote": "翻过矮墙", "target": None, "method": None, "when": None}
    server.append_gm_event(session, server.gm_turn.EVENT, "gm", "test", {"pending": {
        "wait": "roll", "prompt": "请做一次敏捷检定。", "actions": [action],
        "roll_request": {"action": 1, "name": "敏捷检定", "rule": "匕首心", "reason": "避免滑倒",
                         "system_input": {"trait": "敏捷", "difficulty": 12}},
    }}, row["state_revision"])
    path = f"/api/conversations/{conversation}"
    pending = client.get(path, headers=AUTH).json()["turn_tools"]["check"]
    assert pending["character"] == "藏法" and pending["modifier"] == 0 and pending["difficulty"] == 12
    body = {"decision_id": pending["decision_id"], "state_revision": pending["state_revision"]}
    endpoint = path + "/checks/confirm"
    response = client.post(endpoint, headers=AUTH, json={**body, "input": {"modifier": 9}, "note": "额外加值"})
    assert response.status_code == 422 and "GM 确认" in response.json()["detail"]
    invalid = {"experiences": [item["name"] for item in pending["experiences"]]}
    response = client.post(endpoint, headers=AUTH, json={**body, "input": invalid})
    assert response.status_code == 422 and "希望不足" in response.json()["detail"]
    lib = server._load_daggerheart_runtime_module()
    faces = iter([4, 9])
    monkeypatch.setitem(lib.DaggerheartRollRuntime.roll.__globals__, "_die", lambda _: next(faces))
    confirmed = client.post(endpoint, headers=AUTH, json={
        **body, "input": {"experiences": [pending["experiences"][0]["name"]]}, "note": "贴着墙面找支撑。",
    })
    assert confirmed.is_success, confirmed.text
    assert client.post(endpoint, headers=AUTH, json=body).json() == confirmed.json()
    data = client.get(path, headers=AUTH).json()
    message_id = confirmed.json()["message_id"]
    assert data["turn_tools"]["check"] == {"message_id": message_id}
    assert data["messages"][-1]["content"].endswith("贴着墙面找支撑。")
    view = data["checks"]["cards"][0]["view"]
    assert view["outcome"] == "恐惧成功"
    assert view["metrics"] == [{"label": "总值", "value": 15}, {"label": "难度", "value": 12}]
    assert {entry["label"] for entry in data["resource_cards"][0]["changes"]} == {"希望", "恐惧"}
    with server.db_connect() as conn:
        receipt = server.campaign_checks.continuation(conn, session, message_id)
        assert receipt["result"]["total"] == 15 and receipt["result"]["difficulty"] == 12
    archived = client.get(path + "/archive", headers=AUTH).json()
    restored = client.post("/api/conversations/import", headers=AUTH, json=archived)
    assert restored.is_success, restored.text
    restored_data = client.get("/api/conversations/" + restored.json()["conversation_id"], headers=AUTH).json()
    assert restored_data["turn_tools"]["check"] == {"message_id": restored_data["messages"][-1]["id"]}

    feedback = []

    async def upstream(_client, _url, **kwargs):
        messages = kwargs["json"]["input"]
        feedback.extend(item["output"] for item in messages if item.get("type") == "function_call_output")
        assert any("服务端已掷骰并记账" in item["content"] and '"total": 15' in item["content"] for item in messages)
        assert any(item["role"] == "user" and "贴着墙面找支撑" in item["content"] for item in messages)
        plan = {"intent": "action", "goal": "翻过矮墙", "actions": [action], "npc_ids": [], "resume": True,
                "outcome": {"scene_changed": False, "actions": [{
                    "action": 1, "outcome": "completed", "narration": "恐惧成功。你翻过矮墙，落地时石子滚开。",
                    "ruling": "已使用服务端检定",
                    "check": {"name": "敏捷检定", "rule": "匕首心", "result": "恐惧成功", "source": "player"},
                }]}}
        return server.httpx.Response(200, json={"output": [
            {"type": "function_call", "call_id": "resolved-check", "name": server.gm_turn.PLAN,
             "arguments": json.dumps(plan, ensure_ascii=False)},
        ]})

    monkeypatch.setattr(server, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(server, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(server, "UPSTREAM_API_KEY", "test")
    monkeypatch.setattr(server.httpx.AsyncClient, "post", upstream)
    turn = client.post("/v1/chat/completions", headers={
        **AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": str(message_id),
    }, json={"conversation_id": conversation, "messages": []})
    assert turn.is_success, (turn.text, feedback)
    assert "你翻过矮墙" in turn.json()["choices"][0]["message"]["content"]
    data = client.get(path, headers=AUTH).json()
    assert data["turn_tools"]["pending"] is None
    assert len(data["checks"]["cards"]) == 1


def test_triangle_campaign_roll_survives_refresh_and_commits_once(table, monkeypatch):
    client, conversation, base = table
    session = base.rsplit("/", 1)[1]
    campaign = "Triangle_Agency_Zafa"
    assert client.post(base + "/campaign-bind", headers=AUTH, json={"campaign_id": campaign}).is_success
    report = server._inspect_campaign_preflight(session)
    assert server._campaign_preflight_blockers(report) == []
    opening = server._initialize_campaign_quick_state(session, start_authorized=True)
    assert opening["quick_resource_state"]["characters"]["zafa"]["qa"]["Empathy"]["current"] == 3
    requests = [
        ("我请求机构，让访客走错门。", "02_DICE_RESOLUTION_PROTOCOL.md", "### Ask the Agency"),
        ("QA怎么用？", "01_基础规则与现场裁定.md", "## 1. QA 必须匹配本次检定所用的素质"),
        ("Chaos怎么记？", "03_CHAOS_RUNTIME_PROTOCOL.md", "## 运行摘编"),
        ("查请求机构", "02_DICE_RESOLUTION_PROTOCOL.md", "### Ask the Agency"),
    ]
    for query, filename, heading in requests:
        messages, context = server.build_gm_context(conversation, [{"role": "user", "content": query}])
        loaded = [source for source in context["sources"] if source.get("loaded")]
        matches = [source for source in loaded if source["path"].endswith(filename) and heading in source["sections"]]
        assert len(matches) == 1 and matches[0]["excerpt_only"]
        if query == "查请求机构":
            assert matches[0]["load_reason"] == "manifest_explicit_lookup"
        if filename == "02_DICE_RESOLUTION_PROTOCOL.md":
            assert all("Zarek Q04 仅当" not in item["content"] for item in messages)
        assert all(not source["path"].lower().endswith(".pdf") for source in loaded)
    assert server._classify_context_route(
        [{"role": "user", "content": "QA怎么用？"}], "campaign", {"status": "active"}, "daggerheart",
    )["needs_system_rules"] is False
    with server.db_connect() as conn:
        row = conn.execute("SELECT binding_json,state_json,state_revision FROM gm_sessions WHERE id=?", (session,)).fetchone()
    state = json.loads(row["state_json"])
    binding = json.loads(row["binding_json"])
    system = server._campaign_check_adapter(binding, state)
    module = __import__(system.__module__)
    faces = iter([1, 2, 3, 4, 1, 2, 3, 3, 3, 1, 2, 4])
    monkeypatch.setattr(module, "_die", lambda: next(faces))

    path = f"/api/conversations/{conversation}"
    endpoint = path + "/checks/confirm"
    action = {"quote": "我请求机构，让晚到的访客碰巧撞见值班人员。", "target": None, "method": None, "when": None}

    def declare(revision, system_input):
        server.append_gm_event(session, server.gm_turn.EVENT, "gm", "test", {"pending": {
            "wait": "roll", "prompt": "你可以请求机构。", "actions": [action],
            "roll_request": {"action": 1, "name": "请求机构", "rule": "中文 v22", "reason": "改写未定事实",
                             "system_input": system_input},
        }}, revision)
        pending = client.get(path, headers=AUTH).json()["turn_tools"]["check"]
        assert pending["system_id"] == "triangle_agency" and pending["stage"] == "roll"
        return {key: pending[key] for key in ("decision_id", "state_revision")}

    pending_request = {
        "action": 1, "name": "请求机构", "rule": "中文 v22", "reason": "改写未定事实",
        "system_input": {"mechanic": "ask_the_agency", "quality": "Empathy",
                         "effect": "访客遇见值班人员", "causality_chain": "访客走错门"},
    }

    async def propose_ask(_client, _url, **kwargs):
        context = "\n".join(str(item.get("content", "")) for item in kwargs["json"]["input"])
        assert "### Ask the Agency" in context and "mechanic=ask_the_agency" in context
        plan = {"intent": "action", "goal": "让访客遇见值班人员", "actions": [action], "npc_ids": [],
                "outcome": {"actions": [], "scene_changed": False, "wait": "roll",
                            "prompt": "请掷 6d4。", "roll_request": pending_request}}
        return server.httpx.Response(200, json={"output": [{
            "type": "function_call", "call_id": "declare-ask", "name": server.gm_turn.PLAN,
            "arguments": json.dumps(plan, ensure_ascii=False),
        }]})

    monkeypatch.setattr(server, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(server, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(server, "UPSTREAM_API_KEY", "test")
    monkeypatch.setattr(server.httpx.AsyncClient, "post", propose_ask)
    user_message = client.post(path + "/messages", headers=AUTH, json={"role": "user", "content": action["quote"]})
    assert user_message.is_success, user_message.text
    offered = client.post("/v1/chat/completions", headers={
        **AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": str(user_message.json()["message_id"]),
    }, json={"conversation_id": conversation, "messages": []})
    assert offered.is_success, offered.text
    check = client.get(path, headers=AUTH).json()["turn_tools"]["check"]
    assert check["stage"] == "roll"
    body = {key: check[key] for key in ("decision_id", "state_revision")}
    assert client.post(endpoint, headers=AUTH, json={**body, "stage": "settle"}).status_code == 409
    cast = {**body, "stage": "roll"}
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(lambda _: client.post(endpoint, headers=AUTH, json=cast).json(), range(2))) == [
            {"stage": "settle"}, {"stage": "settle"},
        ]
    pending = client.get(path, headers=AUTH).json()["turn_tools"]["check"]
    assert [die["raw_value"] for die in pending["dice"]] == [1, 2, 3, 4, 1, 2]
    assert pending["qa"] == 3
    assert pending["rewards"] == {}
    assert client.get(path, headers=AUTH).json()["resource_cards"] == []

    settled = {**body, "stage": "settle", "input": {"adjustments": [{"slot": 1, "face": 3}, {"slot": 2, "face": 3}]}}
    confirm = client.post(endpoint, headers=AUTH, json=settled)
    assert confirm.is_success, confirm.text
    assert client.post(endpoint, headers=AUTH, json=settled).json() == confirm.json()
    loaded = client.get(path, headers=AUTH).json()
    view = loaded["checks"]["cards"][0]["view"]
    assert view["outcome"] == "成功"
    assert view["metrics"] == [{"label": "Chaos", "value": 0}]
    assert {"label": "特殊结果", "value": "Stability"} in view["details"]
    assert view["dice"][0]["steps"] == [{"label": "QA", "before": 1, "after": 3}]
    assert loaded["resource_cards"][0]["changes"] == [
        {"owner": "扎法", "label": "共情 QA", "before": 3, "after": 1, "delta": -2, "tone": "cost"},
    ]
    message_id = confirm.json()["message_id"]
    assert loaded["turn_tools"]["check"] == {"message_id": message_id}

    async def upstream(_client, _url, **kwargs):
        messages = kwargs["json"]["input"]
        assert any("服务端已掷骰并记账" in item["content"] and "访客遇见值班人员" in item["content"]
                   for item in messages if "content" in item)
        plan = {"intent": "action", "goal": "让访客遇见值班人员", "actions": [action], "npc_ids": [], "resume": True,
                "outcome": {"scene_changed": False, "actions": [{
                    "action": 1, "outcome": "completed", "narration": "成功。访客推错门，正好撞见值班人员。",
                    "ruling": "按已结算的请求机构结果处理。",
                    "check": {"name": "请求机构", "rule": "中文 v22", "result": "成功", "source": "player"},
                }]}}
        return server.httpx.Response(200, json={"output": [{
            "type": "function_call", "call_id": "resolved-ask", "name": server.gm_turn.PLAN,
            "arguments": json.dumps(plan, ensure_ascii=False),
        }]})

    monkeypatch.setattr(server.httpx.AsyncClient, "post", upstream)
    turn = client.post("/v1/chat/completions", headers={
        **AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": str(message_id),
    }, json={"conversation_id": conversation, "messages": []})
    assert turn.is_success, turn.text
    assert "正好撞见值班人员" in turn.json()["choices"][0]["message"]["content"]

    with server.db_connect() as conn:
        revision = conn.execute("SELECT state_revision FROM gm_sessions WHERE id=?", (session,)).fetchone()[0]
    body = declare(revision, {"mechanic": "anomaly_ability", "quality": "Empathy",
                              "ability": "测试用异常能力", "effect": "隐藏物品",
                              "extra_effects": [{"label": "延长持续时间", "min_threes": 3},
                                                {"label": "扩大范围", "min_threes": 4}]})
    assert client.post(endpoint, headers=AUTH, json={**body, "stage": "roll"}).is_success
    pending = client.get(path, headers=AUTH).json()["turn_tools"]["check"]
    assert "employee_of_the_moment" in pending["rewards"] and "circle_back" not in pending["rewards"]
    settle = {**body, "stage": "settle", "input": {"reward": "employee_of_the_moment",
                                                 "ability_effect": "延长持续时间"}, "note": "维持到换岗。"}
    invalid = {**settle, "input": {**settle["input"], "ability_effect": "扩大范围"}}
    assert client.post(endpoint, headers=AUTH, json=invalid).status_code == 422
    result = client.post(endpoint, headers=AUTH, json=settle)
    assert result.is_success, result.text
    loaded = client.get(path, headers=AUTH).json()
    assert loaded["resource_cards"][-1]["changes"][0]["after"] == 3
    assert loaded["checks"]["cards"][-1]["view"]["verdict"] == {"tone": "critical", "label": "三重升华"}
    with server.db_connect() as conn:
        evidence = server.campaign_checks.continuation(conn, session, result.json()["message_id"])["result"]
    assert evidence["ability_effect_requested"] == "延长持续时间"
    assert evidence["note"] == "维持到换岗。"

    archived = client.get(path + "/archive", headers=AUTH).json()
    restored = client.post("/api/conversations/import", headers=AUTH, json=archived)
    assert restored.is_success, restored.text
    recovered = client.get("/api/conversations/" + restored.json()["conversation_id"], headers=AUTH).json()
    assert len(recovered["checks"]["cards"]) == 2
    assert recovered["resource_cards"][-1]["changes"][0]["label"] == "嘉奖"
    assert recovered["turn_tools"]["check"] == {"message_id": recovered["messages"][-1]["id"]}


def test_blades_greybar_threat_roll_uses_adopted_rules_and_persists_resources(table, monkeypatch):
    client, conversation, base = table
    session = base.rsplit("/", 1)[1]
    campaign = "Blades_Greybar_Company"
    path = f"/api/conversations/{conversation}"
    endpoint = path + "/checks/confirm"
    assert client.post(base + "/campaign-bind", headers=AUTH, json={"campaign_id": campaign}).is_success
    report = server._inspect_campaign_preflight(session)
    assert server._campaign_preflight_blockers(report) == []
    assert report["checkpoint"]["revision"] == "GB-R2-OPENING"
    assert server._initialize_campaign_quick_state(session, start_authorized=True, dry_run=True)["validated"]
    assert server._initialize_campaign_quick_state(session, start_authorized=True)["initialized"]
    with pytest.raises(ValueError):
        server._read_bound_campaign_source(session, "source/../DOSKVOL_01_ASH_AND_DEBTS/SYSTEM_BINDING.md")
    _, context = server.build_gm_context(conversation, [{"role": "user", "content": "查威胁骰"}])
    briefs = [source for source in context["sources"] if source.get("loaded") and
              source["path"].endswith("/CHECK_QUICK_REFERENCE.md")]
    assert len(briefs) == 1 and briefs[0]["sections"] == ["## Threat Dice 与刀锋"]
    assert all(not source["path"].lower().endswith(".pdf") for source in context["sources"] if source.get("loaded"))
    with server.db_connect() as conn:
        row = conn.execute("SELECT binding_json,state_json,state_revision FROM gm_sessions WHERE id=?", (session,)).fetchone()
    state = json.loads(row["state_json"])
    assert state["campaign_play"]["scene_id"] == "scene.greybar_lair"
    resources = state["quick_resource_state"]
    assert resources["characters"]["zangfa"]["ratings"]["Attune"] == 3
    adapter = server._campaign_check_adapter(json.loads(row["binding_json"]), state)
    module = __import__(adapter.__module__)
    faces = iter([6, 6, 2, 4, 1, 6])
    monkeypatch.setattr(module, "_die", lambda: next(faces))
    act = {"quote": "我用调谐辨认回响，掷威胁骰。", "target": None, "method": None, "when": None}
    request = {"action": 1, "name": "调谐威胁骰", "reason": "有两个明确风险", "rule": "Deep Cuts v1.0",
               "system_input": {"mechanic": "threat_roll", "action": "Attune", "intended_effect": "辨认回响",
                                "threats": [
                                    {"name": "回响消散", "full": "失去回响", "reduced": "只能辨认方向", "failure": True},
                                    {"name": "暴露位置", "full": "产生明显动静", "severe": True},
                                ]}}
    with pytest.raises(ValueError, match="绑定"):
        adapter.prepare({"mechanic": "action_roll", "action": "Attune", "intended_effect": "辨认回响",
                         "position": "risky"}, resources, state["campaign_play"])

    async def provider(_client, _url, **kwargs):
        context = "\n".join(str(item.get("content", "")) for item in kwargs["json"]["input"])
        plan = {"intent": "action", "goal": "辨认回响", "actions": [act], "npc_ids": []}
        if "服务端已掷骰并记账" in context:
            assert '"consequences_pending": true' in context and "产生明显动静" in context
            plan.update(resume=True, outcome={"scene_changed": False, "actions": [{
                "action": 1, "outcome": "completed", "narration": "有待处理的威胁后果。你辨认出了回响。",
                "ruling": "确认骰位分配，暴露位置等待玩家处理。",
                "check": {"name": request["name"], "rule": request["rule"],
                          "result": "有待处理的威胁后果", "source": "player"},
            }]})
        else:
            assert "mechanic=threat_roll" in context and "## Threat Dice 与刀锋" in context
            plan["outcome"] = {"actions": [], "scene_changed": False, "wait": "roll",
                               "prompt": "掷骰后为两项威胁分配骰位。", "roll_request": request}
        return server.httpx.Response(200, json={"output": [{
            "type": "function_call", "call_id": "blades-check", "name": server.gm_turn.PLAN,
            "arguments": json.dumps(plan, ensure_ascii=False),
        }]})

    monkeypatch.setattr(server, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(server, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(server, "UPSTREAM_API_KEY", "test")
    monkeypatch.setattr(server.httpx.AsyncClient, "post", provider)

    def gm_turn(message_id):
        return client.post("/v1/chat/completions", headers={
            **AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": str(message_id),
        }, json={"conversation_id": conversation, "messages": []})

    incoming = client.post(path + "/messages", headers=AUTH, json={"role": "user", "content": act["quote"]})
    offered = gm_turn(incoming.json()["message_id"])
    assert offered.is_success, offered.text
    pending = client.get(path, headers=AUTH).json()["turn_tools"]["check"]
    assert pending["stage"] == "roll" and pending["pool"] == 4
    body = {key: pending[key] for key in ("decision_id", "state_revision")}
    assert client.post(endpoint, headers=AUTH, json={**body, "stage": "roll"}).is_success
    pending = client.get(path, headers=AUTH).json()["turn_tools"]["check"]
    assert pending["faces"] == [6, 6, 2, 4] and pending["earned_blade"]
    prepared = adapter.prepare(request["system_input"], resources, state["campaign_play"])
    rolled = {"faces": pending["faces"], "slots": pending["usable_slots"], "basis": prepared._basis(),
              "spent_blade": False, "view_id": "auto"}
    _, _, auto, _ = prepared.settle(resources, rolled, {"blade": "bank"}, request["name"], "auto", 1)
    assert [outcome["slot"] for outcome in auto["threat_outcomes"]] == [1, 2]
    duplicate = {**body, "stage": "settle", "input": {"slots": [1, 1], "blade": "bank"}}
    assert client.post(endpoint, headers=AUTH, json=duplicate).status_code == 422
    settle = {**duplicate, "input": {"slots": [1, 4], "blade": "bank"}}
    confirmed = client.post(endpoint, headers=AUTH, json=settle)
    assert confirmed.is_success, confirmed.text
    assert client.post(endpoint, headers=AUTH, json=settle).json() == confirmed.json()
    loaded = client.get(path, headers=AUTH).json()
    assert len(loaded["checks"]["cards"]) == 1
    view = loaded["checks"]["cards"][0]["view"]
    assert {"label": "暴露位置", "value": "骰位 4 · 承受 · 产生明显动静"} in view["details"]
    assert {item["label"] for item in loaded["resource_cards"][0]["changes"]} == {"刀锋", "Resolve XP"}
    turn = gm_turn(confirmed.json()["message_id"])
    assert turn.is_success, turn.text
    assert "你辨认出了回响" in turn.json()["choices"][0]["message"]["content"]

    # A later roll can use the saved Blade exactly once, including across a refresh.
    request["system_input"] = {"mechanic": "threat_roll", "action": "Command", "intended_effect": "传达指令",
                               "threats": [{"name": "动静", "full": "被听到", "reduced": "听不清内容"}]}
    with server.db_connect() as conn:
        revision = conn.execute("SELECT state_revision FROM gm_sessions WHERE id=?", (session,)).fetchone()[0]
    server.append_gm_event(session, server.gm_turn.EVENT, "gm", "test", {"pending": {
        "wait": "roll", "prompt": "你可以用刀锋。", "actions": [act], "roll_request": request,
    }}, revision)
    pending = client.get(path, headers=AUTH).json()["turn_tools"]["check"]
    assert pending["pool"] == 0 and pending["can_spend_blade"]
    body = {key: pending[key] for key in ("decision_id", "state_revision")}
    assert client.post(endpoint, headers=AUTH, json={**body, "stage": "roll", "input": {"spend_blade": True}}).is_success
    assert client.post(endpoint, headers=AUTH, json={**body, "stage": "roll"}).status_code == 409
    pending = client.get(path, headers=AUTH).json()["turn_tools"]["check"]
    assert len(pending["faces"]) == 1
    assert client.post(endpoint, headers=AUTH, json={**body, "stage": "settle", "input": {"slots": [1]}}).is_success
    loaded = client.get(path, headers=AUTH).json()
    assert loaded["resource_cards"][-1]["changes"][0]["delta"] == -1

    other_id = client.post("/api/conversations", headers=AUTH, json={"title": "不重复导入"}).json()["id"]
    other = server.ensure_gm_session(other_id)["id"]
    assert client.post(f"/api/gm/sessions/{other}/campaign-bind", headers=AUTH, json={"campaign_id": campaign}).is_success
    with pytest.raises(ValueError, match="已有工作台会话"):
        server._initialize_campaign_quick_state(other, start_authorized=True)


def test_blades_core_zero_and_critical_do_not_use_threat_mechanics(monkeypatch):
    module, _ = server._load_system_preflight_adapter(
        "blades_in_the_dark", "Systems/Blades_in_the_Dark/Runtime/preflight_adapter.py",
    )
    resources = {"schema": module.SCHEMA, "ruleset_version": module.VERSION, "mode": "core_v13", "characters": {
        "pc": {"display_name": "测试角色", "role": "player", "ratings": {"Attune": 2},
               "stress": 0, "blades": 0, "xp": {}},
    }}
    faces = iter([6, 6, 6, 6])
    monkeypatch.setattr(module, "_die", lambda: next(faces))
    scene = {"scene_id": "scene.test"}
    parameters = {"mechanic": "action_roll", "action": "Command", "position": "desperate",
                  "intended_effect": "发出指令"}
    zero = module.BladesCheck.prepare(parameters, resources, scene)
    updated, _, result, changes = zero.settle(resources, zero.cast(), {}, "行动骰", "1", 1)
    assert result["result"] == "成功" and not result["blade"]
    assert updated["characters"]["pc"]["xp"]["Resolve"] == 1 and changes[0]["label"] == "Resolve XP"

    critical = module.BladesCheck.prepare({**parameters, "action": "Attune"}, resources, scene)
    _, _, result, _ = critical.settle(resources, critical.cast(), {}, "行动骰", "2", 2)
    assert result["result"] == "大成功" and result["effect"] == "卓越" and not result["blade"]


def test_real_runtime_receipt_workspace_and_retry(table, monkeypatch):
    client, conversation, base = table
    assert client.post(base + "/rolls", headers=AUTH, json=ROLL).status_code == 409
    bind(client, base)
    runtime = server._load_daggerheart_runtime_module()
    faces = iter([10, 3, 8, 2])
    monkeypatch.setitem(runtime.DaggerheartRollRuntime.roll.__globals__, "_die", lambda _: next(faces))

    invalid = {**ROLL, "input": {**ROLL["input"], "dice": [12, 1]}}
    assert client.post(base + "/rolls", headers=AUTH, json=invalid).status_code == 422
    assert client.post(base + "/rolls", json=ROLL).status_code == 401
    before = client.get(base + "/rolls/shared-roll-1", headers=AUTH)
    assert before.status_code == 404

    first = client.post(base + "/rolls", headers=AUTH, json=ROLL)
    assert first.status_code == 200, first.text
    receipt = first.json()
    assert receipt["committed_revision"] == 1
    assert receipt["metrics"] == [{"label": "总值", "value": 14}]
    assert receipt["resource_changes"] == [{"label": "希望", "delta": 1, "current": 3}]
    assert "912" not in first.text
    for internal in ("test_pc", "host_events", "runtime_snapshot", "view"):
        assert internal not in receipt

    later = {**ROLL, "operation_id": "second-roll", "expected_state_revision": 1, "action": "跃过沟渠",
             "input": {**ROLL["input"], "difficulty": 10, "show_difficulty": True}}
    # Simulate a worker carrying a stale in-memory Runtime for the same table.
    runtime_session_id = "gm-agent-test:" + base.rsplit("/", 1)[-1]
    runtime._ACTIVE_RUNTIME_SESSIONS[runtime_session_id].characters["test_pc"].hope = 0
    assert client.post(base + "/rolls", headers=AUTH, json=later).status_code == 200
    replay = client.post(base + "/rolls", headers=AUTH, json=ROLL)
    assert replay.json() == {**receipt, "status": "replayed"}
    legacy_retry = client.post(base + "/systems/daggerheart/operations", headers=AUTH, json={
        "operation_id": "shared-roll-1", "expected_state_revision": 0, "operation": "quick_roll",
        "input": {"actor_id": "test_pc", "description": "翻过矮墙", "trait_name": "敏捷",
                  "trait_value": 1, "difficulty": 912, "difficulty_visible": False},
    })
    assert legacy_retry.json()["status"] == "replayed"
    stale = {**ROLL, "operation_id": "stale-roll"}
    assert client.post(base + "/rolls", headers=AUTH, json=stale).status_code == 409
    conflict = {**ROLL, "action": "改写已有行动"}
    assert client.post(base + "/rolls", headers=AUTH, json=conflict).status_code == 409

    workspace = client.get(f"/api/gm/workspace/{conversation}", headers=AUTH)
    assert workspace.status_code == 200
    assert not any(metric["label"] == "难度" and metric["value"] == 912
                   for roll in workspace.json()["rolls"] for metric in roll["view"]["metrics"])
    assert "host_events" not in workspace.json()["events"][0]["payload"]
    recent, original = [item["view"] for item in workspace.json()["rolls"]]
    assert {"label": "难度", "value": 10} in recent["metrics"]
    assert original["dice"] == [{"label": "希望骰", "raw": 10, "sides": 12, "tone": "hope"},
                                {"label": "恐惧骰", "raw": 3, "sides": 12, "tone": "fear"}]
    assert {"label": "公式", "value": "10 + 3 + 1"} in original["details"]
    readback = client.get(base + "/rolls/shared-roll-1?details=true", headers=AUTH).json()
    assert readback == {**receipt, "view": original}
    state = client.get(base + "/systems/daggerheart/state", headers=AUTH).json()
    assert state["state_revision"] == 2
    assert state["characters"]["test_pc"]["hope"] == 4


def test_in_flight_claim_and_failed_runtime_do_not_reroll(table, monkeypatch):
    client, _, base = table
    bind(client, base)
    runtime = server._load_daggerheart_runtime_module()
    started = Event()
    release = Event()
    calls = []

    def fail(request):
        calls.append(request["request_id"])
        started.set()
        if not release.wait(5):
            raise RuntimeError("test runtime was not released")
        return {"ok": False}

    monkeypatch.setattr(runtime, "process_request", fail)
    with ThreadPoolExecutor(max_workers=1) as executor:
        first = executor.submit(client.post, base + "/rolls", headers=AUTH, json=ROLL)
        try:
            assert started.wait(5)
            lookup = client.get(base + "/rolls/shared-roll-1", headers=AUTH).json()
            assert lookup["status"] == "executing"
            other = {**ROLL, "operation_id": "competing-roll"}
            assert client.post(base + "/rolls", headers=AUTH, json=other).status_code == 409
        finally:
            release.set()
        assert first.result(timeout=5).status_code == 409
    assert client.get(base + "/rolls/shared-roll-1", headers=AUTH).json()["status"] == "indeterminate"
    assert client.post(base + "/rolls", headers=AUTH, json=ROLL).status_code == 409
    assert calls == ["shared-roll-1"]
    assert client.get(base + "/systems/daggerheart/state", headers=AUTH).json()["state_revision"] == 0


@pytest.mark.parametrize(
    ("outcome", "total", "evasion", "tone"),
    [("命中", 31, 14, "success"), ("未命中", 12, 14, "failure"), ("命中", 0, 0, "success"),
     ("未命中", 12, None, "failure")],
)
def test_adversary_attack_view_shows_target_evasion(outcome, total, evasion, tone):
    view = roll_workflow.project_player_card({
        "component": "DaggerheartAdversaryAttackCard",
        "data": {
            "headline": "守卫的攻击",
            "result": outcome,
            "choices": {"total": total, "target_evasion": evasion},
            "dice": {"d20": [12], "selected_d20": 12},
        },
    })
    expected = [{"label": "攻击总值", "value": total}]
    if evasion is not None:
        expected.append({"label": "目标闪避", "value": evasion})
    assert view["metrics"] == expected
    assert view["verdict"]["tone"] == tone


def test_partial_legacy_record():
    view = roll_workflow.project_player_card({
        "action": "旧记录", "total": 0, "success": False, "difficulty": None,
        "state_snapshot": {"private": "not projected"},
    })
    assert view["outcome"] == "失败"
    assert view["metrics"] == [{"label": "总值", "value": 0}]
    assert view["dice"] == []
    hidden = {"difficulty": 44, "difficulty_visible": False}
    assert not roll_workflow.project_player_card(hidden)["metrics"]
    assert "difficulty" not in roll_workflow.legacy_player_card(hidden)
    assert roll_workflow.project_player_card({"data": {"kind": ["old format"]}})["phase"] == "recorded"


def test_player_can_open_and_roll_the_same_card_after_refresh(table, monkeypatch):
    client, conversation, base = table
    bind(client, base)
    runtime = server._load_daggerheart_runtime_module()
    faces = iter([10, 3])
    monkeypatch.setitem(runtime.DaggerheartRollRuntime.roll.__globals__, "_die", lambda _: next(faces))
    endpoint = base + "/rolls/player"
    messages = f"/api/conversations/{conversation}/messages"
    prompt = client.post(messages, headers=AUTH, json={"role": "assistant", "content": "做一次敏捷检定。"}).json()
    offer = client.post(endpoint + "/offer", headers=AUTH, json=ROLL)
    assert offer.is_success, offer.text
    pending = offer.json()
    assert pending["view"]["phase"] == "declared"
    assert pending["view"]["dice"] == []
    assert "912" not in offer.text
    assert client.get(endpoint + "/current", headers=AUTH).json() == pending
    other = {**ROLL, "operation_id": "other-roll", "expected_state_revision": pending["revision"]}
    assert client.post(endpoint + "/offer", headers=AUTH, json=other).status_code == 409
    command = {"revision": pending["revision"], "choice": "roll"}
    path = f"{endpoint}/{pending['id']}/choose"
    client.post(messages, headers=AUTH, json={"role": "user", "content": "我来掷骰。"})
    final = client.post(path, headers=AUTH, json=command)
    assert final.is_success, final.text
    assert final.json()["view"]["metrics"] == [{"label": "总值", "value": 14}]
    assert final.json()["id"] == pending["id"]
    assert final.json()["choices"] == []
    assert client.post(path, headers=AUTH, json=command).json() == {**final.json(), "status": "replayed"}
    assert client.get(endpoint + "/current", headers=AUTH).json()["id"] == pending["id"]
    conversation_view = client.get(f"/api/conversations/{conversation}", headers=AUTH)
    assert "runtime_snapshot" not in conversation_view.text
    cards = conversation_view.json()["checks"]["cards"]
    assert len(cards) == 1
    assert cards[0]["id"] == pending["id"]
    assert cards[0]["message_id"] == prompt["message_id"]
    assert cards[0]["view"] == final.json()["view"]
    assert not any(metric["label"] == "难度" for metric in cards[0]["view"]["metrics"])


def test_final_choice_starts_one_tool_free_narration(table, monkeypatch):
    client, conversation, base = table
    bind(client, base)
    monkeypatch.setattr(server, "UPSTREAM_BASE_URL", "http://provider.invalid")
    monkeypatch.setattr(server, "UPSTREAM_API_KEY", "local-fixture")
    monkeypatch.setattr(server, "UPSTREAM_API_MODE", "responses")
    calls = []

    async def stream(_client, _url, _headers, body, on_delta):
        calls.append(body)
        assert body["tool_choice"] == "none"
        assert "912" not in str(body)
        assert "翻过矮墙" in body["input"][-1]["content"]
        await on_delta("你翻上墙沿。")
        await on_delta("靴底在湿苔上滑了半步。")
        return {}

    monkeypatch.setattr(server, "_stream_upstream_json", stream)
    endpoint = base + "/rolls/player"
    offered = client.post(endpoint + "/offer", headers=AUTH, json=ROLL).json()
    assert calls == []
    path = f"{endpoint}/{offered['id']}"
    command = {"choice": "roll", "revision": offered["revision"]}
    result = client.post(path + "/choose", headers=AUTH, json=command)
    assert result.status_code == 200, result.text
    assert result.json()["narration"] == "processing"
    assert result.json()["view"]["phase"] == "resolved"
    text = "你翻上墙沿。靴底在湿苔上滑了半步。"
    assert client.get(path + "/narration", headers=AUTH).json() == {"status": "completed", "text": text}
    assert client.post(path + "/choose", headers=AUTH, json=command).json()["narration"] == "completed"
    assert len(calls) == 1
    saved = client.get(f"/api/conversations/{conversation}", headers=AUTH).json()
    assert [item["content"] for item in saved["messages"]] == [text]


@pytest.mark.parametrize(("faces", "difficulty", "expected"), [
    ([6, 9], 12, {"tone": "success", "label": "成功", "qualifier": "带恐惧"}),
    ([8, 3], 20, {"tone": "failure", "label": "失败", "qualifier": "带希望"}),
    ([5, 5], 20, {"tone": "critical", "label": "暴击成功", "qualifier": None}),
])
def test_verdict_follows_runtime_even_with_hidden_difficulty(table, monkeypatch, faces, difficulty, expected):
    client, conversation, base = table
    bind(client, base)
    runtime = server._load_daggerheart_runtime_module()
    supplied_faces = iter(faces)
    monkeypatch.setitem(runtime.DaggerheartRollRuntime.roll.__globals__, "_die", lambda _: next(supplied_faces))
    endpoint = base + "/rolls/player"
    offer = client.post(endpoint + "/offer", headers=AUTH, json={
        **ROLL, "input": {**ROLL["input"], "difficulty": difficulty},
    }).json()
    assert "verdict" not in offer["view"]
    confirmed = client.post(f"{endpoint}/{offer['id']}/choose", headers=AUTH, json={
        "choice": "roll", "revision": offer["revision"],
    }).json()
    assert confirmed["view"]["verdict"] == expected
    assert not any(metric["label"] == "难度" for metric in confirmed["view"]["metrics"])
    cards = client.get(f"/api/conversations/{conversation}", headers=AUTH).json()["checks"]["cards"]
    assert cards[0]["view"]["verdict"] == expected


@pytest.mark.parametrize("choice,hp,armor", [("accept_damage", 3, 0), ("mark_armor", 2, 1)])
def test_enemy_damage_pauses_for_player_armor(table, monkeypatch, choice, hp, armor):
    client, conversation, base = table
    bind(client, base)
    runtime = server._load_daggerheart_runtime_module()
    monkeypatch.setitem(runtime.DaggerheartRollRuntime.roll.__globals__, "_die",
                        lambda sides: 15 if sides == 20 else 8)
    endpoint = base + "/rolls/player"
    offer = client.post(endpoint + "/damage-example", headers=AUTH, json={
        "operation_id": "armor-example", "expected_state_revision": 0,
    })
    assert offer.is_success, offer.text
    pending = offer.json()
    assert [item["label"] for item in pending["choices"]] == ["承受 · 标记 3 生命", "标记 1 护甲 · 标记 2 生命"]
    assert pending["view"]["metrics"] == [{"label": "总值", "value": 16}]
    assert pending["view"]["threshold_comparison"]["effective"] == 16
    assert pending["view"]["threshold_comparison"]["initial_severity"] == 3
    assert "test_pc" not in offer.text and "damage_id" not in offer.text
    before = client.get(base + "/systems/daggerheart/state", headers=AUTH).json()["damage_targets"]["test_pc"]
    assert before["hp_marked"] == before["armor_slots_marked"] == 0
    path = f"{endpoint}/{pending['id']}/choose"
    command = {"revision": pending["revision"], "choice": choice}
    response = client.post(path, headers=AUTH, json=command)
    assert response.is_success, response.text
    assert response.json()["view"]["phase"] == "resolved"
    assert response.json()["view"]["threshold_comparison"]["hp"] == hp
    assert response.json()["view"]["threshold_comparison"]["final_severity"] == hp
    assert client.post(path, headers=AUTH, json=command).json()["status"] == "replayed"
    different_choice = "mark_armor" if choice == "accept_damage" else "accept_damage"
    assert client.post(path, headers=AUTH, json={**command, "choice": different_choice}).status_code == 409
    state = client.get(base + "/systems/daggerheart/state", headers=AUTH).json()
    assert state["state_revision"] == 2
    assert state["damage_targets"]["test_pc"]["hp_marked"] == hp
    assert state["damage_targets"]["test_pc"]["armor_slots_marked"] == armor
    workspace = client.get(f"/api/gm/workspace/{conversation}", headers=AUTH).json()
    settled = next(item["view"] for item in workspace["rolls"]
                   if item["view"].get("kind") == "damage" and item["view"]["phase"] == "resolved")
    assert settled["selected"] == ("标记 1 护甲格后承受伤害" if armor else "直接承受伤害")
    assert {item["label"]: item["delta"] for item in settled["resource_changes"]}["标记生命"] == hp
    assert [die["raw"] for die in settled["dice"]] == [8, 8]
    cards = client.get(f"/api/conversations/{conversation}", headers=AUTH).json()["checks"]["cards"]
    assert len(cards) == 1
    assert cards[0]["view"]["outcome"] == "命中"
    assert [die["raw"] for die in cards[0]["damage"]["dice"]] == [8, 8]
    assert cards[0]["damage"] == response.json()["view"]


def test_triangle_fixture_preserves_dice_positions_and_choice():
    # Synthetic authorized payloads. The second adapter maps presentation only.
    dice = [
        {"slot": i, "status": "ACTIVE", "raw_value": face, "current_value": face}
        for i, face in enumerate([3, 3, 1, 2, 4, 3], 1)
    ]
    fixture = {"view_id": "fixture-view-a", "revision": 2, "recipient_scope": "PLAYER",
               "system_id": "triangle_agency", "ruleset_version": "中文 v22", "mechanic": "ASK_THE_AGENCY",
               "title": "请求机构协助", "phase": "AWAITING_PLAYER_CHOICE", "dice": dice,
               "result": {"success": True, "chaos": 0, "natural_triscendence": True},
               "player_choices": [{"choice_id": "fixture-option", "label": "选择公开奖励"}]}
    view = roll_workflow.project_triangle_player_view(fixture)
    assert view["phase"] == "awaiting_choice"
    assert view["choices"] == ["选择公开奖励"]
    assert view["metrics"] == [{"label": "Chaos", "value": 0}]
    assert view["details"] == [{"label": "特殊结果", "value": "自然三重升华"}]
    assert "fixture-option" not in str(view)

    adjusted_dice = [
        {"slot": i, "status": "ACTIVE", "raw_value": face, "current_value": face}
        for i, face in enumerate([3, 2, 1, 2, 4, 3], 1)
    ]
    adjusted_dice[0].update(status="REMOVED", current_value=None,
                           modifications=[{"kind": "BURNOUT", "before": 3, "after": None}])
    for index in (1, 2):
        die = adjusted_dice[index]
        die.update(current_value=3, modifications=[{"kind": "QA", "before": die["raw_value"], "after": 3}])
    adjusted = {**fixture, "view_id": "fixture-view-b", "revision": 3, "phase": "RESOLVED", "dice": adjusted_dice,
                "result": {"success": True, "chaos": 0, "stability": True}, "player_choices": [],
                "resource_changes": [{"resource_label": "QA", "delta": -2, "current_value_status": "PENDING"}]}
    view = roll_workflow.project_triangle_player_view(adjusted)
    assert view["revision"] == 3
    assert view["verdict"] == {"tone": "success", "label": "成功", "qualifier": "稳定 · 0 混沌"}
    assert view["details"] == [{"label": "特殊结果", "value": "Stability"}]
    assert [die["label"] for die in view["dice"]] == [f"骰位 {i}" for i in range(1, 7)]
    assert view["dice"][0]["removed"] and view["dice"][0]["raw"] == 3
    assert view["dice"][2]["steps"] == [{"label": "QA", "before": 1, "after": 3}]
    assert view["resource_changes"] == [{"label": "QA", "delta": -2, "current": None, "current_pending": True}]
