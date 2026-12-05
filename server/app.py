from bisect import bisect_right
from functools import lru_cache
import json
import asyncio
import base64
import logging
import hashlib
import importlib
import importlib.util
import os
import re
import sqlite3
import sys
import threading
from pathlib import Path
from contextlib import ExitStack, asynccontextmanager, contextmanager
import time
import uuid
from typing import Any

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import ValidationError

APP_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(APP_ROOT / ".env")

from server import (
    background_work, campaign_checks, campaign_journal, campaign_sources, campaign_world, conversation_tools, diagnostics, gm_turn,
    l3_combat, l3_npc, limited_resources, npc_memory, retrieval_assist, roll_choices, roll_narration, roll_workflow, rules_desk,
    scene_continuity, session_cards, triangle_playwall, workbench_library, workspace_views, world_simulation,
)

APP_NAME = "TRPG Agent P0"
HOST_MODEL = os.getenv("LOCAL_MODEL", "trpg-gpt6")
LOCAL_API_KEY = os.getenv("LOCAL_API_KEY", "change-this-local-key")
UPSTREAM_BASE_URL = os.getenv("UPSTREAM_BASE_URL", "").rstrip("/")
UPSTREAM_API_MODE = os.getenv("UPSTREAM_API_MODE", "responses").lower()
UPSTREAM_MODEL = os.getenv("UPSTREAM_MODEL", "gpt-6")
UPSTREAM_API_KEY = os.getenv("UPSTREAM_API_KEY", "")
GM_WORKBENCH_CONFIGURED_PATH = Path(os.getenv("GM_WORKBENCH_PATH", "knowledge/Trpg-gm-workbench")).expanduser()
if not GM_WORKBENCH_CONFIGURED_PATH.is_absolute():
    GM_WORKBENCH_CONFIGURED_PATH = (APP_ROOT / GM_WORKBENCH_CONFIGURED_PATH).resolve()
GM_WORKBENCH_PATH = GM_WORKBENCH_CONFIGURED_PATH
GM_ALLOW_GITHUB_FALLBACK = os.getenv("GM_ALLOW_GITHUB_FALLBACK", "false").strip().lower() in {"1", "true", "yes", "on"}
GM_CONTEXT_MAX_CHARS = max(1, int(os.getenv("GM_CONTEXT_MAX_CHARS", "256000")))
GM_GM_SOURCE_MAX_CHARS = max(0, int(os.getenv("GM_GM_SOURCE_MAX_CHARS", "128000")))
GM_CAMPAIGN_CONTEXT_MAX_CHARS = int(os.getenv("GM_CAMPAIGN_CONTEXT_MAX_CHARS", "14000"))
GM_RECENT_CONTEXT_MAX_CHARS = int(os.getenv("GM_RECENT_CONTEXT_MAX_CHARS", "6000"))
GM_TOOL_OUTPUT_MAX_CHARS = int(os.getenv("GM_TOOL_OUTPUT_MAX_CHARS", "12000"))
GM_GITHUB_REPOSITORY = os.getenv("GM_GITHUB_REPOSITORY", "zzhhaannggddii22-hash/Trpg-gm-workbench").strip()
GM_GITHUB_REF = os.getenv("GM_GITHUB_REF", "main").strip()
GM_GITHUB_TOKEN = os.getenv("GM_GITHUB_TOKEN", "").strip()
GM_KNOWLEDGE_MAX_FILES = max(100, min(10000, int(os.getenv("GM_KNOWLEDGE_MAX_FILES", "4000"))))
GM_REMOTE_TREE_CACHE = None
GM_REMOTE_FILE_CACHE: dict[str, str] = {}
GM_KNOWLEDGE_PATH_CACHE: list[Path] | None = None
GM_KNOWLEDGE_PATH_CACHE_KEY: tuple[str, ...] = ()
GM_KNOWLEDGE_PATH_CACHE_AT = 0.0
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "180"))
GM_REASONING_EFFORT = os.getenv("GM_REASONING_EFFORT", "").strip().lower()
if GM_REASONING_EFFORT not in {"", "low", "medium", "high", "xhigh", "max"}:
    raise ValueError("GM_REASONING_EFFORT must be blank, low, medium, high, xhigh or max")
GM_TOOL_MAX_ROUNDS = max(1, min(8, int(os.getenv("GM_TOOL_MAX_ROUNDS", "6"))))
GM_L3_NPC_ENABLED = os.getenv("GM_L3_NPC_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
GM_L3_LEAN_FIRST_REQUEST = os.getenv("GM_L3_LEAN_FIRST_REQUEST", "true").strip().lower() in {"1", "true", "yes", "on"}
GM_L3_NPC_TIMEOUT_SECONDS = max(1.0, min(120.0, float(os.getenv("GM_L3_NPC_TIMEOUT_SECONDS", "25"))))
GM_L3_TACTICAL_TIMEOUT_SECONDS = max(1.0, min(
    GM_L3_NPC_TIMEOUT_SECONDS, float(os.getenv("GM_L3_TACTICAL_TIMEOUT_SECONDS", "18")),
))
GM_PREFLIGHT_TOOL_MAX_ROUNDS = max(1, min(20, int(os.getenv("GM_PREFLIGHT_TOOL_MAX_ROUNDS", "16"))))
GM_PREFLIGHT_TOOL_OUTPUT_MAX_CHARS = max(1, int(os.getenv("GM_PREFLIGHT_TOOL_OUTPUT_MAX_CHARS", "32000")))
GM_PREFLIGHT_MAX_TOOL_CALLS = max(12, min(80, int(os.getenv("GM_PREFLIGHT_MAX_TOOL_CALLS", "40"))))
GM_RECENT_MESSAGES = max(8, min(40, int(os.getenv("GM_RECENT_MESSAGES", "16"))))
GM_SUMMARY_TRIGGER = max(20, int(os.getenv("GM_SUMMARY_TRIGGER", "32")))
GM_SUMMARY_KEEP = max(8, min(24, int(os.getenv("GM_SUMMARY_KEEP", "16"))))

(APP_ROOT / "logs").mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(APP_ROOT / "logs" / "server.log", encoding="utf-8"),
    ],
)
log = logging.getLogger("trpg-agent")


def _warn_gm_context_size(scope: str, chars: int, threshold: int, *, session_id: str | None = None) -> None:
    if chars > threshold:
        log.warning("gm_context_size_warning scope=%s session_id=%s chars=%s threshold=%s",
                    scope, session_id, chars, threshold)

@asynccontextmanager
async def lifespan(application: FastAPI):
    with ExitStack() as cleanup:
        application.state.gm_diagnostics = None
        application.state.gm_diagnostics_detailed = os.getenv("GM_TEST_DIAGNOSTICS") == "1"
        try:
            application.state.gm_diagnostics = cleanup.enter_context(diagnostics.server_logging(APP_ROOT / "logs"))
        except (OSError, RuntimeError) as exc:
            log.warning("gm_diagnostics_unavailable error_type=%s", type(exc).__name__)
        workers = []
        if workspace_views.recap_configured():
            workers.append(asyncio.create_task(background_work.run_worker(db_connect, _execute_background_work)))
        if world_simulation.configured():
            workers.append(asyncio.create_task(world_simulation.worker(db_connect, _load_world_simulation_job)))
        try:
            yield
        finally:
            for worker in workers:
                worker.cancel()
            await asyncio.gather(*workers, return_exceptions=True)


app = FastAPI(title=APP_NAME, version="0.8.24-dev", lifespan=lifespan)
DATA_DIR = APP_ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "trpg_agent.db"
WEB_DIR = APP_ROOT / "web"
_DAGGERHEART_RUNTIME_MODULE = None
_DAGGERHEART_RUNTIME_LOCK = threading.RLock()
_DAGGERHEART_RUNTIME_ALLOWED = {
    "prepare_roll", "quick_roll", "confirm_roll", "cancel_roll",
    "prepare_damage", "roll_damage", "apply_damage",
    "resolve_pc_attack", "resolve_adversary_attack",
    "mark_stress", "clear_stress", "resolve_death_move", "complete_blaze_of_glory",
    "resolve_rest", "resolve_interrupted_long_rest_counter",
    "add_countdown", "advance_countdown", "close_countdown",
    "prepare_adversary_attack", "roll_adversary_attack", "prepare_adversary_damage",
}


@contextmanager
def db_connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with db_connect() as conn:
        retrieval_assist.init_alias_index(conn)
        background_work.init_db(conn)
        world_simulation.init_db(conn)
        workbench_library.init_db(conn)
        conn.execute("""CREATE TABLE IF NOT EXISTS campaign_archives (
            campaign_id TEXT PRIMARY KEY, ended_at TEXT NOT NULL)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS campaign_titles (
            campaign_id TEXT PRIMARY KEY, title TEXT NOT NULL)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL)""")
        conversation_columns = {row["name"] for row in conn.execute("PRAGMA table_info(conversations)")}
        if "archived_at" not in conversation_columns:
            conn.execute("ALTER TABLE conversations ADD COLUMN archived_at TEXT")
        if "title_is_custom" not in conversation_columns:
            conn.execute("ALTER TABLE conversations ADD COLUMN title_is_custom INTEGER NOT NULL DEFAULT 0")
        conn.execute("""CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL,
            role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL,
            FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE)""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_conversation_id "
                     "ON messages(conversation_id, id)")
        conn.execute("""CREATE TABLE IF NOT EXISTS gm_sessions (
            id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL UNIQUE,
            mode TEXT NOT NULL DEFAULT 'sandbox', binding_json TEXT NOT NULL DEFAULT '{}',
            scene_anchor TEXT NOT NULL DEFAULT '', state_json TEXT NOT NULL DEFAULT '{}',
            state_revision INTEGER NOT NULL DEFAULT 0, workspace_revision INTEGER NOT NULL DEFAULT 0,
            summary_text TEXT NOT NULL DEFAULT '',
            summary_through_message_id INTEGER, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS gm_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL,
            event_type TEXT NOT NULL, actor TEXT NOT NULL, provenance TEXT NOT NULL,
            payload_json TEXT NOT NULL, state_revision INTEGER NOT NULL DEFAULT 0,
            idempotency_key TEXT UNIQUE, created_at TEXT NOT NULL,
            FOREIGN KEY(session_id) REFERENCES gm_sessions(id) ON DELETE CASCADE)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS gm_summaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL,
            through_message_id INTEGER NOT NULL, summary_text TEXT NOT NULL,
            summary_kind TEXT NOT NULL DEFAULT 'deterministic_pending', source_event_max_id INTEGER,
            created_at TEXT NOT NULL,
            FOREIGN KEY(session_id) REFERENCES gm_sessions(id) ON DELETE CASCADE)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS gm_proposals (
            id TEXT PRIMARY KEY, session_id TEXT NOT NULL, proposal_json TEXT NOT NULL,
            reason TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
            base_revision INTEGER NOT NULL, request_key TEXT, created_at TEXT NOT NULL,
            resolved_at TEXT, FOREIGN KEY(session_id) REFERENCES gm_sessions(id) ON DELETE CASCADE)""")
        # Preserve any historical duplicate proposals while freeing their request keys
        # for a deterministic unique index on future writes.
        conn.execute("UPDATE gm_proposals SET request_key=NULL WHERE request_key IS NOT NULL AND rowid NOT IN "
                     "(SELECT MIN(rowid) FROM gm_proposals WHERE request_key IS NOT NULL GROUP BY session_id,request_key)")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_gm_proposals_session_request "
                     "ON gm_proposals(session_id, request_key) WHERE request_key IS NOT NULL")
        conn.execute("""CREATE TABLE IF NOT EXISTS gm_turns (
            id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL, session_id TEXT NOT NULL,
            client_turn_key TEXT NOT NULL, status TEXT NOT NULL,
            request_json TEXT NOT NULL, response_json TEXT, error_text TEXT,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            UNIQUE(conversation_id, client_turn_key),
            FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
            FOREIGN KEY(session_id) REFERENCES gm_sessions(id) ON DELETE CASCADE)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS gm_operation_receipts (
            operation_id TEXT PRIMARY KEY, session_id TEXT NOT NULL, turn_id TEXT,
            operation_type TEXT NOT NULL, request_hash TEXT NOT NULL,
            status TEXT NOT NULL, result_json TEXT, created_at TEXT NOT NULL,
            FOREIGN KEY(session_id) REFERENCES gm_sessions(id) ON DELETE CASCADE,
            FOREIGN KEY(turn_id) REFERENCES gm_turns(id) ON DELETE CASCADE)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS gm_deliveries (
            turn_id TEXT PRIMARY KEY, response_text TEXT NOT NULL,
            acknowledged INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL,
            FOREIGN KEY(turn_id) REFERENCES gm_turns(id) ON DELETE CASCADE)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS gm_system_states (
            session_id TEXT PRIMARY KEY, system_id TEXT NOT NULL, ruleset_version TEXT NOT NULL,
            runtime_session_id TEXT NOT NULL, state_json TEXT NOT NULL, runtime_snapshot_json TEXT,
            runtime_source_revision TEXT NOT NULL, state_revision INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            FOREIGN KEY(session_id) REFERENCES gm_sessions(id) ON DELETE CASCADE)""")
        workspace_columns = {row["name"] for row in conn.execute("PRAGMA table_info(gm_sessions)").fetchall()}
        if "workspace_revision" not in workspace_columns:
            conn.execute("ALTER TABLE gm_sessions ADD COLUMN workspace_revision INTEGER NOT NULL DEFAULT 0")
        conn.execute("""CREATE TABLE IF NOT EXISTS gm_workspace_notes (
            id TEXT PRIMARY KEY, session_id TEXT NOT NULL, note_type TEXT NOT NULL,
            note_json TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            FOREIGN KEY(session_id) REFERENCES gm_sessions(id) ON DELETE CASCADE)""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_gm_workspace_notes_session_type "
                     "ON gm_workspace_notes(session_id,note_type,created_at)")
        # Migrate notes written by the first workspace prototype out of authoritative Session state.
        # This migration runs once per session because it removes the legacy state_json key.
        legacy_note_sessions = conn.execute(
            "SELECT id,state_json,workspace_revision FROM gm_sessions WHERE instr(state_json,'\"player_notes\"') > 0"
        ).fetchall()
        for legacy_session in legacy_note_sessions:
            try:
                legacy_state = json.loads(legacy_session["state_json"] or "{}")
            except (TypeError, json.JSONDecodeError):
                continue
            legacy_notes = legacy_state.pop("player_notes", None)
            if not isinstance(legacy_notes, dict):
                continue
            migrated = 0
            for bucket, note_type in (("npcs", "npc"), ("world", "world")):
                items = legacy_notes.get(bucket, [])
                if not isinstance(items, list):
                    continue
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    note_id = str(item.get("id") or uuid.uuid4().hex)
                    created = str(item.get("created_at") or now_iso())
                    updated = str(item.get("updated_at") or created)
                    note_data = {key: value for key, value in item.items()
                                 if key not in {"id", "created_at", "updated_at"}}
                    conn.execute(
                        "INSERT OR IGNORE INTO gm_workspace_notes(id,session_id,note_type,note_json,created_at,updated_at) "
                        "VALUES(?,?,?,?,?,?)",
                        (note_id, legacy_session["id"], note_type,
                         json.dumps(note_data, ensure_ascii=False), created, updated))
                    migrated += 1
            conn.execute("UPDATE gm_sessions SET state_json=?,workspace_revision=? WHERE id=?",
                         (json.dumps(legacy_state, ensure_ascii=False),
                          max(int(legacy_session["workspace_revision"] or 0), 1 if migrated else 0),
                          legacy_session["id"]))
        receipt_columns = {row["name"] for row in conn.execute("PRAGMA table_info(gm_operation_receipts)").fetchall()}
        # A processing turn cannot survive a backend restart: its producer task lived in the old process.
        # Preserve the idempotency record and allow a deliberate retry with the same client key.
        gm_turn_columns = {row["name"] for row in conn.execute("PRAGMA table_info(gm_turns)").fetchall()}
        if {"status", "error_text", "updated_at"}.issubset(gm_turn_columns):
            conn.execute("UPDATE gm_turns SET status='failed_retryable',error_text=COALESCE(error_text,?),updated_at=? WHERE status='processing'",
                         ("Backend restarted while this GM turn was processing; inspect the conversation and retry the same saved user message.",
                          time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())))
        if not {"session_id", "request_hash"}.issubset(receipt_columns):
            # Early development builds used a draft receipt schema. Preserve those
            # rows as indeterminate legacy records rather than making them replayable.
            legacy_rows = conn.execute("SELECT * FROM gm_operation_receipts").fetchall()
            conn.execute("ALTER TABLE gm_operation_receipts RENAME TO gm_operation_receipts_legacy")
            conn.execute("""CREATE TABLE gm_operation_receipts (
                operation_id TEXT PRIMARY KEY, session_id TEXT NOT NULL, turn_id TEXT,
                operation_type TEXT NOT NULL, request_hash TEXT NOT NULL,
                status TEXT NOT NULL, result_json TEXT, created_at TEXT NOT NULL,
                FOREIGN KEY(session_id) REFERENCES gm_sessions(id) ON DELETE CASCADE,
                FOREIGN KEY(turn_id) REFERENCES gm_turns(id) ON DELETE CASCADE)""")
            session_ids = [row["id"] for row in conn.execute("SELECT id FROM gm_sessions").fetchall()]
            for legacy in legacy_rows:
                operation_id = legacy["operation_id"]
                session_id = next((sid for sid in session_ids if operation_id.startswith(sid + ":")), None)
                if session_id:
                    conn.execute("INSERT OR IGNORE INTO gm_operation_receipts "
                                 "(operation_id,session_id,turn_id,operation_type,request_hash,status,result_json,created_at) "
                                 "VALUES(?,?,?,?,?,?,?,?)",
                                 (operation_id, session_id, None, legacy["operation_type"], "legacy-unverifiable",
                                  "indeterminate", legacy["result_json"], legacy["created_at"]))


init_db()


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())



def ensure_gm_session(conversation_id: str) -> dict[str, Any]:
    """Create one sandbox session per existing conversation; never creates a parallel chat."""
    stamp = now_iso()
    with db_connect() as conn:
        conv = conn.execute("SELECT id FROM conversations WHERE id=?", (conversation_id,)).fetchone()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        row = conn.execute("SELECT * FROM gm_sessions WHERE conversation_id=?", (conversation_id,)).fetchone()
        if row is None:
            session_id = uuid.uuid4().hex
            conn.execute("INSERT INTO gm_sessions(id,conversation_id,mode,created_at,updated_at) VALUES(?,?,?,?,?)",
                         (session_id, conversation_id, "sandbox", stamp, stamp))
            row = conn.execute("SELECT * FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    return dict(row)


def append_gm_event(session_id: str, event_type: str, actor: str, provenance: str,
                    payload: dict[str, Any], state_revision: int = 0,
                    idempotency_key: str | None = None) -> int | None:
    with db_connect() as conn:
        try:
            cur = conn.execute("""INSERT INTO gm_events
                (session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at)
                VALUES(?,?,?,?,?,?,?,?)""",
                (session_id, event_type, actor, provenance,
                 json.dumps(payload, ensure_ascii=False), state_revision, idempotency_key, now_iso()))
            return cur.lastrowid
        except sqlite3.IntegrityError:
            if idempotency_key:
                row = conn.execute("SELECT id FROM gm_events WHERE idempotency_key=?", (idempotency_key,)).fetchone()
                return int(row["id"]) if row else None
            raise


def get_session_state(session: dict[str, Any]) -> dict[str, Any]:
    try:
        state = json.loads(session.get("state_json") or "{}")
        return state if isinstance(state, dict) else {}
    except (TypeError, json.JSONDecodeError):
        return {}


def _world_fact_items(raw: Any) -> list[tuple[str, Any, str]]:
    if isinstance(raw, dict):
        entries = raw.items()
    elif isinstance(raw, list):
        entries = enumerate(raw, start=1)
    elif raw is None:
        return []
    else:
        entries = [("1", raw)]
    return [(str(key), value, (str(key) + " " + (
        value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    )).casefold()) for key, value in entries]


def _world_fact_reference(key: str, value: Any, successors: dict[str, list[str]],
                          *, full: bool = False) -> dict[str, Any]:
    chars = len(value) if isinstance(value, str) else len(json.dumps(value, ensure_ascii=False))
    result = {"key": key}
    if key in successors:
        result["superseded_by"] = successors[key]
    if full or chars <= 800:
        result["value"] = value
    else:
        result.update(chars=chars, read_with="inspect_session.fact_key")
    return result


def _world_fact_successors(items: list[tuple[str, Any, str]]) -> dict[str, list[str]]:
    by_key = {key: value for key, value, _ in items}
    previous = {}
    for key, value, _ in items:
        if not isinstance(value, dict):
            continue
        older = value.get("supersedes")
        if not isinstance(older, str) or older == key or older not in by_key:
            continue
        old_value = by_key[older]
        old_entity = old_value.get("entity_id") if isinstance(old_value, dict) else None
        if old_entity and value.get("entity_id") and old_entity != value["entity_id"]:
            continue
        previous[key] = older
    checked = set()
    cyclic = set()
    for key in previous:
        chain = set()
        current = key
        while current in previous and current not in checked and current not in chain:
            chain.add(current)
            current = previous[current]
        if current in chain:
            cyclic.add(current)
            older = previous[current]
            while older != current:
                cyclic.add(older)
                older = previous[older]
        checked.update(chain)
    # Invalid cyclic links leave the affected facts independently retrievable.
    successors = {}
    for newer, older in previous.items():
        if newer not in cyclic and older not in cyclic:
            successors.setdefault(older, []).append(newer)
    return successors


def _world_fact_names(binding: dict[str, Any], items: list[tuple[str, Any, str]]) -> dict[str, set[str]]:
    names = {}
    campaign_id = binding.get("campaign_id")
    if isinstance(campaign_id, str) and campaign_id and campaign_id not in {".", ".."} and not re.search(r"[/\\:]", campaign_id):
        try:
            root = _campaign_root().resolve()
            folder = (root / campaign_id).resolve()
            if folder == root or not folder.is_relative_to(root):
                raise ValueError("Invalid Campaign folder")
            manifest = _safe_campaign_source(folder, "PREFLIGHT_RUNTIME_MANIFEST.json")
            data = json.loads(manifest.read_bytes())
            if isinstance(data, dict) and data.get("campaign_id") == campaign_id:
                names = {key: {name.strip().casefold() for name in (key, entry["name"], *entry["aliases"])}
                         for key, entry in _live_campaign_entries(data).items()}
        except (OSError, ValueError):
            pass
    for _, value, _ in items:
        entity_id = value.get("entity_id") if isinstance(value, dict) else None
        if isinstance(entity_id, str) and entity_id:
            entity_names = names.setdefault(entity_id, {entity_id.casefold()})
            aliases = value.get("aliases")
            if isinstance(aliases, list):
                entity_names.update(alias.strip().casefold() for alias in aliases if isinstance(alias, str) and alias.strip())
    return names


def _matched_world_fact_names(names: dict[str, set[str]], query: str) -> dict[str, set[str]]:
    owners: dict[str, set[str]] = {}
    for entity_id, aliases in names.items():
        for alias in aliases:
            owners.setdefault(alias, set()).add(entity_id)
    matched = {}
    for alias, ids in owners.items():
        if len(ids) != 1:
            continue
        pattern = r"(?<![a-z0-9_.-])" + re.escape(alias) + r"(?![a-z0-9_.-])" if alias.isascii() else re.escape(alias)
        if re.search(pattern, query):
            entity_id = next(iter(ids))
            matched[entity_id] = {name for name in names[entity_id] if owners[name] == {entity_id}}
    return matched


def _world_fact_entity_match(value: Any, text: str, matched: dict[str, set[str]]) -> bool:
    entity_id = value.get("entity_id") if isinstance(value, dict) else None
    if isinstance(entity_id, str) and entity_id:
        return entity_id in matched
    return any(name in text for aliases in matched.values() for name in aliases)


def _runtime_fact_records(state: dict[str, Any]) -> Any:
    legacy = state.get("world_facts")
    world = state.get(campaign_world.STATE_KEY)
    locations = state.get(scene_continuity.STATE_KEY)
    if not world and not locations:
        return legacy
    records = {key: value for key, value, _ in _world_fact_items(legacy)}
    locations = scene_continuity.last_locations(state)
    for npc_id, location in locations.items():
        records[f"campaign_world.npcs.{npc_id}"] = {"entity_id": npc_id, "last_confirmed_location": location}
    for key, item in campaign_world.records(world or {}):
        if key.startswith("npcs."):
            npc_id = key.removeprefix("npcs.")
            item = {**item, "entity_id": npc_id, "aliases": [item["name"]]}
            if npc_id in locations:
                item["last_confirmed_location"] = locations[npc_id]
        records["campaign_world." + key] = item
    return records


def _world_facts_for_turn(raw: Any, query: str, anchors: list[str],
                          binding: dict[str, Any]) -> dict[str, Any]:
    items = _world_fact_items(raw)
    successors = _world_fact_successors(items)
    names = _world_fact_names(binding, items)
    query = query[:500].casefold()
    matched_names = _matched_world_fact_names(names, query)
    words = re.findall(r"[a-z0-9_.-]{3,}|[\u3400-\u9fff]{2,}", query)
    terms = {word for word in words if word.isascii() or len(word) == 2}
    terms.update(word[i:i + 3] for word in words if not word.isascii() for i in range(len(word) - 2))
    anchor_terms = {anchor.casefold() for anchor in anchors if isinstance(anchor, str) and len(anchor) >= 2}
    scored = []
    eligible = []
    for index, (key, value, text) in enumerate(items):
        if key in successors:
            continue
        eligible.append(index)
        score = sum(3 for term in anchor_terms if term in text) + sum(term in text for term in terms)
        if _world_fact_entity_match(value, text, matched_names):
            score += 8
        if score:
            scored.append((score, index))
    chosen = [index for _, index in sorted(scored, reverse=True)[:4]]
    chosen += [index for index in eligible[-2:] if index not in chosen]
    return {"total": len(items), "selected": [_world_fact_reference(*items[index][:2], successors) for index in chosen],
            "lookup": "inspect_session: fact_query 查名称、别名或关键词，fact_key 读原记录。带 superseded_by 的记录用于追溯。"}


def _local_system_brief(relative: str, label: str,
                        sections: tuple[str, ...] = ("## 运行摘编",)) -> tuple[str, list[dict[str, Any]]]:
    root = GM_WORKBENCH_PATH.resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        return "", []
    stat = path.stat()
    key = ("system_brief", label, sections, str(path), stat.st_mtime_ns, stat.st_size)
    cached = GM_SOURCE_CACHE.get(key)
    if cached is not None:
        return cached
    raw = path.read_text(encoding="utf-8")
    brief = _extract_markdown_sections(raw, sections, exact=True)
    if not brief:
        return "", []
    value = f"\n\n===== {label}（{relative}）=====\n{brief}", [{
        "name": label, "path": relative, "chars": len(brief), "loaded": True, "source": "local",
        "sections": [section for section in sections if section in brief.splitlines()],
        "truncated": False, "excerpt_only": True,
        "revision": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
    }]
    if len(GM_SOURCE_CACHE) >= 32:
        GM_SOURCE_CACHE.clear()
    GM_SOURCE_CACHE[key] = value
    return value


def _read_daggerheart_context_sources(system_folder: str, route_kind: str = "roll") -> tuple[str, list[dict[str, Any]]]:
    files = {label: f"Systems/{system_folder}/{path}" for label, path in DAGGERHEART_CONTEXT_FILES.items()}
    paths = [GM_WORKBENCH_PATH / relative for relative in files.values()]
    missing = [relative for relative, path in zip(files.values(), paths) if not path.is_file()]
    if missing:
        raise HTTPException(status_code=503, detail="Daggerheart 权威规则文件缺失：" + ", ".join(missing))
    signature = (route_kind, tuple((str(path.resolve()), path.stat().st_mtime_ns, path.stat().st_size) for path in paths))
    cached = DAGGERHEART_CONTEXT_CACHE.get(signature)
    if cached is not None:
        return cached
    selectors = {
        "roll": {
            "Daggerheart Roll Runtime 规则流程": ("## 0.", "## 2.", "## 3.", "## 4.", "## 5.", "## 6.", "## 7."),
            "Daggerheart 快速路径": ("## 2.", "## 7."),
        },
        "resource": {
            "Daggerheart Roll Runtime 规则流程": ("## 7.",),
            "Daggerheart 快速路径": ("## 2.", "## 3.", "## 7."),
        },
        "general": {
            "Daggerheart Roll Runtime 规则流程": ("## 0.", "## 1.", "## 9.", "## 10.", "## 11."),
            "Daggerheart 快速路径": ("## 2.", "## 3."),
        },
    }
    chosen_selectors = selectors.get(route_kind, selectors["roll"])
    sections = []
    sources = []
    for (label, relative), path in zip(files.items(), paths):
        raw = path.read_text(encoding="utf-8")
        revision = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        brief = _extract_markdown_sections(raw, (RUNTIME_BRIEF_HEADING,), exact=True)
        heading = {"resource": "### 资源与事务", "general": "### 版本与例外"}.get(route_kind, "### 常规裁定")
        chosen = _extract_markdown_sections(brief, (heading,), exact=True)
        if not chosen:
            chosen = _extract_markdown_sections(raw, chosen_selectors[label])
        if not chosen:
            raise HTTPException(status_code=503, detail=f"Daggerheart 本轮所需规则章节未找到：{relative}")
        sections.append(f"===== {label} | {relative} | SHA256 {revision} =====\n{chosen}")
        sources.append({"name": label, "path": relative, "revision": revision, "chars": len(chosen),
                        "sections": [line.strip() for line in chosen.splitlines() if line.startswith("#")],
                        "loaded": True, "truncated": False, "excerpt_only": True,
                        "reason": f"按本轮 {route_kind} 规则任务选择章节，精确条件可继续查原文"})
    value = ("\n\n".join(sections), sources)
    DAGGERHEART_CONTEXT_CACHE[signature] = value
    return value


CAMPAIGN_DOC_SUFFIXES = {".md", ".txt", ".yaml", ".yml", ".json"}
TEST_DIAGNOSTIC_SEPARATOR = "\n\n---\n\n### 测试诊断"


def _campaign_root() -> Path:
    """Resolve Campaigns independently from the GM Training root."""
    seeds = [GM_WORKBENCH_PATH, GM_WORKBENCH_CONFIGURED_PATH,
             APP_ROOT / "knowledge", APP_ROOT / "Trpg-gm-workbench"]
    seen: set[str] = set()
    for seed in seeds:
        try:
            seed = seed.resolve()
        except OSError:
            continue
        key = str(seed).casefold()
        if key in seen:
            continue
        seen.add(key)
        direct = seed / "Campaigns"
        if direct.is_dir():
            return direct
        if seed.is_dir():
            try:
                for found in seed.rglob("Campaigns"):
                    if any(part in {".git", ".venv", "venv", "__pycache__", "node_modules"} for part in found.parts):
                        continue
                    if found.is_dir():
                        return found
            except OSError:
                pass
    return GM_WORKBENCH_PATH / "Campaigns"


def _safe_campaign_source(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative.strip() or len(relative) > 240:
        raise ValueError("Campaign source path must be a non-empty relative path")
    normalized = relative.strip().replace("\\", "/")
    if normalized.startswith("source/"):
        manifest_path = _safe_campaign_source(root, "PREFLIGHT_RUNTIME_MANIFEST.json")
        return campaign_sources.mounted_source(root, normalized, json.loads(manifest_path.read_text(encoding="utf-8")))
    candidate = (root / normalized).resolve()
    root = root.resolve()
    if not candidate.is_relative_to(root) or not candidate.is_file():
        raise ValueError("Campaign source is missing or outside the bound Campaign: " + relative)
    return candidate


def _load_system_preflight_adapter(system_id: str, relative: str):
    if not isinstance(system_id, str) or not system_id.strip():
        raise ValueError("Campaign Manifest must declare system_id")
    if not isinstance(relative, str) or not relative.strip():
        raise ValueError("Campaign Manifest must declare system_adapter")
    root = GM_WORKBENCH_PATH.resolve()
    adapter_relative = Path(relative.replace("\\", "/"))
    if adapter_relative.is_absolute() or len(adapter_relative.parts) < 3 or adapter_relative.parts[0] != "Systems" or ".." in adapter_relative.parts:
        raise ValueError("system_adapter must be a relative path inside Systems/<system>/")
    system_root = (root / adapter_relative.parts[0] / adapter_relative.parts[1]).resolve()
    candidate = (root / adapter_relative).resolve()
    if not candidate.is_relative_to(system_root) or candidate.suffix.lower() != ".py" or not candidate.is_file():
        raise ValueError("Declared system adapter must be a Python file inside the bound Systems directory")
    key = hashlib.sha256(
        (str(candidate) + ":" + str(candidate.stat().st_mtime_ns) + ":" + str(candidate.stat().st_size)).encode()
    ).hexdigest()[:16]
    module_name = "_trpg_preflight_adapter_" + key
    module = sys.modules.get(module_name)
    if module is None:
        spec = importlib.util.spec_from_file_location(module_name, candidate)
        if spec is None or spec.loader is None:
            raise ValueError("Cannot load system preflight adapter: " + relative)
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            sys.modules.pop(module_name, None)
            raise
    if getattr(module, "SYSTEM_ID", None) != system_id:
        raise ValueError(
            "System adapter identity mismatch: manifest=" + system_id +
            ", adapter=" + str(getattr(module, "SYSTEM_ID", None))
        )
    module.__dict__["_TRPG_SYSTEM_ROOT"] = str(system_root)
    return module, candidate


def _parse_system_binding(text: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in str(text).splitlines():
        match = (re.match(r"^\s*(?:-\s*)?([A-Za-z0-9_]+)\s*:\s*(.*?)\s*$", line)
                 or re.match(r"^\s*\|\s*([A-Za-z0-9_]+)\s*\|\s*([^|]*?)\s*\|\s*$", line))
        if match:
            result[match.group(1)] = match.group(2).strip().strip(chr(96) + "\"'")
    return result


def _campaign_adapter_validation_errors(root: Path, manifest: dict[str, Any],
                                        checkpoint: dict[str, Any] | None,
                                        file_contents: dict[str, str]) -> list[str]:
    adapter = manifest.get("campaign_adapter") or {}
    errors: list[str] = []
    if not isinstance(adapter, dict):
        return ["campaign_adapter must be a JSON object"]
    requirements = adapter.get("checkpoint_requirements") or {}
    if requirements and checkpoint is None:
        errors.append("Campaign checkpoint requirements cannot be checked because the checkpoint is unavailable")
    if checkpoint is not None:
        checkpoint_binding = checkpoint.get("binding") or {}
        runtime = checkpoint.get("runtime_state") or {}
        checks = (
            ("character_bindings", set((checkpoint_binding.get("character_bindings") or {}).keys()), "Runtime character bindings"),
            ("characters", set((runtime.get("characters") or {}).keys()), "Runtime character resources"),
            ("damage_targets", set((runtime.get("damage_targets") or {}).keys()), "Runtime damage targets"),
        )
        for key, actual, label in checks:
            missing = sorted(set(requirements.get(key, []) or []) - actual)
            if missing:
                errors.append(label + " missing Campaign-declared IDs: " + ", ".join(missing))
    runtime_bindings = manifest.get("runtime_character_bindings") or {}
    for character_id in adapter.get("required_runtime_character_bindings", []) or []:
        entry = runtime_bindings.get(character_id) or {}
        if not entry.get("runtime_character_id") or not entry.get("sheet_id"):
            errors.append("Campaign Runtime character binding is incomplete: " + str(character_id))
    for assertion in adapter.get("file_assertions", []) or []:
        if not isinstance(assertion, dict):
            errors.append("Campaign file_assertions entries must be objects")
            continue
        relative = str(assertion.get("path") or "")
        try:
            content = file_contents.get(relative)
            if content is None:
                content = _safe_campaign_source(root, relative).read_text(encoding="utf-8")
                file_contents[relative] = content
        except Exception as exc:
            errors.append("Campaign assertion source unavailable (" + relative + "): " + str(exc))
            continue
        for marker in assertion.get("contains_all", []) or []:
            if str(marker) not in content:
                errors.append("Campaign assertion failed: " + relative + " is missing marker " + repr(marker))
        for pattern in assertion.get("regex_all", []) or []:
            try:
                matched = re.search(str(pattern), content, flags=re.MULTILINE | re.IGNORECASE)
            except re.error as exc:
                errors.append("Campaign assertion has invalid regex for " + relative + ": " + str(exc))
                continue
            if not matched:
                errors.append("Campaign assertion failed: " + relative + " does not match " + repr(pattern))
    return errors


def _load_system_gm_preflight_sources(adapter_module) -> tuple[str, list[dict[str, Any]]]:
    blocks, sources = [], []
    system_root = Path(adapter_module.__dict__.get("_TRPG_SYSTEM_ROOT", "")).resolve()
    if not system_root.is_dir():
        raise ValueError("System adapter has no resolved Systems/<system>/ root")
    for entry in getattr(adapter_module, "GM_PREFLIGHT_SOURCES", []) or []:
        relative = str(entry.get("path") or "")
        candidate = (GM_WORKBENCH_PATH / relative).resolve()
        if not candidate.is_relative_to(system_root) or not candidate.is_file():
            if entry.get("required", True):
                raise ValueError("Required system GM Preflight source unavailable: " + relative)
            sources.append({"path": relative, "name": entry.get("purpose", relative), "loaded": False,
                            "truncated": False, "reason": "optional system GM Preflight source unavailable"})
            continue
        raw = candidate.read_text(encoding="utf-8")
        sections = entry.get("sections") or []
        chosen = _extract_markdown_sections(raw, tuple(sections), exact=True) if sections else raw
        if not chosen.strip():
            raise ValueError("System GM Preflight source is empty: " + relative)
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        blocks.append("\n\n===== SYSTEM GM PREFLIGHT SOURCE: " + relative + " =====\n" + chosen)
        sources.append({"path": relative, "name": entry.get("purpose", relative), "chars": len(chosen),
                        "revision": digest, "loaded": True, "truncated": False,
                        "sections": [line.rstrip() for line in chosen.splitlines() if line.startswith("#")]})
    return "".join(blocks), sources


def _campaign_preflight_entries(adapter: dict[str, Any], binding: dict[str, Any]) -> list:
    if binding.get("status") == "active" and "gm_preflight_resume_read" in adapter:
        return adapter["gm_preflight_resume_read"]
    return adapter.get("gm_preflight_read") or []


def _latest_campaign_handoff(session_id: str, campaign_id: str) -> dict[str, Any] | None:
    with db_connect() as conn:
        row = conn.execute(
            "SELECT payload_json FROM gm_events WHERE session_id=? "
            "AND event_type IN ('campaign_session_saved','campaign_session_continued') "
            "AND id>COALESCE((SELECT MAX(id) FROM gm_events WHERE session_id=? AND event_type='campaign_bound'),0) "
            "ORDER BY id DESC LIMIT 1", (session_id, session_id),
        ).fetchone()
    if row:
        payload = json.loads(row["payload_json"])
        if payload.get("campaign_id") == campaign_id:
            return payload
    return None


def _load_campaign_gm_preflight_sources(session_id: str) -> tuple[str, list[dict[str, Any]]]:
    with db_connect() as conn:
        row = conn.execute("SELECT binding_json FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    if not row:
        raise ValueError("GM Session disappeared during GM Preflight context assembly")
    binding = json.loads(row["binding_json"] or "{}")
    campaign_id = str(binding.get("campaign_id") or "")
    campaign_root = _campaign_root().resolve()
    root = (campaign_root / campaign_id).resolve()
    if not root.is_relative_to(campaign_root) or root == campaign_root:
        raise ValueError("Bound Campaign directory is invalid")
    manifest = json.loads(_safe_campaign_source(root, "PREFLIGHT_RUNTIME_MANIFEST.json").read_text(encoding="utf-8"))
    adapter = manifest.get("campaign_adapter") or {}
    blocks, sources = [], []
    for entry in _campaign_preflight_entries(adapter, binding):
        if not isinstance(entry, dict):
            raise ValueError("campaign_adapter.gm_preflight_read entries must be objects")
        relative = str(entry.get("path") or "")
        try:
            result = _read_bound_campaign_source(
                session_id, relative, section=entry.get("section"), sections=tuple(entry.get("sections") or ()),
                access_mode="gm_preflight",
            )
        except Exception as exc:
            if entry.get("required", True):
                raise ValueError("Required Campaign GM Preflight source unavailable (" + relative + "): " + str(exc)) from exc
            sources.append({"path": relative, "name": entry.get("purpose", relative), "loaded": False,
                            "truncated": False, "reason": str(exc)})
            continue
        threshold = entry.get("max_chars")
        if type(threshold) is int and threshold > 0:
            _warn_gm_context_size("preflight_campaign_source", result["chars"], threshold, session_id=session_id)
        visibility = str(entry.get("visibility") or "GM_ONLY")
        header = "\n\n===== CAMPAIGN GM PREFLIGHT SOURCE [" + visibility + "]: " + result["path"] + " =====\n"
        header += "用途：" + str(entry.get("purpose") or "当前战役准备资料") + "\n"
        blocks.append(header + result["excerpt"])
        sources.append({"path": result["path"], "name": entry.get("purpose", relative),
                        "chars": len(result["excerpt"]), "revision": result["sha256"],
                        "loaded": True, "truncated": result["truncated"],
                        "sections": [line.rstrip() for line in result["excerpt"].splitlines() if line.startswith("#")]})
    return "".join(blocks), sources


def _gm_preflight_fingerprint(report: dict[str, Any]) -> dict[str, Any]:
    fingerprint = {
        "campaign_id": report.get("campaign_id"),
        "manifest_sha256": report.get("manifest_sha256"),
        "checkpoint_sha256": report.get("checkpoint_sha256"),
        "system_adapter_sha256": report.get("system_adapter_sha256"),
        "gm_core_source_hashes": report.get("gm_core_source_hashes") or {},
        "session_state_revision": report.get("session_state_revision"),
        "gm_preflight_source_hashes": report.get("gm_preflight_source_hashes") or {},
    }
    if "live_source_hashes" in report:
        fingerprint["live_source_hashes"] = report["live_source_hashes"]
    if report.get("lookup_source_hashes"):
        fingerprint["lookup_source_hashes"] = report["lookup_source_hashes"]
    return fingerprint


def _record_gm_preflight_result(session_id: str, arguments: dict[str, Any], request_key: str = "") -> dict[str, Any]:
    allowed = {"status", "summary", "known_limits"}
    if set(arguments) - allowed:
        raise ValueError("complete_gm_preflight received unknown arguments")
    status = str(arguments.get("status") or "").upper()
    if status not in {"READY", "READY_WITH_LIMITS", "BLOCKED"}:
        raise ValueError("GM Preflight status must be READY, READY_WITH_LIMITS or BLOCKED")
    summary = str(arguments.get("summary") or "").strip()
    if not summary or len(summary) > 2000:
        raise ValueError("GM Preflight summary must contain 1-2000 characters")
    limits = arguments.get("known_limits") or []
    if not isinstance(limits, list) or len(limits) > 20 or any(not isinstance(x, str) or len(x) > 300 for x in limits):
        raise ValueError("known_limits must be an array of up to 20 short strings")
    with db_connect() as conn:
        session_row = conn.execute(
            "SELECT mode,binding_json,scene_anchor FROM gm_sessions WHERE id=?", (session_id,)
        ).fetchone()
        latest = conn.execute(
            "SELECT event_type,payload_json FROM gm_events WHERE session_id=? "
            "AND event_type IN ('gm_preflight_started','gm_preflight_completed','gm_preflight_blocked') "
            "ORDER BY id DESC LIMIT 1", (session_id,)
        ).fetchone()
    if not session_row or session_row["mode"] != "campaign":
        raise ValueError("GM Preflight can only be completed for a bound Campaign Session")
    binding = json.loads(session_row["binding_json"] or "{}")
    if not latest or latest["event_type"] != "gm_preflight_started":
        raise ValueError("No current Engineering Preflight start event; run Preflight before completing GM preparation")
    try:
        started_fingerprint = json.loads(latest["payload_json"] or "{}")
    except json.JSONDecodeError as exc:
        raise ValueError("Engineering Preflight start receipt is invalid") from exc
    if (binding.get("status") == "active" or session_row["scene_anchor"]) and not started_fingerprint.get("resume_active"):
        raise ValueError("Active Campaign readiness requires an explicit continuation Preflight")

    report = _inspect_campaign_preflight(session_id)
    fingerprint = _gm_preflight_fingerprint(report)
    if any(started_fingerprint.get(key) != value for key, value in fingerprint.items()):
        raise ValueError("Campaign sources or Session state changed during GM Preflight; run Preflight again")
    blockers = _campaign_preflight_blockers(report)
    if blockers and status != "BLOCKED":
        raise ValueError("Engineering Preflight is no longer clear; GM cannot record readiness: " + "; ".join(blockers))
    event_type = "gm_preflight_completed" if status in {"READY", "READY_WITH_LIMITS"} else "gm_preflight_blocked"
    payload = {
        **_gm_preflight_fingerprint(report), "status": status, "summary": summary,
        "known_limits": limits, "engineering_preflight_status": "passed" if not blockers else "blocked",
    }
    event_id = append_gm_event(
        session_id, event_type, "gm", "ai_gm_preflight", payload,
        int(report.get("session_state_revision") or 0),
        idempotency_key=(request_key + ":gm_preflight_result") if request_key else None,
    )
    return {"recorded": True, "status": status, "event_id": event_id,
            "summary": summary, "known_limits": limits,
            "notice": "GM Preflight 结果已记录；尚未初始化活动资源，也未进入场景。"}


def _valid_gm_preflight_receipt(session_id: str, report: dict[str, Any]) -> tuple[bool, str | None]:
    with db_connect() as conn:
        row = conn.execute(
            "SELECT event_type,payload_json FROM gm_events WHERE session_id=? "
            "AND event_type IN ('gm_preflight_started','gm_preflight_completed','gm_preflight_blocked') "
            "ORDER BY id DESC LIMIT 1", (session_id,)
        ).fetchone()
    if not row or row["event_type"] != "gm_preflight_completed":
        return False, "尚无有效的 GM Preflight 完成回执；请先执行 Preflight。"
    try:
        payload = json.loads(row["payload_json"] or "{}")
    except json.JSONDecodeError:
        return False, "GM Preflight 回执无法解析；请重新执行 Preflight。"
    expected = _gm_preflight_fingerprint(report)
    if any(payload.get(key) != value for key, value in expected.items()):
        return False, "GM Preflight 所依据的战役资料、检查点或 Session 状态已变化；请重新执行 Preflight。"
    if payload.get("status") not in {"READY", "READY_WITH_LIMITS"}:
        return False, "GM Preflight 未达到可开场状态。"
    return True, None

def _campaign_system(folder: Path) -> tuple[str, str]:
    manifest = {}
    try:
        manifest = json.loads(_safe_campaign_source(folder, "PREFLIGHT_RUNTIME_MANIFEST.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError, HTTPException):
        pass
    if not isinstance(manifest, dict):
        manifest = {}
    adapter = manifest.get("campaign_adapter")
    binding_path = adapter.get("system_binding_path") if isinstance(adapter, dict) else None
    try:
        binding = _parse_system_binding(
            _safe_campaign_source(folder, str(binding_path or "SYSTEM_BINDING.md")).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError, HTTPException):
        binding = {}
    system_id = str(manifest.get("system_id") or binding.get("system_id") or "").strip()
    name = {"triangle_agency": "三角机构", "daggerheart": "匕首心",
            "blades_in_the_dark": "暗夜刀锋", "mothership": "母舰", "cairn": "石冢"}.get(system_id.lower())
    return system_id, name or binding.get("ruleset_name") or binding.get("ruleset") or system_id


def _campaign_catalog(root: Path) -> dict[str, str] | None:
    path = root / "CAMPAIGN_CATALOG.json"
    try:
        catalog = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(catalog, dict) or any(kind not in ("campaign", "test") for kind in catalog.values()):
            raise ValueError("invalid catalog entries")
        return catalog
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="战役目录清单无法读取，请检查 CAMPAIGN_CATALOG.json。") from exc


def _campaign_documents(folder: Path) -> list[Path]:
    root = folder.resolve()
    return sorted(path for path in folder.rglob("*")
                  if path.suffix.lower() in CAMPAIGN_DOC_SUFFIXES and path.is_file()
                  and not any(part.startswith(".") or part == "__pycache__"
                              for part in path.relative_to(folder).parts)
                  and path.resolve().is_relative_to(root))


def _discover_campaigns() -> list[dict[str, Any]]:
    root = _campaign_root()
    if not root.is_dir():
        return []
    catalog = _campaign_catalog(root)
    campaigns = []
    for folder in sorted(root.iterdir()):
        if (not folder.is_dir() or folder.name.startswith(".")
                or not folder.resolve().is_relative_to(root.resolve())
                or (catalog is not None and folder.name not in catalog)):
            continue
        readme = folder / "README.md"
        if not readme.is_file():
            continue
        try:
            raw = readme.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        title = next((line.lstrip("# ").strip() for line in raw.splitlines() if line.startswith("#")), folder.name)
        files = [path.relative_to(root.parent).as_posix() for path in _campaign_documents(folder)]
        system_id, system_name = _campaign_system(folder)
        campaigns.append({"id": folder.name, "title": title, "path": f"Campaigns/{folder.name}",
                          "system_id": system_id, "system_name": system_name,
                          "kind": catalog[folder.name] if catalog is not None else "campaign",
                          "file_count": len(files), "files": files[:80]})
    return campaigns


def _load_campaign_bundle(campaign_id: str, include_entries: bool = True) -> tuple[str, list[dict[str, Any]]]:
    if not campaign_id or "/" in campaign_id or "\\" in campaign_id or campaign_id in {".", ".."}:
        raise HTTPException(status_code=400, detail="Invalid campaign id")
    campaign_root = _campaign_root().resolve()
    workbench_root = campaign_root.parent
    folder = (campaign_root / campaign_id).resolve()
    if not folder.is_relative_to(campaign_root) or not folder.is_dir():
        raise HTTPException(status_code=404, detail="Campaign not found in local Workbench")
    # The preparation stage needs the two entry files. Active play uses the Session,
    # and can request a targeted read of Campaign documents when needed.
    entry_paths = {"README.md", "CAMPAIGN_STATE.md"} if include_entries else set()
    files = _campaign_documents(folder)
    files.sort(key=lambda x: (0 if str(x.relative_to(folder)).replace("\\", "/") in entry_paths else 1, str(x)))
    sections, sources, total = [], [], 0
    for path in files:
        rel_from_folder = str(path.relative_to(folder)).replace("\\", "/")
        rel = str(path.relative_to(workbench_root)).replace("\\", "/")
        if rel_from_folder not in entry_paths:
            sources.append({"path": rel, "loaded": False, "reason": "按需读取；尚未打开文件正文"})
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise HTTPException(status_code=503, detail=f"Campaign file cannot be read: {path.name}: {exc}")
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        sections.append(f"===== CAMPAIGN SOURCE: {rel} | SHA256 {digest} =====\n{raw}")
        sources.append({"path": rel, "loaded": True, "chars": len(raw),
                        "revision": digest, "truncated": False})
        total += len(raw)
    _warn_gm_context_size("campaign_entries", total, GM_CAMPAIGN_CONTEXT_MAX_CHARS)
    if include_entries and not any(x["loaded"] and x["path"].endswith("/README.md") for x in sources):
        raise HTTPException(status_code=503, detail="Campaign README.md is missing or unreadable")
    return "\n\n".join(sections), sources

_HISTORY_SENTENCE_BREAK = re.compile(r'\n+|(?<=[。！？!?；;])(?![。！？!?；;”」』’])|(?<=\.)\s+')
_HISTORY_EVIDENCE = re.compile(
    r'["“”「」『』]|承诺|约定|答应|保证|条件|只有|除非|否则|前提|一旦|等到|未能|未完成|尚未|还没|'
    r'不能|不会|拒绝|否认|不准|不得|没有|证词|证据|线索|目击|传闻|声称|据说|告诉|低声道|说过|'
    r'发现|写着|藏在|交给|打开|锁上|回来|离开|到了|抵达|拿到|交还|正在|'
    r'裁定|检定|掷骰|成功|失败|获得|失去|消耗|受到|'
    r'\b(?:said|claimed|only if|unless|never|cannot|failed|promis\w*|evidence|clue|roll\w*)\b', re.I
)


def _shorten_narration(content: str, message_id: int, requested_savings: int,
                       *, preserve_distinct: bool = True) -> str:
    # Keep offsets into the original so surviving paragraphs and dialogue keep their formatting.
    boundaries = [0, *(match.end() for match in _HISTORY_SENTENCE_BREAK.finditer(content)), len(content)]
    boundaries = [offset for index, offset in enumerate(boundaries) if not index or offset != boundaries[index - 1]]
    last = len(boundaries) - 2
    if last < 2:
        return content
    protected = {0, last}
    quote_depth = 0
    ascii_quote = False
    seen_sentences = set()
    for number in range(last + 1):
        sentence = content[boundaries[number]:boundaries[number + 1]]
        canonical_text = sentence.strip()
        # Preserve each distinct beat before dropping a repetition. Wording alone cannot
        # tell whether an unquoted observation establishes geometry, a clue, or a mannerism.
        if preserve_distinct and canonical_text and canonical_text not in seen_sentences:
            protected.add(number)
            seen_sentences.add(canonical_text)
        if quote_depth or ascii_quote or _HISTORY_EVIDENCE.search(sentence):
            protected.update(range(max(0, number - 1), min(last, number + 1) + 1))
        quote_depth = max(0, quote_depth + sum(sentence.count(c) for c in "“「『")
                          - sum(sentence.count(c) for c in "”」』"))
        if sentence.count('"') % 2:
            ascii_quote = not ascii_quote

    label = f"［此前 GM 发言摘录 · 原消息 #{message_id}］\n"
    omission = "\n［中间叙述省略］\n"
    ordered = sorted(protected)
    gaps = [(start + 1, end) for start, end in zip(ordered, ordered[1:]) if end > start + 1]
    gaps.sort(key=lambda gap: boundaries[gap[1]] - boundaries[gap[0]], reverse=True)
    remaining = requested_savings + len(label)
    cuts = []
    for start, end in gaps:
        if remaining <= 0:
            break
        start_offset = boundaries[start]
        end_limit = start_offset + len(omission) + remaining
        # Pick a sentence boundary that can meet the target without a large extra cut.
        cut = bisect_right(boundaries, end_limit, start + 1, end + 1) - 1
        if cut < end and boundaries[cut + 1] <= end_limit + 64:
            cut += 1
        removed = boundaries[cut] - start_offset - len(omission)
        if removed > 0:
            cuts.append((start_offset, boundaries[cut]))
            remaining -= removed
    if requested_savings - remaining < min(requested_savings, 64):
        return content
    pieces = [label]
    cursor = 0
    for start, end in sorted(cuts):
        pieces.extend((content[cursor:start], omission))
        cursor = end
    pieces.append(content[cursor:])
    return "".join(pieces)


def _compact_recent_dialogue(recent: list[dict[str, Any]], sources: list[dict[str, Any]],
                             session: dict[str, Any]) -> tuple[list[dict[str, Any]], list[int]]:
    """Fit retrievable history around the full current turn."""
    remaining = sum(len(item["content"]) for item in recent) - GM_RECENT_CONTEXT_MAX_CHARS
    if remaining <= 0 or not sources or not sources[-1].get("message_id"):
        return recent, []
    with db_connect() as conn:
        after_id, after_timestamp = _history_scope(conn, session)
    through_id = sources[-1]["message_id"]
    history = {
        index: source["message_id"]
        for index, (item, source) in enumerate(zip(recent, sources))
        if item["role"] in ("assistant", "user")
        and after_id < (source.get("message_id") or 0) < through_id
        and source.get("created_at", "") > after_timestamp
    }
    compacted_ids = set()
    candidates = sorted(history, key=lambda index: -len(recent[index]["content"]))
    for index in candidates:
        if remaining <= 0:
            break
        item = recent[index]
        message_id = history[index]
        content = item["content"]
        if (item["role"] != "assistant" or len(content) < 1000
                or re.search(r"(?m)^\s*(?:```|~~~|\||[-*+]\s|\d+[.)]\s)", content)):
            continue
        excerpt = _shorten_narration(content, message_id, remaining)
        if len(content) - len(excerpt) < remaining:
            evidence_excerpt = _shorten_narration(content, message_id, remaining, preserve_distinct=False)
            excerpt = min(excerpt, evidence_excerpt, key=len)
        if excerpt != content:
            recent[index] = {**item, "content": excerpt}
            compacted_ids.add(message_id)
            remaining -= len(content) - len(excerpt)

    # Keep older player wording when possible. Dense quotes and structured replies
    # can be fetched intact by ID when there is no room for a sentence excerpt.
    by_role_and_age = sorted(history, key=lambda index: recent[index]["role"] == "user")
    for index in by_role_and_age:
        if remaining <= 0:
            break
        item = recent[index]
        message_id = history[index]
        reference = f"［历史消息 #{message_id} · 原文按需回查］"
        saved = len(item["content"]) - len(reference)
        if saved > 0:
            recent[index] = {**item, "content": reference}
            compacted_ids.add(message_id)
            remaining -= saved

    omitted = set()
    for index, source in enumerate(sources):
        if remaining <= 0:
            break
        if not (0 < (source.get("message_id") or 0) < through_id):
            continue
        omitted.add(index)
        if index in history:
            compacted_ids.add(history[index])
        remaining -= len(recent[index]["content"])
    return [item for index, item in enumerate(recent) if index not in omitted], sorted(compacted_ids)


def build_gm_context(conversation_id: str, messages: list[dict[str, Any]], *,
                     force_opening: bool = False,
                     history_has_older: bool = False,
                     include_combat_dispatch: bool = False) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    _resolve_workbench_path()
    session = ensure_gm_session(conversation_id)
    messages = [{**item, "content": _narration_only(item["content"])}
                if item.get("role") == "assistant" and isinstance(item.get("content"), str)
                else item for item in messages]
    last_user_text = _last_user_message_text(messages)
    preflight_only = session["mode"] == "campaign" and _is_simple_preflight_request(last_user_text)
    gm_bundle = ""
    sources: list[dict[str, Any]] = []
    workflow_only = preflight_only
    campaign_source_bundle = ""
    opening_path_hint = ""
    opening_section = ""
    system_rules_bundle = ""
    live_scene = None
    binding = json.loads(session["binding_json"] or "{}")
    system_id, binding_conflict = _resolve_session_system(session["mode"], binding)
    bound_system_id = None if binding_conflict else system_id
    context_route = _classify_context_route(messages, session["mode"], binding, bound_system_id)
    authoring = context_route["profile"] in AUTHORING_PROFILES or (
        session["mode"] == "sandbox" and binding.get("authoring_workflow") == "character_card"
    )
    state = get_session_state(session)
    system_scope = "GM Sandbox（测试桌）。本次没有绑定正式 Campaign、规则系统或模组。"
    campaign_status = binding.get("status", "preparation")
    live_play = (session["mode"] == "campaign" and binding.get("campaign_id") and campaign_status == "active"
                 and context_route["profile"] in LIVE_CAMPAIGN_PROFILES)
    opening_request = False
    if session["mode"] == "sandbox" and binding.get("test_mode") and binding.get("test_scenario") == "bridge_before_rain":
        scenario_root = "GM_Training/MICRO_SANDBOX_LAB/Scenarios/001_BRIDGE_BEFORE_RAIN"
        for filename, label in (("PLAYER_BRIEF.md", "小剧场《雨前过桥》玩家开场"),
                                ("GM_PREP.md", "小剧场《雨前过桥》主持资料")):
            relative = f"{scenario_root}/{filename}"
            try:
                scenario, origin = _read_source_text(relative)
            except RuntimeError as exc:
                raise HTTPException(503, "小剧场《雨前过桥》的本地资料未就绪。") from exc
            campaign_source_bundle += f"\n\n===== {label} =====\n{scenario}"
            sources.append({"name": label, "path": relative, "chars": len(scenario),
                            "source": origin, "loaded": True, "truncated": False})
    if session["mode"] == "campaign" and binding.get("campaign_id"):
        opening_request = (
            force_opening
            or (_explicit_start_authorized(messages) and campaign_status != "active")
            or (campaign_status == "active" and _is_opening_restart_request(last_user_text))
        )
        workflow_only = preflight_only or (
            _explicit_start_authorized(messages) and campaign_status != "active"
        )
        # Registered play already has exact source paths in the scene manifest.
        if not workflow_only and context_route["profile"] != "debug" and not authoring and not (
            live_play and state.get("campaign_play")
        ):
            campaign_bundle, campaign_sources = _load_campaign_bundle(
                binding["campaign_id"], include_entries=campaign_status != "active")
            if campaign_bundle:
                campaign_source_bundle = "\n\n===== 当前正式 Campaign 权威资料（只读）=====\n" + campaign_bundle
            current_openings = [item["path"].split("/", 2)[-1] for item in campaign_sources
                                if item["path"].endswith("_OPENING_GM_ONLY.md")]
            if not opening_request and len(current_openings) == 1:
                opening_path_hint = current_openings[0]
            sources += [{"name": x["path"], "path": x["path"], "chars": x.get("chars", 0),
                         "source": "local", "revision": x.get("revision"), "loaded": x.get("loaded", False),
                         "truncated": x.get("truncated", False), "reason": x.get("reason")}
                        for x in campaign_sources]
        elif context_route["profile"] == "debug":
            sources += [{"name": f"Campaign/{relative}", "path": relative, "chars": 0,
                         "source": "deferred", "loaded": False, "truncated": False,
                         "reason": "本轮是平台诊断，不依赖 Campaign 正式资料。"}
                        for relative in ("README.md", "CAMPAIGN_STATE.md")]
        if opening_request and not workflow_only and not authoring:
            try:
                opening_path, opening_text, opening_sha256, opening_headings = _load_campaign_opening_brief(binding["campaign_id"])
            except Exception as exc:
                raise HTTPException(status_code=503, detail=f"Campaign opening source could not be loaded; no upstream request was sent: {exc}") from exc
            opening_section = (
                f"\n\n===== 本轮正式开场主持资料（GM ONLY；仅供当前主持，不得原文展示） | {opening_path} | SHA256 {opening_sha256} =====\n"
                + opening_text
            )
            sources.append({"name": opening_path, "path": opening_path, "chars": len(opening_text),
                            "source": "local", "revision": opening_sha256, "loaded": True,
                            "truncated": False, "sections": opening_headings,
                            "load_reason": "manifest_opening_source"})

            campaign_root = (_campaign_root() / binding["campaign_id"]).resolve()
            manifest_path = _safe_campaign_source(campaign_root, "PREFLIGHT_RUNTIME_MANIFEST.json")
            start_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            campaign_adapter = start_manifest.get("campaign_adapter") or {}

            pc_profile = campaign_adapter.get("opening_pc_profile") or {}
            if pc_profile:
                pc_card = _read_bound_campaign_source(
                    session["id"], str(pc_profile.get("path") or ""),
                    section=pc_profile.get("section"),
                    sections=tuple(pc_profile.get("sections") or ()),
                    access_mode="opening",
                )
                if not pc_card["excerpt"]:
                    raise HTTPException(status_code=503, detail="Campaign PC opening profile is empty; no upstream request was sent.")
                opening_section += (
                    f"\n\n===== 本轮玩家角色运行资料（仅供 GM；不得替玩家决定行动） | {pc_card['path']} | SHA256 {pc_card['sha256']} =====\n"
                    + pc_card["excerpt"]
                )
                sources.append({"name": pc_card["path"], "path": pc_card["path"], "chars": len(pc_card["excerpt"]),
                                "source": "local", "revision": pc_card["sha256"], "loaded": True,
                                "truncated": pc_card["truncated"],
                                "sections": [line.rstrip() for line in pc_card["excerpt"].splitlines() if line.startswith("#")],
                                "load_reason": "campaign_manifest_opening_pc_profile"})

            for card_entry in campaign_adapter.get("opening_character_cards", []) or []:
                card_path = str(card_entry.get("path") or "")
                card_sections = tuple(card_entry.get("context_sections") or ("## 开场表演片段",))
                card = _read_bound_campaign_source(
                    session["id"], card_path, sections=card_sections,
                    access_mode="opening",
                )
                if not card["excerpt"]:
                    raise HTTPException(status_code=503, detail="Campaign opening character excerpt is empty: " + card_path)
                opening_section += (
                    f"\n\n===== 本场在场人物资料（仅供 GM） | {card['path']} | SHA256 {card['sha256']} =====\n"
                    + card["excerpt"]
                )
                sources.append({"name": card["path"], "path": card["path"], "chars": len(card["excerpt"]),
                                "source": "local", "revision": card["sha256"], "loaded": True,
                                "truncated": card["truncated"],
                                "sections": [line.rstrip() for line in card["excerpt"].splitlines() if line.startswith("#")],
                                "load_reason": "campaign_manifest_opening_character_card"})

        include_scene = "主 GM Skill（现场运行）" in context_route["selected_sources"]
        lookup_target = _explicit_campaign_lookup_target(last_user_text) if live_play else None
        if campaign_status == "active" and (include_scene or lookup_target):
            try:
                play_bundle, play_sources, live_scene = _load_campaign_play_context(
                    session["id"], binding["campaign_id"], location_path=opening_path_hint,
                    include_roll_profile=context_route.get("system_rules_kind") == "roll",
                    state=state, query=last_user_text, opening=opening_request,
                    include_scene=include_scene, lookup_target=lookup_target)
            except (OSError, ValueError) as exc:
                raise HTTPException(status_code=503, detail=f"当前战役的现场资料无法装配：{exc}") from exc
            campaign_source_bundle += play_bundle
            sources += play_sources
        if campaign_status == "active" and state.get("quick_resource_state"):
            phase_instruction = "Session 已通过显式开场授权并初始化活动 Quick Resource State；从当前场景继续，普通游玩不重复 Preflight。"
        else:
            phase_instruction = "当前处于 PREPARATION，尚未正式开场；完成必要 Preflight 后，只有玩家明确说‘开始’才初始化活动资源并进入场景。"
        system_scope = (f"正式战役：{binding.get('campaign_title', binding['campaign_id'])}。\n"
                        "Campaign 文件只读；活动 Quick Resource State 仅写入当前 GM Session。\n" + phase_instruction + "\n"
                        "战役资料确定既定事实，本桌进展确定当下局面；根据两者主持未预写的行动、感知和后果。"
                        "GM_ONLY 文件仅供主持，不得向玩家泄露其中的秘密或原文。"
                        "其他战役、草稿、旧版本不能覆盖当前战役 CANON。")
        if preflight_only:
            engineering_report = _inspect_campaign_preflight(session["id"])
            engineering_blockers = _campaign_preflight_blockers(engineering_report)
            if not engineering_blockers:
                campaign_prep, campaign_prep_sources = _load_campaign_gm_preflight_sources(session["id"])
                system_adapter, _adapter_path = _load_system_preflight_adapter(
                    str(engineering_report.get("system_id") or ""),
                    str(engineering_report.get("system_adapter_path") or ""),
                )
                system_prep, system_prep_sources = _load_system_gm_preflight_sources(system_adapter)
                campaign_source_bundle += "\n\n===== GM Preflight：本场会话所需的战役资料 =====\n" + campaign_prep
                system_rules_bundle += "\n\n===== GM Preflight：当前系统运行资料 =====\n" + system_prep
                sources += campaign_prep_sources + system_prep_sources
            system_scope = (
                "当前是开团第一步：通过 GM Preflight 快速初始化本场会话。确认本场主持职责、系统规则、"
                "战役 CANON、角色、知识边界、资源及运行限制。有独立模组时核对其已交付资料。"
                "新开场定位准备好的入口；续接定位最后实际呈现、已保存状态和待回应行动。"
                "服务端已核验绑定和必要文件。先判断已装配资料能否支持本场开局。只查会改变就绪结论的具体缺口，"
                "优先使用给出的文件路径和章节。完整人物卡和完整规则书留到实际触发时核对。"
                "续接时核对已保存的进展与当前状态，候选方向留待玩家选择。"
                "形成判断后立即调用 complete_gm_preflight。可继续但有待核细节时提交 READY_WITH_LIMITS，"
                "关键依赖缺失时提交 BLOCKED。summary 和 known_limits 会直接显示给玩家，只填写可公开的简报与限制。"
                "本阶段不初始化资源、不呈现场景、不推进剧情，也不代表玩家已授权开始。"
            )
        if preflight_only and campaign_status == "active":
            handoff = _latest_campaign_handoff(session["id"], binding["campaign_id"])
            if handoff:
                campaign_source_bundle += (
                    "\n\n===== 上次 Session 交接（线索与候选需核对） =====\n"
                    + json.dumps({key: handoff[key] for key in (
                        "confirmed_progress", "pending_actions", "possible_directions", "retrieval_queries"
                    ) if key in handoff}, ensure_ascii=False, separators=(",", ":"))
                )
    if session["mode"] == "daggerheart_test" and binding.get("system_id") == "daggerheart":
        system_scope = ("Daggerheart /《匕首之心》Core Set，中文版 1.3；Hope & Fear 扩展关闭。"
                        "当前仅为隔离的合成测试桌，不是正式 Campaign，不得引用或修改正式人物卡与战役 CANON。"
                        "遵循已装配的 Daggerheart 规则流程与快速路径；普通检定默认不调用 Python Runtime，"
                        "仅在明确 Runtime 例外时由服务端适配器执行。测试人物 test_pc 是合成夹具，不代表真实人物。")
    system_folder = _registered_system_folder(bound_system_id, runtime=True)
    bound_system_key = _system_id_key(bound_system_id)
    task_system_id = None
    system_selection_warning = None
    if context_route["profile"] in AUTHORING_PROFILES:
        mentioned = _mentioned_systems(last_user_text)
        if len(mentioned) > 1:
            system_selection_warning = "本轮提到多个系统，请先确认要采用的系统和规则版本。"
        elif mentioned and bound_system_id and _system_id_key(next(iter(mentioned))) != bound_system_key:
            system_selection_warning = "本轮指定的系统与现有绑定冲突，请先确认任务范围。"
        elif mentioned and not bound_system_id and not binding_conflict and session["mode"] == "sandbox":
            task_system_id = next(iter(mentioned))
    authoring_system = bound_system_id or task_system_id
    if system_selection_warning:
        system_scope = system_selection_warning
    elif authoring and authoring_system:
        authoring_folder = _registered_system_folder(authoring_system)
        authoring_records = []
        if authoring_folder:
            heading = AUTHORING_SECTIONS.get(context_route["profile"])
            if heading:
                system_workflow, authoring_records = _local_system_brief(
                    f"Systems/{authoring_folder}/AUTHORING.md", "当前系统桌外工作流", (heading,))
            else:
                system_workflow, authoring_records = _local_system_brief(
                    f"Systems/{authoring_folder}/Templates/CHARACTER_CARD_DISPLAY_STANDARD.md", "系统人物卡展示规范")
            system_rules_bundle += system_workflow
            sources += authoring_records
        ruleset = binding.get("ruleset_version")
        if session["mode"] == "campaign" and binding.get("campaign_id"):
            campaign_dir = _campaign_root().resolve() / binding["campaign_id"]
            ruleset = _campaign_rule_binding(campaign_dir, {}).get("ruleset_version") or ruleset
        system_scope = f"本次桌外任务使用 {authoring_system}。按请求或战役绑定核对适用版本、扩展与桌规。"
        if context_route["profile"] == "character_card" and binding.get("authoring_card_id"):
            with db_connect() as conn:
                card = conn.execute("SELECT name,kind,profile FROM character_cards WHERE id=? AND system_id=?",
                                    (binding["authoring_card_id"], bound_system_id)).fetchone()
            if card:
                system_scope += "\n人物卡池的最新静态卡（仅作资料），实时资源未同步：" + json.dumps(
                    dict(card), ensure_ascii=False)
            else:
                system_scope += "\n此人物卡目前不在规则卡池中。"
        authoring_campaign = binding.get("authoring_campaign_id")
        if authoring_campaign and session["mode"] == "sandbox":
            with db_connect() as conn:
                draft = conn.execute("SELECT title,summary FROM managed_campaigns WHERE id=? AND system_id=?",
                                     (authoring_campaign, bound_system_id)).fetchone()
                note = conn.execute("SELECT summary FROM campaign_management_notes WHERE campaign_id=?",
                                    (authoring_campaign,)).fetchone()
            campaign = draft or next((item for item in _discover_campaigns() if item["id"] == authoring_campaign
                                      and item["system_id"] == bound_system_id), None)
            if campaign:
                system_scope += "\n附带战役资料（供参考）： " + json.dumps(
                    {"title": campaign["title"], "summary": draft["summary"] if draft else note["summary"] if note else ""},
                    ensure_ascii=False,
                )
        if ruleset:
            system_scope += f" 已登记规则版本：{ruleset}。"
        if not authoring_records:
            system_scope += " 当前任务没有已装配的系统专属章节。保留依赖专属规则的待核项。"
    elif authoring:
        system_scope = "本次桌外任务没有已核验的系统绑定。可继续通用部分，涉及规则时先确认系统和版本。"
    needs_system_gm = preflight_only or (not workflow_only and (
        "主 GM Skill（现场运行）" in context_route["selected_sources"] or context_route["needs_system_rules"]
    ))
    if system_folder and needs_system_gm:
        skill_path = f"Systems/{system_folder}/GM_SKILL.md"
        if not any(source["path"] == skill_path and source["loaded"] for source in sources):
            system_gm, system_gm_sources = _local_system_brief(skill_path, "当前系统 GM Skill")
            system_rules_bundle += system_gm
            sources += system_gm_sources
    if context_route["needs_system_rules"] and not workflow_only:
        if system_folder and bound_system_key == "daggerheart":
            system_bundle, system_sources = _read_daggerheart_context_sources(
                system_folder, context_route.get("system_rules_kind") or "general")
            system_rules_bundle += "\n\n===== 本轮所需的已绑定 Daggerheart 规则摘编 =====\n" + system_bundle
            sources += system_sources
        elif system_folder and bound_system_key == "triangleagency":
            topics = _triangle_rule_topics(last_user_text)
            briefs = [("05_常规规则调用路由.md", (RUNTIME_BRIEF_HEADING,))]
            if "roll" in topics:
                briefs.append(("02_DICE_RESOLUTION_PROTOCOL.md", (
                    "### Default Failure", "### Ask the Agency", "## 基础 6d4 结果分流",
                )))
            if "qa" in topics:
                briefs.append(("01_基础规则与现场裁定.md", ("## 1. QA 必须匹配本次检定所用的素质",)))
            if "chaos" in topics:
                briefs.append(("03_CHAOS_RUNTIME_PROTOCOL.md", (RUNTIME_BRIEF_HEADING,)))
            if not topics:
                briefs.append(("01_基础规则与现场裁定.md", (RUNTIME_BRIEF_HEADING,)))
            for filename, sections in briefs:
                relative = f"Systems/{system_folder}/Rule_Reference/{filename}"
                loaded = {heading for source in sources if source.get("loaded") and source["path"] == relative
                          for heading in source.get("sections", ())}
                remaining = tuple(section for section in sections if section not in loaded)
                if remaining:
                    brief, records = _local_system_brief(relative, "当前系统规则速查", remaining)
                    system_rules_bundle += brief
                    sources += records
        elif system_folder and bound_system_key == "bladesinthedark" and "blades_checks" in context_route:
            path = f"Systems/{system_folder}/Rule_Reference/CHECK_QUICK_REFERENCE.md"
            loaded = {heading for source in sources if source.get("loaded") and source["path"] == path
                      for heading in source.get("sections", ())}
            remaining = tuple(section for section in context_route["blades_checks"] if section not in loaded)
            if remaining:
                brief, records = _local_system_brief(path, "暗夜刀锋检定速查", remaining)
                system_rules_bundle += brief
                sources += records
        elif system_folder and bound_system_key == "cairn" and context_route.get("cairn_check_sections"):
            path = f"Systems/{system_folder}/Rule_Reference/CHECK_QUICK_REFERENCE.md"
            loaded = {heading for source in sources if source.get("loaded") and source["path"] == path
                      for heading in source.get("sections", ())}
            sections = tuple(section for section in context_route["cairn_check_sections"] if section not in loaded)
            if sections:
                brief, records = _local_system_brief(path, "Cairn 2e 检定速查", sections)
                system_rules_bundle += brief
                sources += records
        elif system_folder and bound_system_key == "mothership":
            path = f"Systems/{system_folder}/Rule_Reference/CHECK_QUICK_REFERENCE.md"
            sections = ["## 运行摘编"]
            requested = {
                "## 属性检定与豁免": r"检定|豁免|掷骰|d100",
                "## 压力与惊恐": r"压力|惊恐|panic",
                "## 黑犬修理": r"修理|维修|灾难|故障",
            }
            sections.extend(section for section, pattern in requested.items()
                            if re.search(pattern, last_user_text, re.I))
            loaded = {heading for source in sources if source.get("loaded") and source["path"] == path
                      for heading in source.get("sections", ())}
            brief, records = _local_system_brief(path, "母舰检定速查", tuple(section for section in sections if section not in loaded))
            system_rules_bundle += brief
            sources += records
        else:
            relative = (f"Systems/{system_folder}/Rule_Reference/CORE_RULES_RUNTIME.md"
                        if system_folder else "当前绑定系统的规则目录")
            brief, records = _local_system_brief(relative, "当前系统核心规则") if system_folder else ("", [])
            system_rules_bundle += brief
            sources += records or [{"name": "当前系统核心规则", "path": relative, "chars": 0, "loaded": False,
                                    "source": "deferred", "truncated": False,
                                    "reason": "没有可自动装配的本地摘编。请核对已绑定系统与适用权限后定向补读。"}]
    elif system_folder and session["mode"] == "daggerheart_test" and binding.get("system_id") == "daggerheart":
        sources += [{"name": label, "path": f"Systems/{system_folder}/{relative}", "chars": 0, "source": "deferred",
                     "loaded": False, "truncated": False, "sections": [],
                     "reason": "本轮没有规则或资源裁定；系统规则章节保留为按需读取。"}
                    for label, relative in DAGGERHEART_CONTEXT_FILES.items()]
    state = get_session_state(session)
    system_state_projection = None
    if session["mode"] == "daggerheart_test" and binding.get("system_id") == "daggerheart":
        with db_connect() as conn:
            system_row = conn.execute("SELECT state_json,state_revision FROM gm_system_states WHERE session_id=? AND system_id='daggerheart'",
                                      (session["id"],)).fetchone()
        if system_row:
            raw_system_state = json.loads(system_row["state_json"] or "{}")
            system_state_projection = {"state_revision": system_row["state_revision"],
                                       "characters": raw_system_state.get("characters", {}),
                                       "gm": raw_system_state.get("gm", {}),
                                       "damage_targets": raw_system_state.get("damage_targets", {})}
    # Player-authored workspace notes are a private annotation layer, not GM knowledge.
    # Keep them in SQLite and archives, but never inject them into the model's Session state.
    context_state_projection = {key: value for key, value in state.items() if key != "player_notes"}
    context_state_projection.pop(scene_continuity.STATE_KEY, None)
    context_state_projection.pop(campaign_world.STATE_KEY, None)
    runtime_records = _runtime_fact_records(state)
    if runtime_records and not authoring:
        active_scene = state.get("campaign_play") or {}
        anchors = [source["name"] for source in sources if source.get("load_reason") in {
            "manifest_live_location_section", "manifest_live_cast_section",
        }]
        if isinstance(active_scene, dict):
            anchors.append(active_scene.get("scene_id"))
            if isinstance(active_scene.get("cast_ids"), list):
                anchors.extend(active_scene["cast_ids"])
        context_state_projection["world_facts"] = _world_facts_for_turn(
            runtime_records, _last_user_message_text(messages), anchors, binding if session["mode"] == "campaign" else {},
        )
        if state.get(campaign_world.STATE_KEY) or state.get(scene_continuity.STATE_KEY):
            context_state_projection["world_facts"]["campaign_world_roles"] = (
                "npcs 是当前人物状态，events 是已发生历史，consequences 的 resolved_by 为空表示待结算。"
                "检索到历史事件或备团内容时，以当前场景、在场名单、最近确认位置和更正记录为准。"
            )
    if live_play:
        quick_state = context_state_projection.get("quick_resource_state")
        if isinstance(quick_state, dict):
            projected_resources = {
                key: value for key, value in quick_state.items()
                if key not in {"campaign_id", "source_checkpoint_revision", "source_checkpoint_sha256",
                               "created_at", "opening_key", "combat_sleep", "damage_targets", "combat_battlefields"}
            }
            location = scene_continuity.location(state.get("campaign_play") or {})
            if sleepers := l3_combat.sleeping_targets(quick_state, location):
                projected_resources["sleeping_targets"] = sleepers
            if targets := l3_combat.known_targets(quick_state, location):
                projected_resources["registered_adversary_ids"] = targets
            if field := l3_combat.battlefield(quick_state, location):
                cast_ids = set((state.get("campaign_play") or {}).get("cast_ids", ()))
                projected_resources["battlefield"] = {
                    key: {**target, "reach": {npc: value for npc, value in target["reach"].items() if npc in cast_ids}}
                    for key, target in field.items()
                }
            characters = quick_state.get("characters")
            if isinstance(characters, dict):
                projected_resources["characters"] = {
                    character_id: {key: value for key, value in character.items()
                                   if key not in {"source_sheet_id", "source_revision"}}
                    if isinstance(character, dict) else character
                    for character_id, character in characters.items()
                }
            context_state_projection["quick_resource_state"] = projected_resources
    context_state = {
        "session_id": session["id"], "mode": session["mode"],
        "binding": {key: value for key, value in binding.items() if key != "sources"},
        "campaign_status": binding.get("status") if session["mode"] == "campaign" else None,
        "bound_system_id": bound_system_id,
        "scene_anchor": session["scene_anchor"], "state": context_state_projection,
        "system_state": system_state_projection,
        "state_revision": session["state_revision"],
        "summary_present": bool(session["summary_text"]),
    }
    system_prefix = (
        "你是本桌 TRPG GM。按本请求的实际 Session、运行摘编与绑定来源主持。"
        "用所见、所闻、人物言行和实际后果交付现场，后台步骤留在运行层。"
        "\n\n当前运行范围：" + system_scope + "\n"
        "正式开场和状态权限以服务器门禁与回执为准。只在本轮判断确有缺口时补读；"
        "把已经明确、互不依赖的补查集中在同一批工具调用。已知路径和章节就直接读；"
        "查询条件须由上一批结果确定时，再发起下一批。"
        "当前场景已建立的位置、视线、物件与人物判断直接沿用，适度补充与既定事实相符的寻常细节。"
        "掌握事实的边界随观察、接触和披露变化，来源不足时仅限制依赖它的判断。"
        "Sandbox 的变更提案需获批准并应用后才进入当前状态。"
    )
    if live_play:
        system_prefix = (
            "你是本桌 TRPG GM。按当前规则、运行摘编和已确认状态主持，接续已经发生的事。"
            "接住玩家的行动和观察，交代角色能感知的变化与后果，把实质决定留给玩家。"
            "NPC 依据各自所知、关系与当前事务行动；登离场后登记完整的在场名单。"
            "只补查会改变本轮判断的资料。路径明确就读相关章节，需要定位时先检索。"
            "复杂人物判断可交给 L3。会改变 NPC 所知或选项的证据先查，其余查证可与委派并行。接续人物已作出的选择，保留原有口吻。\n"
        )
        context_state = {
            "campaign_id": binding["campaign_id"], "system_id": bound_system_id,
            "scene_anchor": session["scene_anchor"], "state": context_state_projection,
            "state_revision": session["state_revision"],
        }
    if context_route["profile"] == "save_session":
        system_prefix = (
            "用户要保存本场。根据本桌已发生的事件、最近实际呈现和当前状态整理交接。"
            "如需还原较早的承诺、线索或待回应行动，用 inspect_session 查原话。"
            "把已确认进展、未决行动、可能方向和可用检索词填入 stage_session_handoff。"
            "保持秘密和候选方向在后台交接中。提交后由服务端显示保存回执，本轮暂停在当前进度。\n"
        )
    if authoring:
        system_prefix = (
            "当前任务是桌外工作。按本轮装配的 Skill 交付，"
            "只在任务需要时查绑定规则、原文或指定战役资料。"
            "候选、草稿和建卡选择保留在本次交付中，现场开局与状态更新留给运行流程。"
            "\n" + system_scope + "\n"
        )
    if binding_conflict:
        system_prefix += "\n" + binding_conflict + " 暂缓依赖系统规则的裁定，照常处理可独立确认的现场事实。\n"
    if re.search(r"表格|可视化|进度条|条形图|柱状图|时间线", _last_user_message_text(messages)):
        system_prefix += (
            "\n应玩家要求，可输出 Markdown 表格；需要图表时，用单独的 trpg-visual 代码围栏包裹 JSON。"
            '格式 {"type":"bar|progress|timeline","title":"标题","items":[{"label":"名称","value":2,"max":6}]}。'
            "type 选一个，bar 的 max 可省略，每项可加 detail，timeline 项仅需 label 和可选 detail。"
            "只使用本轮可确认的数据。"
        )
    state_block = "" if authoring else (
        "\n\n===== 当前 GM Session 状态（以服务端绑定记录为准）=====\n"
        + json.dumps(context_state, ensure_ascii=False, separators=(",", ":"))
    )
    route_block = ("" if live_play else "\n\n===== 本轮任务路由 =====\n"
                   f"类型：{context_route['profile']}\n"
                   f"选择理由：{context_route['reason']}\n")
    if any(s.get("load_reason") == "manifest_live_location_section" for s in sources):
        route_block += "\n沿用在场位置和已发生的变化。人物继续或调整原安排，依其判断。"
    elif opening_path_hint:
        route_block += (f"\n当前战役开场资料路径：{opening_path_hint}。"
                        "确需核对未装入的既定细节时，按具体章节补读。")
    if context_route.get("system_rules_kind") == "roll" and system_folder and bound_system_key == "daggerheart" and not workflow_only:
        route_block += ("\n常规检定直接用已装入规则、属性和相关经历。需要核对未覆盖的特例时，"
                        "优先按已知规则路径读具体章节；例如通用掷骰用 Systems/Daggerheart/Rule_Reference/CORE_RULES_RUNTIME.md。")
    normalized = responses_input(messages)
    if opening_section:
        # The canonical opening starts from its own facts, before any prior draft narration.
        normalized = normalized[-1:]
    # A single file may supply both the live scene and a separately requested chapter.
    loaded_sources = [item for item in sources if item["loaded"]]
    loaded_paths = {item["path"] for item in loaded_sources}
    sources = loaded_sources + list({
        item["path"]: item for item in sources if item["path"] not in loaded_paths
    }.values())
    recent = normalized[-GM_RECENT_MESSAGES:]
    original_recent_chars = sum(len(item["content"]) for item in recent)
    if not opening_section:
        recent, compacted_ids = _compact_recent_dialogue(recent, messages[-len(recent):], session)
    else:
        compacted_ids = []
    recent_chars = sum(len(item["content"]) for item in recent)
    _warn_gm_context_size("recent_dialogue", recent_chars, GM_RECENT_CONTEXT_MAX_CHARS, session_id=session["id"])
    if recent_chars < original_recent_chars:
        route_block += ("\n近期历史可能含摘录或消息索引。用 inspect_session 的 message_id 回查原文，"
                        "也可用 query 搜索未装入的发言。")
    prepared_block = ""
    explicit_lookup = any(item.get("load_reason") == "manifest_explicit_lookup" for item in sources)
    if live_play and not (opening_request or workflow_only or binding_conflict or explicit_lookup):
        existing_sections = {(item["path"], heading) for item in sources if item["loaded"]
                             for heading in item.get("sections", ())}
        whole_files = {item["path"] for item in sources if item["loaded"] and not item.get("sections")}
        for item in _retrieval_hits(session["id"], _last_user_message_text(messages)):
            ref = item.metadata
            if ref["path"] in whole_files or (ref["path"], ref["section"]) in existing_sections:
                continue
            prepared_block += (
                f"\n\n===== 本轮预选原文章节（仅供 GM，披露遵循本桌边界） | {ref['path']} | {ref['section']} =====\n"
                + item.excerpt
            )
            sources.append({**ref, "name": item.candidate.name, "sections": [ref["section"]],
                            "chars": len(item.excerpt), "loaded": True, "source": "local",
                            "load_reason": "background_retrieval"})
    mandatory_bundle = campaign_source_bundle + system_rules_bundle + opening_section + prepared_block
    # Preflight and the explicit start gate are workflow-only for Campaign loading,
    # but still receive the compact Session-Invariant fairness brief.
    if preflight_only:
        gm_selected_labels = set(GM_FILES)
    elif workflow_only:
        gm_selected_labels = {"GM Runtime Context", "公正裁决"}
    else:
        gm_selected_labels = set(context_route["selected_sources"])
    gm_bundle, gm_sources = _read_gm_sources(
        selected_labels=gm_selected_labels,
        route_reason=context_route["reason"], authoring=authoring,
    )
    sources += gm_sources
    gm_source_limit = GM_GM_SOURCE_MAX_CHARS or GM_CONTEXT_MAX_CHARS
    summary_text = str(session.get("summary_text") or "")
    summary_block = ""
    if summary_text and not opening_section and not authoring:
        summary_block = "\n\n===== 旧历史摘要（压缩索引，非权威事实来源）=====\n" + summary_text
    system_prompt = system_prefix + gm_bundle + route_block + mandatory_bundle + state_block + summary_block
    assembled_chars = len(system_prompt) + recent_chars
    _warn_gm_context_size("assembled_context", assembled_chars, GM_CONTEXT_MAX_CHARS, session_id=session["id"])
    result = [{"role": "system", "content": system_prompt}] + recent
    context_blocks = [
        {"name": "运行指令与 Session 状态", "priority": 100,
         "chars": len(system_prefix) + len(state_block), "loaded": True},
        {"name": "本轮任务路由", "priority": 105, "chars": len(route_block), "loaded": True},
        {"name": "Campaign 与人物资料", "priority": 100, "chars": len(campaign_source_bundle), "loaded": bool(campaign_source_bundle)},
        {"name": "系统规则资料", "priority": 110, "chars": len(system_rules_bundle), "loaded": bool(system_rules_bundle)},
        {"name": "本轮开场 GM_ONLY 资料", "priority": 120, "chars": len(opening_section), "loaded": bool(opening_section)},
        {"name": "后台预选资料", "priority": 85, "chars": len(prepared_block), "loaded": bool(prepared_block)},
        {"name": "GM 核心规范", "priority": 90, "chars": len(gm_bundle), "budget_chars": gm_source_limit,
         "soft_limit_chars": gm_source_limit,
         "protected": True, "compression_policy": "exact_no_truncation_no_summarization",
         "budget_mode": "warning_only", "loaded": bool(gm_bundle)},
        {"name": "近期对话", "priority": 80, "chars": recent_chars, "budget_chars": GM_RECENT_CONTEXT_MAX_CHARS,
         "loaded": bool(recent), "original_chars": original_recent_chars, "history_message_ids": compacted_ids},
        {"name": "历史摘要", "priority": 20, "chars": len(summary_block), "loaded": bool(summary_block)},
    ]
    inspector = {
        "conversation_id": conversation_id, "session_id": session["id"], "mode": session["mode"],
        "state_revision": session["state_revision"], "scene_anchor": session["scene_anchor"],
        "summary_present": bool(session["summary_text"]),
        "workflow_only_request": workflow_only,
        "campaign_check_available": live_play and bool((state.get("preflight_receipt") or {}).get("campaign_check")),
        "world_facts_available": bool(runtime_records) and not authoring,
        "context_route": {**context_route, "bound_system_id": bound_system_id,
                          **({"task_system_id": task_system_id} if task_system_id else {}),
                          **({"binding_conflict": binding_conflict} if binding_conflict else {})},
        "sources": sources, "source_chars": sum(x.get("chars", 0) for x in sources),
        "context_blocks": context_blocks,
        "recent_message_count": len(recent),
        "available_message_count": len(messages),
        "recent_message_chars": recent_chars,
        "assembled_prompt_chars": assembled_chars,
        "context_budget": {"total_chars": GM_CONTEXT_MAX_CHARS,
                           "gm_sources_chars": gm_source_limit,
                           "gm_sources_soft_limit_chars": gm_source_limit,
                           "gm_sources_loaded_chars": len(gm_bundle),
                           "gm_sources_budget_mode": "warning_only",
                           "gm_core_sources_protected": True,
                           "gm_core_sources_compression_policy": "exact_no_truncation_no_summarization",
                           "campaign_chars": GM_CAMPAIGN_CONTEXT_MAX_CHARS,
                           "recent_chars": GM_RECENT_CONTEXT_MAX_CHARS},
        "history_truncated": history_has_older or len(messages) > len(recent) or bool(compacted_ids),
        "history_has_older": history_has_older,
        "summary_kind": "deterministic_excerpt_not_canon" if session.get("summary_text") else None,
        "assembled_at": now_iso(),
    }
    if live_scene is not None:
        inspector["campaign_live_scene"] = live_scene
    if include_combat_dispatch and live_play and live_scene and not live_scene["opening"]:
        inspector["_combat_dispatch_prompt"] = (
            system_prefix + route_block + mandatory_bundle + state_block
            + "\n\n本次请求只调度已明确的战斗。依据最近对话、在场名单和规则计划本拍。"
            "能确定时同批提交计划和人物交接，并给出玩家已能感知的场景首段。"
            "最终演绎在下次请求完成。如果要先核对事实，提交计划和必要的查阅。"
        )
    return result, inspector

def check_local_auth(authorization: str | None):
    if not LOCAL_API_KEY or LOCAL_API_KEY == "change-this-local-key":
        raise HTTPException(status_code=503, detail="Set LOCAL_API_KEY in .env first")
    expected = f"Bearer {LOCAL_API_KEY}"
    if authorization != expected:
        raise HTTPException(status_code=401, detail="Invalid local API key")


def require_upstream():
    if not UPSTREAM_BASE_URL:
        raise HTTPException(status_code=503, detail="UPSTREAM_BASE_URL is not configured")
    if not UPSTREAM_API_KEY:
        raise HTTPException(status_code=503, detail="UPSTREAM_API_KEY is not configured")
    if UPSTREAM_API_MODE not in ("responses", "chat_completions"):
        raise HTTPException(status_code=500, detail="UPSTREAM_API_MODE must be responses or chat_completions")


def responses_input(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for m in messages:
        role = m.get("role", "user")
        if role == "tool" or role == "function":
            # Tool execution is intentionally outside P0 scope.
            raise HTTPException(status_code=400, detail="Tool messages are not supported in P0")
        if role not in ("system", "developer", "user", "assistant"):
            raise HTTPException(status_code=400, detail=f"Unsupported message role: {role}")
        content = m.get("content", "")
        if isinstance(content, list):
            # Basic text-only content support.
            parts = []
            for item in content:
                if isinstance(item, dict) and item.get("type") in ("text", "input_text"):
                    parts.append(item.get("text", ""))
            content = "\n".join(parts)
        if not isinstance(content, str):
            content = str(content)
        result.append({"role": role, "content": content})
    return result


def extract_response_text(payload: dict[str, Any]) -> str:
    if isinstance(payload.get("output_text"), str):
        return payload["output_text"]
    chunks = []
    for item in payload.get("output", []) or []:
        for content in item.get("content", []) or []:
            if content.get("type") in ("output_text", "text"):
                chunks.append(content.get("text", ""))
    return "".join(chunks)



GM_SOURCE_CACHE: dict[tuple[Any, ...], tuple[str, list[dict[str, Any]]]] = {}
DAGGERHEART_CONTEXT_CACHE: dict[tuple[Any, ...], tuple[str, list[dict[str, Any]]]] = {}
DAGGERHEART_CONTEXT_FILES = {
    "Daggerheart Roll Runtime 规则流程": "Runtime/ROLL_RUNTIME_SPEC.md",
    "Daggerheart 快速路径": "Runtime/RUNTIME_PERFORMANCE_FAST_PATH.md",
}

GM_FILES = {
    "GM Runtime Context": "GM_Training/GM_RUNTIME_CONTEXT.md",
    "主 GM Skill（现场运行）": "GM_Training/SKILL.md",
    "人物模拟 Skill（运行章节）": "GM_Training/CHARACTER_SIMULATION_SKILL.md",
    "叙事呈现 Skill（运行章节）": "GM_Training/NARRATIVE_PRESENTATION_SKILL.md",
    "桌面主持底线": "GM_Training/01_CORE_GM_PRINCIPLES.md",
    "公正裁决": "GM_Training/06_IMPARTIALITY_AND_ADJUDICATION_DISCIPLINE.md",
}

GM_ROUTED_FILES = {
    "掷骰路由": "GM_Training/14_ROLL_RESOLUTION_ROUTING_PROTOCOL.md",
    "证据与知情": "GM_Training/08_CLUE_AND_SOURCE_LEDGER.md",
    "场景连续性": "GM_Training/CONTINUOUS_ADVENTURE_RUNTIME.md",
    "会话恢复": "GM_Training/02_WORKFLOW_AND_PREFLIGHT.md",
    "运行与纠错": "GM_Training/07_RUNTIME_CONTROL_PROTOCOL.md",
    "交接": "GM_Training/13_PREP_TO_RUNTIME_HANDOFF_STANDARD.md",
    "备团复核": "GM_Training/12_PREP_DESIGN_AND_SECOND_PASS_REVIEW.md",
    "独立备团复核": "GM_Training/ADVANCED_MODEL_PREP_QA_PROTOCOL.md",
    "模组检索与选本": "GM_Training/MODULE_SELECTION_SKILL.md",
    "模组设计": "GM_Training/MODULE_DESIGN_SKILL.md",
    "备团": "GM_Training/SESSION_PREP_SKILL.md",
    "人物卡制作": "GM_Training/CHARACTER_CREATION_SKILL.md",
    "模组资料": "GM_Training/09_MODULE_FOLDER_STANDARD.md",
    "结团结算": "GM_Training/MODULE_CLOSEOUT_AND_RESOURCE_RECONCILIATION_PROTOCOL.md",
    "叙事复盘": "GM_Training/QUALITY_ASSURANCE_AND_NARRATIVE_RUNTIME_QA.md",
    "评估": "GM_Training/04_EVALUATION_FRAMEWORK.md",
    "人物卡呈现": "GM_Training/CHARACTER_CARD_DISPLAY_STANDARD.md",
    "系统隔离": "SYSTEM_CONTEXT_PROTOCOL.md",
    "资料读取": "REPOSITORY_RESOURCE_RETRIEVAL_PROTOCOL.md",
}

SHARED_KNOWLEDGE_DOCS = frozenset({
    "SYSTEM_CONTEXT_PROTOCOL.md", "REPOSITORY_RESOURCE_RETRIEVAL_PROTOCOL.md",
    "Systems/SYSTEM_RULE_RUNTIME_INTEGRATION_PROTOCOL.md",
    "PROJECT_PURPOSE.md", "PROJECT_STRUCTURE.md", "DEVELOPMENT_WORKFLOW.md",
    "CAPABILITY_TRANSFER.md", "ISSUE_TRACKING.md",
})
AUTHORING_SECTIONS = {
    "module_selection": "## 模组检索与选本",
    "design": "## 模组设计",
    "prep": "## 备团",
    "character_creation": "## 人物卡制作",
}
AUTHORING_WORKFLOWS = {**AUTHORING_SECTIONS, "character_card": "## 人物卡呈现"}
AUTHORING_PROFILES = frozenset(AUTHORING_SECTIONS)
AUTHORING_SKILL_LABELS = frozenset(heading.removeprefix("## ") for heading in AUTHORING_SECTIONS.values())
GM_STRUCTURED_TURNS = os.getenv("GM_STRUCTURED_TURNS", "true").lower() in {"1", "true", "yes", "on"}
LIVE_CAMPAIGN_PROFILES = frozenset({"scene", "character_scene", "rules", "rules_scene", "rules_character"})
AUTHORING_METHOD_PATHS = frozenset({
    *(GM_ROUTED_FILES[label].casefold() for label in AUTHORING_SKILL_LABELS | {"备团复核", "独立备团复核"}),
    "gm_training/templates/11_module_design_and_improvisation_review_template.md",
    "systems/blades_in_the_dark/score_design_skill.md",
    "systems/blades_in_the_dark/score_module_reference.md",
    "systems/blades_in_the_dark/score_design_lab.md",
    "systems/daggerheart/gm_design_field_guide.md",
    "systems/blades_in_the_dark/campaigns/doskvol_01_ash_and_debts/operations/score_design_guidelines.md",
    "systems/blades_in_the_dark/campaigns/doskvol_01_ash_and_debts/operations/score_prep_template.md",
})
RUNTIME_SKILL_PATHS = frozenset(path.casefold() for path in GM_FILES.values())


def _knowledge_matches_phase(relative: str, authoring: bool) -> bool:
    path = relative.casefold()
    # Test material and historical design reviews have separate repository indexes.
    if path.startswith((
        "gm_training/testing/", "gm_training/acceptance_test_fixtures/", "gm_training/acceptance_reports/",
        "gm_training/reviews/design_reviews/",
    )) or (path.startswith("systems/") and ("/testing/" in path or "/research/archive/" in path)):
        return False
    if authoring:
        return path not in RUNTIME_SKILL_PATHS and not (
            path.startswith("systems/") and path.endswith(("/gm_skill.md", "/runtime_protocol.md"))
        )
    return path not in AUTHORING_METHOD_PATHS and not re.fullmatch(r"systems/[^/]+/authoring\.md", path)


RUNTIME_BRIEF_HEADING = "## 运行摘编"
def _system_registry() -> dict[str, dict[str, Any]]:
    index = GM_WORKBENCH_PATH / "Systems" / "README.md"
    try:
        stamp = index.stat()
        return _read_system_registry(index, stamp.st_mtime_ns, stamp.st_size)
    except OSError:
        return {}


@lru_cache(maxsize=8)
def _read_system_registry(index: Path, mtime_ns: int, size: int) -> dict[str, dict[str, Any]]:
    raw = index.read_text(encoding="utf-8")
    block = re.search(r"(?ms)^```yaml\s*\nsystems:\s*\n(.*?)^```\s*$", raw)
    if not block:
        return {}
    systems = {}
    for entry in re.split(r"(?m)^  - system_id: ", block[1])[1:]:
        system_id, _, body = entry.partition("\n")
        folder = re.search(r"(?m)^    system_entry: Systems/([A-Za-z0-9_-]+)/README\.md\s*$", body)
        aliases = re.search(r"(?m)^    aliases: (\[[^\n]*\])\s*$", body)
        if not folder:
            continue
        key = _system_id_key(system_id)
        if key in systems:
            raise ValueError("系统登记包含重复的 system_id：" + system_id)
        systems[key] = {
            "id": system_id,
            "folder": folder[1],
            "aliases": (system_id, system_id.replace("_", " "), folder[1], *json.loads(aliases[1] if aliases else "[]")),
            "runtime_support": bool(re.search(r"(?m)^    runtime_support: true\s*$", body)),
        }
    return systems


def _registered_system_folder(system_id: str | None, *, runtime: bool = False) -> str | None:
    system = _system_registry().get(_system_id_key(system_id))
    return system["folder"] if system and (not runtime or system["runtime_support"]) else None


def _mentioned_systems(text: str) -> set[str]:
    return {
        system["id"] for system in _system_registry().values()
        if any(re.search(r"(?<![A-Za-z0-9_])" + re.escape(alias) + r"(?![A-Za-z0-9_])", text, re.I)
               for alias in system["aliases"])
    }


GM_SKILL_SECTIONS = {
    "SKILL.md": ("## 主持运行摘编",),
    "CHARACTER_SIMULATION_SKILL.md": ("## 人物模拟运行摘编",),
    "NARRATIVE_PRESENTATION_SKILL.md": ("## 叙事呈现运行摘编",),
    "01_CORE_GM_PRINCIPLES.md": (RUNTIME_BRIEF_HEADING,),
    "06_IMPARTIALITY_AND_ADJUDICATION_DISCIPLINE.md": (RUNTIME_BRIEF_HEADING,),
}


def _workbench_candidate_roots() -> list[Path]:
    """Check configured roots and one-level repository candidates; never walk the whole knowledge tree."""
    seeds = [GM_WORKBENCH_CONFIGURED_PATH, APP_ROOT / "knowledge", APP_ROOT / "Trpg-gm-workbench"]
    candidates: list[Path] = []
    seen: set[str] = set()
    excluded = {".git", ".venv", "venv", "__pycache__", "node_modules", "logs", "data"}

    def add(path: Path) -> None:
        try:
            resolved = path.expanduser().resolve()
        except OSError:
            return
        key = str(resolved).casefold()
        if key not in seen and resolved.is_dir():
            seen.add(key)
            candidates.append(resolved)

    for seed in seeds:
        add(seed)
        if not seed.is_dir():
            continue
        try:
            for child in seed.iterdir():
                if child.name.casefold() not in excluded and child.is_dir():
                    add(child)
        except OSError:
            continue
    return candidates


def _resolve_workbench_path() -> dict[str, Any]:
    """Resolve the local Workbench root without rescanning a known-good tree."""
    global GM_WORKBENCH_PATH, GM_SOURCE_CACHE, DAGGERHEART_CONTEXT_CACHE
    required = list(GM_FILES.values())
    configured = GM_WORKBENCH_PATH.resolve()
    if required and all((configured / rel).is_file() for rel in required):
        return {"resolved": True, "path": str(configured), "layout": "workbench_root",
                "campaigns_present": (configured / "Campaigns").is_dir(), "candidates": []}
    diagnostics = []
    candidates = _workbench_candidate_roots()
    if configured != GM_WORKBENCH_CONFIGURED_PATH.resolve():
        candidates = [configured] + [p for p in candidates if p != configured]
    for candidate in candidates:
        present = [rel for rel in required if (candidate / rel).is_file()]
        campaigns = (candidate / "Campaigns").is_dir()
        diagnostics.append({"path": str(candidate), "gm_files_present": len(present),
                            "gm_files_required": len(required), "campaigns_present": campaigns})
        if len(present) == len(required):
            if candidate != GM_WORKBENCH_PATH:
                GM_WORKBENCH_PATH = candidate
                GM_SOURCE_CACHE.clear()
                DAGGERHEART_CONTEXT_CACHE.clear()
            return {"resolved": True, "path": str(candidate), "layout": "workbench_root",
                    "campaigns_present": campaigns, "candidates": diagnostics}
    GM_WORKBENCH_PATH = GM_WORKBENCH_CONFIGURED_PATH
    return {"resolved": False, "path": str(GM_WORKBENCH_PATH), "candidates": diagnostics,
            "reason": "没有找到包含 GM Runtime Context、人物模拟 Skill 和叙事呈现 Skill 的本地工作台根目录"}

def _extract_markdown_sections(content: str, headings: tuple[str, ...], *, exact: bool = False) -> str:
    """Extract complete selected Markdown sections, preserving source wording."""
    lines = content.splitlines()
    selected: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#") and (line.rstrip() in headings if exact else line.startswith(headings)):
            level = len(line) - len(line.lstrip("#"))
            j = i + 1
            while j < len(lines):
                candidate = lines[j]
                if candidate.startswith("#"):
                    candidate_level = len(candidate) - len(candidate.lstrip("#"))
                    if candidate_level <= level:
                        break
                j += 1
            selected.extend(lines[i:j])
            selected.append("")
            i = j
        else:
            i += 1
    return "\n".join(selected).strip()

def _github_headers() -> dict[str, str]:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "TRPG-Agent-P0"}
    if GM_GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GM_GITHUB_TOKEN}"
    return headers


def _github_tree() -> list[dict[str, Any]]:
    """Fetch the repository tree only for the explicit local-missing fallback path."""
    global GM_REMOTE_TREE_CACHE
    if GM_REMOTE_TREE_CACHE is not None:
        return GM_REMOTE_TREE_CACHE
    if not GM_GITHUB_REPOSITORY or "/" not in GM_GITHUB_REPOSITORY:
        raise RuntimeError("GM_GITHUB_REPOSITORY 未配置为 owner/repository")
    url = f"https://api.github.com/repos/{GM_GITHUB_REPOSITORY}/git/trees/{GM_GITHUB_REF}?recursive=1"
    with httpx.Client(timeout=20.0, headers=_github_headers(), follow_redirects=True) as client:
        response = client.get(url)
        response.raise_for_status()
        payload = response.json()
    if payload.get("truncated"):
        raise RuntimeError("GitHub 仓库文件树被截断，无法保证完整检索")
    GM_REMOTE_TREE_CACHE = [x for x in payload.get("tree", []) if x.get("type") == "blob"]
    return GM_REMOTE_TREE_CACHE


def _read_source_text(relative: str) -> tuple[str, str]:
    """Read from the resolved local Workbench; online fallback is explicit opt-in."""
    _resolve_workbench_path()
    local_path = GM_WORKBENCH_PATH / relative
    local_error = None
    try:
        return local_path.read_text(encoding="utf-8"), "local"
    except (OSError, UnicodeError) as exc:
        local_error = str(exc)
    if not GM_ALLOW_GITHUB_FALLBACK:
        raise RuntimeError(f"本地知识库文件不可读：{local_path}（{local_error}）；在线回退已关闭。请检查 GM_WORKBENCH_PATH 或本地目录结构。")
    try:
        url = f"https://api.github.com/repos/{GM_GITHUB_REPOSITORY}/contents/{relative}?ref={GM_GITHUB_REF}"
        with httpx.Client(timeout=20.0, headers=_github_headers(), follow_redirects=True) as client:
            response = client.get(url)
            response.raise_for_status()
        payload = response.json()
        if payload.get("encoding") != "base64" or not payload.get("content"):
            raise RuntimeError("GitHub Contents API 未返回可读取的 base64 文件内容")
        content = base64.b64decode(payload["content"]).decode("utf-8")
        log.warning("gm_source_local_unavailable_using_github path=%s error=%s", relative, local_error)
        return content, "github_fallback"
    except Exception as remote_exc:
        raise RuntimeError(f"本地读取失败（{local_error}）；GitHub 在线回退也失败（{remote_exc}）") from remote_exc


def _read_gm_sources(selected_labels: set[str] | None = None,
                     route_reason: str = "本轮任务路由", *, authoring: bool = False) -> tuple[str, list[dict[str, Any]]]:
    selected_labels = selected_labels or set()
    if not authoring:
        selected_labels = selected_labels | {"GM Runtime Context"}
    catalog = {**GM_FILES, **{label: path for label, path in GM_ROUTED_FILES.items() if label in selected_labels}}
    selected_files = [(label, relative, GM_WORKBENCH_PATH / relative)
                      for label, relative in catalog.items() if label in selected_labels]
    file_signature = tuple((str(path.resolve()), path.stat().st_mtime_ns, path.stat().st_size)
                           for _, _, path in selected_files if path.is_file())
    cache_key = (tuple(label for label, _, _ in selected_files), file_signature)
    cached = GM_SOURCE_CACHE.get(cache_key) if len(file_signature) == len(selected_files) else None
    if cached is None:
        chunks = []
        records = []
        for label, relative, _ in selected_files:
            try:
                raw, source_mode = _read_source_text(relative)
            except (OSError, RuntimeError, UnicodeError) as exc:
                raise HTTPException(status_code=503, detail=f"GM 权威资料不可读取：{relative}；{exc}") from exc
            headings = GM_SKILL_SECTIONS.get(Path(relative).name, ())
            if label in GM_ROUTED_FILES and label not in AUTHORING_SKILL_LABELS:
                headings = (RUNTIME_BRIEF_HEADING,)
            chosen = _extract_markdown_sections(raw, headings, exact=True) if headings else raw.strip()
            included_headings = [line.rstrip() for line in chosen.splitlines() if line.startswith("#")]
            missing = set(headings) - set(included_headings)
            if missing:
                raise HTTPException(status_code=503, detail=f"GM Skill 缺少运行章节：{relative} / " + "、".join(sorted(missing)))
            if not chosen:
                raise HTTPException(status_code=503, detail=f"GM 权威资料为空：{relative}")
            chunks.append(f"\n\n===== 权威来源：{label}（{relative}）=====\n" + chosen)
            records.append({"name": label, "path": relative, "chars": len(chosen), "source": source_mode,
                            "revision": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
                            "sections": included_headings,
                            "loaded": True, "truncated": False, "excerpt_only": bool(headings),
                            "reason": "本轮任务所需的 Skill 摘编" if headings else "本轮任务入口"})
        bundle = "".join(chunks)
        if len(file_signature) == len(selected_files) and all(item["source"] == "local" for item in records):
            if len(GM_SOURCE_CACHE) >= 32:
                GM_SOURCE_CACHE.clear()
            GM_SOURCE_CACHE[cache_key] = (bundle, records)
    else:
        bundle, records = cached

    _warn_gm_context_size("gm_sources", len(bundle), GM_GM_SOURCE_MAX_CHARS or GM_CONTEXT_MAX_CHARS)
    by_label = {item["name"]: item for item in records}
    sources = [
        dict(by_label[label]) if label in by_label else {
            "name": label, "path": relative, "chars": 0, "source": "deferred", "revision": None,
            "sections": [], "loaded": False, "truncated": False,
            "reason": f"本轮任务路由（{route_reason}）延后该资料；需要时可读取。",
        }
        for label, relative in catalog.items()
    ]
    return bundle, sources

def build_gm_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    route = _classify_context_route(messages, "sandbox", {})
    bundle, sources = _read_gm_sources(selected_labels=set(route["selected_sources"]),
                                       route_reason=route["reason"])
    log.info("gm_context_loaded source_count=%s chars=%s", len(sources), len(bundle))
    system_prompt = (
        "你正在以 TRPG GM 身份运行。以下仓库文件是本次已装配的通用 GM 权威规范。"
        "必须实际遵循其中的主持原则、玩家能动性、事实边界、人物主体性和现场叙事要求。"
        "不要向玩家播报内部流程或文件读取过程。普通互动自然回应；不要把游戏变成检查表、"
        "任务清单或机械问答。"
        "\n\n当前运行范围：" + system_scope + "\n"
        "不得假称已完成正式战役 Preflight，不得调用或猜测任何具体系统机制、战役事实、人物卡或模组内容。"
        "用户可以自由讨论或测试主持表现；若行动依赖具体规则/战役资料，先说明尚未绑定并询问必要信息。"
        "不得将训练创作或即兴补充冒充正式 CANON。\n"
        "如果需要改变本地 Sandbox 状态，只能提交待玩家批准的状态提案；提案待处理期间不得把变化描述为已经发生。只有收到明确批准并由 Runtime 应用后，才可将其视为已记录状态。\n\n"
        "以下为本次读取的原始规范节选，保留其原始措辞与优先级：\n" + bundle
    )
    return [{"role": "system", "content": system_prompt}] + responses_input(messages)

GM_TOOL_SCHEMAS = [
    {"type": "function", "name": "inspect_session",
     "description": "只读。用 query 或 terms 查本桌历史，用 message_id 读原话，省略参数看状态。",
     "parameters": {"type": "object", "properties": {
         "query": {"type": "string", "minLength": 2, "maxLength": 80},
         "terms": {"type": "array", "minItems": 2, "maxItems": 4,
                   "items": {"type": "string", "minLength": 2, "maxLength": 80},
                   "description": "同一消息须命中所有原词。"},
         "before_message_id": {"type": "integer", "minimum": 1, "description": "续查传 next_before_message_id。"},
         "message_id": {"type": "integer", "minimum": 1},
         "offset": {"type": "integer", "minimum": 0, "description": "续读原话传 next_offset。"},
         "include_events": {"type": "boolean", "description": "需要近期事件时填 true。"},
     }, "additionalProperties": False}},
    {"type": "function", "name": "inspect_campaign_preflight", "description": "只读查看当前战役的工程检查报告。显式 Preflight 已随上下文提供工程检查摘要。", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"type": "function", "name": "complete_gm_preflight", "description": "核对当前战役、角色、场景、系统及信息边界后，提交 READY / READY_WITH_LIMITS / BLOCKED。summary 和 known_limits 是直接显示给玩家的简报与限制，须省略秘密和未公开候选。", "parameters": {"type": "object", "properties": {"status": {"type": "string", "enum": ["READY", "READY_WITH_LIMITS", "BLOCKED"]}, "summary": {"type": "string", "minLength": 1, "maxLength": 2000}, "known_limits": {"type": "array", "items": {"type": "string", "maxLength": 300}, "maxItems": 20}}, "required": ["status", "summary", "known_limits"], "additionalProperties": False}},
    {"type": "function", "name": "inspect_campaign_binding", "description": "只读核验正式战役绑定及启动资料可用性。", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"type": "function", "name": "read_campaign_source", "description": "读取绑定战役的章节原文。回读时可用搜索的 revision 校验内容。", "parameters": {"type": "object", "properties": {"path": {"type": "string", "minLength": 1, "maxLength": 240}, "max_chars": {"type": "integer", "minimum": 1, "description": "可选分页长度。"}, "section": {"type": "string", "maxLength": 120}, "offset": {"type": "integer", "minimum": 0, "description": "续读传 next_offset，沿用 section。"}, "expected_revision": {"type": "string", "description": "搜索返回的 revision。"}}, "required": ["path"], "additionalProperties": False}},
    {"type": "function", "name": "stage_campaign_scene",
     "description": "任何已发生的换景或登记 NPC 登离场都须先调用。分别交代队伍和 NPC 如何移动。最终叙事原样包含每段依据。读到人物资料、点名或看到远处的人均不构成到场。",
     "parameters": {"type": "object", "properties": {"scene_id": {"type": ["string", "null"]},
                    "location_name": {"type": "string", "description": "scene_id 为 null 时填写未登记地点的固定称呼。"},
                    "cast_ids": {"type": "array", "items": {"type": "string"}, "maxItems": 30},
                    "movement": {"type": "object", "description": "键为 party（队伍换景时）或 NPC ID（换景后每位在场者、同地登离场者）。",
                        "additionalProperties": {"type": "object", "properties": {
                            "from_location": {"type": ["string", "null"], "description": "上次确认的地点 ID 或固定称呼，未知填 null。"},
                            "destination_id": {"type": "string", "description": "NPC 离场且已抵达另一登记地点时填写。"},
                            "excerpt": {"type": "string", "minLength": 4, "maxLength": 280,
                                        "description": "本轮实际移动、抵达或离场的玩家可见原文，交代怎么发生。"}
                        }, "required": ["from_location", "excerpt"], "additionalProperties": False}}},
                    "required": ["scene_id", "cast_ids", "movement"], "additionalProperties": False}},
    {"type": "function", "name": "stage_session_handoff",
     "description": "保存本场的后台交接，按真实进展、未决行动、潜在方向及后续检索词记录。潜在方向仍待玩家选择。每个字段可为空列表。",
     "parameters": {"type": "object", "properties": {
         key: {"type": "array", "items": {"type": "string", "minLength": 1}}
         for key in ("confirmed_progress", "pending_actions", "possible_directions", "retrieval_queries")
     }, "required": ["confirmed_progress", "pending_actions", "possible_directions", "retrieval_queries"],
         "additionalProperties": False}},
    {"type": "function", "name": "search_knowledge", "description": "按范围定位战役、绑定系统或 GM 规范。用 read_tool、read_path 及 section 或 offset 读原文，revision 可校验版本。", "parameters": {"type": "object", "properties": {"query": {"type": "string", "minLength": 2, "maxLength": 120}, "limit": {"type": "integer", "minimum": 1, "maximum": 8}, "scope": {"type": "string", "enum": ["campaign", "system", "gm"]}}, "required": ["query"], "additionalProperties": False}},
    {"type": "function", "name": "read_knowledge_source", "description": "读取 GM 规范或绑定系统资料。仅传路径默认读摘编。用 section 读条款，view=full 读全文。", "parameters": {"type": "object", "properties": {"path": {"type": "string", "minLength": 1, "maxLength": 240}, "max_chars": {"type": "integer", "minimum": 1, "description": "可选分页长度。"}, "section": {"type": "string", "maxLength": 120}, "view": {"type": "string", "enum": ["source", "brief", "full"]}, "offset": {"type": "integer", "minimum": 0, "description": "续读传 next_offset，沿用 view 和 section。"}, "expected_revision": {"type": "string", "description": "搜索返回的 revision。"}}, "required": ["path"], "additionalProperties": False}},
    {"type": "function", "name": "propose_state_change", "description": "仅为 Sandbox 提交待玩家确认的状态变更提案。正式 Campaign 不开放此工具。", "parameters": {"type": "object", "properties": {"changes": {"type": "object", "minProperties": 1}, "reason": {"type": "string", "minLength": 1, "maxLength": 500}}, "required": ["changes", "reason"], "additionalProperties": False}},
]


def _history_scope(conn: sqlite3.Connection, session: dict[str, Any] | sqlite3.Row) -> tuple[int, str]:
    if session["mode"] == "campaign":
        binding = conn.execute(
            "SELECT created_at,payload_json FROM gm_events WHERE session_id=? AND event_type='campaign_bound' "
            "ORDER BY id DESC LIMIT 1", (session["id"],),
        ).fetchone()
        if binding:
            boundary = json.loads(binding["payload_json"]).get("history_after_message_id")
            if isinstance(boundary, int):
                return boundary, ""
            return 0, binding["created_at"]
    return 0, ""


def _history_message_content(message: sqlite3.Row) -> str:
    content = message["content"]
    return _narration_only(content) if message["role"] == "assistant" else content


def _read_history_message(conn: sqlite3.Connection, session: sqlite3.Row, through_message_id: int,
                          message_id: int, offset: int) -> dict[str, Any]:
    after_id, after_timestamp = _history_scope(conn, session)
    sql = ("SELECT id,role,content,created_at FROM messages WHERE conversation_id=? AND id>? AND id<? "
           "AND created_at>? AND role IN ('user','assistant')")
    scope = (session["conversation_id"], after_id, through_message_id, after_timestamp)
    row = conn.execute(sql + " AND id=?", (*scope, message_id)).fetchone()
    if row is None:
        raise ValueError("message unavailable in this session")
    content = _history_message_content(row)
    if offset > len(content):
        raise ValueError("offset is beyond the end of this message")
    end = min(offset + 1600, len(content))
    neighbors = []
    if offset == 0:
        preceding = conn.execute(sql + " AND id<? ORDER BY id DESC LIMIT 1", (*scope, message_id)).fetchone()
        following = conn.execute(sql + " AND id>? ORDER BY id ASC LIMIT 1", (*scope, message_id)).fetchone()
        for position, item in (("before", preceding), ("after", following)):
            if item is None:
                continue
            text = _history_message_content(item)
            neighbors.append({"position": position, "message_id": item["id"], "role": item["role"],
                              "created_at": item["created_at"], "truncated": len(text) > 320,
                              "excerpt": text[-320:] if position == "before" else text[:320]})
    return {"session_id": session["id"], "source": "conversation_messages", "authority": "historical_dialogue",
            "message": {"message_id": message_id, "role": row["role"], "created_at": row["created_at"],
                        "offset": offset, "excerpt": content[offset:end], "next_offset": end if end < len(content) else None},
            "neighbors": neighbors}


def _session_snapshot(session_id: str, query: str | None = None, *,
                      message_id: int | None = None, offset: int = 0,
                      terms: list[str] | None = None, before_message_id: int | None = None,
                      history_through_message_id: int | None = None,
                      fact_query: str | None = None, fact_key: str | None = None,
                      fact_keys: list[str] | None = None,
                      fact_offset: int = 0, include_events: bool = True,
                      journal_query: str | None = None) -> dict[str, Any]:
    if query is not None:
        if not isinstance(query, str) or not 2 <= len(query.strip()) <= 80:
            raise ValueError("query must be 2-80 characters")
        query = query.strip()
    if terms is not None:
        if (query is not None or message_id is not None or not isinstance(terms, list) or not 2 <= len(terms) <= 4
                or any(not isinstance(term, str) or not 2 <= len(term.strip()) <= 80 for term in terms)):
            raise ValueError("terms requires two to four short strings without query or message_id")
        terms = list(dict.fromkeys(term.strip() for term in terms))
        if len(terms) < 2 or history_through_message_id is None:
            raise ValueError("terms requires distinct words and a current GM turn")
    if before_message_id is not None and (
        type(before_message_id) is not int or not 1 <= before_message_id <= 2**63 - 1
        or (not query and not terms) or history_through_message_id is None
    ):
        raise ValueError("before_message_id requires a valid message ID and a current history search")
    if message_id is not None:
        if query is not None or type(message_id) is not int or not 1 <= message_id <= 2**63 - 1:
            raise ValueError("message_id must be a positive message ID, without query")
        if history_through_message_id is None:
            raise ValueError("message lookup requires a current GM turn")
    if type(offset) is not int or offset < 0 or (offset and message_id is None):
        raise ValueError("offset must be a non-negative integer used with message_id")
    with db_connect() as conn:
        row = conn.execute("SELECT * FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        if not row:
            raise ValueError("session not found")
        if journal_query is not None:
            binding = json.loads(row["binding_json"] or "{}")
            if row["mode"] != "campaign" or binding.get("status") != "active":
                raise ValueError("战役记录查询仅用于已开始的战役。")
            journal = campaign_journal.read(conn, session_id, binding.get("campaign_id"))
            return {"source": "campaign_journal", "entries": campaign_journal.matching_entries(
                journal, journal_query, limit=6),
            }
        if fact_query is not None or fact_key is not None or fact_keys is not None or fact_offset:
            if query is not None or terms is not None or message_id is not None or before_message_id is not None:
                raise ValueError("世界事实查询需与对话检索分开。")
            if type(fact_offset) is not int or fact_offset < 0:
                raise ValueError("fact_offset 必须为非负整数。")
            if fact_keys is not None:
                if (fact_query is not None or fact_key is not None or fact_offset or not isinstance(fact_keys, list)
                        or not 1 <= len(fact_keys) <= 4 or any(not isinstance(key, str) or not 1 <= len(key) <= 150
                                                               for key in fact_keys)):
                    raise ValueError("fact_keys 需要 1–4 个有效事实 ID，单独使用。")
                items = _world_fact_items(_runtime_fact_records(get_session_state(dict(row))))
                successors = _world_fact_successors(items)
                values = {key: value for key, value, _ in items}
                return {"world_facts": [_world_fact_reference(key, values[key], successors)
                                        for key in dict.fromkeys(fact_keys) if key in values],
                        "missing": [key for key in dict.fromkeys(fact_keys) if key not in values],
                        "state_revision": row["state_revision"]}
            if fact_query is not None:
                if fact_key is not None or not isinstance(fact_query, str) or not 2 <= len(fact_query.strip()) <= 120:
                    raise ValueError("fact_query 须为 2–120 字符，且不能同时传 fact_key。")
            elif fact_offset or not isinstance(fact_key, str) or not fact_key:
                raise ValueError("传有效的 fact_key 读取原记录，fact_offset 只用于 fact_query。")
            items = _world_fact_items(_runtime_fact_records(get_session_state(dict(row))))
            successors = _world_fact_successors(items)
            if fact_key is not None:
                for key, value, _ in items:
                    if key == fact_key:
                        return {"world_fact": _world_fact_reference(key, value, successors, full=True),
                                "state_revision": row["state_revision"]}
                raise ValueError("当前状态中没有该世界事实。")
            binding = json.loads(row["binding_json"]) if row["mode"] == "campaign" else {}
            names = _world_fact_names(binding, items)
            normalized_query = fact_query.strip().casefold()
            matched_names = _matched_world_fact_names(names, normalized_query)
            if any(normalized_query in aliases for aliases in matched_names.values()):
                terms_to_match = [(normalized_query, matched_names)]
            else:
                terms_to_match = [(term, _matched_world_fact_names(names, term)) for term in normalized_query.split()]
            matches = [(key, value) for key, value, text in reversed(items)
                       if all(term in text or _world_fact_entity_match(value, text, matched)
                              for term, matched in terms_to_match)]
            matches.sort(key=lambda fact: fact[0] in successors)
            return {
                "world_fact_matches": [_world_fact_reference(key, value, successors)
                                       for key, value in matches[fact_offset:fact_offset + 6]],
                "next_fact_offset": fact_offset + 6 if fact_offset + 6 < len(matches) else None,
                "state_revision": row["state_revision"],
            }
        if message_id is not None:
            return _read_history_message(conn, row, history_through_message_id, message_id, offset)
        if (query or terms) and history_through_message_id is not None:
            after_id, after_timestamp = _history_scope(conn, row)
            search_terms = terms or [query]
            through_id = min(history_through_message_id, before_message_id or history_through_message_id)
            matches = []
            next_before = None
            rows = conn.execute(
                "SELECT id,role,content,created_at FROM messages "
                "WHERE conversation_id=? AND id>? AND id<? AND role IN ('user','assistant') "
                "AND created_at>?" + " AND instr(content,?)>0" * len(search_terms) + " ORDER BY id DESC",
                (row["conversation_id"], after_id, through_id, after_timestamp, *search_terms),
            )
            for message in rows:
                content = _history_message_content(message)
                positions = [(content.find(term), len(term)) for term in search_terms]
                if any(index < 0 for index, _ in positions):
                    continue
                if len(matches) == 5:
                    next_before = matches[-1]["message_id"]
                    break
                index, length = min(positions)
                start = max(0, index - 180)
                end = min(start + 600, max(index + length + 340, max(i + size for i, size in positions)))
                matches.append({"message_id": message["id"], "role": message["role"], "offset": start,
                                "created_at": message["created_at"],
                                "excerpt": content[start:end]})
            return {"session_id": session_id, "source": "conversation_messages",
                    "authority": "historical_dialogue", "history_matches": list(reversed(matches)),
                    "next_before_message_id": next_before}
        event_columns = ("SELECT id,event_type,actor,provenance,payload_json,state_revision "
                         "FROM gm_events WHERE session_id=?")
        if query:
            events = conn.execute(event_columns +
                                  " AND event_type IN ('player_input','assistant_narration') "
                                  "AND instr(json_extract(payload_json,'$.content'),?) > 0 ORDER BY id DESC LIMIT 5",
                                  (session_id, query)).fetchall()
        elif include_events:
            events = conn.execute(event_columns +
                                  " AND event_type NOT IN ('tool_observation','player_note_saved','player_note_deleted','npc_experience_recorded') "
                                  "ORDER BY id DESC LIMIT 12", (session_id,)).fetchall()
        else:
            events = []
    event_list = []
    for event in events:
        event_payload = json.loads(event["payload_json"])
        patch = event_payload.get("patch")
        if isinstance(patch, dict) and "world_facts" in patch:
            event_payload["patch"] = {key: value for key, value in patch.items() if key != "world_facts"}
        if event["event_type"] == "campaign_world_changed":
            event_payload = {"reason": event_payload["reason"]}
        if event["event_type"] == "campaign_scene_changed" and "before" in event_payload:
            event_payload = {key: event_payload[key] for key in ("before", "after", "turn_id")}
        if event["event_type"] == "campaign_combat_changed":
            event_payload = {"turn_id": event_payload["turn_id"]}
        if event["event_type"] in {"player_input", "assistant_narration"}:
            content = str(event_payload.get("content", ""))
            if event["event_type"] == "assistant_narration":
                content = _narration_only(content)
            if query:
                index = content.find(query)
                if index == -1:
                    continue
                content = content[max(0, index - 180):index + len(query) + 340]
            event_payload = {"content": content[:1200]}
        event_list.append({"id": event["id"], "type": event["event_type"], "actor": event["actor"],
                           "provenance": event["provenance"], "payload": event_payload, "revision": event["state_revision"]})
    binding = json.loads(row["binding_json"] or "{}")
    binding.pop("sources", None)
    state = json.loads(row["state_json"] or "{}")
    if isinstance(state, dict):
        state.pop("player_notes", None)
        facts = _runtime_fact_records(state)
        state.pop(campaign_world.STATE_KEY, None)
        state.pop(scene_continuity.STATE_KEY, None)
        if facts:
            state["world_facts"] = {"total": len(_world_fact_items(facts)),
                                   "lookup": "inspect_session.fact_query / fact_key"}
    return {"session_id": session_id, "mode": row["mode"], "binding": binding,
            "scene_anchor": row["scene_anchor"], "state": state,
            "state_revision": row["state_revision"], "events": event_list}


def _knowledge_local_files() -> list[Path]:
    global GM_KNOWLEDGE_PATH_CACHE, GM_KNOWLEDGE_PATH_CACHE_KEY, GM_KNOWLEDGE_PATH_CACHE_AT
    roots = [APP_ROOT / "knowledge", GM_WORKBENCH_PATH]
    root_key = tuple(str(root.resolve()) for root in roots)
    if (GM_KNOWLEDGE_PATH_CACHE is not None and GM_KNOWLEDGE_PATH_CACHE_KEY == root_key
            and time.monotonic() - GM_KNOWLEDGE_PATH_CACHE_AT < 30):
        return list(GM_KNOWLEDGE_PATH_CACHE)
    found: dict[str, Path] = {}
    excluded = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", "logs", "data"}
    suffixes = {".md", ".txt", ".json", ".yaml", ".yml"}
    for root in roots:
        if not root.is_dir():
            continue
        for directory, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
            dirnames[:] = [name for name in dirnames if name.casefold() not in excluded]
            for filename in filenames:
                path = Path(directory) / filename
                if path.suffix.lower() not in suffixes:
                    continue
                try:
                    if path.is_file() and path.stat().st_size <= 1_000_000:
                        found[str(path.resolve())] = path
                except OSError:
                    continue
                if len(found) >= GM_KNOWLEDGE_MAX_FILES:
                    GM_KNOWLEDGE_PATH_CACHE = list(found.values())
                    GM_KNOWLEDGE_PATH_CACHE_KEY = root_key
                    GM_KNOWLEDGE_PATH_CACHE_AT = time.monotonic()
                    return list(GM_KNOWLEDGE_PATH_CACHE)
    GM_KNOWLEDGE_PATH_CACHE = list(found.values())
    GM_KNOWLEDGE_PATH_CACHE_KEY = root_key
    GM_KNOWLEDGE_PATH_CACHE_AT = time.monotonic()
    return list(GM_KNOWLEDGE_PATH_CACHE)

def _knowledge_revision(raw: str, expected: str | None = None) -> str:
    revision = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    if isinstance(expected, str) and not expected.strip():
        expected = None
    if expected is not None and expected != revision:
        raise ValueError("资料在检索后已更新。请重新检索或核对新版章节后再引用。")
    return revision


def _knowledge_source_kind(path: str) -> str:
    folders = {part.casefold() for part in Path(path).parts[:-1]}
    if folders & {"archive", "archives", "research", "testing", "tests", "training_logs", "reviews"}:
        return "research_or_history"
    return "reference"


def _campaign_rule_binding(root: Path, manifest: dict[str, Any]) -> dict[str, str]:
    adapter = manifest.get("campaign_adapter") or {}
    binding_path = adapter.get("system_binding_path") if isinstance(adapter, dict) else None
    try:
        path = _safe_campaign_source(root, binding_path or "SYSTEM_BINDING.md")
        binding = _parse_system_binding(path.read_text(encoding="utf-8"))
        if binding.get("edition"):
            binding.setdefault("ruleset_version", binding["edition"])
        return binding
    except (OSError, ValueError):
        return {}



_RETRIEVAL_ASSIST = retrieval_assist.Cache()
GM_RETRIEVAL_ASSIST = os.getenv("GM_RETRIEVAL_ASSIST", "true").strip().lower() in {"1", "true", "yes", "on"}


def _retrieval_snapshot(session_id, *, require_active=True):
    with db_connect() as conn:
        row = conn.execute("SELECT mode,binding_json,state_json FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    if not row or row["mode"] != "campaign":
        return None
    binding = json.loads(row["binding_json"])
    campaign_id = binding.get("campaign_id")
    if not isinstance(campaign_id, str) or (require_active and binding.get("status") != "active"):
        return None
    campaign_root = _campaign_root().resolve()
    root = (campaign_root / campaign_id).resolve()
    if root == campaign_root or not root.is_relative_to(campaign_root):
        return None
    manifest_path = _safe_campaign_source(root, "PREFLIGHT_RUNTIME_MANIFEST.json")
    raw = manifest_path.read_bytes()
    manifest = json.loads(raw)
    if manifest.get("campaign_id") != campaign_id:
        return None
    system_id, conflict = _resolve_session_system("campaign", binding)
    if conflict:
        return None
    rules = _campaign_rule_binding(root, manifest)
    version = str(rules.get("ruleset_version") or binding.get("ruleset_version") or "")
    system_scope = (_registered_system_folder(system_id, runtime=True), version, GM_WORKBENCH_PATH.resolve())
    scene = get_session_state(dict(row)).get("campaign_play") or {}
    return campaign_id, root, hashlib.sha256(raw).hexdigest(), system_scope, scene


def _retrieval_catalog(snapshot, hint, *, batch=False):
    _campaign_id, root, revision, (system_folder, _version, workbench), scene = snapshot
    raw = _safe_campaign_source(root, "PREFLIGHT_RUNTIME_MANIFEST.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != revision:
        return []
    manifest = json.loads(raw)
    entries = _live_campaign_entries(manifest)
    active = {scene.get("scene_id"), *scene.get("cast_ids", [])}
    restricted = {
        str(item.get("path") or "").replace("\\", "/").casefold()
        for item in (manifest.get("campaign_adapter") or {}).get("restricted_sources", [])
    }
    ranked = []
    for entry in entries.values():
        relative = entry["path"]
        lowered = relative.casefold()
        if lowered in restricted or re.search(r"gm[_ -]?only|主持人专用", lowered):
            continue
        try:
            path = _safe_campaign_source(root, relative)
        except ValueError:
            continue
        if not path.is_file() or path.stat().st_size > 200_000 or _knowledge_source_kind(relative) != "reference":
            continue
        for heading in entry["sections"][:4]:
            terms = (entry["name"], *entry["aliases"][:8], heading.lstrip("# "))
            hits = sum(retrieval_assist.terms_match(hint, (term,)) for term in terms)
            candidate = retrieval_assist.Candidate(entry["name"][:100], heading, terms, relative, path, "campaign")
            ranked.append((hits * 4 + int(entry["id"] in active), candidate))
    if system_folder:
        rules_root = (workbench / "Systems" / system_folder / "Rule_Reference").resolve()
        if rules_root.is_relative_to(workbench):
            for path in sorted(rules_root.glob("*.md"))[:16]:
                if path.resolve() != path or path.stat().st_size > 160_000:
                    continue
                relative = path.relative_to(workbench).as_posix()
                text = path.read_text(encoding="utf-8")
                for heading in re.findall(r"(?m)^#{2,4} [^\r\n]{2,110}\r?$", text):
                    heading = heading.rstrip()
                    name = heading.lstrip("# ")
                    candidate = retrieval_assist.Candidate(path.stem, heading, (name,), relative, path, "system")
                    ranked.append((4 * int(retrieval_assist.terms_match(hint, (name,))), candidate))
    ranked.sort(key=lambda item: -item[0])
    if batch:
        return list({retrieval_assist.alias_source_key(item): item for _, item in ranked}.values())
    # Keep some bound-rule choices available even in campaigns with many registered sections.
    selected = [item for _, item in ranked if item.scope == "campaign"][:24]
    selected += [item for _, item in ranked if item.scope == "system"][:8]
    rank = {item: index for index, (_, item) in enumerate(ranked)}
    return sorted(selected, key=rank.__getitem__)[:retrieval_assist.MAX_CANDIDATES]


def _prepare_retrieval_sources(session_id, candidates, choices, *, expected_revision=None):
    prepared = []
    for index, aliases in choices.items():
        item = candidates[index]
        try:
            stamp = retrieval_assist.file_stamp(item.path)
            if item.scope == "campaign":
                source = _read_bound_campaign_source(
                    session_id, item.relative, 850, section=item.heading, exact_heading=True,
                    expected_revision=expected_revision)
            else:
                source = _read_knowledge_source(session_id, item.relative, 850, section=item.heading, local_only=True,
                                                expected_revision=expected_revision)
            if source["excerpt"] and stamp == retrieval_assist.file_stamp(item.path):
                metadata = {"path": source["path"], "section": item.heading, "revision": source["sha256"],
                            "truncated": source["truncated"], "read_path": item.relative, "scope": item.scope,
                            "read_tool": "read_campaign_source" if item.scope == "campaign" else "read_knowledge_source"}
                prepared.append(retrieval_assist.PreparedSource(item, stamp, metadata, source["excerpt"], aliases))
        except (OSError, ValueError, RuntimeError):
            continue
    return prepared


def _retrieval_hits(session_id, query, *, aliases_only=False, scope=None):
    if not GM_RETRIEVAL_ASSIST:
        return []
    try:
        snapshot = _retrieval_snapshot(session_id)
        if snapshot is None:
            return []
        local = [] if aliases_only else _RETRIEVAL_ASSIST.hits(session_id, snapshot, query)
        if len(local) >= retrieval_assist.MAX_LOADED:
            return local
        saved = _saved_retrieval_hits(session_id, snapshot, query, scope)
        sources = {(item.metadata["path"], item.metadata["section"]): item for item in (*local, *saved)}
        return list(sources.values())[:retrieval_assist.MAX_LOADED]
    except (OSError, ValueError, RuntimeError, sqlite3.Error):
        return []


def _queue_retrieval_preparation(session_id, answer, trace):
    route = (trace.get("provider_requests") or [{}])[0].get("context_route") or {}
    ordinary = route.get("profile") in LIVE_CAMPAIGN_PROFILES
    gate = trace.get("workflow_gate") or {}
    opening = route.get("profile") in {"opening", "preflight"} and (
        gate.get("start_request") or gate.get("preflight_request") and gate.get("status") == "passed"
    )
    if not (ordinary or opening):
        return
    lookup_missed = any(
        call.get("name") == "search_knowledge" and not call.get("result_paths")
        or call.get("name") in {"read_campaign_source", "read_knowledge_source"} and call.get("status") == "rejected"
        for call in trace.get("tool_calls", ())
    )
    refresh = lookup_missed or bool(trace.get("gm_turn_status") == "rule_review"
                                     or trace.get("campaign_world_updated") or trace.get("campaign_journal_items"))
    _RETRIEVAL_ASSIST.offer(session_id, _narration_only(answer)[:700], refresh, _retrieval_snapshot,
                            _retrieval_catalog, _prepare_retrieval_sources)


_RETRIEVAL_ALIAS_BATCH = asyncio.Lock()


def _unindexed_retrieval_sources(session_id, snapshot, topic):
    with db_connect() as conn:
        indexed = retrieval_assist.indexed_revisions(conn, retrieval_assist.alias_scope_key(snapshot))
    candidates = _retrieval_catalog(snapshot, topic, batch=True)
    revisions = {}
    pending = []
    for item in candidates:
        if item.path not in revisions:
            try:
                raw = item.path.read_text(encoding="utf-8")
                revisions[item.path] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            except (OSError, UnicodeError):
                revisions[item.path] = None
        revision = revisions[item.path]
        if revision and indexed.get(retrieval_assist.alias_source_key(item)) != revision:
            pending.append(item)
    sources = []
    for index, candidate in enumerate(pending):
        if len(sources) >= retrieval_assist.ALIAS_BATCH_SIZE:
            return sources, len(pending) - index
        sources.extend(_prepare_retrieval_sources(session_id, [candidate], {0: ()}))
    return sources, 0


def _saved_retrieval_hits(session_id, snapshot, query, scope=None):
    with db_connect() as conn:
        rows = retrieval_assist.matching_aliases(conn, retrieval_assist.alias_scope_key(snapshot), query, scope)
    found = []
    for row in rows:
        source_scope, relative, heading = row["source_scope"], row["read_path"], row["section"]
        root = snapshot[1] if source_scope == "campaign" else snapshot[3][2]
        try:
            path = _safe_campaign_source(root, relative)
        except ValueError:
            continue
        item = retrieval_assist.Candidate(heading.lstrip("# "), heading, (), relative, path, source_scope)
        prepared = _prepare_retrieval_sources(
            session_id, [item], {0: tuple(json.loads(row["aliases_json"]))}, expected_revision=row["revision"])
        if prepared:
            found.extend(prepared)
        if len(found) >= retrieval_assist.MAX_LOADED:
            break
    return found


@app.post("/api/gm/workspace/{conversation_id}/retrieval-aliases")
async def build_retrieval_aliases(conversation_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    if not workspace_views.recap_configured():
        raise HTTPException(status_code=503, detail="请先配置总结模型。")
    try:
        body = await request.json()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="请提交 JSON 格式的检索主题。") from exc
    topic = body.get("topic", "") if isinstance(body, dict) else None
    if not isinstance(topic, str) or len(topic) > 120:
        raise HTTPException(status_code=400, detail="检索主题最多 120 字。")
    if _RETRIEVAL_ALIAS_BATCH.locked():
        raise HTTPException(status_code=409, detail="已有一批检索词正在生成。")
    sid = ensure_gm_session(conversation_id)["id"]
    return await _run_alias_batch(sid, topic.strip(), require_active=False)


async def _run_alias_batch(sid, topic, *, require_active):
    async with _RETRIEVAL_ALIAS_BATCH:
        try:
            snapshot = await asyncio.to_thread(_retrieval_snapshot, sid, require_active=require_active)
            if snapshot is None:
                raise HTTPException(status_code=409, detail="请先绑定战役并核对资料清单和规则版本。")
            sources, remaining = await asyncio.to_thread(_unindexed_retrieval_sources, sid, snapshot, topic)
        except (OSError, ValueError) as exc:
            raise HTTPException(status_code=409, detail="当前战役的资料清单或规则来源无法读取。") from exc
        if not sources:
            return {"processed": 0, "aliases": 0, "remaining": remaining}
        try:
            choices = await retrieval_assist.generate_aliases(
                [source.candidate for source in sources], url=workspace_views.RECAP_BASE_URL,
                mode=workspace_views.RECAP_API_MODE, model=workspace_views.RECAP_MODEL,
                key=workspace_views.RECAP_API_KEY, parse_response=extract_response_text)
        except (TimeoutError, ValueError, TypeError, KeyError, IndexError, AttributeError, httpx.HTTPError) as exc:
            raise HTTPException(status_code=502, detail="模型未按时返回有效检索词，可重试这一批。") from exc
        try:
            current = await asyncio.to_thread(_retrieval_snapshot, sid, require_active=require_active)
        except (OSError, ValueError):
            current = None
        if current is None or current[:4] != snapshot[:4] or any(not source.fresh() for source in sources):
            raise HTTPException(status_code=409, detail="批量生成期间资料已更新，请重新运行。")
        with db_connect() as conn:
            retrieval_assist.save_aliases(conn, retrieval_assist.alias_scope_key(snapshot), sources, choices)
        return {"processed": len(sources), "aliases": sum(map(len, choices.values())), "remaining": remaining}


def _background_rule_source(session_id, snapshot, reference, *, expected_revision=None):
    folder, _version, workbench = snapshot[3]
    path = Path(reference.path)
    if folder is None or path.parts[1] != folder or re.search(r"gm[_ -]?only|主持人专用", path.name, re.I):
        raise ValueError("后台任务只能读取当前系统可用于整理的规则参考。")
    root = workbench / "Systems" / folder / "Rule_Reference"
    if not (workbench / path).resolve().is_relative_to(root.resolve()) or root.resolve() != root:
        raise ValueError("后台任务只能读取当前规则目录。")
    return _read_knowledge_source(
        session_id, reference.path, 4500, section=reference.section, local_only=True,
        expected_revision=expected_revision,
    )


def _verify_background_excerpts(session_id, job):
    try:
        snapshot = _retrieval_snapshot(session_id)
        if snapshot is None:
            raise ValueError("规则绑定不可用。")
        checked = set()
        for item in job["result"]["excerpts"]:
            key = item["path"], item["section"], item["revision"]
            if key not in checked:
                reference = background_work.RuleSection(path=item["path"], section=item["section"])
                _background_rule_source(session_id, snapshot, reference, expected_revision=item["revision"])
                checked.add(key)
    except (OSError, ValueError, RuntimeError):
        job.pop("result")
        job.update(status="stale", error="原文已变化，请读取当前资料。")


async def _execute_background_work(row):
    session_id = row["session_id"]
    if not workspace_views.recap_configured():
        raise ValueError("缺少总结模型配置。")
    with db_connect() as conn:
        session = conn.execute("SELECT binding_json FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        if not session or session["binding_json"] != row["binding_json"]:
            raise ValueError("后台任务的战役绑定已变化。")
    request = background_work.Dispatch.model_validate_json(row["request_json"])
    if request.kind == "retrieval_aliases":
        return await _run_alias_batch(session_id, request.topic, require_active=True)

    snapshot = await asyncio.to_thread(_retrieval_snapshot, session_id)
    if snapshot is None:
        raise ValueError("无法核对后台任务的规则版本。")
    sources = await asyncio.to_thread(
        lambda: [_background_rule_source(session_id, snapshot, reference) for reference in request.sources])
    async def model_request(messages):
        return await retrieval_assist.request_json(
            messages, url=workspace_views.RECAP_BASE_URL, mode=workspace_views.RECAP_API_MODE,
            model=workspace_views.RECAP_MODEL, key=workspace_views.RECAP_API_KEY,
            parse_response=extract_response_text,
        )
    result = await background_work.extract_rules(request, sources, model_request)
    current = await asyncio.to_thread(_retrieval_snapshot, session_id)
    if current is None or current[:4] != snapshot[:4]:
        raise ValueError("生成期间规则绑定已变化。")
    await asyncio.to_thread(lambda: [
        _background_rule_source(session_id, current, reference, expected_revision=source["sha256"])
        for reference, source in zip(request.sources, sources)
    ])
    return result


def _world_simulation_snapshots(binding, state):
    if not world_simulation.configured() or binding.get("status") != "active" or not state.get("campaign_play"):
        return {}, False
    campaign_id = binding.get("campaign_id")
    if not isinstance(campaign_id, str) or not re.fullmatch(r"[a-zA-Z0-9_.-]+", campaign_id):
        return {}, False
    try:
        root = _campaign_root().resolve()
        folder = (root / campaign_id).resolve()
        if folder == root or not folder.is_relative_to(root):
            return {}, False
        manifest = json.loads(_safe_campaign_source(folder, "PREFLIGHT_RUNTIME_MANIFEST.json").read_bytes())
        settings = world_simulation.Settings.model_validate(manifest.get("world_simulation", {}))
        if settings.mode == "off" or manifest.get("campaign_id") != campaign_id:
            return {}, False
        entries = _live_campaign_entries(manifest)
        facts = {key: value for key, value, _ in _world_fact_items(_runtime_fact_records(state))}
        superseded = _world_fact_successors(_world_fact_items(facts))
        facts = {key: value for key, value in facts.items() if key not in superseded}
        snapshots = {}
        for identifier, thread in settings.threads.items():
            sources = {}
            for source_id in thread.sources:
                entry = entries[source_id]
                if entry["kind"] == "rule":
                    raise ValueError("幕后推演登记仅支持绑定战役资料")
                path = (campaign_sources.mounted_source(folder, entry["path"], manifest)
                        if entry["path"].startswith("source/") else _safe_campaign_source(folder, entry["path"]))
                excerpt = _extract_markdown_sections(path.read_text(encoding="utf-8-sig"),
                                                     tuple(entry["sections"]), exact=True)
                if not excerpt:
                    raise ValueError("幕后推演登记的章节不存在")
                sources[source_id] = excerpt
            references = world_simulation.relevant_records(identifier, thread, facts)
            snapshots[identifier] = {
                "thread": thread, "sources": sources, "records": references,
                "basis": world_simulation.basis(thread, sources, references),
            }
        return snapshots, settings.mode == "automatic"
    except (OSError, KeyError, ValueError):
        log.warning("world_simulation_invalid_campaign_config")
        return {}, False


def _load_world_simulation_job(job):
    with db_connect() as conn:
        row = conn.execute("SELECT binding_json,state_json FROM gm_sessions WHERE id=? AND mode='campaign'",
                           (job["session_id"],)).fetchone()
        prior = conn.execute(
            "SELECT result_json,reason FROM gm_world_inferences WHERE session_id=? AND thread_id=? "
            "AND status='rejected' ORDER BY created_at DESC LIMIT 2", (job["session_id"], job["thread_id"]),
        ).fetchall()
    if row:
        snapshots, _ = _world_simulation_snapshots(json.loads(row["binding_json"]), get_session_state(dict(row)))
        snapshot = snapshots.get(job["thread_id"])
        if snapshot and snapshot["basis"] == job["basis"]:
            snapshot["rejected"] = [
                {"direction": json.loads(item["result_json"])["event"], "reason": item["reason"]}
                for item in prior if item["result_json"]
            ]
            return snapshot
    return None


def _world_simulation_turn_prompt(offered, snapshots, fields):
    cards = []
    for identifier, item in offered.items():
        candidate = item["candidate"]
        snapshot = snapshots[item["thread"]]
        cards.append({"id": identifier, "事项": snapshot["thread"].name,
                      "可采纳": item["can_adopt"], "拟发生": candidate["event"],
                      "依据": candidate["reason"], "来源": candidate["evidence_ids"],
                      **({"采纳前核对": candidate["conditions"]} if candidate.get("conditions") else {}),
                      **({"关键摘录": excerpts} if (excerpts := world_simulation.evidence_excerpts(snapshot, candidate)) else {}),
                      "可观察": candidate["observable"], "可介入": candidate["opportunity"]})
    parts = []
    if cards:
        parts.append("以下推论仅供 GM。核对时点、正史、人物知情和本轮行动。"
                     "叙事若使用推论，须同轮在 world_simulation.review 以该 id 提交 adopt。"
                     "公开内容填逐字 evidence，勿重复登记为 world_change。条件已变则否决或暂缓。"
                     "若玩家仍能阻止结果，只采用已成立的征兆。"
                     "\n未来推论：" + json.dumps(cards, ensure_ascii=False))
    if "request" in fields:
        parts.append("可后台检查的事务 ID：" + "、".join(snapshots))
    return "\n".join(parts)


def _search_knowledge(query: str, limit: int = 5, *, session_id: str | None = None,
                      authoring: bool = False, scope: str | None = None,
                      task_system_id: str | None = None) -> dict[str, Any]:
    if not isinstance(query, str) or len(query.strip()) < 2 or len(query) > 120:
        raise ValueError("query must be 2-120 characters")
    if scope not in (None, "campaign", "system", "gm"):
        raise ValueError("scope must be campaign, system or gm")
    terms = query.casefold().split()
    exact_query = query.strip().casefold()
    hits: list[dict[str, Any]] = []
    warnings: list[str] = []
    campaign_dir = None
    system_id = None
    rule_binding = {}
    active_ids = set()
    exact_ids = []
    runtime_state = {}
    current_npc = None
    if session_id:
        with db_connect() as conn:
            row = conn.execute("SELECT mode,binding_json,state_json,state_revision FROM gm_sessions WHERE id=?",
                               (session_id,)).fetchone()
        if not row:
            raise ValueError("session not found")
        binding = json.loads(row["binding_json"] or "{}")
        bound_system, binding_conflict = _resolve_session_system(row["mode"], binding)
        if binding_conflict and scope != "gm":
            warnings.append(binding_conflict)
        if not binding_conflict:
            system_id = _system_id_key(bound_system or (task_system_id if authoring and row["mode"] == "sandbox" else None))
        if row["mode"] == "campaign" and binding.get("campaign_id"):
            root = _campaign_root().resolve()
            candidate = (root / binding["campaign_id"]).resolve()
            if candidate != root and candidate.is_relative_to(root):
                campaign_dir = candidate
            runtime_state = get_session_state(dict(row))
            state = runtime_state.get("campaign_play")
            if isinstance(state, dict):
                active = [state.get("scene_id")]
                cast = state.get("cast_ids")
                if isinstance(cast, list):
                    active.extend(cast)
                active_ids = {entry_id for entry_id in active if isinstance(entry_id, str)}
    system_folder = _registered_system_folder(system_id)
    restricted_paths = set()
    campaign_search_available = True
    if campaign_dir is not None and scope != "gm":
        manifest_path = (campaign_dir / "PREFLIGHT_RUNTIME_MANIFEST.json").resolve()
        if manifest_path.is_relative_to(campaign_dir) and manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_bytes())
                rule_binding = _campaign_rule_binding(campaign_dir, manifest)
                restricted_paths = {
                    str(item.get("path") or "").replace("\\", "/").casefold()
                    for item in (manifest.get("campaign_adapter") or {}).get("restricted_sources", [])
                    if isinstance(item, dict)
                }
                entries = _live_campaign_entries(manifest) if manifest.get("campaign_id") == binding["campaign_id"] else {}
                eligible = [entry for entry in entries.values() if (
                    entry["kind"] == "rule" and scope in (None, "system")
                    or entry["kind"] != "rule" and scope in (None, "campaign")
                )]
                direct = [entry for entry in eligible if exact_query in _campaign_entry_names(entry)]
                scene = runtime_state.get("campaign_play")
                if (not authoring and scope != "system" and isinstance(scene, dict) and scene
                        and len(direct) == 1 and direct[0]["kind"] == "npc"):
                    npc_id = direct[0]["id"]
                    current_npc = {"entry_id": npc_id, "state_revision": row["state_revision"],
                                   "in_scene": npc_id in active_ids,
                                   "last_confirmed_location": scene_continuity.last_locations(runtime_state).get(npc_id)}
                matched = _matched_campaign_entries({entry["id"]: entry for entry in eligible}, query)
                links = campaign_sources.source_links(manifest, entries)
                linked = campaign_sources.select(links, sorted(active_ids) + [entry["id"] for entry in matched], query)
                matched_ids = {entry["id"] for entry in matched}
                matched.extend(entry for entry in eligible if entry["id"] in linked and entry["id"] not in matched_ids)
                for entry in matched:
                    exact = exact_query in _campaign_entry_names(entry)
                    ref = _registered_source(entry, binding["campaign_id"])
                    is_rule = entry["kind"] == "rule"
                    for heading in entry["sections"]:
                        try:
                            excerpt = _read_registered_source(
                                session_id, ref, heading, ruleset_version=rule_binding.get("ruleset_version"), max_chars=500)
                        except (OSError, ValueError):
                            if entry["path"].casefold() not in restricted_paths:
                                warnings.append(f"登记章节无法读取：{entry['path']} · {heading}。请核对清单。")
                            continue
                        if exact and entry["id"] not in exact_ids:
                            exact_ids.append(entry["id"])
                        hits.append({"path": excerpt["path"], "read_path": ref["read_path"], "section": heading,
                                     "read_tool": ref["read_tool"], "excerpt": excerpt["excerpt"],
                                     "offset": 0, "revision": excerpt["sha256"], "source": "local",
                                     "source_role": "retrieved_reference_not_canon", "entry_id": entry["id"],
                                     "scope": "system" if is_rule else "campaign", "kind": _knowledge_source_kind(entry["path"]),
                                     "match": "exact" if exact else "related" if entry["id"] in linked else "registered",
                                     "active": entry["id"] in active_ids})
                if (len(direct) == 1 and len(direct[0]["sections"]) == 1 and not warnings and not linked
                        and scope != "system"):
                    exact_hit = next((hit for hit in hits if hit["entry_id"] == direct[0]["id"]), None)
                    if exact_hit and exact_hit["kind"] == "reference":
                        return {"query": query, "results": [exact_hit], "source_mode": "local", "warnings": [],
                                **({"current_npc": current_npc} if current_npc else {}),
                                "notice": "已定位唯一登记章节。关键裁定请回读原文并核对适用范围。"}
            except (OSError, ValueError) as exc:
                campaign_search_available = False
                warnings.append(f"战役资料登记不可读：{exc}")
    if session_id and not authoring and not binding_conflict and scope != "gm":
        indexed_paths = {(hit["path"], hit["section"]) for hit in hits}
        for item in _retrieval_hits(session_id, query, aliases_only=True, scope=scope):
            ref = item.metadata
            if (not scope or scope == ref["scope"]) and (ref["path"], ref["section"]) not in indexed_paths:
                hits.append({**ref, "excerpt": item.excerpt[:500], "offset": 0, "source": "local",
                             "source_role": "retrieved_reference_not_canon", "kind": "reference",
                             "match": "assistant_alias"})
    indexed_sections = {(hit["read_path"].casefold(), hit["section"]) for hit in hits}
    local_files = _knowledge_local_files()
    workbench = GM_WORKBENCH_PATH.resolve()
    for path in local_files:
        resolved = path.resolve()
        campaign_ref = campaign_dir is not None and resolved.is_relative_to(campaign_dir)
        source_scope = "campaign" if campaign_ref or (
            not session_id and resolved.is_relative_to(workbench / "Campaigns")
        ) else (
            "system" if resolved.is_relative_to(workbench / "Systems") else "gm"
        )
        if scope and scope != source_scope:
            continue
        if session_id and not campaign_ref:
            if not resolved.is_relative_to(workbench):
                continue
            local_relative = resolved.relative_to(workbench)
            if not _knowledge_matches_phase(local_relative.as_posix(), authoring):
                continue
            parts = local_relative.parts
            if local_relative.as_posix() not in SHARED_KNOWLEDGE_DOCS:
                if parts[0] == "Systems":
                    if not system_id or len(parts) < 3 or (
                        parts[1] != system_folder if system_folder else _system_id_key(parts[1]) != system_id
                    ):
                        continue
                    if parts[2].casefold() == "campaigns":
                        continue
                elif parts[0] != "GM_Training":
                    continue
        if session_id and campaign_ref:
            relative = resolved.relative_to(campaign_dir).as_posix().casefold()
            if not campaign_search_available or relative in restricted_paths:
                continue
        try:
            raw = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            warnings.append(f"本地文件无法读取：{path}（{exc}）")
            continue
        lines = raw.splitlines(keepends=True)
        offset = 0
        heading = None
        # Match phrases inside short windows and return a resume position for the read tool.
        for i, line in enumerate(lines):
            if re.match(r"^#{1,6} ", line):
                heading = line.rstrip()
            window = "".join(lines[i:i+5])
            if session_id and (relative if campaign_ref else local_relative.as_posix().casefold(), heading) in indexed_sections:
                offset += len(line)
                continue
            if all(term in (path.name + "\n" + window).casefold() for term in terms):
                root = workbench if resolved.is_relative_to(workbench) else APP_ROOT
                display_path = resolved.relative_to(root).as_posix() if resolved.is_relative_to(root) else resolved.as_posix()
                read_path = resolved.relative_to(campaign_dir).as_posix() if campaign_ref else display_path
                hit = {"path": display_path, "line": i + 1, "offset": offset,
                       "read_path": read_path,
                       "read_tool": "read_campaign_source" if campaign_ref else "read_knowledge_source",
                       "excerpt": window[:500], "source_role": "retrieved_reference_not_canon", "source": "local",
                       "revision": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
                       "scope": source_scope, "kind": _knowledge_source_kind(display_path)}
                if not campaign_ref:
                    headings = GM_SKILL_SECTIONS.get(path.name, ()) if display_path.startswith("GM_Training/") else ()
                    brief_heading = headings[0] if headings else RUNTIME_BRIEF_HEADING
                    if re.search(r"(?m)^" + re.escape(brief_heading) + r"[ \t]*$", raw):
                        hit["brief_view"] = "brief"
                hits.append(hit)
                break
            offset += len(line)
    source_mode = "local"
    # Online search is strictly a fallback when the local Workbench clone is absent/unreadable.
    if (not local_files or (not GM_WORKBENCH_PATH.is_dir())) and GM_ALLOW_GITHUB_FALLBACK:
        warnings.append(f"本地知识库不可用或未找到资料：{GM_WORKBENCH_PATH}；正在尝试已显式启用的 GitHub 在线回退。")
        try:
            tree = _github_tree()
            searchable_suffixes = (".md", ".txt", ".json", ".yaml", ".yml")
            candidates = [x["path"] for x in tree if x.get("path", "").lower().endswith(searchable_suffixes)]
            if session_id:
                candidates = [path for path in candidates if path.startswith("GM_Training/")
                              or path in SHARED_KNOWLEDGE_DOCS
                              or (path.startswith("Systems/") and system_id and len(path.split("/")) >= 3
                                  and path.split("/")[2].casefold() != "campaigns" and
                                  (path.split("/")[1] == system_folder if system_folder
                                   else _system_id_key(path.split("/")[1]) == system_id))]
            if session_id:
                candidates = [path for path in candidates if _knowledge_matches_phase(path, authoring)]
            if scope:
                candidates = [path for path in candidates if (
                    "campaign" if path.startswith("Campaigns/") else "system" if path.startswith("Systems/") else "gm"
                ) == scope]
            # Prioritize filenames/path segments matching the query; cap fallback fetches to avoid API bursts.
            ranked = sorted(candidates, key=lambda path: (0 if any(t in path.casefold() for t in terms) else 1, path))
            for relative in ranked[:min(GM_KNOWLEDGE_MAX_FILES, 80)]:
                if relative in GM_REMOTE_FILE_CACHE:
                    raw = GM_REMOTE_FILE_CACHE[relative]
                else:
                    try:
                        raw, _ = _read_source_text(relative)
                        GM_REMOTE_FILE_CACHE[relative] = raw
                    except Exception:
                        continue
                lines = raw.splitlines()
                for i, line in enumerate(lines):
                    window = "\n".join(lines[max(0, i-2):min(len(lines), i+3)])
                    if all(term in (relative + "\n" + window).casefold() for term in terms):
                        hits.append({"path": relative, "line": i + 1, "excerpt": window[:500],
                                     "read_path": relative, "read_tool": "read_knowledge_source",
                                     "scope": "campaign" if relative.startswith("Campaigns/") else
                                     "system" if relative.startswith("Systems/") else "gm",
                                     "kind": _knowledge_source_kind(relative),
                                     "source_role": "retrieved_reference_not_canon", "source": "github_fallback",
                                     "revision": hashlib.sha256(raw.encode("utf-8")).hexdigest()})
                        source_mode = "github_fallback"
                        break
                if len(hits) >= min(max(int(limit), 1), 8):
                    break
        except Exception as exc:
            warnings.append(f"GitHub 在线回退失败：{exc}")
    elif not local_files:
        warnings.append(f"本地知识库未找到可检索文件：{GM_WORKBENCH_PATH}；GitHub 在线回退默认关闭。")
    hits.sort(key=lambda x: (x["kind"] == "research_or_history", x.get("match") != "exact",
                             not x.get("active"), not x.get("entry_id"), x.get("source") != "local",
                             not all(term in x["path"].casefold() for term in terms),
                             x.get("read_tool") != "read_campaign_source",
                             not bool(x.get("brief_view")), x["path"]))
    hits = hits[:min(max(int(limit), 1), 8)]
    if len(exact_ids) > 1:
        warnings.append("该名称匹配多个战役资料条目。请按场景和章节核实对象。")
    result = {"query": query, "results": hits, "source_mode": source_mode,
            "warnings": warnings,
            "notice": "当前状态核对本桌记录，规则核对绑定版本和适用桌规，地点人物核对战役章节。证据冲突影响裁定时，回查原文再决定。"}
    if len(exact_ids) > 1:
        result["ambiguous_entry_ids"] = exact_ids
    if campaign_search_available and current_npc:
        result["current_npc"] = current_npc
    if scope == "system" and rule_binding.get("ruleset_version"):
        result["ruleset_version"] = rule_binding["ruleset_version"]
    return result

def _named_markdown_section(raw: str, section: str, *, exact_heading: bool = False) -> str:
    if not isinstance(section, str) or not section.strip() or len(section) > 120:
        raise ValueError("section must be a 1-120 character Markdown heading")
    heading = section.strip().lstrip("#").strip().casefold()
    headings = [line for line in raw.splitlines() if re.match(r"^#{1,6} ", line)]
    exact_lines = [line for line in headings if line.rstrip() == section]
    if len(exact_lines) == 1:
        return _extract_markdown_sections(raw, (section,), exact=True)
    if exact_heading:
        raise ValueError(f"找不到唯一的战役资料标题：{section}")
    matches = [line for line in headings if heading in line.lstrip("#").strip().casefold()]
    exact = [line for line in matches if line.lstrip("#").strip().casefold() == heading]
    candidates = exact or matches
    if len(candidates) != 1:
        options = "、".join((matches or headings)[:16])[:650]
        raise ValueError("章节标题没有唯一匹配。可用标题：" + options)
    return _extract_markdown_sections(raw, (candidates[0].rstrip(),), exact=True)


def _source_window(text: str, offset: int, max_chars: int | None) -> tuple[int, int]:
    if type(offset) is not int or offset < 0:
        raise ValueError("offset must be a non-negative integer")
    if max_chars is not None and (type(max_chars) is not int or max_chars < 1):
        raise ValueError("max_chars must be a positive integer")
    start = min(len(text), offset)
    if max_chars is None:
        return start, len(text)
    return start, min(len(text), start + max_chars)


def _live_campaign_entries(manifest: dict[str, Any]) -> dict[str, dict[str, Any]]:
    has_opening = "opening_scene_id" in manifest
    groups = [("lookup_sections", "reference"), ("rule_sections", "rule")]
    if has_opening:
        groups[:0] = [("live_location_sections", "scene"), ("live_cast_sections", "npc")]
    entries = {}
    for key, kind in groups:
        group = manifest.get(key, [])
        if not isinstance(group, list):
            raise ValueError(f"{key} 必须为列表")
        for entry in group:
            entry_id = entry.get("id") if isinstance(entry, dict) else None
            if not isinstance(entry_id, str) or not re.fullmatch(r"[a-z][a-z0-9_.-]{0,79}", entry_id) or entry_id in entries:
                raise ValueError(f"{key} 缺少唯一有效的条目 ID：{entry_id}")
            aliases = entry.get("aliases", [])
            if not isinstance(entry.get("name"), str) or not entry["name"].strip() or not isinstance(aliases, list) or any(
                not isinstance(alias, str) or not alias.strip() for alias in aliases
            ):
                raise ValueError(f"{entry_id} 缺少名称或别名格式不正确")
            headings = entry.get("sections", [entry.get("section")])
            if not isinstance(headings, list) or not headings or any(
                not isinstance(heading, str) or not re.fullmatch(r"#{1,6} .{1,113}", heading) for heading in headings
            ) or not isinstance(entry.get("path"), str) or not entry["path"]:
                raise ValueError(f"{entry_id} 需要战役相对路径与准确的 Markdown 标题")
            if any(char in entry["path"] for char in (":", "\\")) or set(entry["path"].split("/")) & {"", ".", ".."}:
                raise ValueError(f"{entry_id} 的资料路径必须在战役目录内")
            if kind == "rule" and (
                not entry["path"].startswith("Systems/")
                or not isinstance(entry.get("ruleset_version"), str) or not entry["ruleset_version"].strip()
            ):
                raise ValueError(f"{entry_id} 需要绑定系统目录及 ruleset_version")
            entries[entry_id] = {**entry, "kind": kind, "sections": headings, "aliases": aliases}
    if has_opening:
        if manifest["opening_scene_id"] is None:
            raise ValueError("开场必须指定已登记的场景 ID")
        _campaign_scene_state(manifest["opening_scene_id"], manifest.get("opening_cast_ids", []), entries)
    for entry in entries.values():
        if "l3_agent" in entry:
            l3_npc.validate_registration(entry)
    return entries


def _registered_source(entry, campaign_id):
    system = entry["kind"] == "rule"
    return {"id": entry["id"], "name": entry["name"], "kind": entry["kind"],
            "path": entry["path"] if system else f"Campaigns/{campaign_id}/{entry['path']}",
            "read_path": entry["path"], "sections": entry["sections"],
            "read_tool": "read_knowledge_source" if system else "read_campaign_source",
            **({"ruleset_version": entry["ruleset_version"]} if system else {})}


def _read_registered_source(session_id, ref, heading, *, ruleset_version=None, max_chars=None):
    if ref["read_tool"] == "read_knowledge_source":
        if ref["ruleset_version"] != ruleset_version:
            raise ValueError("规则章节登记版本与当前战役绑定不一致")
        return _read_knowledge_source(session_id, ref["read_path"], max_chars, section=heading,
                                      exact_heading=True, local_only=True)
    return _read_bound_campaign_source(session_id, ref["read_path"], max_chars,
                                       sections=(heading,), exact_heading=True)


def _inspect_registered_sources(session_id, campaign_id, root, manifest):
    report = {"lookup_source_hashes": {}, "lookup_validation_errors": []}
    errors = report["lookup_validation_errors"]
    try:
        entries = _live_campaign_entries(manifest)
        links = campaign_sources.source_links(manifest, entries)
    except ValueError as exc:
        errors.append(f"资料索引无效：{exc}")
        return report
    linked_ids = {link["id"] for targets in links.values() for link in targets}
    version = _campaign_rule_binding(root, manifest).get("ruleset_version")
    for entry in entries.values():
        if entry["kind"] not in {"reference", "rule"} and entry["id"] not in linked_ids:
            continue
        ref = _registered_source(entry, campaign_id)
        for heading in entry["sections"]:
            try:
                source = _read_registered_source(session_id, ref, heading, ruleset_version=version, max_chars=1)
                report["lookup_source_hashes"][source["path"]] = source["sha256"]
            except (OSError, ValueError) as exc:
                errors.append(f"登记资料 {entry['id']}（{entry['path']} · {heading}）：{exc}")
    return report


def _campaign_scene_state(scene_id: Any, cast_ids: Any, entries: dict[str, dict[str, Any]],
                          location_name: Any = None) -> dict[str, Any]:
    if scene_id is not None and (not isinstance(scene_id, str) or entries.get(scene_id, {}).get("kind") != "scene"):
        raise ValueError("场景 ID 未在当前战役登记")
    if not isinstance(cast_ids, list) or len(cast_ids) > 30 or any(
        not isinstance(entry_id, str) or entries.get(entry_id, {}).get("kind") != "npc" for entry_id in cast_ids
    ) or len(set(cast_ids)) != len(cast_ids):
        raise ValueError("在场名单必须使用当前战役登记的唯一 NPC ID")
    result = {"scene_id": scene_id, "cast_ids": cast_ids}
    if location_name is not None:
        if (scene_id is not None or not isinstance(location_name, str)
                or not 1 <= len(location_name.strip()) <= 100 or location_name.strip() in entries):
            raise ValueError("未登记地点需要独立、稳定且简短的称呼")
        result["location_name"] = location_name.strip()
    return result


def _campaign_entry_names(entry: dict[str, Any]) -> set[str]:
    names = [entry["id"], entry["name"], *entry["aliases"]]
    if entry["kind"] in {"reference", "rule"} and len(entry["sections"]) == 1:
        names.append(entry["sections"][0].lstrip("#").strip())
    return {name.strip().casefold() for name in names}


def _matched_campaign_entries(entries: dict[str, dict[str, Any]], query: str) -> list[dict[str, Any]]:
    query = query.casefold()
    matches = []
    for entry in entries.values():
        terms = _campaign_entry_names(entry)
        length = max((len(term) for term in terms if re.search(
            (r"\b" + re.escape(term.strip().casefold()) + r"\b") if term.isascii()
            else re.escape(term.strip().casefold()), query)), default=0)
        if length:
            matches.append((length, entry))
    return [entry for _, entry in sorted(matches, key=lambda match: -match[0])]


def _explicit_campaign_lookup_target(query: str) -> str | None:
    command = re.fullmatch(
        r"(?:请\s*|帮我\s*|给我\s*|我想\s*)*(?:查阅|查找|查看|查|读|翻|核对|看)(?:一下|一看)?\s*(.+?)"
        r"(?:这一节|这一小节|那一节|那一小节|这个章节|该章节)?[。！!？?\s]*", query.strip(),
    )
    if not command:
        return None
    return command[1].strip().strip("「」『』《》“”\"'").strip().casefold()


def _unique_campaign_reference(entries: dict[str, dict[str, Any]], target: str) -> dict[str, Any] | None:
    matches = [entry for entry in entries.values() if target in _campaign_entry_names(entry)]
    if len(matches) == 1 and matches[0]["kind"] in {"reference", "rule"} and len(matches[0]["sections"]) == 1:
        return matches[0]
    return None


def _read_knowledge_source(session_id: str, relative: str, max_chars: int | None = None, offset: int = 0,
                           *, section: str | None = None, view: str | None = None,
                           authoring: bool = False, expected_revision: str | None = None,
                           local_only: bool = False, exact_heading: bool = False,
                           task_system_id: str | None = None) -> dict[str, Any]:
    if not isinstance(relative, str) or not relative.strip() or len(relative) > 240:
        raise ValueError("path must be a non-empty relative path")
    normalized = relative.strip().replace("\\", "/")
    rel_check = Path(normalized)
    if normalized.startswith("/") or ":" in normalized or ".." in rel_check.parts:
        raise ValueError("absolute paths and parent traversal are not allowed")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    for prefix in ("knowledge/Trpg-gm-workbench/", "Trpg-gm-workbench/"):
        if normalized.startswith(prefix):
            normalized = normalized[len(prefix):]
            break
    rel_path = Path(normalized)
    if rel_path.is_absolute() or ":" in normalized or ".." in rel_path.parts:
        raise ValueError("absolute paths and parent traversal are not allowed")
    if not (normalized.startswith(("GM_Training/", "Systems/")) or normalized in SHARED_KNOWLEDGE_DOCS):
        raise ValueError("只允许读取 GM_Training、已绑定系统和共享规程")
    if isinstance(section, str) and not section.strip():
        section = None
    if isinstance(view, str) and not view.strip():
        view = None
    if view is not None and view not in ("source", "brief", "full"):
        raise ValueError("view must be source, brief or full")
    if view in ("brief", "full") and section is not None:
        raise ValueError("Use view=source with a specific section, or select the whole brief or full file.")
    with db_connect() as conn:
        row = conn.execute("SELECT mode,binding_json FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    if not row:
        raise ValueError("session not found")
    binding = json.loads(row["binding_json"] or "{}")
    system_id, binding_conflict = _resolve_session_system(row["mode"], binding)
    if authoring and row["mode"] == "sandbox" and not system_id and not binding_conflict:
        system_id = task_system_id
    if not _knowledge_matches_phase(rel_path.as_posix(), authoring):
        raise ValueError("当前任务阶段不使用这份资料。")
    bound_system_source = normalized.startswith("Systems/") and normalized not in SHARED_KNOWLEDGE_DOCS
    if bound_system_source:
        if binding_conflict:
            raise ValueError(binding_conflict)
        if system_id is None:
            raise ValueError("当前 Session 没有已核验的系统绑定")
        parts = rel_path.parts
        if len(parts) < 3:
            raise ValueError("system source path must include a file under its bound system")
        if parts[2].casefold() == "campaigns":
            raise ValueError("系统规则入口不读取独立战役档案")
        requested_system = re.sub(r"[^a-z0-9]", "", parts[1].casefold())
        bound_system = re.sub(r"[^a-z0-9]", "", str(system_id).casefold())
        system_folder = _registered_system_folder(system_id)
        if not bound_system or (parts[1] != system_folder if system_folder else requested_system != bound_system):
            raise ValueError("只能读取当前 Session 已绑定的系统目录或本轮明确指定的系统目录")
    root = GM_WORKBENCH_PATH.resolve()
    candidate = (root / rel_path).resolve()
    if not candidate.is_relative_to(root):
        raise ValueError("source file is outside the Workbench")
    if candidate.suffix.lower() not in CAMPAIGN_DOC_SUFFIXES or (candidate.is_file() and candidate.stat().st_size > 2_000_000):
        raise ValueError("source file type or size is not allowed")
    raw, source_mode = (candidate.read_text(encoding="utf-8"), "local") if local_only else _read_source_text(normalized)
    if len(raw) > 2_000_000:
        raise ValueError("source file size is not allowed")
    digest = _knowledge_revision(raw, expected_revision)
    headings = GM_SKILL_SECTIONS.get(rel_path.name, ()) if normalized.startswith("GM_Training/") else ()
    brief_heading = headings[0] if headings else RUNTIME_BRIEF_HEADING
    if view is None:
        bare_read = section is None and max_chars is None and offset == 0
        has_brief = bare_read and re.search(r"(?m)^" + re.escape(brief_heading) + r"[ \t]*$", raw)
        view = "brief" if has_brief else "source"
    if view == "brief":
        section = brief_heading
    if section is not None:
        exact = exact_heading or bool(expected_revision and isinstance(section, str) and section.startswith("#"))
        raw = _named_markdown_section(raw, section, exact_heading=exact)
    start, end = _source_window(raw, offset, max_chars)
    return {"path": str(candidate.relative_to(root)).replace("\\", "/"),
            "chars": len(raw), "sha256": digest, "section": section,
            "offset": start, "excerpt": raw[start:end], "truncated": end < len(raw),
            "next_offset": end if end < len(raw) else None, "source": source_mode,
            "source_role": "bound_system_reference" if bound_system_source else "gm_training_reference",
            "view": view}


def create_state_proposal(session_id: str, changes: dict[str, Any], reason: str, request_key: str = "") -> dict[str, Any]:
    if not isinstance(changes, dict) or not changes or len(changes) > 30:
        raise ValueError("changes must be a non-empty object with at most 30 keys")
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
        raise ValueError("reason must be 1-500 characters")
    if any(not isinstance(k, str) or not k.strip() or k.startswith("_") for k in changes):
        raise ValueError("state keys must be non-empty public names")
    try:
        encoded = json.dumps(changes, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError):
        raise ValueError("changes must contain JSON-compatible values")
    if len(encoded) > 8000:
        raise ValueError("proposal payload exceeds 8000 characters")

    proposal_id = uuid.uuid4().hex
    stamp = now_iso()
    try:
        with db_connect() as conn:
            session = conn.execute("SELECT state_revision FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
            if not session:
                raise ValueError("session not found")
            if request_key:
                existing = conn.execute("SELECT * FROM gm_proposals WHERE session_id=? AND request_key=?",
                                        (session_id, request_key)).fetchone()
                if existing:
                    return {"proposal_id": existing["id"], "status": existing["status"],
                            "base_revision": existing["base_revision"], "changes": json.loads(existing["proposal_json"]),
                            "reason": existing["reason"], "notice": "已存在相同请求的提案；未重复创建。"}
            revision = int(session["state_revision"])
            conn.execute("INSERT INTO gm_proposals(id,session_id,proposal_json,reason,status,base_revision,request_key,created_at) "
                         "VALUES(?,?,?,?,?,?,?,?)",
                         (proposal_id, session_id, encoded, reason.strip(), "pending", revision, request_key or None, stamp))
            conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                         "VALUES(?,?,?,?,?,?,?,?)",
                         (session_id, "state_proposal", "gm", "model_proposal",
                          json.dumps({"proposal_id": proposal_id, "changes": changes, "reason": reason.strip()}, ensure_ascii=False),
                          revision, f"proposal:{proposal_id}", stamp))
    except sqlite3.IntegrityError:
        if request_key:
            with db_connect() as conn:
                existing = conn.execute("SELECT * FROM gm_proposals WHERE session_id=? AND request_key=?",
                                        (session_id, request_key)).fetchone()
            if existing:
                return {"proposal_id": existing["id"], "status": existing["status"],
                        "base_revision": existing["base_revision"], "changes": json.loads(existing["proposal_json"]),
                        "reason": existing["reason"], "notice": "已存在相同请求的提案；未重复创建。"}
        raise
    return {"proposal_id": proposal_id, "status": "pending_user_approval", "base_revision": revision,
            "changes": changes, "reason": reason.strip(), "notice": "状态尚未改变，必须由玩家明确批准。"}


def _inspect_campaign_preflight(session_id: str) -> dict[str, Any]:
    """Generic deterministic Engineering Preflight driven by system and Campaign declarations."""
    with db_connect() as conn:
        row = conn.execute("SELECT mode,binding_json,state_revision FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    if not row:
        raise ValueError("session not found")
    binding = json.loads(row["binding_json"] or "{}")
    campaign_id = binding.get("campaign_id")
    if row["mode"] != "campaign" or not campaign_id:
        return {"bound": False, "mode": row["mode"], "status": "not_bound"}

    campaign_root = _campaign_root().resolve()
    root = (campaign_root / str(campaign_id)).resolve()
    if not root.is_relative_to(campaign_root) or root == campaign_root or not root.is_dir():
        return {"bound": True, "campaign_id": campaign_id, "error": "Bound Campaign directory is unavailable"}
    manifest_path = (root / "PREFLIGHT_RUNTIME_MANIFEST.json").resolve()
    if not manifest_path.is_relative_to(root) or not manifest_path.is_file():
        return {"bound": True, "campaign_id": campaign_id, "error": "PREFLIGHT_RUNTIME_MANIFEST.json is missing"}
    manifest_bytes = manifest_path.read_bytes()
    try:
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        return {"bound": True, "campaign_id": campaign_id, "error": "Invalid Preflight Manifest: " + str(exc)}
    if manifest.get("schema") != "trpg-campaign-preflight-manifest-v2":
        return {"bound": True, "campaign_id": campaign_id, "error": "Campaign Manifest must use trpg-campaign-preflight-manifest-v2"}
    if manifest.get("campaign_id") != campaign_id:
        return {"bound": True, "campaign_id": campaign_id, "error": "Preflight manifest campaign_id mismatch"}

    lookup_report = _inspect_registered_sources(session_id, campaign_id, root, manifest) if any(
        key in manifest for key in ("lookup_sections", "rule_sections", "source_links")
    ) else {}
    system_id = str(manifest.get("system_id") or "")
    try:
        adapter_module, adapter_path = _load_system_preflight_adapter(system_id, str(manifest.get("system_adapter") or ""))
    except Exception as exc:
        return {"bound": True, "mode": row["mode"], "campaign_id": campaign_id, **lookup_report,
                "error": "System preflight adapter unavailable: " + str(exc)}

    campaign_adapter = manifest.get("campaign_adapter") or {}
    binding_path = str(campaign_adapter.get("system_binding_path") or "SYSTEM_BINDING.md")
    file_contents: dict[str, str] = {}
    files, start_files = [], []
    checkpoint_data = None
    checkpoint_bytes = None

    for entry in manifest.get("preflight_read", []) or []:
        if not isinstance(entry, dict):
            return {"bound": True, "campaign_id": campaign_id, "error": "preflight_read entries must be objects"}
        relative = str(entry.get("path") or "")
        item = {"path": relative, "purpose": entry.get("purpose"), "present": False}
        try:
            candidate = _safe_campaign_source(root, relative)
            raw_bytes = candidate.read_bytes()
            raw = raw_bytes.decode("utf-8")
            item.update({"present": True, "bytes": len(raw_bytes), "sha256": hashlib.sha256(raw_bytes).hexdigest()})
            file_contents[relative] = raw
            excerpt_chars = int(entry.get("excerpt_chars", 0) or 0)
            if excerpt_chars and not entry.get("checkpoint"):
                item["excerpt"] = raw[:max(0, min(excerpt_chars, 12000))]
            if entry.get("checkpoint"):
                if checkpoint_data is not None:
                    item["parse_error"] = "Manifest declares more than one checkpoint file"
                else:
                    checkpoint_bytes = raw_bytes
                    checkpoint_data = json.loads(raw)
        except Exception as exc:
            item["error"] = str(exc)
            item["present"] = False
        files.append(item)

    for entry in manifest.get("read_on_start_only", []) or []:
        if not isinstance(entry, dict):
            start_files.append({"path": "", "purpose": None, "present": False, "error": "entry must be an object"})
            continue
        relative = str(entry.get("path") or "")
        try:
            _safe_campaign_source(root, relative)
            start_files.append({"path": relative, "purpose": entry.get("purpose"), "present": True})
        except Exception as exc:
            start_files.append({"path": relative, "purpose": entry.get("purpose"), "present": False, "error": str(exc)})

    opening_source = campaign_adapter.get("opening_source") or {}
    opening_status = None
    if opening_source:
        relative = str(opening_source.get("path") or "")
        try:
            _safe_campaign_source(root, relative)
            opening_status = {"path": relative, "present": True}
        except Exception as exc:
            opening_status = {"path": relative, "present": False, "error": str(exc)}

    if binding_path not in file_contents:
        try:
            file_contents[binding_path] = _safe_campaign_source(root, binding_path).read_text(encoding="utf-8")
        except Exception as exc:
            return {"bound": True, "campaign_id": campaign_id, "error": "System binding file unavailable: " + str(exc)}
    system_binding = _parse_system_binding(file_contents.get(binding_path, ""))
    validation_errors = []
    if system_binding.get("system_id") != system_id:
        validation_errors.append("Campaign SYSTEM_BINDING system_id does not match Manifest system_id")

    expected_runtime_id = manifest.get("runtime_campaign_id") or campaign_id
    if checkpoint_data is not None:
        checkpoint_binding = checkpoint_data.get("binding") or {}
        runtime = checkpoint_data.get("runtime_state") or {}
        checkpoint_runtime_id = checkpoint_binding.get("campaign_id")
        checkpoint = {
            "revision": checkpoint_data.get("revision"),
            "runtime_campaign_id": checkpoint_runtime_id,
            "campaign_id_matches_manifest": checkpoint_runtime_id == expected_runtime_id,
            "ruleset": checkpoint_binding.get("ruleset"),
            "ruleset_version": checkpoint_binding.get("ruleset_version"),
            "character_bindings": sorted((checkpoint_binding.get("character_bindings") or {}).keys()),
            "resource_character_ids": sorted((runtime.get("characters") or {}).keys()),
            "damage_target_ids": sorted((runtime.get("damage_targets") or {}).keys()),
        }
    else:
        checkpoint = None

    if checkpoint_data is not None:
        validator = getattr(adapter_module, "validate_preflight", None)
        if not callable(validator):
            validation_errors.append("System adapter does not implement validate_preflight")
        else:
            try:
                validation_errors.extend(str(x) for x in (validator(root, manifest, checkpoint_data, system_binding) or []))
            except Exception as exc:
                validation_errors.append("System adapter validation failed: " + type(exc).__name__ + ": " + str(exc))
    validation_errors.extend(_campaign_adapter_validation_errors(root, manifest, checkpoint_data, file_contents))
    live_report = {}
    if "opening_scene_id" in manifest or "lookup_sections" in manifest:
        live_report["live_source_hashes"] = {}
        try:
            for entry in _live_campaign_entries(manifest).values():
                if entry["kind"] in {"reference", "rule"}:
                    continue
                try:
                    result = _read_bound_campaign_source(session_id, entry["path"], sections=tuple(entry["sections"]),
                                                         access_mode="live_context", exact_heading=True)
                    live_report["live_source_hashes"][result["path"]] = result["sha256"]
                    dialogue_sections = entry.get("l3_agent", {}).get("dialogue_sections", ())
                    if dialogue_sections:
                        _read_bound_campaign_source(session_id, entry["path"], sections=tuple(dialogue_sections),
                                                    access_mode="live_context", exact_heading=True)
                    for source in entry.get("l3_agent", {}).get("sources", []):
                        result = _read_bound_campaign_source(
                            session_id, source["path"], sections=tuple(source["sections"]),
                            access_mode="l3_agent", exact_heading=True,
                        )
                        live_report["live_source_hashes"][result["path"]] = result["sha256"]
                except (ValueError, OSError) as exc:
                    validation_errors.append(f"登记资料 {entry['id']}（{entry['path']}）：{exc}")
        except (ValueError, OSError, UnicodeError) as exc:
            validation_errors.append(f"现场资料登记不可用：{exc}")

    gm_preflight_sources = []
    for entry in _campaign_preflight_entries(campaign_adapter, binding):
        relative = str(entry.get("path") or "") if isinstance(entry, dict) else ""
        try:
            candidate = _safe_campaign_source(root, relative)
            gm_preflight_sources.append({"path": relative, "present": True,
                                         "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest(),
                                         "required": bool(entry.get("required", True))})
        except Exception as exc:
            gm_preflight_sources.append({"path": relative, "present": False,
                                         "required": bool(entry.get("required", True)), "error": str(exc)})

    system_gm_preflight_sources = []
    system_root = Path(adapter_module.__dict__.get("_TRPG_SYSTEM_ROOT", "")).resolve()
    for entry in getattr(adapter_module, "GM_PREFLIGHT_SOURCES", []) or []:
        relative = str(entry.get("path") or "")
        candidate = (GM_WORKBENCH_PATH / relative).resolve()
        try:
            if not candidate.is_relative_to(system_root) or not candidate.is_file():
                raise ValueError("source is outside the bound system directory or missing")
            system_gm_preflight_sources.append({"path": relative, "present": True,
                                                "required": bool(entry.get("required", True)),
                                                "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest()})
        except Exception as exc:
            system_gm_preflight_sources.append({"path": relative, "present": False,
                                                "required": bool(entry.get("required", True)), "error": str(exc)})

    gm_source_hashes = {
        item["path"]: item.get("sha256")
        for item in gm_preflight_sources + system_gm_preflight_sources if item.get("present")
    }
    for item in gm_preflight_sources + system_gm_preflight_sources:
        if not item.get("present") and item.get("required", True):
            validation_errors.append("Required GM Preflight source unavailable: " + str(item.get("path")))

    gm_core_source_hashes = {}
    for label, relative in GM_FILES.items():
        candidate = (GM_WORKBENCH_PATH / relative).resolve()
        if not candidate.is_relative_to(GM_WORKBENCH_PATH.resolve()) or not candidate.is_file():
            validation_errors.append("Required GM core source unavailable: " + relative)
            continue
        gm_core_source_hashes[relative] = hashlib.sha256(candidate.read_bytes()).hexdigest()

    adapter_bytes = adapter_path.read_bytes()
    return {
        "bound": True, "mode": row["mode"], "campaign_id": campaign_id,
        "campaign_name": manifest.get("campaign_name"),
        "session_status": binding.get("status", "preparation"),
        "session_state_revision": row["state_revision"],
        "manifest_schema": manifest.get("schema"),
        "manifest_campaign_id_matches_binding": manifest.get("campaign_id") == campaign_id,
        "all_preflight_files_present": bool(files) and all(item.get("present") for item in files),
        "start_files": start_files,
        "all_start_files_present": all(item.get("present") for item in start_files),
        "opening_source": opening_status,
        "checkpoint_parsed": checkpoint is not None,
        "checkpoint": checkpoint,
        "files": files,
        "system_id": system_id,
        "system_binding": system_binding,
        "system_adapter_path": str(manifest.get("system_adapter") or ""),
        "system_adapter_sha256": hashlib.sha256(adapter_bytes).hexdigest(),
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "checkpoint_sha256": hashlib.sha256(checkpoint_bytes).hexdigest() if checkpoint_bytes else None,
        "campaign_adapter": campaign_adapter,
        "runtime_character_bindings": manifest.get("runtime_character_bindings", {}),
        "gm_preflight_sources": gm_preflight_sources,
        "system_gm_preflight_sources": system_gm_preflight_sources,
        "gm_preflight_source_hashes": gm_source_hashes,
        "gm_core_source_hashes": gm_core_source_hashes,
        **live_report,
        **lookup_report,
        "validation_errors": list(dict.fromkeys(validation_errors + lookup_report.get("lookup_validation_errors", []))),
        "notice": "Engineering Preflight is read-only; it does not initialize resources or authorize scene entry.",
    }

def _inspect_campaign_binding(session_id: str) -> dict[str, Any]:
    with db_connect() as conn:
        row = conn.execute("SELECT mode,binding_json FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    if not row:
        raise ValueError("session not found")
    binding = json.loads(row["binding_json"] or "{}")
    if row["mode"] != "campaign" or not binding.get("campaign_id"):
        return {"bound": False, "mode": row["mode"], "status": "not_bound",
                "notice": "当前会话没有正式 Campaign 绑定；知识检索命中不等于战役绑定。"}
    report = _inspect_campaign_preflight(session_id)
    return {
        "bound": bool(report.get("bound")), "mode": row["mode"],
        "campaign_id": binding.get("campaign_id"),
        "campaign_title": binding.get("campaign_title") or report.get("campaign_name"),
        "status": binding.get("status", "preparation"),
        "system_id": report.get("system_id"),
        "manifest_schema": report.get("manifest_schema"),
        "required_files": {
            item.get("path"): {"present": bool(item.get("present")), "loaded": False,
                               "sha256": item.get("sha256"), "error": item.get("error")}
            for item in report.get("files", [])
        },
        "source_count": sum(bool(item.get("present")) for item in report.get("files", [])),
        "engineering_preflight_blockers": _campaign_preflight_blockers(report),
        "lookup_validation_errors": report.get("lookup_validation_errors", []),
        **({"live_source_count": len(report["live_source_hashes"])} if "live_source_hashes" in report else {}),
        "notice": "绑定状态来自服务端 GM Session；本检查只读，不代表 GM Preflight 已完成。",
    }

def _read_bound_campaign_source(session_id: str, relative: str, max_chars: int | None = None, offset: int = 0,
                                *, section: str | None = None,
                                sections: tuple[str, ...] = (),
                                access_mode: str = "interactive", exact_heading: bool = False,
                                expected_revision: str | None = None) -> dict[str, Any]:
    if not isinstance(relative, str) or not relative.strip() or len(relative) > 240:
        raise ValueError("path must be a non-empty relative path")
    with db_connect() as conn:
        row = conn.execute("SELECT mode,binding_json FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    if not row:
        raise ValueError("session not found")
    binding = json.loads(row["binding_json"] or "{}")
    if row["mode"] != "campaign" or not binding.get("campaign_id"):
        raise ValueError("当前会话没有绑定正式 Campaign")
    campaign_root = _campaign_root().resolve()
    root = (campaign_root / binding["campaign_id"]).resolve()
    if not root.is_relative_to(campaign_root) or root == campaign_root:
        raise ValueError("当前绑定 Campaign 路径无效")
    relative = relative.strip().replace("\\", "/")
    campaign_prefix = root.relative_to(campaign_root.parent).as_posix() + "/"
    if relative.casefold().startswith(campaign_prefix.casefold()):
        relative = relative[len(campaign_prefix):]
    try:
        candidate = _safe_campaign_source(root, relative)
    except ValueError as exc:
        raise ValueError("资料路径无效，或不在当前绑定 Campaign 目录内") from exc
    if candidate.suffix.lower() not in CAMPAIGN_DOC_SUFFIXES:
        raise ValueError("资料类型不允许作为 Campaign 文本来源读取")
    manifest_path = (root / "PREFLIGHT_RUNTIME_MANIFEST.json").resolve()
    if manifest_path.is_relative_to(root) and manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        normalized_source = relative if relative.startswith("source/") else candidate.relative_to(root).as_posix()
        restriction = next(
            (item for item in (manifest.get("campaign_adapter") or {}).get("restricted_sources", [])
             if str(item.get("path") or "").replace("\\", "/").casefold() == normalized_source.casefold()),
            None,
        )
        if restriction:
            access = (restriction.get("access") or {}).get(access_mode)
            if not isinstance(access, dict):
                raise ValueError("该人物资料是 Manifest 限制来源；当前读取方式不在允许范围内。仅允许读取明确授权的精简片段、GM Preflight 或开场摘编。")
            requested_sections = tuple(sections) if sections else ((section,) if section else ())
            allowed_sections = access.get("sections")
            if requested_sections:
                if allowed_sections is not None and "*" not in allowed_sections:
                    normalize_heading = lambda value: str(value).strip().lstrip("#").strip()
                    allowed_normalized = {normalize_heading(value): value for value in allowed_sections}
                    unknown = {
                        value for value in requested_sections
                        if normalize_heading(value) not in allowed_normalized
                    }
                    if unknown:
                        raise ValueError("该来源不允许读取所请求的完整章节：" + "、".join(sorted(unknown)))
                    exact_sections = tuple(allowed_normalized[normalize_heading(value)] for value in requested_sections)
                    if all(heading.startswith("#") for heading in exact_sections):
                        sections = exact_sections
                        exact_heading = True
            elif not access.get("allow_full", False):
                raise ValueError("该来源只允许读取 Manifest 指定的精简片段，不允许读取全文。")
    raw = candidate.read_text(encoding="utf-8")
    digest = _knowledge_revision(raw, expected_revision)
    if sections:
        raw = "\n\n".join(_named_markdown_section(raw, heading, exact_heading=exact_heading) for heading in sections)
    elif section is not None:
        raw = _named_markdown_section(raw, section, exact_heading=exact_heading and isinstance(section, str) and section.startswith("#"))
    start, end = _source_window(raw, offset, max_chars)
    display_path = (root / relative) if relative.startswith("source/") else candidate
    return {"path": display_path.relative_to(campaign_root.parent).as_posix(),
            "chars": len(raw), "sha256": digest, "section": section,
            "offset": start, "excerpt": raw[start:end], "truncated": end < len(raw),
            "next_offset": end if end < len(raw) else None,
            "source_role": "bound_campaign_reference_readonly"}

def _last_user_message_text(messages: list[dict[str, Any]]) -> str:
    for item in reversed(messages):
        if item.get("role") == "user":
            return str(item.get("content", "")).strip()
    return ""


def _triangle_rule_topics(text: str) -> set[str]:
    patterns = {
        "roll": r"请求机构|默认失败|三重升华|稳定性|力竭|六[枚颗]四面骰|(?<![a-z0-9])(?:ask the agency|6d4|triscendence|stability|burnout)(?![a-z0-9])",
        "qa": r"素质保证|(?<![a-z0-9])QA(?![a-z0-9])",
        "chaos": r"混沌|(?<![a-z0-9])chaos(?![a-z0-9])",
    }
    return {topic for topic, pattern in patterns.items() if re.search(pattern, text, re.IGNORECASE)}


def _classify_context_route(messages: list[dict[str, Any]], mode: str,
                            binding: dict[str, Any], bound_system_id: str | None = None) -> dict[str, Any]:
    """Choose a small, deterministic source set before the request reaches the model."""
    text = _last_user_message_text(messages)
    authoring_workflow = binding.get("authoring_workflow")
    if mode == "sandbox" and isinstance(authoring_workflow, str) and authoring_workflow in AUTHORING_WORKFLOWS:
        selected = [AUTHORING_WORKFLOWS[authoring_workflow].removeprefix("## ")]
        if authoring_workflow == "prep":
            selected.extend(("模组资料", "交接"))
        return {"profile": authoring_workflow, "selected_sources": selected,
                "reason": "从工作台开启的独立桌外对话。",
                "needs_system_rules": False, "system_rules_kind": None}
    start = _explicit_start_authorized(messages)
    scene_sources = list(GM_FILES)
    base_sources = ["GM Runtime Context", "公正裁决"]
    if mode == "campaign" and binding.get("status") == "active" and _is_save_session_request(text):
        return {"profile": "save_session", "selected_sources": ["会话恢复", "交接"],
                "reason": "保存本场进展和续接资料。", "needs_system_rules": False, "system_rules_kind": None}
    opening_restart = (mode == "campaign" and binding.get("status") == "active"
                       and _is_opening_restart_request(text))
    if _is_test_start_request(text):
        return {"profile": "opening_test", "selected_sources": scene_sources,
                "reason": "测试开始装入人物模拟与叙事呈现运行章节。",
                "needs_system_rules": False, "system_rules_kind": None}
    if start or opening_restart:
        return {"profile": "opening", "selected_sources": scene_sources,
                "reason": "明确开始或重开场景：需要开场叙事和人物运行规范。",
                "needs_system_rules": False, "system_rules_kind": None}

    debug_intent = re.search(
        r"(?i)(?:\bapi\b|上游模型|上游请求|提示词|system prompt|工具调用|服务端|github|git同步|"
        r"(?:上下文|prompt|token|[^\s]+\.md).*(?:载入|加载|读取|装配|预算|用量|缓存)|"
        r"(?:载入|加载|装配|排查).*(?:上下文|skill|提示词)|(?:服务|运行|请求)日志)", text)
    roll_intent = re.search(
        r"(?i)(?:判定|检定|掷骰|反应骰|投掷|骰子|暴击|攻击|伤害|施法|\b(?:dice|roll|damage|attack|spellcast|reaction)\b)", text)
    resource_intent = re.search(
        r"(?i)(?:护甲|生命值|休整|希望点|恐惧点|压力值|"
        r"(?:标记|清除|获得|消耗|花费|剩余|恢复|减少|增加).{0,5}(?:希望|恐惧|压力|资源|生命)|"
        r"(?:希望|恐惧|压力|资源).{0,5}(?:多少|上限|余额|点数|格|消耗|恢复)|"
        r"\b(?:hp|armor|hope|fear|stress)\b)", text)
    bound_system = _system_id_key(bound_system_id)
    triangle_topics = _triangle_rule_topics(text) if bound_system == "triangleagency" else set()
    blades_threat = bound_system == "bladesinthedark" and bool(re.search(r"威胁骰|刀锋|(?<![a-z0-9])(?:threat dice|threat roll|blade)(?![a-z0-9])", text, re.I))
    blades_core = bound_system == "bladesinthedark" and bool(re.search(r"行动骰|行动评级|零骰|(?<![a-z0-9])(?:action roll|0d)(?![a-z0-9])", text, re.I))
    mothership_rules = bound_system == "mothership" and bool(
        re.search(r"属性检定|豁免|惊恐|压力|修理程序|故障时钟|\b(?:d100|panic)\b", text, re.I)
    )
    cairn_sections = tuple(section for section, pattern in (
        ("## 三属性豁免", r"豁免|检定|d20|\bsaves?\b"),
        ("## 伤害与重伤", r"伤害|重伤|护甲|攻击|\b(?:damage|armor)\b"),
        ("## 伤疤", r"伤疤|伤痕|\bscars?\b"),
        ("## 恢复与救助", r"恢复|短休|急救|绷带|救助|\b(?:healing|recovery)\b"),
    ) if bound_system == "cairn" and re.search(pattern, text, re.I))
    roll_intent = roll_intent or "roll" in triangle_topics or blades_threat or blades_core or mothership_rules or bool(cairn_sections)
    resource_intent = resource_intent or bool(triangle_topics & {"qa", "chaos"})
    rules_intent = roll_intent or resource_intent or re.search(r"规则|裁定|难度|阈值|不可逆|致命后果", text)
    character_intent = re.search(
        r"(?i)(?:\bnpc\b|同伴|伙伴|队友|人物卡|角色卡|人物动机|人物关系|角色性格|"
        r"说话方式|说话声音|对话|交谈|闲聊|随口问|长谈|对某人说|问问|询问.*(?:她|他|npc|伙伴)|角色扮演|"
        r"我.{0,5}(?:问|询问|交谈|说)|(?:她|他|npc|同伴|伙伴).{0,8}(?:说|问|回答|开口|回应))", text)
    recent_assistant_text = "\n".join(str(item.get("content", "")) for item in messages[-4:-1]
                                       if item.get("role") == "assistant")
    ongoing_character_thread = bool(re.search(
        r"(?i)(?:\bnpc\b|同伴|伙伴|队友|人物卡|角色卡|说话|回答|对话|交谈|"
        r"[“「][^”」]{1,100}[”」])", recent_assistant_text))
    scene_intent = re.search(
        r"(?i)(?:场景|开场|继续|我(?:走|去|看|问|说|摸|查|调查|尝试|攻击|施法|帮助|移动|行动)|"
        r"玩家行动|现场|叙事|描写|描述|发生了什么|接下来)", text)
    if (mode == "campaign" and binding.get("status") == "active" and l3_npc.COMBAT_TERMS.search(text)
            and re.search(r"不出手|各自判断|各自决定|要扑|出剑|(?:让|请).{0,24}(?:挡|攻击|施放|冲|掩护)", text)):
        scene_intent = True
    if "roll" in triangle_topics and re.search(r"我.{0,8}请求机构", text):
        scene_intent = True

    if mode == "campaign" and _is_simple_preflight_request(text):
        return {"profile": "preflight", "selected_sources": scene_sources,
                "reason": "初始化本场会话，核对开场或续接所需的资料、状态和授权范围。",
                "needs_system_rules": False, "system_rules_kind": None}
    if debug_intent:
        return {"profile": "debug", "selected_sources": base_sources + ["资料读取"],
                "reason": "资料定位或平台诊断。", "needs_system_rules": False, "system_rules_kind": None}

    explicit_task = re.sub(r"^(?:(?:请|麻烦|帮我|我们|现在|先|正式|做一次|进行)\s*)+", "", text.strip())
    authoring_task = re.sub(r"^继续\s*", "", explicit_task)
    system_prefix = re.match(
        r"^(?:按照|按|使用|采用|基于|用)\s*[^。！？\n]{1,38}?(?=建卡|车卡|验卡|角色创建|"
        r"制作|创建|重做|核验|为[^。！？\n]{1,24}备团|备团|准备|设计|创作|改编|找|搜|推荐|选本)",
        authoring_task,
    )
    if system_prefix and _mentioned_systems(system_prefix[0]):
        authoring_task = authoring_task[system_prefix.end():]
    if re.match(r"(?:\$trpg-module-selection\b|选本|模组(?:检索|推荐)|(?:选用|挑选|寻找|搜|找|推荐|选)[^。！？\n]{0,24}(?:模组|冒险))", authoring_task):
        return {"profile": "module_selection", "selected_sources": ["模组检索与选本"],
                "reason": "桌外选用模组，核对版本、来源与桌面体验。", "needs_system_rules": False, "system_rules_kind": None}
    if re.match(r"(?i)(?:\$trpg-module-design\b|模组设计|遭遇设计|score\s*设计|(?:原创|设计|创作|编写|改编)[^。！？\n]{0,24}(?:模组|遭遇|score))", authoring_task):
        return {"profile": "design", "selected_sources": ["模组设计"],
                "reason": "桌外模组或遭遇创作。", "needs_system_rules": False, "system_rules_kind": None}
    independent_prep_review = re.match(
        r"(?:(?:用|请)?(?:独立|高级)模型[：: ]*|独立)(?:做|执行|进行)?[ ]*(?:备团[ ]*(?:复核|复审|审核|QA)|Prep[ ]+QA|(?:复核|复审|审核)备团)",
        authoring_task, re.I,
    )
    prep_review = re.match(r"(?:备团[ ]*(?:复核|复审|审核|QA)|(?:检查|复核|审核|复审)备团)", authoring_task, re.I)
    if independent_prep_review or prep_review or re.match(
        r"(?:\$trpg-session-prep\b|(?:开始)?备团|为[^。！？\n]{1,24}备团|模组备团|"
        r"准备(?:本场|(?:新)?模组)|新模组|验收准备)", authoring_task
    ):
        selected = ["备团"]
        if prep_review or independent_prep_review:
            selected.append("备团复核")
        if independent_prep_review:
            selected.append("独立备团复核")
        return {"profile": "prep", "selected_sources": selected,
                "reason": "准备可调用的战役和 Session 资料。", "needs_system_rules": False, "system_rules_kind": None}
    if re.match(
        r"(?:\$trpg-character-creation\b|建卡|车卡|验卡|角色创建|"
        r"(?:给我)?(?:做|制作|创建|重做|核验)[^。！？\n]{0,24}(?:人物卡|角色卡))", authoring_task
    ):
        return {"profile": "character_creation", "selected_sources": ["人物卡制作"],
                "reason": "桌外创建或核验人物卡。", "needs_system_rules": False, "system_rules_kind": None}
    procedure_routes = (
        ("resume", r"续团|跨会话|恢复(?:会话|战役|进度)|(?:生成|查看|核对)?交接(?:包|记录|说明)?", ["会话恢复", "运行与纠错"]),
        ("repair", r"修复(?:状态冲突|存档|错误记录)|核对(?:运行状态|状态冲突)|处理(?:剧透|证据污染)", ["运行与纠错", "会话恢复"]),
        ("closeout", r"结团|(?:结束|结算)(?:本场|模组|战役)|核对结团", ["结团结算", "运行与纠错"]),
        ("review", r"复盘|审查(?:本场|本次|这次|叙事|会话|跑团)", ["叙事复盘", "评估"]),
        ("character_card", r"(?:查看|展示|显示|给我看).{0,24}(?:人物卡|角色卡)", ["人物卡呈现"]),
    )
    for profile, pattern, extra_sources in procedure_routes:
        if re.match(pattern, explicit_task):
            return {"profile": profile, "selected_sources": base_sources + extra_sources,
                    "reason": "按明确的桌外工作调用运行摘编。", "needs_system_rules": False, "system_rules_kind": None}

    evidence_intent = re.search(r"证词|口供|证据|线索|印证|署名|目击|辨认来源|核对说法", text)
    transition_intent = re.search(r"换场|转场|切换场景|次日|第二天|隔天|启程|出发(?:前往|去)", text)
    if evidence_intent:
        scene_sources += ["证据与知情"]
    if transition_intent:
        scene_sources += ["场景连续性"]
    if rules_intent:
        if character_intent:
            profile = "rules_character"
            selected = scene_sources
            reason = "本轮同时涉及规则裁定和人物互动。"
        elif scene_intent or evidence_intent or transition_intent:
            profile = "rules_scene"
            selected = scene_sources
            reason = "本轮同时涉及规则裁定和现场行动。"
        else:
            profile = "rules"
            selected = ["GM Runtime Context", "公正裁决"]
            reason = "本轮需要规则或资源裁定；装入公平裁定基线和相应系统规则章节。"
        selected = selected + ["掷骰路由", "系统隔离"]
        system_rules_kind = "roll" if roll_intent else ("resource" if resource_intent else "general")
        blades_sections = tuple(section for needed, section in (
            (blades_threat, "## Threat Dice 与刀锋"), (blades_core, "## 核心行动骰"),
        ) if needed)
        return {"profile": profile, "selected_sources": selected, "reason": reason,
                **({"blades_checks": blades_sections} if blades_sections else {}),
                **({"cairn_check_sections": cairn_sections} if cairn_sections else {}),
                "needs_system_rules": True, "system_rules_kind": system_rules_kind}
    if character_intent or ongoing_character_thread:
        return {"profile": "character_scene", "selected_sources": scene_sources,
                "casual_dialogue": bool(
                    not (evidence_intent or transition_intent)
                    and re.search(r"闲聊|随口问|本来.{0,10}(?:想|做|打算)|平时.{0,6}(?:喜欢|爱|想)|喜欢.{0,8}(?:吃|喝|穿|什么)|最爱.{0,6}(?:吃|喝|什么)", text)
                    and not re.search(r"秘密|隐瞒|承诺|同意|拒绝|说服|威胁|交易|谈判|抉择|答应|调查|查证|传闻|动手|逃跑|"
                                      r"搬动|开启|打开|进入|前往|跟上|撤离|离开|水位|伤口|追问真相|各自决定|"
                                      r"长谈|长篇|长段|长台词|详细讲|慢慢讲|完整讲|从头讲|坦白|独立模拟|NPC\s+Agent", text, re.I)
                ),
                "reason": ("本轮涉及 NPC、伙伴或人物对话；装入人物模拟和现场呈现章节。"
                           if character_intent else "本轮延续近期人物互动；装入人物模拟和现场呈现章节。"),
                "needs_system_rules": False, "system_rules_kind": None}
    return {"profile": "scene", "selected_sources": scene_sources,
            "reason": "普通游玩持续应用人物与叙事短章节，按需读取细节。",
            "needs_system_rules": False, "system_rules_kind": None}


def _system_id_key(system_id: str | None) -> str:
    return re.sub(r"[^a-z0-9]", "", (system_id or "").casefold())


def _resolve_session_system(mode: str, binding: dict[str, Any]) -> tuple[str | None, str | None]:
    session_system = str(binding["system_id"]) if binding.get("system_id") else None
    if mode != "campaign" or not binding.get("campaign_id"):
        return session_system, None
    campaign_id = str(binding["campaign_id"])
    if "/" in campaign_id or "\\" in campaign_id or campaign_id in {".", ".."}:
        return None, None
    campaign_root = _campaign_root().resolve()
    root = (campaign_root / campaign_id).resolve()
    if root == campaign_root or not root.is_relative_to(campaign_root) or not root.is_dir():
        return None, None
    manifest_path = (root / "PREFLIGHT_RUNTIME_MANIFEST.json").resolve()
    manifest = {}
    try:
        if manifest_path.is_relative_to(root) and manifest_path.is_file():
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                manifest = data
    except (OSError, ValueError):
        pass
    manifest_system = manifest.get("system_id")
    manifest_system = manifest_system if isinstance(manifest_system, str) and manifest_system.strip() else None
    rules_system = _campaign_rule_binding(root, manifest).get("system_id")
    candidates = [candidate for candidate in (manifest_system, rules_system, session_system) if candidate]
    if len({_system_id_key(candidate) for candidate in candidates}) > 1:
        return None, "会话、战役清单与 SYSTEM_BINDING 的系统标识冲突。请先核对正式绑定。"
    return (candidates[0] if candidates else None), None

def _is_opening_restart_request(text: str) -> bool:
    if not text:
        return False
    if any(phrase in text for phrase in ("不要重新开场", "别重新开场", "不需要重开场", "先别重开", "不用重开场")):
        return False
    return any(phrase in text for phrase in (
        "重新开场", "再开场", "重开场", "重写开场", "重新叙述开场", "重新开始这一场", "restart opening"
    ))


def _load_campaign_play_context(session_id: str, campaign_id: str, *, location_path: str,
                                include_roll_profile: bool, state: dict[str, Any], query: str,
                                opening: bool, include_scene: bool,
                                lookup_target: str | None) -> tuple[str, list[dict[str, Any]], dict[str, Any] | None]:
    root = (_campaign_root() / campaign_id).resolve()
    manifest = (root / "PREFLIGHT_RUNTIME_MANIFEST.json").resolve()
    if not manifest.is_relative_to(root) or not manifest.is_file():
        if state.get("campaign_play"):
            raise HTTPException(status_code=503, detail="当前场景的战役清单不可用")
        return "", [], None
    raw_manifest = manifest.read_bytes()
    data = json.loads(raw_manifest)
    entries = _live_campaign_entries(data)
    links = campaign_sources.source_links(data, entries)
    matching_campaign = data.get("campaign_id") == campaign_id
    if not matching_campaign and "opening_scene_id" in data:
        raise ValueError("现场资料清单与当前战役绑定不符")
    lookup = _unique_campaign_reference(entries, lookup_target) if matching_campaign and lookup_target and not opening else None
    reference = None
    if lookup:
        try:
            reference = _read_registered_source(
                session_id, _registered_source(lookup, campaign_id), lookup["sections"][0],
                ruleset_version=_campaign_rule_binding(root, data).get("ruleset_version"),
            )
        except (OSError, ValueError):
            # Leave failed optional reads to the ordinary lookup path.
            pass
    live_scene = None
    locations = [entry for entry in data.get("live_location_sections", []) if entry["path"] == location_path]
    cast = data.get("live_cast_sections", [])
    if not include_scene:
        locations, cast = [], []
    elif "opening_scene_id" in data:
        active = state.get("campaign_play") or {}
        if active:
            active = _campaign_scene_state(active.get("scene_id"), active.get("cast_ids"), entries,
                                           active.get("location_name"))
        matches = _matched_campaign_entries(entries, query)
        matching_ids = {entry["id"] for entry in matches}
        active_ids = {active.get("scene_id"), *active.get("cast_ids", [])}
        if reference:
            active_ids.add(lookup["id"])
        candidates = [
            {"id": entry["id"], "name": entry["name"], "kind": entry["kind"],
             "path": entry["path"], "sections": entry["sections"]}
            for entry in matches if entry["id"] not in active_ids
        ][:3]
        live_scene = {"current": active, "candidates": candidates,
                      "manifest_sha256": hashlib.sha256(raw_manifest).hexdigest(), "opening": opening}
        if links and active and not opening:
            linked = campaign_sources.select(links, sorted(active_ids - {None}), query)
            related = [{**_registered_source(entries[entry_id], campaign_id), "required": required}
                       for entry_id, required in linked.items()]
            live_scene["related_sources"] = related
            live_scene["source_links"] = links
            live_scene["source_catalog"] = {entry_id: _registered_source(entry, campaign_id)
                                            for entry_id, entry in entries.items()}
        known_locations = scene_continuity.last_locations(state)
        relevant_npcs = set(active.get("cast_ids", [])) | {entry["id"] for entry in matches if entry["kind"] == "npc"}
        last_seen = {npc: known_locations[npc] for npc in sorted(relevant_npcs) if npc in known_locations}
        if opening:
            locations = []
            cast = [entries[entry_id] for entry_id in data.get("opening_cast_ids", [])]
        elif active:
            locations = [entries[active["scene_id"]]] if active["scene_id"] is not None else []
            cast = [entries[entry_id] for entry_id in sorted(active["cast_ids"], key=lambda eid: eid not in matching_ids)]
            with db_connect() as conn:
                profiles = workbench_library.loaded_profiles(conn, campaign_id)
            live_scene["memory_actor_ids"] = [
                entry["id"] for entry in cast if "l3_agent" in entry or entry["id"] in profiles
            ]
            if GM_L3_NPC_ENABLED:
                live_scene["l3_actor_ids"] = [
                    entry_id for entry_id in live_scene["memory_actor_ids"]
                    if l3_npc.configured_provider(entries[entry_id].get("l3_agent", {}).get("provider"))
                ]
                live_scene["l3_tactical_actions"] = {
                    entry_id: tuple(entries[entry_id]["l3_agent"]["tactical_actions"])
                    for entry_id in live_scene["l3_actor_ids"]
                    if entries[entry_id].get("l3_agent", {}).get("tactical_actions")
                }
        else:
            # Existing active archives gain a scene only when the GM confirms one.
            locations = [entry for entry in locations if entry["id"] == data["opening_scene_id"]]
    elif state.get("campaign_play"):
        raise HTTPException(status_code=503, detail="当前场景的资料登记已从战役清单移除")
    groups = (
        (locations, "场景底稿（仅在对应地点使用，现场变化以本桌进展为准）", "manifest_live_location_section"),
        (cast, "人物演绎（仅在人物参与时使用）", "manifest_live_cast_section"),
        (data.get("live_roll_sections", []) if include_scene and include_roll_profile else [],
         "玩家角色检定资料（静态属性与经历，实时资源以状态为准）", "manifest_live_roll_section"),
    )
    blocks, sources = [], []
    if reference:
        excerpt = reference["excerpt"]
        blocks.append(
            f"\n\n===== 玩家点名查阅（供 GM 核对，按披露条件回答） | {reference['path']} =====\n{excerpt}"
        )
        sources.append({"name": lookup["name"], "path": reference["path"], "chars": len(excerpt),
                        "sections": lookup["sections"], "revision": reference["sha256"],
                        "source": "local", "loaded": True, "excerpt_only": True,
                        "truncated": reference["truncated"], "load_reason": "manifest_explicit_lookup"})
    if live_scene and not opening:
        blocks.append("\n\n当前在场名单与最后确认地点来自本桌状态。NPC 不随队伍自动移动。"
                      "地点或登记 NPC 的在场名单有变化时，先用 stage_campaign_scene 登记，"
                      "最终叙事原样保留移动或登离场的依据。留在原地、观察远处、问路和查资料不更改位置。"
                      "NPC 只使用自身已知信息，按实际披露称呼。")
        if last_seen:
            blocks.append("\n本轮相关 NPC 的最后确认地点（仅 GM）：" + json.dumps(last_seen, ensure_ascii=False))
        memory_actors = set(live_scene.get("memory_actor_ids", ()))
        named_actors = [entry for entry in cast if entry["id"] in memory_actors and entry["id"] in matching_ids]
        if not named_actors and npc_memory.COMMITMENT_QUERY.search(query):
            named_actors = [entry for entry in cast if entry["id"] in memory_actors]
        if named_actors:
            with db_connect() as conn:
                memories = {
                    entry["name"]: recalls for entry in named_actors[:2]
                    if (recalls := npc_memory.recall(
                        conn, session_id, entry["id"], query, scene_continuity.location(active), max_chars=300,
                    ))
                }
            if memories:
                blocks.append("\n人物亲历，仅由对应角色记得：" + json.dumps(memories, ensure_ascii=False))
        if candidates:
            blocks.append("\n以下为查阅候选，需核实同名对象。候选与 ID 仅供 GM。\n"
                          + json.dumps(candidates, ensure_ascii=False))
        if live_scene.get("related_sources"):
            blocks.append("\n以下为关联章节。required 表示相关行动在裁定前要读到完整章节。"
                          "使用 read_tool、read_path 和原样标题；可并行读互不依赖的章节。"
                          "读到新线索后可再次搜索。缺少必要依据时暂停该行动，填 rule_review。"
                          "若本轮实际抵达某个登记场景，先提交无 outcome 的 plan_gm_turn，"
                          "再用 stage_campaign_scene 登记抵达，最后以 scene_changed=true 提交结果。"
                          "观察、问路和尝试失败不登记换景。"
                          "条目与原文仅供 GM，按本桌已满足的揭示条件叙述。\n"
                          + json.dumps(live_scene["related_sources"], ensure_ascii=False))
    for group, title, reason in groups:
        header = f"\n\n===== Campaign {title} ====="
        for entry in group:
            excerpt = _read_bound_campaign_source(
                session_id, entry["path"], section=entry.get("section"),
                sections=tuple(entry.get("sections", ())) or ((entry["section"],) if live_scene and "id" in entry else ()),
                access_mode="live_context", exact_heading=bool(live_scene and "id" in entry),
            )
            text = excerpt["excerpt"]
            block = f"\n\n{entry['name']} | {excerpt['path']}\n{text}"
            blocks.extend((header, block))
            header = ""
            sources.append({"name": entry["name"], "path": excerpt["path"], "chars": len(text),
                            "sections": [line.rstrip() for line in text.splitlines() if line.startswith("#")],
                            "revision": excerpt["sha256"], "source": "local", "loaded": True, "excerpt_only": True,
                            "truncated": excerpt["truncated"], "load_reason": reason})
    bundle = "".join(blocks)
    _warn_gm_context_size("campaign_live_sources", len(bundle), GM_CAMPAIGN_CONTEXT_MAX_CHARS, session_id=session_id)
    return bundle, sources, live_scene


class CampaignTurnSources:
    def __init__(self, scene, sources, session_id, campaign_id):
        self.scene = scene or {}
        self.session_id = session_id
        self.campaign_id = campaign_id
        self.receipts = {}
        for source in sources:
            if source.get("loaded") and not source.get("truncated") and source.get("revision"):
                self.record(source["path"], source.get("sections", ()), source["revision"])
        self.checked = {}

    def record(self, path, sections, revision):
        path = campaign_sources.document_key(path)
        self.receipts.update({(path, heading): revision for heading in sections})

    def requirements(self, text, destination=None):
        links = self.scene.get("source_links", {})
        if not links:
            return {}
        current = self.scene["current"]
        roots = set(current["cast_ids"])
        roots.update(entry_id for entry_id in (current["scene_id"], destination) if entry_id)
        return {entry_id: self.scene["source_catalog"][entry_id]
                for entry_id, required in campaign_sources.select(links, sorted(roots), text).items()
                if required}

    def missing(self, refs):
        if not refs:
            return []
        root = (_campaign_root() / self.campaign_id).resolve()
        manifest = _safe_campaign_source(root, "PREFLIGHT_RUNTIME_MANIFEST.json").read_bytes()
        if hashlib.sha256(manifest).hexdigest() != self.scene["manifest_sha256"]:
            raise ValueError("战役清单已更新，请重试本轮并重新装配资料。")
        ruleset = _campaign_rule_binding(root, json.loads(manifest)).get("ruleset_version")
        missing = []
        for entry_id, ref in refs.items():
            checks = []
            for heading in ref["sections"]:
                try:
                    source = _read_registered_source(self.session_id, ref, heading, ruleset_version=ruleset, max_chars=1)
                    revision = source["sha256"]
                    key = campaign_sources.document_key(source["path"]), heading
                    if self.receipts.get(key) == revision:
                        checks.append({"section": heading, "revision": revision, "status": "read"})
                        continue
                    status = "unread"
                except (OSError, ValueError):
                    revision, status = None, "unavailable"
                checks.append({"section": heading, "revision": revision, "status": status})
                missing.append({"id": entry_id, "tool": ref["read_tool"], "path": ref["read_path"],
                                "section": heading, "expected_revision": revision, "status": status})
            self.checked[entry_id] = {"path": ref["path"], "sections": checks}
        return missing


async def _run_l3_batch(client, session_id, expected_binding, live_scene, actors, *,
                        dialogue_order=None, on_quote=None, on_start=None, coordination=""):
    scene = live_scene["current"]
    started = time.perf_counter()
    with db_connect() as conn:
        row = conn.execute("SELECT state_json,binding_json,state_revision FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    state = json.loads(row["state_json"] or "{}") if row else {}
    if not row or row["binding_json"] != expected_binding or state.get("campaign_play") != scene:
        raise ValueError("战役绑定或场景已更新，本轮人物建议不可用")
    campaign_id = json.loads(expected_binding)["campaign_id"]
    campaign_root = _campaign_root().resolve()
    root = (campaign_root / campaign_id).resolve()
    if root == campaign_root or not root.is_relative_to(campaign_root):
        raise ValueError("战役目录无效")
    raw_manifest = _safe_campaign_source(root, "PREFLIGHT_RUNTIME_MANIFEST.json").read_bytes()
    if hashlib.sha256(raw_manifest).hexdigest() != live_scene["manifest_sha256"]:
        raise ValueError("战役清单已更新，本轮人物建议不可用")
    entries = _live_campaign_entries(json.loads(raw_manifest))
    with db_connect() as conn:
        profiles = workbench_library.loaded_profiles(conn, campaign_id)
    quick_state = state.get("quick_resource_state") or {}
    resources = quick_state.get("characters") or {}
    location = scene_continuity.location(scene)
    actors, combat_blocks = l3_combat.prepare_handoffs(quick_state, actors, entries, location)
    simulation_skill = "GM_Training/CHARACTER_SIMULATION_SKILL.md"
    skill_text, _ = _read_source_text(simulation_skill)
    skill_sections = ("### 9.3 相处气质的现场表达", "### 9.5 说话者声音与动作表演锚点（Runtime）")
    if not dialogue_order:
        skill_sections = (*GM_SKILL_SECTIONS[Path(simulation_skill).name],
                          "### 9.2 L3 人格核的可运行表达", *skill_sections)
    simulation_instructions = _extract_markdown_sections(skill_text, skill_sections, exact=True)
    loaded_headings = {line.rstrip() for line in simulation_instructions.splitlines() if line.startswith("#")}
    if not set(skill_sections).issubset(loaded_headings):
        raise ValueError("人物模拟 Skill 缺少本轮所需的运行章节")
    if on_start:
        await on_start()

    async def run_actor(actor, previous_performance=""):
        actor_id = actor["actor_id"]
        entry = entries[actor_id]
        registration = entry.get("l3_agent", {})
        directive = actor.get("combat")
        resource_key = registration.get("resource_key")
        reason = combat_blocks.get(actor_id)
        if reason and not directive.get("portray_if_unavailable"):
            return ({"actor_id": actor_id, "status": "unavailable"},
                    {"actor_id": actor_id, "focus": actor["focus"], "status": "combat_precheck",
                     "reason": reason, "model_called": False, "elapsed_ms": 0})
        profile = profiles.get(actor_id)
        provider = l3_npc.configured_provider(registration.get("provider")) if registration or profile else None
        if provider is None:
            return ({"actor_id": actor_id, "status": "unavailable"},
                    {"actor_id": actor_id, "focus": actor["focus"], "status": "provider_unavailable",
                     "model_called": False, "elapsed_ms": 0})
        sources = []
        try:
            selected_sources = ([{**entry, "sections": [*entry["sections"], *registration.get("dialogue_sections", ())]}]
                                if dialogue_order or not registration else registration["sources"])
            for source in selected_sources:
                if "focuses" in source and actor["focus"] not in source["focuses"]:
                    continue
                item = _read_bound_campaign_source(
                    session_id, source["path"], sections=tuple(source["sections"]),
                    access_mode="live_context" if dialogue_order else "l3_agent", exact_heading=True,
                )
                sources.append({key: item[key] for key in ("path", "excerpt", "sha256")})
        except (ValueError, OSError, UnicodeError):
            return ({"actor_id": actor_id, "status": "unavailable"},
                    {"actor_id": actor_id, "focus": actor["focus"], "status": "source_unavailable",
                     "model_called": False, "elapsed_ms": 0})
        if profile and profile["profile"]:
            sources.append({"path": f"人物卡池/{profile['id']}", "excerpt": profile["profile"],
                            "sha256": hashlib.sha256(profile["profile"].encode("utf-8")).hexdigest()})
        own_resources = resources.get(resource_key, {})
        resource_fields = ("hope", "hope_max", "stress", "stress_max", "hp_marked", "hp_max",
                           "armor_slots", "armor_slots_marked", "armor_slots_total", "armor_slots_remaining",
                           "evasion", "vulnerable", "l3_deft_used")
        if directive and not reason and not any(item["sha256"] == own_resources.get("source_sha256") for item in sources):
            return ({"actor_id": actor_id, "status": "unavailable"},
                    {"actor_id": actor_id, "focus": actor["focus"], "status": "combat_source_mismatch",
                     "model_called": False, "elapsed_ms": 0})
        context = {
            **actor, "name": entry["name"], "sources": sources,
            "own_resources": {key: own_resources[key] for key in resource_fields
                              if type(own_resources.get(key)) in (int, bool)},
        }
        if dialogue_order:
            context = {"actor_id": actor_id, "focus": actor["focus"], "name": entry["name"],
                       "decision": actor["decision"], "observation": actor["observation"],
                       "known_history": actor.get("known_history", ""), "sources": sources,
                       "previous_performance": previous_performance}
        if scene["scene_id"] is not None:
            context["scene"] = entries[scene["scene_id"]]["name"]
        if not dialogue_order and coordination:
            context["coordination"] = coordination
        with db_connect() as conn:
            memories = npc_memory.recall(
                conn, session_id, actor_id, f"{actor['decision']}\n{actor['observation']}", location,
            )
        if memories:
            context["recalled_experiences"] = memories
        if reason:
            context.pop("combat")
            context["unavailable_action"] = {"action": directive["action"], "reason": reason}
        if directive and not reason and directive["action"] == "deft_maneuvers":
            context["own_resources"]["l3_deft_used"] = bool(own_resources.get("l3_deft_used"))
        deadline = GM_L3_TACTICAL_TIMEOUT_SECONDS if directive else GM_L3_NPC_TIMEOUT_SECONDS
        result, audit = await l3_npc.simulate(
            client, provider, context, min(REQUEST_TIMEOUT, deadline),
            extract_response_text, dialogue=bool(dialogue_order), skill=simulation_instructions,
        )
        if reason and result["status"] == "ok":
            result["portrayal_only"] = True
        return result, audit

    quotes = []

    async def publish(actor, result):
        if result["status"] == "ok":
            quote = l3_npc.dialogue_quote(actor["speaker_label"], result)
            if on_quote:
                await on_quote(("\n\n" if quotes else "") + quote)
            quotes.append(quote)

    if dialogue_order == "in_order":
        results = []
        previous_performance = ""
        for actor in actors:
            result, audit = await run_actor(actor, previous_performance)
            results.append((result, audit))
            if result["status"] != "ok":
                break
            await publish(actor, result)
            previous_performance = f"{actor['speaker_label']}：{result['performance']}"
    else:
        results = await asyncio.gather(*(run_actor(actor) for actor in actors))
        if dialogue_order:
            for actor, (result, _) in zip(actors, results):
                await publish(actor, result)
    previews, checkpoints = ([], [])
    if any(actor.get("combat") for actor in actors):
        with db_connect() as conn:
            fresh = conn.execute("SELECT binding_json,state_revision FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        if not fresh or dict(fresh) != {"binding_json": row["binding_json"], "state_revision": row["state_revision"]}:
            raise ValueError("战役或资源已更新，本轮人物判断需要重做。")
        previews, checkpoints = l3_combat.stage(
            state["quick_resource_state"], actors, [result for result, _ in results], entries,
            _load_daggerheart_runtime_module, location=location, blocked=combat_blocks,
        )
    performances = [result for result, _ in results]
    return {
        "performances": l3_combat.public_performances(performances, previews) if previews else performances,
        **({"combat": l3_combat.gm_receipts(previews)} if previews else {}),
        **({"quotes": quotes, "dialogue_complete": len(quotes) == len(actors)} if dialogue_order else {}),
        "gm_note": ("performance 是人物自己的现场正文。保留动作与台词的联系和有辨识度的原话。"
                    "两段演出若都在传同一个提醒，保留最贴合现场的一次，让另一人接话、接手或用动作回应。"
                    "人物有意重申时，保留复述。"
                    "按需处理 requires_ruling；确认登离场后登记在场名单。用环境、衔接和实际后果把各段连成一场。"
                    "可沿现场自然写到下一处玩家选择；短暂露面的角色或缺失的演出用现场人物摘编承接。"),
    }, {
        **({"combat_checkpoints": checkpoints, "combat_results": previews,
            "combat_revision": row["state_revision"]} if previews else {}),
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
        "workers": [audit for _, audit in results],
    }


def _load_campaign_opening_brief(campaign_id: str) -> tuple[str, str, str, list[str]]:
    if not campaign_id or "/" in campaign_id or "\\" in campaign_id or campaign_id in {".", ".."}:
        raise ValueError("invalid Campaign id")
    campaign_root = _campaign_root().resolve()
    root = (campaign_root / campaign_id).resolve()
    if not root.is_relative_to(campaign_root) or not root.is_dir():
        raise ValueError("bound Campaign directory is unavailable")
    manifest_path = _safe_campaign_source(root, "PREFLIGHT_RUNTIME_MANIFEST.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("campaign_id") != campaign_id:
        raise ValueError("Manifest campaign_id does not match the bound Campaign")
    opening_entry = (manifest.get("campaign_adapter") or {}).get("opening_source") or {}
    relative = str(opening_entry.get("path") or "")
    if not relative:
        raise ValueError("Campaign adapter does not declare an opening_source")
    source = _safe_campaign_source(root, relative)
    raw = source.read_text(encoding="utf-8")
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    headings = opening_entry.get("context_sections")
    if not isinstance(headings, list) or any(not heading.startswith("## ") for heading in headings):
        raise ValueError("Campaign adapter opening_source.context_sections must contain Markdown headings")
    opening_text = _extract_markdown_sections(raw, tuple(headings), exact=True) if headings else raw
    included_headings = [line.rstrip() for line in opening_text.splitlines() if line.startswith("#")]
    missing = set(headings) - set(included_headings)
    if missing:
        raise ValueError("Campaign adapter opening context sections are missing: " + ", ".join(sorted(missing)))
    workbench_root = campaign_root.parent
    display_path = str(source.relative_to(workbench_root)).replace("\\", "/")
    return display_path, opening_text, digest, included_headings

def _is_test_start_request(text: str) -> bool:
    normalized = re.sub(r"[\s。.!！?？,:：、\"'“”‘’（）()【】\[\]-]+", "", str(text).lower())
    return normalized in {"测试", "测试开始", "开始测试", "测试开场", "开始测试跑团", "test", "teststart",
                          "开始小剧场《雨前过桥》"}


def _explicit_start_authorized(messages: list[dict[str, Any]]) -> bool:
    allowed = {"开始", "开始吧", "开始跑团", "正式开始", "现在开始", "可以开始"}
    for item in reversed(messages):
        if item.get("role") == "user":
            text = str(item.get("content", "")).strip().strip("。.!！?？\"'“”‘’ ")
            return text in allowed or _is_test_start_request(text)
    return False


def _is_simple_preflight_request(text: str) -> bool:
    normalized = re.sub(r"[\s。.!！?？,:：\"'“”‘’]+", "", str(text).lower())
    return normalized in {
        "preflight", "runpreflight", "checkpreflight", "执行preflight", "检查preflight", "核验preflight",
        "预检", "开场预检", "开场前检查", "检查开场", "检查一下开场", "核验开场", "开场核验",
        "初始化会话", "初始化本场会话", "会话预检",
    }


def _is_save_session_request(text: str) -> bool:
    text = str(text).strip().strip("。.!！?？\"'“”‘’ ")
    return text in {"保存本场", "结束本场", "暂停跑团", "保存并暂停", "存档"}


def _campaign_preflight_blockers(report: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    if not report.get("bound") or report.get("mode") != "campaign":
        return ["当前 GM Session 没有绑定正式 Campaign。"]
    if report.get("error"):
        return ["Preflight Manifest / 系统适配器核验失败：" + str(report["error"]),
                *report.get("lookup_validation_errors", [])]
    if not report.get("manifest_campaign_id_matches_binding"):
        blockers.append("Manifest 的 Campaign ID 与正式绑定不一致。")
    if not report.get("all_preflight_files_present"):
        missing = [str(item.get("path")) for item in report.get("files", []) if not item.get("present")]
        blockers.append("Preflight 必要文件缺失：" + (", ".join(missing) or "Manifest 文件清单不完整"))
    if not report.get("all_start_files_present"):
        missing = [str(item.get("path")) for item in report.get("start_files", []) if not item.get("present")]
        blockers.append("开场必需资料缺失：" + (", ".join(missing) or "Manifest 中声明的开场资料不可用"))
    opening = report.get("opening_source")
    if opening and not opening.get("present"):
        blockers.append("开场主持资料不可用：" + str(opening.get("path")))
    if not report.get("checkpoint_parsed"):
        blockers.append("Runtime 检查点无法解析。")
    checkpoint = report.get("checkpoint") or {}
    if report.get("checkpoint_parsed") and not checkpoint.get("campaign_id_matches_manifest"):
        blockers.append("Runtime 检查点 Campaign ID 与 Manifest 不一致。")
    blockers.extend(str(item) for item in (report.get("validation_errors") or []))
    return list(dict.fromkeys(blockers))


def _format_campaign_preflight_answer(report: dict[str, Any], blockers: list[str], start_requested: bool) -> str:
    campaign = str(report.get("campaign_name") or report.get("campaign_id") or "正式 Campaign")
    system_binding = report.get("system_binding") or {}
    ruleset = str(system_binding.get("ruleset_name") or system_binding.get("ruleset") or report.get("system_id") or "当前系统")
    version = str(system_binding.get("ruleset_version") or "版本未声明")
    if blockers:
        heading = "开始请求已被后台拦截" if start_requested else "Engineering Preflight 未通过"
        details = "\n".join("- " + item for item in blockers)
        action = "未初始化活动资源，也未进入场景。" if start_requested else "本次只执行确定性检查，没有调用 GM 模型或改变战役状态。"
        return "**" + heading + "。** " + campaign + " 仍停留在准备阶段。\n\n" + details + "\n\n" + action
    checkpoint = report.get("checkpoint") or {}
    file_count = len(report.get("files", []))
    start_count = len(report.get("start_files", []))
    if start_requested:
        return ("**工程 Preflight 已通过，Session 现在可以开始。** " + campaign +
                "；规则绑定为 " + ruleset + " / " + version +
                "，检查点 Revision " + str(checkpoint.get("revision")) +
                "，必要文件 " + str(file_count) + "/" + str(file_count) +
                "、开场资料 " + str(start_count) + "/" + str(start_count) +
                " 已核验。后台已初始化当前系统适配器声明的活动资源。")
    status = str(report.get("session_status") or "preparation")
    return ("**工程 Preflight 只读核验通过。** " + campaign +
            "；规则绑定为 " + ruleset + " / " + version +
            "，检查点 Revision " + str(checkpoint.get("revision")) +
            "，必要文件 " + str(file_count) + "/" + str(file_count) +
            "、开场资料 " + str(start_count) + "/" + str(start_count) +
            " 均可读取。当前 Session 状态为 " + status +
            "；下一步由 GM 进行实际认知准备。")

def _format_gm_preflight_receipt(receipt: dict[str, Any], resume_active: bool) -> str:
    status = receipt["status"]
    heading = {"READY": "已就绪", "READY_WITH_LIMITS": "已就绪，有待核实事项", "BLOCKED": "暂未就绪"}[status]
    sections = [f"**会话初始化 · {heading}**", receipt["summary"]]
    limits = [limit.strip() for limit in receipt["known_limits"] if limit.strip()]
    if limits:
        sections.append("\n".join(f"- {limit}" for limit in limits))
    if status == "BLOCKED":
        sections.append("补齐所需资料后，请重新发送「初始化会话」。")
    else:
        sections.append("准备好后可以继续当前场景。" if resume_active else "准备好后请发送「开始」。")
    return "\n\n".join(sections)


def _test_start_diagnostic_payload(context_inspector: dict[str, Any] | None,
                                   workflow_gate: dict[str, Any] | None,
                                   trace: dict[str, Any]) -> tuple[dict[str, Any], str]:
    inspector = context_inspector or {}
    sources = inspector.get("sources", []) or []
    skills = []
    other_sources = []
    for source in sources:
        item = {key: source.get(key) for key in ("path", "name", "loaded", "truncated", "chars",
                "excerpt_only", "budget_chars", "sections", "reason") if key in source}
        normalized_path = str(source.get("path", "")).replace("\\", "/")
        is_skill_file = normalized_path.startswith("GM_Training/") and "SKILL" in Path(normalized_path).name.upper()
        (skills if is_skill_file else other_sources).append(item)
    gate = workflow_gate or {}
    calls = trace.get("tool_calls", []) or []
    usage = []
    for record in trace.get("provider_usage", []) or []:
        if not isinstance(record, dict):
            continue
        details = record.get("input_tokens_details") or record.get("prompt_tokens_details") or {}
        output_details = record.get("output_tokens_details") or record.get("completion_tokens_details") or {}
        usage.append({"input_tokens": record.get("input_tokens", record.get("prompt_tokens")),
                      "output_tokens": record.get("output_tokens", record.get("completion_tokens")),
                      "cached_tokens": details.get("cached_tokens"),
                      "reasoning_tokens": output_details.get("reasoning_tokens")})
    steps = ["识别到测试开始命令"]
    if gate:
        steps.append(f"Campaign Preflight 门禁：{gate.get('status', 'unknown')}；检查点 Revision {gate.get('checkpoint_revision', '未知')}；必要文件 {gate.get('preflight_files_present', 0)}/{gate.get('preflight_files_total', 0)}；开场文件 {gate.get('start_files_present', 0)}/{gate.get('start_files_total', 0)}")
        steps.append("活动资源只读核验：" + ("通过" if gate.get("resource_readiness_validated") else ("未通过" if gate.get("status") == "blocked" else "未执行")))
        steps.append("本 Session 资源初始化：" + ("已完成" if gate.get("initialized") else "未执行"))
        if gate.get("blockers"):
            steps.extend("门禁阻塞：" + str(item) for item in gate["blockers"])
    else:
        steps.append("正式 Campaign 门禁：本 Session 不适用或未触发")
    loaded_count = sum(bool(item.get("loaded")) for item in sources)
    deferred_count = sum(not bool(item.get("loaded")) for item in sources)
    steps.append(f"上下文装配：{inspector.get('assembled_prompt_chars', trace.get('assembled_input_chars', 0))} 字符；本轮载入 {loaded_count} 项、按需延后 {deferred_count} 项")
    route = inspector.get("context_route") or {}
    if route:
        steps.append(f"上下文路由：{route.get('profile', 'unknown')}；{route.get('reason', '')}")
    models = trace.get("provider_models") or []
    steps.append("上游模型：" + (", ".join(str(x) for x in models) if models else "本轮未调用或上游未返回模型名"))
    if trace.get("provider_requests"):
        first_request = trace["provider_requests"][0]
        steps.append(f"已发送 {len(trace['provider_requests'])} 次上游请求；"
                     f"首次请求注册 {len(first_request['tools'])} 个可用工具。")
        if first_request.get("reasoning_effort"):
            steps.append("请求推理档 " + first_request["reasoning_effort"] +
                         "，上游报告 " + str(first_request.get("provider_reasoning_effort") or "未提供"))
    if calls:
        for call in calls:
            step = f"工具调用：{call.get('name', 'unknown')} — {call.get('status', 'unknown')}"
            if call.get("path"):
                step += f" — {call['path']}"
            if call.get("section"):
                step += f" · {call['section']}"
            if call.get("result_paths"):
                step += " — 命中：" + ", ".join(str(path) for path in call["result_paths"])
            steps.append(step)
    else:
        steps.append("工具调用：无")
    payload = {"workflow_gate": gate, "skill_sources": skills, "other_sources": other_sources,
               "context_blocks": inspector.get("context_blocks", []), "steps": steps,
               "context_route": route,
               "provider_models": models, "provider_usage": usage,
               "tool_calls": calls, "assembled_prompt_chars": inspector.get("assembled_prompt_chars", trace.get("assembled_input_chars", 0))}
    lines = ["### 测试诊断", "", "**实际装入的 Skill 文件与内容块**"]
    loaded_skills = [item for item in skills if item.get("loaded")]
    if not loaded_skills:
        lines.append("- 本轮没有向模型装入 GM_Training Skill（例如门禁提前阻断）。")
    for item in loaded_skills:
        status = "已装入选定章节" if item.get("excerpt_only") else "已装入"
        if item.get("truncated"):
            status = "部分装入/已截断"
        headings = item.get("sections") or []
        detail = "；读取内容块：" + "、".join(headings) if headings else ""
        budget = f" / 预算 {item['budget_chars']} 字符" if item.get("budget_chars") is not None else ""
        reason = f"；原因：{item['reason']}" if item.get("reason") and not item.get("loaded") else ""
        lines.append(f"- `{item.get('path', item.get('name', 'unknown'))}`：{status}，{item.get('chars', 0)} 字符{budget}{detail}{reason}")
    if other_sources:
        loaded_other = [item for item in other_sources if item.get("loaded")]
        deferred_other = [item for item in other_sources if not item.get("loaded")]
        lines.extend(["", f"**本轮其他资料：已载入 {len(loaded_other)} 项；延后 {len(deferred_other)} 项**"])
        for item in loaded_other:
            lines.append(f"- `{item.get('path', item.get('name', 'unknown'))}`：已装入，{item.get('chars', 0)} 字符")
        deferred_reasons: dict[str, int] = {}
        for item in deferred_other:
            reason = str(item.get("reason") or "按需读取")
            deferred_reasons[reason] = deferred_reasons.get(reason, 0) + 1
        for reason, count in deferred_reasons.items():
            lines.append(f"- 延后 {count} 项：{reason}")
    lines.extend(["", "**实际流程**"])
    lines.extend(f"{index}. {step}" for index, step in enumerate(steps, start=1))
    if usage:
        lines.extend(["", "**上游用量（供应商有返回时）**", "- " + json.dumps(usage, ensure_ascii=False)])
    lines.extend(["", "*这里只列实际装配、门禁和工具记录；不输出模型隐藏思维链。*"])
    return payload, TEST_DIAGNOSTIC_SEPARATOR + "\n".join(["", *lines[1:]])


def _narration_only(content: str) -> str:
    narration, separator, diagnostic = content.rpartition(TEST_DIAGNOSTIC_SEPARATOR)
    if separator and "这里只列实际装配、门禁和工具记录" in diagnostic:
        return narration
    return content


def _attach_test_start_diagnostics(answer: str, context_inspector: dict[str, Any] | None,
                                   trace: dict[str, Any]) -> tuple[str, dict[str, Any], str]:
    if not trace.get("test_start"):
        return answer, trace, ""
    payload, panel = _test_start_diagnostic_payload(context_inspector, trace.get("workflow_gate"), trace)
    return answer + panel, {**trace, "test_diagnostics": payload}, panel




def _initialize_campaign_quick_state(session_id: str, start_authorized: bool, dry_run: bool = False) -> dict[str, Any]:
    """Build and persist the active resource projection through the bound system adapter."""
    if not start_authorized and not dry_run:
        raise ValueError("资源初始化需要玩家本轮明确输入‘开始’")
    with db_connect() as conn:
        row = conn.execute("SELECT * FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    if not row or row["mode"] != "campaign":
        raise ValueError("只支持已绑定的正式 Campaign Session")
    binding = json.loads(row["binding_json"] or "{}")
    campaign_id = binding.get("campaign_id")
    if not campaign_id:
        raise ValueError("Campaign 未绑定")

    report = _inspect_campaign_preflight(session_id)
    blockers = _campaign_preflight_blockers(report)
    if blockers:
        raise ValueError("Engineering Preflight 未通过：" + "；".join(blockers))

    campaign_root = _campaign_root().resolve()
    root = (campaign_root / campaign_id).resolve()
    if not root.is_relative_to(campaign_root) or root == campaign_root or not root.is_dir():
        raise ValueError("Bound Campaign directory is unavailable")
    manifest_path = _safe_campaign_source(root, "PREFLIGHT_RUNTIME_MANIFEST.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    checkpoint_relative = str((manifest.get("campaign_adapter") or {}).get("checkpoint_path")
                               or "Runtime/state/campaign.json")
    checkpoint_path = _safe_campaign_source(root, checkpoint_relative)
    checkpoint_bytes = checkpoint_path.read_bytes()
    checkpoint = json.loads(checkpoint_bytes.decode("utf-8"))
    adapter_module, _adapter_path = _load_system_preflight_adapter(
        str(manifest.get("system_id") or ""), str(manifest.get("system_adapter") or "")
    )
    builder = getattr(adapter_module, "build_quick_resource_state", None)
    snapshot = None
    if callable(builder):
        snapshot = builder(
            campaign_root=root, manifest=manifest, checkpoint=checkpoint,
            checkpoint_sha256=hashlib.sha256(checkpoint_bytes).hexdigest(),
            created_at=now_iso(),
        )
        if snapshot is not None:
            if not isinstance(snapshot, dict):
                raise ValueError("System adapter build_quick_resource_state must return an object or None")
            snapshot.setdefault("campaign_id", campaign_id)
            snapshot.setdefault("runtime_campaign_id", manifest.get("runtime_campaign_id", campaign_id))
            snapshot.setdefault("source_checkpoint_revision", checkpoint.get("revision"))
            snapshot.setdefault("source_checkpoint_sha256", hashlib.sha256(checkpoint_bytes).hexdigest())
            snapshot.setdefault("active", True)
            snapshot.setdefault("created_at", now_iso())

    if dry_run:
        current_state = json.loads(row["state_json"] or "{}")
        existing = current_state.get("quick_resource_state")
        if existing:
            if existing.get("campaign_id") == campaign_id:
                return {"validated": True, "replayed": True, "quick_resource_state": existing,
                        "notice": "现有活动资源可复用；只读核验，没有覆盖。"}
            raise ValueError("当前 Session 已有其他 Campaign 的 Quick Resource State")
        current_binding = json.loads(row["binding_json"] or "{}")
        if current_binding.get("status", "preparation") not in {"preparation", "preflight", "not_started"}:
            raise ValueError("Campaign 不处于可初始化的准备阶段")
        return {"validated": True, "replayed": False, "quick_resource_state": snapshot,
                "notice": "系统适配器已完成只读资源核验；尚未写入 Session。"}

    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        current = conn.execute(
            "SELECT state_json,state_revision,binding_json,mode FROM gm_sessions WHERE id=?", (session_id,)
        ).fetchone()
        if not current or current["mode"] != "campaign":
            raise ValueError("Campaign Session changed during initialization")
        state = json.loads(current["state_json"] or "{}")
        existing = state.get("quick_resource_state")
        if existing:
            if existing.get("campaign_id") == campaign_id:
                conn.rollback()
                return {"initialized": False, "replayed": True, "quick_resource_state": existing,
                        "notice": "活动 Quick Resource State 已存在；为防止覆盖进度，未重新初始化。"}
            raise ValueError("当前 Session 已有其他 Campaign 的 Quick Resource State")
        current_binding = json.loads(current["binding_json"] or "{}")
        if current_binding.get("status", "preparation") not in {"preparation", "preflight", "not_started"}:
            raise ValueError("Campaign 不处于可初始化的准备阶段")
        opening_key = (snapshot or {}).get("opening_key")
        if opening_key and conn.execute(
            "SELECT 1 FROM gm_sessions WHERE id<>? AND mode='campaign' "
            "AND json_extract(binding_json,'$.campaign_id')=? "
            "AND json_extract(state_json,'$.quick_resource_state.opening_key')=? LIMIT 1",
            (session_id, campaign_id, opening_key),
        ).fetchone():
            raise ValueError("当前战役检查点已有工作台会话，请继续已有会话或从档案恢复。")
        if snapshot is not None:
            state["quick_resource_state"] = snapshot
        if "opening_scene_id" in manifest:
            state["campaign_play"] = _campaign_scene_state(
                manifest["opening_scene_id"], manifest.get("opening_cast_ids", []), _live_campaign_entries(manifest))
        state["preflight_receipt"] = {
            "status": "passed", "checkpoint_revision": checkpoint.get("revision"),
            "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            "system_adapter_sha256": report.get("system_adapter_sha256"),
            "initialized_at": now_iso(),
        }
        if getattr(adapter_module, "CAMPAIGN_CHECK", None):
            state["preflight_receipt"]["campaign_check"] = True
        current_binding["status"] = "active"
        limited_resources.start_session(conn, session_id, now_iso())
        new_revision = int(current["state_revision"]) + 1
        stamp = now_iso()
        conn.execute(
            "UPDATE gm_sessions SET state_json=?,state_revision=?,binding_json=?,updated_at=? WHERE id=?",
            (json.dumps(state, ensure_ascii=False), new_revision,
             json.dumps(current_binding, ensure_ascii=False), stamp, session_id)
        )
        conn.execute(
            "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) "
            "VALUES(?,?,?,?,?,?,?)",
            (session_id, "campaign_quick_state_initialized", "gm", "system_preflight_adapter",
             json.dumps({"campaign_id": campaign_id, "checkpoint_revision": checkpoint.get("revision"),
                         "character_ids": sorted((snapshot or {}).get("characters", {}).keys()),
                         "resource_source_sha256": hashlib.sha256(checkpoint_bytes).hexdigest(),
                         "system_id": manifest.get("system_id")}, ensure_ascii=False),
             new_revision, stamp)
        )
    return {"initialized": True, "replayed": False, "state_revision": new_revision,
            "quick_resource_state": snapshot,
            "notice": "活动运行状态已由当前系统适配器初始化；Campaign 文件与跨会话检查点未修改。"}

def execute_gm_tool(name: str, arguments: dict[str, Any], session_id: str, request_key: str = "",
                    start_authorized: bool = False, *,
                    history_through_message_id: int | None = None,
                    authoring: bool = False, task_system_id: str | None = None) -> dict[str, Any]:
    if not isinstance(arguments, dict):
        raise ValueError("tool arguments must be an object")
    if name == "inspect_session":
        if set(arguments) - {"query", "message_id", "offset", "terms", "before_message_id",
                             "fact_query", "fact_key", "fact_keys", "fact_offset", "include_events", "journal_query"}:
            raise ValueError("inspect_session received unknown arguments")
        if "journal_query" in arguments:
            query = arguments["journal_query"]
            if len(arguments) != 1 or not isinstance(query, str) or not 2 <= len(query.strip()) <= 120:
                raise ValueError("journal_query 须独立传入 2–120 个字符。")
            return _session_snapshot(session_id, journal_query=query)
        include_events = arguments.get("include_events", False)
        if type(include_events) is not bool:
            raise ValueError("include_events must be a boolean")
        if "offset" in arguments and arguments.get("message_id") is None:
            raise ValueError("offset requires message_id")
        return _session_snapshot(session_id, arguments.get("query"),
                                 message_id=arguments.get("message_id"), offset=arguments.get("offset", 0),
                                 terms=arguments.get("terms"), before_message_id=arguments.get("before_message_id"),
                                 history_through_message_id=history_through_message_id,
                                 fact_query=arguments.get("fact_query"), fact_key=arguments.get("fact_key"),
                                 fact_keys=arguments.get("fact_keys"),
                                 fact_offset=arguments.get("fact_offset", 0), include_events=include_events)
    if name == "initialize_campaign_quick_state":
        if arguments:
            raise ValueError("initialize_campaign_quick_state takes no arguments")
        return _initialize_campaign_quick_state(session_id, start_authorized)
    if name == "inspect_campaign_preflight":
        if arguments:
            raise ValueError("inspect_campaign_preflight takes no arguments")
        return _inspect_campaign_preflight(session_id)
    if name == "complete_gm_preflight":
        return _record_gm_preflight_result(session_id, arguments, request_key)
    if name == "inspect_campaign_binding":
        if arguments:
            raise ValueError("inspect_campaign_binding takes no arguments")
        return _inspect_campaign_binding(session_id)
    if name == "read_campaign_source":
        unknown = set(arguments) - {"path", "max_chars", "offset", "section", "expected_revision"}
        if unknown:
            raise ValueError("unknown arguments: " + ", ".join(sorted(unknown)))
        section = arguments.get("section")
        if isinstance(section, str) and not section.strip():
            section = None
        return _read_bound_campaign_source(session_id, arguments.get("path"), arguments.get("max_chars"), arguments.get("offset", 0),
                                           section=section, expected_revision=arguments.get("expected_revision"),
                                           exact_heading=bool(section and arguments.get("expected_revision")))
    if name == "search_knowledge":
        unknown = set(arguments) - {"query", "limit", "scope"}
        if unknown:
            raise ValueError("unknown arguments: " + ", ".join(sorted(unknown)))
        return _search_knowledge(arguments.get("query"), arguments.get("limit", 5),
                                 session_id=session_id, authoring=authoring, scope=arguments.get("scope"),
                                 task_system_id=task_system_id)
    if name == "read_knowledge_source":
        unknown = set(arguments) - {"path", "max_chars", "offset", "section", "view", "expected_revision"}
        if unknown:
            raise ValueError("unknown arguments: " + ", ".join(sorted(unknown)))
        return _read_knowledge_source(session_id, arguments.get("path"), arguments.get("max_chars"),
                                      arguments.get("offset", 0), section=arguments.get("section"),
                                      view=arguments.get("view"), authoring=authoring,
                                      expected_revision=arguments.get("expected_revision"), task_system_id=task_system_id)
    if name == "propose_state_change":
        unknown = set(arguments) - {"changes", "reason"}
        if unknown:
            raise ValueError("unknown arguments: " + ", ".join(sorted(unknown)))
        with db_connect() as conn:
            mode_row = conn.execute("SELECT mode FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        if not mode_row or mode_row["mode"] != "sandbox":
            raise ValueError("状态提案工具仅适用于 Sandbox；正式 Campaign 状态必须通过对应系统 Runtime 管理")
        return create_state_proposal(session_id, arguments.get("changes"), arguments.get("reason"), request_key)
    raise ValueError("unknown or unauthorized tool")


def _responses_tool_calls(payload: dict[str, Any]) -> list[dict[str, Any]]:
    calls = []
    for item in payload.get("output", []) or []:
        if item.get("type") == "function_call":
            try:
                args = json.loads(item.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = None
            calls.append({"id": item.get("call_id") or item.get("id"), "name": item.get("name"), "arguments": args})
    return calls


def _chat_tool_calls(payload: dict[str, Any]) -> list[dict[str, Any]]:
    message = (payload.get("choices") or [{}])[0].get("message", {})
    calls = []
    for item in message.get("tool_calls", []) or []:
        try:
            args = json.loads(item.get("function", {}).get("arguments") or "{}")
        except json.JSONDecodeError:
            args = None
        calls.append({"id": item.get("id"), "name": item.get("function", {}).get("name"), "arguments": args})
    return calls


def _is_preflight_session(session_id: str) -> bool:
    with db_connect() as conn:
        row = conn.execute("SELECT mode,binding_json,scene_anchor FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    if not row or row["mode"] != "campaign" or row["scene_anchor"]:
        return False
    binding = json.loads(row["binding_json"] or "{}")
    return str(binding.get("status", "preparation")).lower() in {"preparation", "preflight", "not_started"}

async def _stream_upstream_json(client: httpx.AsyncClient, url: str, headers: dict[str, str],
                               body: dict[str, Any], on_delta) -> dict[str, Any]:
    """Read provider SSE incrementally while rebuilding the usual completion payload."""
    body = {**body, "stream": True}
    response_payload = None
    chat_payload: dict[str, Any] = {"id": "", "model": UPSTREAM_MODEL,
                                    "choices": [{"index": 0, "message": {"role": "assistant", "content": "", "tool_calls": []}, "finish_reason": None}]}
    chat_calls: dict[int, dict[str, Any]] = {}
    chat_content: list[str] = []

    async with client.stream("POST", url, headers=headers, json=body) as response:
        if response.status_code >= 400:
            error = (await response.aread()).decode("utf-8", errors="replace")
            raise RuntimeError(f"上游流式请求失败（HTTP {response.status_code}）：{error[:1200]}")

        event_data: list[str] = []

        async def consume_event():
            nonlocal response_payload
            if not event_data:
                return
            raw = "\n".join(event_data)
            event_data.clear()
            if raw == "[DONE]":
                return
            try:
                obj = json.loads(raw)
            except json.JSONDecodeError:
                return
            if UPSTREAM_API_MODE == "responses":
                event_type = obj.get("type")
                if event_type == "response.output_text.delta":
                    delta = str(obj.get("delta") or "")
                    if delta:
                        await on_delta(delta)
                elif event_type == "response.completed":
                    response_payload = obj.get("response") or obj
                elif event_type == "response.failed":
                    detail = (obj.get("response") or {}).get("error") or obj.get("error") or obj
                    raise RuntimeError(f"上游生成失败：{str(detail)[:1200]}")
                elif event_type == "error":
                    raise RuntimeError(f"上游生成失败：{str(obj.get('error') or obj)[:1200]}")
                return

            chat_payload["id"] = obj.get("id") or chat_payload["id"]
            chat_payload["model"] = obj.get("model") or chat_payload["model"]
            choice = (obj.get("choices") or [{}])[0]
            delta = choice.get("delta") or {}
            content = delta.get("content")
            if isinstance(content, str) and content:
                chat_content.append(content)
                await on_delta(content)
            for call in delta.get("tool_calls") or []:
                index = int(call.get("index", 0))
                target = chat_calls.setdefault(index, {"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                if call.get("id"):
                    target["id"] = call["id"]
                function = call.get("function") or {}
                if function.get("name"):
                    target["function"]["name"] += function["name"]
                if function.get("arguments"):
                    target["function"]["arguments"] += function["arguments"]
            if choice.get("finish_reason") is not None:
                chat_payload["choices"][0]["finish_reason"] = choice["finish_reason"]
            if isinstance(obj.get("usage"), dict):
                chat_payload["usage"] = obj["usage"]

        async for line in response.aiter_lines():
            if not line:
                await consume_event()
            elif line.startswith("data:"):
                event_data.append(line[5:].lstrip())
        await consume_event()

    if UPSTREAM_API_MODE == "responses":
        if response_payload is None:
            raise RuntimeError("中转站流式响应未包含 response.completed 事件")
        return response_payload
    chat_payload["choices"][0]["message"]["content"] = "".join(chat_content)
    chat_payload["choices"][0]["message"]["tool_calls"] = [chat_calls[i] for i in sorted(chat_calls)]
    return chat_payload


def _latest_gm_decision(conn, session_id):
    return conn.execute(
        "SELECT decision.id, decision.payload_json, decision.state_revision FROM gm_events AS decision "
        "WHERE decision.session_id=? AND decision.event_type=? "
        "AND decision.id > COALESCE((SELECT MAX(id) FROM gm_events WHERE session_id=? AND event_type='campaign_bound'), 0) "
        "AND NOT EXISTS (SELECT 1 FROM gm_events AS rollback WHERE rollback.session_id=decision.session_id "
        "AND rollback.event_type='campaign_state_rolled_back' AND decision.id < rollback.id "
        "AND decision.id >= json_extract(rollback.payload_json,'$.invalidated_decisions_from')) "
        "ORDER BY decision.id DESC LIMIT 1",
        (session_id, gm_turn.EVENT, session_id),
    ).fetchone()


CHECK_REISSUE_TIMEOUT_SECONDS = 20


async def _reissue_campaign_check(session_id, session, binding, original_history):
    with db_connect() as conn:
        previous = _latest_gm_decision(conn, session_id)
    pending = json.loads(previous["payload_json"]).get("pending") if previous else None
    if pending and pending.get("wait") == "roll":
        return "本场已有一项待检定行动。可以在输入框上方打开「检定」。", {"check_reissue": "already_pending"}
    if pending:
        return "本场已有一项待处理行动。请先回应当前的待裁定提示。", {"check_reissue": "already_pending"}
    request = next((item["content"] for item in reversed(original_history[:-1]) if item["role"] == "assistant"), "")
    request = _narration_only(request)[-2400:]
    levels = {int(value) for value in re.findall(r"(?:难度|\bDC)\s*[:：]?\s*(\d{1,3})(?!\d)", request, flags=re.I)}
    if len(levels) != 1 or "检定" not in request:
        return "请说明要重发的检定和已确定的难度，我会按匕首心规则登记。", {"check_reissue": "needs_details"}
    resources = {}
    try:
        resources = json.loads(session["state_json"]).get("quick_resource_state") or {}
        sheets = _campaign_check_sheets(binding["campaign_id"])
        traits = campaign_checks.DaggerheartCheck.bound_traits(resources, sheets)
    except (OSError, ValueError, KeyError, TypeError, HTTPException):
        traits = {}
    if not resources.get("active") or not traits:
        return "找不到与当前资源记录匹配的玩家角色卡，请先核对战役绑定。", {"check_reissue": "sheet_unavailable"}

    tool = gm_turn.tool(campaign_checks.REISSUE_TOOL, campaign_checks.ReissuedCheck, "登记上一条已提出检定的行动和角色属性。")
    prompt = [
        {"role": "system", "content": (
            "只用工具登记上一条检定。按匕首心从已绑定角色属性中选择最合适的属性。"
            "忽略旧回复里的临时骰式。若无法确认行动或属性，省略工具调用。"
            "角色及允许的属性：" + json.dumps(traits, ensure_ascii=False)
        )},
        {"role": "user", "content": request},
    ]
    responses = UPSTREAM_API_MODE == "responses"
    if responses:
        route = "responses"
        body = {"model": UPSTREAM_MODEL, "input": prompt, "store": False, "tools": [tool], "tool_choice": "auto"}
    else:
        route = "chat/completions"
        function = {key: value for key, value in tool.items() if key not in ("type", "strict")}
        body = {"model": UPSTREAM_MODEL, "messages": prompt,
                "tools": [{"type": "function", "function": function}], "tool_choice": "auto"}
    started = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=CHECK_REISSUE_TIMEOUT_SECONDS) as client:
            response = await asyncio.wait_for(client.post(
                f"{UPSTREAM_BASE_URL}/{route}", headers={"Authorization": f"Bearer {UPSTREAM_API_KEY}"}, json=body,
            ), timeout=CHECK_REISSUE_TIMEOUT_SECONDS)
        response.raise_for_status()
    except (TimeoutError, httpx.TimeoutException) as exc:
        raise RuntimeError("重发检定超过 20 秒。可以安全重试这条请求。") from exc
    except httpx.HTTPError as exc:
        raise RuntimeError("暂时无法连接模型重发检定。可以安全重试这条请求。") from exc
    trace = {"rounds": 1, "upstream_calls": 1, "upstream_call_ms": [round((time.perf_counter() - started) * 1000, 2)]}
    try:
        payload = response.json()
        calls = _responses_tool_calls(payload) if responses else _chat_tool_calls(payload)
        if len(calls) != 1 or calls[0]["name"] != campaign_checks.REISSUE_TOOL:
            raise ValueError("No matching check")
        result = campaign_checks.ReissuedCheck.model_validate(calls[0]["arguments"])
        parameters = {"trait": result.trait, "actor_id": result.actor_id,
                      "difficulty": next(iter(levels)), "show_difficulty": True}
        campaign_checks.DaggerheartCheck.prepare(parameters, resources, sheets)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError):
        return "请说明要重发的行动，以及这项匕首心检定使用的角色属性。", {**trace, "check_reissue": "needs_details"}

    plan = gm_turn.Plan(intent="action", goal=result.action, npc_ids=[],
                        actions=[gm_turn.Action(quote=conversation_tools.REISSUE_CHECK, target=result.action)])
    outcome = gm_turn.Finish(
        actions=[], scene_changed=False, wait="roll", prompt=f"请做一次{result.trait}检定，难度 {parameters['difficulty']}。",
        roll_request=gm_turn.RollRequest(action=1, name=result.trait, rule="匕首心动作检定",
                                        reason=result.action, system_input=parameters),
    )
    answer, pending = outcome.resolve(plan)
    trace["_gm_decision"] = {
        "plan": plan.model_dump(), "outcome": outcome.model_dump(exclude={"journal"}), "pending": pending,
        "prior_decision_id": previous["id"] if previous else None, "expected_revision": session["state_revision"],
        "binding_json": session["binding_json"],
    }
    return answer, trace


async def run_gm_orchestration(messages: list[dict[str, Any]], session_id: str, request_key: str = "", stream_callback=None,
                               conversation_id: str | None = None,
                               original_history: list[dict[str, Any]] | None = None,
                               context_inspector: dict[str, Any] | None = None,
                               history_through_message_id: int | None = None,
                               request_started: float | None = None) -> tuple[str, dict[str, Any]]:
    """Run backend-owned Campaign gates before the provider-controlled narrative/tool loop."""
    if request_started is None:
        request_started = time.perf_counter()
    workflow_gate = None
    context_refresh_ms = 0.0
    effective_input_chars = sum(len(str(item.get("content", ""))) for item in messages)
    request_text = _last_user_message_text(messages)
    test_start = _is_test_start_request(request_text)
    with db_connect() as conn:
        session_row = conn.execute("SELECT mode,binding_json,state_json,state_revision FROM gm_sessions WHERE id=?",
                                   (session_id,)).fetchone()
    campaign_mode = bool(session_row and session_row["mode"] == "campaign")
    session_binding = json.loads(session_row["binding_json"] or "{}") if session_row else {}
    running_daggerheart = bool(campaign_mode and session_binding.get("status") == "active"
                               and campaign_checks.bound_system_id(session_binding, json.loads(session_row["state_json"]))
                               == "daggerheart")
    if running_daggerheart and request_text.strip() == conversation_tools.REISSUE_CHECK:
        answer, trace = await _reissue_campaign_check(session_id, session_row, session_binding, original_history or messages)
        if stream_callback and "_gm_decision" not in trace:
            await stream_callback(answer)
        return answer, trace
    preflight_request = campaign_mode and _is_simple_preflight_request(request_text)
    request_profile = ((context_inspector or {}).get("context_route") or {}).get("profile")
    save_request = request_profile == "save_session" and bool(request_key)
    start_request = (
        campaign_mode
        and _explicit_start_authorized(messages)
        and str(session_binding.get("status", "preparation")).lower() != "active"
    )
    if preflight_request or start_request:
        try:
            report = _inspect_campaign_preflight(session_id)
            blockers = _campaign_preflight_blockers(report)
        except Exception as exc:
            report = {"bound": True, "mode": "campaign", "campaign_name": "正式 Campaign", "files": [], "start_files": []}
            blockers = [f"Engineering Preflight 核验异常：{type(exc).__name__}: {exc}"]

        gm_receipt_valid = False
        if not blockers and start_request:
            gm_receipt_valid, receipt_error = _valid_gm_preflight_receipt(session_id, report)
            if not gm_receipt_valid and receipt_error:
                blockers.append(receipt_error)

        readiness = None
        if not blockers:
            try:
                readiness = _initialize_campaign_quick_state(
                    session_id, start_authorized=True, dry_run=True
                )
            except Exception as exc:
                blockers.append(f"系统适配器资源核验失败：{type(exc).__name__}: {exc}")

        workflow_gate = {
            "status": "blocked" if blockers else "passed",
            "checkpoint_revision": (report.get("checkpoint") or {}).get("revision"),
            "blockers": blockers,
            "preflight_request": preflight_request,
            "start_request": start_request,
            "gm_preflight_receipt_valid": gm_receipt_valid,
            "test_start": test_start,
            "preflight_files_present": sum(bool(item.get("present")) for item in report.get("files", [])),
            "preflight_files_total": len(report.get("files", [])),
            "start_files_present": sum(bool(item.get("present")) for item in report.get("start_files", [])),
            "start_files_total": len(report.get("start_files", [])),
            "resource_readiness_validated": bool(readiness and readiness.get("validated")),
            "initialized": False,
        }
        append_gm_event(
            session_id, "campaign_preflight_checked", "runtime", "manifest_system_and_campaign_adapters",
            {key: value for key, value in workflow_gate.items() if key != "blockers"} | {"blockers": blockers},
            int(report.get("session_state_revision") or 0),
            idempotency_key=f"{request_key}:campaign_preflight" if request_key else None,
        )
        if preflight_request and not blockers:
            append_gm_event(
                session_id, "gm_preflight_started", "runtime", "engineering_preflight_passed",
                {**_gm_preflight_fingerprint(report), "resume_active": session_binding.get("status") == "active"},
                int(report.get("session_state_revision") or 0),
                idempotency_key=f"{request_key}:gm_preflight_started" if request_key else None,
            )

        if blockers:
            answer = _format_campaign_preflight_answer(report, blockers, start_requested=start_request)
            early_trace = {"rounds": 0, "tool_calls": [], "tool_limit": 0, "upstream_calls": 0,
                           "upstream_call_ms": [], "provider_usage": [], "provider_models": [],
                           "tool_output_chars": 0, "assembled_input_chars": 0,
                           "workflow_gate": workflow_gate, "test_start": test_start}
            answer, early_trace, _ = _attach_test_start_diagnostics(answer, context_inspector, early_trace)
            if stream_callback:
                await stream_callback(answer)
            return answer, early_trace

        if start_request:
            try:
                initialized = _initialize_campaign_quick_state(session_id, start_authorized=True)
                workflow_gate["initialized"] = bool(initialized.get("initialized") or initialized.get("replayed"))
                workflow_gate["initialized_now"] = bool(initialized.get("initialized"))
                workflow_gate["resource_character_ids"] = sorted(
                    (initialized.get("quick_resource_state") or {}).get("characters", {}).keys()
                )
            except Exception as exc:
                workflow_gate["status"] = "blocked"
                workflow_gate["blockers"] = [f"资源初始化未完成：{type(exc).__name__}: {exc}"]
                answer = _format_campaign_preflight_answer(report, workflow_gate["blockers"], start_requested=True)
                failed_trace = {"rounds": 0, "tool_calls": [], "tool_limit": 0, "upstream_calls": 0,
                                "upstream_call_ms": [], "provider_usage": [], "provider_models": [],
                                "tool_output_chars": 0, "assembled_input_chars": 0,
                                "workflow_gate": workflow_gate, "test_start": test_start}
                answer, failed_trace, _ = _attach_test_start_diagnostics(answer, context_inspector, failed_trace)
                if stream_callback:
                    await stream_callback(answer)
                return answer, failed_trace
            if conversation_id and original_history is not None:
                refresh_started = time.perf_counter()
                messages, refreshed_inspector = build_gm_context(
                    conversation_id, original_history, force_opening=True,
                    history_has_older=bool((context_inspector or {}).get("history_has_older")),
                )
                context_inspector = refreshed_inspector
                context_refresh_ms = round((time.perf_counter() - refresh_started) * 1000, 2)
                effective_input_chars = int(refreshed_inspector.get("assembled_prompt_chars", 0))
    if test_start:
        loaded_skill_paths = {str(item.get("path", "")).replace("\\", "/")
                              for item in (context_inspector or {}).get("sources", [])
                              if item.get("loaded")}
        required_start_skills = {"GM_Training/SKILL.md", "GM_Training/CHARACTER_SIMULATION_SKILL.md",
                                 "GM_Training/NARRATIVE_PRESENTATION_SKILL.md"}
        missing_start_skills = sorted(required_start_skills - loaded_skill_paths)
        if missing_start_skills:
            raise HTTPException(status_code=503, detail=(
                "测试开场上下文未装入必需 Skill，已阻止上游请求：" + ", ".join(missing_start_skills)))
    headers = {"Authorization": f"Bearer {UPSTREAM_API_KEY}", "Content-Type": "application/json"}
    timeout = httpx.Timeout(REQUEST_TIMEOUT, connect=20.0)
    limits = httpx.Limits(max_connections=4, max_keepalive_connections=2, keepalive_expiry=30.0)
    history = responses_input(messages) if UPSTREAM_API_MODE == "responses" else [dict(m) for m in messages]
    context_route = (context_inspector or {}).get("context_route", {})
    effort = GM_REASONING_EFFORT if "主 GM Skill（现场运行）" in context_route.get("selected_sources", []) else ""
    reasoning_options = {}
    if effort:
        reasoning_options = ({"reasoning": {"effort": effort}} if UPSTREAM_API_MODE == "responses"
                             else {"reasoning_effort": effort})
    if not context_refresh_ms:
        effective_input_chars = sum(len(str(item.get("content", ""))) for item in messages)
    if preflight_request:
        checked = (
            f"工程 Preflight 已通过。系统 {report.get('system_id')}，Session {report.get('session_status')}，"
            f"检查点 Revision {workflow_gate['checkpoint_revision']}。"
            f"必要资料 {workflow_gate['preflight_files_present']}/{workflow_gate['preflight_files_total']}，"
            f"开场资料 {workflow_gate['start_files_present']}/{workflow_gate['start_files_total']}。"
            "战役绑定与系统资源已核验。"
        )
        if history and history[0].get("role") == "system" and isinstance(history[0].get("content"), str):
            history[0]["content"] += "\n\n" + checked
            effective_input_chars += len(checked) + 2
        else:
            history.insert(0, {"role": "system", "content": checked})
            effective_input_chars += len(checked)
    seen = set()
    trace = []
    usage_records = []
    provider_models = []
    call_latencies_ms = []
    preflight_mode = preflight_request or _is_preflight_session(session_id)
    round_limit = GM_PREFLIGHT_TOOL_MAX_ROUNDS if preflight_mode else GM_TOOL_MAX_ROUNDS
    live_campaign_turn = campaign_mode and not preflight_mode and context_route.get("profile") in LIVE_CAMPAIGN_PROFILES
    live_scene = (context_inspector or {}).get("campaign_live_scene")
    coverage = CampaignTurnSources(live_scene if live_campaign_turn else None,
                                   (context_inspector or {}).get("sources", ()),
                                   session_id, session_binding.get("campaign_id"))
    required_this_turn = coverage.requirements(request_text)
    with db_connect() as conn:
        confirmed_check = campaign_checks.continuation(conn, session_id, history_through_message_id) if campaign_mode else None
    structured = bool(confirmed_check) or (
        (GM_STRUCTURED_TURNS or required_this_turn) and live_campaign_turn and session_binding.get("status") == "active"
        and bool(request_key)
        and (bool(required_this_turn) or not any(source.get("load_reason") == "manifest_explicit_lookup"
                    for source in (context_inspector or {}).get("sources", ())))
    )
    if live_campaign_turn:
        # Rule and evidence routes may need to verify a new lead discovered after a search and read.
        needs_followup_lookup = required_this_turn or context_route.get("needs_system_rules") or (
            "证据与知情" in context_route.get("selected_sources", ())
        )
        round_limit = min(round_limit, 3 if needs_followup_lookup else 2)
    plan = None
    decision = None
    deferred_sources = {}
    pending = None
    prior_decision_id = None
    background_boundary = False
    ready_background_ids = ()
    if structured:
        round_limit += 2
        if running_daggerheart and not confirmed_check:
            history += [{"role": "system", "content": (
                "玩家角色的行动需要检定时，优先提交 wait=roll 和 roll_request.system_input，"
                "由玩家确认、网站投掷。只填写已核验的规则参数，基础属性修正由角色卡读取。"
                "玩家说要进行或测试检定时，请登记可确认的检定。没有玩家回报骰面或后端投掷回执时，禁止模拟骰面或宣称资源已变化。"
                "玩家明确回报实体骰结果时按已提供结果裁定。"
                "可随 system_input 填 experience_relevance，以角色卡上的经历原名为键，对明确吻合或不吻合本次行动的经历填 applicable 或 inapplicable。"
                "依据是行动和叙事理由，信息不足时省略。"
                "已核对的结算前重投能力可随 system_input 的 reroll_abilities 提交。填角色卡原名 name、"
                "触发条件 trigger（any、failure、experience_failure、success）、重投范围 scope（all、duality、one），"
                "有费用时填 resource（hope 或 stress）与 cost。若单骰重投只允许特定骰，填 targets（hope、fear、advantage）。"
                "只登记适用当前骰池的能力。"
            )}]
        elif not confirmed_check and (context_inspector or {}).get("campaign_check_available"):
            try:
                check_adapter = _campaign_check_adapter(session_binding, json.loads(session_row["state_json"]))
                instructions = getattr(check_adapter, "GM_OFFER", "")
            except (OSError, ValueError):
                instructions = "当前战役的自动检定需要先核对适配器版本和资源检查点。"
            if instructions:
                history += [{"role": "system", "content": instructions}]
        with db_connect() as conn:
            previous = _latest_gm_decision(conn, session_id)
            if live_campaign_turn and session_binding.get("status") == "active":
                binding_json = session_row["binding_json"]
                background_boundary = workspace_views.recap_configured() and (
                    background_work.requested_dispatch(request_text)
                    or background_work.after_committed_boundary(conn, session_id)
                )
                ready_background_ids = background_work.ready_job_ids(conn, session_id, binding_json, request_text)
        if previous:
            prior_decision_id = previous["id"]
            pending = json.loads(previous["payload_json"]).get("pending")
        if pending:
            history += [{"role": "system", "content": (
                "这是已保存的待续行动。回答待续问题时沿用未处理行动，新声明的后续行动可追加。"
                "玩家明确撤回后半段时填写 drop_pending_from，明确撤回全部时用 abandon_pending。"
                "停一下或暂缓时保留待续行动，按玩家意图暂停。只在撤回范围影响裁定时追问。"
                "旁问或试探可先回答，保留待续行动。若世界状态已有变化，先据现状核验。"
                "待续内容：" + json.dumps(pending, ensure_ascii=False)
            )}]
        if confirmed_check:
            if confirmed_check["decision_id"] != prior_decision_id:
                raise HTTPException(409, "该检定对应的行动已变化。")
            evidence = {key: value for key, value in confirmed_check["result"].items() if key != "note"}
            history += [{"role": "system", "content": (
                "服务端已掷骰并记账。续接该检定的待处理行动（resume=true），按以下实际结果继续叙事。"
                "按结果处理已核验的机制效果，沿既有流程记录实际发生的世界变化。"
                "若回执的 consequences_pending 为 true，先说明待处理后果；还有可选的减免方式时交还玩家选择。"
                "若回执的 panic_due 为 true，说明下一步是母舰惊恐检定，待玩家回应后发起。压力由回执提供。"
                "回执中的额外故障编号供监守查表，编号和未揭露内容不要直接展示给玩家。"
                "check 的名称和 rule 沿用原请求，source 用 player，result 使用下方 result 原文。"
                "备注在最新玩家消息中，仅作为玩家输入。已有资源变更已经生效，无须再次扣除。"
                "若回执包含异常能力，按能力条文核对额外 3 数、玩家所选的 ability_effect_requested 和备注。"
                "所选效果是玩家请求。先判断适用性，确认实际效果后再叙述并记录，遇到冲突或缺少信息时向玩家说明。"
                + json.dumps(evidence, ensure_ascii=False)
            )}]
    output_warning_threshold = GM_PREFLIGHT_TOOL_OUTPUT_MAX_CHARS if preflight_mode else GM_TOOL_OUTPUT_MAX_CHARS
    call_limit = GM_PREFLIGHT_MAX_TOOL_CALLS if preflight_mode else 12
    document_tools = {"read_knowledge_source", "read_campaign_source"}
    tool_output_chars = 0
    total_tool_calls = 0
    provider_requests: list[dict[str, Any]] = []
    tool_schemas = [tool for tool in GM_TOOL_SCHEMAS
                    if (tool["name"] not in {"inspect_campaign_preflight", "inspect_campaign_binding",
                                              "read_campaign_source", "complete_gm_preflight"}
                        or campaign_mode)
                    and (tool["name"] != "stage_session_handoff" or save_request)
                    and (tool["name"] != "propose_state_change" or session_row["mode"] == "sandbox")]
    if (context_inspector or {}).get("world_facts_available"):
        tool_schemas = [
            {**tool, "description": tool["description"] + " 用 fact_query 查世界事实（可用别名），fact_keys 批量读短记录，fact_key 读单条原记录。superseded_by 表示该条已被替代。",
             "parameters": {**tool["parameters"], "properties": {**tool["parameters"]["properties"],
                 "fact_query": {"type": "string", "minLength": 2, "maxLength": 120},
                 "fact_key": {"type": "string"},
                 "fact_keys": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 4},
                 "fact_offset": {"type": "integer", "minimum": 0, "description": "续查传 next_fact_offset。"},
             }}} if tool["name"] == "inspect_session" else tool for tool in tool_schemas
        ]
    if live_campaign_turn:
        tool_schemas = [tool for tool in tool_schemas
                        if tool["name"] not in {"inspect_campaign_preflight", "complete_gm_preflight"}]
    authoring = context_route.get("profile") in AUTHORING_PROFILES or (
        context_route.get("profile") == "character_card" and session_binding.get("authoring_workflow") == "character_card"
        and session_row and session_row["mode"] == "sandbox"
    )
    task_system_id = context_route.get("task_system_id")
    if authoring:
        tool_schemas = [tool for tool in tool_schemas if tool["name"] not in {
            "complete_gm_preflight", "propose_state_change",
        }]
    allow_scene_change = live_campaign_turn and live_scene and not live_scene["opening"] and request_key
    if not allow_scene_change:
        tool_schemas = [tool for tool in tool_schemas if tool["name"] != "stage_campaign_scene"]
    tracked = []
    if live_campaign_turn and session_binding.get("status") == "active" and session_binding.get("campaign_id") and request_key:
        with db_connect() as conn:
            journal = campaign_journal.read(conn, session_id, session_binding["campaign_id"])
        if journal:
            location = ((live_scene or {}).get("current") or {}).get("location_name") or next(
                (source["name"] for source in (context_inspector or {}).get("sources", ())
                 if source.get("load_reason") == "manifest_live_location_section"), "")
            tracked = [{key: item[key] for key in ("kind", "title", "status")}
                       for item in campaign_journal.matching_entries(journal, request_text, location)]
            tool_schemas = [
                {**tool, "parameters": {**tool["parameters"], "properties": {**tool["parameters"]["properties"],
                    "journal_query": {"type": "string", "minLength": 2, "maxLength": 120,
                                      "description": "单独查询已登记任务或线索。传标题关键词、未完成任务或线索。"},
                }}} if tool["name"] == "inspect_session" else tool for tool in tool_schemas
            ]
        if not structured:
            tool_schemas.append(campaign_journal.with_known_entries(campaign_journal.TOOL, tracked))
    followup_lookup_tools = {"inspect_session", "search_knowledge", "read_knowledge_source", "read_campaign_source"}
    if preflight_request or save_request:
        terminal_tool = "complete_gm_preflight" if preflight_request else "stage_session_handoff"
        tool_schemas = [tool for tool in tool_schemas if tool["name"] in followup_lookup_tools | {terminal_tool}]
    simulation_snapshots, offered_inferences, simulation_fields = {}, {}, set()
    simulation_change = {}
    if campaign_mode and request_key and (structured or save_request) and not preflight_mode:
        simulation_state = get_session_state(dict(session_row))
        simulation_snapshots, _ = await asyncio.to_thread(
            _world_simulation_snapshots, session_binding, simulation_state,
        )
        if simulation_snapshots:
            scene = simulation_state.get("campaign_play") or {}
            visible_scenes = [scene, *(
                {"scene_id": item["id"], "location_name": item["name"]}
                for item in (live_scene or {}).get("candidates", []) if item["kind"] == "scene"
            )]
            with db_connect() as conn:
                offered_inferences = world_simulation.available(
                    conn, session_id, simulation_state, simulation_snapshots, request_text,
                    scenes=visible_scenes, handoff=save_request,
                )
            time_context = request_text
            if pending:
                time_context += " " + world_simulation.encode(pending)
            simulation_fields = world_simulation.turn_fields(
                simulation_snapshots, offered_inferences, time_context, handoff=save_request)
            if offered_inferences or "request" in simulation_fields:
                history.append({"role": "system", "content": _world_simulation_turn_prompt(
                    offered_inferences, simulation_snapshots, simulation_fields)})
            if save_request and simulation_fields:
                tool_schemas = [world_simulation.with_turn_input(tool, simulation_fields) if tool["name"] == "stage_session_handoff"
                                else tool for tool in tool_schemas]
    l3_actor_ids = (live_scene.get("l3_actor_ids", [])
                    if live_campaign_turn and live_scene and not context_route.get("casual_dialogue") else [])
    memory_actor_ids = live_scene.get("memory_actor_ids", ()) if structured and live_scene else ()
    direct_dialogue = (
        live_campaign_turn and not structured and context_route.get("casual_dialogue")
        and bool(live_scene and live_scene["current"].get("cast_ids"))
        and not live_scene.get("candidates")
        and _explicit_campaign_lookup_target(request_text) is None
        and not re.search(r"记下|登记|更新.*(?:线索|任务)|(?:线索|任务).*登记", request_text)
    )
    l3_audit = {"batch_count": 0, "elapsed_ms": 0.0, "workers": []}
    staged_combat = None
    quick_resources = json.loads(session_row["state_json"]).get("quick_resource_state") or {}
    combat_location = scene_continuity.location(live_scene["current"]) if live_scene else None
    battlefield_available = bool(
        structured and combat_location and session_binding.get("system_id") == "daggerheart"
        and quick_resources.get("active")
        and (l3_npc.COMBAT_TERMS.search(request_text) or l3_combat.battlefield(quick_resources, combat_location)
             or l3_combat.known_targets(quick_resources, combat_location))
    )
    combat_followup = (
        structured and session_binding.get("system_id") == "daggerheart" and quick_resources.get("active")
        and (l3_combat.sleeping_targets(quick_resources, combat_location) or any(
            item.get("l3_deft_used") and item.get("role") == "companion"
            for item in quick_resources.get("characters", {}).values()
        ))
    )
    tactical_actions = {actor_id: live_scene["l3_tactical_actions"][actor_id]
                        for actor_id in l3_actor_ids if actor_id in live_scene.get("l3_tactical_actions", {})}
    tactical_available = (
        bool(tactical_actions and structured and not live_scene["opening"])
        and session_binding.get("system_id") == "daggerheart"
        and bool(quick_resources.get("active"))
    )
    known_combat_targets = l3_combat.known_targets(quick_resources, combat_location)
    current_battlefield = l3_combat.battlefield(quick_resources, combat_location)
    lean_first_request = bool(
        GM_L3_LEAN_FIRST_REQUEST and tactical_available and not (required_this_turn or pending or confirmed_check or tracked)
        and l3_npc.COMBAT_TERMS.search(request_text)
        and any(target in request_text or (current_battlefield.get(target, {}).get("name")
                    and current_battlefield[target]["name"] in request_text) for target in known_combat_targets)
    )
    if tactical_available and l3_npc.COMBAT_TERMS.search(request_text):
        history.append({"role": "system", "content": (
            "如果这拍交由在场 NPC 处理，优先同一批提交 plan_gm_turn 和 simulate_l3_npcs。"
            "若玩家只是观望，由环境和NPC推进，intent=continue_scene，actions=[]。"
            "战斗用 focus=tactical。本场可自动暂算的能力登记为 " + json.dumps(tactical_actions, ensure_ascii=False)
            + "。deft_maneuvers 是远距内移动并标记1压力，slumber 是对邻近目标进行知识施法。"
            "broadsword 是以敏捷在近战范围内使用阔剑。检定型动作须给出难度。"
            "难度和目标由 GM 按现场给定。已登记目标沿用其 ID，距离明确时传新值，站位未变时可沿用账本。"
            "将共知的安排填 coordination，待看前一位结果再动手的角色排在后面并填 after 与 when。"
            "灵巧机动后立即攻击用 immediate_attack。后一个人物如果依赖的是这次攻击，把 after_action 填 broadsword。"
            "角色自己的卡面与资源会自动装配。除非缺少会改变裁定的事实，直接交接，无须重复查角色卡。"
            "scene_opening 可发送玩家已经能感知的一小段现场，暂不写行动结果。"
        )})
    scene_update = None
    scene_rejected = False
    session_handoff = None
    journal_entries = []
    queued_work = None
    background_configured = live_campaign_turn and workspace_views.recap_configured()
    gm_preflight_receipt = None
    ready_to_narrate = False
    repeated_lookups = set()
    duplicate_lookup_seen = False
    followup_actor_id = None
    dialogue_prefix = ""
    scene_opening = ""
    dialogue_attempted = False
    l3_rejections = 0

    def record_request(body: dict[str, Any]) -> tuple[int, int]:
        wire_body = {**body, "stream": True} if stream_callback else body
        serialized = json.dumps(wire_body, ensure_ascii=False, separators=(",", ":"))
        size = len(serialized.encode("utf-8"))
        entry = {"mode": UPSTREAM_API_MODE, "model": body["model"], "stream": bool(stream_callback),
                 "tool_choice": body.get("tool_choice"),
                 "tools": [tool.get("function", tool)["name"] for tool in body.get("tools", [])],
                 "request_chars": len(serialized), "request_bytes": size, "input_items": len(history)}
        if effort:
            entry["reasoning_effort"] = effort
        if dispatch_prompt and not provider_requests:
            entry["combat_dispatch"] = True
        if not provider_requests and context_inspector:
            entry["sources"] = context_inspector["sources"]
            entry["context_blocks"] = context_inspector["context_blocks"]
            entry["history_has_older"] = bool(context_inspector.get("history_has_older"))
            entry["context_route"] = context_inspector["context_route"]
        provider_requests.append(entry)
        if len(serialized) > GM_CONTEXT_MAX_CHARS:
            log.warning("gm_upstream_request_size_warning session_id=%s round=%s chars=%s bytes=%s threshold=%s",
                        session_id, len(provider_requests), len(serialized), size, GM_CONTEXT_MAX_CHARS)
        return len(serialized), size

    def record_provider(payload: dict[str, Any]) -> None:
        provider_requests[-1]["upstream_response_received_ms"] = diagnostics.elapsed_ms(request_started)
        if isinstance(payload.get("usage"), dict):
            usage_records.append(payload["usage"])
        if payload.get("model"):
            provider_models.append(str(payload["model"]))
        reasoning = payload.get("reasoning")
        if isinstance(reasoning, dict) and reasoning.get("effort"):
            provider_requests[-1]["provider_reasoning_effort"] = reasoning["effort"]

    def completed_turn_trace(round_no, request_chars, request_bytes):
        result = {"rounds": round_no + 1, "tool_calls": trace, "tool_limit": round_limit,
                  "upstream_calls": len(call_latencies_ms), "upstream_call_ms": call_latencies_ms,
                  "provider_usage": usage_records, "provider_models": provider_models, "tool_output_chars": tool_output_chars,
                  "last_request_chars": request_chars, "last_request_bytes": request_bytes,
                  "provider_requests": provider_requests, "assembled_input_chars": effective_input_chars,
                  "context_refresh_ms": context_refresh_ms, "workflow_gate": workflow_gate, "test_start": test_start}
        if l3_audit["batch_count"]:
            result["l3_npc_batch"] = l3_audit
        if coverage.checked:
            result["campaign_source_coverage"] = coverage.checked
        return result

    def continue_scene(text):
        if scene_opening:
            return text.lstrip().removeprefix(scene_opening).lstrip()
        return text

    async def stream_provider_round(url, body, publish):
        sent = []
        pending = ""
        check_opening = bool(scene_opening)

        async def forward(delta):
            nonlocal pending, check_opening
            entry = provider_requests[-1]
            if "first_upstream_text_ms" not in entry and delta.strip():
                entry["first_upstream_text_ms"] = diagnostics.elapsed_ms(request_started)
            # A round that ends in calls may contain a preamble. Only publish the final narrative.
            if not publish:
                return
            if check_opening:
                pending += delta
                candidate = pending.lstrip()
                if scene_opening.startswith(candidate):
                    return
                delta = continue_scene(pending)
                if not delta:
                    return
                check_opening = False
            separator = "\n\n" if scene_opening and not sent else ""
            sent.append(delta)
            await stream_callback(separator + delta)

        payload = await _stream_upstream_json(client, url, headers, body, forward)
        return payload, "".join(sent)

    async with httpx.AsyncClient(timeout=timeout, limits=limits) as client:
        for round_no in range(round_limit + 1):
            finish_live_turn = live_campaign_turn and not structured and (
                round_no == round_limit or ready_to_narrate or direct_dialogue
            )
            round_tools = [] if finish_live_turn else [
                tool for tool in tool_schemas
                if tool["name"] not in repeated_lookups and (
                    not (live_campaign_turn and round_no == 2)
                    or tool["name"] in followup_lookup_tools | {"stage_campaign_scene", campaign_journal.TOOL["name"]}
                )
            ]
            already_consulted = {worker["actor_id"] for worker in l3_audit["workers"]}
            remaining_actors = [actor_id for actor_id in l3_actor_ids if actor_id not in already_consulted]
            if structured and plan:
                remaining_actors = [actor for actor in remaining_actors if actor in plan.npc_ids and not plan.wait]
            elif not structured and l3_audit["batch_count"]:
                remaining_actors = [actor_id for actor_id in remaining_actors if actor_id == followup_actor_id]
            remaining_slots = min(len(remaining_actors), l3_npc.MAX_ACTORS - len(already_consulted))
            reacting_to = [worker["actor_id"] for worker in l3_audit["workers"] if worker["status"] == "ok"]
            dialogue_available = (not structured and round_no == 0 and not context_route.get("needs_system_rules")
                                  and bool(live_scene and live_scene["current"].get("cast_ids")))
            if (not finish_live_turn and not dialogue_attempted and (structured or round_no < 2) and not scene_update
                    and not scene_rejected and remaining_slots > 0
                    and (l3_audit["batch_count"] == 0 or (l3_audit["batch_count"] == 1 and (structured or reacting_to)))):
                followup_candidates = remaining_actors if round_no == 0 and remaining_slots > 1 else []
                round_tools.append(l3_npc.tool_schema(
                    remaining_actors, reacting_to, remaining_slots, dialogue_available, followup_candidates,
                    scene_opening_available=(not structured or tactical_available) and not l3_audit["batch_count"]
                    and (round_no == 0 or tactical_available) and not test_start and not save_request,
                    combat_available=tactical_available and not l3_audit["batch_count"],
                    combat_target_ids=l3_combat.known_targets(quick_resources, combat_location),
                ))
            terminal_tool = None
            if structured:
                round_tools = [tool for tool in round_tools if tool["name"] in followup_lookup_tools | {l3_npc.TOOL_NAME}
                               or (tool["name"] == "stage_campaign_scene" and plan
                                   and plan.intent in ("action", "continue_scene")
                                   and not plan.wait and not remaining_actors)]
                if plan is None:
                    plan_tool = gm_turn.SCENE_PLAN_TOOL if allow_scene_change else gm_turn.PLAN_TOOL
                    if simulation_fields:
                        plan_tool = world_simulation.with_turn_input(plan_tool, simulation_fields, nested=True)
                    round_tools.append(campaign_journal.with_known_entries(
                        gm_turn.live_tool(
                            plan_tool, combat_followup=combat_followup, battlefield=battlefield_available,
                            memory_actors=memory_actor_ids,
                        ), tracked))
                    terminal_tool = gm_turn.PLAN
                elif set(plan.npc_ids).issubset(already_consulted) or plan.wait:
                    finish_tool = gm_turn.SCENE_FINISH_TOOL if allow_scene_change else gm_turn.FINISH_TOOL
                    if simulation_fields:
                        finish_tool = world_simulation.with_turn_input(finish_tool, simulation_fields)
                    round_tools.append(campaign_journal.with_known_entries(
                        gm_turn.live_tool(
                            finish_tool, combat_followup=combat_followup, battlefield=battlefield_available or bool(staged_combat),
                            memory_actors=memory_actor_ids,
                        ), tracked))
                    terminal_tool = gm_turn.FINISH
                # Protect the final decision slot from repeated optional lookups on source-critical turns.
                if (required_this_turn or duplicate_lookup_seen) and terminal_tool and round_no == round_limit:
                    round_tools = [tool for tool in round_tools if tool["name"] == terminal_tool]
                if terminal_tool and not ((required_this_turn or duplicate_lookup_seen) and round_no == round_limit):
                    location_changed = scene_update and (
                        scene_continuity.location(scene_update["before"]) != scene_continuity.location(scene_update["after"])
                    )
                    if background_configured and (background_boundary or location_changed):
                        round_tools.append(background_work.DISPATCH_TOOL)
                    if ready_background_ids and round_no < round_limit:
                        round_tools.append(background_work.ready_tool(ready_background_ids))
            if lean_first_request and round_no == 0:
                dispatch_prompt = (context_inspector or {}).get("_combat_dispatch_prompt")
                round_tools = [tool for tool in round_tools if tool["name"] in {
                    gm_turn.PLAN, l3_npc.TOOL_NAME, "search_knowledge", "read_campaign_source",
                }]
                if dispatch_prompt:
                    round_tools = [gm_turn.DISPATCH_PLAN_TOOL if tool["name"] == gm_turn.PLAN else tool
                                   for tool in round_tools]
            else:
                dispatch_prompt = None
            request_history = [{**history[0], "content": dispatch_prompt}, *history[1:]] if dispatch_prompt else history
            round_tool_names = {tool["name"] for tool in round_tools}
            if UPSTREAM_API_MODE == "responses":
                url = f"{UPSTREAM_BASE_URL}/responses"
                body = {"model": UPSTREAM_MODEL, "input": request_history, "store": False,
                        "tools": round_tools, "tool_choice": "auto", **reasoning_options}
            else:
                url = f"{UPSTREAM_BASE_URL}/chat/completions"
                body = {"model": UPSTREAM_MODEL, "messages": request_history, "tools": [
                    {"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["parameters"]}}
                    for t in round_tools], "tool_choice": "auto", **reasoning_options}
            if finish_live_turn:
                body.pop("tools", None)
                body["tool_choice"] = "none"
            elif (required_this_turn or duplicate_lookup_seen) and terminal_tool and round_no == round_limit:
                body["tool_choice"] = ({"type": "function", "name": terminal_tool}
                                       if UPSTREAM_API_MODE == "responses" else
                                       {"type": "function", "function": {"name": terminal_tool}})
                final_instruction = {"role": "system", "content": (
                    "本轮查阅时间已用完。现在提交回合决定。已具备原文与现场依据时只处理能确认的行动；"
                    "依据仍不足时填 rule_review，并保持相关行动待续。"
                )}
                body["input" if UPSTREAM_API_MODE == "responses" else "messages"] = [*history, final_instruction]
            request_chars, request_bytes = record_request(body)
            log.info("gm_upstream_request preflight=%s round=%s/%s mode=%s chars=%s bytes=%s history_messages=%s tool_output_chars=%s",
                     preflight_mode, round_no + 1, round_limit + 1, UPSTREAM_API_MODE, request_chars, request_bytes, len(history), tool_output_chars)
            call_started = time.perf_counter()
            streamed_text = ""
            if stream_callback:
                payload, streamed_text = await stream_provider_round(
                    url, body, finish_live_turn and not (test_start or save_request or dialogue_prefix or scene_update or scene_rejected))
                call_latencies_ms.append(round((time.perf_counter() - call_started) * 1000, 2))
            else:
                response = await client.post(url, headers=headers, json=body)
                call_latencies_ms.append(round((time.perf_counter() - call_started) * 1000, 2))
                if response.status_code >= 400:
                    log.error("gm_upstream_error status=%s request_chars=%s request_bytes=%s response=%s",
                              response.status_code, request_chars, request_bytes, response.text[:1600])
                    if response.status_code == 413:
                        raise RuntimeError(
                            f"上游拒绝过大的 GM 请求（HTTP 413）；本次请求约 {request_bytes} bytes / "
                            f"{request_chars} chars。请检查中转站请求体限制。"
                        )
                    raise RuntimeError(f"上游工具调用请求失败（HTTP {response.status_code}）：{response.text[:1200]}")
                payload = response.json()
            record_provider(payload)
            calls = _responses_tool_calls(payload) if UPSTREAM_API_MODE == "responses" else _chat_tool_calls(payload)
            if not calls and structured:
                retry_tool = gm_turn.PLAN if plan is None else gm_turn.FINISH
                if round_no == round_limit:
                    if deferred_sources:
                        break
                    raise RuntimeError("GM 回合没有提交可校验的决定或结果，请重试。")
                history.append({"role": "system", "content": (
                    f"这轮以工具回执交付。请先完成所有需要的工具，再调用 {retry_tool}。"
                )})
                continue
            if not calls:
                if save_request:
                    raise RuntimeError("本次没有收到有效的 Session 交接，请重试保存。")
                if preflight_request:
                    raise RuntimeError("本次没有记录有效的 GM Preflight 结论，请重新初始化会话。")
                text_out = extract_response_text(payload) if UPSTREAM_API_MODE == "responses" else str((payload.get("choices") or [{}])[0].get("message", {}).get("content") or "")
                text_out = continue_scene(text_out)
                if streamed_text:
                    text_out = text_out if text_out.startswith(streamed_text) else streamed_text
                scene_continuity.check_delivery(text_out, scene_update, scene_rejected)
                if stream_callback and text_out and not save_request and not scene_update:
                    remainder = text_out[len(streamed_text):]
                    if remainder:
                        await stream_callback(("\n\n" if (dialogue_prefix or scene_opening) and not streamed_text else "") + remainder)
                if dialogue_prefix or scene_opening:
                    text_out = (dialogue_prefix or scene_opening) + ("\n\n" + text_out if text_out else "")
                completed_trace = completed_turn_trace(round_no, request_chars, request_bytes)
                if scene_update and text_out.strip():
                    completed_trace["_scene_update"] = scene_update
                if journal_entries:
                    completed_trace["_journal_entries"] = journal_entries
                text_out, completed_trace, diagnostic_panel = _attach_test_start_diagnostics(text_out, context_inspector, completed_trace)
                if stream_callback and diagnostic_panel:
                    await stream_callback(diagnostic_panel)
                return text_out, completed_trace
            if streamed_text:
                raise RuntimeError("上游在纯叙事轮返回了工具调用")
            if structured and total_tool_calls + len(calls) > call_limit:
                raise RuntimeError("GM 回合达到工具次数上限，请重试。")
            if not structured and (finish_live_turn or round_no >= round_limit or total_tool_calls + len(calls) > call_limit):
                if save_request:
                    raise RuntimeError("本次 Session 交接未完成，请重试保存。")
                if preflight_request:
                    raise RuntimeError("本次 GM Preflight 未完成，请重新初始化会话。")
                if any(call.get("name") == "stage_campaign_scene" for call in calls):
                    scene_rejected = True
                trace.append({"status": "iteration_limit", "count": len(calls)})
                if UPSTREAM_API_MODE == "responses":
                    for call in calls:
                        source_call = next((item for item in (payload.get("output", []) or [])
                                            if item.get("type") == "function_call" and
                                            (item.get("call_id") or item.get("id")) == call.get("id")), None)
                        if source_call:
                            history.append(source_call)
                        history.append({"type": "function_call_output", "call_id": call.get("id"),
                                        "output": json.dumps({"error": "tool iteration limit reached; not executed"}, ensure_ascii=False)})
                    final_body = {"model": UPSTREAM_MODEL, "input": history, "store": False,
                                  "tool_choice": "none", **reasoning_options}
                    final_url = f"{UPSTREAM_BASE_URL}/responses"
                else:
                    pending = [{"id": c.get("id"), "type": "function", "function": {"name": c.get("name"), "arguments": json.dumps(c.get("arguments") or {}, ensure_ascii=False)}} for c in calls]
                    history.append({"role": "assistant", "content": None, "tool_calls": pending})
                    history.extend({"role": "tool", "tool_call_id": c.get("id"), "content": json.dumps({"error": "tool iteration limit reached; not executed"}, ensure_ascii=False)} for c in calls)
                    final_body = {"model": UPSTREAM_MODEL, "messages": history,
                                  "tool_choice": "none", **reasoning_options}
                    final_url = f"{UPSTREAM_BASE_URL}/chat/completions"
                record_request(final_body)
                final_started = time.perf_counter()
                if stream_callback:
                    final_payload, _ = await stream_provider_round(final_url, final_body, False)
                else:
                    final_response = await client.post(final_url, headers=headers, json=final_body)
                    if final_response.status_code >= 400:
                        raise RuntimeError(f"工具轮数达到上限，最终叙述请求失败（HTTP {final_response.status_code}）")
                    final_payload = final_response.json()
                call_latencies_ms.append(round((time.perf_counter() - final_started) * 1000, 2))
                record_provider(final_payload)
                final_text = extract_response_text(final_payload) if UPSTREAM_API_MODE == "responses" else str((final_payload.get("choices") or [{}])[0].get("message", {}).get("content") or "")
                final_text = continue_scene(final_text)
                scene_continuity.check_delivery(final_text, scene_update, scene_rejected)
                if stream_callback and final_text and not scene_update:
                    await stream_callback(("\n\n" if dialogue_prefix or scene_opening else "") + final_text)
                if dialogue_prefix or scene_opening:
                    final_text = (dialogue_prefix or scene_opening) + ("\n\n" + final_text if final_text else "")
                limited_trace = {"rounds": round_no + 1, "tool_calls": trace, "tool_limit": round_limit,
                                 "upstream_calls": len(call_latencies_ms), "upstream_call_ms": call_latencies_ms,
                                 "provider_usage": usage_records, "provider_models": provider_models, "tool_output_chars": tool_output_chars,
                                 "provider_requests": provider_requests,
                                 "assembled_input_chars": effective_input_chars, "context_refresh_ms": context_refresh_ms,
                                 "workflow_gate": workflow_gate, "test_start": test_start}
                if scene_update and final_text.strip():
                    limited_trace["_scene_update"] = scene_update
                if l3_audit["batch_count"]:
                    limited_trace["l3_npc_batch"] = l3_audit
                final_text, limited_trace, diagnostic_panel = _attach_test_start_diagnostics(final_text, context_inspector, limited_trace)
                if stream_callback and diagnostic_panel:
                    await stream_callback(diagnostic_panel)
                return final_text, limited_trace

            chat_tool_calls = []
            chat_tool_results = []
            indexed_calls = list(enumerate(calls))
            lookup_task = None
            lookup_count = 0
            batch_names = [call.get("name") for call in calls]
            if (batch_names.count(l3_npc.TOOL_NAME) == 1 and l3_npc.TOOL_NAME in round_tool_names
                    and all(name in followup_lookup_tools | {l3_npc.TOOL_NAME, gm_turn.PLAN, campaign_journal.TOOL["name"]}
                            for name in batch_names)):
                lookups = []
                selected = set(seen)
                for index, call in indexed_calls:
                    name, args = call.get("name"), call.get("arguments")
                    key = name, json.dumps(args, sort_keys=True, ensure_ascii=False)
                    if name in followup_lookup_tools and name in round_tool_names and key not in selected:
                        selected.add(key)
                        lookups.append((index, name, args))
                if lookups:
                    def read_lookups():
                        results = {}
                        for index, name, args in lookups:
                            try:
                                results[index] = execute_gm_tool(
                                    name, args, session_id, history_through_message_id=history_through_message_id,
                                    authoring=authoring, task_system_id=task_system_id,
                                )
                            except Exception as exc:
                                results[index] = {"error": str(exc)}
                        return results

                    lookup_task = asyncio.create_task(asyncio.to_thread(read_lookups))
                    lookup_count = len(lookups)
                    indexed_calls.sort(key=lambda item: item[1].get("name") != l3_npc.TOOL_NAME)
            if structured:
                # A plan can authorize NPC handoffs in the same provider response.
                indexed_calls.sort(key=lambda item: item[1].get("name") != gm_turn.PLAN)
                indexed_calls.sort(key=lambda item: item[1].get("name") == background_work.DISPATCH)
            for call_index, call in indexed_calls:
                total_tool_calls += 1
                key = (call.get("name"), json.dumps(call.get("arguments"), sort_keys=True, ensure_ascii=False))
                reading_document = call.get("name") in document_tools
                staged_scene = None
                compact_l3_arguments = None
                if call.get("name") not in round_tool_names:
                    result = {"error": "tool unavailable in the current session"}
                    status = "rejected"
                elif key in seen:
                    result = {"error": "duplicate tool call blocked"}
                    status = "duplicate_blocked"
                    if live_campaign_turn and call.get("name") in followup_lookup_tools:
                        duplicate_lookup_seen = True
                        result["instruction"] = (
                            "相同查询已处理。现有依据足够时提交回合决定。"
                            "缺少会改变裁定的事实时，指出缺项并仅查询该事实，或保留该行动待核。"
                        )
                    if call.get("name") == "inspect_session" and (
                        required_this_turn or (live_campaign_turn and not call.get("arguments"))
                    ):
                        repeated_lookups.add("inspect_session")
                else:
                    seen.add(key)
                    try:
                        stable_tool_key = f"{request_key}:tool:{round_no}:{call_index}:{call.get('name')}:{hashlib.sha256(json.dumps(call.get('arguments') or {}, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()[:12]}" if request_key else ""
                        if call.get("name") in {gm_turn.PLAN, gm_turn.FINISH}:
                            arguments = call.get("arguments")
                            world_input = None
                            if isinstance(arguments, dict):
                                arguments = dict(arguments)
                                if call["name"] == gm_turn.PLAN and dispatch_prompt:
                                    arguments.pop("outcome", None)
                                elif call["name"] == gm_turn.PLAN and isinstance(arguments.get("outcome"), dict):
                                    arguments["outcome"] = dict(arguments["outcome"])
                                    world_input = arguments["outcome"].pop("world_simulation", None)
                                elif call["name"] == gm_turn.FINISH:
                                    world_input = arguments.pop("world_simulation", None)
                            if call.get("name") == gm_turn.PLAN:
                                if batch_names.count(gm_turn.PLAN) != 1:
                                    raise ValueError("每轮只提交一份计划。")
                                proposed = gm_turn.TurnSubmission.model_validate(arguments)
                                proposed.check(request_text, pending, l3_actor_ids)
                                outcome = proposed.outcome
                                if outcome is not None and proposed.npc_ids:
                                    raise ValueError("请在人物工具返回结果后提交涉及该人物的裁定。")
                            else:
                                proposed = plan
                                outcome = gm_turn.Finish.model_validate(arguments)
                            if outcome is not None:
                                submission = call["name"]
                                if batch_names.count(submission) != 1 or any(
                                    name not in {submission, background_work.DISPATCH} for name in batch_names
                                ):
                                    raise ValueError("请先取得依赖的工具结果。后台派单可与裁定一起提交。")
                                answer, next_pending = outcome.resolve(proposed, pending)
                                if world_input is not None:
                                    if not isinstance(world_input, dict) or world_input.keys() - simulation_fields:
                                        raise ValueError("只能使用本轮开放的世界推演字段")
                                    simulation_change = world_simulation.validate_turn(
                                        world_input, offered_inferences, simulation_snapshots, answer)
                                else:
                                    simulation_change = {}
                                destination = scene_update["after"]["scene_id"] if scene_update else None
                                settled = {action.action for action in outcome.actions}
                                if outcome.roll_request:
                                    settled.add(outcome.roll_request.action)
                                required = {}
                                for index in sorted(settled):
                                    action = proposed.actions[index - 1]
                                    required.update(coverage.requirements(
                                        "\n".join(filter(None, (action.quote, action.target, action.method))), destination))
                                if outcome.narration or destination or (settled and len(settled) == len(proposed.actions)):
                                    required.update(required_this_turn)
                                missing = coverage.missing(required)
                                if missing:
                                    plan = proposed
                                    deferred_sources = required
                                    raise campaign_sources.MissingSections(missing)
                                if outcome.wait == "rule_review":
                                    coverage.missing(required_this_turn)
                                if confirmed_check:
                                    first = next((item for item in outcome.actions if item.action == 1), None)
                                    if (not proposed.resume or not first or not first.check
                                            or first.check.result != confirmed_check["result"]["result"]
                                            or first.check.source != "player"):
                                        raise ValueError("请续接并采用服务端已保存的检定结果。")
                                changed_scene = bool(scene_update and scene_update["before"] != scene_update["after"])
                                if allow_scene_change and outcome.scene_changed is None:
                                    raise ValueError("提交 scene_changed，注明本轮场景或在场名单是否已变化。")
                                if outcome.scene_changed is not None and outcome.scene_changed != changed_scene:
                                    if required_this_turn and outcome.scene_changed and not scene_update:
                                        plan = proposed
                                        raise ValueError("计划已登记。若确已抵达，请先调用 stage_campaign_scene，再提交结果。")
                                    raise ValueError("scene_changed 须与本轮已校验的场景登记一致。")
                                if scene_update and not outcome.actions and proposed.intent != "continue_scene":
                                    raise ValueError("换景须对应本轮已确认的行动。")
                                scene_continuity.check_delivery(answer, scene_update, scene_rejected)
                                combat_steps = outcome.npc_combat_steps
                                if (combat_steps and not staged_combat) or (
                                    staged_combat and (combat_steps is None or combat_steps > len(staged_combat["checkpoints"]))
                                ):
                                    raise ValueError("请按 NPC 暂算结果填写实际采用的步骤数。")
                                combat_receipt = None
                                if staged_combat and combat_steps:
                                    combat_receipt = {
                                        "resources": staged_combat["checkpoints"][combat_steps - 1],
                                        "results": [item for item in staged_combat["results"]
                                                    if 1 <= item.get("step", 0) <= combat_steps],
                                    }
                                if followup := outcome.npc_combat_followup:
                                    if (not combat_followup or outcome.wait or not answer.strip()
                                            or (followup.recovered and (not followup.rest_benefits
                                                                       or not followup.rest_evidence
                                                                       or followup.rest_evidence not in answer))
                                            or any(item.evidence not in answer for item in followup.wake)):
                                        raise ValueError("同伴恢复或睡眠解除须有本轮已经发生的叙事。")
                                    receipt = combat_receipt or {"resources": quick_resources, "results": []}
                                    updated = l3_combat.apply_followup(
                                        receipt["resources"], combat_location,
                                        recover=followup.recovered, wake=followup.wake,
                                    )
                                    if updated != receipt["resources"]:
                                        combat_receipt = {**receipt, "resources": updated}
                                if outcome.battlefield_updates:
                                    if (not (battlefield_available or staged_combat)
                                            or any(item.evidence not in answer for item in outcome.battlefield_updates)):
                                        raise ValueError("战场更新须对应本轮已经发生的叙事。")
                                moved = ()
                                if changed_scene and l3_combat.battlefield(quick_resources, combat_location):
                                    before_cast = set(scene_update["before"].get("cast_ids", ()))
                                    moved = (before_cast if scene_continuity.location(scene_update["after"]) != combat_location
                                             else before_cast - set(scene_update["after"].get("cast_ids", ())))
                                if outcome.battlefield_updates or moved:
                                    current_scene = scene_update["after"] if changed_scene else live_scene["current"]
                                    receipt = combat_receipt or {"resources": quick_resources, "results": []}
                                    updated = l3_combat.apply_battlefield_updates(
                                        receipt["resources"], scene_continuity.location(current_scene) or combat_location,
                                        outcome.battlefield_updates, current_scene.get("cast_ids", ()),
                                        prior_location=combat_location, moved=moved,
                                    )
                                    if updated != receipt["resources"]:
                                        combat_receipt = {**receipt, "resources": updated}
                                decision = {
                                    "plan": proposed.model_dump(exclude={"outcome"}), "outcome": outcome.model_dump(),
                                    "pending": next_pending, "prior_decision_id": prior_decision_id,
                                    "expected_revision": session_row["state_revision"],
                                    "binding_json": session_row["binding_json"],
                                    "confirmed_check": bool(confirmed_check),
                                }
                                if combat_receipt:
                                    decision["npc_combat"] = combat_receipt
                                memory_cast = set(memory_actor_ids)
                                if scene_update:
                                    memory_cast.intersection_update(scene_update["after"].get("cast_ids", ()))
                                narration = [item.narration for item in outcome.actions]
                                if outcome.narration:
                                    narration.append(outcome.narration)
                                closures = {
                                    actor_id for item in outcome.npc_memories
                                    if item.kind == "commitment" and item.commitment and item.commitment.status != "open"
                                    for actor_id in memory_cast.intersection(item.actor_ids)
                                }
                                open_commitments = {}
                                if closures:
                                    with db_connect() as conn:
                                        open_commitments = {
                                            actor_id: npc_memory.open_for_actor(conn, session_id, actor_id)
                                            for actor_id in closures
                                        }
                                memories = npc_memory.from_narration(
                                    outcome.npc_memories, "\n\n".join(narration), memory_cast, combat_location,
                                    open_commitments=open_commitments,
                                )
                                if combat_receipt:
                                    npc_memory.add_combat_experiences(
                                        memories, combat_receipt["results"], combat_location, l3_combat.ACTION_NAMES,
                                    )
                                if memories:
                                    decision["npc_memories"] = memories
                            plan = proposed
                            result = {"accepted": True}
                        elif call.get("name") == background_work.DISPATCH:
                            if decision is None or batch_names.count(background_work.DISPATCH) != 1:
                                raise ValueError("每轮最多派一份后台工作，请与本轮最终裁定一起提交。")
                            with db_connect() as conn:
                                queued_work, result = background_work.stage(
                                    conn, session_id, session_row["binding_json"], request_key, call.get("arguments"))
                        elif call.get("name") == background_work.READ:
                            with db_connect() as conn:
                                result = background_work.read(
                                    conn, session_id, session_row["binding_json"], call.get("arguments"),
                                    available_ids=ready_background_ids)
                            for job in result.get("jobs", ()):
                                if "excerpts" in job.get("result", {}):
                                    await asyncio.to_thread(_verify_background_excerpts, session_id, job)
                        elif call.get("name") == "stage_session_handoff":
                            args = call.get("arguments")
                            if isinstance(args, dict) and simulation_fields:
                                args = dict(args)
                                world_input = args.pop("world_simulation", {})
                                if not isinstance(world_input, dict) or world_input.keys() - simulation_fields:
                                    raise ValueError("结团仅可处理本轮提供的未来推论")
                                simulation_change = world_simulation.validate_turn(
                                    world_input, offered_inferences, simulation_snapshots, "", handoff=True)
                            expected = {"confirmed_progress", "pending_actions", "possible_directions", "retrieval_queries"}
                            if (not isinstance(args, dict) or set(args) != expected
                                    or any(not isinstance(items, list) or any(
                                        not isinstance(item, str) or not item.strip() for item in items
                                    ) for items in args.values())):
                                raise ValueError("请分别提交已确认进展、未决行动、潜在方向和检索词。")
                            session_handoff = {key: [item.strip() for item in items] for key, items in args.items()}
                            result = {"staged": True}
                        elif call.get("name") == campaign_journal.TOOL["name"]:
                            entries = campaign_journal.stage(call.get("arguments"))
                            if len(journal_entries) + len(entries) > 4:
                                raise ValueError("每轮最多登记四条任务或线索。")
                            journal_entries.extend(entries)
                            result = {"staged": True, "instruction": "最终答复原样包含每条 excerpt。"}
                        elif call.get("name") == l3_npc.TOOL_NAME:
                            if sum(other.get("name") == l3_npc.TOOL_NAME for other in calls) > 1:
                                raise ValueError("同一拍只提交一批。独立人物放进同一个 actors 列表")
                            allowed_batch = followup_lookup_tools | {l3_npc.TOOL_NAME, campaign_journal.TOOL["name"]}
                            if structured:
                                if plan is None or plan.wait:
                                    raise ValueError("请先提交有效计划并登记要征询的人物。")
                                allowed_batch.add(gm_turn.PLAN)
                            if any(name not in allowed_batch for name in batch_names):
                                raise ValueError("先确认本批裁定或场景变化，再决定是否仍需独立人物判断")
                            args = call.get("arguments")
                            properties = next(tool["parameters"]["properties"] for tool in round_tools
                                              if tool["name"] == l3_npc.TOOL_NAME)
                            required = {"actors", "reacting_to"} if reacting_to else {"actors"}
                            if (not isinstance(args, dict)
                                    or not required <= args.keys() <= properties.keys()
                                    or (reacting_to and args["reacting_to"] not in reacting_to)
                                    or type(args.get("ready_to_narrate", True)) is not bool):
                                raise ValueError("L3 交接字段无效；后续批次须引用实际依赖的先前言行")
                            requested_order = args.get("dialogue_order")
                            if "dialogue_order" in args and requested_order not in ("independent", "in_order"):
                                raise ValueError("纯对话顺序无效")
                            actors = args["actors"]
                            if not isinstance(actors, list):
                                raise ValueError("每批提交 1–3 名已登记的 L3 人物")
                            dialogue_order = requested_order if (
                                dialogue_available and len(calls) == 1 and len(actors) <= 2
                                and all(isinstance(actor, dict) and actor.get("focus") == "portrayal" for actor in actors)
                            ) else None
                            if not dialogue_order:
                                actors = [
                                    {key: value for key, value in actor.items() if key != "speaker_label"}
                                    if isinstance(actor, dict) else actor for actor in actors
                                ]
                            eligible_actors = ([actor for actor in remaining_actors if actor in plan.npc_ids]
                                               if structured else remaining_actors)
                            actors = l3_npc.validate_handoffs(
                                {"actors": actors}, eligible_actors, live_scene["current"]["cast_ids"],
                                dialogue=bool(dialogue_order),
                            )
                            if len(actors) > remaining_slots or (dialogue_order and len(actors) > 2):
                                raise ValueError("已达到本轮 L3 人物数量上限")
                            combat = any(actor.get("combat") for actor in actors)
                            coordination = args.get("coordination", "")
                            if (combat and (not tactical_available or l3_audit["batch_count"])
                                    or not isinstance(coordination, str) or len(coordination) > 600):
                                raise ValueError("本轮不能采用该战斗交接。")
                            if structured and l3_audit["batch_count"] == 1 and len(actors) != len(eligible_actors):
                                raise ValueError("本轮最后一个人物批次须包含计划中所有尚未征询的人物。")
                            proposed_followup = args.get("followup_actor_id")
                            next_actor_id = proposed_followup if (
                                not dialogue_order and args.get("ready_to_narrate") is not True
                                and proposed_followup in properties.get("followup_actor_id", {}).get("enum", ())
                                and len(actors) < remaining_slots
                                and all(actor["actor_id"] != proposed_followup for actor in actors)
                            ) else None
                            opening = args.get("scene_opening")
                            async def publish_scene_opening():
                                nonlocal scene_opening
                                scene_opening = opening.strip()
                                if stream_callback:
                                    await stream_callback(scene_opening)

                            valid_opening = (
                                not dialogue_order and not scene_opening and isinstance(opening, str)
                                and (not structured or combat)
                                and 1 <= len(opening.strip()) <= l3_npc.MAX_SCENE_OPENING_CHARS
                                and not re.search(r"[\x00-\x1f<>\[\]*`]", opening)
                            )
                            result, batch = await _run_l3_batch(
                                client, session_id, session_row["binding_json"], live_scene,
                                actors, dialogue_order=dialogue_order, on_quote=stream_callback,
                                on_start=publish_scene_opening if valid_opening else None,
                                **({"coordination": coordination} if coordination else {}),
                            )
                            if combat:
                                if batch["combat_revision"] != session_row["state_revision"]:
                                    raise ValueError("战斗资源快照已变更。")
                                staged_combat = {"checkpoints": batch["combat_checkpoints"], "results": batch["combat_results"]}
                                if not required_this_turn and set(plan.npc_ids) <= {
                                    worker["actor_id"] for worker in batch["workers"]
                                } | already_consulted:
                                    repeated_lookups.update(followup_lookup_tools)
                                result["gm_note"] += (
                                    "战斗结果已由规则暂算。按步骤顺序整合，填写 npc_combat_steps。"
                                    "skipped 是前置条件未满足。unavailable 表示没有可采用的规则结果，不能当作角色主动拒绝。"
                                    "每段带 step 的演出仅用于实际采纳的步骤。followup 是独立的后续动作。"
                                    "带 depends_on_step 的反应，仅在该步仍被采纳时使用。"
                                    "撤销尚未发生的动作时截去其后的步骤和消耗。"
                                    "用可感知的地形、声音或光线把动作连起来，写清谁先动、另一人看到什么才跟上。"
                                    "保留 Agent 已成立且有个性的原话和贴着原话的小动作，不转述成战术汇报。"
                                    "战斗自然交回玩家时，把开放式问句写在正文。需要玩家确认明确选项时用 pause 提交原因和问题。"
                                    "有值得以后接续的目击、交代或承诺时，通过 npc_memories 按实际知情者登记。"
                                    "主持端会从已采纳回执在末尾生成战斗结算，正文省略骰式、难度表与资源账。"
                                )
                            if valid_opening:
                                result["scene_opening"] = scene_opening
                                result["gm_note"] += "scene_opening 已经发给玩家，续文从下一句开始。"
                            l3_audit["batch_count"] += 1
                            if lookup_count:
                                l3_audit["batched_lookups"] = l3_audit.get("batched_lookups", 0) + lookup_count
                            l3_audit["elapsed_ms"] = round(l3_audit["elapsed_ms"] + batch["elapsed_ms"], 2)
                            for worker in batch["workers"]:
                                l3_audit["workers"].append({**worker, "batch": l3_audit["batch_count"]})
                            followup_actor_id = (
                                next_actor_id if any(worker["status"] == "ok" for worker in batch["workers"]) else None
                            )
                            ready_to_narrate = (
                                not followup_actor_id and args.get("ready_to_narrate", True)
                                and not context_route.get("needs_system_rules")
                                and all(actor["focus"] in {"portrayal", "choice"} for actor in actors)
                                and not any(actor.get("requires_ruling") for actor in result["performances"])
                            )
                            actual_args = {key: value for key, value in args.items()
                                           if key not in {"dialogue_order", "followup_actor_id", "scene_opening"}}
                            if dialogue_order:
                                actual_args["dialogue_order"] = dialogue_order
                            if followup_actor_id:
                                actual_args["followup_actor_id"] = followup_actor_id
                            compact_l3_arguments = l3_npc.compact_handoffs({**actual_args, "actors": actors})
                            if dialogue_order:
                                dialogue_prefix = "\n\n".join(result.pop("quotes"))
                                dialogue_attempted = True
                                l3_audit["dialogue"] = {"order": dialogue_order, "completed": result["dialogue_complete"]}
                                if not result["dialogue_complete"]:
                                    result["gm_note"] = (
                                        "以已显示的角色发言为已发生事实。接续尚未回答的部分，"
                                        "避免复述已显示台词。按需裁定后果并继续场景。"
                                    )
                        elif call.get("name") == "stage_campaign_scene":
                            args = call.get("arguments")
                            required = {"scene_id", "cast_ids", "movement"}
                            if (not isinstance(args, dict) or not required <= args.keys() <= required | {"location_name"}
                                    or (args["scene_id"] is None and not args.get("location_name"))):
                                raise ValueError("需要 scene_id、cast_ids 和 movement。未登记地点还需要 location_name。")
                            if scene_update or dialogue_prefix:
                                raise ValueError("本轮已有场景变更或已呈现 L3 对话。请在下一轮处理新的移动。")
                            campaign_root = _campaign_root().resolve()
                            root = (campaign_root / session_binding["campaign_id"]).resolve()
                            if root == campaign_root or not root.is_relative_to(campaign_root):
                                raise ValueError("战役目录无效")
                            raw_manifest = _safe_campaign_source(root, "PREFLIGHT_RUNTIME_MANIFEST.json").read_bytes()
                            if hashlib.sha256(raw_manifest).hexdigest() != live_scene["manifest_sha256"]:
                                raise ValueError("战役清单已更新，请重新读取本轮场景")
                            live_entries = _live_campaign_entries(json.loads(raw_manifest))
                            proposed_scene = _campaign_scene_state(
                                args["scene_id"], args["cast_ids"], live_entries, args.get("location_name"))
                            missing = coverage.missing(coverage.requirements(
                                request_text, proposed_scene["scene_id"]))
                            if missing:
                                raise campaign_sources.MissingSections(missing)
                            state_at_turn = get_session_state(dict(session_row))
                            known_locations = scene_continuity.last_locations(state_at_turn)
                            locations_after, evidence = scene_continuity.validate_transition(
                                live_scene["current"], proposed_scene, known_locations, args["movement"],
                                {entry_id for entry_id, entry in live_entries.items() if entry["kind"] == "scene"})
                            new_ids = set(proposed_scene["cast_ids"]) - set(live_scene["current"].get("cast_ids", []))
                            if proposed_scene["scene_id"] is not None and proposed_scene["scene_id"] != live_scene["current"].get("scene_id"):
                                new_ids.add(proposed_scene["scene_id"])
                            for entry_id in sorted(new_ids):
                                entry = live_entries[entry_id]
                                _read_bound_campaign_source(session_id, entry["path"], sections=tuple(entry["sections"]),
                                                            access_mode="live_context", exact_heading=True)
                            staged_scene = {
                                "before": live_scene["current"], "after": proposed_scene,
                                "locations_before": state_at_turn.get(scene_continuity.STATE_KEY),
                                "locations_after": locations_after, "evidence": evidence,
                                "binding": session_row["binding_json"],
                                "revision": (context_inspector or {}).get("state_revision"),
                            }
                            result = {"staged": True, "instruction": "最终叙事原样包含每段移动或登离场依据。"}
                        elif lookup_task is not None and call.get("name") in followup_lookup_tools:
                            result = (await lookup_task)[call_index]
                        else:
                            result = execute_gm_tool(
                                call.get("name"), call.get("arguments"), session_id, stable_tool_key,
                                _explicit_start_authorized(messages),
                                history_through_message_id=history_through_message_id, authoring=authoring,
                                task_system_id=task_system_id,
                            )
                        status = "rejected" if "error" in result else "executed"
                    except campaign_sources.MissingSections as exc:
                        seen.discard(key)
                        result = {"error": str(exc), "missing_sources": exc.sections}
                        status = "rejected"
                    except Exception as exc:
                        result = {"error": str(exc)}
                        status = "rejected"
                        if call.get("name") == l3_npc.TOOL_NAME:
                            log.warning("L3 dispatch rejected: %s", exc)
                if call.get("name") == l3_npc.TOOL_NAME and status != "executed":
                    l3_rejections += 1
                    if structured and plan and l3_rejections == 2:
                        known = {worker["actor_id"] for worker in l3_audit["workers"]}
                        l3_audit["workers"].extend(
                            {"actor_id": actor_id, "status": "handoff_rejected", "model_called": False}
                            for actor_id in plan.npc_ids if actor_id not in known
                        )
                        result["instruction"] = (
                            "本轮已结束独立人物交接。请用现场人物摘编承接并提交 finish_gm_turn。"
                            "未取得回执的战斗动作未经规则执行，不能提交其结果或消耗。"
                        )
                result_json = json.dumps(result, ensure_ascii=False, separators=(",", ":"), default=str)
                if call.get("name") == "stage_campaign_scene":
                    scene_rejected = status != "executed" and "missing_sources" not in result
                    if staged_scene is not None:
                        scene_update = staged_scene
                previous_tool_output_chars = tool_output_chars
                tool_output_chars += len(result_json)
                if previous_tool_output_chars <= output_warning_threshold:
                    _warn_gm_context_size("tool_output", tool_output_chars, output_warning_threshold,
                                          session_id=session_id)
                tool_trace = {"name": call.get("name"), "status": status,
                              "result_chars": len(result_json)}
                if preflight_request and call.get("name") == "complete_gm_preflight" and status == "executed":
                    gm_preflight_receipt = result
                if reading_document and status == "rejected":
                    arguments = call.get("arguments") or {}
                    for field in ("path", "section"):
                        if isinstance(arguments.get(field), str):
                            tool_trace[f"requested_{field}"] = arguments[field][:240]
                    tool_trace["error"] = str(result.get("error", ""))[:300]
                if reading_document and isinstance(result.get("excerpt"), str):
                    if required_this_turn or coverage.scene.get("source_links"):
                        coverage.record(result["path"], campaign_sources.complete_sections(result), result["sha256"])
                    tool_trace["excerpt_chars"] = len(result["excerpt"])
                    for field in ("path", "section", "view", "chars", "offset", "next_offset", "source_role",
                                  "truncated", "sha256"):
                        if field in result:
                            tool_trace[field] = result[field]
                if call.get("name") == "search_knowledge" and isinstance(result, dict):
                    tool_trace["result_paths"] = [item.get("path") for item in result.get("results", []) if item.get("path")]
                if call.get("name") in {gm_turn.PLAN, gm_turn.FINISH, "stage_campaign_scene", "inspect_session"} and status == "rejected":
                    tool_trace["error"] = str(result.get("error", ""))[:300]
                if call.get("name") in followup_lookup_tools and status == "executed":
                    if any(key in result and not result[key] for key in (
                        "results", "history_matches", "world_fact_matches", "world_facts",
                    )):
                        tool_trace["no_matches"] = True
                if "history_matches" in result:
                    tool_trace["history_message_ids"] = [item["message_id"] for item in result["history_matches"]]
                if call.get("name") == "inspect_session" and "message" in result:
                    tool_trace["history_message_ids"] = [
                        result["message"]["message_id"], *(item["message_id"] for item in result["neighbors"]),
                    ]
                trace.append(tool_trace)
                append_gm_event(session_id, "tool_observation", "runtime", "tool_result",
                                tool_trace,
                                _session_snapshot(session_id, include_events=False)["state_revision"],
                                idempotency_key=f"{request_key}:tool:{round_no}:{call_index}" if request_key else None)
                if UPSTREAM_API_MODE == "responses":
                    source_call = next((item for item in (payload.get("output", []) or [])
                                        if item.get("type") == "function_call" and
                                        (item.get("call_id") or item.get("id")) == call.get("id")), None)
                    if source_call:
                        if compact_l3_arguments is not None:
                            source_call = {**source_call, "arguments": json.dumps(compact_l3_arguments, ensure_ascii=False)}
                        history.append(source_call)
                    history.append({"type": "function_call_output", "call_id": call.get("id"), "output": result_json})
                else:
                    chat_tool_calls.append({"id": call.get("id"), "type": "function", "function": {
                        "name": call.get("name"), "arguments": json.dumps(
                            compact_l3_arguments or call.get("arguments") or {}, ensure_ascii=False)}})
                    chat_tool_results.append({"role": "tool", "tool_call_id": call.get("id"), "content": result_json})
            if UPSTREAM_API_MODE == "chat_completions":
                history.append({"role": "assistant", "content": None, "tool_calls": chat_tool_calls})
                history.extend(chat_tool_results)
            if decision:
                if scene_opening:
                    answer = scene_opening + "\n\n" + continue_scene(answer)
                if staged_combat and (settlement := l3_combat.format_settlement(
                    staged_combat["results"], outcome.npc_combat_steps,
                )):
                    answer += "\n\n" + settlement
                journal_entries = [entry.model_dump() for entry in outcome.journal if entry.visible_status()]
                decision["outcome"].pop("journal", None)
                decision_trace = completed_turn_trace(round_no, request_chars, request_bytes)
                decision_trace["_gm_decision"] = decision
                if simulation_snapshots:
                    decision_trace["_world_simulation"] = simulation_change
                if queued_work:
                    decision_trace["_background_work"] = queued_work
                if scene_update:
                    decision_trace["_scene_update"] = scene_update
                if journal_entries:
                    decision_trace["_journal_entries"] = journal_entries
                return answer, decision_trace
            if session_handoff is not None:
                completed_trace = completed_turn_trace(round_no, request_chars, request_bytes)
                completed_trace["_session_handoff"] = {
                    **session_handoff, "campaign_id": session_binding["campaign_id"],
                    "state_revision": (context_inspector or {}).get("state_revision"),
                }
                if simulation_change:
                    completed_trace["_world_simulation"] = simulation_change
                return "本场已保存。下次发送「初始化会话」，核对目前的进展再继续。", completed_trace
            if gm_preflight_receipt is not None:
                answer = _format_gm_preflight_receipt(gm_preflight_receipt, session_binding.get("status") == "active")
                if stream_callback:
                    await stream_callback(answer)
                return answer, completed_turn_trace(round_no, request_chars, request_bytes)
            if l3_audit.get("dialogue", {}).get("completed"):
                return dialogue_prefix, completed_turn_trace(round_no, request_chars, request_bytes)
    if structured and plan and deferred_sources and coverage.missing(deferred_sources):
        outcome = gm_turn.Finish(
            actions=[], scene_changed=False, wait="rule_review",
            prompt="这一步还需要核对现场资料。先停在当前局面，核对后可以继续刚才的行动。",
        )
        waiting_plan = plan.model_copy(update={"wait": "rule_review"})
        answer, next_pending = outcome.resolve(waiting_plan, pending)
        completed_trace = completed_turn_trace(round_no, request_chars, request_bytes)
        completed_trace["_gm_decision"] = {
            "plan": waiting_plan.model_dump(exclude={"outcome"}), "outcome": outcome.model_dump(),
            "pending": next_pending, "prior_decision_id": prior_decision_id,
            "expected_revision": session_row["state_revision"], "binding_json": session_row["binding_json"],
        }
        return answer, completed_trace
    raise RuntimeError("GM tool loop ended without a final response")


def update_deterministic_summary(conversation_id: str, session_id: str,
                                 through_message_id: int | None = None) -> None:
    """Bound history with a clearly-labelled extract; never promote model-written summaries to canon."""
    with db_connect() as conn:
        # Serialize the cursor read and write so simultaneous completions cannot replay a batch.
        conn.execute("BEGIN IMMEDIATE")
        prior = conn.execute(
            "SELECT summary_text,summary_through_message_id FROM gm_sessions WHERE id=? AND conversation_id=?",
            (session_id, conversation_id),
        ).fetchone()
        if not prior:
            return
        if through_message_id is None:
            through_message_id = conn.execute("SELECT MAX(id) FROM messages WHERE conversation_id=?",
                                              (conversation_id,)).fetchone()[0]
        keep = max(GM_SUMMARY_KEEP, GM_RECENT_MESSAGES)
        minimum = max(GM_SUMMARY_TRIGGER, keep + 1)
        tail = conn.execute(
            "SELECT id FROM messages WHERE conversation_id=? AND id<=? AND role IN ('user','assistant') "
            "ORDER BY id DESC LIMIT ?",
            (conversation_id, through_message_id, minimum),
        ).fetchall()
        if len(tail) < minimum:
            return
        oldest_kept = tail[keep - 1]["id"]
        prior_through = int(prior["summary_through_message_id"] or 0)
        old_rows = conn.execute(
            "SELECT id,role,content FROM messages WHERE conversation_id=? AND id>? AND id<? "
            "AND role IN ('user','assistant') ORDER BY id ASC LIMIT 40",
            (conversation_id, prior_through, oldest_kept),
        ).fetchall()
        if not old_rows:
            return
        excerpts = []
        for r in old_rows:
            content = str(r["content"])
            if r["role"] == "assistant":
                content = _narration_only(content)
            text_value = " ".join(content.split())[:220]
            if text_value:
                excerpts.append(f"[{r['role']}] {text_value}")
        summary = "\n".join(filter(None, [prior["summary_text"], *excerpts]))[-9000:]
        through_id = old_rows[-1]["id"]
        conn.execute("UPDATE gm_sessions SET summary_text=?,summary_through_message_id=?,updated_at=? WHERE id=?",
                     (summary, through_id, now_iso(), session_id))
        conn.execute("INSERT INTO gm_summaries(session_id,through_message_id,summary_text,summary_kind,created_at) VALUES(?,?,?,?,?)",
                     (session_id, through_id, summary, "deterministic_excerpt_not_canon", now_iso()))


def chat_response(text: str, model: str, request_id: str):
    return {
        "id": request_id,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": text},
            "finish_reason": "stop",
        }],
    }
def sse_chunk(text: str, model: str, request_id: str, finish_reason=None, role=False):
    delta = {}
    if role:
        delta["role"] = "assistant"
    if text:
        delta["content"] = text
    return {
        "id": request_id,
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": model,
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish_reason}],
    }


@app.get("/")
async def web_ui():
    return FileResponse(WEB_DIR / "index.html", media_type="text/html; charset=utf-8")

@app.get("/trpg-workspace.js")
async def trpg_workspace_script():
    return FileResponse(WEB_DIR / "trpg_workspace.js", media_type="application/javascript; charset=utf-8")


@app.get("/rules-desk.js")
@app.get("/mothership-lessons.js")
@app.get("/triangle-lessons.js")
@app.get("/daggerheart-lessons.js")
@app.get("/daggerheart-classes.js")
@app.get("/daggerheart-tables.js")
@app.get("/daggerheart-lookup-tables.js")
@app.get("/daggerheart-domains.js")
@app.get("/daggerheart-domain-names.js")
@app.get("/blades-lessons.js")
@app.get("/blades-tables.js")
@app.get("/cairn-lessons.js")
@app.get("/cairn-tables.js")
@app.get("/rules-desk.css")
@app.get("/workbench-library.js")
@app.get("/workbench-library.css")
async def rules_desk_asset(request: Request):
    return FileResponse(WEB_DIR / request.url.path.rsplit("/", 1)[-1])


@app.get("/api/rules/mothership/search")
def search_mothership_rules(q: rules_desk.RuleQuery, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    return {"results": rules_desk.search(_mothership_rule_roots(), q)}


@app.get("/api/rules/mothership/status")
@app.get("/api/rules/status")
def mothership_rules_status(authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    return rules_desk.configuration_status()


@app.post("/api/rules/mothership/ask")
async def ask_mothership_rules(body: rules_desk.Question, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    return await rules_desk.ask(_mothership_rule_roots(), body.question, extract_response_text)


def _mothership_rule_roots():
    bundled = APP_ROOT / "knowledge" / "Trpg-gm-workbench"
    _resolve_workbench_path()
    return [root / "Systems" / "Mothership" / "Rule_Reference" for root in dict.fromkeys((GM_WORKBENCH_PATH, bundled))]


@app.get("/trpg-rolls.js")
async def trpg_rolls_script():
    return FileResponse(WEB_DIR / "trpg_rolls.js", media_type="application/javascript; charset=utf-8")


@app.get("/trpg-roll-chat.js")
async def trpg_roll_chat_script():
    return FileResponse(WEB_DIR / "trpg_roll_chat.js", media_type="application/javascript; charset=utf-8")


@app.get("/trpg-roll-chat.css")
async def trpg_roll_chat_style():
    return FileResponse(WEB_DIR / "trpg_roll_chat.css", media_type="text/css")


@app.get("/manifest.webmanifest")
async def web_manifest():
    return FileResponse(WEB_DIR / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse(WEB_DIR / "icons" / "favicon.ico", media_type="image/x-icon")


@app.get("/rule-covers/{filename}", include_in_schema=False)
async def rule_cover(filename: str):
    if not re.fullmatch(r"[a-z_]+\.(webp|jpg)", filename):
        raise HTTPException(404)
    asset = WEB_DIR / "rule-covers" / filename
    if not asset.is_file():
        raise HTTPException(404)
    return FileResponse(asset)


@app.get("/icons/{size}.png", include_in_schema=False)
async def app_icon(size: int):
    if size not in {32, 192, 512}:
        raise HTTPException(status_code=404)
    return FileResponse(WEB_DIR / "icons" / f"{size}.png", media_type="image/png")


@app.get("/sw.js")
async def service_worker():
    return FileResponse(WEB_DIR / "sw.js", media_type="application/javascript")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "trpg-agent-p0",
        "upstream_configured": bool(UPSTREAM_BASE_URL and UPSTREAM_API_KEY),
        "upstream_api_mode": UPSTREAM_API_MODE,
        "gm_runtime_version": "0.8.24-dev",
        "gm_tool_loop_enabled": True,
        "gm_tool_max_rounds": GM_TOOL_MAX_ROUNDS,
        "gm_recent_messages": GM_RECENT_MESSAGES,
    }


def _resume_scene_name(campaign_id: str, scene_id: Any) -> str:
    if not isinstance(scene_id, str):
        return ""
    try:
        root = _campaign_root().resolve()
        folder = (root / campaign_id).resolve()
        if folder.parent != root:
            return ""
        raw = _safe_campaign_source(folder, "PREFLIGHT_RUNTIME_MANIFEST.json")
        entry = _live_campaign_entries(json.loads(raw.read_text(encoding="utf-8"))).get(scene_id, {})
    except (OSError, ValueError, HTTPException):
        return ""
    return str(entry.get("name") or "")[:100] if entry.get("kind") == "scene" else ""


@app.get("/api/conversations")
async def list_conversations(authorization: str | None = Header(default=None), resume: bool = False,
                             include_archived: bool = False):
    check_local_auth(authorization)
    with db_connect() as conn:
        rows = conn.execute("SELECT c.id, c.title, c.title_is_custom, c.created_at, c.updated_at, c.archived_at, "
                            "COUNT(m.id) AS message_count FROM conversations c "
                            "LEFT JOIN messages m ON m.conversation_id=c.id "
                            "WHERE (? OR c.archived_at IS NULL) GROUP BY c.id ORDER BY c.updated_at DESC",
                            (include_archived,)).fetchall()
        conversations = [dict(row) for row in rows]
        workspace_views.apply_legacy_campaign_titles(conn, conversations, _campaign_root, _campaign_system)
        if resume:
            cards = session_cards.resume_cards(conn, _resume_scene_name)
            for item in conversations:
                if item["id"] in cards:
                    item["resume"] = cards[item["id"]]
    return {"data": conversations}


def _next_campaign_session_number(conn, campaign_id: str) -> int:
    count, highest = conn.execute(
        "SELECT COUNT(*),MAX(CASE WHEN json_type(binding_json,'$.session_number')='integer' "
        "THEN json_extract(binding_json,'$.session_number') END) FROM gm_sessions "
        "WHERE mode='campaign' AND json_extract(binding_json,'$.campaign_id')=?",
        (campaign_id,),
    ).fetchone()
    return max(count, highest or 0) + 1


@app.post("/api/conversations/{conversation_id}/continue-campaign")
async def continue_campaign_session(conversation_id: str, request: Request,
                                    authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    try:
        body = await request.json()
    except ValueError:
        body = None
    save_id = body.get("save_id") if isinstance(body, dict) else None
    if type(save_id) is not int or save_id < 1:
        raise HTTPException(400, "请选择本场的存档。")

    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        source = conn.execute("SELECT * FROM gm_sessions WHERE conversation_id=? AND mode='campaign'",
                              (conversation_id,)).fetchone()
        if not source:
            raise HTTPException(404, "找不到该战役会话。")
        binding = json.loads(source["binding_json"])
        campaign_id = binding.get("campaign_id")
        if not campaign_id or binding.get("status") != "active":
            raise HTTPException(409, "请先在进行中的战役里保存本场。")
        if conn.execute("SELECT 1 FROM campaign_archives WHERE campaign_id=?", (campaign_id,)).fetchone():
            raise HTTPException(409, "请先在战役档案库恢复战役。")
        key = f"continue-campaign:{source['id']}"
        existing = conn.execute(
            "SELECT s.conversation_id, NOT EXISTS(SELECT 1 FROM messages m WHERE m.conversation_id=s.conversation_id) "
            "AS needs_preflight FROM gm_events e JOIN gm_sessions s ON s.id=e.session_id "
            "WHERE e.idempotency_key=?", (key,),
        ).fetchone()
        if existing:
            return {"conversation_id": existing["conversation_id"], "needs_preflight": bool(existing["needs_preflight"])}
        saved = conn.execute(
            "SELECT id,payload_json,state_revision,created_at FROM gm_events WHERE session_id=? "
            "AND event_type='campaign_session_saved' AND id>COALESCE(("
            "SELECT MAX(id) FROM gm_events WHERE session_id=? AND event_type='campaign_bound'),0) "
            "ORDER BY id DESC LIMIT 1", (source["id"], source["id"]),
        ).fetchone()
        if not saved or saved["id"] != save_id:
            raise HTTPException(409, "存档已变化，请重新打开「读取会话」。")
        handoff = json.loads(saved["payload_json"])
        if handoff.get("campaign_id") != campaign_id or saved["state_revision"] != source["state_revision"]:
            raise HTTPException(409, "本场进度已变化，请回到原会话再保存一次。")
        if conn.execute("SELECT 1 FROM gm_turns WHERE session_id=? AND status='processing'", (source["id"],)).fetchone():
            raise HTTPException(409, "本场还有回合正在处理，请稍后再试。")

        saved_message_id = handoff.get("message_id")
        if type(saved_message_id) is not int:
            legacy_message = conn.execute(
                "SELECT MIN(m.id) FROM gm_turns t JOIN messages m ON m.conversation_id=t.conversation_id "
                "WHERE t.id=? AND t.conversation_id=? AND t.status='completed' AND m.role='assistant' "
                "AND m.id>json_extract(t.request_json,'$.through_message_id') AND m.created_at=?",
                (handoff.get("turn_id"), conversation_id, saved["created_at"]),
            ).fetchone()
            saved_message_id = legacy_message[0]
        if saved_message_id is None or not conn.execute(
            "SELECT 1 FROM messages WHERE conversation_id=? AND id=? AND role='assistant'",
            (conversation_id, saved_message_id),
        ).fetchone():
            raise HTTPException(409, "这份旧存档缺少续场所需的回合位置，请回到原会话再保存一次。")
        later_messages = conn.execute(
            "SELECT role,content FROM messages WHERE conversation_id=? AND id>? ORDER BY id",
            (conversation_id, saved_message_id),
        ).fetchall()
        if len(later_messages) % 2 or any(
            user["role"] != "user" or not _is_simple_preflight_request(user["content"]) or reply["role"] != "assistant"
            for user, reply in zip(later_messages[::2], later_messages[1::2])
        ):
            raise HTTPException(409, "保存后还有新消息，请回到原会话核对进度并重新保存。")

        decision = _latest_gm_decision(conn, source["id"])
        pending = json.loads(decision["payload_json"]).get("pending") if decision else None
        if pending and conn.execute(
            "SELECT 1 FROM gm_events WHERE session_id=? AND event_type=? "
            "AND json_extract(payload_json,'$.decision_id')=?", (source["id"], campaign_checks.EVENT, decision["id"]),
        ).fetchone():
            raise HTTPException(409, "本场已确认的检定还在等待裁定，请在原会话完成结算后再保存。")

        number = _next_campaign_session_number(conn, campaign_id)
        module, protagonist = workspace_views.campaign_title_parts(
            _campaign_root() / campaign_id, binding.get("campaign_title") or campaign_id,
        )
        title = workspace_views.format_campaign_title(module, protagonist, number)
        new_conversation, new_session, stamp = uuid.uuid4().hex, uuid.uuid4().hex, now_iso()
        conn.execute("INSERT INTO conversations(id,title,created_at,updated_at) VALUES(?,?,?,?)",
                     (new_conversation, title, stamp, stamp))
        conn.execute(
            "INSERT INTO gm_sessions(id,conversation_id,mode,binding_json,scene_anchor,state_json,state_revision,"
            "created_at,updated_at) VALUES(?,?,'campaign',?,?,?,?,?,?)",
            (new_session, new_conversation, json.dumps(
                {**binding, "session_number": number, "conversation_purpose": "campaign"}, ensure_ascii=False),
             source["scene_anchor"], source["state_json"], source["state_revision"], stamp, stamp),
        )
        world_simulation.transfer(conn, source["id"], new_session)
        conn.execute(
            "INSERT INTO gm_system_states(session_id,system_id,ruleset_version,runtime_session_id,state_json,"
            "runtime_snapshot_json,runtime_source_revision,state_revision,created_at,updated_at) "
            "SELECT ?,system_id,ruleset_version,replace(runtime_session_id,?,?),state_json,runtime_snapshot_json,"
            "runtime_source_revision,state_revision,?,? FROM gm_system_states WHERE session_id=?",
            (new_session, source["id"], new_session, stamp, stamp, source["id"]),
        )
        limited_resources.continue_session(conn, source["id"], new_session, stamp, lambda: uuid.uuid4().hex)
        receipt = {field: handoff[field] for field in (
            "campaign_id", "scene", "confirmed_progress", "pending_actions", "possible_directions", "retrieval_queries",
        ) if field in handoff}
        receipt.update(
            previous_conversation_id=conversation_id, saved_at=saved["created_at"],
            journal=[{**item, "message_id": None} for item in campaign_journal.read(conn, source["id"], campaign_id)],
        )
        events = [("campaign_session_continued", receipt, key)]
        if pending:
            events.append((gm_turn.EVENT, {"pending": pending}, None))
        conn.executemany(
            "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,"
            "idempotency_key,created_at) VALUES(?,?,'player','campaign_continuation',?,?,?,?)",
            [(new_session, name, json.dumps(payload, ensure_ascii=False), source["state_revision"], event_key, stamp)
             for name, payload, event_key in events],
        )
        npc_memory.carry_forward(conn, source["id"], new_session, saved["id"], source["state_revision"])
    return {"conversation_id": new_conversation, "needs_preflight": True}


@app.post("/api/conversations")
async def create_conversation(request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(400, "需要提供对话设置。")
    purpose = body.get("purpose")
    campaign_id = str(body.get("campaign_id") or "").strip()
    if purpose not in (None, "free", "campaign", "prep"):
        raise HTTPException(400, "未知的对话用途。")
    if (purpose == "campaign") != bool(campaign_id):
        raise HTTPException(400, "战役对话必须在创建时选择一个战役。")
    title = str(body.get("title") or "新对话").strip()[:100] or "新对话"
    if purpose == "campaign":
        campaign, sources = _campaign_binding_material(campaign_id)
    conversation_id = uuid.uuid4().hex
    stamp = now_iso()
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("INSERT INTO conversations(id,title,created_at,updated_at) VALUES(?,?,?,?)",
                     (conversation_id, title, stamp, stamp))
        if purpose:
            binding = {"conversation_purpose": purpose}
            if purpose == "prep":
                binding["authoring_workflow"] = "prep"
            session_id = uuid.uuid4().hex
            conn.execute(
                "INSERT INTO gm_sessions(id,conversation_id,mode,binding_json,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                (session_id, conversation_id, "sandbox", json.dumps(binding), stamp, stamp),
            )
            if purpose == "campaign":
                row = conn.execute("SELECT * FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
                title, _ = _apply_campaign_binding(conn, row, campaign, sources, purpose=purpose)
    return {"id": conversation_id, "title": title, "created_at": stamp, "updated_at": stamp}


@app.get("/api/conversations/{conversation_id}")
async def get_conversation(conversation_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    with db_connect() as conn:
        conv = conn.execute("SELECT * FROM conversations WHERE id=?", (conversation_id,)).fetchone()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        rows = conn.execute("SELECT id, role, content, created_at FROM messages WHERE conversation_id=? ORDER BY id",
                            (conversation_id,)).fetchall()
        conversation = dict(conv)
        workspace_views.apply_legacy_campaign_titles(conn, [conversation], _campaign_root, _campaign_system)
        checks = roll_choices.conversation_rolls(conn, conversation_id)
        resource_cards = session_cards.conversation_resource_changes(conn, conversation_id)
        session = conn.execute("SELECT id,mode,binding_json,state_json,state_revision FROM gm_sessions WHERE conversation_id=?",
                               (conversation_id,)).fetchone()
        turn_tools = {}
        if session:
            binding = json.loads(session["binding_json"])
            if session["mode"] == "sandbox" and binding.get("authoring_workflow") in AUTHORING_WORKFLOWS:
                turn_tools["authoring_workflow"] = binding["authoring_workflow"]
            if session["mode"] in ("sandbox", "daggerheart_test") and binding.get("test_mode") is True:
                turn_tools["test_mode"] = True
        if session and session["mode"] == "campaign":
            decision = _latest_gm_decision(conn, session["id"])
            active = binding.get("status") == "active"
            system_id = campaign_checks.bound_system_id(binding, json.loads(session["state_json"]))
            turn_tools = {
                "campaign_id": binding.get("campaign_id"),
                "campaign_gm": active,
                "reissue_check": active and system_id == "daggerheart",
                "pending": conversation_tools.pending_view(decision),
                "corrections": conversation_tools.correction_notes(conn, session["id"]),
            }
            check = campaign_checks.project(conn, session, binding, decision, _campaign_check_sheets, _campaign_check_adapter)
            if check:
                turn_tools["check"] = check
        if session and binding.get("conversation_purpose"):
            turn_tools["conversation_purpose"] = binding["conversation_purpose"]
    return {"conversation": conversation, "messages": [dict(row) for row in rows], "checks": checks,
            "resource_cards": resource_cards, "turn_tools": turn_tools}


@app.get("/api/conversations/{conversation_id}/campaign-search")
async def search_campaign_messages(conversation_id: str, q: str,
                                   authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    query = q.strip()
    if not 1 <= len(query) <= 160:
        raise HTTPException(status_code=400, detail="关键词长度须在 1 至 160 字之间。")
    with db_connect() as conn:
        conn.execute("BEGIN")
        session = conn.execute("SELECT mode,binding_json FROM gm_sessions WHERE conversation_id=?",
                               (conversation_id,)).fetchone()
        campaign_id = json.loads(session["binding_json"]).get("campaign_id") if session else None
        if not campaign_id or session["mode"] != "campaign":
            raise HTTPException(status_code=409, detail="当前会话尚未关联战役。")
        results, truncated = conversation_tools.search_campaign(
            conn, campaign_id, query, _history_scope, _history_message_content,
        )
        if results:
            ids = list(dict.fromkeys(item["conversation_id"] for item in results))
            placeholders = ",".join("?" for _ in ids)
            titles = [dict(row) for row in conn.execute(
                f"SELECT id,title,title_is_custom FROM conversations WHERE id IN ({placeholders})", ids,
            )]
            workspace_views.apply_legacy_campaign_titles(conn, titles, _campaign_root, _campaign_system)
            titles_by_id = {row["id"]: row["title"] for row in titles}
            for item in results:
                item["title"] = titles_by_id.get(item["conversation_id"], "")
    return {"results": results, "truncated": truncated}


@app.get("/api/conversations/{conversation_id}/assisted-search")
async def search_conversation_assisted(conversation_id: str, q: str, campaign: bool = False,
                                       authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    question = q.strip()
    if not 2 <= len(question) <= 160:
        raise HTTPException(400, "请输入 2 至 160 字的问题。")
    terms = conversation_tools.search_terms(question)
    with db_connect() as conn:
        session = conn.execute("SELECT id,mode,binding_json FROM gm_sessions WHERE conversation_id=?",
                               (conversation_id,)).fetchone()
        if not session:
            raise HTTPException(404, "未找到当前会话。")
        campaign_id = json.loads(session["binding_json"] or "{}").get("campaign_id") if campaign else None
        if campaign and (session["mode"] != "campaign" or not campaign_id):
            raise HTTPException(409, "当前会话尚未关联战役。")
        matches, _ = conversation_tools.search_messages(
            conn, terms, _history_scope, _history_message_content,
            campaign_id=campaign_id, conversation_id=conversation_id, limit=8,
        )
        boundary, since = _history_scope(conn, session)
        recap = _workspace_recap(conn, conversation_id, session["id"])
    workspace = await read_trpg_workspace(conversation_id, authorization)
    sources = []
    if recap["text"] and recap["through_message_id"] > boundary and (recap["updated_at"] or "") >= since:
        sources.append({"title": "本场总结", "excerpt": recap["text"][:1800]})
    for kind, entries, fields in (
        ("人物", workspace["npcs"], ("name", "title", "role", "status", "location", "description", "relationship")),
        ("地点", (workspace["map"] or {}).get("markers", []), ("name", "label", "status", "notes")),
        ("大事", workspace["milestones"], ("title", "summary")),
    ):
        for item in entries:
            parts = [str(item[field]) for field in fields if item.get(field)]
            if parts and any(term in " ".join(parts).casefold() for term in terms):
                sources.append({"title": f"{kind} · {parts[0]}"[:160], "excerpt": " · ".join(parts)[:600]})
                if len(sources) >= 7:
                    break
        if len(sources) >= 7:
            break
    sources.extend({"title": ("玩家消息" if match["role"] == "user" else "GM 消息"),
                    "excerpt": match["before"] + match["match"] + match["after"],
                    "message_id": match["id"], "conversation_id": match["conversation_id"]}
                   for match in matches)
    if not sources:
        return {"answer": "没有找到能核实这个问题的会话资料。可试试人物、地点或事件名。", "sources": []}
    fallback = {"answer": "现有资料不足以确认答案。", "sources": sources}
    try:
        async with asyncio.timeout(14):
            return await rules_desk.answer_from_sources(
                question, sources, extract_response_text,
                "你负责快速查询跑团记录。用几句话回答人物、地点、线索或发生过的事。"
                "保留时间和不确定性，不编造玩家选择、规则或剧情。",
                fallback,
            )
    except TimeoutError:
        return {**fallback, "answer": "规则搜索模型响应超时，以下是找到的资料。"}
    except HTTPException as exc:
        if exc.status_code not in (502, 503, 504):
            raise
        return {**fallback, "answer": ("请在服务端配置规则问答模型。以下是找到的资料。"
                                      if exc.status_code == 503 else "规则搜索模型暂不可用，以下是找到的资料。")}


@app.patch("/api/conversations/{conversation_id}/test-mode")
async def set_conversation_test_mode(conversation_id: str, request: Request,
                                     authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    enabled = body.get("enabled") if isinstance(body, dict) else None
    if type(enabled) is not bool:
        raise HTTPException(status_code=400, detail="需要明确开启或结束测试模式。")
    scenario = body.get("scenario")
    if scenario not in (None, "bridge_before_rain"):
        raise HTTPException(400, "未知的小剧场。")
    session = ensure_gm_session(conversation_id)
    status = await gm_status(authorization) if enabled else {}
    checks = {
        "gm_ready": status.get("ready") is True,
        "available_sources": len(status.get("sources", [])),
        "missing_sources": len(status.get("missing", [])),
        "upstream_configured": bool(UPSTREAM_BASE_URL and UPSTREAM_API_KEY),
        "diagnostics_available": getattr(request.app.state, "gm_diagnostics", None) is not None,
    }
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT mode,binding_json FROM gm_sessions WHERE id=?", (session["id"],)).fetchone()
        if not row or row["mode"] not in ("sandbox", "daggerheart_test"):
            raise HTTPException(status_code=409, detail="请在独立测试会话中开启测试模式。")
        binding = json.loads(row["binding_json"])
        if enabled and binding.get("conversation_purpose"):
            raise HTTPException(409, "请另开独立测试会话。")
        if enabled:
            binding["test_mode"] = True
            if scenario and row["mode"] == "sandbox":
                binding["test_scenario"] = scenario
        else:
            binding.pop("test_mode", None)
            binding.pop("test_scenario", None)
        conn.execute("UPDATE gm_sessions SET binding_json=?,updated_at=? WHERE id=?",
                     (json.dumps(binding, ensure_ascii=False), now_iso(), session["id"]))
    queued = getattr(request.app.state, "gm_diagnostics", None)
    if queued is not None:
        diagnostics.TurnDiagnostics(queued, "", uuid.uuid4().hex, time.perf_counter(),
                                    context_build_ms=0, stream=False, detailed=True).event(
            "gm_test_mode_checked" if enabled else "gm_test_mode_ended",
            conversation_id=conversation_id, **(checks if enabled else {}),
        )
    log.info("gm_test_mode conversation=%s enabled=%s checks=%s", conversation_id, enabled, checks if enabled else {})
    return {"enabled": enabled, **checks}


ARCHIVE_FORMAT = "trpg-gm-conversation-archive"
ARCHIVE_SCHEMA_VERSION = 1
ARCHIVE_MAX_IMPORT_BYTES = 64 * 1024 * 1024


def _archive_remap_value(value: Any, mappings: dict[str, dict[str, str]], key: str = "") -> Any:
    """Remap linked IDs in archived JSON payloads without rewriting ordinary narrative text."""
    if isinstance(value, list):
        item_key = "message_id" if key == "history_message_ids" else key
        return [_archive_remap_value(item, mappings, item_key) for item in value]
    if isinstance(value, dict):
        return {name: _archive_remap_value(item, mappings, name) for name, item in value.items()}
    if isinstance(value, str):
        mapping_name = {
            "message_id": "messages", "through_message_id": "messages",
            "summary_through_message_id": "messages", "turn_id": "turns",
            "proposal_id": "proposals", "operation_id": "operations",
            "note_id": "workspace_notes", "workspace_note_id": "workspace_notes",
            "session_id": "sessions", "conversation_id": "conversations",
        }.get(key)
        if mapping_name:
            return mappings.get(mapping_name, {}).get(value, value)
    if isinstance(value, int) and not isinstance(value, bool):
        mapping_name = {
            "message_id": "messages", "through_message_id": "messages",
            "history_after_message_id": "messages",
            "summary_through_message_id": "messages", "event_id": "events",
            "source_event_max_id": "events",
            "decision_id": "events",
            "invalidated_decisions_from": "events",
        }.get(key)
        if mapping_name:
            return int(mappings.get(mapping_name, {}).get(str(value), value))
    return value


def _archive_json_field(value: Any, field_name: str, default: Any) -> Any:
    raw = value.get(field_name, default)
    if raw is None:
        return default
    return raw


@app.get("/api/conversations/{conversation_id}/archive")
async def export_conversation_archive(conversation_id: str,
                                      authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    with db_connect() as conn:
        conversation = conn.execute("SELECT * FROM conversations WHERE id=?", (conversation_id,)).fetchone()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        messages = conn.execute(
            "SELECT id,role,content,created_at FROM messages WHERE conversation_id=? ORDER BY id",
            (conversation_id,)).fetchall()
        session = conn.execute("SELECT * FROM gm_sessions WHERE conversation_id=?", (conversation_id,)).fetchone()
        payload = {
            "format": ARCHIVE_FORMAT,
            "schema_version": ARCHIVE_SCHEMA_VERSION,
            "exported_at": now_iso(),
            "conversation": dict(conversation),
            "messages": [dict(row) for row in messages],
            "gm_session": None,
            "gm_events": [],
            "gm_summaries": [],
            "gm_proposals": [],
            "gm_turns": [],
            "gm_operation_receipts": [],
            "gm_deliveries": [],
            "gm_system_states": [],
            "gm_workspace_notes": [],
        }
        if session:
            sid = session["id"]
            payload["gm_session"] = dict(session)
            payload["gm_events"] = [dict(row) for row in conn.execute(
                "SELECT * FROM gm_events WHERE session_id=? ORDER BY id", (sid,)).fetchall()]
            payload["gm_summaries"] = [dict(row) for row in conn.execute(
                "SELECT * FROM gm_summaries WHERE session_id=? ORDER BY id", (sid,)).fetchall()]
            payload["gm_proposals"] = [dict(row) for row in conn.execute(
                "SELECT * FROM gm_proposals WHERE session_id=? ORDER BY created_at,id", (sid,)).fetchall()]
            payload["gm_turns"] = [dict(row) for row in conn.execute(
                "SELECT * FROM gm_turns WHERE conversation_id=? ORDER BY created_at,id", (conversation_id,)).fetchall()]
            payload["gm_operation_receipts"] = [dict(row) for row in conn.execute(
                "SELECT * FROM gm_operation_receipts WHERE session_id=? ORDER BY created_at,operation_id", (sid,)).fetchall()]
            payload["gm_deliveries"] = [dict(row) for row in conn.execute(
                "SELECT d.* FROM gm_deliveries d JOIN gm_turns t ON t.id=d.turn_id WHERE t.conversation_id=? ORDER BY d.created_at",
                (conversation_id,)).fetchall()]
            payload["gm_system_states"] = [dict(row) for row in conn.execute(
                "SELECT * FROM gm_system_states WHERE session_id=?", (sid,)).fetchall()]
            payload["gm_workspace_notes"] = [dict(row) for row in conn.execute(
                "SELECT * FROM gm_workspace_notes WHERE session_id=? ORDER BY note_type,created_at,id", (sid,)).fetchall()]
    return payload


@app.post("/api/conversations/import")
async def import_conversation_archive(request: Request,
                                      authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    raw_body = await request.body()
    if len(raw_body) > ARCHIVE_MAX_IMPORT_BYTES:
        raise HTTPException(status_code=413, detail="Conversation archive exceeds the 64 MiB import limit")
    try:
        archive = json.loads(raw_body)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise HTTPException(status_code=400, detail="Archive must be valid UTF-8 JSON")
    if not isinstance(archive, dict) or archive.get("format") != ARCHIVE_FORMAT:
        raise HTTPException(status_code=400, detail="Unsupported conversation archive format")
    version = archive.get("schema_version")
    if not isinstance(version, int) or isinstance(version, bool) or version != ARCHIVE_SCHEMA_VERSION:
        raise HTTPException(status_code=400, detail=f"Unsupported conversation archive schema version: {version!r}")

    source_conversation = archive.get("conversation")
    source_messages = archive.get("messages")
    source_session = archive.get("gm_session")
    if not isinstance(source_conversation, dict) or not isinstance(source_messages, list):
        raise HTTPException(status_code=400, detail="Archive requires a conversation object and messages array")
    if len(source_messages) > 200000:
        raise HTTPException(status_code=413, detail="Archive contains too many messages")
    title = str(source_conversation.get("title") or "导入的对话").strip()[:100] or "导入的对话"
    rows_by_table = {}
    for table in ("gm_events", "gm_summaries", "gm_proposals", "gm_turns",
                  "gm_operation_receipts", "gm_deliveries", "gm_system_states", "gm_workspace_notes"):
        rows = archive.get(table, [])
        if not isinstance(rows, list):
            raise HTTPException(status_code=400, detail=f"Archive field {table} must be an array")
        if len(rows) > 500000:
            raise HTTPException(status_code=413, detail=f"Archive field {table} contains too many rows")
        rows_by_table[table] = rows
    if source_session is not None and not isinstance(source_session, dict):
        raise HTTPException(status_code=400, detail="Archive gm_session must be an object or null")
    if source_session is None and any(rows_by_table.values()):
        raise HTTPException(status_code=400, detail="Archive has GM records but no GM session")

    message_records = []
    seen_message_ids = set()
    for index, item in enumerate(source_messages):
        if not isinstance(item, dict) or item.get("role") not in {"user", "assistant", "system"} or not isinstance(item.get("content"), str):
            raise HTTPException(status_code=400, detail=f"Invalid message at archive index {index}")
        old_id = item.get("id")
        if old_id is not None:
            old_key = str(old_id)
            if old_key in seen_message_ids:
                raise HTTPException(status_code=400, detail=f"Duplicate archived message id: {old_key}")
            seen_message_ids.add(old_key)
        message_records.append(item)

    old_conversation_id = str(source_conversation.get("id") or "")
    old_session_id = str((source_session or {}).get("id") or "")
    new_conversation_id = uuid.uuid4().hex
    new_session_id = uuid.uuid4().hex if source_session else ""
    import_id = uuid.uuid4().hex
    stamp = now_iso()
    mappings: dict[str, dict[str, str]] = {
        "conversations": {old_conversation_id: new_conversation_id} if old_conversation_id else {},
        "sessions": {old_session_id: new_session_id} if old_session_id else {},
        "messages": {},
        "events": {},
        "turns": {},
        "proposals": {},
        "operations": {},
        "workspace_notes": {},
    }

    # New primary keys make imports non-destructive and safe beside a live campaign.
    for item in message_records:
        if item.get("id") is not None:
            mappings["messages"][str(item["id"])] = ""
    for item in rows_by_table["gm_turns"]:
        old_id = str(item.get("id") or "")
        if old_id:
            mappings["turns"][old_id] = uuid.uuid4().hex
    for item in rows_by_table["gm_proposals"]:
        old_id = str(item.get("id") or "")
        if old_id:
            mappings["proposals"][old_id] = uuid.uuid4().hex
    for item in rows_by_table["gm_operation_receipts"]:
        old_id = str(item.get("operation_id") or "")
        if old_id:
            mappings["operations"][old_id] = f"archive:{import_id}:{uuid.uuid4().hex}"
    for item in rows_by_table["gm_workspace_notes"]:
        old_id = str(item.get("id") or "")
        if old_id:
            mappings["workspace_notes"][old_id] = uuid.uuid4().hex

    try:
        with db_connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "INSERT INTO conversations(id,title,created_at,updated_at) VALUES(?,?,?,?)",
                (new_conversation_id, f"{title}（导入）", str(source_conversation.get("created_at") or stamp), stamp))
            for item in message_records:
                cur = conn.execute(
                    "INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
                    (new_conversation_id, item["role"], item["content"], str(item.get("created_at") or stamp)))
                if item.get("id") is not None:
                    mappings["messages"][str(item["id"])] = str(cur.lastrowid)

            if source_session:
                binding_json = _archive_json_field(source_session, "binding_json", "{}")
                state_json = _archive_json_field(source_session, "state_json", "{}")
                if not isinstance(binding_json, str) or not isinstance(state_json, str):
                    raise HTTPException(status_code=400, detail="GM session JSON columns must be strings")
                summary_through = source_session.get("summary_through_message_id")
                remapped_summary = mappings["messages"].get(str(summary_through)) if summary_through is not None else None
                conn.execute(
                    """INSERT INTO gm_sessions
                    (id,conversation_id,mode,binding_json,scene_anchor,state_json,state_revision,workspace_revision,summary_text,
                     summary_through_message_id,created_at,updated_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (new_session_id, new_conversation_id, str(source_session.get("mode") or "sandbox"),
                     binding_json, str(source_session.get("scene_anchor") or ""), state_json,
                     int(source_session.get("state_revision") or 0), int(source_session.get("workspace_revision") or 0),
                     str(source_session.get("summary_text") or ""),
                     int(remapped_summary) if remapped_summary else None,
                     str(source_session.get("created_at") or stamp), stamp))

                turn_key_map = {}
                for item in rows_by_table["gm_turns"]:
                    old_through = None
                    try:
                        request_json = json.loads(item.get("request_json") or "{}")
                    except (TypeError, json.JSONDecodeError):
                        request_json = {}
                    old_through = request_json.get("through_message_id")
                    new_through = mappings["messages"].get(str(old_through)) if old_through is not None else None
                    if new_through is not None:
                        request_json["through_message_id"] = int(new_through)
                    request_json["conversation_id"] = new_conversation_id
                    request_json["session_id"] = new_session_id
                    old_key = str(item.get("client_turn_key") or "")
                    new_key = str(new_through) if new_through is not None else f"archive:{import_id}:{old_key}"
                    turn_key_map[old_key] = new_key
                    response_json = item.get("response_json")
                    if response_json:
                        try:
                            response_value = json.loads(response_json)
                            response_value = _archive_remap_value(response_value, mappings)
                            if isinstance(response_value, dict):
                                trace = response_value.get("trpg_runtime")
                                if isinstance(trace, dict):
                                    trace["turn_id"] = mappings["turns"].get(str(item.get("id")), mappings["turns"].get(str(trace.get("turn_id")), trace.get("turn_id")))
                            response_json = json.dumps(response_value, ensure_ascii=False, separators=(",", ":"))
                        except (TypeError, json.JSONDecodeError):
                            pass
                    old_status = str(item.get("status") or "failed_retryable")
                    status = "failed_retryable" if old_status == "processing" else old_status
                    error_text = item.get("error_text")
                    if old_status == "processing":
                        error_text = "归档导入时该回合仍处于 processing；原进程不会随归档恢复，可使用原玩家消息 key 安全重试。"
                    conn.execute(
                        """INSERT INTO gm_turns
                        (id,conversation_id,session_id,client_turn_key,status,request_json,response_json,error_text,created_at,updated_at)
                        VALUES(?,?,?,?,?,?,?,?,?,?)""",
                        (mappings["turns"].get(str(item.get("id")), uuid.uuid4().hex),
                         new_conversation_id,new_session_id,new_key,
                         status,json.dumps(request_json,ensure_ascii=False,separators=(",",":")),
                         response_json,error_text,str(item.get("created_at") or stamp),stamp))

                event_base_id = int(conn.execute("SELECT COALESCE(MAX(id),0) FROM gm_events").fetchone()[0])
                for event_index, item in enumerate(rows_by_table["gm_events"]):
                    if item.get("id") is not None:
                        mappings["events"][str(item["id"])] = str(event_base_id + event_index + 1)
                for event_index, item in enumerate(rows_by_table["gm_events"]):
                    new_event_id = event_base_id + event_index + 1
                    try:
                        payload = json.loads(item.get("payload_json") or "{}")
                    except (TypeError, json.JSONDecodeError):
                        payload = {"archive_unparsed_payload": str(item.get("payload_json") or "")}
                    payload = _archive_remap_value(payload, mappings)
                    old_key = item.get("idempotency_key")
                    new_key = f"archive:{import_id}:{old_key}" if old_key else None
                    conn.execute(
                        """INSERT INTO gm_events
                        (id,session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at)
                        VALUES(?,?,?,?,?,?,?,?,?)""",
                        (new_event_id,new_session_id,str(item.get("event_type") or "archived_event"),
                         str(item.get("actor") or "archive_import"),str(item.get("provenance") or "imported_archive"),
                         json.dumps(payload,ensure_ascii=False),int(item.get("state_revision") or 0),
                         new_key,str(item.get("created_at") or stamp)))

                for item in rows_by_table["gm_summaries"]:
                    old_through = item.get("through_message_id")
                    new_through = mappings["messages"].get(str(old_through)) if old_through is not None else None
                    old_event_max = item.get("source_event_max_id")
                    new_event_max = mappings["events"].get(str(old_event_max)) if old_event_max is not None else None
                    conn.execute(
                        """INSERT INTO gm_summaries
                        (session_id,through_message_id,summary_text,summary_kind,source_event_max_id,created_at)
                        VALUES(?,?,?,?,?,?)""",
                        (new_session_id,int(new_through) if new_through else int(mappings["messages"].get(str(old_through),0) or 0),
                         str(item.get("summary_text") or ""),str(item.get("summary_kind") or "deterministic_pending"),
                         int(new_event_max) if new_event_max else None,str(item.get("created_at") or stamp)))

                for item in rows_by_table["gm_proposals"]:
                    proposal_id = mappings["proposals"].get(str(item.get("id")), uuid.uuid4().hex)
                    proposal_value = _archive_json_field(item, "proposal_json", "{}")
                    if not isinstance(proposal_value, str):
                        proposal_value = json.dumps(proposal_value, ensure_ascii=False)
                    request_key = item.get("request_key")
                    conn.execute(
                        """INSERT INTO gm_proposals
                        (id,session_id,proposal_json,reason,status,base_revision,request_key,created_at,resolved_at)
                        VALUES(?,?,?,?,?,?,?,?,?)""",
                        (proposal_id,new_session_id,proposal_value,str(item.get("reason") or ""),
                         str(item.get("status") or "pending"),int(item.get("base_revision") or 0),
                         f"archive:{import_id}:{request_key}" if request_key else None,
                         str(item.get("created_at") or stamp),item.get("resolved_at")))

                for item in rows_by_table["gm_system_states"]:
                    state_value = _archive_json_field(item, "state_json", "{}")
                    snapshot_value = item.get("runtime_snapshot_json")
                    if not isinstance(state_value, str):
                        state_value = json.dumps(state_value, ensure_ascii=False)
                    if snapshot_value is not None and not isinstance(snapshot_value, str):
                        snapshot_value = json.dumps(snapshot_value, ensure_ascii=False)
                    runtime_session_id = str(item.get("runtime_session_id") or "")
                    if old_session_id and old_session_id in runtime_session_id:
                        runtime_session_id = runtime_session_id.replace(old_session_id, new_session_id)
                    conn.execute(
                        """INSERT INTO gm_system_states
                        (session_id,system_id,ruleset_version,runtime_session_id,state_json,runtime_snapshot_json,
                         runtime_source_revision,state_revision,created_at,updated_at)
                        VALUES(?,?,?,?,?,?,?,?,?,?)""",
                        (new_session_id,str(item.get("system_id") or ""),str(item.get("ruleset_version") or ""),
                         runtime_session_id,state_value,snapshot_value,str(item.get("runtime_source_revision") or ""),
                         int(item.get("state_revision") or 0),str(item.get("created_at") or stamp),stamp))

                for item in rows_by_table["gm_workspace_notes"]:
                    note_type = str(item.get("note_type") or "")
                    if note_type not in {"npc", "world", "notebook", "resource"}:
                        raise HTTPException(status_code=400, detail="Archive workspace note has an invalid note_type")
                    try:
                        note_data = json.loads(item.get("note_json") or "{}")
                    except (TypeError, json.JSONDecodeError):
                        raise HTTPException(status_code=400, detail="Archive workspace note_json must be valid JSON")
                    if not isinstance(note_data, dict):
                        raise HTTPException(status_code=400, detail="Archive workspace note_json must contain an object")
                    old_note_id = str(item.get("id") or "")
                    new_note_id = mappings["workspace_notes"].get(old_note_id, uuid.uuid4().hex)
                    conn.execute(
                        "INSERT INTO gm_workspace_notes(id,session_id,note_type,note_json,created_at,updated_at) "
                        "VALUES(?,?,?,?,?,?)",
                        (new_note_id,new_session_id,note_type,
                         json.dumps(note_data,ensure_ascii=False),
                         str(item.get("created_at") or stamp),str(item.get("updated_at") or stamp)))

                for item in rows_by_table["gm_operation_receipts"]:
                    result_json = item.get("result_json")
                    if result_json:
                        try:
                            result_json = json.dumps(_archive_remap_value(json.loads(result_json), mappings), ensure_ascii=False)
                        except (TypeError, json.JSONDecodeError):
                            pass
                    old_turn_id = str(item.get("turn_id") or "")
                    receipt_status = str(item.get("status") or "indeterminate")
                    if receipt_status == "executing":
                        receipt_status = "indeterminate"
                        result_json = json.dumps({
                            "archive_restore_warning": "Operation was executing in the source process; its outcome cannot be resumed or safely replayed.",
                            "manual_reconciliation_required": True,
                        }, ensure_ascii=False)
                    conn.execute(
                        """INSERT INTO gm_operation_receipts
                        (operation_id,session_id,turn_id,operation_type,request_hash,status,result_json,created_at)
                        VALUES(?,?,?,?,?,?,?,?)""",
                        (mappings["operations"].get(str(item.get("operation_id")), f"archive:{import_id}:{uuid.uuid4().hex}"),
                         new_session_id,mappings["turns"].get(old_turn_id) if old_turn_id else None,
                         str(item.get("operation_type") or ""),str(item.get("request_hash") or "archived"),
                         receipt_status,result_json,str(item.get("created_at") or stamp)))

                for item in rows_by_table["gm_deliveries"]:
                    old_turn_id = str(item.get("turn_id") or "")
                    new_turn_id = mappings["turns"].get(old_turn_id)
                    if not new_turn_id:
                        continue
                    conn.execute(
                        """INSERT INTO gm_deliveries(turn_id,response_text,acknowledged,created_at)
                        VALUES(?,?,?,?)""",
                        (new_turn_id,str(item.get("response_text") or ""),1 if item.get("acknowledged") else 0,
                         str(item.get("created_at") or stamp)))

        return {"imported": True, "conversation_id": new_conversation_id,
                "title": f"{title}（导入）", "message_count": len(message_records),
                "gm_session_restored": bool(source_session),
                "notice": "归档已作为新会话导入；原对话与现有 Campaign 未被覆盖。活动中的 processing 回合已标为 failed_retryable，须显式安全重试。"}
    except HTTPException:
        raise
    except (sqlite3.IntegrityError, ValueError, TypeError, KeyError) as exc:
        raise HTTPException(status_code=400, detail=f"Conversation archive could not be restored safely: {str(exc)[:500]}") from exc



@app.patch("/api/conversations/{conversation_id}")
async def rename_conversation(conversation_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    title = str(body.get("title") or "").strip()[:100]
    if not title:
        raise HTTPException(status_code=400, detail="title is required")
    with db_connect() as conn:
        cur = conn.execute("UPDATE conversations SET title=?,title_is_custom=1,updated_at=? WHERE id=?", (title, now_iso(), conversation_id))
        if not cur.rowcount:
            raise HTTPException(status_code=404, detail="Conversation not found")
    return {"id": conversation_id, "title": title}


@app.patch("/api/conversations/{conversation_id}/archived")
async def archive_conversation(conversation_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    archived = body.get("archived") if isinstance(body, dict) else None
    if type(archived) is not bool:
        raise HTTPException(400, "请选择归档或取消归档。")
    with db_connect() as conn:
        cursor = conn.execute("UPDATE conversations SET archived_at=CASE WHEN ? THEN COALESCE(archived_at, ?) END "
                              "WHERE id=?", (archived, now_iso(), conversation_id))
        if not cursor.rowcount:
            raise HTTPException(404, "Conversation not found")
    return {"id": conversation_id, "archived": archived}


@app.delete("/api/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    with db_connect() as conn:
        cur = conn.execute("DELETE FROM conversations WHERE id=?", (conversation_id,))
        if not cur.rowcount:
            raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True}


@app.post("/api/conversations/{conversation_id}/messages")
async def append_message(conversation_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    role, content = body.get("role"), body.get("content")
    if role not in ("user", "assistant", "system") or not isinstance(content, str):
        raise HTTPException(status_code=400, detail="role/content invalid")
    stamp = now_iso()
    with db_connect() as conn:
        if role == "user":
            conn.execute("BEGIN IMMEDIATE")
            session = conn.execute("SELECT id FROM gm_sessions WHERE conversation_id=? AND mode='campaign'",
                                   (conversation_id,)).fetchone()
            if session and campaign_checks.awaiting_settlement(conn, session["id"], _latest_gm_decision(conn, session["id"])):
                raise HTTPException(409, "当前骰面已经保存，请先确认检定结算。")
        conv = conn.execute("SELECT id,title FROM conversations WHERE id=?", (conversation_id,)).fetchone()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        cur = conn.execute("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
                           (conversation_id, role, content, stamp))
        message_id = int(cur.lastrowid)
        if conv["title"] == "新对话" and role == "user":
            title = content.replace("\n", " ").strip()[:32] or "新对话"
            conn.execute("UPDATE conversations SET title=?, updated_at=? WHERE id=?", (title, stamp, conversation_id))
        else:
            conn.execute("UPDATE conversations SET updated_at=? WHERE id=?", (stamp, conversation_id))
    return {"saved": True, "message_id": message_id}


def _campaign_titles(conn: sqlite3.Connection) -> dict[str, str]:
    return {row["campaign_id"]: row["title"] for row in conn.execute("SELECT campaign_id, title FROM campaign_titles")}


def _workbench_rule_roots():
    _resolve_workbench_path()
    return tuple(dict.fromkeys((GM_WORKBENCH_PATH, APP_ROOT / "knowledge" / "Trpg-gm-workbench")))


def _workbench_cast(campaign_id):
    root = (_campaign_root() / campaign_id).resolve()
    try:
        manifest = json.loads(_safe_campaign_source(root, "PREFLIGHT_RUNTIME_MANIFEST.json").read_bytes())
        if not isinstance(manifest, dict) or manifest.get("campaign_id") != campaign_id:
            return {}
        return {key: entry for key, entry in _live_campaign_entries(manifest).items() if entry["kind"] == "npc"}
    except (OSError, ValueError):
        return {}


def _workbench_registered_sheets(conn, campaign):
    campaign_id = campaign["id"]
    binding = {"campaign_id": campaign_id, "system_id": campaign["system_id"]}
    session = {"mode": "campaign", "binding_json": json.dumps(binding)}
    saved = conn.execute(
        "SELECT s.* FROM gm_sessions s JOIN conversations c ON c.id=s.conversation_id "
        "WHERE s.mode='campaign' AND json_extract(s.binding_json,'$.campaign_id')=? "
        "ORDER BY c.archived_at IS NOT NULL,c.updated_at DESC LIMIT 1", (campaign_id,),
    ).fetchone()
    if saved:
        session = dict(saved)
    data = _character_sheet_data(session, get_session_state if saved else lambda _: {}, conn)
    return [sheet for sheet in data["sheets"] if sheet["role"] == "pc" or sheet.get("is_l3")]


app.include_router(workbench_library.create_router(
    check_local_auth, lambda: db_connect(), _workbench_rule_roots, lambda: _discover_campaigns(),
    _workbench_cast, lambda: GM_L3_NPC_ENABLED and l3_npc.configured_provider() is not None,
    extract_response_text, AUTHORING_WORKFLOWS, now_iso, _workbench_registered_sheets, _campaign_root,
    _safe_campaign_source,
))


@app.get("/api/gm/campaigns")
async def gm_campaigns(authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    local_ok = _campaign_root().is_dir()
    with db_connect() as conn:
        archived_ids = {row["campaign_id"] for row in conn.execute("SELECT campaign_id FROM campaign_archives")}
        titles = _campaign_titles(conn)
    available = [campaign for campaign in _discover_campaigns() if campaign["id"] not in archived_ids]
    for campaign in available:
        campaign["title"] = titles.get(campaign["id"], campaign["title"])
    warning = None if local_ok else f"本地 Campaign 目录不存在：{_campaign_root()}；正式战役列表暂不可用。"
    return {"campaigns": [campaign for campaign in available if campaign["kind"] == "campaign"],
            "test_campaigns": [campaign for campaign in available if campaign["kind"] == "test"],
            "source": "local", "warning": warning}


@app.get("/api/gm/campaign-management")
async def gm_campaign_management(authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    with db_connect() as conn:
        ended = {row["campaign_id"]: row["ended_at"] for row in
                 conn.execute("SELECT campaign_id, ended_at FROM campaign_archives")}
        titles = _campaign_titles(conn)
    active, archived = [], []
    for campaign in _discover_campaigns():
        item = {key: campaign[key] for key in ("id", "title", "system_name", "kind")}
        item["title"] = titles.get(campaign["id"], campaign["title"])
        ended_at = ended.pop(campaign["id"], None)
        if ended_at:
            archived.append({**item, "ended_at": ended_at})
        else:
            active.append(item)
    archived.extend({"id": campaign_id, "title": titles.get(campaign_id, campaign_id), "ended_at": ended_at}
                    for campaign_id, ended_at in ended.items())
    archived.sort(key=lambda campaign: campaign["ended_at"], reverse=True)
    return {"active": active, "archived": archived}


@app.patch("/api/gm/campaigns/{campaign_id}/title")
async def rename_campaign(campaign_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    try:
        body = await request.json()
    except ValueError:
        body = None
    title = body.get("title") if isinstance(body, dict) else None
    title = title.strip() if isinstance(title, str) else ""
    if not title or len(title) > 160:
        raise HTTPException(status_code=400, detail="战役名称须为 1 至 160 个字符。")

    discovered = any(campaign["id"] == campaign_id for campaign in _discover_campaigns())
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not discovered and not conn.execute(
            "SELECT 1 FROM campaign_archives WHERE campaign_id=?", (campaign_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail="找不到此战役。")
        conn.execute("INSERT INTO campaign_titles (campaign_id, title) VALUES (?, ?) "
                     "ON CONFLICT(campaign_id) DO UPDATE SET title=excluded.title", (campaign_id, title))
        conn.execute(
            "UPDATE gm_sessions SET binding_json=json_set(binding_json,'$.campaign_title',?) "
            "WHERE mode='campaign' AND json_extract(binding_json,'$.campaign_id')=?", (title, campaign_id)
        )
    return {"title": title}


@app.patch("/api/gm/campaigns/{campaign_id}/archive")
async def set_campaign_archive(campaign_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    try:
        body = await request.json()
    except ValueError:
        body = None
    if not isinstance(body, dict) or type(body.get("ended")) is not bool:
        raise HTTPException(status_code=400, detail="请指定有效的战役结束状态。")
    ended = body["ended"]
    if ended and not any(campaign["id"] == campaign_id for campaign in _discover_campaigns()):
        raise HTTPException(status_code=404, detail="找不到此战役。")
    with db_connect() as conn:
        if ended:
            conn.execute("INSERT INTO campaign_archives (campaign_id, ended_at) VALUES (?, ?) "
                         "ON CONFLICT(campaign_id) DO NOTHING", (campaign_id, now_iso()))
        else:
            conn.execute("DELETE FROM campaign_archives WHERE campaign_id=?", (campaign_id,))
    return {"ended": ended}


@app.get("/api/gm/campaigns/{campaign_id}/archive")
async def gm_campaign_archive(campaign_id: str, path: str | None = None,
                              authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    with db_connect() as conn:
        if not conn.execute("SELECT 1 FROM campaign_archives WHERE campaign_id=?", (campaign_id,)).fetchone():
            raise HTTPException(status_code=404, detail="档案库中没有此战役。")
        conversations = [dict(row) for row in conn.execute(
            "SELECT c.id, c.title FROM conversations c JOIN gm_sessions s ON s.conversation_id=c.id "
            "WHERE s.mode='campaign' AND json_extract(s.binding_json,'$.campaign_id')=? ORDER BY c.updated_at DESC",
            (campaign_id,))] if path is None else []

    root = _campaign_root().resolve()
    folder = root / campaign_id
    if (folder.parent != root or folder.name.startswith(".") or "\\" in campaign_id
            or not folder.resolve().is_relative_to(root)):
        raise HTTPException(status_code=404, detail="找不到战役资料目录。")
    if path is None:
        return {"files": [file.relative_to(folder).as_posix() for file in _campaign_documents(folder)],
                "conversations": conversations}

    if any(part.startswith(".") or part == "__pycache__" for part in path.replace("\\", "/").split("/")):
        raise HTTPException(status_code=404, detail="找不到此档案文件。")
    try:
        source = _safe_campaign_source(folder, path)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="找不到此档案文件。") from exc
    if source.suffix.lower() not in CAMPAIGN_DOC_SUFFIXES:
        raise HTTPException(status_code=404, detail="找不到此档案文件。")
    try:
        with source.open(encoding="utf-8") as stream:
            content = stream.read(200_001)
    except (OSError, UnicodeError) as exc:
        raise HTTPException(status_code=503, detail="此档案文件无法读取。") from exc
    return {"content": content[:200_000], "truncated": len(content) > 200_000}


def _campaign_binding_material(campaign_id: str) -> tuple[dict, list]:
    campaign = next((x for x in _discover_campaigns() if x["id"] == campaign_id), None)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found in local Workbench")
    _, sources = _load_campaign_bundle(campaign_id)
    return campaign, sources


def _apply_campaign_binding(conn, row, campaign, sources, *, purpose=None):
    campaign_id = campaign["id"]
    session_id = row["id"]
    campaign = {**campaign}
    custom_title = conn.execute("SELECT title FROM campaign_titles WHERE campaign_id=?", (campaign_id,)).fetchone()
    if custom_title:
        campaign["title"] = custom_title["title"]
    if conn.execute("SELECT 1 FROM campaign_archives WHERE campaign_id=?", (campaign_id,)).fetchone():
        raise HTTPException(status_code=409, detail="此战役已结束。请先在战役档案库恢复战役。")
    session_number = _next_campaign_session_number(conn, campaign_id)
    binding = {"campaign_id": campaign_id, "campaign_title": campaign["title"],
               "source": "local", "status": "preparation", "sources": sources, "session_number": session_number}
    if purpose:
        binding["conversation_purpose"] = purpose
    if campaign.get("system_id"):
        binding["system_id"] = campaign["system_id"]
    if campaign.get("system_name"):
        binding["system_name"] = campaign["system_name"]
    module, protagonist = workspace_views.campaign_title_parts(_campaign_root() / campaign_id, campaign["title"])
    title = workspace_views.format_campaign_title(module, protagonist, session_number)
    stamp = now_iso()
    conn.execute("UPDATE conversations SET title=?,updated_at=? WHERE id=?", (title, stamp, row["conversation_id"]))
    state = get_session_state(dict(row))
    cleared_scene = state.pop(scene_continuity.SCENE_KEY, None) is not None
    cleared_locations = state.pop(scene_continuity.STATE_KEY, None) is not None
    revision = int(row["state_revision"]) + int(cleared_scene or cleared_locations)
    conn.execute("UPDATE gm_sessions SET mode='campaign',binding_json=?,state_json=?,state_revision=?,updated_at=? WHERE id=?",
                 (json.dumps(binding, ensure_ascii=False), json.dumps(state, ensure_ascii=False),
                  revision, stamp, session_id))
    history_after_message_id = conn.execute("SELECT MAX(id) FROM messages WHERE conversation_id=?",
                                            (row["conversation_id"],)).fetchone()[0] or 0
    conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) "
                 "VALUES(?,?,?,?,?,?,?)", (session_id, "campaign_bound", "player", "local_campaign_files",
                 json.dumps({"campaign_id": campaign_id, "campaign_title": campaign["title"],
                             "history_after_message_id": history_after_message_id,
                             "source_count": sum(1 for x in sources if x.get("loaded"))}, ensure_ascii=False),
                  revision, stamp))
    return title, campaign


@app.post("/api/gm/sessions/{session_id}/campaign-bind")
async def bind_gm_campaign(session_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    campaign_id = str(body.get("campaign_id") or "").strip()
    campaign, sources = _campaign_binding_material(campaign_id)
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="GM session not found")
        current = json.loads(row["binding_json"] or "{}")
        if current.get("campaign_id"):
            if current["campaign_id"] != campaign_id:
                raise HTTPException(status_code=409, detail="当前会话已绑定战役。更换战役可能混用历史和状态，请在新会话中绑定。")
            custom_title = conn.execute("SELECT title FROM campaign_titles WHERE campaign_id=?", (campaign_id,)).fetchone()
            if custom_title:
                campaign["title"] = custom_title["title"]
            return {"bound": True, "campaign": campaign, "status": current.get("status", "preparation"),
                    "sources": current.get("sources", []), "title": conn.execute(
                        "SELECT title FROM conversations WHERE id=?", (row["conversation_id"],)).fetchone()["title"]}
        if (current.get("conversation_purpose") or current.get("authoring_workflow")
                or row["mode"] != "sandbox" or current.get("test_mode")
                or conn.execute("SELECT 1 FROM messages WHERE conversation_id=? LIMIT 1",
                                (row["conversation_id"],)).fetchone()):
            raise HTTPException(409, "当前对话的用途已固定。请选择「新建对话」。")
        title, campaign = _apply_campaign_binding(conn, row, campaign, sources)
    return {"bound": True, "campaign": campaign, "status": "preparation", "sources": sources, "title": title,
            "notice": "战役资料已绑定。备团完成后，发送「初始化会话」或 Preflight 核对本场资料与状态。收到就绪结果后，说「开始」进入场景。"}


@app.get("/api/gm/status")
async def gm_status(authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    path_resolution = _resolve_workbench_path()
    local_available = GM_WORKBENCH_PATH.is_dir()
    campaign_directory = _campaign_root()
    campaign_directory_available = campaign_directory.is_dir()
    warning = None
    source_checks = []
    for label, relative in GM_FILES.items():
        try:
            local_path = GM_WORKBENCH_PATH / relative
            if local_path.is_file():
                with local_path.open("rb") as source_file:
                    source_file.read(1)
                source_mode = "local"
            elif GM_ALLOW_GITHUB_FALLBACK:
                _, source_mode = _read_source_text(relative)
            else:
                raise OSError(f"本地知识库文件不存在：{local_path}")
            source_checks.append({"name": label, "path": relative, "available": True, "source": source_mode})
        except Exception as exc:
            source_checks.append({"name": label, "path": relative, "available": False, "source": None, "error": str(exc)})
    missing = [item["path"] for item in source_checks if not item["available"]]
    files = [{"name": item["name"], "path": item["path"], "chars": 0, "source": item.get("source"),
              "loaded": False, "truncated": False, "sections": [],
              "reason": "状态检查只确认来源可用；正文由本轮任务路由按需装入。"}
             for item in source_checks if item.get("available")]
    ready = not missing
    if ready:
        remote_used = any(x.get("source") == "github_fallback" for x in files)
        if remote_used:
            warning = "部分或全部 GM 权威文件无法从本地读取，已回退到 GitHub 在线仓库。建议修复本地资料；在线读取会产生网络请求。"
        elif not local_available:
            warning = f"本地 Workbench 未找到：{GM_WORKBENCH_PATH}。已使用 GitHub 在线回退。"
    else:
        warning = "部分 GM 权威文件缺失或不可读取；请运行 setup-workbench.bat 修复本地 Workbench。"
    return {
        "mode": "sandbox", "workbench_path": str(GM_WORKBENCH_PATH.resolve()),
        "configured_workbench_path": str(GM_WORKBENCH_CONFIGURED_PATH),
        "path_resolution": path_resolution,
        "workbench_available": local_available,
        "campaign_directory": str(campaign_directory),
        "campaign_directory_available": campaign_directory_available,
        "remote_fallback_used": bool(files and any(x.get("source") == "github_fallback" for x in files)),
        "ready": ready, "sources": files, "source_checks": source_checks, "missing": missing,
        "campaign_bound": None, "campaign_binding_scope": "per_session", "knowledge_search": True,
        "runtime": {"sessions": True, "event_ledger": True, "context_inspector": True,
                    "readonly_tool_loop": True, "deterministic_history_fold": True,
                    "campaign_writeback": False},
        "warning": warning,
        "notice": "本地知识库为唯一默认来源；启动和读取不会下载、复制或修改知识库。GitHub 回退只有显式启用后才可用。",
    }

@app.post("/api/gm/reload")
async def gm_reload(authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    GM_SOURCE_CACHE.clear()
    DAGGERHEART_CONTEXT_CACHE.clear()
    _, sources = _read_gm_sources(selected_labels={"GM Runtime Context"},
                                  route_reason="手动重新读取运行入口")
    return {"reloaded": True, "sources": sources, "mode": "sandbox",
            "notice": "运行入口已刷新；人物和叙事 Skill 会在对应任务首次出现时按需读取。"}


@app.post("/api/gm/sessions")
async def create_gm_session(request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    conversation_id = str(body.get("conversation_id") or "").strip()
    if not conversation_id:
        raise HTTPException(status_code=400, detail="conversation_id is required")
    session = ensure_gm_session(conversation_id)
    return {"session": session}



@app.get("/api/gm/workspace/{conversation_id}")
async def read_trpg_workspace(conversation_id: str,
                              authorization: str | None = Header(default=None)):
    """Return a player-safe projection for the independent TRPG workspace UI."""
    check_local_auth(authorization)
    session = ensure_gm_session(conversation_id)
    with db_connect() as conn:
        conversation = conn.execute(
            "SELECT id,title FROM conversations WHERE id=?", (conversation_id,)
        ).fetchone()
        row = conn.execute("SELECT * FROM gm_sessions WHERE id=?", (session["id"],)).fetchone()
        system_row = conn.execute(
            "SELECT system_id,ruleset_version,state_json,state_revision,runtime_source_revision "
            "FROM gm_system_states WHERE session_id=?", (session["id"],)
        ).fetchone()
        events = conn.execute(
            "SELECT id,event_type,actor,provenance,payload_json,state_revision,created_at "
            "FROM gm_events WHERE session_id=? ORDER BY id DESC LIMIT 120", (session["id"],)
        ).fetchall()
        workspace_note_rows = conn.execute(
            "SELECT id,note_type,note_json,created_at,updated_at FROM gm_workspace_notes "
            "WHERE session_id=? ORDER BY created_at,id LIMIT 400", (session["id"],)
        ).fetchall()
        campaign_id = json.loads(row["binding_json"]).get("campaign_id") if row and row["mode"] == "campaign" else None
        defaults = limited_resources.templates(campaign_id, _campaign_root()) if campaign_id else {}
        counters = limited_resources.read(conn, session["id"], defaults)
        recap = _workspace_recap(conn, conversation_id, session["id"])
        journal = campaign_journal.read(
            conn, session["id"], json.loads(row["binding_json"]).get("campaign_id")
        ) if row and row["mode"] == "campaign" else []
    if not conversation or not row:
        raise HTTPException(status_code=404, detail="Conversation or GM session not found")

    binding = json.loads(row["binding_json"] or "{}")
    binding = {key: value for key, value in binding.items()
               if key in {"campaign_id", "campaign_title", "status", "system_id",
                          "ruleset_version", "scope", "expansions", "source"}}
    state = get_session_state(dict(row))
    public_view = state.get("player_visible") if isinstance(state.get("player_visible"), dict) else {}
    resource_state = state.get("quick_resource_state")
    if not isinstance(resource_state, dict):
        resource_state = {}
    campaign_characters = resource_state.get("characters")
    if not isinstance(campaign_characters, dict):
        campaign_characters = {}

    system_state = {}
    system_revision = None
    system_id = None
    ruleset_version = None
    runtime_source_revision = None
    if system_row:
        system_id = system_row["system_id"]
        ruleset_version = system_row["ruleset_version"]
        system_revision = int(system_row["state_revision"])
        runtime_source_revision = system_row["runtime_source_revision"]
        try:
            decoded = json.loads(system_row["state_json"] or "{}")
            if isinstance(decoded, dict):
                system_state = decoded
        except json.JSONDecodeError:
            system_state = {}

    system_characters = system_state.get("characters")
    if not isinstance(system_characters, dict):
        system_characters = {}
    damage_targets = system_state.get("damage_targets")
    if not isinstance(damage_targets, dict):
        damage_targets = {}

    names: dict[str, str] = {}
    character_rows = []
    resource_system_id = system_id or binding.get("system_id")
    character_ids = list(dict.fromkeys([*campaign_characters.keys(), *system_characters.keys()]))
    for character_id in character_ids:
        profile = campaign_characters.get(character_id)
        if not isinstance(profile, dict):
            profile = {}
        system_profile = system_characters.get(character_id)
        if not isinstance(system_profile, dict):
            system_profile = {}
        merged = {**profile, **system_profile}
        damage = damage_targets.get(character_id)
        if not isinstance(damage, dict):
            damage = {}
        for field in ("hp_marked", "hp_max", "armor_slots", "armor_slots_marked",
                      "major_threshold", "severe_threshold", "evasion"):
            if field not in merged and field in damage:
                merged[field] = damage[field]
        character_rows.append({
            "id": str(character_id),
            "name": str(merged.get("display_name") or merged.get("name") or names.get(character_id, character_id)),
            "role": str(merged.get("role") or "companion"),
            "source": "campaign_runtime" if character_id in campaign_characters else "system_runtime",
            "hp_marked": merged.get("hp_marked"),
            "hp_max": merged.get("hp_max"),
            "hope": merged.get("hope"),
            "hope_max": merged.get("hope_max"),
            "stress": merged.get("stress"),
            "stress_max": merged.get("stress_max"),
            "armor_slots": merged.get("armor_slots"),
            "armor_slots_marked": merged.get("armor_slots_marked"),
            "major_threshold": merged.get("major_threshold"),
            "severe_threshold": merged.get("severe_threshold"),
            "evasion": merged.get("evasion"),
            "death_status": merged.get("death_status"),
            "vulnerable": merged.get("vulnerable"),
            "resources": workspace_views.character_resources(resource_system_id, merged),
        })

    # Only the explicit player_visible projection can populate NPC and world panels.
    # Campaign GM_ONLY files and host/runtime event payloads are never read here.
    raw_npcs = public_view.get("npcs", [])
    if isinstance(raw_npcs, dict):
        raw_npcs = [{"id": key, **(value if isinstance(value, dict) else {"description": value})}
                    for key, value in raw_npcs.items()]
    if not isinstance(raw_npcs, list):
        raw_npcs = []
    npcs = []
    npc_fields = ("id", "name", "title", "role", "status", "location", "faction", "description",
                  "relationship", "last_seen", "notes", "portrait")
    for index, item in enumerate(raw_npcs):
        if not isinstance(item, dict):
            continue
        npc = {key: item[key] for key in npc_fields if key in item and
               isinstance(item[key], (str, int, float, bool, type(None)))}
        npc.setdefault("id", f"npc-{index + 1}")
        npc.setdefault("name", "未命名人物")
        npcs.append(npc)

    world = public_view.get("world")
    if not isinstance(world, dict):
        world = public_view.get("world_state")
    if not isinstance(world, dict):
        world = {}
    world_fields = ("location", "scene", "time", "date", "weather", "region",
                    "known_facts", "conditions", "clocks", "objectives", "quests",
                    "locations", "factions", "threats", "public_notes")
    safe_world = {key: world[key] for key in world_fields if key in world}
    milestones = []
    seen_milestones = set()
    raw_milestones = world.get("milestones")
    if isinstance(raw_milestones, list):
        for item in raw_milestones:
            if not isinstance(item, dict) or item.get("kind") not in ("major_event", "player_impact", "completed_task"):
                continue
            title = item.get("title")
            if not isinstance(title, str) or not title.strip():
                continue
            title = title.strip()[:160]
            summary = item.get("summary")
            key = (item["kind"], title)
            if key in seen_milestones:
                continue
            seen_milestones.add(key)
            milestones.append({
                "kind": item["kind"], "title": title,
                "summary": summary.strip()[:800] if isinstance(summary, str) else "",
            })

    raw_map = world.get("map") if isinstance(world.get("map"), dict) else public_view.get("map")
    safe_map = workspace_views.public_map_view(raw_map)
    prepared = workspace_views.prepared_public_maps(_campaign_root(), binding) if row["mode"] == "campaign" else {}

    quests = public_view.get("quests", [])
    if not isinstance(quests, (list, dict)):
        quests = []

    gm_resources = {}
    for values in (resource_state.get("gm"), system_state.get("gm"), public_view.get("gm_resources")):
        if isinstance(values, dict):
            gm_resources.update({
                key: value for key, value in values.items()
                if key in {"fear", "hope", "chaos"} and type(value) in (int, float)
            })
    if resource_system_id == "triangle_agency" and "chaos" not in gm_resources:
        mission = resource_state.get("mission")
        if isinstance(mission, dict) and type(mission.get("chaos")) is int:
            gm_resources["chaos"] = mission["chaos"]

    visible_events = []
    safe_event_types = {
        "player_input", "assistant_narration", "campaign_bound",
        "proposal_rejected", "player_note_saved", "player_note_deleted",
    }
    for event in events:
        event_type = event["event_type"]
        provenance = event["provenance"]
        if event_type not in safe_event_types and not (
            event_type == "system_applied" and provenance == "user_approved"
        ) and not event_type == "system_operation":
            continue
        try:
            payload = json.loads(event["payload_json"] or "{}")
        except json.JSONDecodeError:
            payload = {}
        if not isinstance(payload, dict):
            payload = {}
        if event_type == "assistant_narration":
            visible_payload = {"content": _narration_only(str(payload.get("content") or ""))[:1200]}
        elif event_type == "player_input":
            visible_payload = {"content": str(payload.get("content") or "")[:800]}
        elif event_type == "campaign_bound":
            visible_payload = {
                "campaign_id": str(payload.get("campaign_id") or "")[:120],
                "campaign_title": str(payload.get("campaign_title") or "")[:160],
            }
        elif event_type == "system_applied":
            changes = payload.get("changes", payload.get("patch", {}))
            visible_payload = {
                "field_names": [str(key)[:80] for key in changes.keys()][:20] if isinstance(changes, dict) else [],
                "approved": True,
            }
        elif event_type == "system_operation":
            card = payload.get("player_card")
            visible_payload = {
                "operation": str(payload.get("operation") or "")[:80],
                "player_card": roll_workflow.legacy_player_card(card),
                "roll_view": roll_workflow.project_player_card(card),
                "damage_view": roll_workflow.project_player_card(payload.get("damage_card")),
            }
        elif event_type in {"player_note_saved", "player_note_deleted"}:
            visible_payload = {
                "note_type": str(payload.get("note_type") or "")[:20],
                "title": str(payload.get("title") or "")[:120],
                "action": "deleted" if event_type == "player_note_deleted" else "saved",
            }
        else:
            visible_payload = {"status": "rejected"}
        visible_events.append({
            "id": int(event["id"]),
            "type": event_type,
            "actor": str(event["actor"])[:60],
            "created_at": event["created_at"],
            "revision": int(event["state_revision"]),
            "payload": visible_payload,
        })
        if len(visible_events) >= 40:
            break

    safe_player_notes = {"npcs": [], "world": []}
    allowed_note_fields = {
        "npc": ("name", "role", "status", "location", "relationship", "description", "last_seen", "notes"),
        "world": ("title", "category", "body", "tags"),
    }
    for note_row in workspace_note_rows:
        bucket = "npcs" if note_row["note_type"] == "npc" else "world" if note_row["note_type"] == "world" else None
        if not bucket:
            continue
        try:
            note_data = json.loads(note_row["note_json"] or "{}")
        except (TypeError, json.JSONDecodeError):
            continue
        if not isinstance(note_data, dict):
            continue
        fields = allowed_note_fields[note_row["note_type"]]
        safe_note = {key: note_data[key] for key in fields
                     if key in note_data and isinstance(note_data[key], (str, int, float, bool, list, type(None)))}
        if isinstance(safe_note.get("tags"), list):
            safe_note["tags"] = [tag for tag in safe_note["tags"] if isinstance(tag, str)][:20]
        safe_player_notes[bucket].append({
            "id": note_row["id"], **safe_note,
            "created_at": note_row["created_at"], "updated_at": note_row["updated_at"],
        })
    return {
        "conversation": dict(conversation),
        "session": {
            "id": row["id"],
            "mode": row["mode"],
            "state_revision": int(row["state_revision"]),
            "workspace_revision": int(row["workspace_revision"]),
            "scene_anchor": row["scene_anchor"],
            "binding": binding,
            "campaign_status": binding.get("status") if row["mode"] == "campaign" else None,
        },
        "system": {
            "id": system_id or binding.get("system_id"),
            "ruleset_version": ruleset_version or binding.get("ruleset_version"),
            "state_revision": system_revision,
            "runtime_source_revision": runtime_source_revision,
            "gm": gm_resources,
        },
        "characters": character_rows,
        "limited_resources": counters,
        "npcs": npcs,
        "world": safe_world,
        "milestones": milestones,
        "journal": journal,
        "recap": recap,
        "map": safe_map,
        "prepared_maps": [{"id": key, "title": item["title"]} for key, item in prepared.items()],
        "quests": quests,
        "player_notes": safe_player_notes,
        "events": visible_events,
        "rolls": roll_workflow.workspace_rolls(visible_events),
        "visibility": {
            "world_and_npcs": "player_visible_projection_only",
            "gm_only_campaign_sources": "never_exposed",
            "runtime_host_events": "never_exposed",
        },
    }



@app.post("/api/gm/workspace/{conversation_id}/resources")
def mutate_limited_resources(conversation_id: str, body: limited_resources.Change,
                             authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    session = ensure_gm_session(conversation_id)
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM gm_sessions WHERE id=?", (session["id"],)).fetchone()
        if row is None:
            raise HTTPException(404, "找不到会话。")
        campaign_id = json.loads(row["binding_json"]).get("campaign_id") if row["mode"] == "campaign" else None
        defaults = limited_resources.templates(campaign_id, _campaign_root()) if campaign_id else {}
        limited_resources.change(conn, row, defaults, body, now_iso(), lambda: uuid.uuid4().hex)
    return {"updated": True}


def _character_sheet_data(session, read_state, conn):
    data = workspace_views.read_character_sheets(session, read_state, _campaign_root(), _safe_campaign_source)
    binding = json.loads(session["binding_json"] or "{}")
    campaign_id = binding.get("campaign_id")
    if session["mode"] != "campaign" or not isinstance(campaign_id, str):
        return data
    root = _campaign_root().resolve()
    folder = (root / campaign_id).resolve()
    if folder.parent != root:
        return data
    if data["system_id"] == "triangle_agency":
        entries = triangle_playwall.player_sheet_entries(conn, {"id": campaign_id, "root": folder})
        for sheet in data["sheets"]:
            if sheet["role"] == "pc":
                sheet["playwall"] = entries
                sheet["campaign_id"] = campaign_id
    if data["system_id"] == "blades_in_the_dark":
        crew = workspace_views.read_crew_sheet(root, campaign_id, _safe_campaign_source)
        if crew:
            data["crew"] = {"title": crew["title"], "markdown": crew["markdown"]}
            for sheet in data["sheets"]:
                if sheet["name"] in crew["effects"]:
                    sheet["crew_benefit"] = crew["effects"][sheet["name"]]
    return data


@app.get("/api/gm/workspace/{conversation_id}/character-sheets")
async def read_workspace_character_sheets(conversation_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    session = ensure_gm_session(conversation_id)
    with db_connect() as conn:
        return _character_sheet_data(session, get_session_state, conn)


@app.get("/api/gm/workspace/{conversation_id}/character-sheet-preview")
def read_character_sheet_preview(conversation_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    session = ensure_gm_session(conversation_id)
    if (session["mode"] not in ("sandbox", "daggerheart_test")
            or json.loads(session["binding_json"] or "{}").get("test_mode") is not True):
        raise HTTPException(409, "请先在独立会话中开启测试模式。")
    return {"systems": workspace_views.character_sheet_previews()}


def _player_recap_row(conn, session_id: str):
    return conn.execute(
        "SELECT id,through_message_id,summary_text,created_at FROM gm_summaries "
        "WHERE session_id=? AND summary_kind='player_recap' ORDER BY through_message_id DESC,id DESC LIMIT 1",
        (session_id,),
    ).fetchone()


def _workspace_recap(conn, conversation_id: str, session_id: str) -> dict[str, Any]:
    row = _player_recap_row(conn, session_id)
    cursor = row["through_message_id"] if row else 0
    pending = conn.execute(
        "SELECT COUNT(*) FROM messages WHERE conversation_id=? AND id>? AND role IN ('user','assistant')",
        (conversation_id, cursor),
    ).fetchone()[0]
    return {"text": row["summary_text"] if row else "", "through_message_id": cursor,
            "updated_at": row["created_at"] if row else None, "pending_messages": pending,
            "configured": workspace_views.recap_configured()}


@app.get("/api/gm/workspace/{conversation_id}/recap")
async def read_workspace_recap(conversation_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    session = ensure_gm_session(conversation_id)
    with db_connect() as conn:
        return _workspace_recap(conn, conversation_id, session["id"])


@app.post("/api/gm/workspace/{conversation_id}/recap")
async def generate_workspace_recap(conversation_id: str, authorization: str | None = Header(default=None),
                                   rebuild: bool = False):
    check_local_auth(authorization)
    session = ensure_gm_session(conversation_id)
    sid = session["id"]
    with db_connect() as conn:
        conn.execute("BEGIN")
        prior_row = _player_recap_row(conn, sid)
        prior = _workspace_recap(conn, conversation_id, sid)
        end = conn.execute(
            "SELECT MAX(id) FROM messages WHERE conversation_id=? AND role IN ('user','assistant')",
            (conversation_id,),
        ).fetchone()[0] or 0
    cursor = 0 if rebuild else prior["through_message_id"]
    if cursor >= end:
        return prior
    if not prior["configured"]:
        raise HTTPException(status_code=503, detail="请先在服务端 .env 配置独立的总结 API（RECAP_BASE_URL、RECAP_MODEL、RECAP_API_KEY、RECAP_API_MODE）。")
    draft = {"text": "" if rebuild else prior["text"], "through_message_id": cursor}
    while draft["through_message_id"] < end:
        with db_connect() as conn:
            rows = conn.execute(
                "SELECT id,role,content FROM messages WHERE conversation_id=? "
                "AND id>? AND id<=? AND role IN ('user','assistant') ORDER BY id LIMIT 60",
                (conversation_id, draft["through_message_id"], end),
            ).fetchall()
        if not rows:
            raise HTTPException(status_code=409, detail="会话内容已变化，请重新生成总结。")
        recap, through = await workspace_views.generate_recap(
            draft, rows, narration_only=_narration_only, extract_response_text=extract_response_text,
            request_timeout=REQUEST_TIMEOUT,
        )
        if through <= draft["through_message_id"]:
            raise HTTPException(status_code=502, detail="总结进度未推进，请重试。")
        draft = {"text": recap, "through_message_id": through}
        if not rebuild:
            break
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM gm_sessions WHERE id=?", (sid,)).fetchone():
            raise HTTPException(status_code=404, detail="会话已删除。")
        latest_row = _player_recap_row(conn, sid)
        if (latest_row["id"] if latest_row else None) == (prior_row["id"] if prior_row else None):
            conn.execute(
                "INSERT INTO gm_summaries(session_id,through_message_id,summary_text,summary_kind,created_at) "
                "VALUES(?,?,?,'player_recap',?)", (sid, through, recap, now_iso()))
        elif rebuild:
            raise HTTPException(status_code=409, detail="总结已在另一页面更新。请刷新后重试。")
        return _workspace_recap(conn, conversation_id, sid)


@app.post("/api/gm/workspace/{conversation_id}/prepared-map")
async def select_workspace_map(conversation_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    session = ensure_gm_session(conversation_id)
    body = await request.json()
    with db_connect() as conn:
        return workspace_views.publish_prepared_map(conn, session["id"], body, _campaign_root(), now_iso())


@app.get("/api/gm/workspace/{conversation_id}/notebook")
async def get_workspace_notebook(conversation_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    session = ensure_gm_session(conversation_id)
    with db_connect() as conn:
        return workspace_views.read_notebook(conn, session["id"])


@app.put("/api/gm/workspace/{conversation_id}/notebook")
async def put_workspace_notebook(conversation_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    session = ensure_gm_session(conversation_id)
    body = await request.json()
    with db_connect() as conn:
        return workspace_views.save_notebook(conn, session["id"], body, now_iso())


@app.post("/api/gm/workspace/{conversation_id}/notes")
async def mutate_trpg_workspace_note(conversation_id: str, request: Request,
                                     authorization: str | None = Header(default=None)):
    """Store player-authored annotations in a separate, independently versioned workspace table."""
    check_local_auth(authorization)
    body = await request.json()
    note_type = body.get("note_type")
    action = body.get("action", "save")
    expected_revision = body.get("expected_revision")
    note_id = str(body.get("note_id") or "").strip()
    fields = body.get("fields", {})
    if note_type not in {"npc", "world"}:
        raise HTTPException(status_code=400, detail="note_type must be npc or world")
    if action not in {"save", "delete"}:
        raise HTTPException(status_code=400, detail="action must be save or delete")
    if not isinstance(expected_revision, int) or isinstance(expected_revision, bool):
        raise HTTPException(status_code=400, detail="expected_revision is required")
    if action == "save" and not isinstance(fields, dict):
        raise HTTPException(status_code=400, detail="fields must be an object")

    allowed = ({"name", "role", "status", "location", "relationship", "description", "last_seen", "notes"}
               if note_type == "npc" else {"title", "category", "body", "tags"})
    normalized = {}
    if action == "save":
        for key in allowed:
            value = fields.get(key)
            if key == "tags":
                if value is None:
                    continue
                if not isinstance(value, list) or any(not isinstance(tag, str) or len(tag) > 40 for tag in value):
                    raise HTTPException(status_code=400, detail="tags must be an array of short strings")
                normalized[key] = [tag.strip() for tag in value[:20] if tag.strip()]
            elif value is not None:
                if not isinstance(value, str) or len(value) > (4000 if key in {"description", "notes", "body"} else 160):
                    raise HTTPException(status_code=400, detail=f"invalid or overlong field: {key}")
                normalized[key] = value.strip()
        required = "name" if note_type == "npc" else "title"
        if not normalized.get(required):
            raise HTTPException(status_code=400, detail=f"{required} is required")
        if note_type == "world" and not normalized.get("body"):
            raise HTTPException(status_code=400, detail="body is required for a world note")

    session = ensure_gm_session(conversation_id)
    stamp = now_iso()
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT state_revision,workspace_revision FROM gm_sessions WHERE id=?",
            (session["id"],)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="GM session not found")
        current_workspace_revision = int(row["workspace_revision"] or 0)
        if current_workspace_revision != expected_revision:
            raise HTTPException(status_code=409, detail="stale workspace revision; refresh the workspace and retry")

        existing = None
        if note_id:
            existing_row = conn.execute(
                "SELECT * FROM gm_workspace_notes WHERE id=? AND session_id=? AND note_type=?",
                (note_id, session["id"], note_type)
            ).fetchone()
            if existing_row:
                try:
                    existing_data = json.loads(existing_row["note_json"] or "{}")
                except (TypeError, json.JSONDecodeError):
                    existing_data = {}
                if isinstance(existing_data, dict):
                    existing = {
                        "id": existing_row["id"], **existing_data,
                        "created_at": existing_row["created_at"], "updated_at": existing_row["updated_at"],
                    }

        if action == "delete":
            if not note_id or not existing:
                raise HTTPException(status_code=404, detail="workspace note not found")
            title = str(existing.get("name") or existing.get("title") or "")[:120]
            conn.execute(
                "DELETE FROM gm_workspace_notes WHERE id=? AND session_id=? AND note_type=?",
                (note_id, session["id"], note_type)
            )
            event_type = "player_note_deleted"
            result_note = None
        else:
            if note_id and not existing:
                raise HTTPException(status_code=404, detail="workspace note not found")
            if existing:
                result_note = {**existing, **normalized, "updated_at": stamp}
                result_note.pop("id", None)
                conn.execute(
                    "UPDATE gm_workspace_notes SET note_json=?,updated_at=? "
                    "WHERE id=? AND session_id=? AND note_type=?",
                    (json.dumps(result_note, ensure_ascii=False), stamp, note_id, session["id"], note_type)
                )
                result_note = {"id": note_id, **result_note}
            else:
                note_id = uuid.uuid4().hex
                result_note = {"id": note_id, **normalized, "created_at": stamp, "updated_at": stamp}
                note_data = {key: value for key, value in result_note.items()
                             if key not in {"id", "created_at", "updated_at"}}
                count = conn.execute(
                    "SELECT COUNT(*) FROM gm_workspace_notes WHERE session_id=? AND note_type=?",
                    (session["id"], note_type)
                ).fetchone()[0]
                if int(count) >= 200:
                    raise HTTPException(status_code=409, detail="too many notes in this workspace section (limit 200)")
                conn.execute(
                    "INSERT INTO gm_workspace_notes(id,session_id,note_type,note_json,created_at,updated_at) "
                    "VALUES(?,?,?,?,?,?)",
                    (note_id, session["id"], note_type,
                     json.dumps(note_data, ensure_ascii=False), stamp, stamp)
                )
            event_type = "player_note_saved"
            title = str(result_note.get("name") or result_note.get("title") or "")[:120]

        workspace_revision = current_workspace_revision + 1
        session_revision = int(row["state_revision"])
        conn.execute(
            "UPDATE gm_sessions SET workspace_revision=?,updated_at=? WHERE id=?",
            (workspace_revision, stamp, session["id"])
        )
        conn.execute(
            "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) "
            "VALUES(?,?,?,?,?,?,?)",
            (session["id"], event_type, "player", "user_authored_annotation",
             json.dumps({"note_type": note_type, "note_id": note_id, "title": title}, ensure_ascii=False),
             session_revision, stamp)
        )
    return {"saved": action == "save", "deleted": action == "delete",
            "note": result_note, "workspace_revision": workspace_revision,
            "session_state_revision": session_revision,
            "notice": "这是玩家自行记录的观察/备忘，保存在独立工作区，不会修改 Session 正式状态、Campaign CANON 或 GM 上下文。"}


@app.get("/api/gm/sessions/{session_id}")
async def read_gm_session(session_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    with db_connect() as conn:
        row = conn.execute("SELECT * FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="GM session not found")
        events = conn.execute("SELECT id,event_type,actor,provenance,payload_json,state_revision,created_at "
                              "FROM gm_events WHERE session_id=? ORDER BY id DESC LIMIT 100", (session_id,)).fetchall()
        proposals = conn.execute("SELECT id,proposal_json,reason,status,base_revision,created_at,resolved_at "
                                 "FROM gm_proposals WHERE session_id=? ORDER BY created_at DESC LIMIT 50", (session_id,)).fetchall()
    result = dict(row)
    result["binding"] = json.loads(result.pop("binding_json") or "{}")
    result["state"] = json.loads(result.pop("state_json") or "{}")
    result["events"] = [{**dict(e), "payload": json.loads(e["payload_json"])} for e in events]
    for e in result["events"]: e.pop("payload_json", None)
    result["proposals"] = [{**dict(p), "changes": json.loads(p["proposal_json"])} for p in proposals]
    for proposal in result["proposals"]: proposal.pop("proposal_json", None)
    return {"session": result}


@app.patch("/api/gm/sessions/{session_id}/state")
async def patch_gm_session_state(session_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    expected_revision = body.get("expected_revision")
    patch = body.get("state")
    if type(expected_revision) is not int or not isinstance(patch, dict):
        raise HTTPException(status_code=400, detail="expected_revision and object state are required")
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT mode,state_json,state_revision FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="GM session not found")
        if row["state_revision"] != expected_revision:
            raise HTTPException(status_code=409, detail="stale state revision")
        if row["mode"] == "campaign" and patch.keys() & {scene_continuity.SCENE_KEY, scene_continuity.STATE_KEY}:
            raise HTTPException(status_code=400, detail="请通过战役运行流程变更场景和 NPC 位置。")
        current = json.loads(row["state_json"] or "{}")
        event_type = "system_applied"
        payload = {"patch": patch}
        if campaign_world.STATE_KEY in patch:
            if row["mode"] != "campaign" or len(patch) != 1:
                raise HTTPException(status_code=400, detail="请在战役会话中单独提交世界状态更新。")
            try:
                update = campaign_world.WorldUpdate.model_validate(patch[campaign_world.STATE_KEY])
                before = current.get(campaign_world.STATE_KEY)
                after = campaign_world.apply_update(before, update)
            except ValidationError as exc:
                raise HTTPException(status_code=422, detail=exc.errors(include_context=False, include_input=False)) from exc
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc
            event_type = "campaign_world_changed"
            payload = {"reason": update.reason, "initialized": before is None, "previous_records": {
                group: {key: (before or {}).get(group, {}).get(key) for key in getattr(update, group)}
                for group in ("npcs", "events", "consequences")
            }}
            current[campaign_world.STATE_KEY] = after
        else:
            previous_resources = current.get("quick_resource_state")
            current.update(patch)
            changes = session_cards.resource_changes(previous_resources, current.get("quick_resource_state"))
            if changes:
                payload.update(session_cards.resource_event(session_cards.latest_message_id(conn, session_id), changes))
        revision = expected_revision + 1
        stamp = now_iso()
        conn.execute("UPDATE gm_sessions SET state_json=?,state_revision=?,updated_at=? WHERE id=?",
                     (json.dumps(current, ensure_ascii=False), revision, stamp, session_id))
        conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) "
                     "VALUES(?,?,?,?,?,?,?)", (session_id, event_type, "local_api", "user_approved",
                     json.dumps(payload, ensure_ascii=False), revision, stamp))
    return {"state": current, "state_revision": revision}


def _campaign_rollback_target(conn, session_id, expected=None, event_id=None):
    row = conn.execute("SELECT mode,state_json,state_revision FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="GM session not found")
    if row["mode"] != "campaign" or (expected is not None and row["state_revision"] != expected):
        raise HTTPException(status_code=409, detail="回滚需要当前战役版本，请刷新后重试。")
    if conn.execute(
        "SELECT 1 FROM gm_turns WHERE session_id=? AND status='processing' LIMIT 1", (session_id,),
    ).fetchone():
        raise HTTPException(status_code=409, detail="GM 正在处理当前回合，请等回复完成后再更正。")
    event = conn.execute(
        "SELECT id,event_type,payload_json,idempotency_key,provenance FROM gm_events WHERE session_id=? AND state_revision=? "
        "AND event_type IN ('campaign_world_changed','campaign_scene_changed','campaign_combat_changed') "
        "ORDER BY id DESC LIMIT 1",
        (session_id, row["state_revision"]),
    ).fetchone()
    if not event:
        raise HTTPException(status_code=409, detail="当前回合没有可撤销的场景或世界记录。")
    payload = json.loads(event["payload_json"])
    scene_before = payload.get("scene_before")
    combat_event = event if event["event_type"] == "campaign_combat_changed" else conn.execute(
        "SELECT id,payload_json FROM gm_events WHERE session_id=? AND state_revision=? "
        "AND event_type='campaign_combat_changed' AND id<? ORDER BY id DESC LIMIT 1",
        (session_id, row["state_revision"], event["id"]),
    ).fetchone()
    if combat_event:
        combat_payload = json.loads(combat_event["payload_json"])
        payload["quick_resources_before"] = combat_payload["quick_resources_before"]
    if event["event_type"] == "campaign_scene_changed":
        if "before" not in payload:
            raise HTTPException(status_code=409, detail="此场景变更缺少可恢复快照。")
        scene_before = {"campaign_play": payload["before"],
                        scene_continuity.STATE_KEY: payload["locations_before"]}
    if scene_before is not None or combat_event:
        if conn.execute(
            "SELECT COUNT(*) FROM gm_events WHERE session_id=? AND id>? AND event_type='assistant_narration'",
            (session_id, combat_event["id"] if combat_event else event["id"]),
        ).fetchone()[0] != 1:
            message = "此战斗结算之后已有新的叙事。" if combat_event else "此场景变更之后已有新的叙事。"
            raise HTTPException(status_code=409, detail=message)
    if event_id is not None and event["id"] != event_id:
        raise HTTPException(status_code=409, detail="待更正的回合已变化，请重新预览。")
    return row, event, payload, scene_before


@app.get("/api/gm/sessions/{session_id}/state/rollback")
async def preview_campaign_rollback(session_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    with db_connect() as conn:
        row, event, payload, scene_before = _campaign_rollback_target(conn, session_id)
    records = payload.get("previous_records") or {}
    return {"expected_revision": row["state_revision"], "event_id": event["id"],
            "scene": scene_before is not None, "world": event["event_type"] == "campaign_world_changed",
            **({"combat": True} if "quick_resources_before" in payload else {}),
            "world_record_count": sum(len(items) for items in records.values())}


@app.post("/api/gm/sessions/{session_id}/state/rollback")
async def rollback_campaign_state(session_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    expected = body.get("expected_revision") if isinstance(body, dict) else None
    reason = body.get("reason") if isinstance(body, dict) else None
    event_id = body.get("event_id") if isinstance(body, dict) else None
    if event_id is not None and type(event_id) is not int:
        raise HTTPException(status_code=400, detail="更正记录编号无效。")
    if type(expected) is not int or not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 350:
        raise HTTPException(status_code=400, detail="需要当前版本号和简短的回滚原因。")
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row, event, payload, scene_before = _campaign_rollback_target(conn, session_id, expected, event_id)
        state = get_session_state(dict(row))
        if "quick_resources_before" in payload:
            state["quick_resource_state"] = payload["quick_resources_before"]
        if scene_before is not None:
            for key, previous in scene_before.items():
                if previous is None or (key == "campaign_play" and not previous):
                    state.pop(key, None)
                else:
                    state[key] = previous
        if event["event_type"] == "campaign_world_changed":
            if "world_time_before" in payload:
                minute = payload["world_time_before"]
                if minute is None:
                    state.pop(world_simulation.TIME_KEY, None)
                else:
                    state[world_simulation.TIME_KEY] = minute
            world_simulation.invalidate_undone(conn, session_id, payload["previous_records"].get("events", {}))
            if payload["initialized"]:
                state.pop(campaign_world.STATE_KEY, None)
            else:
                world = state[campaign_world.STATE_KEY]
                for group, records in payload["previous_records"].items():
                    for key, previous in records.items():
                        if previous is None:
                            world[group].pop(key, None)
                        else:
                            world[group][key] = previous
        revision, stamp = expected + 1, now_iso()
        latest_message_id = session_cards.latest_message_id(conn, session_id)
        correction = {"reverted_event_id": event["id"], "reason": reason.strip(),
                      "message_id": latest_message_id}
        if event["provenance"] == "confirmed_turn" and event["idempotency_key"]:
            key = event["idempotency_key"].rsplit(":", 1)[0] + ":decision"
            decision = conn.execute(
                "SELECT id FROM gm_events WHERE session_id=? AND event_type=? AND idempotency_key=?",
                (session_id, gm_turn.EVENT, key),
            ).fetchone()
            if decision:
                correction["invalidated_decisions_from"] = decision["id"]
        state["campaign_state_correction"] = {"revision": revision, "reverted_revision": expected,
                                              "reason": reason.strip(), "type": event["event_type"]}
        conn.execute("UPDATE gm_sessions SET state_json=?,state_revision=?,updated_at=? WHERE id=?",
                     (json.dumps(state, ensure_ascii=False), revision, stamp, session_id))
        conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) "
                     "VALUES(?,?,?,?,?,?,?)", (session_id, "campaign_state_rolled_back", "local_api", "user_approved",
                     json.dumps(correction, ensure_ascii=False),
                     revision, stamp))
    return {"state": state, "state_revision": revision}


@app.post("/api/gm/proposals/{proposal_id}/approve")
async def approve_gm_proposal(proposal_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    expected_revision = body.get("expected_revision")
    if not isinstance(expected_revision, int):
        raise HTTPException(status_code=400, detail="expected_revision is required")
    with db_connect() as conn:
        proposal = conn.execute("SELECT * FROM gm_proposals WHERE id=?", (proposal_id,)).fetchone()
        if not proposal:
            raise HTTPException(status_code=404, detail="GM proposal not found")
        if proposal["status"] != "pending":
            raise HTTPException(status_code=409, detail="proposal is no longer pending")
        session = conn.execute("SELECT state_json,state_revision FROM gm_sessions WHERE id=?", (proposal["session_id"],)).fetchone()
        if session["state_revision"] != expected_revision or proposal["base_revision"] != expected_revision:
            raise HTTPException(status_code=409, detail="stale proposal or state revision")
        changes = json.loads(proposal["proposal_json"])
        current = json.loads(session["state_json"] or "{}")
        current.update(changes)
        revision = expected_revision + 1
        stamp = now_iso()
        conn.execute("UPDATE gm_sessions SET state_json=?,state_revision=?,updated_at=? WHERE id=?",
                     (json.dumps(current, ensure_ascii=False), revision, stamp, proposal["session_id"]))
        conn.execute("UPDATE gm_proposals SET status='approved',resolved_at=? WHERE id=?", (stamp, proposal_id))
        conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) VALUES(?,?,?,?,?,?,?)",
                     (proposal["session_id"], "system_applied", "player", "user_approved",
                      json.dumps({"proposal_id": proposal_id, "changes": changes}, ensure_ascii=False), revision, stamp))
    return {"approved": True, "state": current, "state_revision": revision}


@app.post("/api/gm/proposals/{proposal_id}/reject")
async def reject_gm_proposal(proposal_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    with db_connect() as conn:
        proposal = conn.execute("SELECT * FROM gm_proposals WHERE id=?", (proposal_id,)).fetchone()
        if not proposal:
            raise HTTPException(status_code=404, detail="GM proposal not found")
        if proposal["status"] != "pending":
            raise HTTPException(status_code=409, detail="proposal is no longer pending")
        stamp = now_iso()
        revision_row = conn.execute("SELECT state_revision FROM gm_sessions WHERE id=?", (proposal["session_id"],)).fetchone()
        conn.execute("UPDATE gm_proposals SET status='rejected',resolved_at=? WHERE id=?", (stamp, proposal_id))
        conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) VALUES(?,?,?,?,?,?,?)",
                     (proposal["session_id"], "proposal_rejected", "player", "user_rejected",
                      json.dumps({"proposal_id": proposal_id}, ensure_ascii=False), revision_row["state_revision"], stamp))
    return {"rejected": True, "proposal_id": proposal_id}


def _load_daggerheart_runtime_module():
    """Load the paired Workbench adapter/core once per backend process."""
    global _DAGGERHEART_RUNTIME_MODULE
    with _DAGGERHEART_RUNTIME_LOCK:
        if _DAGGERHEART_RUNTIME_MODULE is not None:
            return _DAGGERHEART_RUNTIME_MODULE
        runtime_dir = GM_WORKBENCH_PATH / "Systems" / "Daggerheart" / "Runtime"
        adapter_path = runtime_dir / "chat_runtime_cli.py"
        core_path = runtime_dir / "roll_runtime.py"
        if not adapter_path.is_file() or not core_path.is_file():
            raise HTTPException(status_code=503, detail="Daggerheart Runtime adapter/core pair is missing from the configured Workbench checkout")
        if str(runtime_dir) not in sys.path:
            sys.path.insert(0, str(runtime_dir))
        # The CLI imports roll_runtime by its top-level module name. Keep the
        # pair loaded together and never mix a separately cached core module.
        core = importlib.import_module("roll_runtime")
        adapter = importlib.import_module("chat_runtime_cli")
        if not hasattr(adapter, "process_request") or not hasattr(adapter, "REQUEST_SCHEMA"):
            raise HTTPException(status_code=503, detail="Unsupported Daggerheart Runtime adapter interface")
        adapter._workbench_source_revision = hashlib.sha256(
            adapter_path.read_bytes() + b"\0" + core_path.read_bytes()
        ).hexdigest()
        _DAGGERHEART_RUNTIME_MODULE = adapter
        return adapter


def _daggerheart_player_projection(result: dict[str, Any]) -> dict[str, Any]:
    """Return only player-safe cards; never expose host events or runtime snapshots."""
    card = result.get("player_card")
    damage_card = result.get("damage_card")
    return {"player_card": card, "damage_card": damage_card,
            "operation": result.get("operation"), "ok": bool(result.get("ok"))}


@app.post("/api/gm/sessions/{session_id}/systems/daggerheart/test-bind")
async def bind_daggerheart_test_session(session_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    _load_daggerheart_runtime_module()
    stamp = now_iso()
    runtime_session_id = f"gm-agent-test:{session_id}"
    # Synthetic fixture only. It is deliberately not a real character sheet or Campaign.
    initial_state = {
        "characters": {"test_pc": {"character_id": "test_pc", "hope": 2, "stress": 0,
                                      "stress_max": 6, "vulnerable": False, "hope_max": 6}},
        "gm": {"fear": 0},
        "damage_targets": {"test_pc": {"kind": "pc", "hp_marked": 0, "hp_max": 6,
                                       "major_threshold": 7, "severe_threshold": 12, "armor_slots": 2}},
    }
    module = _DAGGERHEART_RUNTIME_MODULE
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        session = conn.execute("SELECT mode,binding_json FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        if not session:
            raise HTTPException(status_code=404, detail="GM session not found")
        existing = conn.execute("SELECT system_id,runtime_source_revision FROM gm_system_states WHERE session_id=?", (session_id,)).fetchone()
        if existing:
            if existing["system_id"] != "daggerheart":
                raise HTTPException(status_code=409, detail="Session is already bound to another system")
            if not roll_workflow.compatible_daggerheart_checkpoint(module, existing["runtime_source_revision"]):
                raise HTTPException(status_code=409, detail="Daggerheart Runtime source changed; explicit checkpoint migration is required")
            return {"bound": True, "system_id": "daggerheart", "ruleset_version": "Chinese 1.3",
                    "runtime_source_revision": module._workbench_source_revision, "already_bound": True}
        if session["mode"] != "sandbox":
            raise HTTPException(status_code=409, detail="Only an isolated Sandbox session can be test-bound")
        if json.loads(session["binding_json"]).get("conversation_purpose"):
            raise HTTPException(409, "请另开独立测试会话。")
        binding = {"system_id": "daggerheart", "ruleset_version": "Chinese 1.3",
                   "scope": "synthetic_test_fixture_only", "expansions": {"hope_and_fear_expansion": False}}
        if json.loads(session["binding_json"]).get("test_mode") is True:
            binding["test_mode"] = True
        conn.execute("UPDATE gm_sessions SET mode='daggerheart_test',binding_json=?,updated_at=? WHERE id=?",
                     (json.dumps(binding, ensure_ascii=False), stamp, session_id))
        conn.execute("INSERT INTO gm_system_states(session_id,system_id,ruleset_version,runtime_session_id,state_json,runtime_snapshot_json,runtime_source_revision,state_revision,created_at,updated_at) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?)",
                     (session_id, "daggerheart", "Chinese 1.3", runtime_session_id,
                      json.dumps(initial_state, ensure_ascii=False), None, module._workbench_source_revision, 0, stamp, stamp))
    return {"bound": True, "system_id": "daggerheart", "ruleset_version": "Chinese 1.3",
            "scope": "synthetic_test_fixture_only", "runtime_source_revision": module._workbench_source_revision}


@app.get("/api/gm/sessions/{session_id}/systems/daggerheart/state")
async def daggerheart_test_state(session_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    with db_connect() as conn:
        row = conn.execute("SELECT system_id,ruleset_version,state_json,state_revision,runtime_source_revision FROM gm_system_states WHERE session_id=?",
                           (session_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Daggerheart test binding not found")
    state = json.loads(row["state_json"])
    return {"system_id": row["system_id"], "ruleset_version": row["ruleset_version"],
            "state_revision": row["state_revision"], "runtime_source_revision": row["runtime_source_revision"],
            "characters": state.get("characters", {}), "gm": state.get("gm", {}),
            "damage_targets": state.get("damage_targets", {})}


@app.post("/api/gm/sessions/{session_id}/systems/daggerheart/operations")
async def execute_daggerheart_test_operation(session_id: str, request: Request,
                                             authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    return _execute_daggerheart_operation(session_id, await request.json())


def _execute_daggerheart_operation(session_id: str, body: dict):
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Operation body must be an object")
    operation_id = body.get("operation_id")
    operation = body.get("operation")
    inputs = body.get("input", {})
    expected_revision = body.get("expected_state_revision")
    if not isinstance(operation_id, str) or not operation_id.strip() or len(operation_id) > 128:
        raise HTTPException(status_code=400, detail="operation_id must be a stable non-empty string")
    if not isinstance(operation, str) or operation not in _DAGGERHEART_RUNTIME_ALLOWED or not isinstance(inputs, dict):
        raise HTTPException(status_code=400, detail="Unsupported Daggerheart operation or invalid input")
    if not isinstance(expected_revision, int) or isinstance(expected_revision, bool):
        raise HTTPException(status_code=400, detail="expected_state_revision is required")
    request_hash = hashlib.sha256(json.dumps({"operation": operation, "input": inputs,
                                               "expected_state_revision": expected_revision},
                                               ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    module = _load_daggerheart_runtime_module()
    stamp = now_iso()
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        state_row = conn.execute("SELECT * FROM gm_system_states WHERE session_id=? AND system_id='daggerheart'",
                                 (session_id,)).fetchone()
        if not state_row:
            raise HTTPException(status_code=404, detail="Daggerheart test binding not found")
        receipt_id = f"{session_id}:{operation_id}"
        prior = conn.execute("SELECT status,result_json,request_hash FROM gm_operation_receipts WHERE operation_id=?", (receipt_id,)).fetchone()
        if prior:
            if prior["request_hash"] != request_hash:
                raise HTTPException(status_code=409, detail="operation_id was already used with different operation content")
            if prior["status"] == "completed":
                result = json.loads(prior["result_json"])
                return {"status": "replayed", "operation_id": operation_id, **_daggerheart_player_projection(result)}
            if prior["status"] in {"executing", "indeterminate"}:
                raise HTTPException(status_code=409, detail="Operation outcome is indeterminate; it will not be re-rolled automatically")
            raise HTTPException(status_code=409, detail="Operation ID was already used by a failed operation")
        if int(state_row["state_revision"]) != expected_revision:
            raise HTTPException(status_code=409, detail="stale Daggerheart state revision")
        if not roll_workflow.compatible_daggerheart_checkpoint(module, state_row["runtime_source_revision"]):
            raise HTTPException(status_code=409, detail="Daggerheart Runtime source revision mismatch; do not load this checkpoint with a different adapter/core pair")
        if conn.execute("SELECT 1 FROM gm_operation_receipts WHERE session_id=? AND status='executing' "
                        "AND turn_id IS NULL LIMIT 1", (session_id,)).fetchone():
            raise HTTPException(status_code=409, detail="Another Runtime operation is executing; check its receipt first")
        conn.execute("INSERT INTO gm_operation_receipts(operation_id,session_id,turn_id,operation_type,request_hash,status,result_json,created_at) "
                     "VALUES(?,?,?,?,?,?,?,?)", (receipt_id, session_id, None, operation, request_hash, "executing", None, stamp))
        state = json.loads(state_row["state_json"])
        if state_row["runtime_snapshot_json"]:
            state["runtime_snapshot"] = json.loads(state_row["runtime_snapshot_json"])
        runtime_session_id = state_row["runtime_session_id"]
        message_id = session_cards.latest_message_id(conn, session_id) or 0
    runtime_request = {
        "schema": module.REQUEST_SCHEMA, "schema_version": module.SCHEMA_VERSION,
        "request_id": operation_id, "runtime_session_id": runtime_session_id,
        "operation": operation, "input": inputs, "state": state,
        # SQLite owns the checkpoint across workers and after a failed Runtime call.
        "reset_runtime_session": True,
        "response_mode": "checkpoint", "test_mode": False,
    }
    try:
        # Serialize calls per process/session; SQLite receipt is durable before RNG.
        with _DAGGERHEART_RUNTIME_LOCK:
            result = module.process_request(runtime_request)
        if not result.get("ok"):
            raise RuntimeError("Daggerheart Runtime returned a non-success result")
        new_state = result.get("state")
        runtime_snapshot = result.get("runtime_snapshot")
        if not isinstance(new_state, dict) or not isinstance(runtime_snapshot, dict):
            raise RuntimeError("Daggerheart Runtime did not return a durable checkpoint")
        roll_workflow.add_daggerheart_damage_comparison(result, module, operation, inputs)
        changes = session_cards.resource_changes(state, new_state)
        with db_connect() as conn:
            next_revision = expected_revision + 1
            updated = conn.execute(
                "UPDATE gm_system_states SET state_json=?,runtime_snapshot_json=?,state_revision=?,updated_at=? "
                "WHERE session_id=? AND system_id='daggerheart' AND state_revision=?",
                (json.dumps(new_state, ensure_ascii=False), json.dumps(runtime_snapshot, ensure_ascii=False),
                 next_revision, now_iso(), session_id, expected_revision),
            )
            if updated.rowcount != 1:
                raise RuntimeError("System state changed before Runtime commit")
            conn.execute("UPDATE gm_operation_receipts SET status='completed',result_json=? WHERE operation_id=?",
                         (json.dumps(result, ensure_ascii=False), receipt_id))
            conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                         "VALUES(?,?,?,?,?,?,?,?)",
                         (session_id, "system_operation", "gm_runtime", "daggerheart_runtime",
                          json.dumps({"operation_id": operation_id, "operation": operation, "message_id": message_id,
                                      "player_card": result.get("player_card"), "damage_card": result.get("damage_card"),
                                      **({"resource_changes": changes} if changes else {}),
                                      "host_events": result.get("host_events", [])}, ensure_ascii=False),
                          next_revision, f"daggerheart:{receipt_id}", now_iso()))
        return {"status": "completed", "operation_id": operation_id, **_daggerheart_player_projection(result)}
    except Exception as exc:
        with db_connect() as conn:
            conn.execute("UPDATE gm_operation_receipts SET status='indeterminate',result_json=? WHERE operation_id=?",
                         (json.dumps({"error": str(exc)[:1000]}, ensure_ascii=False), receipt_id))
        raise HTTPException(status_code=409, detail=f"Daggerheart operation paused; no automatic re-roll: {str(exc)[:1000]}")


def _campaign_check_sheets(campaign_id):
    campaigns = _campaign_root().resolve()
    root = (campaigns / campaign_id).resolve()
    if root.parent != campaigns:
        raise ValueError("无法定位已绑定的战役角色卡。")
    manifest = json.loads(_safe_campaign_source(root, "PREFLIGHT_RUNTIME_MANIFEST.json").read_text(encoding="utf-8"))
    adapter = manifest.get("campaign_adapter") or {}
    path = adapter.get("checkpoint_path") or "Runtime/state/campaign.json"
    checkpoint = json.loads(_safe_campaign_source(root, path).read_text(encoding="utf-8"))
    players = {item.get("runtime_character_id") or item["id"] for item in
               (adapter.get("quick_resource_state") or {}).get("player_characters", [])}
    return {key: {**sheet, "campaign_player": key in players}
            for key, sheet in checkpoint["binding"]["character_bindings"].items()}


def _campaign_check_adapter(binding, state):
    campaign_id = binding["campaign_id"]
    campaigns = _campaign_root().resolve()
    root = (campaigns / campaign_id).resolve()
    if root.parent != campaigns:
        raise ValueError("无法定位已绑定的战役适配器。")
    manifest = json.loads(_safe_campaign_source(root, "PREFLIGHT_RUNTIME_MANIFEST.json").read_text(encoding="utf-8"))
    relative = manifest.get("system_adapter")
    if not relative:
        return None
    system_id, conflict = _resolve_session_system("campaign", binding)
    if conflict or manifest.get("campaign_id") != campaign_id or manifest.get("system_id") != system_id:
        raise ValueError("当前会话的战役与系统绑定不一致。")
    module, path = _load_system_preflight_adapter(system_id, relative)
    adapter = getattr(module, "CAMPAIGN_CHECK", None)
    if adapter is None:
        return None
    rules = _campaign_rule_binding(root, manifest)
    quick = state.get("quick_resource_state") or {}
    revision = (state.get("preflight_receipt") or {}).get("system_adapter_sha256")
    compatible_revisions = getattr(adapter, "compatible_checkpoint_revisions", ())
    if (not revision or (hashlib.sha256(path.read_bytes()).hexdigest() != revision and revision not in compatible_revisions)
            or quick.get("campaign_id") != campaign_id
            or quick.get("ruleset_version") != (rules.get("ruleset_version") or rules.get("edition"))):
        raise ValueError("规则版本或适配器已变化，请核对当前战役的资源检查点。")
    return adapter


app.include_router(campaign_checks.create_router(
    check_local_auth, lambda: db_connect(), _latest_gm_decision, _campaign_check_sheets,
    _campaign_check_adapter, lambda: _load_daggerheart_runtime_module(), now_iso,
))
app.include_router(roll_workflow.create_router(check_local_auth, lambda: db_connect(), _execute_daggerheart_operation))
app.include_router(roll_workflow.create_free_router(check_local_auth, lambda: db_connect(), ensure_gm_session, now_iso))
app.include_router(roll_workflow.create_practice_router(check_local_auth, _load_system_preflight_adapter))


@app.get("/api/gm/turns/{conversation_id}/{client_turn_key}")
async def read_gm_turn(conversation_id: str, client_turn_key: str,
                       authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    with db_connect() as conn:
        row = conn.execute("SELECT id,status,response_json,error_text,created_at,updated_at FROM gm_turns "
                           "WHERE conversation_id=? AND client_turn_key=?",
                           (conversation_id, client_turn_key)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="GM turn not found")
        delivery = conn.execute("SELECT acknowledged FROM gm_deliveries WHERE turn_id=?", (row["id"],)).fetchone()
    return {"turn_id": row["id"], "status": row["status"],
            "response": json.loads(row["response_json"]) if row["response_json"] else None,
            "error": row["error_text"], "delivery_acknowledged": bool(delivery["acknowledged"]) if delivery else False,
            "created_at": row["created_at"], "updated_at": row["updated_at"]}


@app.post("/api/gm/turns/{turn_id}/acknowledge")
async def acknowledge_gm_delivery(turn_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    with db_connect() as conn:
        cur = conn.execute("UPDATE gm_deliveries SET acknowledged=1 WHERE turn_id=?", (turn_id,))
        if cur.rowcount != 1:
            raise HTTPException(status_code=404, detail="GM delivery not found")
    return {"acknowledged": True, "turn_id": turn_id}


@app.get("/api/gm/context/{conversation_id}")
async def inspect_gm_context(conversation_id: str, include_prompt: bool = False,
                             authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    session = ensure_gm_session(conversation_id)
    with db_connect() as conn:
        user_row = conn.execute("SELECT id FROM messages WHERE conversation_id=? AND role='user' ORDER BY id DESC LIMIT 1",
                                (conversation_id,)).fetchone()
        through_id = int(user_row["id"]) if user_row else 0
        turn_row = conn.execute("SELECT status,request_json,response_json FROM gm_turns WHERE conversation_id=? ORDER BY created_at DESC LIMIT 1",
                                (conversation_id,)).fetchone()
    messages, history_has_older = _load_server_owned_history(conversation_id, through_id)
    assembled_messages, inspector = build_gm_context(conversation_id, messages, history_has_older=history_has_older)
    if include_prompt:
        turn_trace = None
        if turn_row:
            try:
                request_info = json.loads(turn_row["request_json"] or "{}")
                response_info = json.loads(turn_row["response_json"] or "{}")
                if int(request_info.get("through_message_id", -1)) == through_id:
                    turn_trace = response_info.get("trpg_runtime") or None
            except (TypeError, ValueError, json.JSONDecodeError):
                turn_trace = None
        no_upstream = bool(turn_trace and turn_trace.get("workflow_gate") and not turn_trace.get("upstream_calls"))
        inspector["prompt_messages"] = [] if no_upstream else [
            {"role": item.get("role"), "content": item.get("content", ""),
             "chars": len(str(item.get("content", "")))}
            for item in assembled_messages
        ]
        inspector["prompt_stage"] = ("后台工作流门禁已短路；本轮没有发送上游请求。" if no_upstream else
                                      "按最后一条用户消息重建的首轮上下文预览；历史状态变化可能影响重建结果，后续工具轮次还会附加工具返回。")
        inspector["configured_models"] = {"local_alias": HOST_MODEL, "upstream_model": UPSTREAM_MODEL}
        inspector["last_turn_status"] = turn_row["status"] if turn_row else None
        if turn_trace and turn_trace.get("workflow_gate"):
            inspector["workflow_gate"] = turn_trace["workflow_gate"]
        if turn_trace:
            inspector["last_turn_provider_usage"] = turn_trace.get("provider_usage", [])
            inspector["last_turn_provider_models"] = turn_trace.get("provider_models", [])
            inspector["last_turn_provider_requests"] = turn_trace.get("provider_requests", [])
            inspector["last_turn_tools"] = turn_trace.get("tool_calls", [])
        if "campaign_source_coverage" in turn_trace:
            inspector["last_turn_campaign_source_coverage"] = turn_trace["campaign_source_coverage"]
            if "first_text_ms" in turn_trace:
                inspector["last_turn_first_text_ms"] = turn_trace["first_text_ms"]
            if "l3_npc_batch" in turn_trace:
                inspector["last_turn_l3_npc_batch"] = turn_trace["l3_npc_batch"]
    inspector["event_count"] = 0
    with db_connect() as conn:
        inspector["event_count"] = conn.execute("SELECT COUNT(*) FROM gm_events WHERE session_id=?",
                                                  (session["id"],)).fetchone()[0]
    return inspector


@app.get("/v1/models")
async def models(authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    return {
        "object": "list",
        "data": [{"id": HOST_MODEL, "object": "model", "owned_by": "local-trpg-agent"}],
    }


def _load_server_owned_history(conversation_id: str, through_message_id: int) -> tuple[list[dict[str, Any]], bool]:
    """Read only the prompt's recent dialogue window, plus one row to detect older history."""
    with db_connect() as conn:
        rows = conn.execute(
            "SELECT id AS message_id,role,content,created_at FROM messages WHERE conversation_id=? AND id<=? "
            "AND role IN ('user','assistant') ORDER BY id DESC LIMIT ?",
            (conversation_id, through_message_id, GM_RECENT_MESSAGES + 1),
        ).fetchall()
    recent = [dict(row) for row in reversed(rows[:GM_RECENT_MESSAGES])]
    return recent, len(rows) > GM_RECENT_MESSAGES


def _claim_gm_turn(conversation_id: str, session_id: str, client_turn_key: str,
                   request_payload: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """Create or retrieve one durable turn. Returns (row, is_replay)."""
    stamp = now_iso()
    turn_id = uuid.uuid4().hex
    encoded = json.dumps(request_payload, ensure_ascii=False, separators=(",", ":"))
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if campaign_checks.awaiting_settlement(conn, session_id, _latest_gm_decision(conn, session_id)):
            completed = conn.execute(
                "SELECT 1 FROM gm_turns WHERE conversation_id=? AND client_turn_key=? AND status='completed'",
                (conversation_id, client_turn_key),
            ).fetchone()
            if not completed:
                raise HTTPException(409, "当前骰面已经保存，请先确认检定结算。")
        try:
            conn.execute("INSERT INTO gm_turns(id,conversation_id,session_id,client_turn_key,status,request_json,created_at,updated_at) "
                         "VALUES(?,?,?,?,?,?,?,?)",
                         (turn_id, conversation_id, session_id, client_turn_key, "processing", encoded, stamp, stamp))
            row = conn.execute("SELECT * FROM gm_turns WHERE id=?", (turn_id,)).fetchone()
            return dict(row), False
        except sqlite3.IntegrityError:
            row = conn.execute("SELECT * FROM gm_turns WHERE conversation_id=? AND client_turn_key=?",
                               (conversation_id, client_turn_key)).fetchone()
            if not row:
                raise
            if row["request_json"] != encoded:
                raise HTTPException(status_code=409, detail="client_turn_key was already used for different turn input")
            if row["status"] == "completed":
                return dict(row), True
            if row["status"] == "processing":
                raise HTTPException(status_code=409, detail="This GM turn is already processing; retry after it finishes")
            conn.execute("UPDATE gm_turns SET status='processing',error_text=NULL,updated_at=? WHERE id=?",
                         (stamp, row["id"]))
            refreshed = conn.execute("SELECT * FROM gm_turns WHERE id=?", (row["id"],)).fetchone()
            return dict(refreshed), False


def _complete_gm_turn(turn_id: str, conversation_id: str, session_id: str,
                      answer: str, trace: dict[str, Any], request_key: str) -> dict[str, Any]:
    stamp = now_iso()
    response = chat_response(answer, HOST_MODEL, "chatcmpl-" + uuid.uuid4().hex[:16])
    trace = {**trace, "turn_id": turn_id, "turn_status": "committed"}
    scene_update = trace.pop("_scene_update", None)
    decision = trace.pop("_gm_decision", None)
    session_handoff = trace.pop("_session_handoff", None)
    journal_entries = trace.pop("_journal_entries", None)
    queued_work = trace.pop("_background_work", None)
    simulation_change = trace.pop("_world_simulation", None)
    response["trpg_runtime"] = trace
    with db_connect() as conn:
        if scene_update or decision or session_handoff is not None or journal_entries or simulation_change:
            conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT status FROM gm_turns WHERE id=?", (turn_id,)).fetchone()
        if not row:
            raise RuntimeError("durable GM turn disappeared before commit")
        if row["status"] == "completed":
            existing = conn.execute("SELECT response_json FROM gm_turns WHERE id=?", (turn_id,)).fetchone()
            return json.loads(existing["response_json"])
        assistant_message_id = conn.execute(
            "INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
            (conversation_id, "assistant", answer, stamp),
        ).lastrowid
        revision_row = conn.execute("SELECT state_revision,state_json,binding_json FROM gm_sessions WHERE id=?",
                                    (session_id,)).fetchone()
        current_revision = int(revision_row["state_revision"]) if revision_row else 0
        state = get_session_state(dict(revision_row)) if revision_row else {}
        binding = json.loads(revision_row["binding_json"]) if revision_row else {}
        changes = {}
        simulation_reviews = (simulation_change or {}).get("review", [])
        elapsed_minutes = (simulation_change or {}).get("elapsed_minutes", 0)
        if simulation_reviews:
            snapshots, _ = _world_simulation_snapshots(binding, state)
            offered = world_simulation.available(conn, session_id, state, snapshots, handoff=True)
            try:
                world_simulation.validate_turn(simulation_change, offered, snapshots, answer,
                                               handoff=session_handoff is not None)
                world_simulation.finish_review(conn, session_id, offered, simulation_reviews)
            except ValueError as exc:
                raise HTTPException(409, "未来推论的依据或处理状态已变，请重新提交本轮。") from exc
            for review in simulation_reviews:
                if review["decision"] == "adopt":
                    item = offered[review["id"]]
                    candidate = item["candidate"]
                    causes = [key.removeprefix("campaign_world.events.") for key in candidate["evidence_ids"]
                              if key.startswith("campaign_world.events.")]
                    changes["inference." + review["id"]] = {
                        "kind": "npc_action" if candidate["actors"] else "world_event",
                        "description": candidate["event"], "actors": candidate["actors"], "causes": causes,
                        "thread": item["thread"], "observation": review.get("evidence"),
                    }
        if decision:
            previous = _latest_gm_decision(conn, session_id)
            if (current_revision != decision["expected_revision"]
                    or revision_row["binding_json"] != decision["binding_json"]
                    or (previous["id"] if previous else None) != decision["prior_decision_id"]):
                raise HTTPException(status_code=409, detail="本轮所依据的战役状态或上一轮决定已变化，请重试。")
        if session_handoff is not None:
            if (binding.get("status") != "active" or binding.get("campaign_id") != session_handoff["campaign_id"]
                    or current_revision != session_handoff["state_revision"]):
                raise HTTPException(status_code=409, detail="战役绑定已变化，请重新保存本场。")
        if scene_update:
            state = json.loads(revision_row["state_json"] or "{}")
            if (current_revision != scene_update["revision"] or revision_row["binding_json"] != scene_update["binding"]
                    or (state.get("campaign_play") or {}) != scene_update["before"]
                    or state.get(scene_continuity.STATE_KEY) != scene_update["locations_before"]):
                raise HTTPException(status_code=409, detail="战役绑定或当前场景已更新，请重试本轮。")
            if scene_update["after"] != scene_update["before"]:
                state["campaign_play"] = scene_update["after"]
                state[scene_continuity.STATE_KEY] = scene_update["locations_after"]
                current_revision += 1
                conn.execute("UPDATE gm_sessions SET state_json=?,state_revision=?,updated_at=? WHERE id=?",
                             (json.dumps(state, ensure_ascii=False), current_revision, stamp, session_id))
                conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                             "VALUES(?,?,?,?,?,?,?,?)", (session_id, "campaign_scene_changed", "gm", "confirmed_turn",
                             json.dumps({"before": scene_update["before"], "after": state["campaign_play"],
                                         "locations_before": scene_update["locations_before"],
                                         "locations_after": scene_update["locations_after"],
                                         "evidence": scene_update["evidence"], "turn_id": turn_id}, ensure_ascii=False),
                             current_revision, f"{request_key}:scene", stamp))
                trace["campaign_scene_changed"] = True
                if scene_continuity.location(scene_update["before"]) != scene_continuity.location(scene_update["after"]):
                    trace["campaign_location_changed"] = True
        if decision:
            if decision.get("npc_combat"):
                state = json.loads(revision_row["state_json"] or "{}") if not trace.get("campaign_scene_changed") else state
                before_resources = state["quick_resource_state"]
                combat_receipt = decision["npc_combat"]
                state["quick_resource_state"] = combat_receipt["resources"]
                current_revision += 1
                conn.execute("UPDATE gm_sessions SET state_json=?,state_revision=?,updated_at=? WHERE id=?",
                             (json.dumps(state, ensure_ascii=False), current_revision, stamp, session_id))
                for item in combat_receipt["results"]:
                    conn.execute(
                        "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                        "VALUES(?,?,?,?,?,?,?,?)",
                        (session_id, "system_operation", "runtime", "confirmed_turn",
                         json.dumps({"operation": "l3_combat", **item, "status": "committed",
                                     "message_id": assistant_message_id}, ensure_ascii=False),
                         current_revision, f"{request_key}:l3_combat:{item['step']}", stamp),
                    )
                resource_changes = session_cards.resource_changes(before_resources, state["quick_resource_state"])
                combat_event = {"quick_resources_before": before_resources, "turn_id": turn_id}
                if trace.get("campaign_scene_changed"):
                    combat_event["scene_before"] = {"campaign_play": scene_update["before"],
                                                    scene_continuity.STATE_KEY: scene_update["locations_before"]}
                conn.execute(
                    "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                    "VALUES(?,?,?,?,?,?,?,?)",
                    (session_id, "campaign_combat_changed", "runtime", "confirmed_turn",
                     json.dumps(combat_event, ensure_ascii=False),
                     current_revision, f"{request_key}:combat", stamp),
                )
                if resource_changes:
                    conn.execute(
                        "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                        "VALUES(?,?,?,?,?,?,?,?)",
                        (session_id, "system_applied", "runtime", "confirmed_turn",
                         json.dumps(session_cards.resource_event(assistant_message_id, resource_changes), ensure_ascii=False),
                         current_revision, f"{request_key}:l3_resources", stamp),
                    )
        actions = decision["outcome"]["actions"] if decision else []
        player_changes = {
            f"turn.{turn_id}.{item['action']}": {"kind": "player_action", "description": item["world_change"]}
            for item in actions if item["world_change"]
        }
        changes.update(player_changes)
        if changes or elapsed_minutes:
            if current_revision == revision_row["state_revision"]:
                current_revision += 1
            before = state.get(campaign_world.STATE_KEY)
            reason = "本轮已确认的世界变化"
            if changes:
                update = campaign_world.WorldUpdate.model_validate({"reason": reason, "events": changes})
                state[campaign_world.STATE_KEY] = campaign_world.apply_update(before, update)
            world_receipt = {"reason": reason, "initialized": before is None,
                             "previous_records": {"events": dict.fromkeys(changes)}}
            if elapsed_minutes:
                clock = world_simulation.TIME_KEY
                world_receipt["world_time_before"] = state.get(clock)
                state[clock] = state.get(clock, 0) + elapsed_minutes
            if trace.get("campaign_scene_changed"):
                world_receipt["scene_before"] = {"campaign_play": scene_update["before"],
                                                  scene_continuity.STATE_KEY: scene_update["locations_before"]}
            conn.execute("UPDATE gm_sessions SET state_json=?,state_revision=?,updated_at=? WHERE id=?",
                         (json.dumps(state, ensure_ascii=False), current_revision, stamp, session_id))
            conn.execute(
                "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (session_id, "campaign_world_changed", "gm", "confirmed_turn",
                 json.dumps(world_receipt, ensure_ascii=False), current_revision, f"{request_key}:world", stamp),
            )
            trace["campaign_world_updated"] = True
        if decision:
            for item in actions:
                if item["check"] and not (decision.get("confirmed_check") and item["action"] == 1):
                    check = gm_turn.Check.model_validate(item["check"])
                    conn.execute(
                        "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                        "VALUES(?,?,?,?,?,?,?,?)",
                        (session_id, "system_operation", "gm", "confirmed_turn",
                         json.dumps({"operation": check.name, "player_card": check.player_card(),
                                     "message_id": assistant_message_id}, ensure_ascii=False),
                         current_revision, f"{request_key}:check:{item['action']}", stamp),
                    )
            receipt = {key: decision[key] for key in ("plan", "outcome", "pending")}
            receipt["outcome"].pop("npc_memories", None)
            decision_id = conn.execute(
                "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (session_id, gm_turn.EVENT, "gm", "model_adjudication", json.dumps(receipt, ensure_ascii=False),
                 current_revision, f"{request_key}:decision", stamp),
            ).lastrowid
            if decision.get("npc_memories"):
                npc_memory.commit(conn, session_id, decision["npc_memories"], decision_id,
                                  assistant_message_id, current_revision, stamp)
            trace["gm_turn_status"] = decision["outcome"]["wait"] or "resolved"
        if session_handoff is not None:
            conn.execute(
                "INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (session_id, "campaign_session_saved", "gm", "confirmed_turn",
                 json.dumps({**session_handoff, "state_revision": current_revision,
                             "scene": state.get("campaign_play"), "turn_id": turn_id,
                             "message_id": assistant_message_id}, ensure_ascii=False),
                 current_revision, f"{request_key}:session_saved", stamp),
            )
            trace["session_saved"] = True
        if decision and (player_changes or elapsed_minutes or (simulation_change or {}).get("request")):
            snapshots, automatic = _world_simulation_snapshots(binding, state)
            manual = (simulation_change or {}).get("request")
            minute = state.get(world_simulation.TIME_KEY, 0)
            trigger = " ".join(item["description"] for item in player_changes.values())
            for identifier, item in snapshots.items():
                thread = item["thread"]
                if identifier == manual or (automatic and thread.automatic and (
                        elapsed_minutes or world_simulation.matches_trigger(thread, trigger))):
                    world_simulation.enqueue(conn, session_id, identifier, item["basis"], minute,
                                             manual=identifier == manual)
        if journal_entries and revision_row:
            binding = json.loads(revision_row["binding_json"])
            if binding.get("status") == "active" and binding.get("campaign_id"):
                count = campaign_journal.commit(
                    conn, session_id, binding["campaign_id"], journal_entries, answer,
                    assistant_message_id, current_revision, request_key, stamp,
                )
                if count:
                    trace["campaign_journal_items"] = count
        if queued_work:
            background_work.enqueue(conn, session_id, revision_row["binding_json"], queued_work)
            trace["background_job_id"] = queued_work["id"]
        conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                     "VALUES(?,?,?,?,?,?,?,?)",
                     (session_id, "assistant_narration", "gm", "model_output",
                      json.dumps({"content": answer[:12000], "orchestration": trace}, ensure_ascii=False),
                      current_revision, f"{request_key}:assistant_narration", stamp))
        conn.execute("INSERT OR REPLACE INTO gm_deliveries(turn_id,response_text,acknowledged,created_at) VALUES(?,?,0,?)",
                     (turn_id, answer, stamp))
        encoded = json.dumps(response, ensure_ascii=False, separators=(",", ":"))
        conn.execute("UPDATE gm_turns SET status='completed',response_json=?,updated_at=? WHERE id=?",
                     (encoded, stamp, turn_id))
        conn.execute("UPDATE conversations SET updated_at=? WHERE id=?", (stamp, conversation_id))
    try:
        update_deterministic_summary(conversation_id, session_id, assistant_message_id)
    except Exception:
        log.exception("gm_history_summary_update_failed")
    if GM_RETRIEVAL_ASSIST:
        try:
            _queue_retrieval_preparation(session_id, answer, trace)
        except Exception as exc:
            log.debug("gm_retrieval_enqueue_skipped error_type=%s", type(exc).__name__)
    return response


_ROLL_NARRATOR = roll_narration.RollNarrator(
    lambda: db_connect(), _claim_gm_turn, _complete_gm_turn,
    lambda *args: _stream_upstream_json(*args),
    lambda: (UPSTREAM_BASE_URL, UPSTREAM_API_KEY, UPSTREAM_API_MODE, UPSTREAM_MODEL, GM_REASONING_EFFORT)
    if UPSTREAM_BASE_URL and UPSTREAM_API_KEY else None,
    now_iso,
)
app.include_router(roll_choices.create_router(
    check_local_auth, lambda: db_connect(), _execute_daggerheart_operation,
    _load_daggerheart_runtime_module, _ROLL_NARRATOR,
))


@app.post("/v1/chat/completions")
async def chat_completions(request: Request, authorization: str | None = Header(default=None), x_trpg_gm_mode: str | None = Header(default=None)):
    request_started = time.perf_counter()
    check_local_auth(authorization)
    body = await request.json()
    original_messages = body.get("messages")
    gm_mode = (x_trpg_gm_mode or "").lower() in ("1", "true", "yes", "on")
    conversation_id = str(body.get("conversation_id") or "").strip()
    if conversation_id:
        with db_connect() as conn:
            row = conn.execute(
                "SELECT json_extract(binding_json, '$.conversation_purpose') AS purpose "
                "FROM gm_sessions WHERE conversation_id=?", (conversation_id,),
            ).fetchone()
        if row and row["purpose"] in ("free", "campaign", "prep"):
            gm_mode = row["purpose"] != "free"
    if not gm_mode:
        require_upstream()
    if not isinstance(original_messages, list) or (not original_messages and not gm_mode):
        raise HTTPException(status_code=400, detail="messages must be a non-empty array outside GM mode")
    if body.get("tools") or body.get("functions"):
        raise HTTPException(status_code=400, detail="Client-defined tools are not accepted; GM runtime owns its registered tools")
    gm_inspector = None
    session_id = None
    messages = original_messages
    if gm_mode:
        if not conversation_id:
            raise HTTPException(status_code=400, detail="GM mode requires conversation_id to bind a session")
        session = ensure_gm_session(conversation_id)
        session_id = session["id"]
        supplied_key = (request.headers.get("x-client-turn-key") or body.get("client_turn_key") or "").strip()
        # Compatibility fallback: use the latest persisted user-message ID, never a hash
        # of the browser's untrusted message array.
        with db_connect() as conn:
            if supplied_key:
                user_row = conn.execute("SELECT id FROM messages WHERE conversation_id=? AND role='user' ORDER BY id DESC LIMIT 1",
                                        (conversation_id,)).fetchone()
                if not user_row:
                    raise HTTPException(status_code=409, detail="Persist the user message before starting a GM turn")
                client_turn_key = supplied_key
                through_message_id = int(user_row["id"])
            else:
                user_row = conn.execute("SELECT id FROM messages WHERE conversation_id=? AND role='user' ORDER BY id DESC LIMIT 1",
                                        (conversation_id,)).fetchone()
                if not user_row:
                    raise HTTPException(status_code=409, detail="No persisted user message found for this GM turn")
                through_message_id = int(user_row["id"])
                client_turn_key = f"message:{through_message_id}"
        server_history, history_has_older = _load_server_owned_history(conversation_id, through_message_id)
        if not server_history or server_history[-1]["role"] != "user":
            raise HTTPException(status_code=409, detail="The latest persisted message is not a user turn")
        if not _is_simple_preflight_request(_last_user_message_text(server_history)):
            require_upstream()
        context_started = time.perf_counter()
        messages, gm_inspector = build_gm_context(
            conversation_id, server_history, history_has_older=history_has_older,
            include_combat_dispatch=GM_L3_LEAN_FIRST_REQUEST,
        )
        context_build_ms = round((time.perf_counter() - context_started) * 1000, 2)
        request_key = f"{conversation_id}:{client_turn_key}"
        turn, replay = _claim_gm_turn(conversation_id, session_id, client_turn_key,
                                      {"through_message_id": through_message_id, "gm_mode": True})
        if replay:
            cached = json.loads(turn["response_json"])
            answer = cached["choices"][0]["message"]["content"]
            trace = cached.get("trpg_runtime", {})
            result = cached
        else:
            last_user = server_history[-1]
            append_gm_event(session_id, "player_input", "player", "conversation_message",
                            {"content": str(last_user.get("content", ""))[:12000]}, int(gm_inspector["state_revision"]),
                            idempotency_key=f"{request_key}:player_input")
    request_id = "chatcmpl-" + uuid.uuid4().hex[:16]
    started = time.perf_counter()
    if gm_mode and session_id:
        diagnostic_queue = getattr(request.app.state, "gm_diagnostics", None)
        turn_diagnostic = None
        if diagnostic_queue is not None:
            session_test_mode = session["mode"] in ("sandbox", "daggerheart_test") and (
                json.loads(session["binding_json"]).get("test_mode") is True
            )
            detailed = request.app.state.gm_diagnostics_detailed or session_test_mode
            turn_diagnostic = diagnostics.TurnDiagnostics(
                diagnostic_queue, turn["id"], request_id, request_started,
                context_build_ms=context_build_ms, stream=bool(body.get("stream", False)), detailed=detailed)
            if replay:
                turn_diagnostic.event("gm_turn_replayed", elapsed_ms=diagnostics.elapsed_ms(request_started))
            elif detailed:
                turn_diagnostic.event("gm_turn_started")
        if not body.get("stream", False):
            if not replay:
                diagnostic_stage = "orchestration"
                try:
                    orchestration_started = time.perf_counter()
                    answer, trace = await run_gm_orchestration(messages, session_id, request_key,
                                                               conversation_id=conversation_id, original_history=server_history,
                                                                context_inspector=gm_inspector,
                                                                history_through_message_id=through_message_id,
                                                                request_started=request_started)
                    orchestration_ms = round((time.perf_counter() - orchestration_started) * 1000, 2)
                    trace = {**trace, "context_build_ms": context_build_ms,
                             "orchestration_ms": orchestration_ms,
                             "request_total_ms": round((time.perf_counter() - request_started) * 1000, 2),
                             "input_message_count": len(server_history),
                             "assembled_input_chars": trace.get("assembled_input_chars", sum(len(str(m.get("content", ""))) for m in messages)),
                             "context_refresh_ms": trace.get("context_refresh_ms", 0),
                             "delivery_mode": "buffered_after_generation"}
                    if turn_diagnostic:
                        diagnostic_stage = "save"
                        save_started = time.perf_counter()
                    result = _complete_gm_turn(turn["id"], conversation_id, session_id, answer, trace, request_key)
                except Exception as exc:
                    if turn_diagnostic:
                        turn_diagnostic.failed(exc, diagnostic_stage)
                    with db_connect() as conn:
                        conn.execute("UPDATE gm_turns SET status='failed_retryable',error_text=?,updated_at=? WHERE id=?",
                                     (str(exc)[:1500], now_iso(), turn["id"]))
                    log.exception("gm_orchestration_error")
                    if isinstance(exc, HTTPException):
                        raise
                    raise HTTPException(status_code=502, detail=f"GM orchestration failed: {str(exc)[:1500]}") from exc
                if turn_diagnostic:
                    turn_diagnostic.completed(trace, save_started)
            return JSONResponse(result)

        if replay:
            answer = result["choices"][0]["message"]["content"]
            trace = result.get("trpg_runtime", {})
            async def replay_stream():
                yield "data: " + json.dumps(sse_chunk("", HOST_MODEL, request_id, role=True), ensure_ascii=False) + "\n\n"
                for offset in range(0, len(answer), 48):
                    yield "data: " + json.dumps(sse_chunk(answer[offset:offset+48], HOST_MODEL, request_id), ensure_ascii=False) + "\n\n"
                yield "data: " + json.dumps(sse_chunk("", HOST_MODEL, request_id, finish_reason="stop"), ensure_ascii=False) + "\n\n"
                yield "data: [DONE]\n\n"
            return StreamingResponse(replay_stream(), media_type="text/event-stream", headers={
                "Cache-Control": "no-cache", "X-Accel-Buffering": "no",
                "X-TRPG-Turn-ID": str(trace.get("turn_id", "")),
            })

        event_queue: asyncio.Queue = asyncio.Queue()
        first_text_ms = None
        streamed_chars = 0

        async def enqueue_delta(delta: str):
            nonlocal first_text_ms, streamed_chars
            if first_text_ms is None and delta.strip():
                first_text_ms = round((time.perf_counter() - request_started) * 1000, 2)
            streamed_chars += len(delta)
            await event_queue.put(("delta", delta))

        async def gm_stream():
            yield "data: " + json.dumps(sse_chunk("", HOST_MODEL, request_id, role=True), ensure_ascii=False) + "\n\n"
            async def produce_turn():
                diagnostic_stage = "orchestration"
                try:
                    orchestration_started = time.perf_counter()
                    answer, trace = await run_gm_orchestration(messages, session_id, request_key, stream_callback=enqueue_delta,
                                                                          conversation_id=conversation_id, original_history=server_history,
                                                                           context_inspector=gm_inspector,
                                                                           history_through_message_id=through_message_id,
                                                                           request_started=request_started)
                    orchestration_ms = round((time.perf_counter() - orchestration_started) * 1000, 2)
                    trace = {**trace, "context_build_ms": context_build_ms,
                             "orchestration_ms": orchestration_ms,
                             "request_total_ms": round((time.perf_counter() - request_started) * 1000, 2),
                             "input_message_count": len(server_history),
                             "assembled_input_chars": trace.get("assembled_input_chars", sum(len(str(m.get("content", ""))) for m in messages)),
                             "context_refresh_ms": trace.get("context_refresh_ms", 0),
                             "first_text_ms": first_text_ms,
                             "delivery_mode": ("buffered_until_commit" if "_gm_decision" in trace else
                                               "buffered_until_session_commit" if "_session_handoff" in trace else
                                               "buffered_until_scene_commit" if "_scene_update" in trace else
                                               "stream_during_final_round")}
                    if turn_diagnostic:
                        diagnostic_stage = "save"
                        save_started = time.perf_counter()
                    result = _complete_gm_turn(turn["id"], conversation_id, session_id, answer, trace, request_key)
                    if result["trpg_runtime"].get("session_saved") or "_scene_update" in trace or "_gm_decision" in trace:
                        await enqueue_delta(answer[streamed_chars:])
                    log.info("gm_request_ok rounds=%s tool_calls=%s elapsed=%.3f replay=False", trace.get("rounds"), len(trace.get("tool_calls", [])), time.perf_counter()-started)
                except Exception as exc:
                    if turn_diagnostic:
                        turn_diagnostic.failed(exc, diagnostic_stage)
                    with db_connect() as conn:
                        conn.execute("UPDATE gm_turns SET status='failed_retryable',error_text=?,updated_at=? WHERE id=?",
                                     (str(exc)[:1500], now_iso(), turn["id"]))
                    log.exception("gm_orchestration_error")
                    await event_queue.put(("error", str(exc)[:1500]))
                else:
                    if turn_diagnostic:
                        turn_diagnostic.completed(trace, save_started, first_text_ms)
                finally:
                    await event_queue.put(("end", None))

            asyncio.create_task(produce_turn())
            while True:
                kind, value = await event_queue.get()
                if kind == "delta":
                    yield "data: " + json.dumps(sse_chunk(value, HOST_MODEL, request_id), ensure_ascii=False) + "\n\n"
                elif kind == "error":
                    yield "data: " + json.dumps({"error": {"message": value, "type": "upstream_error"}}, ensure_ascii=False) + "\n\n"
                elif kind == "end":
                    break
            yield "data: " + json.dumps(sse_chunk("", HOST_MODEL, request_id, finish_reason="stop"), ensure_ascii=False) + "\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(gm_stream(), media_type="text/event-stream", headers={
            "Cache-Control": "no-cache", "X-Accel-Buffering": "no",
            "X-TRPG-Turn-ID": str(turn["id"]),
        })

    # Non-GM chat remains a direct pass-through and does not use GM tools or state.
    upstream_headers = {"Authorization": f"Bearer {UPSTREAM_API_KEY}", "Content-Type": "application/json"}
    timeout = httpx.Timeout(REQUEST_TIMEOUT, connect=20.0)
    if UPSTREAM_API_MODE == "responses":
        upstream_url = f"{UPSTREAM_BASE_URL}/responses"
        upstream_body = {"model": UPSTREAM_MODEL, "input": responses_input(messages), "store": False, "stream": bool(body.get("stream", False))}
    else:
        upstream_url = f"{UPSTREAM_BASE_URL}/chat/completions"
        upstream_body = dict(body)
        upstream_body["model"] = UPSTREAM_MODEL
        upstream_body["stream"] = bool(body.get("stream", False))
    if not body.get("stream", False):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(upstream_url, headers=upstream_headers, json=upstream_body)
            if response.status_code >= 400:
                return JSONResponse(status_code=response.status_code, content={"error": {"message": response.text[:2000], "type": "upstream_error"}})
            payload = response.json()
            if UPSTREAM_API_MODE == "responses":
                return JSONResponse(chat_response(extract_response_text(payload), HOST_MODEL, request_id))
            payload["model"] = HOST_MODEL
            return JSONResponse(payload)
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Upstream network error: {type(exc).__name__}")

    async def passthrough_stream():
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                async with client.stream("POST", upstream_url, headers=upstream_headers, json=upstream_body) as response:
                    if response.status_code >= 400:
                        err = (await response.aread()).decode("utf-8", errors="replace")
                        yield "data: " + json.dumps({"error": {"message": err[:2000], "type": "upstream_error"}}, ensure_ascii=False) + "\n\n"
                        yield "data: [DONE]\n\n"
                        return
                    async for line in response.aiter_lines():
                        if line.startswith("data:"):
                            data = line[5:].strip()
                            if data == "[DONE]":
                                continue
                            try:
                                obj = json.loads(data)
                                if UPSTREAM_API_MODE == "chat_completions":
                                    obj["model"] = HOST_MODEL
                                    yield "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"
                                else:
                                    if obj.get("type") == "response.output_text.delta":
                                        yield "data: " + json.dumps(sse_chunk(obj.get("delta", ""), HOST_MODEL, request_id), ensure_ascii=False) + "\n\n"
                            except json.JSONDecodeError:
                                continue
            yield "data: [DONE]\n\n"
        except httpx.HTTPError as exc:
            yield "data: " + json.dumps({"error": {"message": f"Upstream network error: {type(exc).__name__}", "type": "upstream_error"}}) + "\n\n"
            yield "data: [DONE]\n\n"
    return StreamingResponse(passthrough_stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


