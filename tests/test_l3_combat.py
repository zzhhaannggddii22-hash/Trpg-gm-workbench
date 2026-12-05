from copy import deepcopy

import pytest

from server import app, gm_turn, l3_combat, l3_npc


def test_combat_previews_leave_ledger_intact_and_allow_cancelled_suffix():
    resources = {
        "characters": {
            "a": {"role": "companion", "hope": 1, "hope_max": 6, "stress": 4, "stress_max": 7},
            "b": {"role": "companion", "hope": 2, "hope_max": 6, "stress": 5, "stress_max": 6},
        },
        "gm": {"fear": 0},
    }
    entries = {
        "npc.a": {"name": "艾妮娅", "l3_agent": {"resource_key": "a", "tactical_actions": {"deft_maneuvers": {}}}},
        "npc.b": {"name": "莉赛特", "l3_agent": {"resource_key": "b", "tactical_actions": {"slumber": {"trait_value": 2}}}},
    }
    actors = [
        {"actor_id": "npc.a", "focus": "tactical", "decision": "护住搬运工", "observation": "看得见干石板",
         "combat": {"action": "deft_maneuvers", "target": "干石板", "reach": "far", "after": "", "when": "success"}},
        {"actor_id": "npc.b", "focus": "tactical", "decision": "等同伴到位", "observation": "目标在邻近",
         "combat": {"action": "slumber", "target": "石壳兽", "reach": "adjacent", "difficulty": 0,
                    "after": "npc.a", "when": "success"}},
    ]
    l3_npc.validate_handoffs({"actors": actors}, entries, entries)
    selected = [{"combat_action": "deft_maneuvers"}, {"combat_action": "slumber"}]
    original = deepcopy(resources)
    results, checkpoints = l3_combat.stage(resources, actors, selected, entries, app._load_daggerheart_runtime_module)
    assert [item["step"] for item in results] == [1, 2]
    assert "dice" in results[1]["roll"]
    assert resources == original
    assert checkpoints[0]["characters"]["a"]["stress"] == 5
    assert checkpoints[0]["characters"]["b"] == original["characters"]["b"]
    assert checkpoints[0]["gm"] == original["gm"]
    assert l3_combat.format_settlement(results, 1) == (
        "### 战斗结算\n\n- **艾妮娅 · 灵巧机动** · 到位 · 无需检定 · 压力 4 → 5"
    )
    assert l3_combat.format_settlement(results, 0) == ""
    settlement = l3_combat.format_settlement(results, 2)
    assert f"**莉赛特 · 睡眠术** · {results[1]['roll']['result']}" in settlement
    assert "陷入睡眠" in settlement and "难度" not in settlement

    results, checkpoints = l3_combat.stage(
        resources, actors, [{"combat_action": None}, selected[1]], entries, app._load_daggerheart_runtime_module,
    )
    assert [item["status"] for item in results] == ["declined", "skipped"]
    assert checkpoints == []
    assert resources == original

    actors = [actors[1], actors[0]]
    actors[0]["combat"] = {"action": "slumber", "target": "石壳兽", "reach": "adjacent", "difficulty": 0}
    actors[1]["combat"] = {"action": "broadsword", "target": "石壳兽", "reach": "melee", "difficulty": 0,
                           "after": "npc.b", "when": "failure"}
    entries["npc.a"]["l3_agent"]["tactical_actions"]["broadsword"] = {"trait_value": 2}
    options = [selected[1], {"combat_action": "broadsword", "empower_damage": True}]
    results, checkpoints = l3_combat.stage(resources, actors, options, entries, app._load_daggerheart_runtime_module)
    assert results[0]["result"] == "success" and results[1]["status"] == "skipped"
    assert len(checkpoints) == 1 and checkpoints[0]["characters"]["a"] == resources["characters"]["a"]
    assert l3_combat.format_settlement(results, 1).endswith(
        "- **艾妮娅 · 阔剑** · 前置条件未满足，未行动，资源未变"
    )

    actors[1]["combat"].pop("after")
    actors[1]["combat"].pop("when")
    results, checkpoints = l3_combat.stage(resources, actors, options, entries, app._load_daggerheart_runtime_module)
    attack = results[1]
    assert attack["result"] == "success" and attack["damage"]["groups"][0]["count"] == 2
    assert attack["stress_cost"] == 1
    dice = attack["roll"]["dice"]
    stress_cleared_on_critical = int(dice["hope"] == dice["fear"])
    assert checkpoints[1]["characters"]["a"]["stress"] == 5 - stress_cleared_on_critical
    assert resources == original

    resources["damage_targets"] = {"shell": {
        "kind": "adversary", "hp_marked": 0, "hp_max": 5, "major_threshold": 7, "severe_threshold": 14,
    }}
    for actor in actors:
        actor["combat"]["target_id"] = "shell"
    results, checkpoints = l3_combat.stage(
        resources, actors, options, entries, app._load_daggerheart_runtime_module, location="tower",
    )
    assert l3_combat.sleeping_targets(checkpoints[0], "tower") == {"shell": "石壳兽"}
    assert l3_combat.sleeping_targets(checkpoints[0], "street") == {}
    assert results[1]["target_hp_marked"] > 0
    assert "受伤惊醒" in l3_combat.format_settlement(results, 2)
    assert l3_combat.sleeping_targets(checkpoints[1], "tower") == {}
    assert resources["damage_targets"]["shell"]["hp_marked"] == 0
    assert checkpoints[1]["damage_targets"]["shell"]["hp_marked"] == results[1]["target_hp_marked"]

    results, checkpoints = l3_combat.stage(
        resources, actors, [{"status": "unavailable"}, options[1]], entries, app._load_daggerheart_runtime_module,
    )
    assert [item["status"] for item in results] == ["unavailable", "staged"]
    assert len(checkpoints) == 1


def test_rest_and_spending_fear_update_only_confirmed_targets_and_resources():
    resources = {
        "characters": {"a": {"role": "companion", "l3_deft_used": True, "stress": 3}},
        "combat_sleep": {"tower": {"shell": "石壳兽"}, "street": {"watch": "守卫"}},
        "gm": {"fear": 1},
    }
    wake = gm_turn.WakeTarget(target_id="shell", cause="fear", evidence="石壳兽睁开眼。")
    with pytest.raises(ValueError, match="当前地点"):
        l3_combat.apply_followup(resources, "street", recover=["a"], wake=[wake])
    updated = l3_combat.apply_followup(resources, "tower", recover=["a"], wake=[wake])
    assert updated["characters"]["a"] == {"role": "companion", "stress": 3}
    assert updated["gm"]["fear"] == 0
    assert updated["combat_sleep"] == {"street": {"watch": "守卫"}}
    assert resources["characters"]["a"]["l3_deft_used"]
    assert resources["gm"]["fear"] == 1
