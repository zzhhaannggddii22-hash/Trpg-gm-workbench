"""Validate confirmed campaign movement and keep last known NPC locations."""

import re


STATE_KEY = "campaign_npc_locations"
SCENE_KEY = "campaign_play"


def location(scene):
    return scene.get("scene_id") or scene.get("location_name")


def last_locations(state):
    scene = state.get(SCENE_KEY) or {}
    locations = dict(state.get(STATE_KEY) or {})
    if location(scene):
        locations.update(dict.fromkeys(scene.get("cast_ids", []), location(scene)))
    return locations


def validate_transition(before, after, known_locations, declarations, registered_scenes=()):
    """Return changes and exact delivery excerpts, without mutating session state."""
    moved = location(before) != location(after)
    previous_cast = set(before.get("cast_ids", []))
    current_cast = set(after["cast_ids"])
    arrivals = current_cast if moved else current_cast - previous_cast
    departures = set() if moved else previous_cast - current_cast
    required = {npc: known_locations.get(npc) for npc in arrivals | departures}
    if moved:
        required["party"] = location(before)
    if not isinstance(declarations, dict) or declarations.keys() != required.keys():
        missing = sorted(required.keys() - (declarations.keys() if isinstance(declarations, dict) else set()))
        raise ValueError("请为地点变化和人物登离场分别提交叙事依据。所需 ID：" + "、".join(missing or sorted(required)))
    evidence = {}
    updated = dict(known_locations)
    for actor, origin in required.items():
        declaration = declarations[actor]
        fields = {"from_location", "excerpt"}
        if (not isinstance(declaration, dict) or not fields <= declaration.keys() <= fields | {"destination_id"}
                or declaration["from_location"] != origin):
            raise ValueError(f"{actor} 的最后确认地点为 {origin or '未知'}。请核对实际如何到场或离场。")
        excerpt = declaration["excerpt"]
        if not isinstance(excerpt, str) or not 4 <= len(excerpt.strip()) <= 280:
            raise ValueError(f"{actor} 需要一段可在本轮叙事中原样呈现的实际移动或登离场描述。")
        evidence[actor] = {"from_location": origin, "excerpt": excerpt.strip()}
        if "destination_id" in declaration:
            destination = declaration["destination_id"]
            if (actor not in departures or not isinstance(destination, str)
                    or destination not in registered_scenes or destination == origin):
                raise ValueError("只有离开本场且已抵达其他登记地点的 NPC 可以填写 destination_id。")
            updated[actor] = destination
            evidence[actor]["destination_id"] = destination
    updated.update(dict.fromkeys(current_cast, location(after)))
    return updated, evidence


def check_delivery(answer, staged_update, rejected):
    if rejected:
        raise RuntimeError("场景或人物登离场未通过连续性校验。本轮未保存，请重试。")
    if staged_update:
        normalized = re.sub(r"\s+", " ", answer).strip()
        for change in staged_update["evidence"].values():
            if re.sub(r"\s+", " ", change["excerpt"]) not in normalized:
                raise RuntimeError("最终叙事缺少已登记的移动或登离场描述。本轮未保存，请重试。")
