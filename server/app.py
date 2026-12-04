import json
import asyncio
import base64
import logging
import hashlib
import importlib
import os
import re
import sqlite3
import sys
import threading
from pathlib import Path
from contextlib import contextmanager
import time
import uuid
from typing import Any

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse

APP_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(APP_ROOT / ".env")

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
GM_CONTEXT_MAX_CHARS = int(os.getenv("GM_CONTEXT_MAX_CHARS", "48000"))
GM_GM_SOURCE_MAX_CHARS = int(os.getenv("GM_GM_SOURCE_MAX_CHARS", "23000"))
GM_CAMPAIGN_CONTEXT_MAX_CHARS = int(os.getenv("GM_CAMPAIGN_CONTEXT_MAX_CHARS", "14000"))
GM_RECENT_CONTEXT_MAX_CHARS = int(os.getenv("GM_RECENT_CONTEXT_MAX_CHARS", "6000"))
GM_TOOL_OUTPUT_MAX_CHARS = int(os.getenv("GM_TOOL_OUTPUT_MAX_CHARS", "12000"))
GM_GITHUB_REPOSITORY = os.getenv("GM_GITHUB_REPOSITORY", "zzhhaannggddii22-hash/Trpg-gm-workbench").strip()
GM_GITHUB_REF = os.getenv("GM_GITHUB_REF", "main").strip()
GM_GITHUB_TOKEN = os.getenv("GM_GITHUB_TOKEN", "").strip()
GM_KNOWLEDGE_MAX_FILES = max(100, min(10000, int(os.getenv("GM_KNOWLEDGE_MAX_FILES", "4000"))))
GM_REMOTE_TREE_CACHE = None
GM_REMOTE_FILE_CACHE: dict[str, str] = {}
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "180"))
GM_TOOL_MAX_ROUNDS = max(1, min(8, int(os.getenv("GM_TOOL_MAX_ROUNDS", "6"))))
GM_PREFLIGHT_TOOL_MAX_ROUNDS = max(1, min(20, int(os.getenv("GM_PREFLIGHT_TOOL_MAX_ROUNDS", "16"))))
GM_PREFLIGHT_TOOL_OUTPUT_MAX_CHARS = max(12000, min(60000, int(os.getenv("GM_PREFLIGHT_TOOL_OUTPUT_MAX_CHARS", "32000"))))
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

app = FastAPI(title=APP_NAME, version="0.8.16-dev")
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
        conn.execute("""CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL,
            role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL,
            FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS gm_sessions (
            id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL UNIQUE,
            mode TEXT NOT NULL DEFAULT 'sandbox', binding_json TEXT NOT NULL DEFAULT '{}',
            scene_anchor TEXT NOT NULL DEFAULT '', state_json TEXT NOT NULL DEFAULT '{}',
            state_revision INTEGER NOT NULL DEFAULT 0, summary_text TEXT NOT NULL DEFAULT '',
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
        receipt_columns = {row["name"] for row in conn.execute("PRAGMA table_info(gm_operation_receipts)").fetchall()}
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


def _read_daggerheart_context_sources() -> tuple[str, list[dict[str, Any]]]:
    global DAGGERHEART_CONTEXT_CACHE_SIGNATURE, DAGGERHEART_CONTEXT_CACHE_VALUE
    paths = [GM_WORKBENCH_PATH / relative for relative in DAGGERHEART_CONTEXT_FILES.values()]
    missing = [relative for relative, path in zip(DAGGERHEART_CONTEXT_FILES.values(), paths) if not path.is_file()]
    if missing:
        raise HTTPException(status_code=503, detail="Daggerheart 权威规则文件缺失：" + ", ".join(missing))
    signature = tuple((str(path.resolve()), path.stat().st_mtime_ns, path.stat().st_size) for path in paths)
    if signature == DAGGERHEART_CONTEXT_CACHE_SIGNATURE and DAGGERHEART_CONTEXT_CACHE_VALUE is not None:
        return DAGGERHEART_CONTEXT_CACHE_VALUE
    sections = []
    sources = []
    for (label, relative), path in zip(DAGGERHEART_CONTEXT_FILES.items(), paths):
        raw = path.read_text(encoding="utf-8")
        revision = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        sections.append(f"===== {label} | {relative} | SHA256 {revision} =====\n{raw}")
        sources.append({"name": label, "path": relative, "revision": revision, "chars": len(raw)})
    value = ("\n\n".join(sections), sources)
    DAGGERHEART_CONTEXT_CACHE_SIGNATURE = signature
    DAGGERHEART_CONTEXT_CACHE_VALUE = value
    return value


CAMPAIGN_ENTRY_FILES = ("README.md", "CAMPAIGN_STATE.md", "PREFLIGHT.md", "PC_CANGFA.md")
CAMPAIGN_DOC_SUFFIXES = {".md", ".txt", ".yaml", ".yml", ".json"}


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


def _discover_campaigns() -> list[dict[str, Any]]:
    root = _campaign_root()
    if not root.is_dir():
        return []
    campaigns = []
    for folder in sorted(root.iterdir()):
        if not folder.is_dir() or folder.name.startswith("."):
            continue
        readme = folder / "README.md"
        if not readme.is_file():
            continue
        try:
            raw = readme.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        title = next((line.lstrip("# ").strip() for line in raw.splitlines() if line.startswith("#")), folder.name)
        files = [str(x.relative_to(root.parent)).replace("\\", "/") for x in folder.rglob("*")
                 if x.is_file() and x.suffix.lower() in CAMPAIGN_DOC_SUFFIXES
                 and not any(part.startswith(".") or part in {".git", "__pycache__"} for part in x.parts)]
        campaigns.append({"id": folder.name, "title": title, "path": f"Campaigns/{folder.name}",
                          "file_count": len(files), "files": files[:80]})
    return campaigns


def _load_campaign_bundle(campaign_id: str) -> tuple[str, list[dict[str, Any]]]:
    if not campaign_id or "/" in campaign_id or "\\" in campaign_id or campaign_id in {".", ".."}:
        raise HTTPException(status_code=400, detail="Invalid campaign id")
    campaign_root = _campaign_root().resolve()
    workbench_root = campaign_root.parent
    folder = (campaign_root / campaign_id).resolve()
    if not folder.is_relative_to(campaign_root) or not folder.is_dir():
        raise HTTPException(status_code=404, detail="Campaign not found in local Workbench")
    # Only README and CAMPAIGN_STATE are preloaded. GM-only and all other campaign
    # sources remain unopened until a targeted read_campaign_source call.
    entry_paths = {"README.md", "CAMPAIGN_STATE.md"}
    files = [x for x in folder.rglob("*") if x.is_file() and x.suffix.lower() in CAMPAIGN_DOC_SUFFIXES
             and not any(part.startswith(".") or part in {".git", "__pycache__"} for part in x.parts)]
    files.sort(key=lambda x: (0 if str(x.relative_to(folder)).replace("\\", "/") in entry_paths else 1, str(x)))
    sections, sources, total = [], [], 0
    per_file_budget = 5000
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
        remaining = min(per_file_budget, GM_CAMPAIGN_CONTEXT_MAX_CHARS - total)
        if remaining <= 0:
            sources.append({"path": rel, "loaded": False, "reason": "Campaign 入口资料预算已用完"})
            continue
        chosen = raw if len(raw) <= remaining else raw[:remaining] + "\n\n[Campaign 入口资料预算截断；完整文件仍可按需读取。]"
        sections.append(f"===== CAMPAIGN SOURCE: {rel} | SHA256 {digest} =====\n{chosen}")
        sources.append({"path": rel, "loaded": True, "chars": len(chosen),
                        "revision": digest, "truncated": len(chosen) < len(raw)})
        total += len(chosen)
    if not any(x["loaded"] and x["path"].endswith("/README.md") for x in sources):
        raise HTTPException(status_code=503, detail="Campaign README.md is missing or unreadable")
    return "\n\n".join(sections), sources

def build_gm_context(conversation_id: str, messages: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    _resolve_workbench_path()
    session = ensure_gm_session(conversation_id)
    bundle, sources = _read_gm_sources()
    binding = json.loads(session["binding_json"] or "{}")
    state = get_session_state(session)
    system_scope = "GM Sandbox（测试桌）。本次没有绑定正式 Campaign、规则系统或模组。"
    if session["mode"] == "campaign" and binding.get("campaign_id"):
        campaign_bundle, campaign_sources = _load_campaign_bundle(binding["campaign_id"])
        bundle += "\n\n===== 当前正式 Campaign 权威资料（只读）=====\n" + campaign_bundle
        sources += [{"name": x["path"], "path": x["path"], "chars": x.get("chars", 0),
                     "source": "local", "revision": x.get("revision"), "loaded": x.get("loaded", False)}
                    for x in campaign_sources]
        campaign_status = binding.get("status", "preparation")
        last_user_text = _last_user_message_text(messages)
        opening_request = _explicit_start_authorized(messages) or (
            campaign_status == "active" and _is_opening_restart_request(last_user_text)
        )
        if opening_request:
            try:
                opening_path, opening_text, opening_sha256 = _load_campaign_opening_brief(binding["campaign_id"])
            except Exception as exc:
                raise HTTPException(status_code=503, detail=f"Canonical Campaign opening source could not be loaded; no upstream request was sent: {exc}") from exc
            opening_section = (
                f"\n\n===== 本轮正式开场主持资料（GM ONLY；仅供当前主持，不得原文展示） | {opening_path} | SHA256 {opening_sha256} =====\n"
                + opening_text
            )
            campaign_bundle += opening_section
            bundle += opening_section
            campaign_sources.append({"name": opening_path, "path": opening_path, "chars": len(opening_text),
                                     "source": "local", "revision": opening_sha256, "loaded": True,
                                     "load_reason": "explicit_start_or_opening_restart"})
        if campaign_status == "active" and state.get("quick_resource_state"):
            phase_instruction = "Session 已通过显式开场授权并初始化活动 Quick Resource State；从当前场景继续，普通游玩不重复 Preflight。"
        else:
            phase_instruction = "当前处于 PREPARATION，尚未正式开场；完成必要 Preflight 后，只有玩家明确说‘开始’才初始化活动资源并进入场景。"
        system_scope = (f"正式战役：{binding.get('campaign_title', binding['campaign_id'])}。\n"
                        "Campaign 文件只读；活动 Quick Resource State 仅写入当前 GM Session。\n" + phase_instruction + "\n"
                        "必须以当前战役文件和当前人物卡为事实依据；GM_ONLY 文件仅供主持，不得向玩家泄露其中的秘密或原文。"
                        "其他战役、草稿、旧版本不能覆盖当前战役 CANON。")
    if session["mode"] == "daggerheart_test" and binding.get("system_id") == "daggerheart":
        system_bundle, system_sources = _read_daggerheart_context_sources()
        bundle += "\n\n===== 已绑定系统权威资料 =====\n" + system_bundle
        sources += system_sources
        system_scope = ("Daggerheart /《匕首之心》Core Set，中文版 1.3；Hope & Fear 扩展关闭。"
                        "当前仅为隔离的合成测试桌，不是正式 Campaign，不得引用或修改正式人物卡与战役 CANON。"
                        "遵循已装配的 Daggerheart 规则流程与快速路径；普通检定默认不调用 Python Runtime，"
                        "仅在明确 Runtime 例外时由服务端适配器执行。测试人物 test_pc 是合成夹具，不代表真实人物。")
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
    context_state = {
        "session_id": session["id"], "mode": session["mode"],
        "binding": binding,
        "campaign_status": binding.get("status") if session["mode"] == "campaign" else None,
        "scene_anchor": session["scene_anchor"], "state": state,
        "system_state": system_state_projection,
        "state_revision": session["state_revision"],
        "summary": session["summary_text"],
    }
    system_prompt = (
        "你正在以 TRPG GM 身份运行。以下仓库文件是本次已装配的通用 GM 权威规范。"
        "必须实际遵循其中的主持原则、玩家能动性、事实边界、人物主体性和现场叙事要求。"
        "不要向玩家播报内部流程或文件读取过程。普通互动自然回应；不要把游戏变成检查表、任务清单或机械问答。"
        "\n\n当前运行范围：" + system_scope + "\n"
        "不得假称已完成正式战役 Preflight，也不得凭空猜测具体系统机制、战役事实、人物卡或模组内容。"
        "每轮开始先依据注入的服务端 Session 状态判断当前模式。若 mode=campaign，绝不可称当前为 Sandbox；"
        "用户要求开团、恢复或继续 Preflight 时，调用 inspect_campaign_preflight 一次性核验；已有本次核验结果且来源未变时复用，不在普通游玩每轮重跑。只有报告缺项或冲突时才读取对应原文。"
        "需要进一步核实绑定时再调用 inspect_campaign_binding；"
        "Preflight 必须主动完成所有可只读核验；若工具结果被截断，缩小读取范围或使用 offset 分段继续，不能把一次截断当作失败终点。"
        "inspect_campaign_preflight 已结构化返回检查点；除非 JSON 解析失败，不得再用 read_campaign_source 读取整个 campaign.json。"
        "伙伴未列入跨会话检查点不等于无法初始化；若 Manifest 定义了独立 Runtime ID，明确开始时由 initialize_campaign_quick_state 在当前 Session 建立独立资源绑定。"
        '“开始”只授权进入场景，不是继续 Preflight 核验的触发条件；用户明确开始且 Preflight 通过后，调用 initialize_campaign_quick_state，再呈现场景。该工具由服务端校验本轮是否为明确开始。用户要求自行排查时，继续当前可执行的只读核验；不得让玩家重复授权。”'
        "正式战役资料需要展开时，优先调用 read_campaign_source 读取当前绑定目录中的对应文件。"
        "开始或重开正式场景时，必须使用本轮服务器装配的 GM_ONLY 开场原文作为场景事实依据；不得只凭场景标题、概览或聊天历史即兴替换人物、位置、事故或因果。"
        "开场被玩家否定并明确要求重开时，将之前未获玩家接受的主持旁白视为非 CANON，只按已装配的同一开场资料重述一次；不得连续生成不同版本，不得在没有玩家行动时擅自新增角色或线索。已初始化的 Quick Resource State 不要重复初始化；若玩家已经采取场景内行动，不得自行回滚状态。"
        "显示 Daggerheart 资源时，hp_marked 与 armor_slots_marked 表示已标记格数；例如生命 0/6 格已标记应解释为 6 格未标记，不得写成‘生命值为 0/6’造成当前生命归零的歧义。"
        "当用户询问知识库、规则、战役、人物或模组资料时，应主动调用 search_knowledge 检索相关来源；"
        "回答时区分检索摘录、当前会话事实与正式 CANON，不得把其他战役、草稿或旧版本冒充当前战役事实。"
        "若检索无结果或来源不足，明确说明没有找到，不要立即要求用户手动粘贴整份资料。"
        "不得将训练创作或即兴补充冒充正式 CANON。\n"
        "如果需要改变本地 Sandbox 状态，只能提交待玩家批准的状态提案；提案待处理期间不得把变化描述为已经发生。只有收到明确批准并由 Runtime 应用后，才可将其视为已记录状态。\n\n"
        "以下为本次读取的原始规范节选，保留其原始措辞与优先级：\n" + bundle +
        "\n\n===== 当前 GM Session 状态（以服务端绑定记录为准）=====\n" +
        json.dumps(context_state, ensure_ascii=False)
    )
    normalized = responses_input(messages)
    # Keep the latest dialogue intact. Older turns are represented only by an explicitly
    # non-authoritative deterministic excerpt until a verified summarizer is available.
    recent = []
    recent_chars = 0
    for item in reversed(normalized[-GM_RECENT_MESSAGES:]):
        item_chars = len(str(item.get("content", "")))
        if recent and recent_chars + item_chars > GM_RECENT_CONTEXT_MAX_CHARS:
            break
        if not recent and item_chars > GM_RECENT_CONTEXT_MAX_CHARS:
            item = {**item, "content": str(item.get("content", ""))[-GM_RECENT_CONTEXT_MAX_CHARS:]}
            item_chars = len(item["content"])
        recent.append(item)
        recent_chars += item_chars
    recent.reverse()
    if session.get("summary_text"):
        summary = session["summary_text"][-3000:]
        system_prompt += "\\n\\n===== 旧历史摘要（压缩索引，非权威事实来源）=====\\n" + summary
    fixed_chars = len(system_prompt)
    recent_chars = sum(len(str(m.get("content", ""))) for m in recent)
    assembled_chars = fixed_chars + recent_chars
    if assembled_chars > GM_CONTEXT_MAX_CHARS:
        raise HTTPException(status_code=503, detail=(
            f"GM 上下文预算保护触发：system={fixed_chars} chars，recent={recent_chars} chars，"
            f"total={assembled_chars} chars，limit={GM_CONTEXT_MAX_CHARS}。未向上游发送请求。"
        ))
    result = [{"role": "system", "content": system_prompt}] + recent
    inspector = {
        "conversation_id": conversation_id, "session_id": session["id"], "mode": session["mode"],
        "state_revision": session["state_revision"], "scene_anchor": session["scene_anchor"],
        "summary_present": bool(session["summary_text"]),
        "sources": sources, "source_chars": sum(x["chars"] for x in sources),
        "recent_message_count": len(recent),
        "available_message_count": len(messages),
        "recent_message_chars": recent_chars,
        "assembled_prompt_chars": assembled_chars,
        "context_budget": {"total_chars": GM_CONTEXT_MAX_CHARS,
                           "gm_sources_chars": GM_GM_SOURCE_MAX_CHARS,
                           "campaign_chars": GM_CAMPAIGN_CONTEXT_MAX_CHARS,
                           "recent_chars": GM_RECENT_CONTEXT_MAX_CHARS},
        "history_truncated": len(normalized) > len(recent),
        "summary_kind": "deterministic_excerpt_not_canon" if session.get("summary_text") else None,
        "assembled_at": now_iso(),
    }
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



GM_CACHE_SIGNATURE = None
GM_CACHE_VALUE = None
DAGGERHEART_CONTEXT_CACHE_SIGNATURE = None
DAGGERHEART_CONTEXT_CACHE_VALUE = None
DAGGERHEART_CONTEXT_FILES = {
    "Daggerheart Roll Runtime 规则流程": "Systems/Daggerheart/Runtime/ROLL_RUNTIME_SPEC.md",
    "Daggerheart 快速路径": "Systems/Daggerheart/Runtime/RUNTIME_PERFORMANCE_FAST_PATH.md",
}

GM_FILES = {
    "GM 总控 Skill": "GM_Training/SKILL.md",
    "GM 能力架构": "GM_Training/00_GM_CAPABILITY_ARCHITECTURE.md",
    "通用 GM 原则": "GM_Training/01_CORE_GM_PRINCIPLES.md",
    "主持独立性与裁决纪律": "GM_Training/06_IMPARTIALITY_AND_ADJUDICATION_DISCIPLINE.md",
    "人物模拟 Skill": "GM_Training/CHARACTER_SIMULATION_SKILL.md",
    "叙事呈现 Skill": "GM_Training/NARRATIVE_PRESENTATION_SKILL.md",
}

def _workbench_candidate_roots() -> list[Path]:
    """Find repository roots in common user-managed knowledge layouts."""
    seeds = [
        GM_WORKBENCH_CONFIGURED_PATH,
        APP_ROOT / "knowledge",
        APP_ROOT / "Trpg-gm-workbench",
    ]
    candidates: list[Path] = []
    seen: set[str] = set()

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
        # Search only plausible repository nesting; never traverse environments or VCS internals.
        try:
            for gm_dir in seed.rglob("GM_Training"):
                if any(part in {".git", ".venv", "venv", "__pycache__", "node_modules"} for part in gm_dir.parts):
                    continue
                if gm_dir.is_dir():
                    add(gm_dir.parent)
        except OSError:
            pass
        try:
            for campaign_dir in seed.rglob("Campaigns"):
                if any(part in {".git", ".venv", "venv", "__pycache__", "node_modules"} for part in campaign_dir.parts):
                    continue
                if campaign_dir.is_dir():
                    add(campaign_dir.parent)
        except OSError:
            pass
    return candidates


def _resolve_workbench_path() -> dict[str, Any]:
    """Resolve a single local root containing both GM training and Campaigns; never mutate knowledge."""
    global GM_WORKBENCH_PATH, GM_CACHE_SIGNATURE, GM_CACHE_VALUE
    required = list(GM_FILES.values())
    diagnostics = []
    candidates = _workbench_candidate_roots()
    # Keep an explicitly overridden path first.
    if GM_WORKBENCH_PATH != GM_WORKBENCH_CONFIGURED_PATH:
        current = GM_WORKBENCH_PATH.resolve()
        candidates = [current] + [p for p in candidates if p != current]
    for candidate in candidates:
        present = [rel for rel in required if (candidate / rel).is_file()]
        campaigns = (candidate / "Campaigns").is_dir()
        diagnostics.append({
            "path": str(candidate),
            "gm_files_present": len(present),
            "gm_files_required": len(required),
            "campaigns_present": campaigns,
        })
        # GM authority can load independently; Campaigns is resolved separately below.
        if len(present) == len(required):
            if candidate != GM_WORKBENCH_PATH:
                GM_WORKBENCH_PATH = candidate
                GM_CACHE_SIGNATURE = None
                GM_CACHE_VALUE = None
            return {"resolved": True, "path": str(candidate), "layout": "workbench_root",
                    "campaigns_present": True, "candidates": diagnostics}
    GM_WORKBENCH_PATH = GM_WORKBENCH_CONFIGURED_PATH
    return {"resolved": False, "path": str(GM_WORKBENCH_PATH),
            "candidates": diagnostics,
            "reason": "没有找到同时包含全部六份 GM_Training 文件和 Campaigns 目录的本地仓库根目录"}

def _extract_markdown_sections(content: str, prefixes: tuple[str, ...]) -> str:
    """Extract complete selected Markdown sections, preserving source wording."""
    lines = content.splitlines()
    selected: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#") and any(line.startswith(prefix) for prefix in prefixes):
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


def _read_gm_sources() -> tuple[str, list[dict[str, Any]]]:
    global GM_CACHE_SIGNATURE, GM_CACHE_VALUE
    local_root_ok = GM_WORKBENCH_PATH.is_dir()
    signature = tuple((str((GM_WORKBENCH_PATH / relative).resolve()),
                       (GM_WORKBENCH_PATH / relative).stat().st_mtime_ns,
                       (GM_WORKBENCH_PATH / relative).stat().st_size)
                      for relative in GM_FILES.values()
                      if (GM_WORKBENCH_PATH / relative).is_file())
    if local_root_ok and len(signature) == len(GM_FILES) and signature == GM_CACHE_SIGNATURE and GM_CACHE_VALUE is not None:
        return GM_CACHE_VALUE
    sections = []
    sources = []
    selectors = {
        "GM 总控 Skill": ("# ", "## "),
        "GM 能力架构": ("## 核心定义", "## 1.", "## 3.", "## 4.", "## 5.", "## 10."),
        "通用 GM 原则": ("# ", "## "),
        "主持独立性与裁决纪律": ("# ", "## "),
        "人物模拟 Skill": ("## 核心职责", "## 2.", "## 5.", "## 6.", "## 7.", "## 9.", "## 11."),
        "叙事呈现 Skill": ("## 核心职责", "## 0.1", "## 0.2", "## 2.", "## 3.", "## 4.", "## 5.", "## 6."),
    }
    per_source_budget = {
        "GM 总控 Skill": 4800, "GM 能力架构": 3200,
        "通用 GM 原则": 4000, "主持独立性与裁决纪律": 3600,
        "人物模拟 Skill": 2800, "叙事呈现 Skill": 2800,
    }
    for label, relative in GM_FILES.items():
        try:
            raw, source_mode = _read_source_text(relative)
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"GM 权威资料不可读取：{relative}；Workbench={GM_WORKBENCH_PATH}；原因：{exc}") from exc
        chosen = _extract_markdown_sections(raw, selectors[label])
        if not chosen:
            chosen = raw
        budget = per_source_budget[label]
        if len(chosen) > budget:
            chosen = chosen[:budget] + "\\n\\n[本轮规范上下文预算截断；完整原文保留在本地，可按需检索。]"
        selected_headings = [line.strip() for line in chosen.splitlines() if line.startswith("#")]
        sources.append({"name": label, "path": relative, "chars": len(chosen),
                        "source": source_mode,
                        "revision": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
                        "sections": selected_headings})
        sections.append(f"\n\n===== 权威来源：{label}（{relative}）=====\n{chosen}")
    bundle = "\n".join(sections)
    if len(bundle) > GM_GM_SOURCE_MAX_CHARS:
        raise HTTPException(503, detail=(f"GM 核心规范装配超出内部预算：{len(bundle)} > {GM_GM_SOURCE_MAX_CHARS}；未发送上游请求。"))
    # Cache only when all sources came from local files. Remote fallback is revalidated next time.
    if all(x["source"] == "local" for x in sources):
        GM_CACHE_SIGNATURE = signature
        GM_CACHE_VALUE = (bundle, sources)
    else:
        GM_CACHE_SIGNATURE = None
        GM_CACHE_VALUE = None
    return bundle, sources

def build_gm_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    bundle, sources = _read_gm_sources()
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
    {"type": "function", "name": "inspect_session", "description": "读取当前 GM 会话模式、绑定状态和最近事件。只读；正式战役也适用。", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"type": "function", "name": "initialize_campaign_quick_state", "description": "只有玩家本轮明确输入开始后调用；从核验过的 Daggerheart Campaign 检查点和独立人物卡初始化当前 GM Session 的 Quick Resource State，具有幂等保护，不改写 Campaign 文件。", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"type": "function", "name": "inspect_campaign_preflight", "description": "一次性读取当前 Campaign 的精简 Preflight Manifest，返回必要文件存在性、Session 状态、检查点 Revision/角色绑定/动态资源摘要；只读，不初始化资源、不进入场景。Campaign 模式下先调用。", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"type": "function", "name": "inspect_campaign_binding", "description": "核验当前会话是否真正绑定正式战役、战役资料是否仍可读取，以及 Preflight 所需文件是否存在。只读。遇到战役状态疑问时先调用。", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"type": "function", "name": "read_campaign_source", "description": "从当前已绑定战役中按相对路径读取一份资料。只能读取当前绑定 Campaign 目录内文件；只读，不会修改 CANON。", "parameters": {"type": "object", "properties": {"path": {"type": "string", "minLength": 1, "maxLength": 240}, "max_chars": {"type": "integer", "minimum": 500, "maximum": 12000}, "offset": {"type": "integer", "minimum": 0, "maximum": 200000}}, "required": ["path"], "additionalProperties": False}},
    {"type": "function", "name": "search_knowledge", "description": "在本地 knowledge 与 Workbench 资料中检索；本地不可用时才尝试 GitHub 在线回退。返回来源摘录，不代表自动成为当前战役事实。", "parameters": {"type": "object", "properties": {"query": {"type": "string", "minLength": 2, "maxLength": 120}, "limit": {"type": "integer", "minimum": 1, "maximum": 8}}, "required": ["query"], "additionalProperties": False}},
    {"type": "function", "name": "propose_state_change", "description": "仅为 Sandbox 提交待玩家确认的状态变更提案。正式 Campaign 不开放此工具。", "parameters": {"type": "object", "properties": {"changes": {"type": "object", "minProperties": 1}, "reason": {"type": "string", "minLength": 1, "maxLength": 500}}, "required": ["changes", "reason"], "additionalProperties": False}},
]


def _session_snapshot(session_id: str) -> dict[str, Any]:
    with db_connect() as conn:
        row = conn.execute("SELECT * FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        if not row:
            raise ValueError("session not found")
        events = conn.execute("SELECT id,event_type,actor,provenance,payload_json,state_revision,created_at FROM gm_events "
                              "WHERE session_id=? AND event_type != 'tool_observation' ORDER BY id DESC LIMIT 12", (session_id,)).fetchall()
    return {"session_id": session_id, "mode": row["mode"], "binding": json.loads(row["binding_json"] or "{}"),
            "scene_anchor": row["scene_anchor"], "state": json.loads(row["state_json"] or "{}"),
            "state_revision": row["state_revision"], "events": [{"id": e["id"], "type": e["event_type"], "actor": e["actor"], "provenance": e["provenance"], "payload": json.loads(e["payload_json"]), "revision": e["state_revision"]} for e in events]}


def _knowledge_local_files() -> list[Path]:
    roots = [APP_ROOT / "knowledge", GM_WORKBENCH_PATH]
    found: dict[str, Path] = {}
    excluded = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache"}
    for root in roots:
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if path.suffix.lower() not in {".md", ".txt", ".json", ".yaml", ".yml"}:
                continue
            if any(part in excluded for part in path.parts):
                continue
            try:
                if path.is_file() and path.stat().st_size <= 1_000_000:
                    found[str(path.resolve())] = path
            except OSError:
                continue
            if len(found) >= GM_KNOWLEDGE_MAX_FILES:
                return list(found.values())
    return list(found.values())


def _search_knowledge(query: str, limit: int = 5) -> dict[str, Any]:
    if not isinstance(query, str) or len(query.strip()) < 2 or len(query) > 120:
        raise ValueError("query must be 2-120 characters")
    terms = [x.casefold() for x in query.strip().split() if x]
    hits: list[dict[str, Any]] = []
    warnings: list[str] = []
    local_files = _knowledge_local_files()
    for path in local_files:
        try:
            raw = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            warnings.append(f"本地文件无法读取：{path}（{exc}）")
            continue
        lines = raw.splitlines()
        # Search across a short paragraph window, not only one line, and include filename.
        for i, line in enumerate(lines):
            window = "\n".join(lines[max(0, i-2):min(len(lines), i+3)])
            hay = (path.name + "\n" + window).casefold()
            if all(term in hay for term in terms):
                try:
                    display_path = str(path.relative_to(GM_WORKBENCH_PATH)) if path.is_relative_to(GM_WORKBENCH_PATH) else str(path.relative_to(APP_ROOT))
                except ValueError:
                    display_path = str(path)
                hits.append({"path": display_path, "line": i + 1,
                             "excerpt": window[:1200],
                             "source_role": "retrieved_reference_not_canon",
                             "source": "local",
                             "revision": hashlib.sha256(raw.encode("utf-8")).hexdigest()})
                break
    source_mode = "local"
    # Online search is strictly a fallback when the local Workbench clone is absent/unreadable.
    if (not local_files or (not GM_WORKBENCH_PATH.is_dir())) and GM_ALLOW_GITHUB_FALLBACK:
        warnings.append(f"本地知识库不可用或未找到资料：{GM_WORKBENCH_PATH}；正在尝试已显式启用的 GitHub 在线回退。")
        try:
            tree = _github_tree()
            searchable_suffixes = (".md", ".txt", ".json", ".yaml", ".yml")
            candidates = [x["path"] for x in tree if x.get("path", "").lower().endswith(searchable_suffixes)]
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
                        hits.append({"path": relative, "line": i + 1, "excerpt": window[:1200],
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
    hits.sort(key=lambda x: (0 if x.get("source") == "local" else 1, x["path"]))
    hits = hits[:min(max(int(limit), 1), 8)]
    return {"query": query, "results": hits, "source_mode": source_mode,
            "warnings": warnings,
            "notice": "检索结果是来源摘录，不自动成为当前战役 CANON；请依据来源路径、版本及战役绑定判断权威性。"}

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
    """Return a compact, manifest-driven preflight snapshot without loading whole source files into the model."""
    with db_connect() as conn:
        row = conn.execute("SELECT mode,binding_json,state_json,state_revision FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    if not row:
        raise ValueError("session not found")
    binding = json.loads(row["binding_json"] or "{}")
    campaign_id = binding.get("campaign_id")
    if row["mode"] != "campaign" or not campaign_id:
        return {"bound": False, "mode": row["mode"], "status": "not_bound"}
    root = (_campaign_root() / campaign_id).resolve()
    manifest_path = root / "PREFLIGHT_RUNTIME_MANIFEST.json"
    if not manifest_path.is_relative_to(root) or not manifest_path.is_file():
        return {"bound": True, "campaign_id": campaign_id, "error": "PREFLIGHT_RUNTIME_MANIFEST.json is missing"}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("campaign_id") != campaign_id:
        return {"bound": True, "campaign_id": campaign_id, "error": "Preflight manifest campaign_id mismatch"}
    entries = manifest.get("preflight_read", [])
    files = []
    checkpoint_data = None
    for entry in entries:
        relative = str(entry.get("path", ""))
        candidate = (root / relative).resolve()
        valid = bool(relative and candidate.is_relative_to(root) and candidate.is_file())
        item = {"path": relative, "purpose": entry.get("purpose"), "present": valid}
        if valid:
            raw = candidate.read_bytes()
            item["bytes"] = len(raw)
            item["sha256"] = hashlib.sha256(raw).hexdigest()
            excerpt_chars = int(entry.get("excerpt_chars", 0) or 0)
            if excerpt_chars and not entry.get("checkpoint"):
                item["excerpt"] = raw.decode("utf-8")[:max(0, min(excerpt_chars, 4000))]
            if entry.get("checkpoint"):
                try:
                    checkpoint_data = json.loads(raw.decode("utf-8"))
                except (UnicodeError, json.JSONDecodeError) as exc:
                    item["parse_error"] = str(exc)
        files.append(item)
    checkpoint = None
    if checkpoint_data is not None:
        runtime = checkpoint_data.get("runtime_state") or {}
        chars = runtime.get("characters") or {}
        targets = runtime.get("damage_targets") or {}
        checkpoint = {
            "revision": checkpoint_data.get("revision"),
            "runtime_campaign_id": (checkpoint_data.get("binding") or {}).get("campaign_id"),
            "campaign_id_matches_manifest": (checkpoint_data.get("binding") or {}).get("campaign_id") == manifest.get("runtime_campaign_id", campaign_id),
            "ruleset": (checkpoint_data.get("binding") or {}).get("ruleset"),
            "ruleset_version": (checkpoint_data.get("binding") or {}).get("ruleset_version"),
            "character_bindings": sorted(((checkpoint_data.get("binding") or {}).get("character_bindings") or {}).keys()),
            "resource_character_ids": sorted(chars.keys()),
            "damage_target_ids": sorted(targets.keys()),
            "characters": {key: {field: value.get(field) for field in ("hope", "hope_max", "stress", "stress_max", "death_status") if field in value}
                           for key, value in chars.items()},
            "damage_targets": {key: {field: value.get(field) for field in ("hp_marked", "hp_max", "armor_slots", "armor_slots_marked", "major_threshold", "severe_threshold") if field in value}
                               for key, value in targets.items()},
        }
    return {
        "bound": True, "mode": row["mode"], "campaign_id": campaign_id,
        "campaign_name": manifest.get("campaign_name"), "session_status": binding.get("status", "preparation"),
        "session_state_revision": row["state_revision"], "manifest_schema": manifest.get("schema"),
        "manifest_campaign_id_matches_binding": manifest.get("campaign_id") == campaign_id,
        "all_preflight_files_present": all(item.get("present") for item in files),
        "checkpoint_parsed": checkpoint is not None,
        "checkpoint": checkpoint, "files": files,
        "on_start_file_count": len(manifest.get("read_on_start_only", [])),
        "during_play": manifest.get("during_play"),
        "campaign_session_quick_state_initialization_supported": True, "campaign_files_write_supported": False,
        "planned_session_character_bindings": manifest.get("runtime_character_bindings", {}),
        "notice": "只读核验；不初始化活动 Quick Resource State，也不授权进入场景。",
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
    campaign_id = binding["campaign_id"]
    try:
        _, sources = _load_campaign_bundle(campaign_id)
    except Exception as exc:
        return {"bound": True, "campaign_id": campaign_id, "status": "source_unavailable", "error": str(exc)}
    required = ["README.md", "CAMPAIGN_STATE.md", "PREFLIGHT.md", "PC_CANGFA.md"]
    by_name = {Path(x["path"]).name: x for x in sources}
    required_files = {}
    for name in required:
        source = by_name.get(name, {})
        required_files[name] = {"present": name in by_name, "loaded": bool(source.get("loaded")),
                                "truncated": bool(source.get("truncated")),
                                "chars": source.get("chars"), "reason": source.get("reason")}
    return {"bound": True, "mode": row["mode"], "campaign_id": campaign_id,
            "campaign_title": binding.get("campaign_title"), "status": binding.get("status", "preparation"),
            "required_files": required_files,
            "source_count": sum(bool(x.get("loaded")) for x in sources),
            "notice": "绑定状态来自服务端 GM Session；本检查只读，不代表动态 Runtime 已核验。"}


def _read_bound_campaign_source(session_id: str, relative: str, max_chars: int = 8000, offset: int = 0) -> dict[str, Any]:
    if not isinstance(relative, str) or not relative.strip() or len(relative) > 240:
        raise ValueError("path must be a non-empty relative path")
    with db_connect() as conn:
        row = conn.execute("SELECT mode,binding_json FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    if not row:
        raise ValueError("session not found")
    binding = json.loads(row["binding_json"] or "{}")
    if row["mode"] != "campaign" or not binding.get("campaign_id"):
        raise ValueError("当前会话没有绑定正式 Campaign")
    root = (_campaign_root() / binding["campaign_id"]).resolve()
    candidate = (root / relative).resolve()
    if not candidate.is_relative_to(root) or not candidate.is_file() or candidate.suffix.lower() not in CAMPAIGN_DOC_SUFFIXES:
        raise ValueError("资料路径无效，或不在当前绑定 Campaign 目录内")
    raw = candidate.read_text(encoding="utf-8")
    cap = max(500, min(12000, int(max_chars)))
    start = max(0, min(len(raw), int(offset)))
    end = min(len(raw), start + cap)
    return {"path": str(candidate.relative_to(GM_WORKBENCH_PATH)).replace("\\", "/"),
            "chars": len(raw), "sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
            "offset": start, "excerpt": raw[start:end], "truncated": end < len(raw),
            "next_offset": end if end < len(raw) else None,
            "source_role": "bound_campaign_reference_readonly"}

def _last_user_message_text(messages: list[dict[str, Any]]) -> str:
    for item in reversed(messages):
        if item.get("role") == "user":
            return str(item.get("content", "")).strip()
    return ""


def _is_opening_restart_request(text: str) -> bool:
    if not text:
        return False
    if any(phrase in text for phrase in ("不要重新开场", "别重新开场", "不需要重开场", "先别重开", "不用重开场")):
        return False
    return any(phrase in text for phrase in (
        "重新开场", "再开场", "重开场", "重写开场", "重新叙述开场", "重新开始这一场", "restart opening"
    ))


def _load_campaign_opening_brief(campaign_id: str) -> tuple[str, str, str]:
    if not campaign_id or "/" in campaign_id or "\\" in campaign_id or campaign_id in {".", ".."}:
        raise ValueError("invalid Campaign id")
    campaign_root = _campaign_root().resolve()
    root = (campaign_root / campaign_id).resolve()
    if not root.is_relative_to(campaign_root) or not root.is_dir():
        raise ValueError("bound Campaign directory is unavailable")
    manifest_path = (root / "PREFLIGHT_RUNTIME_MANIFEST.json").resolve()
    if not manifest_path.is_relative_to(root) or not manifest_path.is_file():
        raise ValueError("PREFLIGHT_RUNTIME_MANIFEST.json is missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("campaign_id") != campaign_id:
        raise ValueError("Manifest campaign_id does not match the bound Campaign")
    opening_entries = [entry for entry in manifest.get("read_on_start_only", [])
                       if "OPENING" in str(entry.get("path", "")).upper()]
    if len(opening_entries) != 1:
        raise ValueError(f"Manifest must identify exactly one opening source; found {len(opening_entries)}")
    relative = str(opening_entries[0].get("path", ""))
    source = (root / relative).resolve()
    if not relative or not source.is_relative_to(root) or not source.is_file():
        raise ValueError("Manifest opening source is missing or outside the Campaign")
    raw = source.read_text(encoding="utf-8")
    if len(raw) > 12000:
        raise ValueError("Manifest opening source exceeds the 12000-character direct-context limit")
    workbench_root = campaign_root.parent
    display_path = str(source.relative_to(workbench_root)).replace("\\", "/")
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return display_path, raw, digest


def _explicit_start_authorized(messages: list[dict[str, Any]]) -> bool:
    allowed = {"开始", "开始吧", "开始跑团", "正式开始", "现在开始", "可以开始"}
    for item in reversed(messages):
        if item.get("role") == "user":
            text = str(item.get("content", "")).strip().strip("。.!！?？\"'“”‘’ ")
            return text in allowed
    return False


def _card_resource_profile(path: Path, character_id: str, runtime_character_id: str, expected_sheet_id: str) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    rows: dict[str, int] = {}
    for line in raw.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        label = cells[0]
        value = re.search(r"\*\*(\d+)\*\*", cells[1])
        if not value:
            continue
        number = int(value.group(1))
        if "HP 上限" in label or "生命点 HP 上限" in label:
            rows["hp_max"] = number
        elif "Hope 上限" in label:
            rows["hope_max"] = number
        elif "Stress 上限" in label:
            rows["stress_max"] = number
        elif "Armor Slots" in label or "护甲格" in label:
            rows["armor_slots"] = number
        elif "重度" in label and "Major" in label:
            rows["major_threshold"] = number
        elif "严重" in label and "Severe" in label:
            rows["severe_threshold"] = number
        elif "Evasion" in label or "闪避值" in label:
            rows["evasion"] = number
    sheet = re.search(r"(?im)^>\s*Sheet ID:\s*`?([^`\s]+)", raw)
    if not sheet:
        sheet = re.search(r"(?im)^>\s*Sheet ID：\s*`?([^`\s]+)", raw)
    if not sheet:
        raise ValueError(f"{path.name}: Sheet ID is missing")
    if sheet.group(1) != expected_sheet_id:
        raise ValueError(f"{path.name}: Sheet ID differs from the Preflight Manifest")
    section_match = re.search(r"(?s)### 创建时资源快照[^\n]*\n(.*?)(?=\n## |\Z)", raw)
    section = section_match.group(1) if section_match else ""
    def resource(pattern: str) -> tuple[int, int]:
        match = re.search(pattern, section)
        if not match:
            raise ValueError(f"{path.name}: initial resource row is missing: {pattern}")
        return int(match.group(1)), int(match.group(2))
    hp_now, hp_card_max = resource(r"(?m)^-\s*HP[：:]\s*(\d+)\s*/\s*(\d+)")
    hope, hope_max = resource(r"(?m)^-\s*Hope[：:]\s*(\d+)\s*/\s*(\d+)")
    stress, stress_max = resource(r"(?m)^-\s*Stress[：:]\s*(\d+)\s*/\s*(\d+)")
    armor_available, armor_total = resource(r"(?m)^-\s*Armor Slots[：:]\s*(\d+)\s*/\s*(\d+)")
    for field, value in (("hp_max", hp_card_max), ("hope_max", hope_max), ("stress_max", stress_max), ("armor_slots", armor_total)):
        if rows.get(field) != value:
            raise ValueError(f"{path.name}: resource snapshot conflicts with stat table for {field}")
    for field in ("major_threshold", "severe_threshold"):
        if field not in rows:
            raise ValueError(f"{path.name}: {field} is missing")
    return {"character_id": character_id, "display_name": {"anya_lowen": "艾妮娅·洛温", "lisette_veylan": "莉赛特·维兰"}.get(character_id, character_id), "runtime_character_id": runtime_character_id,
            "source_sheet_id": sheet.group(1), "source_path": str(path),
            "source_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
            "hp_marked": hp_card_max - hp_now, "hp_max": hp_card_max,
            "hope": hope, "hope_max": hope_max, "stress": stress, "stress_max": stress_max,
            "armor_slots": armor_total, "armor_slots_marked": armor_total - armor_available,
            "major_threshold": rows["major_threshold"], "severe_threshold": rows["severe_threshold"],
            "evasion": rows.get("evasion")}


def _initialize_campaign_quick_state(session_id: str, start_authorized: bool) -> dict[str, Any]:
    if not start_authorized:
        raise ValueError("资源初始化需要玩家本轮明确输入‘开始’")
    with db_connect() as conn:
        row = conn.execute("SELECT * FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
    if not row or row["mode"] != "campaign":
        raise ValueError("只支持已绑定的正式 Campaign Session")
    binding = json.loads(row["binding_json"] or "{}")
    campaign_id = binding.get("campaign_id")
    if not campaign_id:
        raise ValueError("Campaign 未绑定")
    root = (_campaign_root() / campaign_id).resolve()
    manifest = json.loads((root / "PREFLIGHT_RUNTIME_MANIFEST.json").read_text(encoding="utf-8"))
    if manifest.get("campaign_id") != campaign_id:
        raise ValueError("Preflight Manifest 的 Campaign 目录 ID 与绑定不一致")
    checkpoint_path = root / "Runtime" / "state" / "campaign.json"
    checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    expected_runtime_id = manifest.get("runtime_campaign_id")
    checkpoint_binding = checkpoint.get("binding") or {}
    for entry in manifest.get("preflight_read", []):
        required_path = (root / str(entry.get("path", ""))).resolve()
        if not required_path.is_relative_to(root) or not required_path.is_file():
            raise ValueError(f"Preflight required file is missing: {entry.get('path')}")
    opening_path = next((root / str(item.get("path", "")) for item in manifest.get("read_on_start_only", []) if "OPENING" in str(item.get("path", "")).upper()), None)
    if not opening_path or not opening_path.is_file():
        raise ValueError("Session 01 opening GM-only source is missing")
    if checkpoint_binding.get("campaign_id") != expected_runtime_id:
        raise ValueError("Runtime 检查点 Campaign ID 与 Manifest runtime_campaign_id 不一致")
    if checkpoint_binding.get("ruleset") != "daggerheart" or checkpoint_binding.get("ruleset_version") != "zh-CN-1.3":
        raise ValueError("Runtime 检查点规则绑定不是 Daggerheart 中文版 1.3")
    if not checkpoint.get("bound"):
        raise ValueError("Runtime 检查点未标记为 bound")
    session_state_path = root / "Sessions" / "SESSION_01_STATE.md"
    session_state_text = session_state_path.read_text(encoding="utf-8")
    if not re.search(r"(?im)^-\s*Status:\s*NOT_STARTED\s*$", session_state_text) or not re.search(r"(?im)^-\s*Scene:\s*NOT_OPENED\s*$", session_state_text):
        raise ValueError("Session 01 状态并非 NOT_STARTED / NOT_OPENED，拒绝从开局基线初始化")
    system_binding_text = (root / "SYSTEM_BINDING.md").read_text(encoding="utf-8")
    if "system_id: daggerheart" not in system_binding_text or "中文版 1.3" not in system_binding_text or "expansion_scope: CORE_ONLY" not in system_binding_text:
        raise ValueError("SYSTEM_BINDING.md does not confirm Daggerheart zh-CN 1.3 Core-only scope")
    preflight_text = (root / "PREFLIGHT.md").read_text(encoding="utf-8")
    if "PREPARATION_READY" not in preflight_text or "NOT_STARTED" not in preflight_text:
        raise ValueError("PREFLIGHT.md does not describe a ready, not-started campaign baseline")
    for entry in manifest.get("read_on_start_only", []):
        start_source = (root / str(entry.get("path", ""))).resolve()
        if not start_source.is_relative_to(root) or not start_source.is_file():
            raise ValueError(f"Start-time source is missing: {entry.get('path')}")
    runtime = checkpoint.get("runtime_state") or {}
    cangfa = (runtime.get("characters") or {}).get("cangfa")
    cangfa_damage = (runtime.get("damage_targets") or {}).get("cangfa")
    cangfa_binding = (checkpoint_binding.get("character_bindings") or {}).get("cangfa")
    if not cangfa or not cangfa_damage or not cangfa_binding:
        raise ValueError("检查点缺少藏法的独立角色绑定或资源字段")
    characters = {"cangfa": {
        "character_id": "cangfa", "display_name": "藏法", "runtime_character_id": "cangfa",
        "source_sheet_id": cangfa_binding.get("sheet_id"),
        "source_path": "Runtime/state/campaign.json#binding.character_bindings.cangfa",
        "source_revision": cangfa_binding.get("sheet_revision"),
        "hope": cangfa.get("hope"), "hope_max": cangfa.get("hope_max"),
        "stress": cangfa.get("stress"), "stress_max": cangfa.get("stress_max"),
        "hp_marked": cangfa_damage.get("hp_marked"), "hp_max": cangfa_damage.get("hp_max"),
        "armor_slots": cangfa_damage.get("armor_slots"), "armor_slots_marked": cangfa_damage.get("armor_slots_marked"),
        "major_threshold": cangfa_damage.get("major_threshold"), "severe_threshold": cangfa_damage.get("severe_threshold"),
        "death_status": cangfa.get("death_status", "alive"), "vulnerable": cangfa.get("vulnerable", False)}}
    companion_sources = {"anya_lowen": "NPC_01_WOLF_GIRL_CHARACTER_CARD.md",
                         "lisette_veylan": "NPC_02_LISETTE_VEYLAN_CHARACTER_CARD.md"}
    for character_id, relative in companion_sources.items():
        profile_binding = (manifest.get("runtime_character_bindings") or {}).get(character_id)
        if not profile_binding:
            raise ValueError(f"Runtime character binding is missing from Manifest: {character_id}")
        characters[character_id] = _card_resource_profile(
            root / relative, character_id, profile_binding.get("runtime_character_id", ""),
            profile_binding.get("sheet_id", ""))
    snapshot = {"schema": "daggerheart.quick-resource-state.v1", "campaign_id": campaign_id,
                "runtime_campaign_id": expected_runtime_id, "source_checkpoint_revision": checkpoint.get("revision"),
                "source_checkpoint_sha256": hashlib.sha256(checkpoint_path.read_bytes()).hexdigest(),
                "characters": characters, "gm": {"fear": runtime.get("gm", {}).get("fear", 0)},
                "active": True, "created_at": now_iso()}
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        current = conn.execute("SELECT state_json,state_revision,binding_json,mode FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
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
        state["quick_resource_state"] = snapshot
        state["preflight_receipt"] = {"status": "passed", "checkpoint_revision": checkpoint.get("revision"),
                                       "manifest_sha256": hashlib.sha256((root / "PREFLIGHT_RUNTIME_MANIFEST.json").read_bytes()).hexdigest(),
                                       "initialized_at": snapshot["created_at"]}
        current_binding["status"] = "active"
        new_revision = int(current["state_revision"]) + 1
        stamp = now_iso()
        conn.execute("UPDATE gm_sessions SET state_json=?,state_revision=?,binding_json=?,updated_at=? WHERE id=?",
                     (json.dumps(state, ensure_ascii=False), new_revision,
                      json.dumps(current_binding, ensure_ascii=False), stamp, session_id))
        conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) VALUES(?,?,?,?,?,?,?)",
                     (session_id, "campaign_quick_state_initialized", "gm", "campaign_checkpoint_and_character_cards",
                      json.dumps({"campaign_id": campaign_id, "checkpoint_revision": checkpoint.get("revision"),
                                  "character_ids": sorted(characters), "resource_source_sha256": snapshot["source_checkpoint_sha256"]}, ensure_ascii=False),
                      new_revision, stamp))
    return {"initialized": True, "replayed": False, "state_revision": new_revision,
            "quick_resource_state": snapshot,
            "notice": "活动 Quick Resource State 已从检查点与独立人物卡初始化到当前 GM Session；Campaign 文件与跨会话检查点未修改。"}

def execute_gm_tool(name: str, arguments: dict[str, Any], session_id: str, request_key: str = "", start_authorized: bool = False) -> dict[str, Any]:
    if not isinstance(arguments, dict):
        raise ValueError("tool arguments must be an object")
    if name == "inspect_session":
        if arguments:
            raise ValueError("inspect_session takes no arguments")
        return _session_snapshot(session_id)
    if name == "initialize_campaign_quick_state":
        if arguments:
            raise ValueError("initialize_campaign_quick_state takes no arguments")
        return _initialize_campaign_quick_state(session_id, start_authorized)
    if name == "inspect_campaign_preflight":
        if arguments:
            raise ValueError("inspect_campaign_preflight takes no arguments")
        return _inspect_campaign_preflight(session_id)
    if name == "inspect_campaign_binding":
        if arguments:
            raise ValueError("inspect_campaign_binding takes no arguments")
        return _inspect_campaign_binding(session_id)
    if name == "read_campaign_source":
        unknown = set(arguments) - {"path", "max_chars", "offset"}
        if unknown:
            raise ValueError("unknown arguments: " + ", ".join(sorted(unknown)))
        return _read_bound_campaign_source(session_id, arguments.get("path"), arguments.get("max_chars", 8000), arguments.get("offset", 0))
    if name == "search_knowledge":
        unknown = set(arguments) - {"query", "limit"}
        if unknown:
            raise ValueError("unknown arguments: " + ", ".join(sorted(unknown)))
        return _search_knowledge(arguments.get("query"), arguments.get("limit", 5))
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


async def run_gm_orchestration(messages: list[dict[str, Any]], session_id: str, request_key: str = "", stream_callback=None) -> tuple[str, dict[str, Any]]:
    """Bounded provider-neutral tool loop with one reusable HTTP connection pool."""
    headers = {"Authorization": f"Bearer {UPSTREAM_API_KEY}", "Content-Type": "application/json"}
    timeout = httpx.Timeout(REQUEST_TIMEOUT, connect=20.0)
    limits = httpx.Limits(max_connections=4, max_keepalive_connections=2, keepalive_expiry=30.0)
    history = responses_input(messages) if UPSTREAM_API_MODE == "responses" else [dict(m) for m in messages]
    seen = set()
    trace = []
    usage_records = []
    call_latencies_ms = []
    preflight_mode = _is_preflight_session(session_id)
    round_limit = GM_PREFLIGHT_TOOL_MAX_ROUNDS if preflight_mode else GM_TOOL_MAX_ROUNDS
    output_limit = GM_PREFLIGHT_TOOL_OUTPUT_MAX_CHARS if preflight_mode else GM_TOOL_OUTPUT_MAX_CHARS
    call_limit = GM_PREFLIGHT_MAX_TOOL_CALLS if preflight_mode else 12
    result_limit = 12000 if preflight_mode else 6000
    tool_output_chars = 0
    total_tool_calls = 0
    streamed_narration: list[str] = []
    async with httpx.AsyncClient(timeout=timeout, limits=limits) as client:
        for round_no in range(round_limit + 1):
            if UPSTREAM_API_MODE == "responses":
                url = f"{UPSTREAM_BASE_URL}/responses"
                body = {"model": UPSTREAM_MODEL, "input": history, "store": False,
                        "tools": GM_TOOL_SCHEMAS, "tool_choice": "auto"}
            else:
                url = f"{UPSTREAM_BASE_URL}/chat/completions"
                body = {"model": UPSTREAM_MODEL, "messages": history, "tools": [
                    {"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["parameters"]}}
                    for t in GM_TOOL_SCHEMAS], "tool_choice": "auto"}
            serialized_body = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
            request_bytes = len(serialized_body.encode("utf-8"))
            request_chars = len(serialized_body)
            log.info("gm_upstream_request preflight=%s round=%s/%s mode=%s chars=%s bytes=%s history_messages=%s tool_output_chars=%s/%s",
                     preflight_mode, round_no + 1, round_limit + 1, UPSTREAM_API_MODE, request_chars, request_bytes, len(history), tool_output_chars, output_limit)
            call_started = time.perf_counter()
            if stream_callback:
                async def capture_round_delta(delta: str):
                    streamed_narration.append(delta)
                    await stream_callback(delta)
                response_payload = await _stream_upstream_json(client, url, headers, body, capture_round_delta)
                call_latencies_ms.append(round((time.perf_counter() - call_started) * 1000, 2))
                payload = response_payload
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
            if isinstance(payload.get("usage"), dict):
                usage_records.append(payload["usage"])
            calls = _responses_tool_calls(payload) if UPSTREAM_API_MODE == "responses" else _chat_tool_calls(payload)
            if not calls:
                text_out = extract_response_text(payload) if UPSTREAM_API_MODE == "responses" else str((payload.get("choices") or [{}])[0].get("message", {}).get("content") or "")
                if stream_callback:
                    text_out = "".join(streamed_narration)
                return text_out, {"rounds": round_no + 1, "tool_calls": trace, "tool_limit": round_limit,
                                  "upstream_calls": len(call_latencies_ms), "upstream_call_ms": call_latencies_ms,
                                  "provider_usage": usage_records, "tool_output_chars": tool_output_chars,
                                  "last_request_chars": request_chars, "last_request_bytes": request_bytes}
            if round_no >= round_limit or total_tool_calls + len(calls) > call_limit:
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
                    final_body = {"model": UPSTREAM_MODEL, "input": history, "store": False, "tool_choice": "none"}
                    final_url = f"{UPSTREAM_BASE_URL}/responses"
                else:
                    pending = [{"id": c.get("id"), "type": "function", "function": {"name": c.get("name"), "arguments": json.dumps(c.get("arguments") or {}, ensure_ascii=False)}} for c in calls]
                    history.append({"role": "assistant", "content": None, "tool_calls": pending})
                    history.extend({"role": "tool", "tool_call_id": c.get("id"), "content": json.dumps({"error": "tool iteration limit reached; not executed"}, ensure_ascii=False)} for c in calls)
                    final_body = {"model": UPSTREAM_MODEL, "messages": history, "tool_choice": "none"}
                    final_url = f"{UPSTREAM_BASE_URL}/chat/completions"
                final_started = time.perf_counter()
                async def capture_final_delta(delta: str):
                    streamed_narration.append(delta)
                    await stream_callback(delta)
                final_response = await _stream_upstream_json(client, final_url, headers, final_body, capture_final_delta if stream_callback else None) if stream_callback else await client.post(final_url, headers=headers, json=final_body)
                call_latencies_ms.append(round((time.perf_counter() - final_started) * 1000, 2))
                if not stream_callback and final_response.status_code >= 400:
                    raise RuntimeError(f"工具轮数达到上限，最终叙述请求失败（HTTP {final_response.status_code}）")
                final_payload = final_response if stream_callback else final_response.json()
                if isinstance(final_payload.get("usage"), dict):
                    usage_records.append(final_payload["usage"])
                final_text = extract_response_text(final_payload) if UPSTREAM_API_MODE == "responses" else str((final_payload.get("choices") or [{}])[0].get("message", {}).get("content") or "")
                if stream_callback:
                    final_text = "".join(streamed_narration)
                return final_text, {"rounds": round_no + 1, "tool_calls": trace, "tool_limit": round_limit,
                                    "upstream_calls": len(call_latencies_ms), "upstream_call_ms": call_latencies_ms,
                                    "provider_usage": usage_records, "tool_output_chars": tool_output_chars}

            chat_tool_calls = []
            chat_tool_results = []
            for call_index, call in enumerate(calls):
                total_tool_calls += 1
                key = (call.get("name"), json.dumps(call.get("arguments"), sort_keys=True, ensure_ascii=False))
                if key in seen:
                    result = {"error": "duplicate tool call blocked"}
                    status = "duplicate_blocked"
                else:
                    seen.add(key)
                    try:
                        stable_tool_key = f"{request_key}:tool:{round_no}:{call_index}:{call.get('name')}:{hashlib.sha256(json.dumps(call.get('arguments') or {}, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()[:12]}" if request_key else ""
                        result = execute_gm_tool(call.get("name"), call.get("arguments"), session_id, stable_tool_key, _explicit_start_authorized(messages))
                        status = "executed"
                    except Exception as exc:
                        result = {"error": str(exc)}
                        status = "rejected"
                result_json = json.dumps(result, ensure_ascii=False, separators=(",", ":"), default=str)
                # A hard per-result and aggregate budget prevents observations from
                # recursively inflating the next provider request.
                remaining_budget = max(0, output_limit - tool_output_chars)
                if len(result_json) > result_limit or len(result_json) > remaining_budget:
                    preview_budget = max(0, min(result_limit - 200, remaining_budget - 180))
                    result = {"truncated": True, "original_chars": len(result_json),
                              "preview": result_json[:preview_budget] if preview_budget else None,
                              "notice": "工具输出超过本回合上下文预算；完整结果保留在本地审计记录。"}
                    result_json = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
                    if len(result_json) > remaining_budget:
                        result_json = json.dumps({"truncated": True, "notice": "本回合工具输出预算已耗尽。"}, ensure_ascii=False, separators=(",", ":"))
                tool_output_chars += len(result_json)
                trace.append({"name": call.get("name"), "status": status,
                              "result_chars": len(result_json)})
                append_gm_event(session_id, "tool_observation", "runtime", "tool_result",
                                {"tool": call.get("name"), "status": status,
                                 "result_chars": len(result_json), "result_preview": result_json[:1200]},
                                _session_snapshot(session_id)["state_revision"],
                                idempotency_key=f"{request_key}:tool:{round_no}:{call_index}" if request_key else None)
                if UPSTREAM_API_MODE == "responses":
                    source_call = next((item for item in (payload.get("output", []) or [])
                                        if item.get("type") == "function_call" and
                                        (item.get("call_id") or item.get("id")) == call.get("id")), None)
                    if source_call:
                        history.append(source_call)
                    history.append({"type": "function_call_output", "call_id": call.get("id"), "output": result_json})
                else:
                    chat_tool_calls.append({"id": call.get("id"), "type": "function", "function": {
                        "name": call.get("name"), "arguments": json.dumps(call.get("arguments") or {}, ensure_ascii=False)}})
                    chat_tool_results.append({"role": "tool", "tool_call_id": call.get("id"), "content": result_json})
            if UPSTREAM_API_MODE == "chat_completions":
                history.append({"role": "assistant", "content": None, "tool_calls": chat_tool_calls})
                history.extend(chat_tool_results)
    return "工具循环结束。", {"rounds": round_limit, "tool_calls": trace, "tool_limit": round_limit,
                               "upstream_calls": len(call_latencies_ms), "upstream_call_ms": call_latencies_ms,
                               "provider_usage": usage_records, "tool_output_chars": tool_output_chars}


def update_deterministic_summary(conversation_id: str, session_id: str) -> None:
    """Bound history with a clearly-labelled extract; never promote model-written summaries to canon."""
    with db_connect() as conn:
        count = conn.execute("SELECT COUNT(*) FROM messages WHERE conversation_id=?", (conversation_id,)).fetchone()[0]
        if count < GM_SUMMARY_TRIGGER:
            return
        rows = conn.execute("SELECT id,role,content FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT ?",
                            (conversation_id, GM_SUMMARY_KEEP)).fetchall()
        oldest_kept = min((r["id"] for r in rows), default=0)
        prior = conn.execute("SELECT summary_text,summary_through_message_id FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        prior_through = int(prior["summary_through_message_id"] or 0)
        old_rows = conn.execute("SELECT id,role,content FROM messages WHERE conversation_id=? AND id>? AND id<? ORDER BY id DESC LIMIT 40",
                                (conversation_id, prior_through, oldest_kept)).fetchall()
        excerpts = []
        for r in reversed(old_rows):
            text_value = " ".join(str(r["content"]).split())[:220]
            if text_value:
                excerpts.append(f"[{r['role']}] {text_value}")
        if not excerpts:
            return
        summary = (str(prior["summary_text"] or "") + "\\n" + "\\n".join(excerpts))[-9000:]
        through_id = max((r["id"] for r in old_rows), default=0)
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


@app.get("/manifest.webmanifest")
async def web_manifest():
    return FileResponse(WEB_DIR / "manifest.webmanifest", media_type="application/manifest+json")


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
        "gm_runtime_version": "0.7.0",
        "gm_tool_loop_enabled": True,
        "gm_tool_max_rounds": GM_TOOL_MAX_ROUNDS,
        "gm_recent_messages": GM_RECENT_MESSAGES,
    }


@app.get("/api/conversations")
async def list_conversations(authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    with db_connect() as conn:
        rows = conn.execute("SELECT c.id, c.title, c.created_at, c.updated_at, COUNT(m.id) AS message_count "
                            "FROM conversations c LEFT JOIN messages m ON m.conversation_id=c.id "
                            "GROUP BY c.id ORDER BY c.updated_at DESC").fetchall()
    return {"data": [dict(row) for row in rows]}


@app.post("/api/conversations")
async def create_conversation(request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    title = str(body.get("title") or "新对话").strip()[:100] or "新对话"
    conversation_id = uuid.uuid4().hex
    stamp = now_iso()
    with db_connect() as conn:
        conn.execute("INSERT INTO conversations(id,title,created_at,updated_at) VALUES(?,?,?,?)",
                     (conversation_id, title, stamp, stamp))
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
    return {"conversation": dict(conv), "messages": [dict(row) for row in rows]}


@app.patch("/api/conversations/{conversation_id}")
async def rename_conversation(conversation_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    title = str(body.get("title") or "").strip()[:100]
    if not title:
        raise HTTPException(status_code=400, detail="title is required")
    with db_connect() as conn:
        cur = conn.execute("UPDATE conversations SET title=?, updated_at=? WHERE id=?", (title, now_iso(), conversation_id))
        if not cur.rowcount:
            raise HTTPException(status_code=404, detail="Conversation not found")
    return {"id": conversation_id, "title": title}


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


@app.get("/api/gm/campaigns")
async def gm_campaigns(authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    local_ok = _campaign_root().is_dir()
    campaigns = _discover_campaigns()
    warning = None if local_ok else f"本地 Campaign 目录不存在：{_campaign_root()}；正式战役列表暂不可用。"
    return {"campaigns": campaigns, "source": "local", "warning": warning}


@app.post("/api/gm/sessions/{session_id}/campaign-bind")
async def bind_gm_campaign(session_id: str, request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    campaign_id = str(body.get("campaign_id") or "").strip()
    campaign = next((x for x in _discover_campaigns() if x["id"] == campaign_id), None)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found in local Workbench")
    # Validate and preload sources before mutating the session binding.
    _, sources = _load_campaign_bundle(campaign_id)
    with db_connect() as conn:
        row = conn.execute("SELECT * FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="GM session not found")
        binding = {"campaign_id": campaign_id, "campaign_title": campaign["title"],
                   "source": "local", "status": "preparation", "sources": sources}
        conn.execute("UPDATE gm_sessions SET mode='campaign',binding_json=?,updated_at=? WHERE id=?",
                     (json.dumps(binding, ensure_ascii=False), now_iso(), session_id))
        conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) "
                     "VALUES(?,?,?,?,?,?,?)", (session_id, "campaign_bound", "player", "local_campaign_files",
                     json.dumps({"campaign_id": campaign_id, "campaign_title": campaign["title"],
                                 "source_count": sum(1 for x in sources if x.get("loaded"))}, ensure_ascii=False),
                     row["state_revision"], now_iso()))
    return {"bound": True, "campaign": campaign, "status": "preparation", "sources": sources,
            "notice": "战役资料已绑定并只读装配；尚未开始游戏。请先完成 Preflight，玩家明确说‘开始’后才进入场景。"}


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
            _, source_mode = _read_source_text(relative)
            source_checks.append({"name": label, "path": relative, "available": True, "source": source_mode})
        except Exception as exc:
            source_checks.append({"name": label, "path": relative, "available": False, "source": None, "error": str(exc)})
    missing = [item["path"] for item in source_checks if not item["available"]]
    files = []
    ready = not missing
    if ready:
        try:
            _, loaded_sources = _read_gm_sources()
            files = loaded_sources
            remote_used = any(x.get("source") == "github_fallback" for x in loaded_sources)
            if remote_used:
                warning = "部分或全部 GM 权威文件无法从本地读取，已回退到 GitHub 在线仓库。建议修复本地资料；在线读取会产生网络请求。"
            elif not local_available:
                warning = f"本地 Workbench 未找到：{GM_WORKBENCH_PATH}。已使用 GitHub 在线仓库回退。"
        except Exception as exc:
            ready = False
            warning = f"GM 规范装配失败：{exc}"
            # These files were readable; assembly errors are not missing-file errors.
            missing = []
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
    global GM_CACHE_SIGNATURE
    check_local_auth(authorization)
    GM_CACHE_SIGNATURE = None
    _, sources = _read_gm_sources()
    return {"reloaded": True, "sources": sources, "mode": "sandbox"}


@app.post("/api/gm/sessions")
async def create_gm_session(request: Request, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    body = await request.json()
    conversation_id = str(body.get("conversation_id") or "").strip()
    if not conversation_id:
        raise HTTPException(status_code=400, detail="conversation_id is required")
    session = ensure_gm_session(conversation_id)
    return {"session": session}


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
    if not isinstance(expected_revision, int) or not isinstance(patch, dict):
        raise HTTPException(status_code=400, detail="expected_revision and object state are required")
    with db_connect() as conn:
        row = conn.execute("SELECT state_json,state_revision FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="GM session not found")
        if row["state_revision"] != expected_revision:
            raise HTTPException(status_code=409, detail="stale state revision")
        current = json.loads(row["state_json"] or "{}")
        current.update(patch)
        revision = expected_revision + 1
        conn.execute("UPDATE gm_sessions SET state_json=?,state_revision=?,updated_at=? WHERE id=?",
                     (json.dumps(current, ensure_ascii=False), revision, now_iso(), session_id))
        conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,created_at) "
                     "VALUES(?,?,?,?,?,?,?)", (session_id, "system_applied", "local_api", "user_approved",
                     json.dumps({"patch": patch}, ensure_ascii=False), revision, now_iso()))
    return {"state": current, "state_revision": revision}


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
        "damage_targets": {},
    }
    module = _DAGGERHEART_RUNTIME_MODULE
    with db_connect() as conn:
        session = conn.execute("SELECT mode,binding_json FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        if not session:
            raise HTTPException(status_code=404, detail="GM session not found")
        existing = conn.execute("SELECT system_id,runtime_source_revision FROM gm_system_states WHERE session_id=?", (session_id,)).fetchone()
        if existing:
            if existing["system_id"] != "daggerheart":
                raise HTTPException(status_code=409, detail="Session is already bound to another system")
            if existing["runtime_source_revision"] != module._workbench_source_revision:
                raise HTTPException(status_code=409, detail="Daggerheart Runtime source changed; explicit checkpoint migration is required")
            return {"bound": True, "system_id": "daggerheart", "ruleset_version": "Chinese 1.3",
                    "runtime_source_revision": module._workbench_source_revision, "already_bound": True}
        if session["mode"] != "sandbox":
            raise HTTPException(status_code=409, detail="Only an isolated Sandbox session can be test-bound")
        binding = {"system_id": "daggerheart", "ruleset_version": "Chinese 1.3",
                   "scope": "synthetic_test_fixture_only", "expansions": {"hope_and_fear_expansion": False}}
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
    body = await request.json()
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
        if state_row["runtime_source_revision"] != module._workbench_source_revision:
            raise HTTPException(status_code=409, detail="Daggerheart Runtime source revision mismatch; do not load this checkpoint with a different adapter/core pair")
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
        conn.execute("INSERT INTO gm_operation_receipts(operation_id,session_id,turn_id,operation_type,request_hash,status,result_json,created_at) "
                     "VALUES(?,?,?,?,?,?,?,?)", (receipt_id, session_id, None, operation, request_hash, "executing", None, stamp))
        state = json.loads(state_row["state_json"])
        if state_row["runtime_snapshot_json"]:
            state["runtime_snapshot"] = json.loads(state_row["runtime_snapshot_json"])
        runtime_session_id = state_row["runtime_session_id"]
        source_revision = state_row["runtime_source_revision"]
    runtime_request = {
        "schema": module.REQUEST_SCHEMA, "schema_version": module.SCHEMA_VERSION,
        "request_id": operation_id, "runtime_session_id": runtime_session_id,
        "operation": operation, "input": inputs, "state": state,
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
        with db_connect() as conn:
            current = conn.execute("SELECT state_revision FROM gm_system_states WHERE session_id=?", (session_id,)).fetchone()
            next_revision = int(current["state_revision"]) + 1
            conn.execute("UPDATE gm_system_states SET state_json=?,runtime_snapshot_json=?,state_revision=?,updated_at=? WHERE session_id=?",
                         (json.dumps(new_state, ensure_ascii=False), json.dumps(runtime_snapshot, ensure_ascii=False), next_revision, now_iso(), session_id))
            conn.execute("UPDATE gm_operation_receipts SET status='completed',result_json=? WHERE operation_id=?",
                         (json.dumps(result, ensure_ascii=False), receipt_id))
            conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                         "VALUES(?,?,?,?,?,?,?,?)",
                         (session_id, "system_operation", "gm_runtime", "daggerheart_runtime",
                          json.dumps({"operation_id": operation_id, "operation": operation,
                                      "player_card": result.get("player_card"), "host_events": result.get("host_events", [])}, ensure_ascii=False),
                          next_revision, f"daggerheart:{receipt_id}", now_iso()))
        return {"status": "completed", "operation_id": operation_id, **_daggerheart_player_projection(result)}
    except Exception as exc:
        with db_connect() as conn:
            conn.execute("UPDATE gm_operation_receipts SET status='indeterminate',result_json=? WHERE operation_id=?",
                         (json.dumps({"error": str(exc)[:1000]}, ensure_ascii=False), receipt_id))
        raise HTTPException(status_code=409, detail=f"Daggerheart operation paused; no automatic re-roll: {str(exc)[:1000]}")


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
async def inspect_gm_context(conversation_id: str, authorization: str | None = Header(default=None)):
    check_local_auth(authorization)
    session = ensure_gm_session(conversation_id)
    with db_connect() as conn:
        rows = conn.execute("SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT ?",
                            (conversation_id, GM_RECENT_MESSAGES)).fetchall()
    messages = [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]
    _, inspector = build_gm_context(conversation_id, messages)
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


def _load_server_owned_history(conversation_id: str, through_message_id: int) -> list[dict[str, str]]:
    """Load trusted conversation history from SQLite; never accept client-authored history as authority."""
    with db_connect() as conn:
        rows = conn.execute(
            "SELECT id,role,content FROM messages WHERE conversation_id=? AND id<=? "
            "AND role IN ('user','assistant') ORDER BY id ASC",
            (conversation_id, through_message_id),
        ).fetchall()
    return [{"role": row["role"], "content": row["content"]} for row in rows]


def _claim_gm_turn(conversation_id: str, session_id: str, client_turn_key: str,
                   request_payload: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """Create or retrieve one durable turn. Returns (row, is_replay)."""
    stamp = now_iso()
    turn_id = uuid.uuid4().hex
    encoded = json.dumps(request_payload, ensure_ascii=False, separators=(",", ":"))
    with db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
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
    response["trpg_runtime"] = trace
    encoded = json.dumps(response, ensure_ascii=False, separators=(",", ":"))
    with db_connect() as conn:
        row = conn.execute("SELECT status FROM gm_turns WHERE id=?", (turn_id,)).fetchone()
        if not row:
            raise RuntimeError("durable GM turn disappeared before commit")
        if row["status"] == "completed":
            existing = conn.execute("SELECT response_json FROM gm_turns WHERE id=?", (turn_id,)).fetchone()
            return json.loads(existing["response_json"])
        conn.execute("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
                     (conversation_id, "assistant", answer, stamp))
        revision_row = conn.execute("SELECT state_revision FROM gm_sessions WHERE id=?", (session_id,)).fetchone()
        current_revision = int(revision_row["state_revision"]) if revision_row else 0
        conn.execute("INSERT INTO gm_events(session_id,event_type,actor,provenance,payload_json,state_revision,idempotency_key,created_at) "
                     "VALUES(?,?,?,?,?,?,?,?)",
                     (session_id, "assistant_narration", "gm", "model_output",
                      json.dumps({"content": answer[:12000], "orchestration": trace}, ensure_ascii=False),
                      current_revision, f"{request_key}:assistant_narration", stamp))
        conn.execute("INSERT OR REPLACE INTO gm_deliveries(turn_id,response_text,acknowledged,created_at) VALUES(?,?,0,?)",
                     (turn_id, answer, stamp))
        conn.execute("UPDATE gm_turns SET status='completed',response_json=?,updated_at=? WHERE id=?",
                     (encoded, stamp, turn_id))
        conn.execute("UPDATE conversations SET updated_at=? WHERE id=?", (stamp, conversation_id))
    return response


@app.post("/v1/chat/completions")
async def chat_completions(request: Request, authorization: str | None = Header(default=None), x_trpg_gm_mode: str | None = Header(default=None)):
    request_started = time.perf_counter()
    check_local_auth(authorization)
    require_upstream()
    body = await request.json()
    original_messages = body.get("messages")
    gm_mode = (x_trpg_gm_mode or "").lower() in ("1", "true", "yes", "on")
    if not isinstance(original_messages, list) or (not original_messages and not gm_mode):
        raise HTTPException(status_code=400, detail="messages must be a non-empty array outside GM mode")
    if body.get("tools") or body.get("functions"):
        raise HTTPException(status_code=400, detail="Client-defined tools are not accepted; GM runtime owns its registered tools")
    gm_inspector = None
    session_id = None
    conversation_id = str(body.get("conversation_id") or "").strip()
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
        server_history = _load_server_owned_history(conversation_id, through_message_id)
        if not server_history or server_history[-1]["role"] != "user":
            raise HTTPException(status_code=409, detail="The latest persisted message is not a user turn")
        context_started = time.perf_counter()
        messages, gm_inspector = build_gm_context(conversation_id, server_history)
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
        if not body.get("stream", False):
            if not replay:
                try:
                    orchestration_started = time.perf_counter()
                    answer, trace = await run_gm_orchestration(messages, session_id, request_key)
                    orchestration_ms = round((time.perf_counter() - orchestration_started) * 1000, 2)
                    trace = {**trace, "context_build_ms": context_build_ms,
                             "orchestration_ms": orchestration_ms,
                             "request_total_ms": round((time.perf_counter() - request_started) * 1000, 2),
                             "input_message_count": len(server_history),
                             "assembled_input_chars": sum(len(str(m.get("content", ""))) for m in messages),
                             "delivery_mode": "buffered_after_generation"}
                    result = _complete_gm_turn(turn["id"], conversation_id, session_id, answer, trace, request_key)
                except HTTPException:
                    raise
                except Exception as exc:
                    with db_connect() as conn:
                        conn.execute("UPDATE gm_turns SET status='failed_retryable',error_text=?,updated_at=? WHERE id=?",
                                     (str(exc)[:1500], now_iso(), turn["id"]))
                    log.exception("gm_orchestration_error")
                    raise HTTPException(status_code=502, detail=f"GM orchestration failed: {str(exc)[:1500]}")
                update_deterministic_summary(conversation_id, session_id)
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
        async def enqueue_delta(delta: str):
            await event_queue.put(("delta", delta))

        async def gm_stream():
            yield "data: " + json.dumps(sse_chunk("", HOST_MODEL, request_id, role=True), ensure_ascii=False) + "\n\n"
            async def produce_turn():
                try:
                    orchestration_started = time.perf_counter()
                    answer, trace = await run_gm_orchestration(messages, session_id, request_key, stream_callback=enqueue_delta)
                    orchestration_ms = round((time.perf_counter() - orchestration_started) * 1000, 2)
                    trace = {**trace, "context_build_ms": context_build_ms,
                             "orchestration_ms": orchestration_ms,
                             "request_total_ms": round((time.perf_counter() - request_started) * 1000, 2),
                             "input_message_count": len(server_history),
                             "assembled_input_chars": sum(len(str(m.get("content", ""))) for m in messages),
                             "delivery_mode": "upstream_stream"}
                    _complete_gm_turn(turn["id"], conversation_id, session_id, answer, trace, request_key)
                    update_deterministic_summary(conversation_id, session_id)
                    log.info("gm_request_ok rounds=%s tool_calls=%s elapsed=%.3f replay=False", trace.get("rounds"), len(trace.get("tool_calls", [])), time.perf_counter()-started)
                except Exception as exc:
                    with db_connect() as conn:
                        conn.execute("UPDATE gm_turns SET status='failed_retryable',error_text=?,updated_at=? WHERE id=?",
                                     (str(exc)[:1500], now_iso(), turn["id"]))
                    log.exception("gm_orchestration_error")
                    await event_queue.put(("error", str(exc)[:1500]))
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


