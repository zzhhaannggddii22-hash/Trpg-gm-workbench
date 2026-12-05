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
    assert [item["status"] for item in results] == ["declined", "unavailable"]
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


def test_maneuver_and_immediate_attack_can_be_adopted_one_step_at_a_time():
    resources = {
        "characters": {"a": {"role": "companion", "hope": 1, "hope_max": 6, "stress": 4, "stress_max": 7}},
        "gm": {"fear": 0},
    }
    actions = {"deft_maneuvers": {}, "broadsword": {"trait_value": 2}}
    entries = {"a": {"l3_agent": {"resource_key": "a", "tactical_actions": actions}}}
    handoff = {"actor_id": "a", "focus": "tactical", "decision": "冲刺后看是否攻击", "observation": "近战落点可达",
               "combat": {"action": "deft_maneuvers", "target": "干石板", "reach": "far", "after_action": "broadsword",
                          "immediate_attack": {"target": "石壳兽", "reach": "melee", "difficulty": 0}}}
    handoff, = l3_npc.validate_handoffs({"actors": [handoff]}, entries, entries)
    assert "after_action" not in handoff["combat"]
    reply = {"actor_id": "a", **l3_npc.parse_performance(
        '{"combat_action":"deft_maneuvers","performance":"她贴着石板冲过去。","attack_performance":"她顺手挥剑。"}',
        combat_action="deft_maneuvers", immediate_attack=True,
    )}
    results, checkpoints = l3_combat.stage(resources, [handoff], [reply], entries, app._load_daggerheart_runtime_module)
    assert checkpoints[0]["characters"]["a"]["stress"] == 5
    assert checkpoints[0]["gm"] == resources["gm"]
    assert "阔剑" not in l3_combat.format_settlement(results, 1)
    assert "阔剑" in l3_combat.format_settlement(results, 2)
    roll = results[1]["roll"]
    assert roll["choices"]["total"] - roll["dice"]["hope"] - roll["dice"]["fear"] == 4
    assert l3_combat.public_performances([reply], results)[0]["followup"]["step"] == 2
    assert "roll" not in l3_combat.gm_receipts(results)[1]
    assert resources["characters"]["a"]["stress"] == 4
    assert "已在本次休息后使用" in l3_combat.unavailable_reason(checkpoints[0], "a", handoff["combat"], actions)


def test_skipped_action_sends_only_partner_reaction_to_gm():
    reply = {"actor_id": "a", **l3_npc.parse_performance(
        '{"combat_action":"broadsword","performance":"她挥剑。","fallback_performance":"她压下剑尖。"}',
        combat_action="broadsword", conditional=True,
    )}
    results = [{"actor_id": "a", "action": "broadsword", "status": "skipped", "after": "b", "depends_on_step": 1}]
    assert l3_combat.public_performances([reply], results) == [
        {"actor_id": "a", "status": "ok", "performance": "她压下剑尖。", "depends_on_step": 1},
    ]


def test_tactical_turn_with_difficulty_remains_in_live_scene():
    binding = {"status": "active", "system_id": "daggerheart"}
    action = "石壳兽要扑过去了，我留在入口不出手。艾妮娅可以沿干石板用灵巧机动接阔剑，难度 10。让两人各自判断。"
    actual = app._classify_context_route([{"role": "user", "content": action}], "campaign", binding)
    assert actual["profile"] == "rules_scene"
    assert "主 GM Skill（现场运行）" in actual["selected_sources"]
    question = app._classify_context_route(
        [{"role": "user", "content": "灵巧机动的规则和难度是什么？"}], "campaign", binding,
    )
    assert question["profile"] == "rules"


def test_pause_submits_reason_and_prompt_together_and_accepts_legacy_choice():
    plan = gm_turn.Plan(intent="continue_scene", goal="等待", actions=[], npc_ids=[])
    finish = gm_turn.Finish.model_validate({"actions": [], "pause": {"reason": "choice", "prompt": "你救人还是追击？"}})
    assert finish.resolve(plan)[1]["prompt"] == "你救人还是追击？"
    assert gm_turn.Finish(actions=[], wait="choice").resolve(plan)[0] == "你接下来怎么做？"
    assert "wait" not in gm_turn.FINISH_TOOL["parameters"]["properties"]
    assert set(gm_turn.FINISH_TOOL["parameters"]["$defs"]["Pause"]["required"]) == {"reason", "prompt"}


def test_preflight_prunes_impossible_dependencies_but_keeps_roll_dependent_action():
    entries = {
        "a": {"l3_agent": {"resource_key": "a", "tactical_actions": {"deft_maneuvers": {}, "broadsword": {}}}},
        "b": {"l3_agent": {"resource_key": "b", "tactical_actions": {"slumber": {}}}},
    }
    resources = {"characters": {
        "a": {"role": "companion", "l3_deft_used": True, "stress": 0, "stress_max": 7},
        "b": {"role": "companion"},
    }}
    actors = [
        {"actor_id": "a", "combat": {"action": "deft_maneuvers", "target": "走廊", "reach": "far"}},
        {"actor_id": "b", "combat": {"action": "slumber", "target": "兽", "reach": "adjacent", "difficulty": 12,
                                     "after": "a", "when": "success"}},
    ]
    _, blocked = l3_combat.prepare_handoffs(resources, actors, entries, "room")
    assert set(blocked) == {"a", "b"}
    actors[0]["combat"] = {"action": "broadsword", "target": "兽", "reach": "melee", "difficulty": 12}
    actors[1]["combat"]["when"] = "failure"
    _, blocked = l3_combat.prepare_handoffs(resources, actors, entries, "room")
    assert not blocked


def test_battlefield_remembers_enemy_identity_distance_and_hp_across_turns():
    resources = {
        "characters": {"a": {"role": "companion", "hope": 1, "hope_max": 6, "stress": 4, "stress_max": 7}},
        "gm": {"fear": 0},
        "damage_targets": {"shell": {"kind": "adversary", "hp_marked": 0, "hp_max": 6,
                                     "major_threshold": 7, "severe_threshold": 14}},
    }
    actions = {"slumber": {"trait_value": 2}, "broadsword": {"trait_value": 2}}
    entries = {"a": {"l3_agent": {"resource_key": "a", "tactical_actions": actions}}}
    spells = [{"actor_id": "a", "combat": {"action": "slumber", "target": "石壳兽", "target_id": "shell",
                                         "reach": "melee", "difficulty": 0}}]
    spells, blocked = l3_combat.prepare_handoffs(resources, spells, entries, "tower")
    results, checkpoints = l3_combat.stage(resources, spells, [{"combat_action": "slumber"}], entries,
                                           app._load_daggerheart_runtime_module, location="tower", blocked=blocked)
    assert results[0]["result"] == "success"
    first = checkpoints[-1]
    assert l3_combat.sleeping_targets(first, "tower") == {"shell": "石壳兽"}
    assert l3_combat.battlefield(first, "tower") == {"shell": {"name": "石壳兽", "reach": {"a": "melee"}}}

    attacks = [{"actor_id": "a", "combat": {"action": "broadsword", "target": "石壳兽", "difficulty": 0}}]
    prepared, blocked = l3_combat.prepare_handoffs(first, attacks, entries, "tower")
    assert not blocked
    assert prepared[0]["combat"]["target_id"] == "shell"
    assert prepared[0]["combat"]["reach"] == "melee"
    results, checkpoints = l3_combat.stage(first, prepared, [{"combat_action": "broadsword"}], entries,
                                           app._load_daggerheart_runtime_module, location="tower", blocked=blocked)
    assert results[0]["woke_target"]
    assert not l3_combat.sleeping_targets(checkpoints[-1], "tower")
    assert checkpoints[-1]["damage_targets"]["shell"]["hp_marked"] > 0
    assert resources["damage_targets"]["shell"]["hp_marked"] == 0
    assert l3_combat.known_targets(first, "other") == []
    further = gm_turn.BattlefieldUpdate(target_id="shell", actor_id="a", reach="far", evidence="退到门外。")
    moved = l3_combat.apply_battlefield_updates(first, "tower", [further], ["a"])
    assert "超出能力范围" in l3_combat.prepare_handoffs(moved, attacks, entries, "tower")[1]["a"]
