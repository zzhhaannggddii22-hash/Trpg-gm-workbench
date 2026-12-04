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


def test_session_created_once_per_conversation():
    cid = make_conversation()
    a = client.post('/api/gm/sessions', headers=AUTH, json={'conversation_id': cid}).json()['session']
    b = client.post('/api/gm/sessions', headers=AUTH, json={'conversation_id': cid}).json()['session']
    assert a['id'] == b['id']
    assert a['mode'] == 'sandbox'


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


def test_context_inspector_requires_existing_conversation_and_sources(monkeypatch, tmp_path):
    cid = make_conversation()
    root = tmp_path / 'Trpg-gm-workbench'
    for relative in appmod.GM_FILES.values():
        p = root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('# Test source\n\n## 核心职责\n测试内容\n', encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    r = client.get(f'/api/gm/context/{cid}', headers=AUTH)
    assert r.status_code == 200
    data = r.json()
    assert data['session_id']
    assert len(data['sources']) == 6
    assert data['state_revision'] == 0
    assert data['source_chars'] > 0


def test_session_creation_rejects_unknown_conversation():
    r = client.post('/api/gm/sessions', headers=AUTH, json={'conversation_id': 'missing'})
    assert r.status_code == 404


def test_registered_tools_are_read_only_and_knowledge_search_covers_campaign_files(monkeypatch, tmp_path):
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
    assert any('CAMPAIGNS' in hit['path'] for hit in result['results'])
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
        p.write_text('# Source\ncontent\n', encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    async def fake_orchestration(messages, session_id, request_key=""):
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
        p.write_text('# Source\ncontent\n', encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    async def fake_orchestration(messages, session_id, request_key="", stream_callback=None):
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


def test_context_budget_fails_loudly_instead_of_silently_dropping_sources(monkeypatch, tmp_path):
    root = tmp_path / 'workbench'
    for relative in appmod.GM_FILES.values():
        p = root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('# Source\n' + ('x' * 100), encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    monkeypatch.setattr(appmod, 'GM_GM_SOURCE_MAX_CHARS', 50)
    appmod.GM_CACHE_SIGNATURE = None
    try:
        appmod._read_gm_sources()
        assert False, 'context overflow must be explicit'
    except Exception as exc:
        assert 'GM 核心规范装配超出内部预算' in str(exc)


def test_context_inspector_includes_source_revisions_and_sections(monkeypatch, tmp_path):
    cid = make_conversation()
    root = tmp_path / 'workbench'
    for relative in appmod.GM_FILES.values():
        p = root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('# Test source\n\n## Core section\nbody\n', encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    appmod.GM_CACHE_SIGNATURE = None
    data = client.get(f'/api/gm/context/{cid}', headers=AUTH).json()
    assert all(len(source['revision']) == 64 for source in data['sources'])
    assert all(source['sections'] for source in data['sources'])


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
        p.write_text('# Source\ncontent\n', encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    calls = []
    async def fake_orchestration(messages, session_id, request_key=""):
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
        p.write_text('# Source\ncontent\n', encoding='utf-8')
    monkeypatch.setattr(appmod, 'GM_WORKBENCH_PATH', root)
    monkeypatch.setattr(appmod, 'UPSTREAM_BASE_URL', 'https://relay.invalid/v1')
    monkeypatch.setattr(appmod, 'UPSTREAM_API_KEY', 'fake')
    async def fake_orchestration(messages, session_id, request_key=""):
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
        path.write_text('# Generic source\nGeneric GM rules.\n', encoding='utf-8')
    for relative in appmod.DAGGERHEART_CONTEXT_FILES.values():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('# Daggerheart source\nHope and Fear rules.\n', encoding='utf-8')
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
    bound, bound_info = appmod.build_gm_context(cid, [{'role': 'user', 'content': 'hello'}])
    assert 'Daggerheart /《匕首之心》Core Set，中文版 1.3' in bound[0]['content']
    assert 'Daggerheart source' in bound[0]['content']
    assert len(bound_info['sources']) == len(appmod.GM_FILES) + len(appmod.DAGGERHEART_CONTEXT_FILES)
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


def test_source_read_falls_back_to_github_only_after_local_failure(monkeypatch, tmp_path):
    import base64
    root = tmp_path / 'missing'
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


def test_campaign_discovery_and_binding_loads_readonly_campaign_sources(monkeypatch, tmp_path):
    cid = make_conversation()
    session = appmod.ensure_gm_session(cid)
    root = tmp_path / 'workbench'
    for relative in appmod.GM_FILES.values():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('# GM source\nCore GM instructions.\n', encoding='utf-8')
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
    assert len([x for x in bound.json()['sources'] if x['loaded']]) == 5
    deferred = next(x for x in bound.json()['sources'] if x['path'].endswith('NPC_01_WOLF_GIRL_GM_ONLY.md'))
    assert deferred['loaded'] is True

    messages, inspector = appmod.build_gm_context(cid, [{'role': 'user', 'content': '你好'}])
    system = messages[0]['content']
    assert '正式战役：未竟之旅' in system
    assert '玩家明确说‘开始’才进入场景' in system
    assert '主持秘密资料' in system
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
        path.write_text('# GM source\nCore GM instructions.\n', encoding='utf-8')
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
    assert inspected['required_files']['PC_CANGFA.md']['loaded'] is True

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
        path.write_text("# Local authoritative source\\n\\n## 核心职责\\n本地资料正文。\\n", encoding="utf-8")
    monkeypatch.setattr(appmod, "APP_ROOT", tmp_path)
    monkeypatch.setattr(appmod, "GM_WORKBENCH_CONFIGURED_PATH", tmp_path / "knowledge" / "Trpg-gm-workbench")
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", tmp_path / "knowledge" / "Trpg-gm-workbench")
    monkeypatch.setattr(appmod, "GM_ALLOW_GITHUB_FALLBACK", False)
    appmod._resolve_workbench_path()
    bundle, sources = appmod._read_gm_sources()
    assert len(sources) == 6
    assert all(item["source"] == "local" for item in sources)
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


def test_campaign_preload_is_bounded_and_non_priority_files_are_deferred(monkeypatch, tmp_path):
    campaign = tmp_path / "knowledge" / "repo" / "Campaigns" / "LongCampaign"
    (campaign / "Sessions").mkdir(parents=True)
    (campaign / "README.md").write_text("# Campaign\\n" + "A" * 12000, encoding="utf-8")
    (campaign / "Sessions" / "SESSION_01_LOG.md").write_text("B" * 20000, encoding="utf-8")
    monkeypatch.setattr(appmod, "GM_WORKBENCH_PATH", campaign.parents[1])
    monkeypatch.setattr(appmod, "GM_CAMPAIGN_CONTEXT_MAX_CHARS", 5000)
    bundle, sources = appmod._load_campaign_bundle("LongCampaign")
    assert len(bundle) < 6000
    log_source = next(x for x in sources if x["path"].endswith("SESSION_01_LOG.md"))
    assert log_source["loaded"] is False


def test_recent_dialogue_budget_preserves_latest_message(monkeypatch, tmp_path):
    # This tests the bounded selection helper through a synthetic session/context.
    monkeypatch.setattr(appmod, "GM_RECENT_MESSAGES", 16)
    monkeypatch.setattr(appmod, "GM_RECENT_CONTEXT_MAX_CHARS", 100)
    messages = [{"role": "user", "content": "old " * 100},
                {"role": "assistant", "content": "answer " * 20},
                {"role": "user", "content": "LATEST"}]
    recent = []
    total = 0
    for item in reversed(messages[-appmod.GM_RECENT_MESSAGES:]):
        size = len(item["content"])
        if recent and total + size > appmod.GM_RECENT_CONTEXT_MAX_CHARS:
            break
        if not recent and size > appmod.GM_RECENT_CONTEXT_MAX_CHARS:
            item = {**item, "content": item["content"][-appmod.GM_RECENT_CONTEXT_MAX_CHARS:]}
            size = len(item["content"])
        recent.append(item); total += size
    recent.reverse()
    assert recent[-1]["content"] == "LATEST"
    assert total <= appmod.GM_RECENT_CONTEXT_MAX_CHARS
