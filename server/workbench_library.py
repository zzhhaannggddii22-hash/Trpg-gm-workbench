"""Rules library and campaign records owned by the local workbench."""

import json
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, StringConstraints
from starlette.concurrency import run_in_threadpool

from server import rules_desk, triangle_playwall, workspace_views


RULE_NAMES = {
    "blades_in_the_dark": "暗夜刀锋",
    "cairn": "Cairn",
    "daggerheart": "匕首之心",
    "mothership": "母舰 1E",
    "triangle_agency": "三角机构",
    "wildsea": "Wildsea",
}
RULE_SUFFIXES = {".md", ".txt", ".pdf"}
TRIANGLE_PLAYER_REFERENCE = "Rule_Reference/Player_Desk"
BLADES_CORE_REFERENCES = {
    "CORE_RULES_RUNTIME.md", "CORE_RULE_INDEX.md", "PLAYBOOKS_AND_CREW_REFERENCE.md",
    "CREW_CLAIMS_AND_STARTUP_REFERENCE.md", "STANDARD_ITEMS_AND_LOAD_REFERENCE.md", "ARCANE_AND_CRAFTING_RUNTIME.md",
    "DOSKVOL_DISTRICTS_REFERENCE.md", "DOSKVOL_FACTIONS_REFERENCE.md", "GLOSSARY.md",
}
BLADES_OPTIONAL_REFERENCES = {
    ("deep cuts", "deep-cuts", "威胁骰", "刀锋值", "威胁检定"): {
        "DEEP_CUTS_V1_RUNTIME.md", "DEEP_CUTS_RULES_COMPENDIUM.md",
    },
    ("红水之城", "red waters"): {"RED_WATERS_CITY_RUNTIME.md"},
    ("义警", "vigilantes"): {"VIGILANTES_PLAYSET_RUNTIME.md"},
    ("利维坦之歌", "leviathan song"): {"LEVIATHAN_SONG_RUNTIME.md"},
}


def rule_search_options(system_id, query):
    topics = rules_desk.SYSTEM_TOPICS.get(system_id)
    if system_id != "blades_in_the_dark":
        return {"topics": topics}
    text = query.casefold()
    filenames = set(BLADES_CORE_REFERENCES)
    for aliases, references in BLADES_OPTIONAL_REFERENCES.items():
        if any(alias in text for alias in aliases):
            filenames.update(references)
    return {"topics": topics, "filenames": filenames}


def player_rule_roots(rule):
    folder_name = TRIANGLE_PLAYER_REFERENCE if rule["id"] == "triangle_agency" else "Rule_Reference"
    return [folder / folder_name for folder in rule["folders"]
            if (folder / folder_name).resolve().is_relative_to(folder.resolve())]


def init_db(conn):
    triangle_playwall.init_db(conn)
    conn.execute("""CREATE TABLE IF NOT EXISTS managed_campaigns (
        id TEXT PRIMARY KEY, system_id TEXT NOT NULL, title TEXT NOT NULL,
        summary TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS campaign_management_notes (
        campaign_id TEXT PRIMARY KEY, summary TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS character_cards (
        id TEXT PRIMARY KEY, system_id TEXT NOT NULL, name TEXT NOT NULL,
        kind TEXT NOT NULL CHECK(kind IN ('pc', 'npc')), profile TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS campaign_cards (
        campaign_id TEXT NOT NULL, card_id TEXT NOT NULL REFERENCES character_cards(id),
        l3 INTEGER NOT NULL DEFAULT 0, cast_id TEXT,
        PRIMARY KEY (campaign_id, card_id), UNIQUE (campaign_id, cast_id))""")


def rule_catalog(roots):
    rules = {}
    for workbench in roots:
        base = (workbench / "Systems").resolve()
        if not base.is_dir():
            continue
        for folder in sorted(base.iterdir()):
            system_id = folder.name.casefold()
            if (folder.is_dir() and not system_id.startswith(".")
                    and folder.resolve().is_relative_to(base)):
                rule = rules.setdefault(system_id, {
                    "id": system_id, "name": RULE_NAMES.get(system_id, folder.name.replace("_", " ")), "folders": [],
                })
                if folder not in rule["folders"]:
                    rule["folders"].append(folder)
    return rules


def rule_documents(rule):
    files = {}
    for folder in rule["folders"]:
        if rule["id"] == "triangle_agency":
            references = folder / TRIANGLE_PLAYER_REFERENCE
            candidates = sorted(references.rglob("*.md"))
        else:
            references = folder / "Rule_Reference"
            candidates = [folder / "README.md", *sorted(references.rglob("*"))]
        for path in candidates:
            relative = path.relative_to(folder)
            if (path.suffix.casefold() in RULE_SUFFIXES and path.is_file()
                    and not any(part.startswith(".") for part in relative.parts)
                    and path.resolve().is_relative_to(folder.resolve())):
                files.setdefault(relative.as_posix(), path)
    return files


def attached_cards(conn, campaign_id):
    return [dict(row) for row in conn.execute(
        "SELECT c.*, a.l3, a.cast_id FROM campaign_cards a JOIN character_cards c ON c.id=a.card_id "
        "WHERE a.campaign_id=? ORDER BY c.name COLLATE NOCASE,c.id", (campaign_id,)
    )]


def loaded_profiles(conn, campaign_id):
    return {row["cast_id"]: dict(row) for row in conn.execute(
        "SELECT a.cast_id,c.id,c.name,c.profile FROM campaign_cards a "
        "JOIN character_cards c ON c.id=a.card_id WHERE a.campaign_id=? AND a.l3=1 AND a.cast_id IS NOT NULL",
        (campaign_id,)
    )}


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Profile = Annotated[str, StringConstraints(strip_whitespace=True, max_length=8000)]


class CampaignForm(BaseModel):
    title: Name
    system_id: Name
    summary: Profile = ""


class CardForm(BaseModel):
    name: Name
    kind: str
    profile: Profile = ""


class AuthoringForm(BaseModel):
    system_id: Name
    workflow: Name
    campaign_id: Name | None = None
    card_id: Name | None = None


class L3Form(BaseModel):
    loaded: bool
    cast_id: Name | None = None


class PlaywallUpdate(BaseModel):
    unlocked: bool
    code: str | None = None


def create_router(check_auth, connect, roots, discover, cast_for, l3_available, extract_response, workflows, now,
                  registered_sheets, campaign_root, safe_campaign_source):
    def require_auth(authorization: str | None = Header(default=None)):
        check_auth(authorization)

    router = APIRouter(prefix="/api/workbench", dependencies=[Depends(require_auth)])

    def require_rule(system_id):
        rule = rule_catalog(roots()).get(system_id)
        if not rule:
            raise HTTPException(404, "此规则系统未装载。")
        return rule

    def playwall_campaigns():
        with connect() as conn:
            archived_ids = {row["campaign_id"] for row in conn.execute("SELECT campaign_id FROM campaign_archives")}
        return [campaign for campaign in discover()
                if campaign["id"] not in archived_ids
                and (campaign.get("system_id") or "").replace("_", "").casefold() == "triangleagency"]

    def playwall_scope(scope, conversation_id="", campaigns=None):
        campaigns = playwall_campaigns() if campaigns is None and (scope or conversation_id) else campaigns or []
        if scope is None and conversation_id:
            with connect() as conn:
                row = conn.execute(
                    "SELECT json_extract(binding_json,'$.campaign_id') AS campaign_id "
                    "FROM gm_sessions WHERE conversation_id=? AND mode='campaign'", (conversation_id,),
                ).fetchone()
            if row and any(campaign["id"] == row["campaign_id"] for campaign in campaigns):
                scope = row["campaign_id"]
        if not scope:
            return {"id": ""}
        campaign = next((record for record in campaigns if record["id"] == scope), None)
        if campaign is None:
            raise HTTPException(404, "找不到这项三角机构战役。")
        return {**campaign, "root": campaign_root() / scope}

    def playwall_status(campaign):
        with connect() as conn:
            manual, earned = triangle_playwall.access(conn, campaign)
        return {"manual": sorted(manual), "earned": sorted(earned)}

    @router.get("/rules/triangle_agency/playwall")
    def playwall_catalog(scope: str | None = None, conversation_id: str = ""):
        campaigns = playwall_campaigns()
        campaign = playwall_scope(scope, conversation_id, campaigns)
        return {"entries": [{"code": entry["code"], "title": entry["title"]} for entry in triangle_playwall.CATALOG],
                "campaigns": [{key: item[key] for key in ("id", "title")} for item in campaigns],
                "scope": campaign["id"], **playwall_status(campaign)}

    @router.patch("/rules/triangle_agency/playwall")
    def update_playwall(update: PlaywallUpdate, scope: str | None = None, conversation_id: str = ""):
        campaign = playwall_scope(scope, conversation_id)
        code = update.code
        if code is not None and code not in triangle_playwall.BY_CODE:
            raise HTTPException(404, "找不到这份 Playwall 档案。")
        with connect() as conn:
            if update.unlocked:
                codes = [code] if code else triangle_playwall.BY_CODE
                conn.executemany("INSERT OR IGNORE INTO triangle_playwall_manual (scope, code) VALUES (?, ?)",
                                 [(campaign["id"], item) for item in codes])
            elif code:
                conn.execute("DELETE FROM triangle_playwall_manual WHERE scope=? AND code=?", (campaign["id"], code))
            else:
                conn.execute("DELETE FROM triangle_playwall_manual WHERE scope=?", (campaign["id"],))
            manual, earned = triangle_playwall.access(conn, campaign)
        return {"manual": sorted(manual), "earned": sorted(earned)}

    @router.get("/rules/triangle_agency/playwall/document/{code}")
    def playwall_document(code: str, scope: str | None = None, conversation_id: str = ""):
        if code not in triangle_playwall.BY_CODE:
            raise HTTPException(404, "找不到这份 Playwall 档案。")
        access = playwall_status(playwall_scope(scope, conversation_id))
        if code not in access["manual"] and code not in access["earned"]:
            raise HTTPException(403, "这份 Playwall 档案尚未解锁。")
        return {"content": triangle_playwall.entry_body(code, triangle_playwall.source_sections())}

    def triangle_search(rule, query, scope, conversation_id):
        status = playwall_status(playwall_scope(scope, conversation_id))
        public = rules_desk.search(player_rule_roots(rule), query, limit=8, mothership=False,
                                   topics=rules_desk.TRIANGLE_TOPICS, source_prefix=TRIANGLE_PLAYER_REFERENCE)
        try:
            sealed = triangle_playwall.source_sections()
        except HTTPException:
            sealed = {}
        matches = triangle_playwall.match(query, sealed, set(status["manual"]) | set(status["earned"]))
        return public, matches, bool(sealed)

    def require_campaign(conn, campaign_id):
        if conn.execute("SELECT 1 FROM campaign_archives WHERE campaign_id=?", (campaign_id,)).fetchone():
            raise HTTPException(409, "请先从档案库恢复此战役。")
        managed = conn.execute("SELECT * FROM managed_campaigns WHERE id=?", (campaign_id,)).fetchone()
        if managed:
            return {**dict(managed), "kind": "draft"}
        campaign = next((dict(item) for item in discover() if item["id"] == campaign_id), None)
        if campaign is None:
            raise HTTPException(404, "找不到此战役。")
        title = conn.execute("SELECT title FROM campaign_titles WHERE campaign_id=?", (campaign_id,)).fetchone()
        note = conn.execute("SELECT summary FROM campaign_management_notes WHERE campaign_id=?", (campaign_id,)).fetchone()
        return {**campaign, "title": title["title"] if title else campaign["title"],
                "summary": note["summary"] if note else ""}

    def require_card(conn, system_id, card_id):
        card = conn.execute("SELECT * FROM character_cards WHERE id=? AND system_id=?", (card_id, system_id)).fetchone()
        if not card:
            raise HTTPException(404, "此人物卡不在当前规则的人物卡池。")
        return card

    def insert_card(conn, system_id, body):
        if body.kind not in {"pc", "npc"}:
            raise HTTPException(400, "请选择玩家角色或 NPC。")
        card_id = uuid4().hex
        conn.execute("INSERT INTO character_cards VALUES (?,?,?,?,?)",
                     (card_id, system_id, body.name, body.kind, body.profile))
        return card_id

    @router.post("/authoring-conversations", status_code=201)
    def create_authoring_conversation(body: AuthoringForm):
        rule = require_rule(body.system_id)
        if body.workflow not in workflows:
            raise HTTPException(400, "请选择有效的桌外工作。")
        task_name = workflows[body.workflow].removeprefix("## ")
        conversation_id, session_id = uuid4().hex, uuid4().hex
        title = f"{rule['name']} · {task_name}"[:100]
        binding = {"system_id": rule["id"], "system_name": rule["name"], "authoring_workflow": body.workflow}
        stamp = now()
        with connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if body.campaign_id:
                campaign = require_campaign(conn, body.campaign_id)
                if campaign["system_id"] != rule["id"]:
                    raise HTTPException(400, "桌外对话须使用战役绑定的规则。")
                binding["authoring_campaign_id"] = campaign["id"]
                title = f"{campaign['title']} · {task_name}"[:100]
            if body.workflow == "character_card":
                if not body.card_id:
                    raise HTTPException(400, "请选择要展示的人物卡。")
                card = require_card(conn, rule["id"], body.card_id)
                binding["authoring_card_id"] = card["id"]
                title = f"{card['name']} · {task_name}"[:100]
            conn.execute("INSERT INTO conversations(id,title,created_at,updated_at) VALUES (?,?,?,?)",
                         (conversation_id, title, stamp, stamp))
            conn.execute("INSERT INTO gm_sessions(id,conversation_id,mode,binding_json,created_at,updated_at) "
                         "VALUES (?,?,'sandbox',?,?,?)",
                         (session_id, conversation_id, json.dumps(binding, ensure_ascii=False), stamp, stamp))
        return {"id": conversation_id, "title": title}

    @router.get("/rules")
    def list_rules():
        return {"rules": [{key: rule[key] for key in ("id", "name")} for rule in rule_catalog(roots()).values()]}

    @router.get("/rules/{system_id}")
    def rule_details(system_id: str):
        rule = require_rule(system_id)
        with connect() as conn:
            drafts = [dict(row) for row in conn.execute(
                "SELECT id,title FROM managed_campaigns WHERE system_id=?", (system_id,))]
            titles = dict(conn.execute("SELECT campaign_id,title FROM campaign_titles"))
            archived = {row[0] for row in conn.execute("SELECT campaign_id FROM campaign_archives")}
        campaigns = [*drafts, *({"id": item["id"], "title": titles.get(item["id"], item["title"])}
                     for item in discover() if item["system_id"] == system_id
                     and item["kind"] == "campaign" and item["id"] not in archived)]
        return {"id": rule["id"], "name": rule["name"],
                "campaigns": sorted(campaigns, key=lambda item: item["title"].casefold()),
                "documents": [{"path": path, "readable": file.suffix.lower() != ".pdf"}
                              for path, file in rule_documents(rule).items()]}

    @router.get("/rules/{system_id}/document")
    def read_rule(system_id: str, path: str):
        file = rule_documents(require_rule(system_id)).get(path)
        if not file or file.suffix.casefold() == ".pdf":
            raise HTTPException(404, "找不到可在线阅读的规则文本。")
        try:
            with file.open(encoding="utf-8-sig") as stream:
                content = stream.read(200_001)
        except (OSError, UnicodeError) as exc:
            raise HTTPException(503, "此规则文本无法读取。") from exc
        return {"content": content[:200_000], "truncated": len(content) > 200_000}

    @router.get("/rules/{system_id}/search")
    def search_rules(system_id: str, q: rules_desk.RuleQuery, scope: str | None = None, conversation_id: str = ""):
        rule = require_rule(system_id)
        if system_id == "triangle_agency":
            public, matches, ready = triangle_search(rule, q, scope, conversation_id)
            return {"results": public + matches, "playwall_source_ready": ready}
        return {"results": rules_desk.search(
            player_rule_roots(rule), q, mothership=system_id == "mothership",
            **rule_search_options(system_id, q),
        )}

    @router.post("/rules/{system_id}/ask")
    async def ask_rules(system_id: str, body: rules_desk.Question, scope: str | None = None, conversation_id: str = ""):
        rule = require_rule(system_id)
        if system_id == "triangle_agency":
            public, matches, ready = await run_in_threadpool(triangle_search, rule, body.question, scope, conversation_id)
            sources = matches[:4] + public[:5]
            locked = [source["code"] for source in matches if source["locked"]]
            usable = [source for source in sources if source["excerpt"]]
            unavailable = {"answer": "当前可用的中文 v22 资料无法确认这项规则。", "sources": matches}
            result = await rules_desk.answer_from_sources(
                body.question, usable, extract_response, "你是三角机构中文 v22 规则问答。", unavailable,
            ) if usable else unavailable
            return {**result, "spoiler_codes": locked, "playwall_source_ready": ready}
        return await rules_desk.ask(
            player_rule_roots(rule), body.question, extract_response, system_name=rule["name"],
            mothership=system_id == "mothership",
            version_hint=("默认使用中文 V1.3 核心规则。只有问题点名扩展时才解释相应模块，"
                          "并明确标明扩展及启用条件。"
                          if system_id == "blades_in_the_dark" else ""),
            **rule_search_options(system_id, body.question),
        )

    @router.get("/rules/daggerheart/domains")
    def daggerheart_domains():
        for folder in require_rule("daggerheart")["folders"]:
            path = folder / "Reference_Data" / "Core_Set" / "domain_cards.json"
            if not path.resolve().is_relative_to(folder.resolve()):
                continue
            try:
                cards = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                continue
            if isinstance(cards, list) and cards and all(isinstance(card, dict) and
                all(key in card for key in ("domain", "level", "name", "recall", "text", "type")) for card in cards):
                return {"cards": cards}
        raise HTTPException(503, "本地核心领域卡资料暂时不可用。")

    @router.get("/rules/{system_id}/cards")
    def list_cards(system_id: str):
        require_rule(system_id)
        with connect() as conn:
            cards = conn.execute("SELECT * FROM character_cards WHERE system_id=? ORDER BY name COLLATE NOCASE,id",
                                 (system_id,))
            manual = [dict(card) for card in cards]
            archived = {row[0] for row in conn.execute("SELECT campaign_id FROM campaign_archives")}
            titles = dict(conn.execute("SELECT campaign_id,title FROM campaign_titles"))
            registered = []
            for item in discover():
                if item["system_id"] != system_id or item["kind"] != "campaign" or item["id"] in archived:
                    continue
                for sheet in registered_sheets(conn, item):
                    registered.append({"campaign_id": item["id"], "campaign_title": titles.get(item["id"], item["title"]),
                                       "system_id": system_id, "sheet": sheet})
        return {"cards": manual, "registered_cards": registered}

    @router.post("/rules/{system_id}/cards", status_code=201)
    def create_card(system_id: str, body: CardForm):
        require_rule(system_id)
        with connect() as conn:
            return {"id": insert_card(conn, system_id, body)}

    @router.put("/rules/{system_id}/cards/{card_id}")
    def edit_card(system_id: str, card_id: str, body: CardForm):
        require_rule(system_id)
        with connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            require_card(conn, system_id, card_id)
            if body.kind not in {"pc", "npc"}:
                raise HTTPException(400, "请选择玩家角色或 NPC。")
            if body.kind == "pc" and conn.execute(
                "SELECT 1 FROM campaign_cards WHERE card_id=? AND l3=1", (card_id,)
            ).fetchone():
                raise HTTPException(409, "请先从所有战役卸载此卡的 L3 NPC 绑定。")
            conn.execute("UPDATE character_cards SET name=?,kind=?,profile=? WHERE id=?",
                         (body.name, body.kind, body.profile, card_id))
        return {"id": card_id}

    @router.delete("/rules/{system_id}/cards/{card_id}", status_code=204)
    def delete_card(system_id: str, card_id: str):
        require_rule(system_id)
        with connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            require_card(conn, system_id, card_id)
            if conn.execute("SELECT 1 FROM campaign_cards WHERE card_id=?", (card_id,)).fetchone():
                raise HTTPException(409, "此卡仍被战役使用，请先从相关战役移除。")
            conn.execute("DELETE FROM character_cards WHERE id=?", (card_id,))

    @router.get("/campaigns")
    def list_campaigns():
        with connect() as conn:
            drafts = [dict(row) for row in conn.execute("SELECT * FROM managed_campaigns ORDER BY title")]
            titles = dict(conn.execute("SELECT campaign_id,title FROM campaign_titles"))
            archived = {row[0] for row in conn.execute("SELECT campaign_id FROM campaign_archives")}
        return {"campaigns": [*({**item, "kind": "draft"} for item in drafts), *(
            {**item, "title": titles.get(item["id"], item["title"])} for item in discover()
            if item["id"] not in archived
        )]}

    @router.post("/campaigns", status_code=201)
    def create_campaign(body: CampaignForm):
        require_rule(body.system_id)
        campaign_id = "draft-" + uuid4().hex
        with connect() as conn:
            conn.execute("INSERT INTO managed_campaigns VALUES (?,?,?,?)",
                         (campaign_id, body.system_id, body.title, body.summary))
        return {"id": campaign_id}

    @router.get("/campaigns/{campaign_id}")
    def campaign_details(campaign_id: str):
        with connect() as conn:
            campaign = require_campaign(conn, campaign_id)
            cards = attached_cards(conn, campaign_id)
            sheets = registered_sheets(conn, campaign) if campaign["kind"] != "draft" else []
            crew = workspace_views.read_crew_sheet(campaign_root(), campaign_id, safe_campaign_source) if (
                campaign["system_id"] == "blades_in_the_dark" and campaign["kind"] != "draft") else None
            conversations = [dict(row) for row in conn.execute(
                "SELECT c.id,c.title,c.archived_at FROM conversations c JOIN gm_sessions s ON s.conversation_id=c.id "
                "WHERE s.mode='campaign' AND json_extract(s.binding_json,'$.campaign_id')=? "
                "ORDER BY c.updated_at DESC", (campaign_id,)
            )]
        cast = cast_for(campaign_id) if campaign["kind"] != "draft" else {}
        if crew:
            for sheet in sheets:
                if sheet["name"] in crew["effects"]:
                    sheet["crew_benefit"] = crew["effects"][sheet["name"]]
        return {**campaign, "cards": cards, "registered_sheets": sheets, "crew": crew,
                "conversations": conversations, "l3_available": l3_available(),
                "cast": [{"id": item["id"], "name": item["name"], "builtin_l3": "l3_agent" in item}
                         for item in cast.values()]}

    @router.put("/campaigns/{campaign_id}")
    def edit_campaign(campaign_id: str, body: CampaignForm):
        with connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            campaign = require_campaign(conn, campaign_id)
            if campaign["kind"] == "draft":
                require_rule(body.system_id)
                if body.system_id != campaign["system_id"] and attached_cards(conn, campaign_id):
                    raise HTTPException(409, "请先从战役移除已关联的人物卡，再更换规则。")
                conn.execute("UPDATE managed_campaigns SET system_id=?,title=?,summary=? WHERE id=?",
                             (body.system_id, body.title, body.summary, campaign_id))
            else:
                if body.system_id != campaign["system_id"]:
                    raise HTTPException(409, "已装载战役的规则由其资料绑定声明。")
                conn.execute("INSERT INTO campaign_titles VALUES (?,?) "
                             "ON CONFLICT(campaign_id) DO UPDATE SET title=excluded.title", (campaign_id, body.title))
                conn.execute("INSERT INTO campaign_management_notes VALUES (?,?) "
                             "ON CONFLICT(campaign_id) DO UPDATE SET summary=excluded.summary", (campaign_id, body.summary))
                conn.execute("UPDATE gm_sessions SET binding_json=json_set(binding_json,'$.campaign_title',?) "
                             "WHERE mode='campaign' AND json_extract(binding_json,'$.campaign_id')=?",
                             (body.title, campaign_id))
        return {"id": campaign_id}

    @router.delete("/campaigns/{campaign_id}", status_code=204)
    def delete_campaign(campaign_id: str):
        with connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if require_campaign(conn, campaign_id)["kind"] != "draft":
                raise HTTPException(409, "已装载战役可以移入档案库。")
            conn.execute("DELETE FROM campaign_cards WHERE campaign_id=?", (campaign_id,))
            conn.execute("DELETE FROM managed_campaigns WHERE id=?", (campaign_id,))

    @router.post("/campaigns/{campaign_id}/cards", status_code=201)
    def create_campaign_card(campaign_id: str, body: CardForm):
        with connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            system_id = require_campaign(conn, campaign_id)["system_id"]
            require_rule(system_id)
            card_id = insert_card(conn, system_id, body)
            conn.execute("INSERT INTO campaign_cards(campaign_id,card_id) VALUES (?,?)", (campaign_id, card_id))
        return {"id": card_id}

    @router.put("/campaigns/{campaign_id}/cards/{card_id}", status_code=204)
    def link_card(campaign_id: str, card_id: str):
        with connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            system_id = require_campaign(conn, campaign_id)["system_id"]
            require_card(conn, system_id, card_id)
            conn.execute("INSERT INTO campaign_cards(campaign_id,card_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                         (campaign_id, card_id))

    @router.delete("/campaigns/{campaign_id}/cards/{card_id}", status_code=204)
    def unlink_card(campaign_id: str, card_id: str):
        with connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            require_campaign(conn, campaign_id)
            conn.execute("DELETE FROM campaign_cards WHERE campaign_id=? AND card_id=?", (campaign_id, card_id))

    @router.put("/campaigns/{campaign_id}/cards/{card_id}/l3", status_code=204)
    def set_l3(campaign_id: str, card_id: str, body: L3Form):
        with connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            campaign = require_campaign(conn, campaign_id)
            card = require_card(conn, campaign["system_id"], card_id)
            if body.loaded and card["kind"] != "npc":
                raise HTTPException(400, "请选择 NPC 人物卡。")
            cast_id = body.cast_id if body.loaded else None
            if cast_id and (campaign["kind"] == "draft" or cast_id not in cast_for(campaign_id)):
                raise HTTPException(400, "请选择当前战役已登记的 NPC。")
            if cast_id and conn.execute(
                "SELECT 1 FROM campaign_cards WHERE campaign_id=? AND cast_id=? AND card_id<>?",
                (campaign_id, cast_id, card_id)
            ).fetchone():
                raise HTTPException(409, "此 NPC 已绑定另一张人物卡。")
            changed = conn.execute("UPDATE campaign_cards SET l3=?,cast_id=? WHERE campaign_id=? AND card_id=?",
                                   (body.loaded, cast_id, campaign_id, card_id))
            if not changed.rowcount:
                raise HTTPException(404, "请先将人物卡加入此战役。")

    return router
