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
    "input": {"trait": "敏捷", "modifier": 1, "difficulty": 912},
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
    assert pending["character"] == "藏法" and pending["modifier"] == 0 and pending["difficulty"] is None
    body = {"decision_id": pending["decision_id"], "state_revision": pending["state_revision"]}
    endpoint = path + "/checks/confirm"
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
    assert view["metrics"] == [{"label": "总值", "value": 15}]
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
    assert "test_pc" not in offer.text and "damage_id" not in offer.text
    before = client.get(base + "/systems/daggerheart/state", headers=AUTH).json()["damage_targets"]["test_pc"]
    assert before["hp_marked"] == before["armor_slots_marked"] == 0
    path = f"{endpoint}/{pending['id']}/choose"
    command = {"revision": pending["revision"], "choice": choice}
    response = client.post(path, headers=AUTH, json=command)
    assert response.is_success, response.text
    assert response.json()["view"]["phase"] == "resolved"
    assert client.post(path, headers=AUTH, json=command).json()["status"] == "replayed"
    different_choice = "mark_armor" if choice == "accept_damage" else "accept_damage"
    assert client.post(path, headers=AUTH, json={**command, "choice": different_choice}).status_code == 409
    state = client.get(base + "/systems/daggerheart/state", headers=AUTH).json()
    assert state["state_revision"] == 2
    assert state["damage_targets"]["test_pc"]["hp_marked"] == hp
    assert state["damage_targets"]["test_pc"]["armor_slots_marked"] == armor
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
    assert view["details"] == [{"label": "特殊结果", "value": "Stability"}]
    assert [die["label"] for die in view["dice"]] == [f"骰位 {i}" for i in range(1, 7)]
    assert view["dice"][0]["removed"] and view["dice"][0]["raw"] == 3
    assert view["dice"][2]["steps"] == [{"label": "QA", "before": 1, "after": 3}]
    assert view["resource_changes"] == [{"label": "QA", "delta": -2, "current": None, "current_pending": True}]
