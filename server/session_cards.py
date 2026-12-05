"""Player-facing projections for saved sessions and committed resource changes."""

import json
from collections.abc import Callable


CHARACTER_RESOURCES = {
    "hope": "希望", "stress": "压力", "hp_marked": "已标记生命",
    "armor_slots_marked": "已标记护甲",
}
GM_RESOURCES = {"fear": "恐惧", "chaos": "混乱"}
TRIANGLE_PUBLIC_RESOURCES = {
    "混沌", "嘉奖", "缜密 QA", "欺瞒 QA", "活力 QA", "共情 QA", "主动 QA",
    "坚持 QA", "气质 QA", "专业 QA", "低调 QA",
}
MARKED_RESOURCES = {"stress", "hp_marked", "armor_slots_marked"}


def _object(value):
    return value if isinstance(value, dict) else {}


def _text(value, limit):
    return value.strip()[:limit] if isinstance(value, str) else ""


def resume_cards(conn, scene_name: Callable):
    rows = conn.execute(
        "SELECT s.conversation_id,s.binding_json,e.id AS save_id,e.created_at,e.payload_json, "
        "successor.conversation_id AS next_conversation_id,archive.campaign_id AS archived "
        "FROM gm_sessions s LEFT JOIN gm_events e ON e.id=("
        "SELECT MAX(saved.id) FROM gm_events saved WHERE saved.session_id=s.id "
        "AND saved.event_type='campaign_session_saved' AND saved.id>COALESCE(("
        "SELECT MAX(bound.id) FROM gm_events bound WHERE bound.session_id=s.id "
        "AND bound.event_type='campaign_bound'),0)) "
        "LEFT JOIN gm_events continued ON continued.idempotency_key='continue-campaign:' || s.id "
        "LEFT JOIN gm_sessions successor ON successor.id=continued.session_id "
        "LEFT JOIN campaign_archives archive ON archive.campaign_id=json_extract(s.binding_json,'$.campaign_id') "
        "WHERE s.mode='campaign'"
    )
    cards = {}
    for row in rows:
        binding = json.loads(row["binding_json"] or "{}")
        saved = json.loads(row["payload_json"] or "{}")
        campaign_id = binding.get("campaign_id")
        if not campaign_id:
            continue
        card = {"status": binding.get("status"), "saved_at": None}
        if row["created_at"] and saved.get("campaign_id") == campaign_id:
            scene = _object(saved.get("scene"))
            pending = saved.get("pending_actions")
            card.update(
                save_id=row["save_id"],
                can_continue=not row["archived"] and binding.get("status") == "active",
                next_conversation_id=row["next_conversation_id"],
                saved_at=row["created_at"],
                scene=_text(scene.get("location_name"), 100)
                or scene_name(campaign_id, scene.get("scene_id")),
                pending_actions=[_text(item, 180) for item in pending[:3] if _text(item, 180)]
                if isinstance(pending, list) else [],
            )
        cards[row["conversation_id"]] = card
    return cards


def _resources(state, character_fields):
    state = _object(state)
    characters = _object(state.get("characters"))
    damage = _object(state.get("damage_targets"))
    rows = {}
    for character_id, profile in characters.items():
        profile = {**_object(damage.get(character_id)), **_object(profile)}
        name = _text(profile.get("display_name") or profile.get("name"), 100)
        if not name and character_id == "test_pc":
            name = "测试角色"
        rows[character_id] = (name, {
            field: profile[field] for field in character_fields if type(profile.get(field)) is int
        })
    gm = _object(state.get("gm"))
    rows[None] = ("GM", {field: gm[field] for field in GM_RESOURCES if type(gm.get(field)) is int})
    return rows


def resource_changes(before, after, *, character_fields=None):
    fields = CHARACTER_RESOURCES if character_fields is None else character_fields
    previous = _resources(before, fields)
    changes = []
    for owner_id, (name, values) in _resources(after, fields).items():
        old_name, old_values = previous.get(owner_id, ("", {}))
        labels = GM_RESOURCES if owner_id is None else fields
        for field, current in values.items():
            prior = old_values.get(field)
            if prior is None or prior == current:
                continue
            delta = current - prior
            tone = "neutral" if owner_id is None else (
                "gain" if (delta > 0) != (field in MARKED_RESOURCES) else "cost")
            changes.append({
                "owner": name or old_name or "角色", "label": labels[field],
                "before": prior, "after": current, "delta": delta, "tone": tone,
            })
    return changes


def latest_message_id(conn, session_id):
    return conn.execute(
        "SELECT MAX(m.id) FROM messages m JOIN gm_sessions s ON s.conversation_id=m.conversation_id "
        "WHERE s.id=?", (session_id,),
    ).fetchone()[0]


def resource_event(message_id, changes):
    return {"message_id": message_id, "resource_changes": changes} if changes else {}


def conversation_resource_changes(conn, conversation_id):
    events = conn.execute(
        "SELECT e.id,e.payload_json FROM gm_events e JOIN gm_sessions s ON s.id=e.session_id "
        "WHERE s.conversation_id=? AND e.event_type IN ('system_operation','system_applied') "
        "AND json_type(e.payload_json,'$.resource_changes')='array' ORDER BY e.id", (conversation_id,),
    )
    cards = []
    for row in events:
        payload = json.loads(row["payload_json"])
        allowed = {*CHARACTER_RESOURCES.values(), *GM_RESOURCES.values()}
        if _object(payload.get("player_card")).get("component") == "TriangleAgencyDiceCard":
            allowed.update(TRIANGLE_PUBLIC_RESOURCES)
        if _object(payload.get("player_card")).get("component") == "BladesCheckCard":
            allowed.update({"刀锋", "Insight XP", "Prowess XP", "Resolve XP"})
        changes = []
        for item in payload["resource_changes"]:
            item = _object(item)
            if item.get("label") not in allowed:
                continue
            if not all(type(item.get(key)) is int for key in ("before", "after", "delta")):
                continue
            if item["after"] - item["before"] != item["delta"] or not item["delta"]:
                continue
            changes.append({
                "owner": _text(item.get("owner"), 100), "label": item["label"],
                "before": item["before"], "after": item["after"], "delta": item["delta"],
                "tone": item.get("tone") if item.get("tone") in ("gain", "cost") else "neutral",
            })
        if changes:
            cards.append({"id": row["id"], "message_id": payload.get("message_id"), "changes": changes})
    return cards
