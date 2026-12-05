import asyncio
import json

from test_gm_runtime import AUTH, appmod, client, isolated_database, make_conversation


def test_world_simulation_uses_normal_gm_turn_and_handoff(monkeypatch, tmp_path):
    sim = appmod.world_simulation
    monkeypatch.setenv("WORLD_SIM_BASE_URL", "https://deepseek.invalid")
    monkeypatch.setenv("WORLD_SIM_MODEL", "deepseek-test")
    monkeypatch.setenv("WORLD_SIM_API_KEY", "unused")
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", True)
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://gm.invalid")
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "unused")
    root = tmp_path / "Campaigns"
    folder = root / "Fixture"
    folder.mkdir(parents=True)
    (folder / "facts.md").write_text("# 交货\n工匠收到订单，正在核对交货窗口。\n", encoding="utf-8")
    (folder / "PREFLIGHT_RUNTIME_MANIFEST.json").write_text(json.dumps({
        "campaign_id": "Fixture",
        "opening_scene_id": "scene.fixture",
        "opening_cast_ids": [],
        "live_location_sections": [{"id": "scene.fixture", "name": "空地", "path": "facts.md", "section": "# 交货"}],
        "lookup_sections": [{"id": "source.delivery", "name": "交货", "path": "facts.md", "section": "# 交货"}],
        "world_simulation": {
            "mode": "automatic", "threads": {"delivery": {
                "name": "交货", "sources": ["source.delivery"], "terms": ["交货"],
                "trigger_terms": ["收到订单"],
                "presentation": {"terms": ["交货"], "scenes": ["scene.fixture"]},
            }},
        },
    }), encoding="utf-8")
    monkeypatch.setattr(appmod, "_campaign_root", lambda: root)
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    state = {"campaign_play": {"scene_id": "scene.fixture", "cast_ids": []}}
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode='campaign',binding_json=?,state_json=? WHERE id=?",
                     (json.dumps({"campaign_id": "Fixture", "status": "active"}), json.dumps(state), sid))

    calls = []
    mode = "advance"
    candidate_id = None
    event = "交货窗口延后一小时。"
    evidence = "你看见了改期告示。"
    duplicate_rounds = 0

    async def provider(_client, url, **kwargs):
        nonlocal duplicate_rounds
        body = kwargs["json"]
        calls.append(url)
        if url == "https://deepseek.invalid/chat/completions":
            document = json.loads(body["messages"][1]["content"])
            assert len((body["messages"][0]["content"] + body["messages"][1]["content"]).encode()) <= sim.MAX_INPUT_BYTES
            assert document["facts"] == {}
            output = {"decision": "propose", "reason": "交货窗口确需调整", "event": event,
                      "evidence_ids": ["sources.1"], "observable": "改期告示",
                      "conditions": ["原交货窗口仍不可用"],
                      "evidence_quotes": {"sources.1": "工匠收到订单"}}
            return appmod.httpx.Response(200, request=appmod.httpx.Request("POST", url), json={"choices": [
                {"finish_reason": "stop", "message": {"content": json.dumps(output)}},
            ]})
        prompt = json.dumps(body.get("input"), ensure_ascii=False)
        if mode == "duplicate":
            duplicate_rounds += 1
            tool_names = {tool["name"] for tool in body["tools"]}
            if duplicate_rounds <= 2:
                assert "inspect_session" in tool_names
                return appmod.httpx.Response(200, json={"output": [{
                    "type": "function_call", "call_id": f"snapshot-{duplicate_rounds}",
                    "name": "inspect_session", "arguments": "{}",
                }]})
            assert "inspect_session" not in tool_names
            assert "相同查询已处理" in prompt
        if mode == "save":
            assert candidate_id in prompt
            handoff = next(tool for tool in body["tools"] if tool["name"] == "stage_session_handoff")
            assert set(handoff["parameters"]["properties"]["world_simulation"]["properties"]) == {"review"}
            arguments = {"confirmed_progress": [], "pending_actions": [], "possible_directions": [],
                         "retrieval_queries": [], "world_simulation": {
                             "review": [{"id": candidate_id, "decision": "adopt"}]}}
            name = "stage_session_handoff"
        else:
            outcome = {"actions": [], "scene_changed": False, "narration": "天空晴朗。"}
            plan = next(tool for tool in body["tools"] if tool["name"] == appmod.gm_turn.PLAN)
            world_schema = plan["parameters"]["$defs"]["Finish"]["properties"].get("world_simulation")
            if mode == "advance":
                assert set(world_schema["properties"]) == {"elapsed_minutes"}
                assert "Review" not in plan["parameters"]["$defs"]
                outcome["world_simulation"] = {"elapsed_minutes": 60}
            if mode == "adopt":
                assert candidate_id in prompt and "未来推论" in prompt
                assert "关键摘录" in prompt and "工匠收到订单" in prompt and "原交货窗口仍不可用" in prompt
                outcome.update(narration=evidence, world_simulation={
                    "review": [{"id": candidate_id, "decision": "adopt", "evidence": evidence}],
                })
            if mode == "irrelevant":
                assert candidate_id not in prompt
                assert world_schema is None
                assert "world_simulation" not in prompt and "后台检查的事务 ID" not in prompt
            arguments = {"intent": "continue_scene", "goal": "观察当下", "actions": [], "npc_ids": [], "outcome": outcome}
            name = appmod.gm_turn.PLAN
        return appmod.httpx.Response(200, json={"output": [
            {"type": "function_call", "call_id": "turn", "name": name, "arguments": json.dumps(arguments)},
        ]})

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", provider)
    headers = {**AUTH, "X-TRPG-GM-Mode": "true"}

    def play(text, key, expected_calls=1):
        client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                    json={"role": "user", "content": text}).raise_for_status()
        response = client.post("/v1/chat/completions", headers={**headers, "X-Client-Turn-Key": key},
                               json={"conversation_id": cid, "messages": []})
        assert response.is_success, response.text
        assert response.json()["trpg_runtime"]["upstream_calls"] == expected_calls
        return response.json()

    def finish_background():
        job = sim.claim(appmod.db_connect)
        assert job and sim.claim(appmod.db_connect) is None
        snapshot = appmod._load_world_simulation_job(job)
        assert snapshot
        result = asyncio.run(sim.infer(snapshot, job["base_minute"]))
        sim.finish(appmod.db_connect, job, "ready", result)
        return job["id"]

    play("一小时过后。", "elapsed")
    assert calls == ["https://gm.invalid/responses"]
    candidate_id = finish_background()
    assert appmod._session_snapshot(sid)["state"].get("campaign_world") is None
    mode = "irrelevant"
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET state_json=json_set(state_json,'$.campaign_play.scene_id',NULL,"
                     "'$.campaign_play.location_name','隔壁花园') WHERE id=?", (sid,))
    play("我看看天空。", "unrelated")
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET state_json=json_set(json_remove(state_json,'$.campaign_play.location_name'),"
                     "'$.campaign_play.scene_id','scene.fixture') WHERE id=?", (sid,))
    mode = "adopt"
    response = play("门边有什么新消息？", "adopt")
    assert response["choices"][0]["message"]["content"] == evidence
    assert candidate_id not in json.dumps(response)
    key = "inference." + candidate_id
    with appmod.db_connect() as conn:
        row = conn.execute("SELECT state_json,state_revision FROM gm_sessions WHERE id=?", (sid,)).fetchone()
        current = json.loads(row["state_json"])
        assert current["campaign_world"]["events"][key]["observation"] == evidence
        revision = row["state_revision"]
    response = client.post(f"/api/gm/sessions/{sid}/state/rollback", headers=AUTH,
                           json={"expected_revision": revision, "reason": "恢复测试基线"})
    assert response.is_success
    with appmod.db_connect() as conn:
        snapshot = appmod._world_simulation_snapshots({"campaign_id": "Fixture", "status": "active"},
                                                     response.json()["state"])[0]["delivery"]
        assert sim.enqueue(conn, sid, "delivery", snapshot["basis"], 60, manual=True) == candidate_id
    assert sim.claim(appmod.db_connect) is None

    # Introduce a distinct confirmed basis to exercise adoption while saving a session.
    with appmod.db_connect() as conn:
        row = conn.execute("SELECT state_json FROM gm_sessions WHERE id=?", (sid,)).fetchone()
        current = json.loads(row["state_json"])
        current["campaign_world"] = {"events": {
            "fixture.update": {"kind": "world_event", "description": "交货新增一项已经确认的条件。"},
        }}
        conn.execute("UPDATE gm_sessions SET state_json=? WHERE id=?", (json.dumps(current), sid))
        snapshot = appmod._world_simulation_snapshots({"campaign_id": "Fixture", "status": "active"}, current)[0]["delivery"]
        assert sim.enqueue(conn, sid, "delivery", snapshot["basis"], 60)
    job = sim.claim(appmod.db_connect)
    revised_snapshot = appmod._load_world_simulation_job(job)
    assert revised_snapshot["rejected"] == [{"direction": event, "reason": "既有采纳已撤销"}]
    document, _ = sim.model_messages(revised_snapshot, job["base_minute"])
    assert all(item["description"] != event for item in document["facts"].values())
    sim.finish(appmod.db_connect, job, "ready", {
        "decision": "propose", "event": event, "reason": "已有新的依据", "evidence_ids": ["campaign_world.events.fixture.update"],
        "actors": [], "observable": None, "opportunity": None, "delay_minutes": 0,
    })
    candidate_id = job["id"]
    mode = "save"
    response = play("保存本场", "save")
    assert response["trpg_runtime"]["session_saved"]
    with appmod.db_connect() as conn:
        saved = conn.execute("SELECT id,state_revision FROM gm_events WHERE session_id=? AND event_type='campaign_session_saved'",
                             (sid,)).fetchone()
        final = conn.execute("SELECT state_json,state_revision FROM gm_sessions WHERE id=?", (sid,)).fetchone()
        assert saved["state_revision"] == final["state_revision"]
        assert "inference." + candidate_id in json.loads(final["state_json"])["campaign_world"]["events"]
    continued = client.post(f"/api/conversations/{cid}/continue-campaign", headers=AUTH,
                            json={"save_id": saved["id"]})
    assert continued.is_success, continued.text
    target = appmod.ensure_gm_session(continued.json()["conversation_id"])
    with appmod.db_connect() as conn:
        item = conn.execute("SELECT session_id,status FROM gm_world_inferences WHERE id=?", (candidate_id,)).fetchone()
        assert item["session_id"] == target["id"] and item["status"] == "adopted"
        assert not conn.execute("SELECT 1 FROM gm_world_inferences WHERE session_id=?", (sid,)).fetchone()
    mode = "duplicate"
    result = play("我望向天空。", "duplicate-lookup", expected_calls=3)
    assert [item["status"] for item in result["trpg_runtime"]["tool_calls"][:2]] == [
        "executed", "duplicate_blocked",
    ]
