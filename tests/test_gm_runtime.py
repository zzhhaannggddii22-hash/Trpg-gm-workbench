import importlib.util
import json
import os
from pathlib import Path

os.environ['LOCAL_API_KEY'] = 'test-key'
spec = importlib.util.spec_from_file_location('trpg_app', Path(__file__).parents[1] / 'server' / 'app.py')
appmod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(appmod)

from fastapi.testclient import TestClient
import pytest

client = TestClient(appmod.app)
AUTH = {'Authorization': 'Bearer test-key'}


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.setattr(appmod, 'DB_PATH', tmp_path / 'runtime-test.sqlite3')
    # Existing legacy tests explicitly exercise the opt-in remote fallback.
    monkeypatch.setattr(appmod, 'GM_ALLOW_GITHUB_FALLBACK', True)
    appmod.init_db()
    yield


def make_conversation():
    r = client.post('/api/conversations', headers=AUTH, json={'title': 'runtime test'})
    assert r.status_code == 200
    return r.json()['id']


def bind_legacy_conversation(conversation_id, campaign_id):
    """Set up records created when binding an existing conversation was allowed."""
    session_id = appmod.ensure_gm_session(conversation_id)["id"]
    campaign, sources = appmod._campaign_binding_material(campaign_id)
    with appmod.db_connect() as conn:
        row = conn.execute("SELECT * FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        appmod._apply_campaign_binding(conn, row, campaign, sources)


def write_gm_fixture(path, text):
    sections = appmod.GM_SKILL_SECTIONS.get(path.name, ())
    if sections:
        content = "\n".join(line for line in text.splitlines() if not line.startswith("#"))
        text = "# Test Skill\n\n" + "\n\n".join(f"{section}\n\n{content}" for section in sections)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_session_created_once_per_conversation():
    cid = make_conversation()
    a = client.post('/api/gm/sessions', headers=AUTH, json={'conversation_id': cid}).json()['session']
    b = client.post('/api/gm/sessions', headers=AUTH, json={'conversation_id': cid}).json()['session']
    assert a['id'] == b['id']
    assert a['mode'] == 'sandbox'


def test_new_conversation_purpose_is_fixed_and_failed_binding_creates_no_chat(monkeypatch):
    monkeypatch.setattr(appmod, "_discover_campaigns",
                        lambda: [{"id": "one", "title": "One"}, {"id": "two", "title": "Two"}])
    monkeypatch.setattr(appmod, "_load_campaign_bundle", lambda *_: ("", []))

    def create(**settings):
        return client.post("/api/conversations", headers=AUTH, json=settings)

    def session(cid):
        return client.post("/api/gm/sessions", headers=AUTH, json={"conversation_id": cid}).json()["session"]

    for purpose in ("free", "prep"):
        created = create(purpose=purpose)
        assert created.is_success
        cid = created.json()["id"]
        sid = session(cid)["id"]
        assert client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                           json={"campaign_id": "one"}).status_code == 409
        archive = client.get(f"/api/conversations/{cid}/archive", headers=AUTH).json()
        restored = client.post("/api/conversations/import", headers=AUTH, json=archive)
        assert restored.is_success
        restored_id = restored.json()["conversation_id"]
        opened = client.get(f"/api/conversations/{restored_id}", headers=AUTH).json()
        assert opened["turn_tools"]["conversation_purpose"] == purpose

    created = create(purpose="campaign", campaign_id="one")
    assert created.is_success
    cid = created.json()["id"]
    assert session(cid)["mode"] == "campaign"
    opened = client.get(f"/api/conversations/{cid}", headers=AUTH).json()
    assert opened["messages"] == []
    assert opened["turn_tools"]["campaign_id"] == "one"
    assert opened["turn_tools"]["conversation_purpose"] == "campaign"
    assert client.post(f"/api/gm/sessions/{session(cid)['id']}/campaign-bind", headers=AUTH,
                       json={"campaign_id": "two"}).status_code == 409

    before = client.get("/api/conversations", headers=AUTH).json()
    assert create(purpose="campaign").status_code == 400
    assert create(purpose="campaign", campaign_id="missing").status_code == 404
    with appmod.db_connect() as conn:
        conn.execute("INSERT INTO campaign_archives VALUES (?,?)", ("two", appmod.now_iso()))
    assert create(purpose="campaign", campaign_id="two").status_code == 409
    assert client.get("/api/conversations", headers=AUTH).json() == before


def test_state_revision_and_provenance():
    cid = make_conversation()
    session = client.post('/api/gm/sessions', headers=AUTH, json={'conversation_id': cid}).json()['session']
    sid = session['id']
    r = client.patch(f'/api/gm/sessions/{sid}/state', headers=AUTH,
                     json={'expected_revision': 0, 'state': {'inventory': ['key']}})
    assert r.status_code == 200
    assert r.json()['state_revision'] == 1
    stale = client.patch(f'/api/gm/sessions/{sid}/state', headers=AUTH,
                         json={'expected_revision': 0, 'state': {'location': 'hall'}})
    assert stale.status_code == 409
    detail = client.get(f'/api/gm/sessions/{sid}', headers=AUTH).json()['session']
    assert detail['state']['inventory'] == ['key']
    assert detail['events'][0]['provenance'] == 'user_approved'
    assert detail['events'][0]['event_type'] == 'system_applied'


def test_world_facts_use_a_small_turn_projection_and_can_be_recovered():
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    facts = {
        "copper-key": "铜齿钥匙由旧渡口的看守交出。",
        "long": "潮汐圣坛的账本。" * 120,
        **{f"record-{i}": f"仓库盘点记录 {i}。" + "货物的签收情况与标号已经核对。" * 12 for i in range(310)},
    }
    patched = client.patch(f"/api/gm/sessions/{sid}/state", headers=AUTH,
                           json={"expected_revision": 0, "state": {"world_facts": facts}})
    assert patched.is_success
    messages, _ = appmod.build_gm_context(cid, [{"role": "user", "content": "我想起铜齿钥匙是哪里来的。"}])
    prompt = messages[0]["content"]
    assert facts["copper-key"] in prompt
    assert facts["record-309"] in prompt and facts["record-0"] not in prompt
    assert '"total":312' in prompt and len(prompt) < 14000

    default_snapshot = appmod.execute_gm_tool("inspect_session", {}, sid)
    assert facts["record-0"] not in json.dumps(default_snapshot, ensure_ascii=False)
    page = appmod.execute_gm_tool("inspect_session", {"fact_query": "仓库 盘点"}, sid)
    assert len(page["world_fact_matches"]) == 6 and page["next_fact_offset"] == 6
    later = appmod.execute_gm_tool("inspect_session", {"fact_query": "仓库 盘点", "fact_offset": 6}, sid)
    assert not ({item["key"] for item in page["world_fact_matches"]}
                & {item["key"] for item in later["world_fact_matches"]})
    [long_ref] = appmod.execute_gm_tool("inspect_session", {"fact_query": "潮汐圣坛"}, sid)["world_fact_matches"]
    assert "value" not in long_ref
    original = appmod.execute_gm_tool("inspect_session", {"fact_key": long_ref["key"]}, sid)
    assert original["world_fact"]["value"] == facts["long"]
    state = client.get(f"/api/gm/sessions/{sid}", headers=AUTH).json()["session"]["state"]
    assert state["world_facts"] == facts


def test_world_fact_replacement_preserves_independent_records_and_ignores_invalid_links():
    facts = {
        "new": {"entity_id": "place.gate", "text": "城门已封闭。", "supersedes": "old"},
        "old": {"entity_id": "place.gate", "text": "城门起初可通行。"},
        "keeper": {"entity_id": "place.gate", "text": "城门由玛拉看守。"},
        "mistake": {"entity_id": "place.harbor", "text": "港口封闭。", "supersedes": "keeper"},
        "cycle-a": {"supersedes": "cycle-b"},
        "cycle-b": {"supersedes": "cycle-a"},
    }
    assert appmod._world_fact_successors(appmod._world_fact_items(facts)) == {"old": ["new"]}
    projected = appmod._world_facts_for_turn(facts, "城门", [], {})
    assert {item["key"] for item in projected["selected"]} >= {"new", "keeper"}
    assert "old" not in {item["key"] for item in projected["selected"]}


def test_context_inspector_requires_existing_conversation_and_sources(monkeypatch, tmp_path):
    cid = make_conversation()
    root = tmp_path / 'Trpg-gm-workbench'
    for relative in appmod.GM_FILES.values():
        p = root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        write_gm_fixture(p, '# Test source\n\n## 核心职责\n测试内容\n')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    r = client.get(f'/api/gm/context/{cid}', headers=AUTH)
    assert r.status_code == 200
    data = r.json()
    assert data['session_id']
    assert len(data['sources']) == len(appmod.GM_FILES)
    assert sum(item['loaded'] for item in data['sources']) == len(appmod.GM_FILES)
    assert data['state_revision'] == 0
    assert data['source_chars'] > 0


def test_session_creation_rejects_unknown_conversation():
    r = client.post('/api/gm/sessions', headers=AUTH, json={'conversation_id': 'missing'})
    assert r.status_code == 404


def test_registered_tools_are_read_only_and_search_excludes_unbound_campaigns(monkeypatch, tmp_path):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    root = tmp_path / 'workbench'
    for relative in appmod.GM_FILES.values():
        p = root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('# GM source\nneedle phrase in generic source\n', encoding='utf-8')
    secret = root / 'CAMPAIGNS' / 'secret.md'
    secret.parent.mkdir(parents=True)
    secret.write_text('# secret\nneedle phrase campaign secret\n', encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    result = appmod.execute_gm_tool('search_knowledge', {'query': 'needle phrase', 'limit': 8}, session['id'])
    assert result['results']
    assert all('campaign secret' not in hit['excerpt'] for hit in result['results'])
    assert all(hit['read_tool'] == 'read_knowledge_source' for hit in result['results'])
    assert all(hit['source'] == 'local' for hit in result['results'])
    assert appmod.execute_gm_tool('inspect_session', {}, session['id'])['session_id'] == session['id']
    try:
        appmod.execute_gm_tool('patch_state', {'state': {'x': 1}}, session['id'])
        assert False, 'write tool must not exist'
    except ValueError:
        pass


def test_responses_tool_loop_roundtrip(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    monkeypatch.setattr(appmod, 'UPSTREAM_API_MODE', 'responses')
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    payloads = [
        {'output': [{'type': 'function_call', 'id': 'fc_1', 'call_id': 'call_1', 'name': 'inspect_session', 'arguments': '{}'}]},
        {'output_text': '我检查了当前测试桌状态。'}
    ]
    captured = []
    class FakeResponse:
        status_code = 200
        def __init__(self, payload): self._payload = payload
        def json(self): return self._payload
    class FakeClient:
        def __init__(self, *a, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def post(self, url, headers=None, json=None):
            captured.append(json)
            return FakeResponse(payloads.pop(0))
    monkeypatch.setattr(appmod.httpx, 'AsyncClient', FakeClient)
    answer, trace = __import__('asyncio').run(appmod.run_gm_orchestration(
        [{'role': 'system', 'content': 'test'}, {'role': 'user', 'content': '检查状态'}], session['id']))
    assert answer == '我检查了当前测试桌状态。'
    assert trace['rounds'] == 2
    assert trace['tool_calls'][0]['status'] == 'executed'
    assert any(x.get('type') == 'function_call_output' for x in captured[1]['input'])


def test_summary_is_incremental_and_marked_non_canon():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    with appmod.db_connect() as conn:
        for i in range(45):
            conn.execute('INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)',
                         (cid, 'user' if i % 2 == 0 else 'assistant', f'message-{i}', appmod.now_iso()))
    appmod.update_deterministic_summary(cid, session['id'])
    with appmod.db_connect() as conn:
        first = conn.execute('SELECT summary_text,summary_through_message_id FROM gm_sessions WHERE id=?', (session['id'],)).fetchone()
        summary_count = conn.execute('SELECT COUNT(*) FROM gm_summaries WHERE session_id=?', (session['id'],)).fetchone()[0]
        conn.execute("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
                     (cid, 'user', 'new-message', appmod.now_iso()))
    appmod.update_deterministic_summary(cid, session['id'])
    with appmod.db_connect() as conn:
        second = conn.execute('SELECT summary_text,summary_through_message_id FROM gm_sessions WHERE id=?', (session['id'],)).fetchone()
        summary_count2 = conn.execute('SELECT COUNT(*) FROM gm_summaries WHERE session_id=?', (session['id'],)).fetchone()[0]
    assert 'message-' in first['summary_text']
    assert second['summary_through_message_id'] >= first['summary_through_message_id']
    assert summary_count2 <= summary_count + 1


def test_summary_drains_large_backlog_in_order_and_keeps_recent_dialogue(monkeypatch):
    monkeypatch.setattr(appmod, 'GM_RECENT_MESSAGES', 16)
    monkeypatch.setattr(appmod, 'GM_SUMMARY_KEEP', 8)
    monkeypatch.setattr(appmod, 'GM_SUMMARY_TRIGGER', 32)
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)['id']
    ids = []
    with appmod.db_connect() as conn:
        for i in range(100):
            ids.append(conn.execute(
                'INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)',
                (cid, 'user' if i % 2 == 0 else 'assistant', f'line={i:03d}', appmod.now_iso()),
            ).lastrowid)

    for expected_index in [39, 79, 83, 83]:
        appmod.update_deterministic_summary(cid, sid)
        with appmod.db_connect() as conn:
            session = conn.execute('SELECT * FROM gm_sessions WHERE id=?', (sid,)).fetchone()
        assert session['summary_through_message_id'] == ids[expected_index]
        lines = [line.split()[-1] for line in session['summary_text'].splitlines()]
        assert lines == [f'line={i:03d}' for i in range(expected_index + 1)]
    with appmod.db_connect() as conn:
        assert conn.execute('SELECT COUNT(*) FROM gm_summaries WHERE session_id=?', (sid,)).fetchone()[0] == 3
        assert conn.execute('SELECT COUNT(*) FROM messages WHERE conversation_id=?', (cid,)).fetchone()[0] == 100


def test_gm_retrieves_original_dialogue_outside_first_packet(monkeypatch):
    monkeypatch.setattr(appmod, 'GM_RECENT_MESSAGES', 8)
    monkeypatch.setattr(appmod, 'UPSTREAM_API_MODE', 'responses')
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    cid = make_conversation()
    other_cid = make_conversation()
    old_line = '她低声说：银铃钥匙藏在沉井第三阶。'
    with appmod.db_connect() as conn:
        def save(conversation, role, content):
            return conn.execute('INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)',
                                (conversation, role, content, appmod.now_iso())).lastrowid

        old_id = save(cid, 'assistant', '甲' * 12500 + old_line)
        for i in range(1000):
            save(cid, 'user' if i % 2 == 0 else 'assistant', f'继续前进 {i}')
        save(other_cid, 'assistant', '银铃钥匙属于另一桌。')
        save(cid, 'system', '银铃钥匙的内部设置。')
        save(cid, 'assistant', '他离开了。' + appmod.TEST_DIAGNOSTIC_SEPARATOR
             + '这里只列实际装配、门禁和工具记录：银铃钥匙诊断。')
        request_id = save(cid, 'user', '她之前说银铃钥匙放在哪？')

    captured = []

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, headers=None, json=None):
            captured.append(list(json['input']))
            if len(captured) == 1:
                # Simulate a newer message published while the provider is handling this turn.
                with appmod.db_connect() as conn:
                    conn.execute('INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)',
                                 (cid, 'user', '银铃钥匙的未来说法。', appmod.now_iso()))
                return appmod.httpx.Response(200, json={'output': [{
                    'type': 'function_call', 'call_id': 'history', 'name': 'inspect_session',
                    'arguments': '{"query":"银铃钥匙"}',
                }]})
            return appmod.httpx.Response(200, json={'output_text': '她说在沉井第三阶。'})

    monkeypatch.setattr(appmod.httpx, 'AsyncClient', FakeClient)
    response = client.post('/v1/chat/completions', headers={**AUTH, 'X-TRPG-GM-Mode': 'true',
                                                          'X-Client-Turn-Key': str(request_id)},
                           json={'conversation_id': cid, 'messages': [{'role': 'user', 'content': 'client draft'}]})
    assert response.status_code == 200, response.text
    trace = response.json()['trpg_runtime']
    assert trace['input_message_count'] == 8
    assert trace['provider_requests'][0]['history_has_older'] is True
    assert trace['tool_calls'][0]['history_message_ids'] == [old_id]
    assert old_line not in str(captured[0])
    result = next(item for item in captured[1] if item.get('type') == 'function_call_output')
    payload = json.loads(result['output'])
    assert payload['authority'] == 'historical_dialogue'
    [match] = payload['history_matches']
    assert match['message_id'] == old_id
    assert match['role'] == 'assistant' and match['created_at']
    assert match['excerpt'].endswith(old_line)


def test_gm_history_recall_respects_campaign_binding_with_same_second_messages(monkeypatch):
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)['id']
    monkeypatch.setattr(appmod, 'now_iso', lambda: '2026-12-05T09:00:00')
    monkeypatch.setattr(appmod, '_discover_campaigns',
                        lambda: [{'id': 'new-campaign', 'title': 'New campaign'}])
    monkeypatch.setattr(appmod, '_load_campaign_bundle', lambda *args: ('', []))

    def save(content):
        reply = client.post(f'/api/conversations/{cid}/messages', headers=AUTH,
                            json={'role': 'user', 'content': content})
        return reply.json()['message_id']

    prior_campaign_id = save('铜环还在旧战役。')
    bound = client.post(f'/api/gm/sessions/{sid}/campaign-bind', headers=AUTH,
                        json={'campaign_id': 'new-campaign'})
    assert bound.status_code == 409
    bind_legacy_conversation(cid, "new-campaign")
    current_campaign_id = save('铜环在新战役的钟楼。')
    through = save('铜环在哪里？')
    found = appmod.execute_gm_tool('inspect_session', {'query': '铜环'}, sid,
                                  history_through_message_id=through)
    assert [match['message_id'] for match in found['history_matches']] == [current_campaign_id]
    for unavailable in [prior_campaign_id, through]:
        with pytest.raises(ValueError, match='message unavailable'):
            appmod.execute_gm_tool('inspect_session', {'message_id': unavailable}, sid,
                                   history_through_message_id=through)
    focused = appmod.execute_gm_tool('inspect_session', {'message_id': current_campaign_id}, sid,
                                     history_through_message_id=through)
    assert focused['message']['excerpt'] == '铜环在新战役的钟楼。'
    assert focused['neighbors'] == []


def test_history_search_can_narrow_and_page_past_frequent_matches():
    cid = make_conversation()
    other = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    with appmod.db_connect() as conn:
        def save(conversation_id, role, content):
            return conn.execute(
                "INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
                (conversation_id, role, content, appmod.now_iso()),
            ).lastrowid

        original = save(cid, "assistant", "米拉约定子夜在井门碰面。")
        save(other, "assistant", "米拉在另一张桌的井门。")
        for i in range(7):
            save(cid, "assistant", f"市民{i}经过井门。")
        through = save(cid, "user", "问问米拉和井门的事。")

    def search(arguments):
        return appmod.execute_gm_tool("inspect_session", arguments, sid, history_through_message_id=through)

    first = search({"query": "井门"})
    assert len(first["history_matches"]) == 5
    assert original not in [match["message_id"] for match in first["history_matches"]]
    next_page = search({"query": "井门", "before_message_id": first["next_before_message_id"]})
    assert len(next_page["history_matches"]) == 3
    assert next_page["history_matches"][0]["message_id"] == original
    assert not next_page["next_before_message_id"]
    narrowed = search({"terms": ["井门", "米拉"]})
    assert [match["message_id"] for match in narrowed["history_matches"]] == [original]
    assert narrowed["history_matches"][0]["excerpt"] == "米拉约定子夜在井门碰面。"


def test_chat_completions_tool_loop_uses_valid_tool_message_order(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    monkeypatch.setattr(appmod, 'UPSTREAM_API_MODE', 'chat_completions')
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    payloads = [
        {'choices': [{'message': {'role': 'assistant', 'content': None, 'tool_calls': [
            {'id': 'tc1', 'type': 'function', 'function': {'name': 'inspect_session', 'arguments': '{}'}},
            {'id': 'tc2', 'type': 'function', 'function': {'name': 'search_knowledge', 'arguments': '{"query":"GM"}'}}
        ]}}]},
        {'choices': [{'message': {'role': 'assistant', 'content': '完成检查。'}}]}
    ]
    captured = []
    class FakeResponse:
        status_code = 200
        def __init__(self, payload): self._payload = payload
        def json(self): return self._payload
    class FakeClient:
        def __init__(self, *a, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def post(self, url, headers=None, json=None):
            captured.append(json)
            return FakeResponse(payloads.pop(0))
    monkeypatch.setattr(appmod.httpx, 'AsyncClient', FakeClient)
    answer, trace = __import__('asyncio').run(appmod.run_gm_orchestration(
        [{'role': 'system', 'content': 'test'}, {'role': 'user', 'content': 'inspect'}], session['id']))
    assert answer == '完成检查。'
    assert len(trace['tool_calls']) == 2
    second_messages = captured[1]['messages']
    assistant_calls = [m for m in second_messages if m.get('role') == 'assistant' and m.get('tool_calls')]
    tool_results = [m for m in second_messages if m.get('role') == 'tool']
    assert len(assistant_calls) == 1
    assert len(assistant_calls[0]['tool_calls']) == 2
    assert len(tool_results) == 2


def test_tool_rejects_untrusted_argument_shapes():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    for args in [None, [], {'unexpected': True}]:
        try:
            appmod.execute_gm_tool('inspect_session', args, session['id'])
            assert False, 'invalid arguments must be rejected'
        except ValueError:
            pass


def test_gm_chat_route_records_input_and_narration_without_state_promotion(monkeypatch, tmp_path):
    cid = make_conversation()
    root = tmp_path / 'Trpg-gm-workbench'
    for relative in appmod.GM_FILES.values():
        p = root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        write_gm_fixture(p, 'content')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    async def fake_orchestration(messages, session_id, request_key="", **_):
        return 'NPC向你点了点头。', {'rounds': 1, 'tool_calls': [], 'tool_limit': 4}
    monkeypatch.setattr(appmod, 'run_gm_orchestration', fake_orchestration)
    saved = client.post(f'/api/conversations/{cid}/messages', headers=AUTH, json={'role': 'user', 'content': '你好'}).json()
    r = client.post('/v1/chat/completions', headers={**AUTH, 'X-TRPG-GM-Mode': 'true', 'X-Client-Turn-Key': str(saved['message_id'])},
                     json={'conversation_id': cid, 'messages': [{'role': 'user', 'content': 'untrusted client history'}]})
    assert r.status_code == 200
    assert r.json()['choices'][0]['message']['content'] == 'NPC向你点了点头。'
    sid = client.post('/api/gm/sessions', headers=AUTH, json={'conversation_id': cid}).json()['session']['id']
    data = client.get(f'/api/gm/sessions/{sid}', headers=AUTH).json()['session']
    assert {e['event_type'] for e in data['events']} >= {'player_input', 'assistant_narration'}
    assert data['state'] == {}


def test_gm_stream_uses_real_sse_frame_delimiters(monkeypatch, tmp_path):
    cid = make_conversation()
    root = tmp_path / 'Trpg-gm-workbench'
    for relative in appmod.GM_FILES.values():
        p = root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        write_gm_fixture(p, 'content')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    async def fake_orchestration(messages, session_id, request_key="", stream_callback=None, **_):
        if stream_callback:
            await stream_callback('stream ')
            await stream_callback('answer')
        return 'stream answer', {'rounds': 1, 'tool_calls': [], 'tool_limit': 4}
    monkeypatch.setattr(appmod, 'run_gm_orchestration', fake_orchestration)
    saved = client.post(f'/api/conversations/{cid}/messages', headers=AUTH, json={'role': 'user', 'content': 'go'}).json()
    r = client.post('/v1/chat/completions', headers={**AUTH, 'X-TRPG-GM-Mode': 'true', 'X-Client-Turn-Key': str(saved['message_id'])},
                     json={'conversation_id': cid, 'stream': True, 'messages': [{'role': 'user', 'content': 'go'}]})
    assert r.status_code == 200
    assert '\n\n' in r.text
    assert 'stream ' in r.text and 'answer' in r.text
    assert 'data: [DONE]\n\n' in r.text


@pytest.mark.parametrize('detailed', [False, True])
def test_diagnostics_preserve_stream_retry_and_replay(monkeypatch, tmp_path, detailed):
    root = tmp_path / 'knowledge'
    for relative in appmod.GM_FILES.values():
        source = root / relative
        source.parent.mkdir(parents=True, exist_ok=True)
        write_gm_fixture(source, 'private GM source')
    monkeypatch.setattr(appmod, 'APP_ROOT', tmp_path)
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'private relay key')
    if detailed:
        monkeypatch.setenv('GM_TEST_DIAGNOSTICS', '1')
    else:
        monkeypatch.delenv('GM_TEST_DIAGNOSTICS', raising=False)

    calls = 0

    async def fake_orchestration(*args, stream_callback=None, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError('private upstream body')
        await stream_callback('private assistant answer')
        return 'private assistant answer', {'upstream_call_ms': [30], 'tool_calls': [],
                                            'provider_requests': [{'request_bytes': 120, 'source': 'private',
                                                                   'first_upstream_text_ms': 0}]}

    monkeypatch.setattr(appmod, 'run_gm_orchestration', fake_orchestration)
    cid = make_conversation()
    saved = client.post(f'/api/conversations/{cid}/messages', headers=AUTH,
                        json={'role': 'user', 'content': 'private player input'}).json()
    headers = {**AUTH, 'X-TRPG-GM-Mode': 'true', 'X-Client-Turn-Key': str(saved['message_id'])}
    body = {'conversation_id': cid, 'stream': True, 'messages': []}
    with TestClient(appmod.app) as running:
        failed = running.post('/v1/chat/completions', headers=headers, json=body)
        retried = running.post('/v1/chat/completions', headers=headers, json=body)
        replayed = running.post('/v1/chat/completions', headers=headers, json=body)
    turn_id = retried.headers['X-TRPG-Turn-ID']
    assert failed.headers['X-TRPG-Turn-ID'] == replayed.headers['X-TRPG-Turn-ID'] == turn_id
    assert 'private upstream body' in failed.text
    assert all('private assistant answer' in response.text and 'data: [DONE]' in response.text
               for response in (retried, replayed))
    assert calls == 2
    events = appmod.diagnostics.read_events(tmp_path / 'logs', turn_id, 100)
    by_event = {event['event']: event for event in events}
    assert len(events) == (5 if detailed else 3)
    assert len({event['attempt_id'] for event in events}) == 3
    assert by_event['gm_turn_failed']['stage'] == 'orchestration'
    completed = by_event['gm_turn_completed']
    assert completed['first_text_ms'] >= completed['first_upstream_text_ms'] == 0
    assert completed['context_build_ms'] >= 0
    assert completed['upstream_calls'] == 1
    assert completed['upstream_total_ms'] == 30
    if detailed:
        assert 'gm_turn_started' in by_event
        assert completed['upstream_call_ms'] == [30]
        assert completed['upstream_request_bytes'] == [120]
        assert completed['first_upstream_text_by_call_ms'] == [0]
    else:
        assert 'gm_turn_started' not in by_event
        assert 'upstream_call_ms' not in completed
        assert 'upstream_request_bytes' not in completed
        assert 'first_upstream_text_by_call_ms' not in completed
    assert 'gm_turn_replayed' in by_event
    assert 'private' not in json.dumps(events)


def test_event_idempotency_prevents_duplicate_delivery():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    a = appmod.append_gm_event(session['id'], 'player_input', 'player', 'conversation_message', {'text': 'same'}, 0, 'stable-key')
    b = appmod.append_gm_event(session['id'], 'player_input', 'player', 'conversation_message', {'text': 'same'}, 0, 'stable-key')
    assert a == b
    with appmod.db_connect() as conn:
        count = conn.execute('SELECT COUNT(*) FROM gm_events WHERE session_id=?', (session['id'],)).fetchone()[0]
    assert count == 1


def test_tool_loop_cap_requests_final_answer_without_executing_extra_tool(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    monkeypatch.setattr(appmod, 'UPSTREAM_API_MODE', 'responses')
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    monkeypatch.setattr(appmod, 'GM_TOOL_MAX_ROUNDS', 1)
    payloads = [
        {'output': [{'type': 'function_call', 'id': 'fc1', 'call_id': 'c1', 'name': 'inspect_session', 'arguments': '{}'}]},
        {'output': [{'type': 'function_call', 'id': 'fc2', 'call_id': 'c2', 'name': 'inspect_session', 'arguments': '{}'}]},
        {'output_text': '我根据已完成的检查结果继续。'}
    ]
    captured = []
    class FakeResponse:
        status_code = 200
        def __init__(self, payload): self._payload = payload
        def json(self): return self._payload
    class FakeClient:
        def __init__(self, *a, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def post(self, url, headers=None, json=None):
            captured.append(json)
            return FakeResponse(payloads.pop(0))
    monkeypatch.setattr(appmod.httpx, 'AsyncClient', FakeClient)
    answer, trace = __import__('asyncio').run(appmod.run_gm_orchestration(
        [{'role': 'system', 'content': 'test'}, {'role': 'user', 'content': 'inspect'}], session['id']))
    assert answer == '我根据已完成的检查结果继续。'
    assert trace['tool_limit'] == 1
    assert trace['tool_calls'][-1]['status'] == 'iteration_limit'
    assert captured[-1].get('tool_choice') == 'none'


def test_plain_chat_remains_direct_passthrough(monkeypatch):
    monkeypatch.setattr(appmod, 'UPSTREAM_API_MODE', 'chat_completions')
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    captured = []
    class FakeResponse:
        status_code = 200
        text = ''
        def json(self): return {'id': 'upstream-id', 'choices': [{'message': {'role': 'assistant', 'content': 'plain reply'}}]}
    class FakeClient:
        def __init__(self, *a, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def post(self, url, headers=None, json=None):
            captured.append((url, json))
            return FakeResponse()
    monkeypatch.setattr(appmod.httpx, 'AsyncClient', FakeClient)
    r = client.post('/v1/chat/completions', headers=AUTH,
                    json={'model': 'client-model', 'messages': [{'role': 'user', 'content': 'hello'}]})
    assert r.status_code == 200
    assert r.json()['model'] == appmod.HOST_MODEL
    assert captured[0][0].endswith('/chat/completions')
    assert captured[0][1]['messages'] == [{'role': 'user', 'content': 'hello'}]
    assert 'tools' not in captured[0][1]


def test_gm_source_threshold_warns_without_deferring_selected_sections(monkeypatch, tmp_path, caplog):
    root = tmp_path / "workbench"
    runtime = root / appmod.GM_FILES["GM Runtime Context"]
    runtime.parent.mkdir(parents=True)
    runtime.write_text("# Runtime\n" + "r" * 100, encoding="utf-8")
    evidence = root / appmod.GM_ROUTED_FILES["证据与知情"]
    evidence_text = "## 运行摘编\n" + "保密的证据正文。" * 150
    evidence.write_text(evidence_text, encoding="utf-8")
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", root)
    monkeypatch.setattr(appmod, "_resolve_workbench_path", lambda: {"resolved": True, "path": str(root)})
    monkeypatch.setattr(appmod, "GM_GM_SOURCE_MAX_CHARS", 100)

    bundle, sources = appmod._read_gm_sources(selected_labels={"证据与知情"})

    assert evidence_text in bundle
    assert next(item for item in sources if item["name"] == "证据与知情")["loaded"]
    assert not next(item for item in sources if item["name"] == "公正裁决")["loaded"]
    assert "scope=gm_sources" in caplog.text
    assert "threshold=100" in caplog.text
    assert "保密的证据正文" not in caplog.text


def test_preflight_loads_all_protected_gm_core_summaries(monkeypatch, tmp_path):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    root = tmp_path / 'workbench'
    for relative in appmod.GM_FILES.values():
        p = root / relative
        if relative.endswith('06_IMPARTIALITY_AND_ADJUDICATION_DISCIPLINE.md'):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('# Fairness\n\n## 运行摘编\nPreflight 公平裁定基线。', encoding='utf-8')
        else:
            write_gm_fixture(p, '# GM source\n\n## Core section\n测试内容。')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?",
                     (json.dumps({'campaign_id': 'test_campaign', 'campaign_title': 'Test', 'status': 'preparation'}),
                      session['id']))

    messages, inspector = appmod.build_gm_context(cid, [{'role': 'user', 'content': 'Preflight'}])
    core = [item for item in inspector['sources'] if item['path'] in appmod.GM_FILES.values()]
    assert inspector['workflow_only_request']
    assert len(core) == len(appmod.GM_FILES)
    assert all(item['loaded'] and not item['truncated'] for item in core)
    assert all(item['sections'] for item in core)
    assert 'Preflight 公平裁定基线' in messages[0]['content']
    assert '## 主持运行摘编' in messages[0]['content']
    assert '## 人物模拟运行摘编' in messages[0]['content']
    assert '## 叙事呈现运行摘编' in messages[0]['content']
    block = next(item for item in inspector['context_blocks'] if item['name'] == 'GM 核心规范')
    assert block['protected'] is True
    assert block['compression_policy'] == 'exact_no_truncation_no_summarization'


def test_context_inspector_includes_source_revisions_and_sections(monkeypatch, tmp_path):
    cid = make_conversation()
    root = tmp_path / 'workbench'
    for relative in appmod.GM_FILES.values():
        p = root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        write_gm_fixture(p, '# Test source\n\n## Core section\nbody\n')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    appmod.GM_CACHE_SIGNATURE = None
    data = client.get(f'/api/gm/context/{cid}', headers=AUTH).json()
    loaded = [source for source in data['sources'] if source['loaded']]
    assert len(loaded) == len(appmod.GM_FILES)
    assert all(len(source['revision']) == 64 and source['sections'] for source in loaded)


def test_duplicate_tool_call_across_rounds_is_blocked(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    monkeypatch.setattr(appmod, 'UPSTREAM_API_MODE', 'responses')
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    payloads = [
        {'output': [{'type': 'function_call', 'id': 'f1', 'call_id': 'c1', 'name': 'inspect_session', 'arguments': '{}'}]},
        {'output': [{'type': 'function_call', 'id': 'f2', 'call_id': 'c2', 'name': 'inspect_session', 'arguments': '{}'}]},
        {'output_text': '重复调用已被拦截。'}
    ]
    class FakeResponse:
        status_code = 200
        def __init__(self, payload): self._payload = payload
        def json(self): return self._payload
    class FakeClient:
        def __init__(self, *a, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def post(self, url, headers=None, json=None): return FakeResponse(payloads.pop(0))
    monkeypatch.setattr(appmod.httpx, 'AsyncClient', FakeClient)
    answer, trace = __import__('asyncio').run(appmod.run_gm_orchestration(
        [{'role': 'user', 'content': 'inspect'}], session['id']))
    assert answer == '重复调用已被拦截。'
    assert [x['status'] for x in trace['tool_calls']] == ['executed', 'duplicate_blocked']


def test_provider_timeout_is_not_silently_treated_as_tool_success(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    monkeypatch.setattr(appmod, 'UPSTREAM_API_MODE', 'responses')
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    class FakeClient:
        def __init__(self, *a, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def post(self, url, headers=None, json=None):
            raise appmod.httpx.ReadTimeout('simulated timeout')
    monkeypatch.setattr(appmod.httpx, 'AsyncClient', FakeClient)
    try:
        __import__('asyncio').run(appmod.run_gm_orchestration(
            [{'role': 'user', 'content': 'inspect'}], session['id']))
        assert False, 'timeout must propagate'
    except appmod.httpx.TimeoutException:
        pass


def test_responses_plain_chat_adapter_without_tools(monkeypatch):
    monkeypatch.setattr(appmod, 'UPSTREAM_API_MODE', 'responses')
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    captured = []
    class FakeResponse:
        status_code = 200
        text = ''
        def json(self): return {'output_text': 'responses plain reply'}
    class FakeClient:
        def __init__(self, *a, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def post(self, url, headers=None, json=None):
            captured.append((url, json))
            return FakeResponse()
    monkeypatch.setattr(appmod.httpx, 'AsyncClient', FakeClient)
    r = client.post('/v1/chat/completions', headers=AUTH,
                    json={'messages': [{'role': 'user', 'content': 'hello'}]})
    assert r.status_code == 200
    assert r.json()['choices'][0]['message']['content'] == 'responses plain reply'
    assert captured[0][0].endswith('/responses')
    assert 'tools' not in captured[0][1]


def test_state_proposal_requires_explicit_approval_and_revision():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    proposal = appmod.create_state_proposal(session['id'], {'location': 'archive', 'inventory': ['key']}, 'player confirmed pickup', 'proposal-key')
    assert proposal['status'] == 'pending_user_approval'
    snapshot = appmod._session_snapshot(session['id'])
    assert snapshot['state'] == {}
    assert snapshot['state_revision'] == 0
    pid = proposal['proposal_id']
    stale = client.post(f'/api/gm/proposals/{pid}/approve', headers=AUTH, json={'expected_revision': 1})
    assert stale.status_code == 409
    approved = client.post(f'/api/gm/proposals/{pid}/approve', headers=AUTH, json={'expected_revision': 0})
    assert approved.status_code == 200
    assert approved.json()['state']['location'] == 'archive'
    assert approved.json()['state_revision'] == 1
    duplicate = client.post(f'/api/gm/proposals/{pid}/approve', headers=AUTH, json={'expected_revision': 1})
    assert duplicate.status_code == 409
    events = appmod._session_snapshot(session['id'])['events']
    assert any(e['provenance'] == 'user_approved' and e['type'] == 'system_applied' for e in events)


def test_rejected_state_proposal_never_changes_session_state():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    proposal = appmod.create_state_proposal(session['id'], {'location': 'secret room'}, 'possible move')
    rejected = client.post(f"/api/gm/proposals/{proposal['proposal_id']}/reject", headers=AUTH)
    assert rejected.status_code == 200
    snapshot = appmod._session_snapshot(session['id'])
    assert snapshot['state'] == {}
    assert snapshot['state_revision'] == 0


def test_proposal_tool_is_idempotent_and_rejects_private_keys():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    args = {'changes': {'location': 'hall'}, 'reason': 'confirmed move'}
    a = appmod.execute_gm_tool('propose_state_change', args, session['id'], 'same-request')
    b = appmod.execute_gm_tool('propose_state_change', args, session['id'], 'same-request')
    assert a['proposal_id'] == b['proposal_id']
    assert b['notice'].startswith('已存在')
    try:
        appmod.execute_gm_tool('propose_state_change', {'changes': {'_canon': 'bad'}, 'reason': 'x'}, session['id'])
        assert False, 'private keys must be rejected'
    except ValueError:
        pass


def test_proposal_and_event_are_atomic_on_event_failure():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    with appmod.db_connect() as conn:
        conn.execute("CREATE TRIGGER fail_state_proposal BEFORE INSERT ON gm_events "
                     "WHEN NEW.event_type='state_proposal' BEGIN SELECT RAISE(ABORT, 'injected event failure'); END")
    try:
        appmod.create_state_proposal(session['id'], {'location': 'archive'}, 'atomic test', 'atomic-key')
        assert False, 'event failure should abort proposal creation'
    except Exception as exc:
        assert 'injected event failure' in str(exc)
    with appmod.db_connect() as conn:
        proposals = conn.execute('SELECT COUNT(*) FROM gm_proposals WHERE session_id=?', (session['id'],)).fetchone()[0]
        events = conn.execute("SELECT COUNT(*) FROM gm_events WHERE session_id=? AND event_type='state_proposal'", (session['id'],)).fetchone()[0]
    assert proposals == 0
    assert events == 0


def test_tool_observations_are_not_recursively_included_in_session_snapshot():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    appmod.append_gm_event(session['id'], 'tool_observation', 'runtime', 'tool_result',
                           {'result_preview': 'x' * 1200}, 0, 'tool-observation-1')
    appmod.append_gm_event(session['id'], 'player_input', 'player', 'chat', {'text': 'hello'}, 0, 'player-input-1')
    snapshot = appmod._session_snapshot(session['id'])
    assert all(event['type'] != 'tool_observation' for event in snapshot['events'])
    assert any(event['type'] == 'player_input' for event in snapshot['events'])


def test_gm_turn_is_idempotent_and_replays_committed_result(monkeypatch, tmp_path):
    cid = make_conversation()
    root = tmp_path / 'Trpg-gm-workbench'
    for relative in appmod.GM_FILES.values():
        p = root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        write_gm_fixture(p, 'content')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    calls = []
    async def fake_orchestration(messages, session_id, request_key="", **_):
        calls.append(messages)
        return '同一回合只生成一次。', {'rounds': 1, 'tool_calls': [], 'tool_limit': 4}
    monkeypatch.setattr(appmod, 'run_gm_orchestration', fake_orchestration)
    saved = client.post(f'/api/conversations/{cid}/messages', headers=AUTH,
                        json={'role': 'user', 'content': '请回应我'}).json()
    headers = {**AUTH, 'X-TRPG-GM-Mode': 'true', 'X-Client-Turn-Key': str(saved['message_id'])}
    first = client.post('/v1/chat/completions', headers=headers,
                        json={'conversation_id': cid, 'messages': [{'role': 'user', 'content': 'tampered'}]})
    second = client.post('/v1/chat/completions', headers=headers,
                         json={'conversation_id': cid, 'messages': [{'role': 'user', 'content': 'different tampered history'}]})
    assert first.status_code == second.status_code == 200
    assert first.json()['choices'][0]['message']['content'] == second.json()['choices'][0]['message']['content']
    assert len(calls) == 1
    serialized = json.dumps(calls[0], ensure_ascii=False)
    assert '请回应我' in serialized
    assert 'tampered' not in serialized
    with appmod.db_connect() as conn:
        turns = conn.execute('SELECT COUNT(*) FROM gm_turns WHERE conversation_id=?', (cid,)).fetchone()[0]
        assistant_messages = conn.execute("SELECT COUNT(*) FROM messages WHERE conversation_id=? AND role='assistant'", (cid,)).fetchone()[0]
        deliveries = conn.execute('SELECT COUNT(*) FROM gm_deliveries').fetchone()[0]
    assert turns == assistant_messages == deliveries == 1


def test_gm_turn_in_progress_rejects_concurrent_duplicate():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    payload = {'through_message_id': 1, 'gm_mode': True}
    first, replay = appmod._claim_gm_turn(cid, session['id'], 'same-turn', payload)
    assert replay is False
    try:
        appmod._claim_gm_turn(cid, session['id'], 'same-turn', payload)
        assert False, 'processing duplicate must not execute concurrently'
    except appmod.HTTPException as exc:
        assert exc.status_code == 409


def test_gm_turn_status_and_delivery_ack(monkeypatch, tmp_path):
    cid = make_conversation()
    root = tmp_path / 'Trpg-gm-workbench'
    for relative in appmod.GM_FILES.values():
        p = root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        write_gm_fixture(p, 'content')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    async def fake_orchestration(messages, session_id, request_key="", **_):
        return 'delivery payload', {'rounds': 1, 'tool_calls': [], 'tool_limit': 4}
    monkeypatch.setattr(appmod, 'run_gm_orchestration', fake_orchestration)
    saved = client.post(f'/api/conversations/{cid}/messages', headers=AUTH,
                        json={'role': 'user', 'content': 'status'}).json()
    key = str(saved['message_id'])
    response = client.post('/v1/chat/completions', headers={**AUTH, 'X-TRPG-GM-Mode': 'true', 'X-Client-Turn-Key': key},
                           json={'conversation_id': cid, 'messages': [], 'stream': False})
    assert response.status_code == 200
    status = client.get(f'/api/gm/turns/{cid}/{key}', headers=AUTH).json()
    assert status['status'] == 'completed'
    assert status['response']['choices'][0]['message']['content'] == 'delivery payload'
    assert status['delivery_acknowledged'] is False
    turn_id = status['turn_id']
    ack = client.post(f'/api/gm/turns/{turn_id}/acknowledge', headers=AUTH)
    assert ack.status_code == 200
    assert client.get(f'/api/gm/turns/{cid}/{key}', headers=AUTH).json()['delivery_acknowledged'] is True


def test_daggerheart_test_binding_and_operation_receipt_replay(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    class FakeRuntime:
        REQUEST_SCHEMA = 'daggerheart-chat-runtime-request'
        SCHEMA_VERSION = 1
        _workbench_source_revision = 'test-source-revision'
        calls = []
        @classmethod
        def process_request(cls, request):
            cls.calls.append(request)
            return {'ok': True, 'operation': request['operation'],
                    'player_card': {'component': 'DaggerheartRollCard', 'data': {'kind': 'test'}},
                    'host_events': [{'private': 'host-only'}],
                    'state': request['state'], 'runtime_snapshot': {'drafts': {}, 'results': {}}}
    monkeypatch.setattr(appmod, '_DAGGERHEART_RUNTIME_MODULE', FakeRuntime)
    bind = client.post(f"/api/gm/sessions/{session['id']}/systems/daggerheart/test-bind", headers=AUTH)
    assert bind.status_code == 200
    payload = {'operation_id': 'stable-op-1', 'operation': 'quick_roll', 'expected_state_revision': 0,
               'input': {'actor_id': 'test_pc', 'description': 'test action', 'difficulty': 10,
                         'trait_name': '敏捷', 'trait_value': 1}}
    first = client.post(f"/api/gm/sessions/{session['id']}/systems/daggerheart/operations", headers=AUTH, json=payload)
    second = client.post(f"/api/gm/sessions/{session['id']}/systems/daggerheart/operations", headers=AUTH, json=payload)
    assert first.status_code == second.status_code == 200
    assert first.json()['status'] == 'completed'
    assert second.json()['status'] == 'replayed'
    assert len(FakeRuntime.calls) == 1
    assert 'host_events' not in first.json()
    state = client.get(f"/api/gm/sessions/{session['id']}/systems/daggerheart/state", headers=AUTH).json()
    assert state['system_id'] == 'daggerheart'
    assert state['ruleset_version'] == 'Chinese 1.3'


def test_daggerheart_indeterminate_operation_is_never_automatically_replayed(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    class FakeRuntime:
        REQUEST_SCHEMA = 'daggerheart-chat-runtime-request'
        SCHEMA_VERSION = 1
        _workbench_source_revision = 'test-source-revision'
        calls = []
        @classmethod
        def process_request(cls, request):
            cls.calls.append(request)
            raise RuntimeError('simulated process interruption after durable claim')
    monkeypatch.setattr(appmod, '_DAGGERHEART_RUNTIME_MODULE', FakeRuntime)
    client.post(f"/api/gm/sessions/{session['id']}/systems/daggerheart/test-bind", headers=AUTH)
    payload = {'operation_id': 'uncertain-op', 'operation': 'quick_roll', 'expected_state_revision': 0, 'input': {'actor_id': 'test_pc'}}
    first = client.post(f"/api/gm/sessions/{session['id']}/systems/daggerheart/operations", headers=AUTH, json=payload)
    second = client.post(f"/api/gm/sessions/{session['id']}/systems/daggerheart/operations", headers=AUTH, json=payload)
    assert first.status_code == 409
    assert second.status_code == 409
    assert len(FakeRuntime.calls) == 1


def test_daggerheart_context_binds_only_its_system_sources(monkeypatch, tmp_path):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    root = tmp_path / 'workbench'
    for relative in appmod.GM_FILES.values():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        write_gm_fixture(path, '# Generic source\nGeneric GM rules.\n')
    for key in ("公正裁决", "掷骰路由", "系统隔离"):
        relative = appmod.GM_FILES[key] if key in appmod.GM_FILES else appmod.GM_ROUTED_FILES[key]
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("## 运行摘编\n\n核对当前系统与动作。\n", encoding="utf-8")
    index = root / "Systems" / "README.md"
    index.parent.mkdir(parents=True, exist_ok=True)
    index.write_text("```yaml\nsystems:\n  - system_id: daggerheart\n"
                     "    system_entry: Systems/Daggerheart/README.md\n    runtime_support: true\n```\n",
                     encoding="utf-8")
    for relative in appmod.DAGGERHEART_CONTEXT_FILES.values():
        path = root / "Systems" / "Daggerheart" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('## 2. Daggerheart source\nHope and Fear rules.\n', encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    appmod.GM_CACHE_SIGNATURE = None
    appmod.DAGGERHEART_CONTEXT_CACHE_SIGNATURE = None
    # Sandbox does not load Daggerheart material.
    plain, plain_info = appmod.build_gm_context(cid, [{'role': 'user', 'content': 'hello'}])
    assert 'Daggerheart source' not in plain[0]['content']
    # Explicit test binding changes the system scope and loads only its declared sources.
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode='daggerheart_test',binding_json=? WHERE id=?",
                     (json.dumps({'system_id': 'daggerheart', 'ruleset_version': 'Chinese 1.3'}), session['id']))
    bound, bound_info = appmod.build_gm_context(cid, [{'role': 'user', 'content': '怎么进行一次普通检定？'}])
    assert 'Daggerheart /《匕首之心》Core Set，中文版 1.3' in bound[0]['content']
    assert 'Daggerheart source' in bound[0]['content']
    assert len(bound_info['sources']) == len(appmod.GM_FILES) + len(appmod.DAGGERHEART_CONTEXT_FILES) + 2
    assert 'system_state' in bound[0]['content']


def test_daggerheart_operation_id_reuse_with_different_payload_is_rejected(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    class FakeRuntime:
        REQUEST_SCHEMA = 'daggerheart-chat-runtime-request'
        SCHEMA_VERSION = 1
        _workbench_source_revision = 'test-source-revision'
        calls = []
        @classmethod
        def process_request(cls, request):
            cls.calls.append(request)
            return {'ok': True, 'operation': request['operation'], 'player_card': {'data': {}},
                    'host_events': [], 'state': request['state'], 'runtime_snapshot': {}}
    monkeypatch.setattr(appmod, '_DAGGERHEART_RUNTIME_MODULE', FakeRuntime)
    client.post(f"/api/gm/sessions/{session['id']}/systems/daggerheart/test-bind", headers=AUTH)
    base = {'operation_id': 'same-id', 'operation': 'quick_roll', 'expected_state_revision': 0,
            'input': {'actor_id': 'test_pc', 'description': 'one', 'difficulty': 10, 'trait_name': '敏捷', 'trait_value': 1}}
    assert client.post(f"/api/gm/sessions/{session['id']}/systems/daggerheart/operations", headers=AUTH, json=base).status_code == 200
    changed = {**base, 'input': {**base['input'], 'description': 'different'}}
    rejected = client.post(f"/api/gm/sessions/{session['id']}/systems/daggerheart/operations", headers=AUTH, json=changed)
    assert rejected.status_code == 409
    assert len(FakeRuntime.calls) == 1


def test_gm_turn_key_cannot_be_reused_for_different_persisted_input():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    first, replay = appmod._claim_gm_turn(cid, session['id'], 'stable-key', {'through_message_id': 1, 'gm_mode': True})
    assert replay is False
    try:
        appmod._claim_gm_turn(cid, session['id'], 'stable-key', {'through_message_id': 2, 'gm_mode': True})
        assert False, 'same idempotency key with different payload must be rejected'
    except appmod.HTTPException as exc:
        assert exc.status_code == 409


def test_old_draft_runtime_receipt_schema_migrates_to_indeterminate(monkeypatch, tmp_path):
    import sqlite3
    db = tmp_path / 'legacy.sqlite3'
    monkeypatch.setattr(appmod, 'DB_PATH', db)
    conn = sqlite3.connect(db)
    conn.execute('CREATE TABLE conversations(id TEXT PRIMARY KEY,title TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL)')
    conn.execute('CREATE TABLE gm_sessions(id TEXT PRIMARY KEY,conversation_id TEXT NOT NULL UNIQUE,mode TEXT NOT NULL,binding_json TEXT NOT NULL,scene_anchor TEXT NOT NULL,state_json TEXT NOT NULL,state_revision INTEGER NOT NULL,summary_text TEXT NOT NULL,summary_through_message_id INTEGER,created_at TEXT NOT NULL,updated_at TEXT NOT NULL)')
    conn.execute('INSERT INTO conversations VALUES(?,?,?,?)', ('c', 'legacy', 'now', 'now'))
    conn.execute('INSERT INTO gm_sessions VALUES(?,?,?,?,?,?,?,?,?,?,?)', ('legacy-session', 'c', 'sandbox', '{}', '', '{}', 0, '', None, 'now', 'now'))
    conn.execute('CREATE TABLE gm_turns(id TEXT PRIMARY KEY)')
    conn.execute('CREATE TABLE gm_operation_receipts(operation_id TEXT PRIMARY KEY,turn_id TEXT NOT NULL,operation_type TEXT NOT NULL,status TEXT NOT NULL,result_json TEXT,created_at TEXT NOT NULL)')
    conn.execute('INSERT INTO gm_operation_receipts VALUES(?,?,?,?,?,?)', ('legacy-session:old-op', 'legacy-session', 'quick_roll', 'completed', '{}', 'now'))
    conn.commit(); conn.close()
    appmod.init_db()
    with appmod.db_connect() as conn:
        row = conn.execute('SELECT status,request_hash,session_id FROM gm_operation_receipts').fetchone()
    assert row['status'] == 'indeterminate'
    assert row['request_hash'] == 'legacy-unverifiable'
    assert row['session_id'] == 'legacy-session'


def test_knowledge_search_is_local_first_and_does_not_call_github(monkeypatch, tmp_path):
    root = tmp_path / 'workbench'
    doc = root / 'Campaigns' / 'test' / 'CANON.md'
    doc.parent.mkdir(parents=True)
    doc.write_text('# CANON\n阿蔻洛斯的庄园位于北岸。', encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    monkeypatch.setattr(appmod, '_github_tree', lambda: (_ for _ in ()).throw(AssertionError('online fallback should not run')))
    result = appmod._search_knowledge('阿蔻洛斯 庄园', 5)
    assert result['results']
    assert result['results'][0]['source'] == 'local'
    assert result['warnings'] == []


def test_knowledge_search_warns_then_attempts_remote_when_local_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', tmp_path / 'missing-workbench')
    monkeypatch.setattr(appmod, '_knowledge_local_files', lambda: [])
    monkeypatch.setattr(appmod, '_github_tree', lambda: (_ for _ in ()).throw(RuntimeError('offline')))
    result = appmod._search_knowledge('campaign canon', 5)
    assert result['results'] == []
    assert any('本地知识库不可用' in warning for warning in result['warnings'])
    assert any('GitHub 在线回退失败' in warning for warning in result['warnings'])


def test_knowledge_search_prioritizes_active_sources_and_checks_the_readback_revision(monkeypatch, tmp_path):
    root = tmp_path / "workbench"
    campaign = root / "Campaigns" / "lookup"
    manifest = {
        "campaign_id": "lookup",
        "system_id": "cairn",
        "opening_scene_id": "scene.entrance",
        "live_location_sections": [
            {"id": "scene.entrance", "name": "入口", "path": "Scene.md", "section": "## 现行"},
        ],
        "lookup_sections": [
            {"id": "old", "name": "旧入口", "aliases": ["入口"], "path": "Archive/Old.md", "section": "## 旧版"},
            {"id": "restricted", "name": "放行条款", "path": "Notes.md", "section": "## 可读"},
        ],
        "campaign_adapter": {"restricted_sources": [
            {"path": "Notes.md", "access": {"interactive": {"sections": ["## 可读"]}}},
        ]},
    }
    files = {
        campaign / "README.md": "# Lookup campaign\n",
        campaign / "PREFLIGHT_RUNTIME_MANIFEST.json": json.dumps(manifest),
        campaign / "SYSTEM_BINDING.md": "- system_id: cairn\n- ruleset_version: Cairn 2e\n",
        campaign / "Scene.md": "## 现行\n入口现已封闭。\n\n## 补充\n另有入口支线。\n",
        campaign / "Archive/Old.md": "## 旧版\n此前入口开放。\n",
        campaign / "Notes.md": "## 可读\n放行条款。\n\n## 禁读\n隐秘内容。",
        root / "Systems/Cairn/Rule_Reference/RULE.md": "## 条文\n入口处理规则。\n",
        root / "Systems/Blades_in_the_Dark/RULE.md": "## 条文\n其他系统入口。\n",
    }
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    for relative in appmod.GM_FILES.values():
        write_gm_fixture(root / relative, "# GM fixture\n通用主持。")
    for label in ("掷骰路由", "系统隔离"):
        (root / appmod.GM_ROUTED_FILES[label]).write_text("## 运行摘编\n规则来源以系统绑定为准。", encoding="utf-8")
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", root)
    monkeypatch.setattr(appmod, "_campaign_root", lambda: root / "Campaigns")
    sid = appmod.ensure_gm_session(make_conversation())["id"]
    with appmod.db_connect() as db:
        db.execute("UPDATE gm_sessions SET mode='campaign',binding_json=?,state_json=? WHERE id=?",
                   (json.dumps({"campaign_id": "lookup"}), json.dumps({"campaign_play": {
                       "scene_id": "scene.entrance", "cast_ids": [],
                   }}), sid))

    def call(name, args):
        return appmod.execute_gm_tool(name, args, sid)

    result = call("search_knowledge", {"query": "入口", "scope": "campaign"})
    assert set(result["ambiguous_entry_ids"]) == {"scene.entrance", "old"}
    assert result["results"][0]["entry_id"] == "scene.entrance" and result["results"][0]["active"]
    assert result["results"][-1]["kind"] == "research_or_history"
    hit = result["results"][0]
    args = {"path": hit["read_path"], "section": hit["section"], "expected_revision": hit["revision"]}
    assert "已封闭" in call(hit["read_tool"], args)["excerpt"]
    (campaign / "Scene.md").write_text("## 现行\n入口已经重新开放。", encoding="utf-8")
    with pytest.raises(ValueError, match="资料在检索后已更新"):
        call(hit["read_tool"], args)

    rules = call("search_knowledge", {"query": "入口", "scope": "system"})
    assert rules["ruleset_version"] == "Cairn 2e"
    [rule] = rules["results"]
    assert rule["read_path"] == "Systems/Cairn/Rule_Reference/RULE.md"
    assert call(rule["read_tool"], {"path": rule["read_path"], "offset": rule["offset"],
                                   "expected_revision": rule["revision"]})["excerpt"] == rule["excerpt"].rstrip("\n") + "\n"
    assert "入口处理规则" in call(rule["read_tool"], {
        "path": rule["read_path"], "section": "", "view": "full", "expected_revision": "",
    })["excerpt"]
    permitted = call("search_knowledge", {"query": "放行条款", "scope": "campaign"})
    assert permitted["results"][0]["entry_id"] == "restricted"
    assert not call("search_knowledge", {"query": "隐秘内容", "scope": "campaign"})["results"]
    (campaign / "Notes.md").write_text("## 可读附录\n隐秘内容。", encoding="utf-8")
    with pytest.raises(ValueError, match="唯一"):
        call("read_campaign_source", {"path": "Notes.md", "section": "可读"})

    (campaign / "SYSTEM_BINDING.md").write_text("- system_id: blades_in_the_dark\n", encoding="utf-8")
    conflicted = call("search_knowledge", {"query": "入口", "scope": "system"})
    assert not conflicted["results"] and any("系统标识冲突" in warning for warning in conflicted["warnings"])
    with pytest.raises(ValueError, match="系统标识冲突"):
        call("read_knowledge_source", {"path": rule["read_path"]})
    assert "已经重新开放" in call("read_campaign_source", {"path": "Scene.md", "section": "## 现行"})["excerpt"]
    with appmod.db_connect() as db:
        cid = db.execute("SELECT conversation_id FROM gm_sessions WHERE id=?", (sid,)).fetchone()[0]
    messages, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": "怎么进行一次检定？"}])
    assert inspector["context_route"]["bound_system_id"] is None
    assert "暂缓依赖系统规则" in messages[0]["content"]
    assert not any(source["loaded"] and source["path"].startswith("Systems/") for source in inspector["sources"])


def test_exact_registered_section_skips_full_text_scan_without_hiding_fallback(monkeypatch):
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                        json={"campaign_id": "Daggerheart_The_Unfinished_Journey"})
    assert bound.is_success
    scans = []

    def files():
        scans.append(True)
        return []

    monkeypatch.setattr(appmod, "_knowledge_local_files", files)
    monkeypatch.setattr(appmod, "GM_ALLOW_GITHUB_FALLBACK", False)
    hits = appmod.execute_gm_tool("search_knowledge", {"scope": "campaign", "query": "旧钟塔空间布局"}, sid)
    assert [hit["entry_id"] for hit in hits["results"]] == ["location.clock_tower_layout"]
    assert not scans
    appmod.execute_gm_tool("search_knowledge", {"scope": "campaign", "query": "旧钟塔"}, sid)
    assert scans == [True]


def test_source_read_falls_back_to_github_only_after_local_failure(monkeypatch, tmp_path):
    import base64
    root = tmp_path / 'missing'
    monkeypatch.setattr(appmod, 'APP_ROOT', tmp_path)
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_CONFIGURED_PATH', root)
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    class FakeResponse:
        def raise_for_status(self): pass
        def json(self):
            return {'encoding': 'base64', 'content': base64.b64encode('远程权威资料'.encode()).decode()}
    class FakeClient:
        def __init__(self, *args, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def get(self, url):
            assert 'api.github.com/repos/' in url
            return FakeResponse()
    monkeypatch.setattr(appmod.httpx, 'Client', FakeClient)
    content, mode = appmod._read_source_text('GM_Training/SKILL.md')
    assert content == '远程权威资料'
    assert mode == 'github_fallback'


def test_campaign_archive_filters_selection_and_preserves_existing_conversations(monkeypatch, tmp_path):
    root = tmp_path / "Campaigns"
    for name in ("Main", "Trial", "Npc"):
        (root / name).mkdir(parents=True)
        (root / name / "README.md").write_text(f"# {name}\n", encoding="utf-8")
    (root / "CAMPAIGN_CATALOG.json").write_text('{"Main":"campaign","Trial":"test"}', encoding="utf-8")
    monkeypatch.setattr(appmod, "_campaign_root", lambda: root)

    picker_url = "/api/gm/campaigns"
    archive_url = picker_url + "/Main/archive"
    title_url = picker_url + "/Main/title"
    original = make_conversation()
    sid = appmod.ensure_gm_session(original)["id"]
    bind_url = f"/api/gm/sessions/{sid}/campaign-bind"
    assert client.post(bind_url, headers=AUTH, json={"campaign_id": "Main"}).is_success
    listing = client.get(picker_url, headers=AUTH).json()
    assert [campaign["id"] for campaign in listing["campaigns"]] == ["Main"]
    assert [campaign["id"] for campaign in listing["test_campaigns"]] == ["Trial"]
    assert client.patch(title_url, headers=AUTH, json={"title": "  "}).status_code == 400
    assert client.patch(title_url, headers=AUTH, json={"title": "长" * 161}).status_code == 400
    assert client.patch(picker_url + "/Npc/title", headers=AUTH, json={"title": "目录外"}).status_code == 404
    assert client.patch(title_url, headers=AUTH, json={"title": "  新战役名  "}).json() == {"title": "新战役名"}
    assert client.get(picker_url, headers=AUTH).json()["campaigns"][0]["title"] == "新战役名"
    assert client.get(f"/api/gm/workspace/{original}", headers=AUTH).json()["session"]["binding"]["campaign_title"] == "新战役名"

    assert client.patch(archive_url, headers=AUTH, json={"ended": True}).is_success
    appmod.init_db()
    assert client.get(picker_url, headers=AUTH).json()["campaigns"] == []
    manager = client.get("/api/gm/campaign-management", headers=AUTH).json()
    assert [campaign["id"] for campaign in manager["archived"]] == ["Main"]
    assert manager["archived"][0]["title"] == "新战役名"
    assert client.patch(title_url, headers=AUTH, json={"title": "归档后改名"}).is_success
    archive = client.get(archive_url, headers=AUTH).json()
    assert archive["files"] == ["README.md"]
    assert [conversation["id"] for conversation in archive["conversations"]] == [original]
    assert client.get(archive_url, headers=AUTH, params={"path": "README.md"}).json()["content"] == "# Main\n"
    assert client.get(archive_url, headers=AUTH, params={"path": "../Trial/README.md"}).status_code == 404
    assert client.post(bind_url, headers=AUTH, json={"campaign_id": "Main"}).is_success
    other = appmod.ensure_gm_session(make_conversation())["id"]
    new_bind_url = f"/api/gm/sessions/{other}/campaign-bind"
    assert client.post(new_bind_url, headers=AUTH, json={"campaign_id": "Main"}).status_code == 409

    assert client.patch(archive_url, headers=AUTH, json={"ended": False}).is_success
    restored = client.post(new_bind_url, headers=AUTH, json={"campaign_id": "Main"})
    assert restored.is_success
    assert restored.json()["campaign"]["title"] == "归档后改名"
    assert client.get(archive_url, headers=AUTH).status_code == 404


def test_campaign_discovery_and_binding_loads_readonly_campaign_sources(monkeypatch, tmp_path):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    root = tmp_path / 'workbench'
    for relative in appmod.GM_FILES.values():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        write_gm_fixture(path, '# GM source\nCore GM instructions.\n')
    campaign = root / 'Campaigns' / 'Daggerheart_The_Unfinished_Journey'
    campaign.mkdir(parents=True)
    (campaign / 'README.md').write_text('# 未竟之旅\n战役总览。', encoding='utf-8')
    (campaign / 'PREFLIGHT.md').write_text('# Preflight\n玩家明确说开始才进入场景。', encoding='utf-8')
    (campaign / 'CAMPAIGN_STATE.md').write_text('# Campaign State\n状态：准备阶段。', encoding='utf-8')
    (campaign / 'PC_CANGFA.md').write_text('# 藏法\n当前玩家角色。', encoding='utf-8')
    (campaign / 'NPC_01_WOLF_GIRL_GM_ONLY.md').write_text('# GM ONLY\n主持秘密资料。', encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)

    listing = client.get('/api/gm/campaigns', headers=AUTH)
    assert listing.status_code == 200
    assert listing.json()['campaigns'][0]['title'] == '未竟之旅'

    bound = client.post(f"/api/gm/sessions/{session['id']}/campaign-bind", headers=AUTH,
                        json={'campaign_id': 'Daggerheart_The_Unfinished_Journey'})
    assert bound.status_code == 200
    assert bound.json()['status'] == 'preparation'
    assert len([x for x in bound.json()['sources'] if x['loaded']]) == 2
    deferred = next(x for x in bound.json()['sources'] if x['path'].endswith('NPC_01_WOLF_GIRL_GM_ONLY.md'))
    assert deferred['loaded'] is False

    messages, inspector = appmod.build_gm_context(cid, [{'role': 'user', 'content': '你好'}])
    system = messages[0]['content']
    assert '正式战役：未竟之旅' in system
    assert '只有玩家明确说‘开始’才初始化活动资源并进入场景' in system
    assert '主持秘密资料' not in system
    assert inspector['mode'] == 'campaign'


def test_campaign_binding_rejects_path_traversal(monkeypatch, tmp_path):
    root = tmp_path / 'workbench'
    (root / 'Campaigns').mkdir(parents=True)
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    try:
        appmod._load_campaign_bundle('../outside')
        assert False, 'path traversal must be rejected'
    except Exception as exc:
        assert 'Invalid campaign id' in str(exc)


def test_campaign_binding_inspector_and_readonly_source_tool(monkeypatch, tmp_path):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    root = tmp_path / 'workbench'
    for relative in appmod.GM_FILES.values():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        write_gm_fixture(path, '# GM source\nCore GM instructions.\n')
    campaign = root / 'Campaigns' / 'Daggerheart_The_Unfinished_Journey'
    campaign.mkdir(parents=True)
    (campaign / 'README.md').write_text('# 未竟之旅\n战役总览。', encoding='utf-8')
    (campaign / 'PREFLIGHT.md').write_text('# Preflight\n等待玩家明确开始。', encoding='utf-8')
    (campaign / 'CAMPAIGN_STATE.md').write_text('# State\n准备阶段。', encoding='utf-8')
    (campaign / 'PC_CANGFA.md').write_text('# 藏法\n人物卡。', encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)

    unbound = appmod.execute_gm_tool('inspect_campaign_binding', {}, session['id'])
    assert unbound['bound'] is False
    assert unbound['mode'] == 'sandbox'

    bound = client.post(f"/api/gm/sessions/{session['id']}/campaign-bind", headers=AUTH,
                        json={'campaign_id': 'Daggerheart_The_Unfinished_Journey'})
    assert bound.status_code == 200
    inspected = appmod.execute_gm_tool('inspect_campaign_binding', {}, session['id'])
    assert inspected['bound'] is True
    assert inspected['campaign_title'] == '未竟之旅'
    assert inspected['required_files'] == {}
    assert inspected['source_count'] == 0
    assert inspected['engineering_preflight_blockers']

    source = appmod.execute_gm_tool('read_campaign_source', {'path': 'PREFLIGHT.md'}, session['id'])
    assert '等待玩家明确开始' in source['excerpt']
    assert source['source_role'] == 'bound_campaign_reference_readonly'
    with pytest.raises(ValueError):
        appmod.execute_gm_tool('read_campaign_source', {'path': '../../outside.md'}, session['id'])


def test_campaign_session_cannot_create_sandbox_state_proposal(monkeypatch, tmp_path):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    root = tmp_path / 'workbench'
    for relative in appmod.GM_FILES.values():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('# GM source\n', encoding='utf-8')
    campaign = root / 'Campaigns' / 'test-campaign'
    campaign.mkdir(parents=True)
    (campaign / 'README.md').write_text('# Test Campaign', encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    bound = client.post(f"/api/gm/sessions/{session['id']}/campaign-bind", headers=AUTH,
                        json={'campaign_id': 'test-campaign'})
    assert bound.status_code == 200
    with pytest.raises(ValueError, match='仅适用于 Sandbox'):
        appmod.execute_gm_tool('propose_state_change', {'changes': {'x': 1}, 'reason': 'test'}, session['id'])


def test_workbench_resolver_accepts_knowledge_folder_as_repository_root(monkeypatch, tmp_path):
    knowledge_root = tmp_path / "knowledge"
    for relative in appmod.GM_FILES.values():
        path = knowledge_root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# authoritative local file\\n", encoding="utf-8")
    (knowledge_root / "Campaigns").mkdir()
    monkeypatch.setattr(appmod, "APP_ROOT", tmp_path)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_CONFIGURED_PATH", tmp_path / "knowledge" / "Trpg-gm-workbench")
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", tmp_path / "knowledge" / "Trpg-gm-workbench")
    result = appmod._resolve_workbench_path()
    assert result["resolved"] is True
    assert Path(result["path"]) == knowledge_root
    assert appmod.GM_WORKBENCH_PATH == knowledge_root


def test_workbench_resolver_prefers_complete_configured_root(monkeypatch, tmp_path):
    configured = tmp_path / "knowledge" / "custom-root"
    for relative in appmod.GM_FILES.values():
        path = configured / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# configured source\\n", encoding="utf-8")
    monkeypatch.setattr(appmod, "APP_ROOT", tmp_path)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_CONFIGURED_PATH", configured)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", configured)
    result = appmod._resolve_workbench_path()
    assert result["resolved"] is True
    assert Path(result["path"]) == configured


def test_missing_local_gm_source_does_not_call_github_by_default(monkeypatch, tmp_path):
    missing_root = tmp_path / "empty-knowledge"
    monkeypatch.setattr(appmod, "APP_ROOT", tmp_path)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_CONFIGURED_PATH", missing_root)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", missing_root)
    monkeypatch.setattr(appmod, "GM_ALLOW_GITHUB_FALLBACK", False)
    def forbidden(*args, **kwargs):
        raise AssertionError("GitHub fallback must be disabled by default")
    monkeypatch.setattr(appmod.httpx, "Client", forbidden)
    with pytest.raises(RuntimeError, match="在线回退已关闭"):
        appmod._read_source_text("GM_Training/SKILL.md")


def test_startup_does_not_gate_server_on_workbench_setup():
    start_script = (Path(__file__).parents[1] / "start.bat").read_text(encoding="utf-8")
    setup_script = (Path(__file__).parents[1] / "setup-workbench.bat").read_text(encoding="utf-8")
    assert "call setup-workbench.bat" not in start_script
    assert "Invoke-WebRequest" not in setup_script
    assert "Expand-Archive" not in setup_script


def test_full_gm_source_load_from_knowledge_root_without_remote(monkeypatch, tmp_path):
    knowledge_root = tmp_path / "knowledge"
    for relative in appmod.GM_FILES.values():
        path = knowledge_root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        write_gm_fixture(path, "# Local authoritative source\n\n## 核心职责\n本地资料正文。\n")
    monkeypatch.setattr(appmod, "APP_ROOT", tmp_path)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_CONFIGURED_PATH", tmp_path / "knowledge" / "Trpg-gm-workbench")
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", tmp_path / "knowledge" / "Trpg-gm-workbench")
    monkeypatch.setattr(appmod, "GM_ALLOW_GITHUB_FALLBACK", False)
    appmod._resolve_workbench_path()
    bundle, sources = appmod._read_gm_sources(selected_labels=set(appmod.GM_FILES))
    assert len(sources) == len(appmod.GM_FILES)
    assert all(item["source"] == "local" and item["loaded"] for item in sources)
    assert "本地资料正文" in bundle


def test_resolver_finds_nested_repository_root_with_both_gm_and_campaigns(monkeypatch, tmp_path):
    nested = tmp_path / "knowledge" / "Trpg-gm-workbench-main"
    for relative in appmod.GM_FILES.values():
        path = nested / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Local GM source\\n", encoding="utf-8")
    (nested / "Campaigns" / "Example").mkdir(parents=True)
    (nested / "Campaigns" / "Example" / "README.md").write_text("# Example Campaign\\n", encoding="utf-8")
    monkeypatch.setattr(appmod, "APP_ROOT", tmp_path)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_CONFIGURED_PATH", tmp_path / "knowledge" / "Trpg-gm-workbench")
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", tmp_path / "knowledge" / "Trpg-gm-workbench")
    result = appmod._resolve_workbench_path()
    assert result["resolved"] is True
    assert Path(result["path"]) == nested
    assert appmod._campaign_root() == nested / "Campaigns"
    assert appmod._discover_campaigns()[0]["id"] == "Example"


def test_resolver_does_not_accept_gm_only_root_without_campaigns(monkeypatch, tmp_path):
    knowledge = tmp_path / "knowledge"
    for relative in appmod.GM_FILES.values():
        path = knowledge / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# GM source\\n", encoding="utf-8")
    monkeypatch.setattr(appmod, "APP_ROOT", tmp_path)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_CONFIGURED_PATH", knowledge)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", knowledge)
    result = appmod._resolve_workbench_path()
    assert result["resolved"] is True
    assert appmod._campaign_root().is_dir() is False


def test_campaign_list_missing_directory_returns_diagnostic_not_500(monkeypatch, tmp_path):
    monkeypatch.setattr(appmod, "APP_ROOT", tmp_path)
    missing = tmp_path / "knowledge" / "missing-workbench"
    monkeypatch.setattr(appmod, "GM_WORKBENCH_CONFIGURED_PATH", missing)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", missing)
    response = client.get("/api/gm/campaigns", headers=AUTH)
    assert response.status_code == 200
    assert response.json()["campaigns"] == []
    assert "Campaign" in response.json()["warning"]


def test_status_reports_separate_campaign_root(monkeypatch, tmp_path):
    workbench = tmp_path / "knowledge" / "gm"
    campaigns = tmp_path / "knowledge" / "campaign-store" / "Campaigns"
    for relative in appmod.GM_FILES.values():
        path = workbench / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# source\\n", encoding="utf-8")
    (campaigns / "Example").mkdir(parents=True)
    (campaigns / "Example" / "README.md").write_text("# Example\\n", encoding="utf-8")
    monkeypatch.setattr(appmod, "APP_ROOT", tmp_path)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_CONFIGURED_PATH", workbench)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", workbench)
    monkeypatch.setattr(appmod, "GM_ALLOW_GITHUB_FALLBACK", False)
    response = client.get("/api/gm/campaigns", headers=AUTH)
    assert response.status_code == 200
    assert response.json()["campaigns"][0]["id"] == "Example"


def test_campaign_preload_warns_and_preserves_complete_entry_files(monkeypatch, tmp_path, caplog):
    campaign = tmp_path / "knowledge" / "repo" / "Campaigns" / "LongCampaign"
    (campaign / "Sessions").mkdir(parents=True)
    entry = "# Campaign\n" + "A" * 12000
    runtime = "# State\n" + "S" * 12000
    (campaign / "README.md").write_text(entry, encoding="utf-8")
    (campaign / "CAMPAIGN_STATE.md").write_text(runtime, encoding="utf-8")
    (campaign / "Sessions" / "SESSION_01_LOG.md").write_text("B" * 20000, encoding="utf-8")
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", campaign.parents[1])
    monkeypatch.setattr(appmod, "GM_CAMPAIGN_CONTEXT_MAX_CHARS", 5000)

    bundle, sources = appmod._load_campaign_bundle("LongCampaign")

    assert entry in bundle and runtime in bundle
    assert all(not source["truncated"] for source in sources if source["loaded"])
    log_source = next(source for source in sources if source["path"].endswith("SESSION_01_LOG.md"))
    assert not log_source["loaded"]
    assert "scope=campaign_entries" in caplog.text
    assert "threshold=5000" in caplog.text


def test_context_threshold_warns_without_cutting_dialogue_or_summary(monkeypatch, caplog):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    summary = "历史摘要正文" * 600
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET summary_text=? WHERE id=?", (summary, session["id"]))
    monkeypatch.setattr(appmod, "GM_CONTEXT_MAX_CHARS", 100)
    monkeypatch.setattr(appmod, "GM_RECENT_CONTEXT_MAX_CHARS", 50)
    messages = [{"role": "user", "content": "早些时候。" * 100},
                {"role": "assistant", "content": "回答。" * 150},
                {"role": "user", "content": "本轮输入。" * 100}]

    assembled, inspector = appmod.build_gm_context(cid, messages)

    assert assembled[1:] == messages
    assert summary in assembled[0]["content"]
    assert not inspector["history_truncated"]
    assert inspector["context_budget"]["gm_sources_budget_mode"] == "warning_only"
    assert "scope=recent_dialogue" in caplog.text
    assert "scope=assembled_context" in caplog.text
    assert "历史摘要正文" not in caplog.text


def test_modest_history_overflow_keeps_shorter_scene_and_trims_only_the_excess(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    opening = "雨停了。\n\n钟楼在街对面，桥面比石阶低一级。\n\n" + "潮气沿着墙面散开。" * 125
    unique_beat = "灯座旁垂着半条蓝丝带，漆面浮着一圈灰。"
    longest = ("石门在左。\n\n" + "绳影在墙上缓缓摇晃。" * 40 + unique_beat
               + "绳影在墙上缓缓摇晃。" * 460 + "\n\n米拉承诺天亮前会来。")
    with appmod.db_connect() as conn:
        ids = [conn.execute(
            "INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
            (cid, role, content, appmod.now_iso()),
        ).lastrowid for role, content in (
            ("assistant", opening), ("user", "我留在桥头。"), ("assistant", longest), ("user", "我原地等。"),
        )]
    messages, has_older = appmod._load_server_owned_history(cid, ids[-1])
    original_chars = sum(len(item["content"]) for item in messages)
    threshold = original_chars - 800
    monkeypatch.setattr(appmod, "GM_RECENT_CONTEXT_MAX_CHARS", threshold)
    assembled, inspector = appmod.build_gm_context(cid, messages, history_has_older=has_older)
    assert assembled[1]["content"] == opening
    assert assembled[-1]["content"] == messages[-1]["content"]
    assert unique_beat in assembled[3]["content"]
    assert "米拉承诺天亮前会来。" in assembled[3]["content"]
    recent = next(block for block in inspector["context_blocks"] if block["name"] == "近期对话")
    assert recent["history_message_ids"] == [ids[2]]
    assert threshold - 64 <= recent["chars"] <= threshold


@pytest.mark.parametrize("structured", [False, True])
def test_gm_request_fits_long_distinct_history_around_current_input(monkeypatch, structured):
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fake")
    cid = make_conversation()
    prose = "".join(f"第{index}阶石砖上有深浅错落的纹路。" for index in range(800))
    promise = "米拉承诺天亮前会来。"
    original = f"你站在阶梯旁。{prose}{promise}"
    if structured:
        original = "- " + original
    budget = 6000
    monkeypatch.setattr(appmod, "GM_RECENT_CONTEXT_MAX_CHARS", budget)
    current = "我留在桥头，等米拉回来。"
    with appmod.db_connect() as conn:
        previous, reply, boundary = [
            conn.execute(
                "INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
                (cid, role, content, appmod.now_iso()),
            ).lastrowid
            for role, content in (
                ("user", "我答应留在这里。" * 900 if structured else "我回到桥头。"),
                ("assistant", original),
                ("user", current),
            )
        ]
    sent = []

    async def upstream(_client, _url, **kwargs):
        sent.extend(kwargs["json"]["input"])
        return appmod.httpx.Response(200, json={"output_text": "你在桥头等候。"})

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    response = client.post("/v1/chat/completions", headers={**AUTH, "X-TRPG-GM-Mode": "true"},
                           json={"conversation_id": cid, "messages": []})
    assert response.is_success, response.text
    dialogue = [item for item in sent if item.get("role") in ("assistant", "user")]
    assert dialogue[-1] == {"role": "user", "content": current}
    [excerpt] = [item["content"] for item in dialogue if item["role"] == "assistant"]
    assert f"#{reply}" in excerpt and original not in excerpt
    if structured:
        assert f"#{previous}" in dialogue[0]["content"]
    else:
        assert dialogue[0]["content"] == "我回到桥头。"
        assert promise in excerpt
    recent = next(block for block in response.json()["trpg_runtime"]["provider_requests"][0]["context_blocks"]
                  if block["name"] == "近期对话")
    assert recent["chars"] == sum(len(item["content"]) for item in dialogue) <= budget
    assert recent["history_message_ids"] == ([previous, reply] if structured else [reply])
    recovered = appmod.execute_gm_tool("inspect_session", {"message_id": reply},
                                      appmod.ensure_gm_session(cid)["id"], history_through_message_id=boundary)
    assert recovered["message"]["excerpt"] == original[:1600]

    # If the current input itself needs all the space, keep it intact.
    monkeypatch.setattr(appmod, "GM_RECENT_CONTEXT_MAX_CHARS", len(current) - 1)
    messages, _ = appmod._load_server_owned_history(cid, boundary)
    assembled, _ = appmod.build_gm_context(cid, messages)
    assert assembled[1:] == [{"role": "user", "content": current}]


def test_gm_compacts_recent_narration_and_reads_the_original_with_neighbors(monkeypatch):
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fake")
    monkeypatch.setattr(appmod, "GM_RECENT_CONTEXT_MAX_CHARS", 6000)
    cid = make_conversation()
    other = make_conversation()
    condition = "只有红灯熄灭我才打开井门。我不追进钟楼。"
    claim = "守门人声称铜钥匙已交给米拉。"
    correction = "米拉否认拿过钥匙，承诺天亮后回来。"
    closing = "门闩还没打开，行动尚未结算。"
    prose = "风来回拍打灰色的城墙。" * 450
    original = "院里没有灯光。" + prose + claim + prose + correction + prose + closing

    def save(conversation, role, content):
        response = client.post(f"/api/conversations/{conversation}/messages", headers=AUTH,
                               json={"role": role, "content": content})
        return response.json()["message_id"]

    previous = save(cid, "user", condition)
    source = save(cid, "assistant", original)
    follow = save(cid, "user", "我退后两步。")
    other_message = save(other, "assistant", "来自另一张桌。")
    current = save(cid, "user", "我继续等。")
    sent = []

    async def upstream(_client, _url, **kwargs):
        body = kwargs["json"]
        sent.append(list(body["input"]))
        if len(sent) == 1:
            return appmod.httpx.Response(200, json={"output": [{
                "type": "function_call", "call_id": "raw", "name": "inspect_session",
                "arguments": json.dumps({"message_id": source}),
            }]})
        return appmod.httpx.Response(200, json={"output_text": "你继续原地等。"})

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    response = client.post("/v1/chat/completions", headers={**AUTH, "X-TRPG-GM-Mode": "true"},
                           json={"conversation_id": cid, "messages": []})
    assert response.status_code == 200, response.text
    first_reply = next(item["content"] for item in sent[0] if item.get("role") == "assistant")
    assert f"原消息 #{source}" in first_reply and "中间叙述省略" in first_reply
    assert first_reply.index(claim) < first_reply.index(correction) < first_reply.index(closing)
    assert [item["content"] for item in sent[0] if item.get("role") == "user"] == [
        condition, "我退后两步。", "我继续等。",
    ]
    trace = response.json()["trpg_runtime"]
    recent = next(section for section in trace["provider_requests"][0]["context_blocks"]
                  if section["name"] == "近期对话")
    assert recent["history_message_ids"] == [source]
    assert recent["chars"] < 6000 < recent["original_chars"]
    assert trace["tool_calls"][0]["history_message_ids"] == [source, previous, follow]
    [tool] = [item for item in sent[1] if item.get("type") == "function_call_output"]
    result = json.loads(tool["output"])
    assert result["authority"] == "historical_dialogue"
    next_offset = result["message"]["next_offset"]
    assert result["message"]["excerpt"] == original[:next_offset]
    assert [item["message_id"] for item in result["neighbors"]] == [previous, follow]
    assert result["neighbors"][0]["excerpt"] == condition

    sid = appmod.ensure_gm_session(cid)["id"]
    next_page = appmod.execute_gm_tool("inspect_session", {"message_id": source, "offset": next_offset}, sid,
                                       history_through_message_id=current)
    assert next_page["message"]["excerpt"] == original[next_offset:next_page["message"]["next_offset"]]
    assert next_page["neighbors"] == []
    with pytest.raises(ValueError, match="message unavailable"):
        appmod.execute_gm_tool("inspect_session", {"message_id": other_message}, sid,
                               history_through_message_id=current)
    with appmod.db_connect() as conn:
        assert conn.execute("SELECT content FROM messages WHERE id=?", (source,)).fetchone()[0] == original


def test_formal_test_opening_sends_both_skills_and_only_selected_card_sections(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    campaign_id = "Daggerheart_The_Unfinished_Journey"
    bound = client.post(f"/api/gm/sessions/{session['id']}/campaign-bind", headers=AUTH,
                        json={"campaign_id": campaign_id})
    assert bound.status_code == 200
    engineering = appmod._inspect_campaign_preflight(session["id"])
    assert not appmod._campaign_preflight_blockers(engineering)
    fingerprint = appmod._gm_preflight_fingerprint(engineering)
    appmod.append_gm_event(session["id"], "gm_preflight_started", "runtime",
                           "test_engineering_preflight", fingerprint, 0)
    appmod.append_gm_event(session["id"], "gm_preflight_completed", "gm",
                           "test_gm_preflight", {**fingerprint, "status": "READY",
                           "summary": "测试夹具已完成 GM 准备。", "known_limits": []}, 0)
    for role, content in (("assistant", "旧开场已退回"), ("user", "测试")):
        appended = client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                               json={"role": role, "content": content})
    recorded = []

    async def upstream(_client, _url, **kwargs):
        recorded.append(kwargs["json"])
        return appmod.httpx.Response(200, json={"output_text": "**从广场入口望下去**，水漫上石阶。你怎么做？",
                                              "model": "test-model", "reasoning": {"effort": "high"}})

    monkeypatch.setattr(appmod, "GM_REASONING_EFFORT", "high")
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fake")
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    response = client.post("/v1/chat/completions",
                           headers={**AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": str(appended.json()["message_id"])},
                           json={"messages": [], "conversation_id": cid})
    assert response.status_code == 200, response.text
    [request] = recorded
    system = request["input"][0]["content"]
    assert request["input"][1:] == [{"role": "user", "content": "测试"}]
    assert request["tool_choice"] == "auto"
    assert request["reasoning"] == {"effort": "high"}
    assert all(marker in system for marker in (
        "## 主持运行摘编", "## 人物模拟运行摘编",
        "## 叙事呈现运行摘编", "两处救援", "亮色丝带", "黑白头纱", "滑动石门",
        "玻璃工匠把灯罩一只只包进草纸", "### 艾妮娅现场演绎摘编", "### 莉赛特现场演绎摘编"))
    assert system.count("## 开场表演片段") == 2
    assert all(marker not in system for marker in ("狼人身份与私人矛盾", "异端立场", '"sources":', "旧开场已退回"))
    payload = response.json()
    trace = payload["trpg_runtime"]
    assert trace["workflow_gate"]["initialized_now"]
    assert all(s["loaded"] and s["sections"] for s in trace["test_diagnostics"]["skill_sources"])
    assert len(trace["provider_requests"][0]["sources"]) > 7
    assert trace["provider_requests"][0]["reasoning_effort"] == "high"
    assert trace["provider_requests"][0]["provider_reasoning_effort"] == "high"
    answer = payload["choices"][0]["message"]["content"]
    assert "### 测试诊断" in answer and "## 人物模拟运行摘编" in answer
    assert "## 叙事呈现运行摘编" in answer
    assert "焦距组织空间" not in answer
    assert "### 测试诊断" not in appmod._narration_only(answer)
    view = client.get(f"/api/gm/context/{cid}?include_prompt=true", headers=AUTH).json()
    assert view["last_turn_provider_requests"] == trace["provider_requests"]
    read = appmod.execute_gm_tool("read_campaign_source", {
        "path": "Sessions/SESSION_01_OPENING_GM_ONLY.md", "section": "空间布局"}, session["id"])
    assert "### 空间布局" in read["excerpt"] and "### 环境变化" not in read["excerpt"]
    with pytest.raises(ValueError, match="精简片段"):
        appmod.execute_gm_tool("read_campaign_source", {"path": "NPC_01_WOLF_GIRL_CHARACTER_CARD.md"}, session["id"])


def test_active_campaign_uses_short_location_and_only_live_roll_loads_pc_profile():
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    campaign_id = "Daggerheart_The_Unfinished_Journey"
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                        json={"campaign_id": campaign_id})
    assert bound.status_code == 200, bound.text
    with appmod.db_connect() as db:
        binding = json.loads(db.execute("SELECT binding_json FROM gm_sessions WHERE id=?", (sid,)).fetchone()[0])
        binding["status"] = "active"
        db.execute("UPDATE gm_sessions SET binding_json=? WHERE id=?", (json.dumps(binding), sid))

    def assemble(text):
        messages, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": text}])
        return messages[0]["content"], {s.get("load_reason"): s for s in inspector["sources"] if s["loaded"]}

    regular, regular_sources = assemble("我问她接下来想去哪。")
    assert "人物模拟运行摘编" in regular and "叙事呈现运行摘编" in regular
    location = regular_sources["manifest_live_location_section"]
    assert location["sections"] == ["### 旧钟塔地形摘编", "### 两人的原有安排", "### 救援起点"]
    assert location["chars"] < 520 and "找塔莎·维恩" in regular
    assert "后续从本桌已发生的行动接续受力、积水与救援进度" in regular
    assert "现场变化以本桌进展为准" in regular
    assert "### 空间布局（主持时按此保持位置连续）" not in regular
    assert "manifest_live_roll_section" not in regular_sources
    assert "高城社交礼仪" not in regular

    rules, rules_sources = assemble("我问她，再走湿滑的梁需要什么检定，能在掷骰后花希望点用经历吗？")
    profile = rules_sources["manifest_live_roll_section"]
    assert profile["sections"] == ["## 属性", "## 经历"]
    assert "实战自保" in rules and "相关经历在投掷前声明" in rules
    assert "## 职业与能力" not in rules

    args = {"path": location["path"], "section": "空间布局"}
    full = appmod.execute_gm_tool("read_campaign_source", args, sid)
    assert full["chars"] > location["chars"] and full["path"] == args["path"]
    assert appmod.execute_gm_tool("read_campaign_source", {"path": args["path"], "section": ""}, sid)[
        "section"] is None
    with pytest.raises(ValueError, match="资料路径无效"):
        appmod.execute_gm_tool("read_campaign_source", {"path": "../../GM_Training/SKILL.md"}, sid)


@pytest.mark.parametrize(("campaign_id", "alias", "entry_id"), [
    ("Blades_Orlan_Ashes_and_Debts", "派系反应", "faction.response"),
    ("CA01_Zaf", "石桥", "location.marmorbruck"),
    ("NQB01_Runtime_Test", "受潮纸箱", "npc-zs"),
    ("TEST_ONLY_Blades_Orlan_Solo_Preflight", "单人桌协作", "test.solo_cooperation"),
    ("TEST_ONLY_Cairn_VR_Twin_Lakes", "时间循环", "location.deadmill"),
    ("Triangle_Agency_Zafa", "Lauren Cheng", "npc.lauren_cheng"),
    ("Triangle_Agency_Zafa", "程乐言的角色印象", "npc.lauren_impression"),
    ("Triangle_Agency_Zafa", "程乐言的声音", "npc.lauren_voice"),
    ("Triangle_Agency_Zafa", "程乐言的独立行动", "npc.lauren_agency"),
    ("Triangle_Agency_Zafa", "晨会", "scene.springs_briefing"),
    ("Zarek", "奎妮", "npc-queenie"),
])
def test_campaign_reference_manifest_resolves_registered_sections(campaign_id, alias, entry_id):
    sid = appmod.ensure_gm_session(make_conversation())["id"]
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH, json={"campaign_id": campaign_id})
    assert bound.status_code == 200, bound.text
    manifest_path = appmod._campaign_root() / campaign_id / "PREFLIGHT_RUNTIME_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = appmod._live_campaign_entries(manifest)
    for entry in entries.values():
        ref = appmod._registered_source(entry, campaign_id)
        for heading in entry["sections"]:
            source = appmod._read_registered_source(sid, ref, heading, ruleset_version=entry.get("ruleset_version"))
            assert heading in source["excerpt"].splitlines()

    hits = appmod.execute_gm_tool("search_knowledge", {"query": alias}, sid)["results"]
    assert hits[0]["entry_id"] == entry_id
    assert all(hit["path"].startswith(f"Campaigns/{campaign_id}/") for hit in hits if "entry_id" in hit)
    source = appmod.execute_gm_tool("read_campaign_source", {"path": hits[0]["read_path"],
                                                           "section": hits[0]["section"]}, sid)
    assert source["excerpt"].startswith(hits[0]["section"] + "\n")
    assert not any("/Archive/" in entry["path"] or entry["path"].startswith("Archive/") for entry in entries.values())
    blockers = appmod._campaign_preflight_blockers(appmod._inspect_campaign_preflight(sid))
    assert bool(blockers) == (campaign_id not in {"CA01_Zaf", "Triangle_Agency_Zafa"})
    if campaign_id == "Blades_Orlan_Ashes_and_Debts":
        other_campaign = "Systems/Blades_in_the_Dark/Campaigns/DOSKVOL_02_NEW_CREW/README.md"
        with pytest.raises(ValueError, match="独立战役档案"):
            appmod.execute_gm_tool("read_knowledge_source", {"path": other_campaign}, sid)
        hits = appmod.execute_gm_tool("search_knowledge", {"query": "灰栅事务所"}, sid)["results"]
        assert not any(hit["path"].startswith("Systems/Blades_in_the_Dark/Campaigns/") for hit in hits)


def test_explicit_campaign_lookup_reaches_provider_in_one_request(monkeypatch):
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                        json={"campaign_id": "Daggerheart_The_Unfinished_Journey"})
    assert bound.is_success and appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]
    packets = []

    async def upstream(_client, _url, **kwargs):
        packets.append(kwargs["json"])
        return appmod.httpx.Response(200, json={"output_text": "你能看到台阶的走向。"})

    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fake")
    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    posted = client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                         json={"role": "user", "content": "翻一下「开场的环境变化」那一小节。"})
    response = client.post("/v1/chat/completions",
                           headers={**AUTH, "X-TRPG-GM-Mode": "true",
                                    "X-Client-Turn-Key": str(posted.json()["message_id"])},
                           json={"messages": [], "conversation_id": cid})
    assert response.is_success, response.text
    [packet] = packets
    prompt = packet["input"][0]["content"]
    assert prompt.count("### 环境变化") == 1
    assert "按披露条件回答" in prompt
    assert "### 空间布局（主持时按此保持位置连续）" not in prompt
    assert "stage_campaign_scene" in {tool["name"] for tool in packet["tools"]}
    assert '"hp_marked":0' in prompt and '"source_sheet_id"' not in prompt
    trace = response.json()["trpg_runtime"]
    assert any(source.get("load_reason") == "manifest_explicit_lookup"
               for source in trace["provider_requests"][0]["sources"])
    assert trace["tool_calls"] == []


def test_explicit_campaign_lookup_keeps_ambiguous_and_restricted_sources_on_demand(monkeypatch, tmp_path):
    root = tmp_path / "workbench"
    campaign = root / "Campaigns" / "lookup-test"
    campaign.mkdir(parents=True)
    (campaign / "topics.md").write_text("## 准许小节\nPUBLIC\n\n## 仅限预检\nHIDDEN\n", encoding="utf-8")
    manifest = {"campaign_id": campaign.name, "lookup_sections": [
        {"id": "allowed", "name": "正面入口", "aliases": ["入口", "可查"],
         "path": "topics.md", "section": "## 准许小节"},
        {"id": "denied", "name": "后方入口", "aliases": ["入口", "受限"],
         "path": "topics.md", "section": "## 仅限预检"},
    ], "campaign_adapter": {"restricted_sources": [
        {"path": "topics.md", "access": {"interactive": {"sections": ["## 准许小节"]}}}
    ]}}
    (campaign / "PREFLIGHT_RUNTIME_MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", root)
    sid = appmod.ensure_gm_session(make_conversation())["id"]
    with appmod.db_connect() as db:
        db.execute("UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?",
                   (json.dumps({"campaign_id": campaign.name, "status": "active"}), sid))

    def load(query):
        return appmod._load_campaign_play_context(
            sid, campaign.name, location_path="", include_roll_profile=False, state={}, query=query,
            opening=False, include_scene=True, lookup_target=appmod._explicit_campaign_lookup_target(query),
        )[0]

    assert "PUBLIC" in load("查「可查」")
    assert "PUBLIC" in load("查看「准许小节」")
    for query in ("查入口", "查受限", "查可查之后再过去", "我走到正面入口"):
        assert load(query) == ""


def test_zafa_companion_is_listed_under_zafa_instead_of_as_a_campaign():
    listing = client.get("/api/gm/campaigns", headers=AUTH)
    assert listing.status_code == 200
    campaigns = {campaign["id"]: campaign for campaign in listing.json()["campaigns"]}
    assert "Triangle_Agency_Lauren_Cheng" not in campaigns
    zafa = campaigns["Triangle_Agency_Zafa"]
    assert zafa["system_id"] == "triangle_agency"
    prefix = "Campaigns/Triangle_Agency_Zafa/人物档案/"
    assert {prefix + name for name in (
        "程乐言_同行特工人物卡.md", "Lauren_Cheng_正式人物卡.md", "Lauren_Cheng_GM_ONLY.md",
    )} <= set(zafa["files"])


def test_campaign_scene_changes_only_with_completed_turn_and_loads_new_sources(monkeypatch):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", False)
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                        json={"campaign_id": "Daggerheart_The_Unfinished_Journey"})
    assert bound.status_code == 200, bound.text
    assert appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]
    before = {"scene_id": "scene.old_clock_tower", "cast_ids": ["npc.anya_lowen", "npc.lisette_veylan"]}
    after = {"scene_id": "scene.clock_tower_landing", "cast_ids": ["npc.anya_lowen"]}

    def scene_state():
        with appmod.db_connect() as db:
            return json.loads(db.execute("SELECT state_json FROM gm_sessions WHERE id=?", (sid,)).fetchone()[0])["campaign_play"]

    assert scene_state() == before
    hits = appmod.execute_gm_tool("search_knowledge", {"query": "亮丝带姑娘"}, sid)["results"]
    assert hits[0]["entry_id"] == "npc.anya_lowen"
    assert hits[0]["section"] == "### 艾妮娅现场演绎摘编"
    extended = appmod.execute_gm_tool("read_campaign_source", {
        "path": hits[0]["read_path"], "section": "### 表达方式与现场演绎",
    }, sid)
    assert extended["excerpt"].startswith("### 表达方式与现场演绎\n")

    recorded = []
    follow = "你沿石阶走到入口平台。艾妮娅跟着你爬上石阶。"
    scenario = {"target": None, "fail": False, "expected_state": before, "answer": "你稳住了身形。"}

    async def upstream(_client, _url, **kwargs):
        body = kwargs["json"]
        recorded.append(body)
        if scenario["target"] is not None and not any(item.get("type") == "function_call_output" for item in body["input"]):
            return appmod.httpx.Response(200, json={"output": [{"type": "function_call", "call_id": "scene",
                "name": "stage_campaign_scene", "arguments": json.dumps(scenario["target"])}]})
        assert scene_state() == scenario["expected_state"]
        if scenario["fail"]:
            return appmod.httpx.Response(503, text="provider unavailable")
        return appmod.httpx.Response(200, json={"output_text": scenario["answer"]})

    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fake")
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)

    def send(text=None, key=None):
        if text is not None:
            msg = client.post(f"/api/conversations/{cid}/messages", headers=AUTH, json={"role": "user", "content": text})
            key = str(msg.json()["message_id"])
        response = client.post("/v1/chat/completions",
                               headers={**AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": key},
                               json={"messages": [], "conversation_id": cid})
        return response, key

    response, _ = send("我留在入口，往入口平台看看。")
    assert response.status_code == 200, response.text
    assert scene_state() == before and len(recorded) == 1
    prompt = recorded[-1]["input"][0]["content"]
    assert "旧钟塔地形摘编" in prompt and "scene.clock_tower_landing" in prompt
    assert "### 艾妮娅现场演绎摘编" in prompt and "### 莉赛特现场演绎摘编" in prompt
    assert "边动手边修正指令" in prompt and "一次给一个具体指引" in prompt
    assert "写出接话的时机" in prompt
    assert "想到新点子顺口就邀人一起" in prompt and "偶尔把旁人的玩笑照字面往前推半步" in prompt
    assert "你刚才还说太亮，拿到外头再看嘛" in prompt and "凳子搁在这儿" in prompt
    assert "闲聊也有手头的事" in prompt and "按同一次交流组织段落" in prompt
    assert "爱甜点、鲜亮织物、戏剧" in prompt and "闲时泡茶、缝衣补线" in prompt
    assert "### 表达方式与现场演绎" not in prompt and "### 现场表达与互动" not in prompt
    sources = response.json()["trpg_runtime"]["provider_requests"][0]["sources"]
    cast_sources = [source for source in sources if source.get("load_reason") == "manifest_live_cast_section"]
    assert len(cast_sources) == 2
    assert all(0 < source["chars"] <= 1000 and not source["truncated"] for source in cast_sources)
    scenario["target"] = {**after, "movement": {
        "party": {"from_location": before["scene_id"], "excerpt": "你沿石阶走到入口平台。"},
    }}
    rejected, _ = send("我独自沿石阶走到入口平台。")
    assert rejected.status_code == 502 and scene_state() == before
    scenario["target"]["movement"]["npc.anya_lowen"] = {
        "from_location": before["scene_id"], "excerpt": "艾妮娅跟着你爬上石阶。",
    }
    incomplete, _ = send("我沿石阶走到入口平台，只有亮丝带姑娘跟过来。")
    assert incomplete.status_code == 502 and scene_state() == before
    scenario.update(fail=True, answer=follow)
    failed, retry_key = send("我沿石阶走到入口平台，只有亮丝带姑娘跟过来。")
    assert failed.status_code == 502 and scene_state() == before
    scenario["fail"] = False
    success, _ = send(key=retry_key)
    assert success.status_code == 200, success.text
    assert success.json()["trpg_runtime"]["campaign_scene_changed"] is True
    assert "_scene_update" not in success.json()["trpg_runtime"]
    assert scene_state() == after
    with appmod.db_connect() as db:
        state = json.loads(db.execute("SELECT state_json FROM gm_sessions WHERE id=?", (sid,)).fetchone()[0])
        assert state["campaign_npc_locations"] == {
            "npc.anya_lowen": after["scene_id"], "npc.lisette_veylan": before["scene_id"],
        }
    upstream_calls = len(recorded)
    replay, _ = send(key=retry_key)
    assert replay.status_code == 200 and len(recorded) == upstream_calls
    scenario.update(target=None, expected_state=after)
    response, _ = send("我问亮丝带姑娘，这里有哪些能用的东西。")
    assert response.status_code == 200, response.text
    prompt = recorded[-1]["input"][0]["content"]
    assert "## 10. 入口平台现场" in prompt and "### 艾妮娅现场演绎摘编" in prompt
    assert all(heading not in prompt for heading in (
        "### 旧钟塔地形摘编", "### 救援起点", "### 莉赛特现场演绎摘编",
    ))
    with appmod.db_connect() as db:
        assert db.execute("SELECT COUNT(*) FROM gm_events WHERE session_id=? AND event_type='campaign_scene_changed'", (sid,)).fetchone()[0] == 1

    improvised = {"scene_id": None, "cast_ids": [], "location_name": "钟塔旁的小巷"}
    scenario.update(target={**improvised, "movement": {
        "party": {"from_location": after["scene_id"], "excerpt": "你从平台走下石阶，拐进钟塔旁的小巷。"},
    }}, answer="你从平台走下石阶，拐进钟塔旁的小巷。")
    response, _ = send("我离开旧钟塔，走进没见过的小巷。")
    assert response.status_code == 200, response.text
    assert scene_state() == improvised
    scenario.update(target=None, expected_state=improvised)
    response, _ = send("我观察巷子里有什么。")
    assert response.status_code == 200, response.text
    assert "## 10. 入口平台现场" not in recorded[-1]["input"][0]["content"]
    session_url = f"/api/gm/sessions/{sid}"
    revision = client.get(session_url, headers=AUTH).json()["session"]["state_revision"]
    refused = client.post(session_url + "/state/rollback", headers=AUTH,
                          json={"expected_revision": revision, "reason": "后续叙事已经发生"})
    assert refused.status_code == 409 and scene_state() == improvised

    scenario.update(target={**after, "cast_ids": [], "movement": {
        "party": {"from_location": improvised["location_name"], "excerpt": "你折回钟塔的入口平台。"},
    }}, answer="你折回钟塔的入口平台。")
    response, _ = send("我折回钟塔的入口平台。")
    assert response.status_code == 200, response.text
    restored = client.post(session_url + "/state/rollback", headers=AUTH,
                           json={"expected_revision": revision + 1, "reason": "玩家决定留在小巷"})
    assert restored.status_code == 200, restored.text
    assert restored.json()["state_revision"] == revision + 2
    assert scene_state() == improvised


def test_campaign_world_records_validate_causes_and_rollback():
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    assert client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                       json={"campaign_id": "Daggerheart_The_Unfinished_Journey"}).status_code == 200
    url = f"/api/gm/sessions/{sid}/state"

    def update(revision, **changes):
        return client.patch(url, headers=AUTH, json={"expected_revision": revision, "state": {
            "campaign_world": {"reason": "桌上已确认", **changes},
        }})

    npc = {"name": "艾妮娅", "goal": "守住村口", "activity": "巡逻", "relationships": {"pc": "信任"}}
    action = {"kind": "player_action", "actors": ["pc"], "description": "玩家将地图交给艾妮娅"}
    consequence = {"trigger": "map_given", "description": "巡逻队将在日落前检查市集入口", "due": "日落前"}
    start = update(0, npcs={"npc.anya_lowen": npc}, events={"map_given": action},
                   consequences={"patrol": consequence})
    assert start.status_code == 200, start.text
    assert update(0, npcs={"npc.anya_lowen": npc}).status_code == 409
    assert update(1, events={"ghost": {**action, "causes": ["ghost"]}}).status_code == 422
    assert update(1, events={"map_given": action}).status_code == 422
    denied = update(1, consequences={"patrol": {**consequence, "resolved_by": "map_given"}})
    assert denied.status_code == 422
    resolved = update(1, npcs={"npc.anya_lowen": {**npc, "activity": "检查市集入口"}},
                      events={"patrol_arrives": {"kind": "npc_action", "description": "巡逻队抵达",
                                                 "causes": ["map_given"]}},
                      consequences={"patrol": {**consequence, "resolved_by": "patrol_arrives"}})
    assert resolved.status_code == 200, resolved.text
    aliases = appmod.execute_gm_tool("inspect_session", {"fact_query": "亮丝带姑娘"}, sid)
    assert any(item["key"] == "campaign_world.npcs.npc.anya_lowen" for item in aliases["world_fact_matches"])
    result = appmod.execute_gm_tool("inspect_session", {"fact_key": "campaign_world.events.patrol_arrives"}, sid)
    assert result["world_fact"]["value"]["causes"] == ["map_given"]
    rollback = client.post(url + "/rollback", headers=AUTH,
                           json={"expected_revision": 2, "reason": "更正巡逻队抵达时间"})
    assert rollback.status_code == 200, rollback.text
    restored = rollback.json()
    assert restored["state_revision"] == 3
    world = restored["state"]["campaign_world"]
    assert world["npcs"]["npc.anya_lowen"]["activity"] == "巡逻"
    assert world["consequences"]["patrol"]["resolved_by"] is None
    assert list(world["events"]) == ["map_given"]
    assert client.post(url + "/rollback", headers=AUTH,
                       json={"expected_revision": 2, "reason": "重复请求"}).status_code == 409


def test_village_gate_npc_stays_behind_without_independent_movement():
    continuity = appmod.scene_continuity
    before = {"scene_id": "village_gate", "cast_ids": ["keeper"]}
    market = {"scene_id": "market", "cast_ids": []}
    party = {"party": {"from_location": "village_gate", "excerpt": "你沿石板路走到市集。"}}
    locations, _ = continuity.validate_transition(before, market, {"keeper": "village_gate"}, party)
    assert locations["keeper"] == "village_gate"
    arrival = {**market, "cast_ids": ["keeper"]}
    with pytest.raises(ValueError, match="keeper"):
        continuity.validate_transition(before, arrival, locations, party)
    with pytest.raises(ValueError, match="village_gate"):
        continuity.validate_transition(market, arrival, locations, {
            "keeper": {"from_location": "market", "excerpt": "她推开了店门。"},
        })
    moved, staged = continuity.validate_transition(market, arrival, locations, {
        "keeper": {"from_location": "village_gate", "excerpt": "她把门岗交给同伴，沿石板路赶了过来。"},
    })
    assert moved["keeper"] == "market"
    with pytest.raises(RuntimeError, match="最终叙事缺少"):
        continuity.check_delivery("她就在商贩旁边。", {"evidence": staged}, False)
    continuity.check_delivery("市集上人声鼎沸。她把门岗交给同伴，沿石板路赶了过来。", {"evidence": staged}, False)


def configure_test_l3_provider(monkeypatch, mode="responses"):
    monkeypatch.setenv("L3_NPC_BASE_URL", "https://npc-relay.invalid/v1")
    monkeypatch.setenv("L3_NPC_API_KEY", "npc-test-key")
    monkeypatch.setenv("L3_NPC_MODEL", "npc-test-model")
    monkeypatch.setenv("L3_NPC_API_MODE", mode)


def test_named_l3_provider_uses_only_its_own_configuration(monkeypatch):
    configure_test_l3_provider(monkeypatch)
    assert appmod.l3_npc.configured_provider("anya") is None
    monkeypatch.setenv("L3_NPC_ANYA_BASE_URL", "https://anya.invalid/v1/")
    monkeypatch.setenv("L3_NPC_ANYA_MODEL", "anya-model")
    assert appmod.l3_npc.configured_provider("anya") is None
    monkeypatch.setenv("L3_NPC_ANYA_API_KEY", "anya-test-key")
    monkeypatch.setenv("L3_NPC_ANYA_API_MODE", "chat_completions")
    provider = appmod.l3_npc.configured_provider("anya")
    assert (provider.base_url, provider.model, provider.mode) == (
        "https://anya.invalid/v1", "anya-model", "chat_completions")


@pytest.mark.parametrize("protocol", ["responses", "chat_completions"])
def test_l3_npcs_share_a_decision_round_and_keep_private_context_out_of_gm(monkeypatch, protocol):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", False)
    import asyncio
    import threading

    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                        json={"campaign_id": "Daggerheart_The_Unfinished_Journey"})
    assert bound.status_code == 200, bound.text
    assert appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", protocol)
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fake")
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    worker_protocol = "chat_completions" if protocol == "responses" else "responses"
    configure_test_l3_provider(monkeypatch, worker_protocol)
    argument = {"dialogue_order": "independent", "followup_actor_id": "npc.anya_lowen", "actors": [
        {"actor_id": "npc.anya_lowen", "focus": "tactical", "decision": "是否留下稳住支架",
         "observation": "艾妮娅摸到木梁震动", "known_history": "昨夜她亲手加固过这里", "speaker_label": "艾妮娅"},
        {"actor_id": "npc.lisette_veylan", "focus": "portrayal", "decision": "闲谈时她怎么看另一侧刻文",
         "observation": "莉赛特只看见自己这侧文字", "speaker_label": "莉赛特"},
    ]}
    workers = {}
    gm_requests = []
    both_started = asyncio.Event()
    lookup_started = threading.Event()
    npc_started = threading.Event()
    original_tool = appmod.execute_gm_tool

    def execute_tool(name, args, *extra, **kwargs):
        if name == "search_knowledge":
            lookup_started.set()
            assert npc_started.wait(2), "NPC execution must start while lookup is active"
            return {"results": [], "marker": "LOCAL_LOOKUP_COMPLETE"}
        return original_tool(name, args, *extra, **kwargs)

    monkeypatch.setattr(appmod, "execute_gm_tool", execute_tool)
    npc_reply = {"performance": "艾妮娅把袖子往上一搂，伸手顶住木梁。「先等我压住它。」",
                 "requires_ruling": "梁底的落脚点能否承重"}

    def provider_text(content, mode):
        payload = {"output_text": content} if mode == "responses" else {
            "choices": [{"message": {"content": content}}]}
        return appmod.httpx.Response(200, json=payload, request=appmod.httpx.Request("POST", "https://relay.invalid"))

    async def upstream(_client, url, **kwargs):
        body = kwargs["json"]
        if url.startswith("https://npc-relay.invalid/"):
            npc_started.set()
            assert await asyncio.to_thread(lookup_started.wait, 2)
            inputs = body["input" if worker_protocol == "responses" else "messages"]
            assert inputs[0]["content"].startswith(appmod.l3_npc.NPC_INSTRUCTIONS)
            assert "### 9.2 L3 人格核的可运行表达" in inputs[0]["content"]
            assert "### 9.5 说话者声音与动作表演锚点" in inputs[0]["content"]
            assert body["model"] == "npc-test-model"
            assert kwargs["headers"]["Authorization"] == "Bearer npc-test-key"
            assert "tools" not in body
            context = json.loads(inputs[1]["content"])
            workers[context["actor_id"]] = context
            if len(workers) == 2:
                both_started.set()
            await asyncio.wait_for(both_started.wait(), timeout=1)
            reply = npc_reply if context["focus"] == "tactical" else {
                "performance": "莉赛特举起灯。", "intent": "PRIVATE_SCRATCHPAD",
            }
            return provider_text(json.dumps(reply, ensure_ascii=False), worker_protocol)

        assert kwargs["headers"]["Authorization"] == "Bearer fake"
        inputs = body["input" if protocol == "responses" else "messages"]
        gm_requests.append(inputs.copy())
        if len(gm_requests) == 1:
            schema = body["tools"] if protocol == "responses" else [item["function"] for item in body["tools"]]
            assert any(item["name"] == appmod.l3_npc.TOOL_NAME for item in schema)
            call = {"name": appmod.l3_npc.TOOL_NAME, "arguments": json.dumps(argument, ensure_ascii=False)}
            lookup = {"name": "search_knowledge", "arguments": json.dumps({"query": "木梁"})}
            call_specs = [("lookup-call", lookup), ("l3-call", call)]
            payload = {"output": [{"type": "function_call", "call_id": call_id, **function}
                                  for call_id, function in call_specs]} if protocol == "responses" else {
                "choices": [{"message": {"tool_calls": [{"type": "function", "id": call_id, "function": function}
                                                       for call_id, function in call_specs]}}]}
            return appmod.httpx.Response(200, json=payload)
        tool_results = {item.get("call_id") or item.get("tool_call_id"): item for item in inputs}
        output_key = "output" if protocol == "responses" else "content"
        assert json.loads(tool_results["lookup-call"][output_key])["marker"] == "LOCAL_LOOKUP_COMPLETE"
        output = tool_results["l3-call"][output_key]
        result = json.loads(output)
        assert result["performances"] == [
            {"actor_id": "npc.anya_lowen", "status": "ok", **npc_reply},
            {"actor_id": "npc.lisette_veylan", "status": "unavailable"},
        ]
        assert "PRIVATE_SCRATCHPAD" not in output
        return provider_text("木梁一颤，艾妮娅便按住它。「先等我压住它。」莉赛特借光把刻文又看了一遍。", protocol)

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    stored = client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                         json={"role": "user", "content": "我问两人，接下来各自打算怎么办？"})
    response = client.post("/v1/chat/completions",
                           headers={**AUTH, "X-TRPG-GM-Mode": "true",
                                    "X-Client-Turn-Key": str(stored.json()["message_id"])},
                           json={"messages": [], "conversation_id": cid})
    assert response.status_code == 200, response.text
    trace = response.json()["trpg_runtime"]
    assert trace["upstream_calls"] == len(gm_requests) == 2
    assert trace["l3_npc_batch"]["batched_lookups"] == 1
    audit = trace["l3_npc_batch"]["workers"]
    assert [item["status"] for item in audit] == ["ok", "invalid_or_failed_response"]
    assert all(item["model_called"] and 500 < item["source_chars"] < item["input_chars"] < 10000 for item in audit)
    assert "莉赛特只看见" not in json.dumps(workers["npc.anya_lowen"], ensure_ascii=False)
    assert "昨夜她亲手" not in json.dumps(workers["npc.lisette_veylan"], ensure_ascii=False)
    assert all("NPC_01_" in source["path"] for source in workers["npc.anya_lowen"]["sources"])
    assert all("NPC_02_" in source["path"] for source in workers["npc.lisette_veylan"]["sources"])
    assert any("## 6. 领域卡" in source["excerpt"] for source in workers["npc.anya_lowen"]["sources"])
    assert all("## 6. 领域卡" not in source["excerpt"] for source in workers["npc.lisette_veylan"]["sources"])
    assert any("### 现场表达与互动" in source["excerpt"] for source in workers["npc.lisette_veylan"]["sources"])
    assert sum(source["chars"] for source in trace["provider_requests"][0]["sources"]
               if source.get("load_reason") == "manifest_live_cast_section") <= 2000
    for request in gm_requests:
        assert all("狼人身份与私人矛盾" not in item.get("content", "") for item in request if item.get("content"))
    assert "昨夜她亲手" not in json.dumps(gm_requests[-1], ensure_ascii=False)
    assert "莉赛特只看见" not in json.dumps(gm_requests[-1], ensure_ascii=False)
    assert "dialogue_order" not in json.dumps(gm_requests[-1], ensure_ascii=False)
    assert "followup_actor_id" not in json.dumps(gm_requests[-1], ensure_ascii=False)
    assert response.json()["choices"][0]["message"]["content"].count("先等我压住它") == 1


def test_l3_handoff_rejects_unregistered_duplicates_and_untargeted_offstage():
    l3 = appmod.l3_npc
    handoff = {"actor_id": "npc.anya", "focus": "choice", "decision": "判断", "observation": "所见"}
    with pytest.raises(ValueError, match="登记"):
        l3.validate_handoffs({"actors": [handoff]}, [], [])
    with pytest.raises(ValueError, match="唯一"):
        l3.validate_handoffs({"actors": [handoff, handoff]}, ["npc.anya"], ["npc.anya"])
    with pytest.raises(ValueError, match="离场"):
        l3.validate_handoffs({"actors": [handoff]}, ["npc.anya"], [])
    for focus in ("offstage", "reentry"):
        with pytest.raises(ValueError, match="离场"):
            l3.validate_handoffs({"actors": [{**handoff, "focus": focus}]}, ["npc.anya"], [])
    assert l3.validate_handoffs(
        {"actors": [{**handoff, "focus": "reentry"}]}, ["npc.anya"], ["npc.anya"])


@pytest.mark.parametrize("second_status", ["ok", "needs_gm"])
def test_l3_pure_dialogue_streams_before_second_actor_finishes(monkeypatch, second_status):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", False)
    import asyncio

    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                        json={"campaign_id": "Daggerheart_The_Unfinished_Journey"})
    assert bound.status_code == 200, bound.text
    assert appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]
    configure_test_l3_provider(monkeypatch)
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    messages, inspector = appmod.build_gm_context(
        cid, [{"role": "user", "content": "用 NPC Agent 演绎，我问两人喜欢什么茶。"}])
    visible = []
    gm_calls = []
    speakers = [("npc.anya_lowen", "亮丝带姑娘"), ("npc.lisette_veylan", "戴头纱的人")]

    async def gm_stream(_client, _url, _headers, body, on_delta):
        gm_calls.append(body)
        if len(gm_calls) > 1:
            assert second_status == "needs_gm"
            return {"output_text": "戴头纱的人把问题留到了休息时。"}
        tool = next(item for item in body["tools"] if item["name"] == appmod.l3_npc.TOOL_NAME)
        assert "dialogue_order" in tool["parameters"]["properties"]
        await on_delta("这个前言不交付")
        args = {"dialogue_order": "in_order", "actors": [
            {"actor_id": actor_id, "speaker_label": label, "focus": "portrayal",
             "decision": "简短说出她对茶的偏好", "observation": "玩家问她们喜欢什么茶。"}
            for actor_id, label in speakers
        ]}
        return {"output": [{"type": "function_call", "name": appmod.l3_npc.TOOL_NAME,
                            "call_id": "short-dialogue", "arguments": json.dumps(args)}]}

    async def npc(_client, url, **kwargs):
        messages = kwargs["json"]["input"]
        assert messages[0]["content"].startswith(appmod.l3_npc.DIALOGUE_INSTRUCTIONS)
        assert "### 9.5 说话者声音与动作表演锚点" in messages[0]["content"]
        data = json.loads(messages[1]["content"])
        assert len(data["sources"]) == 1
        assert "own_resources" not in data
        if data["actor_id"] == speakers[0][0]:
            assert not visible and data["previous_performance"] == ""
            assert "## 原型与人格基线" in data["sources"][0]["excerpt"]
            assert "## 近期目标与个人生活" in data["sources"][0]["excerpt"]
            reply = {"status": "ok", "performance": "把杯子捂在掌心：「甜一点我就喝。」"}
        else:
            assert "甜一点我就喝。" in "".join(visible)
            assert data["previous_performance"] == "亮丝带姑娘：把杯子捂在掌心：「甜一点我就喝。」"
            reply = {"status": second_status}
            if second_status == "ok":
                reply["performance"] = "「我通常喝淡的。」"
        return appmod.httpx.Response(200, json={"output_text": json.dumps(reply)},
                                     request=appmod.httpx.Request("POST", url))

    async def on_delta(text):
        visible.append(text)

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", npc)
    monkeypatch.setattr(appmod, "_stream_upstream_json", gm_stream)
    answer, trace = asyncio.run(appmod.run_gm_orchestration(
        messages, sid, stream_callback=on_delta, context_inspector=inspector,
    ))
    assert answer == "".join(visible)
    assert answer.count("甜一点我就喝。") == 1
    assert "把杯子捂在掌心" in answer
    assert "这个前言" not in answer
    assert trace["l3_npc_batch"]["dialogue"]["completed"] == (second_status == "ok")
    if second_status == "ok":
        assert len(gm_calls) == 1 and "> **戴头纱的人**" in answer
    else:
        assert len(gm_calls) == 2 and "留到了休息时" in answer


@pytest.mark.parametrize("dependent_reaction", [False, True])
def test_l3_scene_performance_streams_only_final_narration(monkeypatch, dependent_reaction):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", False)
    import asyncio

    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                        json={"campaign_id": "Daggerheart_The_Unfinished_Journey"})
    assert bound.status_code == 200, bound.text
    assert appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    configure_test_l3_provider(monkeypatch)
    visible = []
    workers = []
    first_speech = "这杯脚是磨出来的。"
    opening = "灯影在杯底晃了一下。"
    ids = ("npc.anya_lowen", "npc.lisette_veylan")
    if not dependent_reaction:
        with appmod.db_connect() as conn:
            state = json.loads(conn.execute("SELECT state_json FROM gm_sessions WHERE id=?", (sid,)).fetchone()[0])
            state["campaign_play"]["cast_ids"] = [ids[0]]
            conn.execute("UPDATE gm_sessions SET state_json=? WHERE id=?", (json.dumps(state), sid))
    messages, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": "我请两人谈谈刚才的杯脚。"}])
    expected_batches = 2 if dependent_reaction else 1

    async def worker(_client, url, **kwargs):
        handoff = json.loads(kwargs["json"]["input"][-1]["content"])
        assert handoff["actor_id"] == ids[len(workers)]
        assert handoff["scene"]
        assert visible == [opening]
        assert "scene_opening" not in handoff
        if workers:
            assert first_speech in handoff["observation"]
        workers.append(handoff["actor_id"])
        performance = {"performance": f"她把杯子歪向灯下。\n「{first_speech}」"}
        return appmod.httpx.Response(200, json={"output_text": json.dumps(performance, ensure_ascii=False)},
                                     request=appmod.httpx.Request("POST", "http://provider.invalid"))

    async def stream(_client, _url, _headers, body, on_delta):
        if len(workers) < expected_batches:
            schema = next(item for item in body["tools"] if item["name"] == appmod.l3_npc.TOOL_NAME)
            args = {"actors": [{"actor_id": ids[len(workers)], "focus": "portrayal", "decision": "说出看法",
                                "observation": first_speech if workers else "台面上有旧玻璃杯"}]}
            if workers:
                assert schema["parameters"]["properties"]["actors"]["items"]["properties"]["actor_id"]["enum"] == [ids[1]]
                assert schema["parameters"]["properties"]["reacting_to"]["enum"] == [ids[0]]
                args["reacting_to"] = ids[0]
            elif dependent_reaction:
                args["followup_actor_id"] = ids[1]
            else:
                properties = schema["parameters"]["properties"]
                assert properties["actors"]["items"]["properties"]["actor_id"]["enum"] == [ids[0]]
                assert "followup_actor_id" not in properties
            if not workers:
                assert "scene_opening" in schema["parameters"]["properties"]
                args["scene_opening"] = opening
            await on_delta("工具前言")
            return {"output": [{"type": "function_call", "name": appmod.l3_npc.TOOL_NAME,
                                "call_id": f"actor-{len(workers)}", "arguments": json.dumps(args)}]}
        assert body["tool_choice"] == "none"
        assert "tools" not in body
        await on_delta(opening[:4])
        assert visible == [opening]
        await on_delta(opening[4:] + "\n\n她拿起杯子。")
        assert visible == [opening, "\n\n她拿起杯子。"]
        await on_delta("朋友把灯移了过来。")
        return {"output_text": opening + "\n\n她拿起杯子。朋友把灯移了过来。"}

    async def on_player_delta(text):
        visible.append(text)

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", worker)
    monkeypatch.setattr(appmod, "_stream_upstream_json", stream)
    answer, trace = asyncio.run(appmod.run_gm_orchestration(
        messages, sid, stream_callback=on_player_delta, context_inspector=inspector,
    ))
    assert answer == "".join(visible) == opening + "\n\n她拿起杯子。朋友把灯移了过来。"
    assert trace["upstream_calls"] == expected_batches + 1
    assert trace["l3_npc_batch"]["batch_count"] == expected_batches


@pytest.mark.parametrize(
    "player_input,configured_limit,lookup_rounds",
    [
        ("我去听回声。", 6, 0),
        ("我去听回声。", 6, 2),
        ("我想核对这份证词和线索。", 6, 3),
        ("这次检定适用什么规则？", 6, 3),
        ("这次检定适用什么规则？", 2, 2),
    ],
)
def test_live_campaign_batches_lookups_and_reserves_extra_round_for_verification(
    monkeypatch, player_input, configured_limit, lookup_rounds,
):
    import asyncio

    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    with appmod.db_connect() as db:
        db.execute("UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?",
                   (json.dumps({"status": "active"}), sid))
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fake")
    monkeypatch.setattr(appmod, "GM_TOOL_MAX_ROUNDS", configured_limit)
    sent = []

    async def upstream(_client, _url, **kwargs):
        body = kwargs["json"]
        sent.append({**body, "input": list(body["input"])})
        step = len(sent)
        if step > lookup_rounds:
            return appmod.httpx.Response(200, json={"output_text": "我已查证。"})
        calls = [{
            "type": "function_call", "call_id": f"call_{step}_{index}", "name": "inspect_session",
            "arguments": json.dumps({"query": f"event {step} {index}"}),
        } for index in range(2 if step == 1 else 1)]
        if step == 3:
            calls.append({"type": "function_call", "call_id": "preflight", "name": "complete_gm_preflight",
                          "arguments": "{}"})
        return appmod.httpx.Response(200, json={"output": calls})

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    messages, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": player_input}])
    answer, trace = asyncio.run(appmod.run_gm_orchestration(
        messages, sid, context_inspector=inspector))
    assert answer == "我已查证。"
    assert "把已经明确、互不依赖的补查集中在同一批工具调用" in sent[0]["input"][0]["content"]
    if lookup_rounds == 0:
        assert [body["tool_choice"] for body in sent] == ["auto"]
        assert trace["tool_calls"] == []
    else:
        assert [body["tool_choice"] for body in sent] == ["auto"] * lookup_rounds + ["none"]
        first_results = [item["call_id"] for item in sent[1]["input"]
                         if item.get("type") == "function_call_output"]
        assert first_results == ["call_1_0", "call_1_1"]
        assert "tools" not in sent[-1]
        statuses = [call["status"] for call in trace["tool_calls"]]
        if lookup_rounds == 3:
            assert {item["name"] for item in sent[2]["tools"]} == {
                "inspect_session", "search_knowledge", "read_knowledge_source", "read_campaign_source",
            }
            assert statuses == ["executed"] * 4 + ["rejected"]
        else:
            assert statuses == ["executed"] * 3


def test_tool_read_keeps_pagination_and_only_delivers_final_round(monkeypatch):
    import asyncio
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    path = appmod.GM_FILES["人物模拟 Skill（运行章节）"]
    upstream_inputs = []
    published = []

    async def emit(text):
        published.append(text)

    async def upstream(_client, _url, _headers, body, on_delta):
        upstream_inputs.append(list(body["input"]))
        if len(upstream_inputs) == 1:
            await on_delta("工具轮次草稿")
            return {"output": [{"type": "function_call", "call_id": "read-1",
                                "name": "read_knowledge_source",
                                "arguments": json.dumps({"path": path, "max_chars": 8000})}]}
        await on_delta("**最终**答复")
        return {"output_text": "**最终**答复"}

    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "_stream_upstream_json", upstream)
    text, trace = asyncio.run(appmod.run_gm_orchestration(
        [{"role": "user", "content": "请继续"}], session["id"], stream_callback=emit))
    output = json.loads(upstream_inputs[1][-1]["output"])
    assert output["truncated"] and len(output["excerpt"]) == output["next_offset"] == 8000
    assert trace["tool_calls"][0]["next_offset"] == output["next_offset"]
    first, final = trace["provider_requests"]
    assert (0 <= first["first_upstream_text_ms"] <= first["upstream_response_received_ms"]
            <= final["first_upstream_text_ms"] <= final["upstream_response_received_ms"])
    assert published == [text] == ["**最终**答复"]


def test_short_scene_continuation_keeps_both_skills_and_can_recover_earlier_dialogue():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    sid = session["id"]
    old_line = "她说铜环在入口平台下，先固定绳子，再让我松木架。"
    appmod.append_gm_event(sid, "assistant_narration", "gm", "model_output", {"content": old_line}, 0)
    for index in range(13):
        appmod.append_gm_event(sid, "player_input", "player", "conversation_message",
                               {"content": f"较新的行动 {index}"}, 0)
    messages, audit = appmod.build_gm_context(cid, [{"role": "user", "content": "我等一会儿。"}])
    assert audit["context_route"]["profile"] == "scene"
    assert all(source["loaded"] for source in audit["sources"])
    assert "## 主持运行摘编" in messages[0]["content"]
    assert "## 人物模拟运行摘编" in messages[0]["content"]
    assert "## 叙事呈现运行摘编" in messages[0]["content"]
    assert "铜环" not in messages[0]["content"]
    assert all("铜环" not in event["payload"]["content"]
               for event in appmod.execute_gm_tool("inspect_session", {}, sid)["events"])
    [found] = appmod.execute_gm_tool("inspect_session", {"query": "铜环"}, sid)["events"]
    assert found["payload"]["content"] == old_line
    assert found["provenance"] == "model_output"


def test_scene_policies_are_stable_and_procedures_are_selected_by_intent():
    def route(text):
        return appmod._classify_context_route([{"role": "user", "content": text}], "campaign", {"status": "active"})

    plain = route("我希望她先别走，紧张得把门轻轻合上。")
    assert set(plain["selected_sources"]) == set(appmod.GM_FILES)
    assert not plain["needs_system_rules"]
    evidence = route("审查他的证词，和先前的证据核对。")
    assert "证据与知情" in evidence["selected_sources"]
    assert "叙事复盘" not in evidence["selected_sources"]
    assert set(appmod.GM_FILES) <= set(evidence["selected_sources"])
    transition = route("第二天，我从镇里启程。")
    assert "场景连续性" in transition["selected_sources"]
    roll = route("反应掷骰会增加 Hope 或 Fear 吗？")
    assert roll["system_rules_kind"] == "roll"
    assert {"公正裁决", "掷骰路由", "系统隔离"} <= set(roll["selected_sources"])
    assert route("请帮我做一次跨会话恢复")["profile"] == "resume"
    assert route("审查这次跑团的叙事质量")["profile"] == "review"


def test_read_brief_keeps_original_sections_and_system_isolation():
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    system_lock = "SYSTEM_CONTEXT_PROTOCOL.md"
    brief = appmod.execute_gm_tool("read_knowledge_source", {"path": system_lock, "view": "brief"}, sid)
    auto = appmod.execute_gm_tool("read_knowledge_source", {"path": system_lock}, sid)
    assert auto == brief
    full = appmod.execute_gm_tool("read_knowledge_source", {"path": system_lock, "section": "运行时系统锁"}, sid)
    assert brief["section"] == "## 运行摘编"
    assert "system_id" in brief["excerpt"] and "系统身份与绑定" not in brief["excerpt"]
    assert "运行时系统锁" in full["excerpt"]
    with pytest.raises(ValueError, match="没有已核验的系统绑定"):
        appmod.execute_gm_tool("read_knowledge_source", {"path": "Systems/Daggerheart/" + appmod.DAGGERHEART_CONTEXT_FILES["Daggerheart 快速路径"],
                                                       "view": "brief"}, sid)


def test_bound_daggerheart_first_packet_loads_only_relevant_short_rule_sections():
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    binding = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                          json={"campaign_id": "Daggerheart_The_Unfinished_Journey"})
    assert binding.status_code == 200
    messages, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": "反应掷骰会增加 Hope 或 Fear 吗？"}])
    chosen = [s for s in inspector["sources"] if s.get("loaded") and s["path"].startswith("Systems/")]
    [skill] = [s for s in chosen if s["path"] == "Systems/Daggerheart/GM_SKILL.md"]
    assert skill["sections"] == [appmod.RUNTIME_BRIEF_HEADING]
    rule_sections = [s for s in chosen if s is not skill]
    assert len(rule_sections) == 2 and 100 < sum(s["chars"] for s in rule_sections) < 1000
    assert all(s["sections"] == ["### 常规裁定"] for s in rule_sections)
    assert "不能用 Help" in messages[0]["content"]
    assert "## 6. UI 交互契约" not in messages[0]["content"]


@pytest.mark.parametrize(("player_input", "special_source"), [
    ("我复述她刚才纠正的证词。站在这里观察有没有需要判定的规则？", "证据与知情"),
    ("第二天启程，需要掷骰判断谁会先察觉追踪吗？", "场景连续性"),
    ("反应掷骰会增加 Hope 或 Fear 吗？", None),
])
def test_bound_campaign_rule_request_keeps_concurrent_scene_context(monkeypatch, player_input, special_source):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", False)
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                        json={"campaign_id": "Daggerheart_The_Unfinished_Journey"})
    assert bound.status_code == 200, bound.text
    assert appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]
    captured = []

    async def upstream(_client, _url, **kwargs):
        captured.append(kwargs["json"]["input"][0]["content"])
        return appmod.httpx.Response(200, json={"output_text": "模拟装载回执。"})

    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fake")
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    sent = client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                       json={"role": "user", "content": player_input})
    assert sent.status_code == 200, sent.text
    response = client.post("/v1/chat/completions", headers={**AUTH, "X-TRPG-GM-Mode": "true"},
                           json={"conversation_id": cid, "messages": []})
    assert response.status_code == 200, response.text
    [prompt] = captured
    packet = response.json()["trpg_runtime"]["provider_requests"][0]
    assert "已绑定 Daggerheart 规则摘编" in prompt
    for heading in ("主持运行摘编", "人物模拟运行摘编", "叙事呈现运行摘编", "旧钟塔地形摘编", "两人的原有安排"):
        assert (heading in prompt) == bool(special_source)
    if special_source:
        assert packet["context_route"]["profile"] == "rules_scene"
        assert any(source["name"] == special_source and source["loaded"] for source in packet["sources"])
        assert sum(source.get("load_reason") == "manifest_live_cast_section" for source in packet["sources"]) == 2
    else:
        assert packet["context_route"]["profile"] == "rules"



@pytest.mark.parametrize("over_threshold", [False, True], ids=["normal", "warning"])
@pytest.mark.parametrize("view", ["source", "full"])
def test_whole_skill_read_reaches_provider_unmodified_above_threshold(monkeypatch, caplog, over_threshold, view):
    import asyncio
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    relative = "GM_Training/CHARACTER_SIMULATION_SKILL.md"
    appmod._resolve_workbench_path()
    original = (appmod.GM_WORKBENCH_PATH / relative).read_text(encoding="utf-8")
    context_threshold = 100 if over_threshold else len(original) + 128000
    captured = []

    async def emit(_text):
        pass

    async def upstream(_client, _url, _headers, body, _on_delta):
        if not captured:
            captured.append(None)
            return {"output": [{"type": "function_call", "call_id": "whole-skill",
                                "name": "read_knowledge_source",
                                "arguments": json.dumps({"path": relative, "view": view})}]}
        captured.append(json.loads(body["input"][-1]["output"]))
        return {"output_text": "已按原文处理。"}

    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "GM_CONTEXT_MAX_CHARS", context_threshold)
    monkeypatch.setattr(appmod, "GM_TOOL_OUTPUT_MAX_CHARS", context_threshold)
    monkeypatch.setattr(appmod, "_stream_upstream_json", upstream)
    _, trace = asyncio.run(appmod.run_gm_orchestration(
        [{"role": "user", "content": "完整导入人物模拟 Skill。"}], sid, stream_callback=emit))
    output = captured[-1]
    assert output["view"] == view
    assert output["chars"] == len(original)
    assert trace["tool_calls"][0]["excerpt_chars"] == len(output["excerpt"])
    assert output["excerpt"] == original
    assert not output["truncated"] and output["next_offset"] is None
    assert ("gm_upstream_request_size_warning" in caplog.text) == over_threshold
    assert ("scope=tool_output" in caplog.text) == over_threshold


def test_unpaged_source_read_returns_complete_large_document(monkeypatch, tmp_path):
    relative = "GM_Training/LONG_RULES.md"
    source = tmp_path / relative
    source.parent.mkdir(parents=True)
    content = "# Rules\n" + "规则正文。" * 2500
    source.write_text(content, encoding="utf-8")
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", tmp_path)
    monkeypatch.setattr(appmod, "_resolve_workbench_path", lambda: {"resolved": True, "path": str(tmp_path)})
    sid = appmod.ensure_gm_session(make_conversation())["id"]

    whole = appmod.execute_gm_tool("read_knowledge_source", {"path": relative}, sid)
    assert whole["excerpt"] == content
    assert not whole["truncated"] and whole["next_offset"] is None

    page = appmod.execute_gm_tool(
        "read_knowledge_source", {"path": relative, "max_chars": 500, "offset": 200}, sid)
    assert page["excerpt"] == content[200:700]
    assert page["truncated"] and page["next_offset"] == 700


def test_path_only_skill_read_uses_brief_but_full_and_section_are_available():
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    path = "GM_Training/CHARACTER_SIMULATION_SKILL.md"
    def read(**args):
        return appmod.execute_gm_tool("read_knowledge_source", {"path": path, **args}, sid)

    auto = read()
    whole = read(view="full")
    section = read(section="说话者声音与动作表演锚点")
    assert auto["view"] == "brief" and auto["section"] == "## 人物模拟运行摘编"
    assert "写出接话的时机" in auto["excerpt"]
    assert not auto["truncated"] and len(auto["excerpt"]) < 1200
    original = (appmod.GM_WORKBENCH_PATH / path).read_text(encoding="utf-8")
    assert whole["view"] == "full" and not whole["truncated"]
    assert whole["chars"] == len(original)
    assert whole["excerpt"] == original
    assert len(auto["excerpt"]) < len(whole["excerpt"])
    assert section["view"] == "source" and section["excerpt"].startswith("### 9.5")


@pytest.mark.parametrize("mode", ["sandbox", "campaign"])
def test_conversation_archive_roundtrip_restores_linked_gm_runtime_without_overwriting_source(mode):
    cid = make_conversation()
    saved = client.post(f'/api/conversations/{cid}/messages', headers=AUTH,
                        json={'role': 'user', 'content': '找到旧档案中的线索'}).json()
    source_message_id = saved['message_id']
    session = appmod.ensure_gm_session(cid)
    sid = session['id']
    turn_id = 'archive-test-turn'
    event_id = None
    stamp = appmod.now_iso()
    binding = {"campaign_id": "archive-campaign", "status": "active"} if mode == "campaign" else {}
    state = {"campaign_play": {"scene_id": "old-station", "cast_ids": []}} if mode == "campaign" else {}
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode=?,binding_json=?,state_json=? WHERE id=?",
                     (mode, json.dumps(binding), json.dumps(state), sid))
        cur = conn.execute(
            "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (sid, 'player_input', 'player', 'conversation_message',
             json.dumps({'content': '找到旧档案中的线索', 'message_id': source_message_id}),
             0, 'archive-test-event', stamp))
        event_id = cur.lastrowid
        conn.execute(
            "INSERT INTO gm_summaries(session_id,through_message_id,summary_text,summary_kind,source_event_max_id,created_at) "
            "VALUES(?,?,?,?,?,?)",
            (sid, source_message_id, '确定性旧档案摘录', 'deterministic_excerpt_not_canon', event_id, stamp))
        conn.execute(
            "INSERT INTO gm_proposals(id,session_id,proposal_json,reason,status,base_revision,request_key,created_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            ('archive-test-proposal', sid, json.dumps({'location': 'old station'}), '测试归档提案',
             'approved', 0, 'archive-proposal-key', stamp))
        conn.execute(
            "INSERT INTO gm_turns(id,conversation_id,session_id,client_turn_key,status,request_json,response_json,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (turn_id, cid, sid, str(source_message_id), 'completed',
             json.dumps({'through_message_id': source_message_id, 'gm_mode': True}),
             json.dumps({'choices': [{'message': {'content': '线索仍在。'}}],
                         'trpg_runtime': {'turn_id': turn_id}}), stamp, stamp))
        conn.execute(
            "INSERT INTO gm_deliveries(turn_id,response_text,acknowledged,created_at) VALUES(?,?,?,?)",
            (turn_id, '线索仍在。', 0, stamp))
        conn.execute(
            "INSERT INTO gm_operation_receipts(operation_id,session_id,turn_id,operation_type,request_hash,status,result_json,created_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            ('archive-test-operation', sid, turn_id, 'test_operation', 'stable-hash', 'completed',
             json.dumps({'operation_id': 'archive-test-operation', 'turn_id': turn_id}), stamp))
        conn.execute(
            "INSERT INTO gm_operation_receipts(operation_id,session_id,turn_id,operation_type,request_hash,status,result_json,created_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            ('archive-test-operation-executing', sid, turn_id, 'test_operation', 'unknown-hash', 'executing', None, stamp))
        conn.execute(
            "INSERT INTO gm_system_states(session_id,system_id,ruleset_version,runtime_session_id,state_json,"
            "runtime_snapshot_json,runtime_source_revision,state_revision,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (sid, 'test-system', '1.0', 'runtime-session-original', json.dumps({'resource': 2}),
             json.dumps({'checkpoint': 7}), 'source-revision', 7, stamp, stamp))

    exported = client.get(f'/api/conversations/{cid}/archive', headers=AUTH)
    assert exported.status_code == 200
    archive = exported.json()
    assert archive['format'] == appmod.ARCHIVE_FORMAT
    assert len(archive['messages']) == 1
    assert archive['gm_turns'][0]['id'] == turn_id
    assert archive['gm_system_states'][0]['state_revision'] == 7

    imported = client.post('/api/conversations/import', headers=AUTH, json=archive)
    assert imported.status_code == 200, imported.text
    new_cid = imported.json()['conversation_id']
    assert new_cid != cid
    assert imported.json()['gm_session_restored'] is True

    restored = client.get(f'/api/conversations/{new_cid}', headers=AUTH).json()
    assert restored['messages'][0]['content'] == '找到旧档案中的线索'
    new_session = appmod.ensure_gm_session(new_cid)
    assert new_session['id'] != sid
    assert new_session['mode'] == mode
    assert json.loads(new_session['binding_json']) == binding
    assert json.loads(new_session['state_json']) == state
    with appmod.db_connect() as conn:
        restored_event = conn.execute(
            "SELECT * FROM gm_events WHERE session_id=? AND event_type='player_input'", (new_session['id'],)
        ).fetchone()
        restored_summary = conn.execute(
            "SELECT * FROM gm_summaries WHERE session_id=?", (new_session['id'],)
        ).fetchone()
        restored_proposal = conn.execute(
            "SELECT * FROM gm_proposals WHERE session_id=?", (new_session['id'],)
        ).fetchone()
        restored_turn = conn.execute(
            "SELECT * FROM gm_turns WHERE conversation_id=?", (new_cid,)
        ).fetchone()
        restored_delivery = conn.execute(
            "SELECT * FROM gm_deliveries WHERE turn_id=?", (restored_turn['id'],)
        ).fetchone()
        restored_receipt = conn.execute(
            "SELECT * FROM gm_operation_receipts WHERE session_id=? AND status='completed'", (new_session['id'],)
        ).fetchone()
        restored_executing_receipt = conn.execute(
            "SELECT * FROM gm_operation_receipts WHERE session_id=? AND operation_type='test_operation' AND status='indeterminate' "
            "AND operation_id<>?", (new_session['id'], 'archive-test-operation')
        ).fetchone()
        restored_system = conn.execute(
            "SELECT * FROM gm_system_states WHERE session_id=?", (new_session['id'],)
        ).fetchone()
        original_turn = conn.execute("SELECT status FROM gm_turns WHERE id=?", (turn_id,)).fetchone()
    assert restored_event['idempotency_key'].startswith('archive:')
    assert json.loads(restored_event['payload_json'])['message_id'] == restored['messages'][0]['id']
    assert restored_summary['through_message_id'] == restored['messages'][0]['id']
    assert restored_proposal['id'] != 'archive-test-proposal'
    assert restored_turn['id'] != turn_id
    assert json.loads(restored_turn['request_json'])['through_message_id'] == restored['messages'][0]['id']
    assert json.loads(restored_turn['response_json'])['trpg_runtime']['turn_id'] == restored_turn['id']
    assert restored_delivery['turn_id'] == restored_turn['id']
    assert restored_receipt['operation_id'] != 'archive-test-operation'
    assert restored_receipt['turn_id'] == restored_turn['id']
    assert restored_executing_receipt is not None
    assert restored_executing_receipt['status'] == 'indeterminate'
    assert 'manual_reconciliation_required' in restored_executing_receipt['result_json']
    assert restored_system['runtime_source_revision'] == 'source-revision'
    assert json.loads(restored_system['runtime_snapshot_json']) == {'checkpoint': 7}
    assert original_turn['status'] == 'completed'


def test_conversation_archive_import_rejects_unknown_format():
    response = client.post('/api/conversations/import', headers=AUTH,
                           json={'format': 'other', 'schema_version': 1})
    assert response.status_code == 400


def test_conversation_archive_marks_interrupted_processing_turn_retryable():
    cid = make_conversation()
    saved = client.post(f'/api/conversations/{cid}/messages', headers=AUTH,
                        json={'role': 'user', 'content': '正在处理的行动'}).json()
    session = appmod.ensure_gm_session(cid)
    stamp = appmod.now_iso()
    with appmod.db_connect() as conn:
        conn.execute(
            "INSERT INTO gm_turns(id,conversation_id,session_id,client_turn_key,status,request_json,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            ('processing-turn', cid, session['id'], str(saved['message_id']), 'processing',
             json.dumps({'through_message_id': saved['message_id'], 'gm_mode': True}), stamp, stamp))
    archive = client.get(f'/api/conversations/{cid}/archive', headers=AUTH).json()
    restored = client.post('/api/conversations/import', headers=AUTH, json=archive)
    assert restored.status_code == 200, restored.text
    new_cid = restored.json()['conversation_id']
    with appmod.db_connect() as conn:
        turn = conn.execute("SELECT status,error_text FROM gm_turns WHERE conversation_id=?", (new_cid,)).fetchone()
    assert turn['status'] == 'failed_retryable'
    assert '安全重试' in turn['error_text']

def test_init_db_marks_orphaned_processing_turn_retryable_after_restart():
    cid = make_conversation()
    saved = client.post(f'/api/conversations/{cid}/messages', headers=AUTH,
                        json={'role': 'user', 'content': '服务重启前的行动'}).json()
    session = appmod.ensure_gm_session(cid)
    stamp = appmod.now_iso()
    with appmod.db_connect() as conn:
        conn.execute(
            "INSERT INTO gm_turns(id,conversation_id,session_id,client_turn_key,status,request_json,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            ('orphan-processing-turn', cid, session['id'], str(saved['message_id']), 'processing',
             json.dumps({'through_message_id': saved['message_id'], 'gm_mode': True}), stamp, stamp))
    appmod.init_db()
    with appmod.db_connect() as conn:
        row = conn.execute(
            "SELECT status,error_text FROM gm_turns WHERE id='orphan-processing-turn'"
        ).fetchone()
    assert row['status'] == 'failed_retryable'
    assert 'Backend restarted' in row['error_text']

def test_trpg_workspace_returns_player_safe_character_npc_world_and_event_projection():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    sid = session['id']
    stamp = appmod.now_iso()
    session_state = {
        'quick_resource_state': {
            'characters': {
                'cangfa': {
                    'character_id': 'cangfa', 'display_name': '藏法',
                    'hp_marked': 1, 'hp_max': 6, 'hope': 3, 'hope_max': 6,
                    'stress': 2, 'stress_max': 6, 'armor_slots': 2,
                    'armor_slots_marked': 1, 'major_threshold': 7, 'severe_threshold': 12,
                }
            }
        },
        'player_visible': {
            'world': {
                'location': '北岸旧车站', 'time': '深夜', 'known_facts': ['站台广播停止了'],
                'gm_secret': '不允许出现在面板'
            },
            'npcs': [
                {'id': 'npc-1', 'name': '伊芙', 'role': '站务员', 'status': '警惕',
                 'description': '反复确认乘客名单', 'gm_secret': 'hidden motivation'}
            ],
            'quests': [{'title': '检查失灵的广播'}],
        },
        'gm_secret': {'villain_plan': 'hidden'},
    }
    binding = {
        'campaign_id': 'test_campaign', 'campaign_title': '测试战役',
        'status': 'active', 'sources': [{'path': 'GM_ONLY.md', 'content': 'secret'}],
    }
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode='campaign',binding_json=?,state_json=?,scene_anchor=?,state_revision=4 WHERE id=?",
                     (json.dumps(binding, ensure_ascii=False), json.dumps(session_state, ensure_ascii=False),
                      '北岸旧车站', sid))
        conn.execute(
            "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) VALUES(?,?,?,?,?,?,?)",
            (sid, 'assistant_narration', 'gm', 'model_output',
             json.dumps({'content': '站台灯光闪烁。'}, ensure_ascii=False), 4, stamp))
        conn.execute(
            "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) VALUES(?,?,?,?,?,?,?)",
            (sid, 'tool_observation', 'runtime', 'tool_result',
             json.dumps({'secret_tool_payload': 'hidden'}, ensure_ascii=False), 4, stamp))
        conn.execute(
            "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) VALUES(?,?,?,?,?,?,?)",
            (sid, 'system_operation', 'gm_runtime', 'daggerheart_runtime',
             json.dumps({'operation': 'quick_roll', 'player_card': {'result': '成功'},
                         'host_events': [{'secret': 'host-only'}]}, ensure_ascii=False), 4, stamp))

    response = client.get(f'/api/gm/workspace/{cid}', headers=AUTH)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['conversation']['id'] == cid
    assert data['session']['binding']['campaign_title'] == '测试战役'
    assert 'sources' not in data['session']['binding']
    assert data['characters'][0]['name'] == '藏法'
    assert data['characters'][0]['hp_marked'] == 1
    assert data['npcs'][0]['name'] == '伊芙'
    assert 'gm_secret' not in data['npcs'][0]
    assert data['world']['location'] == '北岸旧车站'
    assert 'gm_secret' not in data['world']
    assert 'gm_secret' not in data
    assert 'tool_observation' not in {event['type'] for event in data['events']}
    operation = next(event for event in data['events'] if event['type'] == 'system_operation')
    assert operation['payload']['player_card']['result'] == '成功'
    assert 'host_events' not in operation['payload']
    assert data['visibility']['gm_only_campaign_sources'] == 'never_exposed'


def test_trpg_workspace_daggerheart_system_state_merges_player_resources_only():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    stamp = appmod.now_iso()
    with appmod.db_connect() as conn:
        conn.execute(
            "UPDATE gm_sessions SET mode='daggerheart_test',binding_json=? WHERE id=?",
            (json.dumps({'system_id': 'daggerheart', 'ruleset_version': 'Chinese 1.3',
                         'scope': 'synthetic_test_fixture_only'}), session['id']))
        conn.execute(
            "INSERT INTO gm_system_states(session_id,system_id,ruleset_version,runtime_session_id,state_json,"
            "runtime_snapshot_json,runtime_source_revision,state_revision,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (session['id'], 'daggerheart', 'Chinese 1.3', 'test-runtime',
             json.dumps({'characters': {'test_pc': {'hope': 2, 'hope_max': 6, 'stress': 1, 'stress_max': 6,
                                                   'death_status': 'alive', 'gm_secret': 'never expose'}},
                         'damage_targets': {'test_pc': {'hp_marked': 0, 'hp_max': 6, 'armor_slots': 1,
                                                        'armor_slots_marked': 0}},
                         'gm': {'fear': 2, 'host_notes': 'hidden'}}),
             json.dumps({'checkpoint_secret': 'hidden'}), 'runtime-source', 3, stamp, stamp))

    response = client.get(f'/api/gm/workspace/{cid}', headers=AUTH)
    assert response.status_code == 200
    data = response.json()
    assert data['system']['id'] == 'daggerheart'
    assert data['system']['ruleset_version'] == 'Chinese 1.3'
    assert data['system']['state_revision'] == 3
    character = data['characters'][0]
    assert character['id'] == 'test_pc'
    assert character['hope'] == 2
    assert character['hp_max'] == 6
    assert 'gm_secret' not in character
    assert data['system']['gm']['fear'] == 2
    assert 'host_notes' not in data['system']['gm']
    assert 'runtime_snapshot' not in data

def test_workspace_prepared_map_is_published_to_bound_session(monkeypatch, tmp_path):
    campaign = tmp_path / "lighthouse"
    campaign.mkdir()
    (campaign / "PREFLIGHT_RUNTIME_MANIFEST.json").write_text(json.dumps({
        "player_maps": [{"id": "harbor", "title": "Harbor", "markers": [
            {"name": "Light", "x": 35, "y": 60, "secret": "hidden"},
            {"name": "Invalid", "x": 101, "y": 60},
        ]}],
    }), encoding="utf-8")
    monkeypatch.setattr(appmod, "_campaign_root", lambda: tmp_path)
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    path = f"/api/gm/workspace/{cid}"
    assert client.post(path + "/prepared-map", headers=AUTH, json={"map_id": "harbor"}).status_code == 404
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?",
                     (json.dumps({"campaign_id": "lighthouse"}), session["id"]))
    listed = client.get(path, headers=AUTH).json()
    assert listed["prepared_maps"] == [{"id": "harbor", "title": "Harbor"}] and listed["map"] is None
    assert client.post(path + "/prepared-map", headers=AUTH, json={"map_id": "harbor"}).status_code == 200
    published = client.get(path, headers=AUTH).json()
    assert published["map"]["markers"] == [{"name": "Light", "x": 35, "y": 60}]
    assert published["session"]["state_revision"] == 1
    assert client.post(path + "/prepared-map", headers=AUTH, json={"map_id": "harbor"}).status_code == 200
    assert client.get(path, headers=AUTH).json()["session"]["state_revision"] == 1


def test_workspace_notebook_is_versioned_per_session_and_archived():
    first, second = make_conversation(), make_conversation()
    path = f"/api/gm/workspace/{first}/notebook"
    assert client.get(path, headers=AUTH).json()["revision"] == 0
    saved = client.put(path, headers=AUTH, json={"text": "## 地点\n私人记录", "expected_revision": 0})
    assert saved.status_code == 200
    assert saved.json()["revision"] == 1
    assert client.put(path, headers=AUTH, json={"text": "旧稿", "expected_revision": 0}).status_code == 409
    assert client.get(f"/api/gm/workspace/{second}/notebook", headers=AUTH).json()["text"] == ""
    archive = client.get(f"/api/conversations/{first}/archive", headers=AUTH).json()
    restored = client.post("/api/conversations/import", headers=AUTH, json=archive)
    assert restored.status_code == 200
    new_id = restored.json()["conversation_id"]
    assert client.get(f"/api/gm/workspace/{new_id}/notebook", headers=AUTH).json()["text"] == "## 地点\n私人记录"


def test_workspace_npc_sheet_exposes_only_mechanics():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    state = {"player_visible": {"character_sheets": [
        {"name": "PC", "markdown": "## 背景\n公开的来历"},
        {"name": "NPC", "role": "npc", "markdown": (
            "## 2. 核心战斗数值\n生命上限 6\n"
            "### 创建时资源快照（非实时 Runtime）\n当前 HP 3\n"
            "## 10. 背景与关系（GM ONLY）\n幕后信息\n"
        )},
    ]}}
    response = client.patch(f"/api/gm/sessions/{session['id']}/state", headers=AUTH,
                            json={"expected_revision": 0, "state": state})
    assert response.status_code == 200
    result = client.get(f"/api/gm/workspace/{cid}/character-sheets", headers=AUTH)
    assert result.status_code == 200
    pc, npc = result.json()["sheets"]
    assert pc["groups"]["背景"][0]["body"] == "公开的来历"
    assert npc["groups"]["概览"][0]["body"] == "生命上限 6"
    assert "当前 HP" not in result.text and "幕后信息" not in result.text


def test_character_sheet_test_desk_is_isolated_and_uses_shared_projection():
    cid = make_conversation()
    path = f"/api/gm/workspace/{cid}/character-sheet-preview"
    assert client.get(path, headers=AUTH).status_code == 409
    assert client.patch(f"/api/conversations/{cid}/test-mode", headers=AUTH, json={"enabled": True}).is_success
    result = client.get(path, headers=AUTH)
    assert result.is_success, result.text
    systems = {item["system_id"]: item["sheets"] for item in result.json()["systems"]}
    assert set(systems) == {"daggerheart", "cairn", "mothership", "blades_in_the_dark", "triangle_agency", "wildsea"}
    pc, npc = systems["daggerheart"]
    assert pc["role"] == "pc" and pc["identity"]["职业"] == "术士 Sorcerer"
    assert npc["role"] == "npc" and npc["is_l3"] and npc["identity"]["等级"] == "1 级"
    assert {"概览", "能力", "领域卡", "装备"} <= npc["groups"].keys()
    assert client.get(f"/api/gm/workspace/{cid}/character-sheets", headers=AUTH).json()["sheets"] == []
    assert client.patch(f"/api/conversations/{cid}/test-mode", headers=AUTH, json={"enabled": False}).is_success
    assert client.get(path, headers=AUTH).status_code == 409


def test_workspace_recap_uses_visible_messages_and_saves_incrementally(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    stamp = appmod.now_iso()
    with appmod.db_connect() as conn:
        conn.executemany("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)", [
            (cid, "system", "GM_ONLY SECRET", stamp),
            (cid, "user", "我修复了港区灯塔。", stamp),
            (cid, "assistant", "航道重新开放。" + appmod.TEST_DIAGNOSTIC_SEPARATOR
             + "这里只列实际装配、门禁和工具记录 DEBUG SECRET", stamp),
        ])
    path = f"/api/gm/workspace/{cid}/recap"
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://gm.invalid")
    monkeypatch.setattr(appmod.workspace_views, "RECAP_BASE_URL", "https://recap.invalid")
    monkeypatch.setattr(appmod.workspace_views, "RECAP_API_KEY", "recap-key")
    monkeypatch.setattr(appmod.workspace_views, "RECAP_API_MODE", "responses")
    monkeypatch.setattr(appmod.workspace_views, "RECAP_MODEL", "")
    assert client.post(path, headers=AUTH).status_code == 503
    monkeypatch.setattr(appmod.workspace_views, "RECAP_MODEL", "recap-model")
    requests = []

    class FakeClient:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass

        async def post(self, url, headers, json):
            assert url == "https://recap.invalid/responses"
            assert headers["Authorization"] == "Bearer recap-key"
            assert json["model"] == "recap-model"
            requests.append(json)
            return appmod.httpx.Response(200, json={"output_text": "• 灯塔修好，航道重新开放。"},
                                          request=appmod.httpx.Request("POST", url))

    monkeypatch.setattr(appmod.httpx, "AsyncClient", FakeClient)
    assert client.get(path, headers=AUTH).json()["pending_messages"] == 2
    first = client.post(path, headers=AUTH)
    assert first.status_code == 200
    result = first.json()
    assert result["pending_messages"] == 0
    packed = requests[0]["input"][1]["content"]
    assert "航道重新开放" in packed and "SECRET" not in packed
    assert client.post(path, headers=AUTH).json() == result
    assert len(requests) == 1
    with appmod.db_connect() as conn:
        conn.execute("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
                     (cid, "assistant", "首艘货轮入港。", stamp))
        gm_summary = conn.execute("SELECT summary_text FROM gm_sessions WHERE id=?", (session["id"],)).fetchone()
    assert gm_summary["summary_text"] == ""
    second = client.post(path, headers=AUTH).json()
    assert second["through_message_id"] > result["through_message_id"]
    assert "• 灯塔修好" in requests[1]["input"][1]["content"]
    assert client.get(f"/api/gm/workspace/{cid}", headers=AUTH).json()["recap"] == second


def test_trpg_workspace_player_notes_are_versioned_and_separate_from_campaign_canon():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    sid = session['id']
    with appmod.db_connect() as conn:
        conn.execute(
            "UPDATE gm_sessions SET mode='campaign',binding_json=?,state_json=?,state_revision=2 WHERE id=?",
            (json.dumps({'campaign_id': 'notes-test', 'campaign_title': '记录测试', 'status': 'active'}),
             json.dumps({'player_visible': {'world': {'location': '旧车站'}}}, ensure_ascii=False), sid))

    npc = client.post(f'/api/gm/workspace/{cid}/notes', headers=AUTH, json={
        'note_type': 'npc', 'action': 'save', 'expected_revision': 0,
        'fields': {'name': '伊芙', 'role': '站务员', 'status': '警惕',
                   'location': '旧车站', 'description': '反复确认乘客名单'}
    })
    assert npc.status_code == 200, npc.text
    npc_note = npc.json()['note']
    assert npc_note['name'] == '伊芙'
    assert npc.json()['workspace_revision'] == 1
    assert npc.json()['session_state_revision'] == 2

    stale = client.post(f'/api/gm/workspace/{cid}/notes', headers=AUTH, json={
        'note_type': 'world', 'action': 'save', 'expected_revision': 0,
        'fields': {'title': '线索', 'body': '广播里出现了不属于本站的编号'}
    })
    assert stale.status_code == 409

    world = client.post(f'/api/gm/workspace/{cid}/notes', headers=AUTH, json={
        'note_type': 'world', 'action': 'save', 'expected_revision': 1,
        'fields': {'title': '异常广播', 'category': '线索',
                   'body': '广播里出现了不属于本站的编号', 'tags': ['广播', '待核实']}
    })
    assert world.status_code == 200
    assert world.json()['workspace_revision'] == 2
    assert world.json()['session_state_revision'] == 2

    workspace = client.get(f'/api/gm/workspace/{cid}', headers=AUTH)
    assert workspace.status_code == 200
    data = workspace.json()
    assert data['player_notes']['npcs'][0]['id'] == npc_note['id']
    assert data['player_notes']['world'][0]['title'] == '异常广播'
    assert data['session']['workspace_revision'] == 2
    assert data['session']['state_revision'] == 2
    assert data['world']['location'] == '旧车站'
    assert '伊芙' not in json.dumps(data['world'], ensure_ascii=False)

    deleted = client.post(f'/api/gm/workspace/{cid}/notes', headers=AUTH, json={
        'note_type': 'npc', 'action': 'delete', 'expected_revision': 2,
        'note_id': npc_note['id']
    })
    assert deleted.status_code == 200
    assert deleted.json()['workspace_revision'] == 3
    assert deleted.json()['session_state_revision'] == 2
    after = client.get(f'/api/gm/workspace/{cid}', headers=AUTH).json()
    assert after['player_notes']['npcs'] == []
    assert after['session']['workspace_revision'] == 3
    assert after['session']['state_revision'] == 2
    with appmod.db_connect() as conn:
        stored = conn.execute("SELECT state_json,state_revision,workspace_revision FROM gm_sessions WHERE id=?", (sid,)).fetchone()
        note_row = conn.execute("SELECT note_json FROM gm_workspace_notes WHERE session_id=? AND note_type='world'", (sid,)).fetchone()
        events = conn.execute(
            "SELECT event_type,provenance FROM gm_events WHERE session_id=? AND event_type LIKE 'player_note_%' ORDER BY id",
            (sid,)
        ).fetchall()
    state = json.loads(stored['state_json'])
    assert state['player_visible']['world']['location'] == '旧车站'
    assert 'player_notes' not in state
    assert json.loads(note_row['note_json'])['title'] == '异常广播'
    assert stored['state_revision'] == 2
    assert stored['workspace_revision'] == 3
    assert [event['event_type'] for event in events] == ['player_note_saved', 'player_note_saved', 'player_note_deleted']
    assert all(event['provenance'] == 'user_authored_annotation' for event in events)


def test_trpg_workspace_note_validation_rejects_empty_required_fields_and_oversized_text():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    empty = client.post(f'/api/gm/workspace/{cid}/notes', headers=AUTH, json={
        'note_type': 'npc', 'expected_revision': 0, 'fields': {'name': '  '}
    })
    assert empty.status_code == 400
    oversized = client.post(f'/api/gm/workspace/{cid}/notes', headers=AUTH, json={
        'note_type': 'world', 'expected_revision': 0,
        'fields': {'title': 'too long', 'body': 'x' * 4001}
    })
    assert oversized.status_code == 400

def test_trpg_workspace_public_map_marker_projection_and_structured_roll_cards_are_sanitized():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    sid = session['id']
    stamp = appmod.now_iso()
    public_state = {
        'player_visible': {
            'world': {
                'location': '灰桥港',
                'map': {
                    'title': '灰桥港周边',
                    'description': '已探索的公开区域',
                    'grid_size': 10,
                    'markers': [
                        {'id': 'm1', 'name': '旧灯塔', 'category': '地点',
                         'x': 23.5, 'y': 61, 'notes': '灯塔停止运转'},
                        {'id': 'bad', 'name': '越界标记', 'x': 120, 'y': 5},
                        {'id': 'secret', 'name': '隐藏地点', 'x': 10, 'y': 10,
                         'gm_secret': 'never returned'},
                    ],
                    'gm_secret': 'never returned',
                },
            }
        }
    }
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET state_json=? WHERE id=?",
                     (json.dumps(public_state, ensure_ascii=False), sid))
        conn.execute(
            "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) "
            "VALUES(?,?,?,?,?,?,?)",
            (sid, 'system_operation', 'gm_runtime', 'daggerheart_runtime',
             json.dumps({'operation': 'quick_roll',
                         'player_card': {'result': '成功', 'total': 14, 'difficulty': 12,
                                         'summary': '你成功翻越了断桥。'},
                         'host_events': [{'gm_secret': 'hidden'}]}, ensure_ascii=False),
             0, stamp))

    response = client.get(f'/api/gm/workspace/{cid}', headers=AUTH)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['map']['title'] == '灰桥港周边'
    assert len(data['map']['markers']) == 2
    assert all(0 <= marker['x'] <= 100 and 0 <= marker['y'] <= 100 for marker in data['map']['markers'])
    assert all('gm_secret' not in marker for marker in data['map']['markers'])
    assert 'gm_secret' not in data['map']
    assert len(data['rolls']) == 1
    assert data['rolls'][0]['card']['result'] == '成功'
    assert data['rolls'][0]['card']['total'] == 14
    assert data['rolls'][0]['view']['verdict'] == {'label': '成功', 'tone': 'success'}
    assert 'host_events' not in data['rolls'][0]


@pytest.mark.parametrize(("system", "actor", "expected"), [
    ("blades_in_the_dark", {"stress": 0, "blades": 3, "xp": {"Insight": 2}},
     {"压力": (0, 9), "刀锋": (3, None), "Insight XP": (2, None)}),
    ("mothership", {"hp": 14, "wounds": 1, "stress": 5},
     {"生命": (14, None), "伤口": (1, None), "压力": (5, 20)}),
    ("cairn", {"hp": 3, "max_hp": 4, "slots": 8, "str": 11},
     {"HP（伤害防护）": (3, 4), "已占物品槽": (8, 10), "力量": (11, None)}),
    ("triangle_agency", {"commendations": 7, "qa": {"Empathy": {"current": 0, "max": 3}}},
     {"嘉奖": (7, None), "共情 QA": (0, 3)}),
])
def test_workspace_projects_current_resources_by_system(system, actor, expected):
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    state = {"quick_resource_state": {
        "characters": {"pc": {"role": "player", "gm_secret": 73, **actor}},
        "mission": {"chaos": 6},
    }}
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET binding_json=?,state_json=? WHERE id=?",
                     (json.dumps({"system_id": system}), json.dumps(state), sid))
    view = client.get(f"/api/gm/workspace/{cid}", headers=AUTH).json()
    assert {item["label"]: (item["current"], item.get("maximum"))
            for item in view["characters"][0]["resources"]} == expected
    if system == "triangle_agency":
        assert view["system"]["gm"]["chaos"] == 6

def test_player_workspace_notes_are_not_injected_into_gm_context(monkeypatch, tmp_path):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    root = tmp_path / 'workbench'
    for relative in appmod.GM_FILES.values():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        write_gm_fixture(path, '# GM source\n\n## 核心职责\n只读运行测试资料。\n')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    monkeypatch.setattr(appmod, 'GM_CACHE_SIGNATURE', None)

    saved = client.post(f'/api/gm/workspace/{cid}/notes', headers=AUTH, json={
        'note_type': 'npc', 'action': 'save', 'expected_revision': 0,
        'fields': {'name': '伊芙', 'description': 'PLAYER_PRIVATE_NOTE_7E1C'}
    })
    assert saved.status_code == 200, saved.text
    messages, inspector = appmod.build_gm_context(
        cid, [{'role': 'user', 'content': '继续调查。'}])
    assembled = '\n'.join(str(item.get('content') or '') for item in messages)
    assert 'PLAYER_PRIVATE_NOTE_7E1C' not in assembled
    assert '"player_notes"' not in assembled
    tool_snapshot = appmod.execute_gm_tool('inspect_session', {}, session['id'])
    assert 'player_notes' not in tool_snapshot['state']
    snapshot_text = json.dumps(tool_snapshot, ensure_ascii=False)
    assert 'PLAYER_PRIVATE_NOTE_7E1C' not in snapshot_text
    assert '伊芙' not in snapshot_text
    workspace = client.get(f'/api/gm/workspace/{cid}', headers=AUTH)
    assert workspace.status_code == 200
    assert workspace.json()['player_notes']['npcs'][0]['description'] == 'PLAYER_PRIVATE_NOTE_7E1C'

def test_trpg_workspace_notes_round_trip_through_complete_archive():
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    saved = client.post(f'/api/gm/workspace/{cid}/notes', headers=AUTH, json={
        'note_type': 'world', 'action': 'save', 'expected_revision': 0,
        'fields': {'title': '灰桥港', 'category': '地点',
                   'body': '港口西侧有一座废弃灯塔。', 'tags': ['地点', '灯塔']}
    })
    assert saved.status_code == 200, saved.text
    assert saved.json()['workspace_revision'] == 1

    archive_response = client.get(f'/api/conversations/{cid}/archive', headers=AUTH)
    assert archive_response.status_code == 200
    archive = archive_response.json()
    assert len(archive['gm_workspace_notes']) == 1
    assert archive['gm_session']['workspace_revision'] == 1

    imported = client.post('/api/conversations/import', headers=AUTH, json=archive)
    assert imported.status_code == 200, imported.text
    new_cid = imported.json()['conversation_id']
    restored = client.get(f'/api/gm/workspace/{new_cid}', headers=AUTH)
    assert restored.status_code == 200
    data = restored.json()
    assert data['session']['workspace_revision'] == 1
    assert data['session']['state_revision'] == session['state_revision']
    assert data['player_notes']['world'][0]['title'] == '灰桥港'
    assert data['player_notes']['world'][0]['body'] == '港口西侧有一座废弃灯塔。'
    assert data['player_notes']['world'][0]['id'] != archive['gm_workspace_notes'][0]['id']




def test_campaign_adapter_validation_uses_manifest_declared_ids_and_assertions(tmp_path):
    campaign = tmp_path / "campaign"
    campaign.mkdir()
    (campaign / "SESSION_STATE.md").write_text("status: ready\nscene: not_opened\n", encoding="utf-8")
    manifest = {
        "runtime_character_bindings": {
            "guest_pc": {"runtime_character_id": "guest-runtime-01", "sheet_id": "guest-sheet-01"}
        },
        "campaign_adapter": {
            "checkpoint_requirements": {
                "character_bindings": ["guest_pc"],
                "characters": ["guest_pc"],
                "damage_targets": ["guest_pc"]
            },
            "required_runtime_character_bindings": ["guest_pc"],
            "file_assertions": [{
                "path": "SESSION_STATE.md",
                "contains_all": ["status: ready"],
                "regex_all": [r"(?im)^scene:\s*not_opened$"]
            }]
        }
    }
    checkpoint = {
        "binding": {"character_bindings": {"guest_pc": {}}},
        "runtime_state": {
            "characters": {"guest_pc": {"hp": 5}},
            "damage_targets": {"guest_pc": {"marked": 0}}
        }
    }
    assert appmod._campaign_adapter_validation_errors(campaign, manifest, checkpoint, {}) == []
    checkpoint["runtime_state"]["characters"] = {}
    errors = appmod._campaign_adapter_validation_errors(campaign, manifest, checkpoint, {})
    assert any("guest_pc" in error and "resources" in error for error in errors)


def test_system_preflight_adapter_is_loaded_from_the_bound_system_folder(monkeypatch, tmp_path):
    root = tmp_path / "workbench"
    adapter = root / "Systems" / "Example_System" / "Runtime" / "preflight_adapter.py"
    adapter.parent.mkdir(parents=True)
    adapter.write_text(
        'SYSTEM_ID = "example-system"\n'
        'def validate_preflight(campaign_root, manifest, checkpoint, system_binding):\n'
        '    return []\n',
        encoding="utf-8"
    )
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", root)
    module, path = appmod._load_system_preflight_adapter(
        "example-system", "Systems/Example_System/Runtime/preflight_adapter.py"
    )
    assert module.SYSTEM_ID == "example-system"
    assert path == adapter.resolve()


def test_gm_preflight_receipt_is_bound_to_current_source_fingerprints(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    report = {
        "campaign_id": "campaign_alpha",
        "manifest_sha256": "manifest-a",
        "checkpoint_sha256": "checkpoint-a",
        "system_adapter_sha256": "adapter-a",
        "session_state_revision": 0,
        "gm_preflight_source_hashes": {"Campaign/GM_PREP.md": "source-a"}
    }
    with appmod.db_connect() as conn:
        conn.execute(
            "UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?",
            (json.dumps({"campaign_id": "campaign_alpha", "status": "preparation"}), session["id"]),
        )
    monkeypatch.setattr(appmod, "_inspect_campaign_preflight", lambda _session_id: report)
    monkeypatch.setattr(appmod, "_campaign_preflight_blockers", lambda _report: [])
    fingerprint = appmod._gm_preflight_fingerprint(report)
    appmod.append_gm_event(
        session["id"], "gm_preflight_started", "runtime", "engineering_preflight_passed",
        fingerprint, 0,
    )
    saved = appmod._record_gm_preflight_result(
        session["id"],
        {"status": "READY", "summary": "NPC、场景、规则和状态均已恢复。", "known_limits": []},
        request_key="test-gm-preflight"
    )
    assert saved["recorded"] is True
    assert appmod._valid_gm_preflight_receipt(session["id"], report) == (True, None)
    changed = {**report, "gm_preflight_source_hashes": {"Campaign/GM_PREP.md": "source-b"}}
    valid, reason = appmod._valid_gm_preflight_receipt(session["id"], changed)
    assert valid is False
    assert "资料" in reason


def test_system_preflight_adapter_resolves_its_own_system_directory(monkeypatch, tmp_path):
    root = tmp_path / "workbench"
    adapter_path = root / "Systems" / "CustomRules" / "Runtime" / "preflight_adapter.py"
    adapter_path.parent.mkdir(parents=True)
    adapter_path.write_text('SYSTEM_ID = "custom-rules"\n', encoding="utf-8")
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", root)

    module, resolved = appmod._load_system_preflight_adapter(
        "custom-rules", "Systems/CustomRules/Runtime/preflight_adapter.py"
    )

    assert resolved == adapter_path
    assert module.SYSTEM_ID == "custom-rules"
    assert Path(module.__dict__["_TRPG_SYSTEM_ROOT"]) == root / "Systems" / "CustomRules"


def test_campaign_adapter_validation_uses_manifest_ids_not_campaign_constants(tmp_path):
    root = tmp_path / "campaign"
    root.mkdir()
    (root / "SYSTEM_BINDING.md").write_text("- system_id: custom-rules\n", encoding="utf-8")
    manifest = {
        "runtime_character_bindings": {
            "npc_delta": {"runtime_character_id": "runtime-delta", "sheet_id": "sheet-delta"}
        },
        "campaign_adapter": {
            "checkpoint_requirements": {
                "character_bindings": ["pc_sigma"],
                "characters": ["pc_sigma"],
                "damage_targets": ["pc_sigma"],
            },
            "required_runtime_character_bindings": ["npc_delta"],
            "file_assertions": [
                {"path": "SYSTEM_BINDING.md", "contains_all": ["system_id: custom-rules"]}
            ],
        },
    }
    checkpoint = {
        "binding": {"character_bindings": {"pc_sigma": {"sheet_id": "sheet-sigma"}}},
        "runtime_state": {
            "characters": {"pc_sigma": {"hope": 1}},
            "damage_targets": {"pc_sigma": {"hp_marked": 0}},
        },
    }

    assert appmod._campaign_adapter_validation_errors(root, manifest, checkpoint, {}) == []


def test_campaign_restricted_sources_use_manifest_access_modes(monkeypatch, tmp_path):
    campaign_root = tmp_path / "Campaigns"
    campaign = campaign_root / "CustomCampaign"
    campaign.mkdir(parents=True)
    (campaign / "NPC_CARD.md").write_text(
        "## Opening\nPublic-to-GM opening excerpt.\n\n## Secret\nPrivate full-profile detail.\n",
        encoding="utf-8",
    )
    (campaign / "PREFLIGHT_RUNTIME_MANIFEST.json").write_text(json.dumps({
        "campaign_adapter": {
            "restricted_sources": [{
                "path": "NPC_CARD.md",
                "access": {
                    "gm_preflight": {"allow_full": True},
                    "opening": {"sections": ["## Opening"]},
                },
            }]
        }
    }), encoding="utf-8")
    monkeypatch.setattr(appmod, "_campaign_root", lambda: campaign_root)

    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    with appmod.db_connect() as conn:
        conn.execute(
            "UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?",
            (json.dumps({"campaign_id": "CustomCampaign", "status": "preparation"}), session["id"]),
        )

    with pytest.raises(ValueError, match="Manifest 限制来源"):
        appmod._read_bound_campaign_source(session["id"], "NPC_CARD.md")
    opening = appmod._read_bound_campaign_source(
        session["id"], "NPC_CARD.md", sections=("## Opening",), access_mode="opening"
    )
    assert "Public-to-GM opening excerpt" in opening["excerpt"]
    assert "Private full-profile detail" not in opening["excerpt"]
    full = appmod._read_bound_campaign_source(
        session["id"], "NPC_CARD.md", access_mode="gm_preflight"
    )
    assert "Private full-profile detail" in full["excerpt"]
    with pytest.raises(ValueError, match="不允许读取"):
        appmod._read_bound_campaign_source(
            session["id"], "NPC_CARD.md", sections=("## Secret",), access_mode="opening"
        )


def test_gm_preflight_completion_requires_current_engineering_receipt(monkeypatch):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    with appmod.db_connect() as conn:
        conn.execute(
            "UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?",
            (json.dumps({"campaign_id": "CustomCampaign", "status": "preparation"}), session["id"]),
        )
    report = {
        "campaign_id": "CustomCampaign",
        "manifest_sha256": "manifest-a",
        "checkpoint_sha256": "checkpoint-a",
        "system_adapter_sha256": "adapter-a",
        "gm_core_source_hashes": {"GM_RUNTIME_CONTEXT.md": "core-a"},
        "session_state_revision": 0,
        "gm_preflight_source_hashes": {"Campaign/README.md": "campaign-a"},
    }
    monkeypatch.setattr(appmod, "_inspect_campaign_preflight", lambda _sid: report)
    monkeypatch.setattr(appmod, "_campaign_preflight_blockers", lambda _report: [])

    with pytest.raises(ValueError, match="Engineering Preflight start event"):
        appmod._record_gm_preflight_result(
            session["id"], {"status": "READY", "summary": "Prepared.", "known_limits": []}
        )

    fingerprint = appmod._gm_preflight_fingerprint(report)
    appmod.append_gm_event(
        session["id"], "gm_preflight_started", "runtime", "engineering_preflight_passed",
        fingerprint, 0,
    )
    result = appmod._record_gm_preflight_result(
        session["id"], {"status": "READY", "summary": "Prepared.", "known_limits": []}
    )
    assert result["recorded"] and result["status"] == "READY"
    assert appmod._valid_gm_preflight_receipt(session["id"], report) == (True, None)

    changed_report = {**report, "gm_core_source_hashes": {"GM_RUNTIME_CONTEXT.md": "core-b"}}
    valid, reason = appmod._valid_gm_preflight_receipt(session["id"], changed_report)
    assert not valid
    assert "资料" in reason


@pytest.mark.parametrize("command", ["Preflight", "初始化会话"])
def test_ai_gm_preflight_assembles_manifest_and_system_adapter_context(monkeypatch, tmp_path, caplog, command):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    root = tmp_path / "workbench"

    for relative in appmod.GM_FILES.values():
        write_gm_fixture(root / relative, "# GM source\n\n## Core section\nProtected GM core index.")

    system_root = root / "Systems" / "CustomRules"
    adapter_path = system_root / "Runtime" / "preflight_adapter.py"
    adapter_path.parent.mkdir(parents=True)
    adapter_path.write_text(
        'SYSTEM_ID = "custom-rules"\n'
        'GM_PREFLIGHT_SOURCES = [{"path": "Systems/CustomRules/PREFLIGHT.md", '
        '"purpose": "custom rules runtime", "sections": ["## Runtime"], "required": True}]\n'
        'def validate_preflight(campaign_root, manifest, checkpoint, system_binding):\n'
        '    return []\n',
        encoding="utf-8",
    )
    (system_root / "PREFLIGHT.md").write_text(
        "## Runtime\nCUSTOM_SYSTEM_RULE_FACT\n", encoding="utf-8"
    )

    campaign_id = "CustomCampaign"
    campaign = root / "Campaigns" / campaign_id
    (campaign / "Sessions").mkdir(parents=True)
    (campaign / "Runtime" / "state").mkdir(parents=True)
    (campaign / "README.md").write_text("# Custom Campaign\nCampaign premise.\n", encoding="utf-8")
    (campaign / "CAMPAIGN_STATE.md").write_text(
        "# Campaign State\nCUSTOM_CAMPAIGN_CANON_FACT\n", encoding="utf-8"
    )
    (campaign / "PREFLIGHT.md").write_text(
        "# Preflight\nPREPARATION_READY\nNOT_STARTED\n", encoding="utf-8"
    )
    (campaign / "SESSION_STATE.md").write_text(
        "# Session State\n- Status: NOT_STARTED\n- Scene: NOT_OPENED\n", encoding="utf-8"
    )
    (campaign / "SYSTEM_BINDING.md").write_text(
        "- system_id: custom-rules\n- ruleset: custom-rules\n- ruleset_version: v1\n",
        encoding="utf-8",
    )
    (campaign / "GM_PREP.md").write_text(
        "# GM Prep\nCUSTOM_CAMPAIGN_PREP_FACT\n", encoding="utf-8"
    )
    (campaign / "OPENING.md").write_text(
        "## Opening\nOpening source is ready.\n", encoding="utf-8"
    )
    checkpoint = {
        "bound": True,
        "revision": 0,
        "binding": {
            "campaign_id": "runtime-custom-campaign",
            "ruleset": "custom-rules",
            "ruleset_version": "v1",
            "character_bindings": {},
        },
        "runtime_state": {"characters": {}, "damage_targets": {}},
    }
    (campaign / "Runtime" / "state" / "campaign.json").write_text(
        json.dumps(checkpoint), encoding="utf-8"
    )
    manifest = {
        "schema": "trpg-campaign-preflight-manifest-v2",
        "campaign_id": campaign_id,
        "runtime_campaign_id": "runtime-custom-campaign",
        "campaign_name": "Custom Campaign",
        "system_id": "custom-rules",
        "system_adapter": "Systems/CustomRules/Runtime/preflight_adapter.py",
        "runtime_character_bindings": {},
        "preflight_read": [
            {"path": "README.md", "purpose": "Campaign entry"},
            {"path": "CAMPAIGN_STATE.md", "purpose": "Campaign state"},
            {"path": "PREFLIGHT.md", "purpose": "Preflight gate"},
            {"path": "SYSTEM_BINDING.md", "purpose": "System binding"},
            {"path": "SESSION_STATE.md", "purpose": "Session state"},
            {"path": "Runtime/state/campaign.json", "checkpoint": True},
        ],
        "read_on_start_only": [{"path": "OPENING.md", "purpose": "Opening source"}],
        "campaign_adapter": {
            "system_binding_path": "SYSTEM_BINDING.md",
            "checkpoint_path": "Runtime/state/campaign.json",
            "opening_source": {
                "path": "OPENING.md",
                "context_sections": ["## Opening"],
            },
            "gm_preflight_read": [
                {"path": "README.md", "purpose": "Campaign premise", "required": True},
                {"path": "CAMPAIGN_STATE.md", "purpose": "Campaign canon", "required": True},
                {"path": "GM_PREP.md", "purpose": "GM preparation", "required": True, "max_chars": 1},
            ],
        },
    }
    (campaign / "PREFLIGHT_RUNTIME_MANIFEST.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )

    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", root)
    monkeypatch.setattr(
        appmod, "_resolve_workbench_path",
        lambda: {"resolved": True, "path": str(root)},
    )
    with appmod.db_connect() as conn:
        conn.execute(
            "UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?",
            (json.dumps({"campaign_id": campaign_id, "status": "preparation"}), session["id"]),
        )

    engineering = appmod._inspect_campaign_preflight(session["id"])
    assert appmod._campaign_preflight_blockers(engineering) == []

    messages, inspector = appmod.build_gm_context(
        cid, [{"role": "user", "content": command}]
    )
    prompt = messages[0]["content"]
    assert inspector["context_route"]["profile"] == "preflight"
    assert inspector["workflow_only_request"] is True
    assert "快速初始化本场会话" in prompt
    assert not any(source["path"].casefold() in appmod.AUTHORING_METHOD_PATHS and source["loaded"]
                   for source in inspector["sources"])
    assert "CUSTOM_CAMPAIGN_CANON_FACT" in prompt
    assert "CUSTOM_CAMPAIGN_PREP_FACT" in prompt
    assert "scope=preflight_campaign_source" in caplog.text
    assert "threshold=1" in caplog.text
    assert "CUSTOM_SYSTEM_RULE_FACT" in prompt
    assert all(
        source["loaded"] and not source["truncated"]
        for source in inspector["sources"]
        if source["path"] in appmod.GM_FILES.values()
    )
    assert any(source["path"].endswith("/GM_PREP.md") and source["loaded"] and not source["truncated"]
               for source in inspector["sources"])
    assert any(
        source["path"] == "Systems/CustomRules/PREFLIGHT.md" and source["loaded"]
        for source in inspector["sources"]
    )


@pytest.mark.parametrize(("request_text", "profile", "entry"), [
    ("请设计一个遭遇", "design", "MODULE_DESIGN_SKILL.md"),
    ("帮我找一个模组", "module_selection", "MODULE_SELECTION_SKILL.md"),
    ("帮我找一个适合两小时的 Cairn 模组", "module_selection", "MODULE_SELECTION_SKILL.md"),
    ("请制作一张人物卡", "character_creation", "CHARACTER_CREATION_SKILL.md"),
    ("给我做一张 Daggerheart 角色卡", "character_creation", "CHARACTER_CREATION_SKILL.md"),
    ("建卡", "character_creation", "CHARACTER_CREATION_SKILL.md"),
    ("请备团", "prep", "SESSION_PREP_SKILL.md"),
    ("开始备团", "prep", "SESSION_PREP_SKILL.md"),
    ("准备本场", "prep", "SESSION_PREP_SKILL.md"),
    ("复核备团", "prep", "12_PREP_DESIGN_AND_SECOND_PASS_REVIEW.md"),
    ("用高级模型做备团 QA", "prep", "ADVANCED_MODEL_PREP_QA_PROTOCOL.md"),
    ("独立复核备团", "prep", "ADVANCED_MODEL_PREP_QA_PROTOCOL.md"),
])
def test_authoring_loads_its_entry_and_keeps_runtime_skills_out(request_text, profile, entry):
    cid = make_conversation()
    messages, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": request_text}])
    loaded = {source["path"] for source in inspector["sources"] if source["loaded"]}
    assert inspector["context_route"]["profile"] == profile
    assert f"GM_Training/{entry}" in loaded
    assert loaded.isdisjoint(appmod.GM_FILES.values())
    if entry == "SESSION_PREP_SKILL.md":
        assert "GM_Training/ADVANCED_MODEL_PREP_QA_PROTOCOL.md" not in loaded
        assert "GM_Training/12_PREP_DESIGN_AND_SECOND_PASS_REVIEW.md" not in loaded
    if profile != "prep":
        assert {path for path in loaded if path.casefold() in appmod.AUTHORING_METHOD_PATHS} == {f"GM_Training/{entry}"}
    assert "当前任务是桌外工作" in messages[0]["content"]


def test_live_and_authoring_reference_tools_follow_the_current_phase():
    sid = appmod.ensure_gm_session(make_conversation())["id"]
    design = "GM_Training/MODULE_DESIGN_SKILL.md"
    prep = "GM_Training/SESSION_PREP_SKILL.md"
    selection = "GM_Training/MODULE_SELECTION_SKILL.md"
    creation = "GM_Training/CHARACTER_CREATION_SKILL.md"
    runtime = appmod.GM_FILES["主 GM Skill（现场运行）"]
    blades = "Systems/Blades_in_the_Dark"
    score_template = f"{blades}/Campaigns/DOSKVOL_01_ASH_AND_DEBTS/Operations/SCORE_PREP_TEMPLATE.md"

    def read(path, *, authoring=False):
        return appmod.execute_gm_tool("read_knowledge_source", {"path": path}, sid, authoring=authoring)

    assert read(runtime)["view"] == "brief"
    for path in (design, prep, selection, creation):
        assert "系统专属工作流" in read(path, authoring=True)["excerpt"]
    for path in (design, prep, selection, creation, score_template):
        with pytest.raises(ValueError, match="当前任务阶段"):
            read(path)
    for path in (runtime, f"{blades}/RUNTIME_PROTOCOL.md"):
        with pytest.raises(ValueError, match="当前任务阶段"):
            read(path, authoring=True)

    for path in (design, prep, selection, creation):
        query = {"query": Path(path).name, "scope": "gm"}
        live_matches = appmod.execute_gm_tool("search_knowledge", query, sid)["results"]
        assert all(hit["path"] != path for hit in live_matches)
        authoring_matches = appmod.execute_gm_tool("search_knowledge", query, sid, authoring=True)["results"]
        assert any(hit["path"] == path for hit in authoring_matches)


@pytest.mark.parametrize("authoring", [False, True])
@pytest.mark.parametrize("remote", [False, True])
def test_gm_knowledge_tools_exclude_test_material_and_historical_reviews(monkeypatch, tmp_path, authoring, remote):
    sid = appmod.ensure_gm_session(make_conversation())["id"]
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET binding_json=? WHERE id=?",
                     (json.dumps({"system_id": "cairn"}), sid))
    root = tmp_path / "workbench"
    paths = (
        "GM_Training/Testing/Fixtures/ORACLE.md",
        "GM_Training/Acceptance_Test_Fixtures/ORACLE.md",
        "GM_Training/Acceptance_Reports/ORACLE.md",
        "Systems/Cairn/Testing/ORACLE.md",
        "GM_Training/REVIEWS/Design_Reviews/OLD_REVIEW.md",
        "Systems/Cairn/Research/Archive/OLD_REVIEW.md",
    )
    reference = "GM_Training/04_EVALUATION_FRAMEWORK.md"
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", root)
    if remote:
        monkeypatch.setattr(appmod, "_knowledge_local_files", lambda: [])
        monkeypatch.setattr(appmod, "_github_tree", lambda: [{"path": path} for path in (*paths, reference)])
        monkeypatch.setattr(appmod, "GM_REMOTE_FILE_CACHE", {})
        loaded = []

        def read_remote(path):
            loaded.append(path)
            return "# sample needle", "github_fallback"

        monkeypatch.setattr(appmod, "_read_source_text", read_remote)
    else:
        for path in (*paths, reference):
            write_gm_fixture(root / path, "# sample needle")
        monkeypatch.setattr(appmod, "_knowledge_local_files", lambda: [root / path for path in (*paths, reference)])

    result = appmod.execute_gm_tool("search_knowledge", {"query": "sample needle"}, sid, authoring=authoring)
    assert [hit["path"] for hit in result["results"]] == [reference]
    for path in paths:
        with pytest.raises(ValueError, match="当前任务阶段"):
            appmod.execute_gm_tool("read_knowledge_source", {"path": path}, sid, authoring=authoring)
    if remote:
        assert loaded == [reference]


@pytest.mark.parametrize(("system_id", "folder"), [
    ("blades_in_the_dark", "Blades_in_the_Dark"),
    ("daggerheart", "Daggerheart"),
    ("cairn", "Cairn"),
    ("triangle_agency", "Triangle_Agency"),
    ("mothership", "Mothership"),
    ("wildsea", "Wildsea"),
])
def test_bound_authoring_loads_only_the_matching_system_and_section(system_id, folder):
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET binding_json=? WHERE id=?",
                     (json.dumps({"system_id": system_id}), sid))

    workflow = f"Systems/{folder}/AUTHORING.md"
    for text, profile in (
        ("找一个适合两小时的模组", "module_selection"),
        ("继续设计这个 Score", "design"),
        ("请为下一场备团", "prep"),
        ("$trpg-session-prep 下一场", "prep"),
        ("制作一张新角色卡", "character_creation"),
        ("展示我的角色卡", "character_card"),
        ("我走到窗边看看", "scene"),
    ):
        _, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": text}])
        assert inspector["context_route"]["profile"] == profile
        loaded = [source for source in inspector["sources"]
                  if source["loaded"] and source["path"].startswith("Systems/")]
        if profile in appmod.AUTHORING_PROFILES:
            assert [source["path"] for source in loaded] == [workflow]
            assert loaded[0]["sections"] == [appmod.AUTHORING_SECTIONS[profile]]
        else:
            assert not any(source["path"].endswith("/AUTHORING.md") for source in loaded)
    with pytest.raises(ValueError, match="当前任务阶段"):
        appmod.execute_gm_tool("read_knowledge_source", {"path": workflow}, sid)
    query = {"query": "AUTHORING.md", "scope": "system"}
    assert not appmod.execute_gm_tool("search_knowledge", query, sid)["results"]
    results = appmod.execute_gm_tool("search_knowledge", query, sid, authoring=True)["results"]
    assert {hit["path"] for hit in results} == {workflow}


@pytest.mark.parametrize(("request_text", "profile", "system_id", "folder"), [
    ("按 Cairn 2e 建卡", "character_creation", "cairn", "Cairn"),
    ("帮我找一个适合两小时的母舰模组", "module_selection", "mothership", "Mothership"),
    ("按 Blades in the Dark 设计一场 Score", "design", "blades_in_the_dark", "Blades_in_the_Dark"),
    ("按匕首心 Core Set 为下一场备团", "prep", "daggerheart", "Daggerheart"),
    ("按 Wildsea 建卡", "character_creation", "wildsea", "Wildsea"),
])
def test_unbound_authoring_uses_a_requested_system_for_this_turn(request_text, profile, system_id, folder):
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    _, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": request_text}])
    route = inspector["context_route"]
    assert route["profile"] == profile
    assert route["bound_system_id"] is None
    assert route["task_system_id"] == system_id
    workflow = f"Systems/{folder}/AUTHORING.md"
    section = appmod.AUTHORING_SECTIONS[profile]
    loaded = [source for source in inspector["sources"]
              if source["loaded"] and source["path"].startswith("Systems/")]
    assert [(source["path"], source["sections"]) for source in loaded] == [(workflow, [section])]
    scope = {"authoring": True, "task_system_id": route["task_system_id"]}
    source = appmod.execute_gm_tool("read_knowledge_source", {"path": workflow, "section": section}, sid, **scope)
    assert source["path"] == workflow
    hits = appmod.execute_gm_tool("search_knowledge", {"query": "AUTHORING.md", "scope": "system"}, sid, **scope)
    assert {hit["path"] for hit in hits["results"]} == {workflow}
    other = "Daggerheart" if folder != "Daggerheart" else "Cairn"
    with pytest.raises(ValueError, match="当前 Session"):
        appmod.execute_gm_tool("read_knowledge_source", {"path": f"Systems/{other}/AUTHORING.md"}, sid, **scope)
    _, live = appmod.build_gm_context(cid, [{"role": "user", "content": "我走到窗边看看"}])
    assert "task_system_id" not in live["context_route"]
    assert live["context_route"]["bound_system_id"] is None


@pytest.mark.parametrize(("binding", "text", "notice"), [
    ({}, "帮我找一个适合 Cairn 或母舰的模组", "多个系统"),
    ({"system_id": "daggerheart"}, "按 Cairn 2e 建卡", "与现有绑定冲突"),
])
def test_authoring_does_not_choose_a_system_when_scope_is_unclear(binding, text, notice):
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET binding_json=? WHERE id=?", (json.dumps(binding), sid))
    messages, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": text}])
    assert notice in messages[0]["content"]
    assert "task_system_id" not in inspector["context_route"]
    assert not any(source["loaded"] and source["path"].endswith("AUTHORING.md") for source in inspector["sources"])


@pytest.mark.parametrize(("system_id", "folder"), [
    ("daggerheart", "Daggerheart"),
    ("cairn", "Cairn"),
    ("blades_in_the_dark", "Blades_in_the_Dark"),
    ("triangle_agency", "Triangle_Agency"),
    ("mothership", "Mothership"),
])
def test_live_routes_load_bound_system_gm_brief_once(system_id, folder):
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET binding_json=? WHERE id=?", (json.dumps({"system_id": system_id}), sid))

    skill_path = f"Systems/{folder}/GM_SKILL.md"
    for action, profile in (("我走到窗边看看", "scene"), ("怎么判定？", "rules"), ("开始", "opening")):
        _, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": action}])
        assert inspector["context_route"]["profile"] == profile
        briefs = [source for source in inspector["sources"] if source["loaded"] and source["path"].startswith("Systems/")
                  and source["path"].endswith("/GM_SKILL.md")]
        assert [source["path"] for source in briefs] == [skill_path]
        assert briefs[0]["sections"] == [appmod.RUNTIME_BRIEF_HEADING]


def test_daggerheart_preflight_keeps_the_brief_and_start_gate():
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    binding = {"campaign_id": "Daggerheart_The_Unfinished_Journey", "status": "preparation"}
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?", (json.dumps(binding), sid))

    messages, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": "Preflight"}])
    [skill] = [source for source in inspector["sources"] if source["loaded"]
               and source["path"] == "Systems/Daggerheart/GM_SKILL.md"]
    assert skill["sections"] == ["## 运行摘编", "## 0. Campaign Start Gate（强制）"]
    assert "## 4. 正式角色卡与本地 Runtime 初始状态" in messages[0]["content"]
    assert "## 12. 叙事质量检查与 GM 快速索引" not in messages[0]["content"]
    assert "MAIN_STORY_ARC_GM_ONLY.md" not in messages[0]["content"]
    assert "### 艾妮娅现场演绎摘编" in messages[0]["content"]
    report = appmod._inspect_campaign_preflight(sid)
    assert appmod._campaign_preflight_blockers(report) == []
    assert not any(path.endswith("WORLD_EVENTS_AND_RUMORS.md") for path in report["live_source_hashes"])
    hits = appmod.execute_gm_tool("search_knowledge", {"query": "后期传闻"}, sid)["results"]
    [late_rumor] = [hit for hit in hits if hit.get("entry_id") == "campaign.later_rumors"]
    assert appmod.execute_gm_tool("read_campaign_source", {
        "path": late_rumor["read_path"], "section": late_rumor["section"],
    }, sid)["excerpt"].startswith("### 后期传闻")


@pytest.mark.parametrize("lookup_before_receipt", [False, True])
@pytest.mark.parametrize("restore_method", ["archive", "next_session", "legacy_save"])
def test_campaign_session_save_survives_archive_and_resume_preflight(monkeypatch, lookup_before_receipt, restore_method):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", False)
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    response = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                           json={"campaign_id": "Daggerheart_The_Unfinished_Journey"})
    assert response.is_success and appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]
    state = client.get(f"/api/gm/sessions/{sid}", headers=AUTH).json()["session"]
    facts = {
        "clock-route-open": {"entity_id": "scene.old_clock_tower", "text": "塔下旧路尚能通过。"},
        "clock-route-closed": {"entity_id": "scene.old_clock_tower", "text": "塔下旧路已被积水封住。",
                               "supersedes": "clock-route-open"},
        "copper-key": {"entity_id": "item.copper_key", "text": "铜齿钥匙由旧渡口看守交出。", "aliases": ["小铜钥"]},
        "watch": {"entity_id": "npc.anya_lowen", "text": "她答应在塔口守候。"},
        "market": "商铺换了门板。",
        "bell": "北门钟声改在黎明响起。",
    }
    patched = client.patch(f"/api/gm/sessions/{sid}/state", headers=AUTH,
                           json={"expected_revision": state["state_revision"], "state": {"world_facts": facts}})
    assert patched.is_success, patched.text
    source_state = appmod.ensure_gm_session(cid)
    evidence = "看守答应在下次涨潮前回来。"
    previous_message = client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                                   json={"role": "assistant", "content": evidence}).json()["message_id"]
    task = {"kind": "task", "title": "等待看守", "status": "waiting", "excerpt": evidence}
    with appmod.db_connect() as db:
        appmod.campaign_journal.commit(db, sid, "Daggerheart_The_Unfinished_Journey", [task], evidence,
                                      previous_message, source_state["state_revision"], "test-task", appmod.now_iso())
    pending = {"wait": "choice", "prompt": "要跟上看守吗？", "actions": [{"quote": "跟上看守"}]}
    appmod.append_gm_event(sid, appmod.gm_turn.EVENT, "gm", "test", {"pending": pending}, source_state["state_revision"])
    handoff = {"confirmed_progress": ["已到达旧钟塔"], "pending_actions": ["仍待调查石道"],
               "possible_directions": ["候选：归途枢纽"], "retrieval_queries": ["主线推进"]}
    sent = []
    expected_tool = {"name": "stage_session_handoff", "arguments": handoff}
    lookup_pending = False

    async def upstream(_client, _url, **kwargs):
        nonlocal lookup_pending
        body = kwargs["json"]
        sent.append({**body, "input": list(body["input"])})
        if lookup_pending:
            lookup_pending = False
            return appmod.httpx.Response(200, json={"output": [{
                "type": "function_call", "call_id": "lookup", "name": "inspect_session",
                "arguments": json.dumps({"fact_query": "旧钟塔"}, ensure_ascii=False),
            }]})
        if expected_tool:
            assert expected_tool["name"] in {item["name"] for item in body["tools"]}
            return appmod.httpx.Response(200, json={"output": [{
                "type": "function_call", "call_id": "handoff", "name": expected_tool["name"],
                "arguments": json.dumps(expected_tool["arguments"], ensure_ascii=False),
            }]})
        return appmod.httpx.Response(200, json={"output_text": "可以继续。"})

    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fake")
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)

    def turn(conversation, text):
        posted = client.post(f"/api/conversations/{conversation}/messages", headers=AUTH,
                             json={"role": "user", "content": text})
        return client.post("/v1/chat/completions",
                           headers={**AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": str(posted.json()["message_id"])},
                           json={"messages": [], "conversation_id": conversation})

    saved = turn(cid, "保存本场")
    assert saved.is_success, saved.text
    assert saved.json()["trpg_runtime"]["session_saved"] and "候选：归途枢纽" not in saved.text
    assert saved.json()["trpg_runtime"]["upstream_calls"] == len(sent) == 1
    saved_turn = saved.json()["trpg_runtime"]["turn_id"]
    with appmod.db_connect() as db:
        [saved_event] = db.execute(
            "SELECT payload_json FROM gm_events WHERE session_id=? AND event_type='campaign_session_saved'", (sid,)
        ).fetchall()
    assert json.loads(saved_event["payload_json"])["turn_id"] == saved_turn
    if restore_method == "archive":
        archive = client.get(f"/api/conversations/{cid}/archive", headers=AUTH).json()
        restored = client.post("/api/conversations/import", headers=AUTH, json=archive)
        assert restored.is_success, restored.text
        continued = restored.json()["conversation_id"]
    else:
        if restore_method == "legacy_save":
            with appmod.db_connect() as db:
                db.execute("UPDATE gm_events SET payload_json=json_remove(payload_json,'$.message_id') "
                           "WHERE session_id=? AND event_type='campaign_session_saved'", (sid,))
        [source_card] = client.get("/api/conversations?resume=true", headers=AUTH).json()["data"]
        assert source_card["resume"]["can_continue"]
        url = f"/api/conversations/{cid}/continue-campaign"
        body = {"save_id": source_card["resume"]["save_id"]}
        assert client.post(url, headers=AUTH, json={"save_id": body["save_id"] + 1}).status_code == 409
        opened = client.post(url, headers=AUTH, json=body)
        assert opened.is_success, opened.text
        continued = opened.json()["conversation_id"]
        assert client.post(url, headers=AUTH, json=body).json() == opened.json()
        new_session = appmod.ensure_gm_session(continued)
        assert json.loads(new_session["binding_json"])["session_number"] == 2
        assert new_session["state_json"] == source_state["state_json"]
        view = client.get(f"/api/conversations/{continued}", headers=AUTH).json()
        assert view["messages"] == []
        assert view["turn_tools"]["pending"]["actions"] == ["跟上看守"]
        search = client.get(f"/api/conversations/{continued}/campaign-search", headers=AUTH, params={"q": "涨潮"})
        assert len(search.json()["results"]) == 1
        assert search.json()["results"][0]["conversation_id"] == cid
        journal = client.get(f"/api/gm/workspace/{continued}", headers=AUTH).json()["journal"]
        assert len(journal) == 1 and journal[0]["title"] == task["title"] and journal[0]["excerpt"] == evidence
        cards = {item["id"]: item["resume"] for item in client.get("/api/conversations?resume=true", headers=AUTH).json()["data"]}
        assert cards[continued]["saved_at"] is None
        assert cards[cid]["next_conversation_id"] == continued
    expected_tool = {"name": "complete_gm_preflight",
                     "arguments": {"status": "READY_WITH_LIMITS", "summary": "检查旧钟塔已保存状态",
                                   "known_limits": ["下次行动确认水位。"]}}
    lookup_pending = lookup_before_receipt
    resumed = turn(continued, "初始化会话")
    assert resumed.is_success, resumed.text
    trace = resumed.json()["trpg_runtime"]
    receipt_calls = 2 if lookup_before_receipt else 1
    assert trace["upstream_calls"] == len(sent) - 1 == receipt_calls
    assert [call["name"] for call in trace["tool_calls"]] == (
        ["inspect_session", "complete_gm_preflight"] if lookup_before_receipt else ["complete_gm_preflight"])
    assert all(call["status"] == "executed" for call in trace["tool_calls"])
    assert "检查旧钟塔已保存状态" in resumed.text and "下次行动确认水位" in resumed.text
    assert "候选：归途枢纽" not in resumed.text
    assert "inspect_campaign_preflight" not in {tool["name"] for tool in sent[1]["tools"]}
    resumed_prompt = sent[1]["input"][0]["content"]
    assert "工程 Preflight 已通过" in resumed_prompt
    assert "候选：归途枢纽" in resumed_prompt and "仍待调查石道" in resumed_prompt
    assert "### 旧钟塔地形摘编" in resumed_prompt and "## Runtime Opening Card" not in resumed_prompt
    assert facts["clock-route-closed"]["text"] in resumed_prompt
    assert facts["clock-route-open"]["text"] not in resumed_prompt

    resumed_sid = appmod.ensure_gm_session(continued)["id"]
    hits = appmod.execute_gm_tool("inspect_session", {"fact_query": "旧钟塔"}, resumed_sid)["world_fact_matches"]
    assert [hit["key"] for hit in hits] == ["clock-route-closed", "clock-route-open"]
    assert hits[-1]["superseded_by"] == ["clock-route-closed"]
    previous = appmod.execute_gm_tool("inspect_session", {"fact_key": "clock-route-open"}, resumed_sid)["world_fact"]
    assert previous == hits[-1] and previous["value"] == facts["clock-route-open"]
    npc_hits = appmod.execute_gm_tool("inspect_session", {"fact_query": "亮丝带姑娘"}, resumed_sid)
    assert [item["key"] for item in npc_hits["world_fact_matches"]] == ["watch"]
    key_hits = appmod.execute_gm_tool("inspect_session", {"fact_query": "小铜钥 旧渡口"}, resumed_sid)
    assert [item["key"] for item in key_hits["world_fact_matches"]] == ["copper-key"]
    expected_tool = {}
    live = turn(continued, "我记得小铜钥是谁给我的？")
    assert live.is_success, live.text
    assert all(tool["name"] != "complete_gm_preflight" for tool in sent[-1]["tools"])
    assert "候选：归途枢纽" not in sent[-1]["input"][0]["content"]
    assert facts["copper-key"]["text"] in sent[-1]["input"][0]["content"]
    missing = turn(continued, "初始化会话")
    assert missing.status_code == 502
    assert "没有记录有效的 GM Preflight 结论" in missing.text


@pytest.mark.parametrize("protocol", ["responses", "chat_completions"])
@pytest.mark.parametrize(("refused", "needs_lookup", "invalid_first"), [
    (False, False, False), (True, False, False), (False, False, True), (True, True, False),
])
def test_structured_turn_call_count_and_replay(monkeypatch, protocol, refused, needs_lookup, invalid_first):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", True)
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", protocol)
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "test")
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    binding = {"campaign_id": "Daggerheart_The_Unfinished_Journey", "status": "active", "system_id": "daggerheart"}
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?", (json.dumps(binding), sid))

    player_text = "我把钥匙交给守卫。如果他拒绝，我才翻窗。"
    opening = "守卫推开钥匙。" if refused else "守卫收下了钥匙。"
    plan = {"intent": "action", "goal": "通过守卫", "npc_ids": [], "actions": [
        {"quote": "把钥匙交给守卫", "target": "守卫", "method": "递交"},
        {"quote": "翻窗", "when": {"action": 1, "outcome": "refused"}},
    ]}
    first = {"action": 1, "outcome": "refused" if refused else "accepted", "narration": opening,
             "ruling": "递钥匙本身无需检定", "world_change": None if refused else opening}
    second = {"action": 2, "outcome": "completed", "narration": "你翻过窗台。敏捷检定成功。",
              "ruling": "窗台狭窄，立足不稳", "world_change": "你翻过窗台。",
              "check": {"name": "敏捷", "rule": "动作检定", "result": "敏捷检定成功", "source": "gm_quick"}}
    outcome = {"actions": [first, second] if refused else [first], "scene_changed": False}
    rounds = [[(appmod.gm_turn.PLAN, {**plan, "outcome": outcome})]]
    if invalid_first:
        rounds.insert(0, [(appmod.gm_turn.PLAN, {**plan, "outcome": {"actions": [first, second]}})])
    if needs_lookup:
        rounds = [[(appmod.gm_turn.PLAN, plan), ("inspect_session", {})],
                  [(appmod.gm_turn.FINISH, outcome)]]
    requests = []

    async def upstream(_client, _url, **kwargs):
        body = kwargs["json"]
        requests.append(body)
        tools = {tool.get("function", tool)["name"] for tool in body["tools"]}
        calls = []
        for index, (name, args) in enumerate(rounds[len(requests) - 1]):
            assert name in tools
            arguments = json.dumps(args, ensure_ascii=False)
            call_id = f"decision-{len(requests)}-{index}"
            if protocol == "responses":
                calls.append({"type": "function_call", "call_id": call_id, "name": name, "arguments": arguments})
            else:
                calls.append({"type": "function", "id": call_id, "function": {"name": name, "arguments": arguments}})
        output = {"output": calls} if protocol == "responses" else {"choices": [{"message": {"tool_calls": calls}}]}
        return appmod.httpx.Response(200, json=output)

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                json={"role": "user", "content": player_text}).raise_for_status()
    headers = {**AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": "conditional-action"}

    def send():
        return client.post("/v1/chat/completions", headers=headers, json={"conversation_id": cid, "messages": []})

    response = send()
    assert response.is_success, response.text
    result = response.json()
    answer = result["choices"][0]["message"]["content"]
    assert opening in answer and ("翻过窗台" in answer) == refused
    assert result["trpg_runtime"]["gm_turn_status"] == "resolved"
    expected_calls = 1 + int(needs_lookup or invalid_first)
    assert result["trpg_runtime"]["upstream_calls"] == len(requests) == expected_calls
    if invalid_first:
        assert result["trpg_runtime"]["tool_calls"][0]["status"] == "rejected"
    if needs_lookup:
        assert result["trpg_runtime"]["tool_calls"][1]["status"] == "executed"
    assert send().json() == result
    assert len(requests) == expected_calls

    workspace = client.get(f"/api/gm/workspace/{cid}", headers=AUTH).json()
    assert len(workspace["rolls"]) == int(refused)
    if refused:
        assert workspace["rolls"][0]["card"]["result"] == "敏捷检定成功"
    with appmod.db_connect() as conn:
        receipts = conn.execute("SELECT payload_json FROM gm_events WHERE session_id=? AND event_type=?",
                                (sid, appmod.gm_turn.EVENT)).fetchall()
        assert len(receipts) == 1
        receipt = json.loads(receipts[0]["payload_json"])
        assert len(receipt["outcome"]["actions"]) == 1 + int(refused)
        state = json.loads(conn.execute("SELECT state_json FROM gm_sessions WHERE id=?", (sid,)).fetchone()[0])
        [event] = state["campaign_world"]["events"].values()
        assert event["description"] == ("你翻过窗台。" if refused else opening)


@pytest.mark.parametrize(("action", "focus", "performed"), [
    ("我和艾妮娅闲聊，随口问她喜欢什么茶", None, "艾妮娅凑过来闻了闻。「这个香，给我留一杯？」"),
    ("我随口问艾妮娅，能不能从头讲她和塔莎是怎么认识的", "portrayal", "艾妮娅拿样品盒当桌子，坐下来讲起她与塔莎的相识。"),
    ("横梁又滑下来，我请艾妮娅用她会的办法助我挡住", "tactical", "艾妮娅站稳双脚，伸手去抵横梁。"),
])
def test_structured_turn_delegates_only_substantial_l3_work(monkeypatch, action, focus, performed):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", True)
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "test")
    monkeypatch.setattr(appmod, "GM_L3_NPC_ENABLED", True)
    configure_test_l3_provider(monkeypatch)
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                json={"campaign_id": "Daggerheart_The_Unfinished_Journey"}).raise_for_status()
    assert appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]

    actor = "npc.anya_lowen"
    plan = {"intent": "action", "goal": action, "npc_ids": [actor] if focus else [], "actions": [{"quote": action}]}
    handoff = {"actors": [{"actor_id": actor, "focus": focus, "decision": action,
                           "observation": "同伴向她开口。"}]}
    finish = {"actions": [{"action": 1, "outcome": "accepted", "narration": performed, "ruling": "当场回应"}], "scene_changed": False}
    requests = []
    workers = []

    async def run_actor(_client, session_id, _binding, _scene, actors, **kwargs):
        assert session_id == sid
        assert len(actors) == 1 and actors[0]["actor_id"] == actor and actors[0]["focus"] == focus
        workers.append(actor)
        return ({"performances": [{"actor_id": actor, "performance": performed}]},
                {"elapsed_ms": 0, "workers": [{"actor_id": actor, "status": "ok"}]})

    async def upstream(_client, _url, **kwargs):
        body = kwargs["json"]
        requests.append(body)
        tools = {tool["name"] for tool in body["tools"]}
        if focus is None:
            assert appmod.l3_npc.TOOL_NAME not in tools
            assert len(requests) == 1
            calls = [(appmod.gm_turn.PLAN, {**plan, "outcome": finish})]
        elif len(requests) == 1:
            assert appmod.gm_turn.FINISH not in tools
            # Provider order is arbitrary. The plan must be validated before the worker is dispatched.
            calls = [(appmod.l3_npc.TOOL_NAME, handoff), (appmod.gm_turn.PLAN, plan)]
        else:
            assert workers == [actor]
            assert any(performed in item.get("output", "") for item in body["input"])
            calls = [(appmod.gm_turn.FINISH, finish)]
        assert all(name in tools for name, _ in calls), tools
        output = [{"type": "function_call", "call_id": f"decision-{len(requests)}-{index}",
                   "name": name, "arguments": json.dumps(args)} for index, (name, args) in enumerate(calls)]
        return appmod.httpx.Response(200, json={"output": output})

    monkeypatch.setattr(appmod, "_run_l3_batch", run_actor)
    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                json={"role": "user", "content": action}).raise_for_status()
    response = client.post("/v1/chat/completions",
                           headers={**AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": "npc-batch"},
                           json={"conversation_id": cid, "messages": []})
    assert response.is_success, response.text
    result = response.json()
    assert result["choices"][0]["message"]["content"] == performed
    assert result["trpg_runtime"]["upstream_calls"] == len(requests) == (2 if focus else 1)
    assert workers == ([actor] if focus else [])


def test_npc_open_commitment_is_recalled_across_scenes_until_fulfilled():
    sid = appmod.ensure_gm_session(make_conversation())["id"]
    with appmod.db_connect() as conn:
        actor = "npc.anya_lowen"
        excerpt = "艾妮娅答应钟响前回来接搬运工。"
        promise = appmod.gm_turn.NPCMemory(
            actor_ids=[actor], kind="commitment", excerpt=excerpt,
            commitment=appmod.gm_turn.NPCCommitment(recipient="搬运工", trigger="钟响前"),
        )
        first = appmod.npc_memory.from_narration([promise], excerpt, {actor}, "street")
        appmod.npc_memory.commit(conn, sid, first, 1, 1, 0, appmod.now_iso())
        for i in range(3):
            appmod.npc_memory.commit(conn, sid, {actor: {"location": "tower", "memories": [{
                "kind": "observation", "excerpt": f"艾妮娅绕过石阶上的第 {i + 1} 处裂痕。",
            }]}}, i + 2, i + 2, 0, appmod.now_iso())
        query = "你答应接的人呢？"
        items = appmod.npc_memory.recall(conn, sid, actor, query, "tower", max_chars=300)
        assert items[0]["excerpt"] == excerpt
        detail = items[0]["commitment"]
        assert detail["recipient"] == "搬运工" and detail["trigger"] == "钟响前"
        assert appmod.npc_memory.recall(conn, sid, "npc.lisette_veylan", query, "tower") == []
        fulfilled = "钟还没响，艾妮娅把搬运工接回了塔里。"
        update = appmod.gm_turn.NPCMemory(
            actor_ids=[actor], kind="commitment", excerpt=fulfilled,
            commitment=appmod.gm_turn.NPCCommitment(id=detail["id"], status="fulfilled"),
        )
        opened = {actor: appmod.npc_memory.open_for_actor(conn, sid, actor)}
        last = appmod.npc_memory.from_narration([update], fulfilled, {actor}, "tower", open_commitments=opened)
        appmod.npc_memory.commit(conn, sid, last, 5, 5, 0, appmod.now_iso())
        assert detail["id"] not in appmod.npc_memory.open_for_actor(conn, sid, actor)
        assert excerpt not in [item["excerpt"] for item in appmod.npc_memory.recall(conn, sid, actor, query, "tower")]


def test_npc_experiences_recall_only_for_witness_and_survive_save(monkeypatch):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", True)
    monkeypatch.setattr(appmod, "GM_L3_NPC_ENABLED", True)
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "test")
    configure_test_l3_provider(monkeypatch)
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                json={"campaign_id": "Daggerheart_The_Unfinished_Journey"}).raise_for_status()
    assert appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]
    anya, lisette = "npc.anya_lowen", "npc.lisette_veylan"
    whisper = "你贴着艾妮娅的耳朵说：「只有你知道，门闩下藏着铜钥匙。」莉赛特站在听不见的远处。"
    evidence = "门闩下藏着铜钥匙。"
    recalls = [{"kind": "observation", "excerpt": evidence}]
    calls = []
    workers = {}

    async def upstream(_client, url, **kwargs):
        body = kwargs["json"]
        if url.startswith("https://npc-relay.invalid/"):
            context = json.loads(body["input"][1]["content"])
            workers[context["actor_id"]] = context.get("recalled_experiences", [])
            return appmod.httpx.Response(200, json={"output_text": '{"performance":"她把灯举高。"}'},
                                         request=appmod.httpx.Request("POST", url))
        calls.append(body)
        if len(calls) == 1:
            replies = [(appmod.gm_turn.PLAN, {
                "intent": "action", "goal": "低声告知艾妮娅", "npc_ids": [], "actions": [{"quote": whisper}],
                "outcome": {"scene_changed": False, "actions": [
                    {"action": 1, "outcome": "completed", "narration": whisper, "ruling": "距离足够"},
                ], "npc_memories": [
                    {"actor_ids": [anya, "npc.offstage"], "kind": "observation", "excerpt": evidence},
                    {"actor_ids": [lisette], "kind": "observation", "excerpt": "莉赛特拿到了那枚铜钥匙。"},
                ]},
            })]
        elif len(calls) == 2:
            replies = [(appmod.gm_turn.PLAN, {
                "intent": "continue_scene", "goal": "看两人各自如何决定", "npc_ids": [anya, lisette], "actions": [],
            }), (appmod.l3_npc.TOOL_NAME, {"actors": [
                {"actor_id": actor, "focus": "choice", "decision": "是否寻找门闩", "observation": "门口看得到门闩"}
                for actor in (anya, lisette)
            ]})]
        else:
            replies = [(appmod.gm_turn.FINISH, {
                "scene_changed": False, "actions": [], "narration": "两人先把灯举高。",
            })]
        return appmod.httpx.Response(200, json={"output": [
            {"type": "function_call", "call_id": f"mem-{len(calls)}-{index}", "name": name,
             "arguments": json.dumps(args)} for index, (name, args) in enumerate(replies)
        ]})

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    for key, content in (("whisper", whisper), ("recall", "让她们各自决定要不要去看看那道门闩。")):
        client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                    json={"role": "user", "content": content}).raise_for_status()
        response = client.post("/v1/chat/completions", headers={
            **AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": key,
        }, json={"conversation_id": cid, "messages": []})
        assert response.is_success, response.text
    assert workers == {anya: recalls, lisette: []}
    continued_session = appmod.ensure_gm_session(make_conversation())["id"]
    with appmod.db_connect() as conn:
        row, = appmod.npc_memory.read(conn, sid)
        memory = json.loads(row["payload_json"])
        stop = conn.execute("SELECT MAX(id)+1 FROM gm_events").fetchone()[0]
        appmod.npc_memory.carry_forward(conn, sid, continued_session, stop, 0)
        assert appmod.npc_memory.recall(conn, continued_session, anya, evidence) == recalls
        conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) "
                     "VALUES(?, 'campaign_state_rolled_back','local_api','user_approved',?,0,?)",
                     (sid, json.dumps({"invalidated_decisions_from": memory["decision_id"]}), appmod.now_iso()))
        assert appmod.npc_memory.recall(conn, sid, anya, evidence) == []


def test_prechecked_npc_dependency_does_not_call_either_worker(monkeypatch):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", True)
    monkeypatch.setattr(appmod, "GM_L3_NPC_ENABLED", True)
    monkeypatch.setattr(appmod, "GM_L3_LEAN_FIRST_REQUEST", True)
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "test")
    configure_test_l3_provider(monkeypatch)
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                json={"campaign_id": "Daggerheart_The_Unfinished_Journey"}).raise_for_status()
    assert appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET state_json=json_set(state_json, "
                     "'$.quick_resource_state.characters.anya_lowen.l3_deft_used', json('true'), "
                     "'$.quick_resource_state.damage_targets.shell_beast', json(?)) WHERE id=?",
                     (json.dumps({"kind": "adversary", "hp_marked": 0, "hp_max": 6}), sid))

    actor_ids = ["npc.anya_lowen", "npc.lisette_veylan"]
    action = "我留在原地不出手。艾妮娅用灵巧机动护人，等她到位才让莉赛特对石壳兽 shell_beast 用睡眠术。"
    calls = []

    async def upstream(_client, url, **kwargs):
        assert url.startswith("https://relay.invalid/")
        body = kwargs["json"]
        calls.append(body)
        if len(calls) == 1:
            tools = {item["name"] for item in body["tools"]}
            assert {appmod.gm_turn.PLAN, appmod.l3_npc.TOOL_NAME} <= tools
            plan_tool = next(item for item in body["tools"] if item["name"] == appmod.gm_turn.PLAN)
            assert "outcome" not in plan_tool["parameters"]["properties"]
            assert "本次请求只调度" in body["input"][0]["content"]
            replies = [(appmod.gm_turn.PLAN, {
                "intent": "continue_scene", "goal": "看两人是否能够接应", "npc_ids": actor_ids, "actions": [],
            }), (appmod.l3_npc.TOOL_NAME, {"actors": [
                {"actor_id": actor_ids[0], "focus": "tactical", "decision": "冲到伤员面前", "observation": "有干路",
                 "combat": {"action": "deft_maneuvers", "target": "石阶", "reach": "far"}},
                {"actor_id": actor_ids[1], "focus": "tactical", "decision": "到位后施法", "observation": "怪物在邻近",
                 "combat": {"action": "slumber", "target": "石壳兽", "reach": "adjacent", "difficulty": 12,
                            "after": actor_ids[0], "when": "success"}},
            ]})]
        else:
            assert len(calls) == 2
            assert "本次请求只调度" not in body["input"][0]["content"]
            replies = [(appmod.gm_turn.FINISH, {"actions": [], "scene_changed": False, "npc_combat_steps": 0,
                        "narration": "艾妮娅收住脚步。", "pause": {"reason": "choice", "prompt": "你接下来怎么做？"}})]
        return appmod.httpx.Response(200, json={"output": [
            {"type": "function_call", "call_id": f"call-{len(calls)}-{index}", "name": name,
             "arguments": json.dumps(args)} for index, (name, args) in enumerate(replies)
        ]})

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                json={"role": "user", "content": action}).raise_for_status()
    response = client.post("/v1/chat/completions",
                           headers={**AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": "prechecked-batch"},
                           json={"conversation_id": cid, "messages": []})
    assert response.is_success, response.text
    trace = response.json()["trpg_runtime"]
    assert len(calls) == trace["upstream_calls"] == 2
    assert [(worker["status"], worker["model_called"]) for worker in trace["l3_npc_batch"]["workers"]] == [
        ("combat_precheck", False), ("combat_precheck", False),
    ]


def test_campaign_npc_rest_and_wake_commit_and_roll_back_with_world_changes(monkeypatch):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", True)
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "test")
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    url = f"/api/gm/sessions/{sid}"
    client.post(url + "/campaign-bind", headers=AUTH,
                json={"campaign_id": "Daggerheart_The_Unfinished_Journey"}).raise_for_status()
    assert appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]
    with appmod.db_connect() as conn:
        row = conn.execute("SELECT state_json FROM gm_sessions WHERE id=?", (sid,)).fetchone()
        before = json.loads(row["state_json"])
        resources = before["quick_resource_state"]
        resources["gm"]["fear"] = 1
        resources["characters"]["anya_lowen"]["l3_deft_used"] = True
        location = appmod.scene_continuity.location(before["campaign_play"])
        appmod.l3_combat.set_sleep(resources, location, "shell", "石壳兽")
        conn.execute("UPDATE gm_sessions SET state_json=? WHERE id=?", (json.dumps(before), sid))

    action = "我在台阶旁完成短休。"
    rest = "艾妮娅也歇够了这一小时。"
    wake = "石壳兽在它的轮次睁开眼。"
    world = "搬运工扶着栏杆回到了广场。"

    async def upstream(_client, _url, **kwargs):
        body = kwargs["json"]
        tool = next(item for item in body["tools"] if item["name"] == appmod.gm_turn.PLAN)
        assert "npc_combat_followup" in tool["parameters"]["$defs"]["Finish"]["properties"]
        request = {
            "intent": "action", "goal": action, "npc_ids": [], "actions": [{"quote": action}],
            "outcome": {"scene_changed": False, "actions": [{
                "action": 1, "outcome": "completed", "narration": rest + wake + world,
                "ruling": "休息结束，怪物花费恐惧醒来。", "world_change": world,
            }], "npc_combat_followup": {
                "recovered": ["anya_lowen"], "rest_benefits": "short", "rest_evidence": rest,
                "wake": [{"target_id": "shell", "cause": "fear", "evidence": wake}],
            }},
        }
        return appmod.httpx.Response(200, json={"output": [
            {"type": "function_call", "call_id": "decision", "name": appmod.gm_turn.PLAN,
             "arguments": json.dumps(request)},
        ]})

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                json={"role": "user", "content": action}).raise_for_status()
    response = client.post("/v1/chat/completions",
                           headers={**AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": "npc-recovery"},
                           json={"conversation_id": cid, "messages": []})
    assert response.is_success, response.text
    with appmod.db_connect() as conn:
        row = conn.execute("SELECT state_json FROM gm_sessions WHERE id=?", (sid,)).fetchone()
    after = json.loads(row["state_json"])["quick_resource_state"]
    assert after["gm"]["fear"] == 0
    assert "l3_deft_used" not in after["characters"]["anya_lowen"]
    assert appmod.l3_combat.sleeping_targets(after, location) == {}
    path = url + "/state/rollback"
    preview = client.get(path, headers=AUTH).json()
    assert preview["combat"] and preview["world"]
    rollback = client.post(path, headers=AUTH, json={
        "expected_revision": preview["expected_revision"], "event_id": preview["event_id"], "reason": "更正休息",
    })
    assert rollback.is_success, rollback.text
    restored = rollback.json()["state"]
    assert restored["quick_resource_state"] == resources
    assert restored.get("campaign_world") == before.get("campaign_world")


def test_structured_continuity_joins_scene_search_and_rollback(monkeypatch):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", True)
    monkeypatch.setattr(appmod, "GM_L3_NPC_ENABLED", False)
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "test")
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    base = f"/api/gm/sessions/{sid}"
    client.post(base + "/campaign-bind", headers=AUTH,
                json={"campaign_id": "Daggerheart_The_Unfinished_Journey"}).raise_for_status()
    assert appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]
    old = "scene.old_clock_tower"
    landing = "scene.clock_tower_landing"
    anya = "npc.anya_lowen"
    lisette = "npc.lisette_veylan"
    arrival = "你独自沿石阶走上入口平台。"
    first = {"action": 1, "outcome": "completed", "narration": arrival,
             "ruling": "沿已经确认的通路移动", "world_change": arrival}
    decision = {"actions": [first], "scene_changed": True, "wait": "choice", "prompt": "你要先问哪一位？"}
    movement = {"scene_id": landing, "cast_ids": [],
                "movement": {"party": {"from_location": old, "excerpt": arrival}}}
    replies = [
        (appmod.gm_turn.PLAN, {"intent": "action", "goal": "前往平台问路", "npc_ids": [],
                             "actions": [{"quote": "独自走上入口平台"}, {"quote": "找人问路"}]}),
        (appmod.gm_turn.FINISH, decision),
        ("stage_campaign_scene", movement),
        (appmod.gm_turn.FINISH, {**decision, "prompt": "你想先向谁打听？"}),
    ]
    requests = []

    async def upstream(_client, _url, **kwargs):
        body = kwargs["json"]
        requests.append(body)
        name, arguments = replies.pop(0)
        assert name in {tool["name"] for tool in body["tools"]}
        return appmod.httpx.Response(200, json={"output": [{
            "type": "function_call", "call_id": f"scene-{len(requests)}",
            "name": name, "arguments": json.dumps(arguments, ensure_ascii=False),
        }]})

    def play(text, key):
        client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                    json={"role": "user", "content": text}).raise_for_status()
        return client.post("/v1/chat/completions", json={"messages": [], "conversation_id": cid},
                           headers={**AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": key})

    def npc_location():
        result = appmod.execute_gm_tool("search_knowledge", {"query": "亮丝带姑娘"}, sid)
        return result["current_npc"]

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    moved = play("我独自走上入口平台，再找人问路。", "move")
    assert moved.is_success, moved.text
    assert moved.json()["trpg_runtime"]["tool_calls"][1]["status"] == "rejected"
    away = npc_location()
    assert away == {"entry_id": anya, "in_scene": False, "last_confirmed_location": old,
                    "state_revision": away["state_revision"]}
    with appmod.db_connect() as conn:
        assert appmod._latest_gm_decision(conn, sid) is not None
    rolled = client.post(base + "/state/rollback", headers=AUTH,
                         json={"expected_revision": away["state_revision"], "reason": "留在钟塔入口"})
    assert rolled.is_success, rolled.text
    assert npc_location() == {**away, "in_scene": True, "state_revision": rolled.json()["state_revision"]}
    with appmod.db_connect() as conn:
        assert appmod._latest_gm_decision(conn, sid) is None

    departure = "艾妮娅沿石阶走上入口平台，抵达后朝你挥手。"
    replies.extend([
        (appmod.gm_turn.PLAN, {"intent": "continue_scene", "goal": "原地等待", "npc_ids": [], "actions": []}),
        ("stage_campaign_scene", {"scene_id": old, "cast_ids": [lisette],
                                  "movement": {anya: {"from_location": old, "destination_id": landing,
                                                      "excerpt": departure}}}),
        (appmod.gm_turn.FINISH, {"actions": [], "scene_changed": True, "narration": departure}),
    ])
    stayed = play("我留在原地等候。", "wait")
    assert stayed.is_success, stayed.text
    assert stayed.json()["trpg_runtime"]["campaign_scene_changed"]
    assert not npc_location()["in_scene"]
    assert npc_location()["last_confirmed_location"] == landing
    assert all("你要先问哪一位" not in item.get("content", "")
               for item in requests[4]["input"] if item.get("role") == "system")


def test_structured_turn_resume_keeps_only_unsettled_actions():
    turn = appmod.gm_turn
    plan = turn.Plan.model_validate({"intent": "action", "goal": "通过守卫", "npc_ids": [], "actions": [
        {"quote": "交钥匙"}, {"quote": "翻窗", "when": {"action": 1, "outcome": "refused"}},
    ]})
    plan.check("交钥匙，如果守卫拒绝就翻窗", None, [])
    finish = turn.Finish.model_validate({"actions": [{"action": 1, "outcome": "refused",
        "narration": "守卫拒绝钥匙。", "ruling": "守卫有明确命令"}],
        "wait": "roll", "prompt": "请提供敏捷检定的骰面。",
        "roll_request": {"action": 2, "name": "敏捷", "rule": "动作检定", "reason": "窗台立足不稳"}})
    _, pending = finish.resolve(plan)
    assert [(item["quote"], item["when"]) for item in pending["actions"]] == [("翻窗", None)]
    resumed = turn.Plan.model_validate({"intent": "action", "goal": "翻窗", "npc_ids": [],
                                       "resume": True, "actions": pending["actions"]})
    resumed.check("我掷出 8 和 5", pending, [])
    assert [item.quote for item in resumed.actions] == ["翻窗"]


def test_pending_actions_accept_explicit_withdrawal_and_a_new_conditional_step():
    turn = appmod.gm_turn
    pending = {"wait": "roll", "prompt": "请提供观察检定的骰面。", "actions": [
        turn.Action(quote="查看门缝").model_dump(),
        turn.Action(quote="推门", when=turn.Condition(action=1, outcome="completed")).model_dump(),
    ], "roll_request": {"action": 1, "name": "观察", "rule": "调查检定", "reason": "门缝很窄"}}

    pause = turn.Plan(intent="pause", goal="先别推门", npc_ids=[], actions=[], drop_pending_from=2)
    pause.check("先别推门，停一下", pending, [])
    _, trimmed = turn.Finish(actions=[], narration="先停下，保留查看门缝的行动。").resolve(pause, pending)
    assert trimmed == {**pending, "actions": pending["actions"][:1]}
    assert len(pending["actions"]) == 2

    question = turn.Plan(intent="question", goal="场景外提问", npc_ids=[], actions=[], wait="clarification")
    question.check("那边能出去吗？", trimmed, [])
    _, preserved = turn.Finish(actions=[], wait="clarification", prompt="你指的是哪一边？").resolve(question, trimmed)
    assert preserved == trimmed

    revised = turn.Plan(
        intent="action", goal="先观察再问店员", npc_ids=[], resume=True, drop_pending_from=2,
        actions=[turn.Action.model_validate(pending["actions"][0]),
                 turn.Action(quote="问店员", when=turn.Condition(action=1, outcome="completed"))],
    )
    revised.check("别推门了，如果看清就问店员", pending, [])
    with pytest.raises(ValueError, match="本轮玩家原话"):
        revised.check("别推门了", pending, [])
    with pytest.raises(ValueError, match="存在的待续步骤"):
        revised.check("别推门了，如果看清就问店员", trimmed, [])
    with pytest.raises(ValueError, match="保留行动"):
        revised.model_copy(update={"actions": revised.actions[1:]}).check("问店员", pending, [])

    finish = turn.Finish(actions=[
        turn.ResolvedAction(action=1, outcome="completed", narration="观察成功。", ruling="采用玩家骰面",
                            check=turn.Check(name="观察", rule="调查检定", result="观察成功", source="player")),
        turn.ResolvedAction(action=2, outcome="accepted", narration="店员同意带路。", ruling="店员愿意帮忙",
                            world_change="店员同意带路。"),
    ])
    answer, remaining = finish.resolve(revised, pending)
    assert answer == "观察成功。\n\n店员同意带路。"
    assert remaining is None

    cancelled = turn.Plan(intent="pause", goal="取消待续行动", npc_ids=[], actions=[], abandon_pending=True)
    cancelled.check("刚才还没做的先都取消", pending, [])
    _, remaining = turn.Finish(actions=[], narration="好，先停在这里。").resolve(cancelled, pending)
    assert remaining is None


def test_retrieval_assist_keeps_local_prep_and_saves_manual_aliases(monkeypatch, tmp_path):
    import asyncio

    assist = appmod.retrieval_assist
    cache = assist.Cache()
    monkeypatch.setattr(appmod, "_RETRIEVAL_ASSIST", cache)
    monkeypatch.setattr(appmod, "GM_RETRIEVAL_ASSIST", True)
    campaign = tmp_path / "Campaigns" / "prefetch-test"
    campaign.mkdir(parents=True)
    source_path = campaign / "guide.md"
    source_path.write_text("## 索道\n先拉两下铃绳。", encoding="utf-8")
    secret_path = campaign / "GM_ONLY.md"
    secret_path.write_text("## 隐藏机关\n只供主持备团。", encoding="utf-8")
    (campaign / "PREFLIGHT_RUNTIME_MANIFEST.json").write_text(json.dumps({
        "campaign_id": campaign.name,
        "lookup_sections": [
            {"id": "ropeway", "name": "索道", "path": source_path.name, "section": "## 索道"},
            {"id": "secret", "name": "隐藏机关", "path": secret_path.name, "section": "## 隐藏机关"},
        ],
    }, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(appmod, "_campaign_root", lambda: campaign.parent)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", tmp_path)
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    binding = {"campaign_id": campaign.name, "status": "active"}
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?", (json.dumps(binding), sid))
    snapshot = appmod._retrieval_snapshot(sid)

    model_calls = []

    async def choose(candidates, **kwargs):
        model_calls.append([item.heading for item in candidates])
        assert model_calls[-1] == ["## 索道"]
        return {0: ("坐吊篮",)}

    monkeypatch.setattr(appmod.workspace_views, "recap_configured", lambda: True)
    monkeypatch.setattr(assist, "generate_aliases", choose)

    async def use_cache():
        args = (sid, "你看到一座索道。", False, appmod._retrieval_snapshot,
                appmod._retrieval_catalog, appmod._prepare_retrieval_sources)
        cache.offer(*args)
        assert cache.hits(sid, snapshot, "索道") == []
        await asyncio.wait_for(cache.tasks[sid], 3)
        assert "先拉两下铃绳" in cache.hits(sid, snapshot, "查看索道")[0].excerpt
        assert cache.hits(sid, snapshot, "坐吊篮") == []

    asyncio.run(use_cache())
    assert model_calls == []
    batch_path = f"/api/gm/workspace/{cid}/retrieval-aliases"
    result = client.post(batch_path, headers=AUTH, json={"topic": "索道"})
    assert result.status_code == 200, result.text
    assert result.json() == {"processed": 1, "aliases": 1, "remaining": 0}
    assert client.post(batch_path, headers=AUTH, json={}).json()["processed"] == 0
    assert model_calls == [["## 索道"]]

    # A different session and an empty process cache still find the saved index.
    monkeypatch.setattr(appmod, "_RETRIEVAL_ASSIST", assist.Cache())
    new_session = appmod.ensure_gm_session(make_conversation())["id"]
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?", (json.dumps(binding), new_session))
    [item] = appmod._retrieval_hits(new_session, "我想坐吊篮过去")
    assert item.metadata["read_path"] == "guide.md"
    alias_results = appmod._search_knowledge("坐吊篮", session_id=new_session)["results"]
    assert alias_results[0]["match"] == "assistant_alias"
    assert "先拉两下铃绳" in alias_results[0]["excerpt"]

    source_path.write_text("## 索道\n已封闭。", encoding="utf-8")
    assert appmod._retrieval_hits(new_session, "坐吊篮") == []
    assert client.post(batch_path, headers=AUTH, json={}).json()["processed"] == 1
    assert "已封闭" in appmod._retrieval_hits(new_session, "坐吊篮")[0].excerpt


def test_campaign_prep_rejects_broken_lookup_and_bound_rule_version(monkeypatch, tmp_path):
    import shutil

    campaign_id = "Daggerheart_The_Unfinished_Journey"
    source = appmod._campaign_root() / campaign_id
    root = tmp_path / "Campaigns"
    shutil.copytree(source, root / campaign_id)
    monkeypatch.setattr(appmod, "_campaign_root", lambda: root)
    sid = appmod.ensure_gm_session(make_conversation())["id"]
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH, json={"campaign_id": campaign_id})
    assert bound.is_success, bound.text
    good = appmod._inspect_campaign_preflight(sid)
    assert not appmod._campaign_preflight_blockers(good)
    assert any(path.endswith("01_GM_PREP.md") for path in good["lookup_source_hashes"])
    manifest_path = root / campaign_id / "PREFLIGHT_RUNTIME_MANIFEST.json"
    manifest = json.loads(manifest_path.read_bytes())
    module = next(entry for entry in manifest["lookup_sections"] if entry["id"] == "module.thornwood_messenger")
    module["section"] = "## Missing prep heading"
    manifest["rule_sections"][0]["ruleset_version"] = "wrong edition"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    blockers = appmod._campaign_preflight_blockers(appmod._inspect_campaign_preflight(sid))
    assert any("module.thornwood_messenger" in item and "Missing prep heading" in item for item in blockers)
    assert any("rule.daggerheart_range_and_sight" in item and "版本" in item for item in blockers)


@pytest.mark.parametrize("resolve", [True, False])
def test_critical_scene_sources_require_complete_reads_before_ruling(monkeypatch, resolve):
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH,
                        json={"campaign_id": "Daggerheart_The_Unfinished_Journey"})
    assert bound.is_success and appmod._initialize_campaign_quick_state(sid, start_authorized=True)["initialized"]
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", False)
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "test")
    player = "我从广场下到入口平台，再看看从平台边缘够不够得着短桥。"
    movement = "你沿旧石阶到了入口平台。"
    plan = {"intent": "action", "goal": "确认可达范围", "npc_ids": [], "actions": [{"quote": player}]}
    outcome = {"scene_changed": False, "actions": [{"action": 1, "outcome": "completed",
               "narration": movement, "ruling": "沿旧石阶抵达"}]}
    sent = []

    def read(item, **options):
        return item["tool"], {key: item[key] for key in ("path", "section", "expected_revision")} | options

    async def upstream(_client, _url, **kwargs):
        body = kwargs["json"]
        sent.append(body)
        results = [json.loads(item["output"]) for item in body["input"] if item.get("type") == "function_call_output"]
        if len(sent) == 1:
            assert "rule.daggerheart_range_and_sight" in body["input"][0]["content"]
            calls = [(appmod.gm_turn.PLAN, {**plan, "outcome": outcome})]
        elif not resolve:
            calls = [(appmod.gm_turn.FINISH, outcome)]
        elif len(sent) == 2:
            missing = {row["id"]: row for row in results[-1]["missing_sources"]}
            assert set(missing) == {"location.clock_tower_layout", "scene.clock_tower_landing",
                                    "rule.daggerheart_range_and_sight"}
            calls = [read(missing["location.clock_tower_layout"], max_chars=80), read(missing["scene.clock_tower_landing"])]
        elif len(sent) == 3:
            assert results[-2]["truncated"] and not results[-1]["truncated"]
            calls = [(appmod.gm_turn.FINISH, outcome)]
        elif len(sent) == 4:
            missing = {row["id"]: row for row in results[-1]["missing_sources"]}
            assert set(missing) == {"location.clock_tower_layout", "rule.daggerheart_range_and_sight"}
            calls = [read(item) for item in missing.values()]
        elif len(sent) == 5:
            assert "视线" in results[-1]["excerpt"]
            calls = [("stage_campaign_scene", {"scene_id": "scene.clock_tower_landing", "cast_ids": [],
                      "movement": {"party": {"from_location": "scene.old_clock_tower", "excerpt": movement}}})]
        else:
            assert results[-1]["staged"]
            calls = [(appmod.gm_turn.FINISH, {**outcome, "scene_changed": True})]
        available = {tool["name"] for tool in body["tools"]}
        assert all(name in available for name, _ in calls)
        return appmod.httpx.Response(200, json={"output": [
            {"type": "function_call", "call_id": f"source-{len(sent)}-{index}", "name": name,
             "arguments": json.dumps(args, ensure_ascii=False)}
            for index, (name, args) in enumerate(calls)
        ]})

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                json={"role": "user", "content": player}).raise_for_status()
    response = client.post("/v1/chat/completions", headers={**AUTH, "X-TRPG-GM-Mode": "true"},
                           json={"messages": [], "conversation_id": cid})
    assert response.is_success, response.text
    result = response.json()
    trace = result["trpg_runtime"]
    expected_scene = "scene.clock_tower_landing" if resolve else "scene.old_clock_tower"
    assert appmod._session_snapshot(sid)["state"]["campaign_play"]["scene_id"] == expected_scene
    assert trace["gm_turn_status"] == ("resolved" if resolve else "rule_review")
    assert (movement in result["choices"][0]["message"]["content"]) == resolve
    assert trace["campaign_source_coverage"]["rule.daggerheart_range_and_sight"]["sections"][0]["status"] == (
        "read" if resolve else "unread"
    )


def test_background_dispatch_commits_with_single_model_call_and_reads_later(monkeypatch):
    import asyncio

    work = appmod.background_work
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", True)
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fake")
    monkeypatch.setattr(appmod.workspace_views, "recap_configured", lambda: True)
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?", (json.dumps({
            "campaign_id": "Daggerheart_The_Unfinished_Journey", "system_id": "daggerheart", "status": "active",
        }), session["id"]))

    packets = []
    scenario = "ordinary"
    job_id = None
    job_topic = "替同伴承伤"
    outcome = {"intent": "question", "goal": "回答当前可见内容", "actions": [], "npc_ids": [],
               "outcome": {"actions": [], "scene_changed": False, "narration": "此刻石门还开着。"}}

    async def gm_provider(_client, _url, **kwargs):
        tools = {tool["name"] for tool in kwargs["json"]["tools"]}
        packets.append(kwargs["json"])
        tool_results = [json.loads(item["output"]) for item in kwargs["json"]["input"]
                        if item.get("type") == "function_call_output"]
        calls = [(appmod.gm_turn.PLAN, outcome)]
        if scenario == "wrap":
            assert work.DISPATCH in tools and work.READ not in tools
            calls.insert(0, (work.DISPATCH, {"kind": "retrieval_aliases", "topic": job_topic}))
        elif scenario == "read":
            assert work.READ in tools and work.DISPATCH not in tools
            if not tool_results:
                calls = [(work.READ, {})]
            else:
                assert tool_results[-1]["jobs"][0]["job_id"] == job_id
                assert tool_results[-1]["jobs"][0]["result"]["aliases"] == 3
        else:
            assert work.DISPATCH not in tools and work.READ not in tools
        return appmod.httpx.Response(200, json={"output": [
            {"type": "function_call", "call_id": f"work-{index}", "name": name, "arguments": json.dumps(args)}
            for index, (name, args) in enumerate(calls)
        ]})

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", gm_provider)
    headers = {**AUTH, "X-TRPG-GM-Mode": "true"}

    def play(text=None, key="background-dispatch"):
        if text:
            client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                        json={"role": "user", "content": text}).raise_for_status()
        response = client.post("/v1/chat/completions", headers={**headers, "X-Client-Turn-Key": key},
                               json={"conversation_id": cid, "messages": []})
        assert response.is_success, response.text
        return response.json()

    normal = play("门还开着吗？", "normal")
    assert normal["trpg_runtime"]["upstream_calls"] == 1
    assert "background_job_id" not in normal["trpg_runtime"]
    scenario = "wrap"
    response = play("这段就到这里。")
    assert response["choices"][0]["message"]["content"] == "此刻石门还开着。"
    job_id = response["trpg_runtime"]["background_job_id"]
    assert response["trpg_runtime"]["upstream_calls"] == 1
    assert play() == response
    assert len(packets) == 2

    called = []

    async def run_aliases(sid, topic, *, require_active):
        assert sid == session["id"] and topic == job_topic and require_active
        called.append(topic)
        return {"processed": 1, "aliases": 3, "remaining": 0}

    monkeypatch.setattr(appmod, "_run_alias_batch", run_aliases)
    job = work.claim(appmod.db_connect)
    assert work.claim(appmod.db_connect) is None
    with appmod.db_connect() as conn:
        assert work.read(conn, session["id"], job["binding_json"], {})["jobs"][0]["status"] == "running"
        assert "error" in work.read(conn, "other-session", job["binding_json"], {"job_id": job_id})
    assert called == []
    scenario = "ordinary"
    assert play("查看后台结果", "still-running")["trpg_runtime"]["upstream_calls"] == 1
    result = asyncio.run(appmod._execute_background_work(job))
    work.finish(appmod.db_connect, job_id, result=result)
    with appmod.db_connect() as conn:
        [saved] = work.read(conn, session["id"], job["binding_json"], {"job_id": job_id})["jobs"]
        assert saved["status"] == "completed" and saved["result"]["aliases"] == 3
    assert play("门外有什么？", "unrelated-completed")["trpg_runtime"]["upstream_calls"] == 1
    scenario = "read"
    assert play("查看后台结果", "completed")["trpg_runtime"]["upstream_calls"] == 2


def test_background_window_uses_the_latest_committed_boundary():
    work = appmod.background_work
    sid = appmod.ensure_gm_session(make_conversation())["id"]
    assert work.requested_dispatch("这个场景先结束。")
    assert work.requested_dispatch("请把承伤规则交给后台摘录。")
    assert not work.requested_dispatch("我问她为什么说这个场景结束。")
    assert not work.requested_dispatch("继续前进")
    for kind, trace, expected in [
        ("assistant_narration", {"campaign_scene_changed": True}, False),
        ("assistant_narration", {"campaign_location_changed": True}, True),
        ("assistant_narration", {"campaign_location_changed": True, "background_job_id": "sent"}, False),
        ("assistant_narration", {}, False),
        ("assistant_narration", {"session_saved": True}, True),
        ("campaign_state_rolled_back", {}, False),
    ]:
        appmod.append_gm_event(sid, kind, "gm", "test", {"orchestration": trace})
        with appmod.db_connect() as conn:
            assert work.after_committed_boundary(conn, sid) is expected


def test_background_rules_worker_accepts_only_exact_quotes():
    import asyncio

    work = appmod.background_work
    request = work.Dispatch(kind="rule_excerpts", topic="承伤", sources=[
        work.RuleSection(path="Systems/Daggerheart/Rule_Reference/CORE_RULES_RUNTIME.md", section="## 承伤")
    ])
    source = {"path": request.sources[0].path, "section": "## 承伤", "sha256": "revision",
              "excerpt": "护甲选择后结算伤害。", "truncated": False}

    async def provider(messages):
        assert "护甲选择后结算伤害。" in messages[1]["content"]
        return [{"id": 0, "quote": "凭空生成这句话"}, {"id": 0, "quote": "护甲选择后结算伤害。"}]

    result = asyncio.run(work.extract_rules(request, [source], provider))
    assert result == {"excerpts": [{"path": source["path"], "section": source["section"],
                                   "revision": "revision", "quote": source["excerpt"]}], "truncated_sources": 0}


def test_inspect_session_returns_recent_events_on_request():
    sid = appmod.ensure_gm_session(make_conversation())["id"]
    appmod.append_gm_event(sid, "player_input", "player", "player", {"content": "我检查地下室的窗户。"})

    summary = appmod.execute_gm_tool("inspect_session", {}, sid)
    assert summary["events"] == []
    assert {"state", "binding", "state_revision"} <= summary.keys()
    recent = appmod.execute_gm_tool("inspect_session", {"include_events": True}, sid)
    assert recent["events"][0]["payload"]["content"] == "我检查地下室的窗户。"
    matches = appmod.execute_gm_tool("inspect_session", {"query": "地下室"}, sid)
    assert matches["events"] == recent["events"]
    with pytest.raises(ValueError, match="boolean"):
        appmod.execute_gm_tool("inspect_session", {"include_events": "true"}, sid)


def test_structured_turn_only_sends_relevant_journal_titles(monkeypatch):
    monkeypatch.setattr(appmod, "GM_STRUCTURED_TURNS", True)
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "fake")
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    campaign_id = "Daggerheart_The_Unfinished_Journey"
    binding = {"campaign_id": campaign_id, "system_id": "daggerheart", "status": "active"}
    with appmod.db_connect() as conn:
        conn.execute("UPDATE gm_sessions SET mode='campaign',binding_json=? WHERE id=?", (json.dumps(binding), sid))

    older = {"title": "银铃密约", "kind": "task", "status": "waiting", "excerpt": "我们等信使在午夜回来。"}
    unrelated = [{"title": f"第{i}份盐税结案文书", "kind": "task", "status": "resolved",
                  "excerpt": "盐税清单已经全部归档。"} for i in range(16)]
    for group in [[older], *[unrelated[i:i + 4] for i in range(0, len(unrelated), 4)]]:
        appmod.append_gm_event(sid, appmod.campaign_journal.EVENT, "gm", "confirmed_turn",
                               {"campaign_id": campaign_id, "entries": group})

    packets = []

    async def gm_provider(_client, _url, **kwargs):
        packets.append({tool["name"]: tool for tool in kwargs["json"]["tools"]})
        result = {"intent": "question", "goal": "回答玩家问题", "actions": [], "npc_ids": [],
                  "outcome": {"actions": [], "scene_changed": False, "narration": "我听清了你的问题。"}}
        return appmod.httpx.Response(200, json={"output": [
            {"type": "function_call", "call_id": "journal-plan", "name": appmod.gm_turn.PLAN,
             "arguments": json.dumps(result)}
        ]})

    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", gm_provider)

    def play(player_text, key):
        client.post(f"/api/conversations/{cid}/messages", headers=AUTH,
                    json={"role": "user", "content": player_text}).raise_for_status()
        response = client.post("/v1/chat/completions", headers={
            **AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": key,
        }, json={"conversation_id": cid, "messages": []})
        assert response.is_success, response.text
        assert response.json()["trpg_runtime"]["upstream_calls"] == 1
        return packets[-1][appmod.gm_turn.PLAN]["description"]

    ordinary = play("门还开着吗？", "ordinary")
    assert "已登记条目" not in ordinary
    assert "journal_query" in packets[0]["inspect_session"]["parameters"]["properties"]
    for index, question in enumerate(("银铃密约有进展吗？", "还有哪些未完成的任务？")):
        description = play(question, f"follow-up-{index}")
        assert older["title"] in description and older["excerpt"] not in description
        assert all(item["title"] not in description for item in unrelated)
    assert len(packets) == 3

    lookup = appmod.execute_gm_tool("inspect_session", {"journal_query": "未完成任务"}, sid)
    assert lookup["source"] == "campaign_journal"
    assert [entry["excerpt"] for entry in lookup["entries"]] == [older["excerpt"]]
    with pytest.raises(ValueError, match="独立"):
        appmod.execute_gm_tool("inspect_session", {"journal_query": "未完成任务", "query": "玩家"}, sid)

def test_mothership_black_dog_check_panic_and_receipt(monkeypatch):
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    campaign_id = "TEST_ONLY_Mothership_The_Black_Dog"
    catalog = client.get("/api/gm/campaigns", headers=AUTH).json()
    assert campaign_id in {entry["id"] for entry in catalog["test_campaigns"]}
    assert campaign_id not in {entry["id"] for entry in catalog["campaigns"]}
    binding = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH, json={"campaign_id": campaign_id})
    assert binding.is_success, binding.text
    report = appmod._inspect_campaign_preflight(sid)
    assert not appmod._campaign_preflight_blockers(report), appmod._campaign_preflight_blockers(report)
    assert appmod._initialize_campaign_quick_state(sid, start_authorized=True, dry_run=True)["validated"]
    opening = appmod._initialize_campaign_quick_state(sid, start_authorized=True)
    assert opening["initialized"] and opening["quick_resource_state"]["characters"]["ilya"]["stress"] == 2

    _, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": "查惊恐"}])
    quick = [source for source in inspector["sources"] if source.get("loaded")
             and source["path"].endswith("/Mothership/Rule_Reference/CHECK_QUICK_REFERENCE.md")
             and "## 压力与惊恐" in source.get("sections", ())]
    assert len(quick) == 1 and quick[0]["excerpt_only"]
    with pytest.raises(ValueError, match="当前 Session"):
        appmod._read_knowledge_source(sid, "Systems/Triangle_Agency/README.md")
    with pytest.raises(ValueError, match="资料路径"):
        appmod._read_bound_campaign_source(sid, "source/../Another_Module/GM_PREP.md")

    module, _ = appmod._load_system_preflight_adapter(
        "mothership", "Systems/Mothership/Runtime/preflight_adapter.py",
    )
    check_faces = iter([(100, 43), (100, 67), (5, 3), (5, 5), (20, 3)])
    def die(sides):
        expected, value = next(check_faces)
        assert sides == expected
        return value
    monkeypatch.setattr(module, "_die", die)
    path = f"/api/conversations/{cid}"
    endpoint = path + "/checks/confirm"
    quote = "我在黑犬附近尝试修理受损设备，掷属性检定。"
    action = {"quote": quote, "target": None, "method": None, "when": None}
    request = {
        "action": 1, "name": "修理设备", "rule": "Mothership 1E", "reason": "危险中的维修",
        "system_input": {"mechanic": "stat", "trait": "intellect", "skill": "机械修理",
                         "edge": "disadvantage", "repair": {"day": 2}},
    }

    async def upstream(_client, _url, **kwargs):
        packet = "\n".join(str(item.get("content", "")) for item in kwargs["json"]["input"])
        plan = {"intent": "action", "goal": "修理设备", "actions": [action], "npc_ids": []}
        if "服务端已掷骰并记账" in packet:
            assert '"panic_due": true' in packet and '"extra_fault": 5' in packet
            plan.update(resume=True, outcome={"scene_changed": False, "actions": [{
                "action": 1, "outcome": "failed", "narration": "关键失败。设备故障恶化，你还需要做惊恐检定。",
                "ruling": "使用工作台保存的骰面和压力变更。",
                "check": {"name": "修理设备", "rule": "Mothership 1E", "result": "关键失败", "source": "player"},
            }]})
        else:
            assert "mechanic=stat" in packet and "## 属性检定与豁免" in packet
            plan["outcome"] = {"actions": [], "scene_changed": False, "wait": "roll",
                               "prompt": "你需要在劣势下检定机械修理。", "roll_request": request}
        return appmod.httpx.Response(200, json={"output": [{
            "type": "function_call", "call_id": "mothership-check", "name": appmod.gm_turn.PLAN,
            "arguments": json.dumps(plan, ensure_ascii=False),
        }]})

    monkeypatch.setattr(appmod, "UPSTREAM_API_MODE", "responses")
    monkeypatch.setattr(appmod, "UPSTREAM_BASE_URL", "https://relay.invalid/v1")
    monkeypatch.setattr(appmod, "UPSTREAM_API_KEY", "test")
    monkeypatch.setattr(appmod.httpx.AsyncClient, "post", upstream)
    def run_turn(message_id):
        return client.post("/v1/chat/completions", headers={
            **AUTH, "X-TRPG-GM-Mode": "true", "X-Client-Turn-Key": str(message_id),
        }, json={"conversation_id": cid, "messages": []})

    incoming = client.post(path + "/messages", headers=AUTH, json={"role": "user", "content": quote})
    offered = run_turn(incoming.json()["message_id"])
    assert offered.is_success, offered.text
    pending = client.get(path, headers=AUTH).json()["turn_tools"]["check"]
    assert pending["system_id"] == "mothership" and pending["threshold"] == 53
    body = {key: pending[key] for key in ("decision_id", "state_revision")}
    rolled = client.post(endpoint, headers=AUTH, json=body)
    assert rolled.is_success, rolled.text
    assert client.post(endpoint, headers=AUTH, json=body).json() == rolled.json()
    refreshed = client.get(path, headers=AUTH).json()
    view = refreshed["checks"]["cards"][0]["view"]
    assert view["outcome"] == "关键失败"
    assert [die["raw"] for die in view["dice"]] == ["42", "66"]
    assert view["dice"][1]["used"] and {"label": "追加耗时", "value": "3 小时"} in view["details"]
    assert "extra_fault" not in json.dumps(view)
    assert refreshed["resource_cards"][0]["changes"][0]["after"] == 3
    narrated = run_turn(rolled.json()["message_id"])
    assert narrated.is_success, narrated.text

    with appmod.db_connect() as conn:
        row = conn.execute("SELECT state_json,state_revision FROM gm_sessions WHERE id=?", (sid,)).fetchone()
    resources = json.loads(row["state_json"])["quick_resource_state"]
    assert resources["panic_due"] is True
    with pytest.raises(ValueError, match="先完成惊恐"):
        module.MothershipCheck.prepare({"mechanic": "save", "trait": "body"}, resources, {})
    assert module._percentile_result(0, 38) == 3
    assert module._percentile_result(38, 38) == 1
    assert module._percentile_result(95, 100) == 1
    assert module._percentile_result(99, 100) == 0

    appmod.append_gm_event(sid, appmod.gm_turn.EVENT, "gm", "test", {"pending": {
        "wait": "roll", "prompt": "请掷惊恐检定。", "actions": [action],
        "roll_request": {**request, "name": "惊恐检定", "system_input": {"mechanic": "panic"}},
    }}, row["state_revision"])
    pending = client.get(path, headers=AUTH).json()["turn_tools"]["check"]
    assert pending["threshold"] == 3
    body = {key: pending[key] for key in ("decision_id", "state_revision")}
    panic = client.post(endpoint, headers=AUTH, json=body)
    assert panic.is_success, panic.text
    with appmod.db_connect() as conn:
        receipt = appmod.campaign_checks.continuation(conn, sid, panic.json()["message_id"])
    assert receipt["result"]["panic_table_roll"] == 3
    assert receipt["result"]["result"] == "触发惊恐效果"
    assert receipt["result"]["panic_due"] is False

def test_cairn_workbench_rolls_persist_and_apply_once(monkeypatch):
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    campaign_id = "TEST_ONLY_Cairn_Workbench"
    catalog = client.get("/api/gm/campaigns", headers=AUTH).json()
    assert campaign_id in {entry["id"] for entry in catalog["test_campaigns"]}
    assert campaign_id not in {entry["id"] for entry in catalog["campaigns"]}
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH, json={"campaign_id": campaign_id})
    assert bound.is_success, bound.text
    opening = appmod._initialize_campaign_quick_state(sid, start_authorized=True)
    assert opening["initialized"]
    _, inspector = appmod.build_gm_context(cid, [{"role": "user", "content": "这次敏捷豁免是怎么判定的？"}])
    assert any(source.get("loaded") and "## 三属性豁免" in source.get("sections", [])
               and source["path"].endswith("Cairn/Rule_Reference/CHECK_QUICK_REFERENCE.md")
               for source in inspector["sources"])
    with pytest.raises(ValueError, match="当前 Session"):
        appmod._read_knowledge_source(sid, "Systems/Mothership/Rule_Reference/CHECK_QUICK_REFERENCE.md")

    module, _ = appmod._load_system_preflight_adapter("cairn", "Systems/Cairn/Runtime/preflight_adapter.py")
    rolls = iter([(20, 10), (6, 1), (6, 6), (20, 12)])
    def die(sides):
        expected, value = next(rolls)
        assert sides == expected
        return value
    monkeypatch.setattr(module, "_die", die)

    conversation = f"/api/conversations/{cid}"
    def confirm(mechanic, **parameters):
        with appmod.db_connect() as conn:
            rev = conn.execute("SELECT state_revision FROM gm_sessions WHERE id=?", (sid,)).fetchone()[0]
        appmod.append_gm_event(sid, appmod.gm_turn.EVENT, "gm", "test", {"pending": {
            "wait": "roll", "prompt": "请确认。", "actions": [],
            "roll_request": {"action": 1, "name": mechanic, "rule": module.VERSION, "reason": "测试风险",
                             "system_input": {"actor_id": "grit", "mechanic": mechanic, **parameters}},
        }}, rev)
        pending = client.get(conversation, headers=AUTH).json()["turn_tools"]["check"]
        assert pending["system_id"] == "cairn" and pending["mechanic"] == mechanic
        body = {key: pending[key] for key in ("decision_id", "state_revision")}
        endpoint = conversation + "/checks/confirm"
        response = client.post(endpoint, headers=AUTH, json=body)
        assert response.is_success, response.text
        assert client.post(endpoint, headers=AUTH, json=body).json() == response.json()
        message = response.json()["message_id"]
        refreshed = client.get(conversation, headers=AUTH).json()
        card = next(card["view"] for card in refreshed["checks"]["cards"] if card["view"]["action"] == mechanic
                    and card["message_id"] == message)
        with appmod.db_connect() as conn:
            receipt = appmod.campaign_checks.continuation(conn, sid, message)
            snapshot = conn.execute("SELECT state_json FROM gm_sessions WHERE id=?", (sid,)).fetchone()[0]
        return receipt["result"], card, json.loads(snapshot)["quick_resource_state"]

    save, card, _ = confirm("save", trait="dex")
    assert save["success"] and card["outcome"] == "豁免成功"
    absorbed, _, resources = confirm("damage", sides=6)
    assert absorbed["damage"] == 0 and absorbed["scar_due"] is None
    assert resources["characters"]["grit"]["hp"] == 4
    damage, card, resources = confirm("damage", sides=6)
    assert damage["condition"] == "critical" and damage["new_aid_window_minutes"] == 60
    assert [dice["raw"] for dice in card["dice"]] == [6, 12]
    assert [(change["label"], change["before"], change["after"]) for change in damage["resource_changes"]] == [
        ("HP", 4, 0), ("STR", 12, 11),
    ]
    with pytest.raises(ValueError, match="重伤"):
        module.CairnCheck.prepare({"mechanic": "rest", "actor_id": "grit"}, resources, {})
    _, card, resources = confirm("aid")
    assert card["outcome"] == "已稳定"
    assert resources["characters"]["grit"]["hp"] == 0
    _, _, resources = confirm("rest")
    assert resources["characters"]["grit"]["hp"] == 4 and resources["characters"]["grit"]["str"] == 11
    _, card, resources = confirm("update", update={"reason": "取得额外装备", "slots": 10})
    assert card["outcome"] == "已登记资源变更"
    assert resources["characters"]["grit"]["hp"] == 0 and resources["characters"]["grit"]["scar_due"] is None


def test_cairn_ebb_read_only_preflight_and_damage_boundaries(monkeypatch):
    cid = make_conversation()
    sid = appmod.ensure_gm_session(cid)["id"]
    bound = client.post(f"/api/gm/sessions/{sid}/campaign-bind", headers=AUTH, json={"campaign_id": "CA01_Zaf"})
    assert bound.is_success, bound.text
    ready = appmod._initialize_campaign_quick_state(sid, start_authorized=False, dry_run=True)
    assert ready["validated"]
    resources = ready["quick_resource_state"]
    assert set(resources["characters"]) == {"zaf", "jubilo"}
    assert resources["characters"]["jubilo"]["role"] == "party_member"
    state = appmod.get_session_state(appmod.ensure_gm_session(cid))
    assert not state.get("quick_resource_state")
    module, _ = appmod._load_system_preflight_adapter("cairn", "Systems/Cairn/Runtime/preflight_adapter.py")
    assert module._passes(1, 0)
    assert not module._passes(20, 20)
    request = {"mechanic": "damage", "actor_id": "jubilo", "sides": 12}
    check = module.CairnCheck.prepare(request, resources, {})
    monkeypatch.setattr(module, "_die", lambda sides: 3)
    after, _, scar = check.resolve(resources, {}, "", "伤害", "1", None)
    assert scar["scar_due"] == 2 and scar["str"] == 6 and len(scar["dice"]) == 1
    assert after["characters"]["zaf"] == resources["characters"]["zaf"]
    with pytest.raises(ValueError, match="伤疤"):
        module.CairnCheck.prepare({"mechanic": "rest", "actor_id": "jubilo"}, after, {})

    def lethal_die(sides):
        assert sides == 12
        return 9
    monkeypatch.setattr(module, "_die", lethal_die)
    _, _, lethal = check.resolve(resources, {}, "", "伤害", "2", None)
    assert lethal["overflow"] == 6 and lethal["condition"] == "dead" and lethal["str"] == 0
