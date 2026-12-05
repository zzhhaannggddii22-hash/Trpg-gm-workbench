"""Triangle Agency v22 Playwall references and rule-desk access."""

import json
import os
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

import httpx
from fastapi import HTTPException

REVISION = "7f6d52f40bbd3ff1a6c383ba2431c9aecda283b1"
BOOK = quote("最终交付_v22/triangle_agency_zh.md")
REPO = "p33333333333333l/triangle-agency-ai-zh"
SOURCE = f"https://raw.githubusercontent.com/{REPO}/{REVISION}/{BOOK}"
CATALOG = json.loads(Path(__file__).with_name("triangle_playwall_catalog.json").read_text(encoding="utf-8"))
BY_CODE = {entry["code"]: entry for entry in CATALOG}
CHAPTER = re.compile(r"^<!-- source-file: ([^\r\n]+) -->[ \t]*\r?$", re.MULTILINE)
CODE = re.compile(r"(?<![A-Z0-9])[A-Z][0-9]{1,2}(?![A-Z0-9])", re.IGNORECASE | re.ASCII)


def init_db(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS triangle_playwall_manual (
        scope TEXT NOT NULL, code TEXT NOT NULL,
        PRIMARY KEY (scope, code))""")


def parse_sections(text, *, require_complete=False):
    parts = CHAPTER.split(text)
    sections = {}
    section_ids = {section for entry in CATALOG for section in entry["sections"]}
    for index in range(1, len(parts), 2):
        path = parts[index]
        if not path.startswith("07_playwalled_documents/"):
            continue
        section = Path(path).stem
        if section in section_ids:
            sections[section] = parts[index + 1].strip().removesuffix("---").rstrip()
    if require_complete and set(sections) != section_ids:
        raise ValueError("Unexpected Triangle Agency source edition")
    return sections


@lru_cache(maxsize=1)
def read_pinned_sections():
    # The source is fixed; failed requests are not cached.
    mirrors = (
        SOURCE,
        f"https://cdn.jsdelivr.net/gh/{REPO}@{REVISION}/{BOOK}",
    )
    for url in mirrors:
        try:
            response = httpx.get(url, timeout=3.5, follow_redirects=True)
            response.raise_for_status()
            return parse_sections(response.text, require_complete=True)
        except (httpx.HTTPError, ValueError):
            continue
    raise HTTPException(503, "中文 v22 原文暂时不可用。可稍后重试，或配置本机 v22 Markdown。")


@lru_cache(maxsize=2)
def _read_local(path, modified_at, size):
    return parse_sections(path.read_text(encoding="utf-8-sig"), require_complete=True)


def source_sections():
    setting = os.environ.get("TRIANGLE_V22_RULEBOOK_PATH")
    if setting:
        path = Path(setting).expanduser()
        try:
            stat = path.stat()
            return _read_local(path, stat.st_mtime_ns, stat.st_size)
        except (OSError, UnicodeError, ValueError) as exc:
            raise HTTPException(503, "本机三角机构规则书不可读，或并非完整的中文 v22 Markdown 母稿。") from exc
    return read_pinned_sections()


def ledger_codes(text):
    """Project explicit authorizations, without exposing the private ledger."""
    codes = set()
    for line in text.splitlines():
        columns = [part.strip().strip("*").strip() for part in line.strip("| ").split("|")]
        if len(columns) < 2:
            continue
        if columns[0].casefold() in {"authorized playwall documents", "已授权 playwall 文档", "playwall 授权"}:
            values = re.split(r"[,，、/ ]+", columns[1].replace("\x60", "").strip())
            codes.update(value.upper() for value in values if CODE.fullmatch(value))
        elif len(columns) >= 6 and re.match(r"^\d+$", columns[0]):
            for index, value in enumerate(columns[:-1]):
                state = columns[index + 1].upper()
                if CODE.fullmatch(value) and (
                    state.startswith(value.upper() + " UNLOCKED")
                    or (state == "MARKED" and len(columns) > index + 2
                        and re.match(r"^(AUTHORIZED|UNLOCKED)\b", columns[index + 2], re.IGNORECASE))
                ):
                    codes.add(value.upper())
    # Append-only ledger events use one exact code and authorization per marked box.
    for event in re.split(r"(?m)^\s*mark_event_id:", text)[1:]:
        if not re.search(r"(?m)^\s*box_state_after:\s*MARKED\s*$", event):
            continue
        authorization = re.search(r"(?m)^\s*playwall:\s*\n[ \t]+code:\s*([A-Z]\d+)\s*\n"
                                  r"[ \t]+authorization:\s*UNLOCKED\s*$", event)
        if authorization:
            codes.add(authorization[1])
    return codes & BY_CODE.keys()


def earned_codes(conn, campaign):
    root = campaign.get("root")
    earned = set()
    if root:
        ledger = root / "PLAYWALL_UNLOCK_LEDGER.md"
        if ledger.resolve().is_relative_to(root.resolve()):
            try:
                earned.update(ledger_codes(ledger.read_text(encoding="utf-8-sig")))
            except (OSError, UnicodeError):
                pass
    rows = conn.execute(
        "SELECT state_json FROM gm_sessions WHERE mode='campaign' "
        "AND json_extract(binding_json,'$.campaign_id')=? "
        "AND json_type(state_json,'$.playwall.unlocked_codes')='array'",
        (campaign["id"],),
    )
    for row in rows:
        values = json.loads(row["state_json"])["playwall"]["unlocked_codes"]
        earned.update(code.upper() for code in values if isinstance(code, str) and code.upper() in BY_CODE)
    return earned


def access(conn, campaign):
    manual = {row["code"] for row in conn.execute(
        "SELECT code FROM triangle_playwall_manual WHERE scope=?", (campaign["id"],))}
    return manual, earned_codes(conn, campaign)


def entry_body(code, sections):
    return "\n\n".join(sections[section] for section in BY_CODE[code]["sections"] if section in sections)


def player_sheet_entries(conn, campaign):
    _, earned = access(conn, campaign)
    if not earned:
        return []
    try:
        sections = source_sections()
    except (OSError, ValueError, HTTPException):
        sections = {}
    entries = []
    for code in sorted(earned, key=lambda code: (code[0], int(code[1:]))):
        body = CHAPTER.sub("", entry_body(code, sections))
        paragraphs = [paragraph.strip() for paragraph in re.split(r"\n\s*\n", body)
                      if paragraph.strip() and not paragraph.lstrip().startswith(("#", "<!--", "|"))]
        effect = next((paragraph for paragraph in paragraphs
                       if re.match(r"^(?:[-*] )?(?:\*\*)?(?:效果|用途|使用|Effect)[：:]", paragraph)), "")
        entries.append({"code": code, "title": BY_CODE[code]["title"],
                        "summary": (effect or next(iter(paragraphs), ""))[:240].strip(),
                        "reference": f"中文 v22 · Playwall · {code}"})
    return entries


def match(query, sections, unlocked, limit=5):
    phrase = query.strip().casefold()
    if not phrase:
        return []
    codes = {value.upper() for value in CODE.findall(query)}
    words = set(re.findall(r"[a-z]{4,}|[\u3400-\u9fff]{2,}", phrase))
    hits = []
    for code, entry in BY_CODE.items():
        title = entry["title"].casefold()
        titles = [part.strip() for part in re.split(r"[（）()]", title) if len(part.strip()) >= 2]
        title_match = any(part in phrase for part in titles) or len(phrase) >= 2 and phrase in title
        body = entry_body(code, sections)
        indexable_body = CHAPTER.sub("", body).casefold()
        body_match = len(phrase) >= 3 and phrase in indexable_body
        title_words = sum(word in title for word in words)
        if code not in codes and not (title_match or body_match or title_words):
            continue
        if not (code in codes or title_match or body_match) and title_words < 2:
            continue
        score = 30 * (code in codes) + 16 * title_match + 7 * body_match + title_words
        offset = indexable_body.find(phrase)
        begin = max(0, offset - 270)
        excerpt = body[begin:begin + 1800]
        hits.append((score, {"title": f"{code} · {entry['title']}", "code": code,
                             "locked": code not in unlocked, "excerpt": excerpt,
                             "path": "中文 v22 · Playwall", "line": 1}))
    hits.sort(key=lambda match: -match[0])
    return [hit for _, hit in hits[:limit]]
