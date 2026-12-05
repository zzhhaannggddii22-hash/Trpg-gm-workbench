"""Declared links and evidence coverage for prepared campaign material."""

import re
from collections import defaultdict, deque


def matches(text, terms):
    text = text.casefold()
    return any(re.search(r"(?<!\w)" + re.escape(term.casefold()) + r"(?!\w)", text)
               if term.isascii() else term.casefold() in text for term in terms)


def source_links(manifest, entries):
    rows = manifest.get("source_links", [])
    if not isinstance(rows, list):
        raise ValueError("source_links 必须为列表")
    links = defaultdict(list)
    pairs = set()
    for row in rows:
        if not isinstance(row, dict) or not {"from", "to"} <= row.keys() <= {"from", "to", "terms", "required"}:
            raise ValueError("source_links 需要 from、to，以及可选的 terms 和 required")
        origin, target = row["from"], row["to"]
        if (not isinstance(origin, str) or not isinstance(target, str)
                or origin not in entries or target not in entries or origin == target):
            raise ValueError(f"资料关联的条目无效：{origin} → {target}")
        terms = row.get("terms", [])
        required = row.get("required", False)
        if (type(required) is not bool or not isinstance(terms, list)
                or any(not isinstance(term, str) or not 2 <= len(term.strip()) <= 80 for term in terms)
                or (required and not terms)):
            raise ValueError(f"资料关联需要有效触发词，必读关系的触发词不能为空：{origin} → {target}")
        if (origin, target) in pairs:
            raise ValueError(f"重复资料关联：{origin} → {target}")
        pairs.add((origin, target))
        links[origin].append({"id": target, "terms": [term.strip() for term in terms], "required": required})
    return dict(links)


def select(links, roots, query):
    """Follow the current subject and triggered links, with optional links as one-hop leads."""
    selected = {}
    queue = deque(roots)
    visited = set(roots)
    while queue:
        origin = queue.popleft()
        for link in links.get(origin, ()):
            active = bool(link["terms"]) and matches(query, link["terms"])
            if link["terms"] and not active:
                continue
            target = link["id"]
            selected[target] = selected.get(target, False) or active and link["required"]
            if active and target not in visited:
                visited.add(target)
                queue.append(target)
    return selected


def document_key(path):
    return path.replace("\\", "/").casefold()


def complete_sections(result):
    if (result.get("offset") != 0 or result.get("truncated") is not False
            or not result.get("excerpt")):
        return set()
    return {line.rstrip() for line in result["excerpt"].splitlines() if re.match(r"^#{1,6} ", line)}


class MissingSections(ValueError):
    def __init__(self, sections):
        super().__init__("请先读到指定的完整章节。资料不可用时暂停相关行动并填 rule_review。")
        self.sections = sections
