import os
import unittest

os.environ.setdefault("DAGGERHEART_RUNTIME_CLI", "/tmp/daggerheart-chat-runtime-test-cli.py")
from bridge_runner import build_character_status, enrich_request_from_binding, migrate_character_binding


def binding():
    return {
        "campaign_id": "test-campaign",
        "resource_authority": "private_bridge_runtime_state",
        "character_bindings": {
            "cangfa": {
                "display_name": "藏法",
                "sheet_id": "test-sheet",
                "sheet_revision": "test-revision",
                "static_sheet": {
                    "level": 1,
                    "tier": 1,
                    "traits": {"本能": 2, "灵巧": 1, "风度": 1},
                    "experiences": [
                        {"name": "高城社交礼仪", "value": 2},
                        {"name": "实战自保", "value": 2},
                    ],
                    "spellcast_trait": "本能",
                    "proficiency": 1,
                    "evasion": 10,
                    "primary_weapon": {
                        "name": "长杖（双手法杖）",
                        "attack_trait": "本能",
                        "damage_die_sides": 6,
                        "flat_damage": 3,
                        "damage_type": "magic",
                    },
                    "weapons": [{
                        "name": "短弓", "attack_trait": "灵巧",
                        "damage_die_sides": 8, "flat_damage": 1,
                        "damage_type": "physical",
                    }],
                }
            }
        }
    }


class BoundSheetResolutionTests(unittest.TestCase):
    def test_action_trait_and_experience_are_taken_from_bound_sheet(self):
        request = {
            "operation": "prepare_roll",
            "input": {
                "actor_id": "cangfa",
                "trait_name": "灵巧",
                "trait_value": 99,
                "experience_names": ["实战自保"],
            },
        }
        enrich_request_from_binding(request, binding())
        self.assertEqual(request["input"]["trait_value"], 1)
        self.assertEqual(request["input"]["experiences"], [
            {"name": "实战自保", "value": 2}
        ])
        self.assertNotIn("experience_names", request["input"])

    def test_quick_roll_uses_bound_trait_without_changing_the_fast_path(self):
        request = {
            "operation": "quick_roll",
            "input": {
                "actor_id": "cangfa",
                "trait_name": "灵巧",
                "trait_value": 999,
            },
        }
        enrich_request_from_binding(request, binding())
        self.assertEqual(request["input"]["trait_value"], 1)
        self.assertEqual(request["input"]["experiences"], [])

    def test_spellcast_trait_is_forced_to_subclass_trait(self):
        request = {
            "operation": "prepare_roll",
            "input": {
                "flow": "spellcast", "actor_id": "cangfa",
                "trait_name": "力量", "trait_value": 999,
            },
        }
        enrich_request_from_binding(request, binding())
        self.assertEqual(request["input"]["trait_name"], "本能")
        self.assertEqual(request["input"]["trait_value"], 2)

    def test_weapon_attack_and_damage_profile_are_bound_automatically(self):
        request = {
            "operation": "prepare_roll",
            "input": {"flow": "attack", "actor_id": "cangfa", "difficulty": 10},
        }
        enrich_request_from_binding(request, binding())
        self.assertEqual(request["input"]["trait_name"], "本能")
        self.assertEqual(request["input"]["trait_value"], 2)
        self.assertTrue(request["input"]["damage_roll_required"])

        damage_request = {
            "operation": "prepare_damage",
            "state": {
                "runtime_snapshot": {
                    "drafts": {
                        "attack-1": {
                            "flow": "attack", "actor_id": "cangfa",
                            "target_id": "enemy-1",
                        }
                    }
                }
            },
            "input": {"attack_roll_id": "attack-1"},
        }
        enrich_request_from_binding(damage_request, binding())
        self.assertEqual(damage_request["input"]["dice_groups"], [
            {"count": 1, "sides": 6, "source": "长杖（双手法杖）"}
        ])
        self.assertEqual(damage_request["input"]["flat_modifier"], 3)
        self.assertEqual(damage_request["input"]["damage_type"], "magic")
        self.assertEqual(damage_request["input"]["target_id"], "enemy-1")

    def test_selected_non_primary_weapon_profile_survives_to_damage(self):
        attack = {
            "operation": "prepare_roll",
            "input": {"flow": "attack", "actor_id": "cangfa", "difficulty": 10, "weapon_name": "短弓"},
        }
        enrich_request_from_binding(attack, binding())
        self.assertEqual(attack["input"]["trait_name"], "灵巧")
        self.assertEqual(attack["input"]["weapon_profile"]["name"], "短弓")
        damage_request = {
            "operation": "prepare_damage",
            "state": {"runtime_snapshot": {"drafts": {"attack-2": {
                "flow": "attack", "actor_id": "cangfa", "target_id": "enemy-2",
                "weapon_profile": attack["input"]["weapon_profile"],
            }}}},
            "input": {"attack_roll_id": "attack-2"},
        }
        enrich_request_from_binding(damage_request, binding())
        self.assertEqual(damage_request["input"]["dice_groups"], [
            {"count": 1, "sides": 8, "source": "短弓"}
        ])
        self.assertEqual(damage_request["input"]["flat_modifier"], 1)
        self.assertEqual(damage_request["input"]["damage_type"], "physical")

    def test_production_bridge_rejects_test_dice_injection(self):
        from bridge_runner import validate_production_request
        with self.assertRaisesRegex(ValueError, "rejects test_mode"):
            validate_production_request({"operation": "confirm_roll", "test_mode": True})
        with self.assertRaisesRegex(ValueError, "injected dice"):
            validate_production_request({"operation": "confirm_roll", "input": {"dice": {"hope": 1}}})
        with self.assertRaisesRegex(ValueError, "injected dice"):
            validate_production_request({"operation": "resolve_rest", "input": {"gm_fear_die": 2}})
        with self.assertRaisesRegex(ValueError, "injected dice"):
            validate_production_request({"operation": "resolve_death_move", "input": {"hope_die": 1}})
        with self.assertRaisesRegex(ValueError, "injected dice"):
            validate_production_request({"operation": "resolve_death_move", "input": {"fear_die": 1}})
        validate_production_request({"operation": "confirm_roll", "input": {"roll_id": "r-1"}})
        validate_production_request({
            "operation": "complete_blaze_of_glory",
            "input": {"character_id": "cangfa", "action_description": "Final action"},
        })
        validate_production_request({
            "operation": "add_countdown",
            "input": {
                "countdown_id": "random-clock", "name": "Random clock",
                "countdown_type": "long_term", "start_die_sides": 8,
                "effect": "Clock expires",
            },
        })
        validate_production_request({
            "operation": "advance_countdown",
            "input": {
                "countdown_id": "random-clock", "amount": 1,
                "source_event_id": "rest-event-1", "reason": "Long Rest",
            },
        })

    def test_rest_tier_and_pc_count_are_bound_not_user_supplied(self):
        request = {
            "operation": "resolve_rest",
            "input": {
                "rest_type": "short", "moves": [],
                "tiers": {"cangfa": 4}, "pc_count": 99,
            },
        }
        enrich_request_from_binding(request, binding())
        self.assertEqual(request["input"]["tiers"], {"cangfa": 1})
        self.assertEqual(request["input"]["pc_count"], 1)

    def test_death_move_level_is_always_taken_from_bound_sheet(self):
        request = {
            "operation": "resolve_death_move",
            "input": {"character_id": "cangfa", "choice": "avoid_death", "level": 10},
        }
        enrich_request_from_binding(request, binding())
        self.assertEqual(request["input"]["level"], 1)

    def test_adversary_attack_and_pc_damage_mapping_use_bound_character(self):
        attack = {
            "operation": "prepare_adversary_attack",
            "input": {"target_id": "cangfa", "target_evasion": 1},
        }
        enrich_request_from_binding(attack, binding())
        self.assertEqual(attack["input"]["target_evasion"], 10)

        damage = {
            "operation": "apply_damage",
            "input": {"target_id": "cangfa"},
        }
        enrich_request_from_binding(damage, binding())
        self.assertEqual(damage["input"]["damage_fields"]["cangfa"], {
            "hp": "characters.cangfa.hp",
            "armor_slots": "characters.cangfa.armor_slots_marked",
        })



class CharacterStatusProjectionTests(unittest.TestCase):
    def test_status_projects_hope_slots_vulnerability_scars_and_death_state(self):
        state = {
            "characters": {"cangfa": {
                "hope": 2, "hope_max": 5, "stress": 7, "stress_max": 7,
                "vulnerable": True, "death_status": "unconscious",
                "scars": [{"source": "avoid_death"}],
            }},
            "gm": {"fear": 2},
            "damage_targets": {"cangfa": {
                "hp_marked": 6, "hp_max": 6,
                "armor_slots": 2, "armor_slots_marked": 1,
            }},
        }
        projection = build_character_status(binding(), state, 10)
        status = projection["characters"]["cangfa"]
        self.assertEqual(status["hope_max"], 5)
        self.assertEqual(projection["resource_authority"], "private_bridge_runtime_state")
        self.assertEqual(projection["gm_fear_max"], 12)
        self.assertEqual(status["armor_slots_remaining"], 1)
        self.assertEqual(status["hp_marked"], 6)
        self.assertTrue(status["vulnerable"])
        self.assertEqual(status["death_status"], "unconscious")
        self.assertEqual(len(status["scars"]), 1)

class GMFearAdjustmentTests(unittest.TestCase):
    def test_spend_feature_cost_records_exact_delta(self):
        from bridge_runner import resolve_gm_fear_adjustment
        event = resolve_gm_fear_adjustment(2, -1, "Paid 1 Fear for Group Attack", "event-1", 9)
        self.assertEqual(event["before"], 2)
        self.assertEqual(event["delta"], -1)
        self.assertEqual(event["after"], 1)
        self.assertEqual(event["resource_path"], "runtime_state.gm.fear")

    def test_fear_adjustment_rejects_unaffordable_or_overflowing_changes(self):
        from bridge_runner import resolve_gm_fear_adjustment
        with self.assertRaisesRegex(ValueError, "Insufficient GM Fear"):
            resolve_gm_fear_adjustment(0, -1, "Group Attack", "event-2", 9)
        with self.assertRaisesRegex(ValueError, "cannot exceed 12"):
            resolve_gm_fear_adjustment(12, 1, "Rest gain", "event-3", 9)

    def test_fear_adjustment_requires_reason_and_nonzero_integer(self):
        from bridge_runner import resolve_gm_fear_adjustment
        with self.assertRaisesRegex(ValueError, "requires a reason"):
            resolve_gm_fear_adjustment(2, -1, " ", "event-4", 9)
        with self.assertRaisesRegex(ValueError, "non-zero integer"):
            resolve_gm_fear_adjustment(2, 0, "No-op", "event-5", 9)


class CharacterSheetMigrationTests(unittest.TestCase):
    def saved_state(self):
        return {
            "bound": True,
            "revision": 8,
            "binding": {
                "campaign_id": "daggerheart-the-unfinished-journey",
                "campaign_name": "未竟之旅",
                "ruleset": "daggerheart",
                "ruleset_version": "zh-CN-1.3",
                "resource_authority": "private_bridge_runtime_state",
                "character_bindings": {
                    "cangfa": {
                        "display_name": "藏法",
                        "sheet_id": "unfinished-journey-cangfa-v1",
                        "sheet_revision": "old-revision",
                        "source_ref": "old-source",
                        "static_sheet": {"identity": {"name": "藏法"}},
                        "resource_paths": {"hope": "runtime_state.characters.cangfa.hope"},
                    }
                },
            },
            "runtime_state": {
                "characters": {"cangfa": {
                    "character_id": "cangfa", "hope": 2, "stress": 0,
                    "stress_max": 6, "vulnerable": False,
                }},
                "damage_targets": {"cangfa": {
                    "target_id": "cangfa", "kind": "pc", "hp_marked": 0,
                    "hp_max": 6, "major_threshold": 7, "severe_threshold": 13,
                    "armor_slots": 2, "armor_slots_marked": 0,
                    "armor_slots_per_hit_limit": 1, "armor_reduction_per_slot": 1,
                    "resistances": [], "immunities": [],
                }},
                "gm": {"fear": 0},
                "runtime_snapshot": {"drafts": {"keep-me": {"status": "draft"}}},
            },
            "processed_requests": {},
            "last_archived_campaign": None,
        }

    def request(self):
        return {
            "request_id": "migration-test-01",
            "input": {
                "character_id": "cangfa",
                "expected_sheet_id": "unfinished-journey-cangfa-v1",
                "expected_sheet_revision": "old-revision",
                "expected_source_ref": "old-source",
                "sheet_id": "unfinished-journey-cangfa-v1",
                "sheet_revision": "new-revision",
                "source_ref": "canonical-source",
                "display_name": "藏法",
                "stress_max": 7,
                "static_sheet": {
                    "identity": {"name": "藏法", "former_identity": "奥兰"},
                    "ancestry_features": [{"name": "精力充沛"}, {"name": "随机应变"}],
                    "community_feature": {"name": "高人一等"},
                    "traits": {"本能": 2},
                    "experiences": [{"name": "实战自保", "value": 2}],
                    "class": "术士",
                    "class_features": [{"name": "奥术感应"}],
                    "hope_feature": {"name": "无常魔法"},
                    "subclass": "原初起源",
                    "subclass_features": [{"name": "操纵魔法"}],
                    "spellcast_trait": "本能",
                    "domains": ["奥术", "午夜"],
                    "domain_cards": [{"name": "释放混沌"}, {"name": "墙面行走"}],
                    "primary_weapon": {"name": "长杖（双手法杖）"},
                    "armor": {
                        "name": "法师布衣（法师长袍）",
                        "armor_slots": 3, "armor_reduction_per_slot": 2,
                        "armor_slots_per_hit_limit": 1,
                        "final_thresholds": {"major": 8, "severe": 14},
                    },
                    "hp_max": 7,
                    "inventory": [{"name": "家族戒指"}],
                    "level": 1, "tier": 1, "proficiency": 1, "evasion": 10,
                },
            },
        }

    def test_migration_updates_static_binding_and_stress_cap_only(self):
        saved = self.saved_state()
        migrated, response = migrate_character_binding(saved, self.request(), "fingerprint")
        self.assertEqual(migrated["revision"], 9)
        self.assertEqual(migrated["binding"]["character_bindings"]["cangfa"]["source_ref"], "canonical-source")
        self.assertEqual(migrated["binding"]["character_bindings"]["cangfa"]["static_sheet"]["ancestry_features"][0]["name"], "精力充沛")
        self.assertEqual(migrated["runtime_state"]["characters"]["cangfa"]["stress_max"], 7)
        self.assertEqual(migrated["runtime_state"]["characters"]["cangfa"]["stress"], 0)
        self.assertEqual(migrated["runtime_state"]["characters"]["cangfa"]["hope"], 2)
        self.assertEqual(migrated["runtime_state"]["damage_targets"]["cangfa"]["hp_marked"], 0)
        self.assertEqual(migrated["runtime_state"]["damage_targets"]["cangfa"]["hp_max"], 7)
        self.assertEqual(migrated["runtime_state"]["damage_targets"]["cangfa"]["armor_slots"], 3)
        self.assertEqual(migrated["runtime_state"]["damage_targets"]["cangfa"]["armor_reduction_per_slot"], 2)
        self.assertEqual(migrated["runtime_state"]["damage_targets"]["cangfa"]["major_threshold"], 8)
        self.assertEqual(migrated["runtime_state"]["damage_targets"]["cangfa"]["severe_threshold"], 14)
        self.assertEqual(migrated["runtime_state"]["damage_targets"]["cangfa"]["armor_slots_marked"], 0)
        self.assertEqual(migrated["runtime_state"]["gm"]["fear"], 0)
        self.assertEqual(migrated["runtime_state"]["runtime_snapshot"], saved["runtime_state"]["runtime_snapshot"])
        self.assertTrue(response["migration"]["dynamic_resources_preserved"])
        self.assertEqual(response["character_status"]["characters"]["cangfa"]["stress_max"], 7)

    def test_migration_rejects_stale_expected_source(self):
        request = self.request()
        request["input"]["expected_sheet_revision"] = "not-current"
        with self.assertRaisesRegex(RuntimeError, "MIGRATION_SOURCE_CONFLICT"):
            migrate_character_binding(self.saved_state(), request, "fingerprint")

    def test_migration_rejects_stress_cap_below_current_stress(self):
        saved = self.saved_state()
        saved["runtime_state"]["characters"]["cangfa"]["stress"] = 2
        request = self.request()
        request["input"]["stress_max"] = 1
        with self.assertRaisesRegex(ValueError, "outside the migrated"):
            migrate_character_binding(saved, request, "fingerprint")

    def test_migration_recomputes_vulnerable_when_stress_cap_increases(self):
        saved = self.saved_state()
        saved["runtime_state"]["characters"]["cangfa"]["stress"] = 6
        saved["runtime_state"]["characters"]["cangfa"]["vulnerable"] = True
        migrated, _ = migrate_character_binding(saved, self.request(), "fingerprint")
        actor = migrated["runtime_state"]["characters"]["cangfa"]
        self.assertEqual(actor["stress"], 6)
        self.assertEqual(actor["stress_max"], 7)
        self.assertFalse(actor["vulnerable"])

    def test_migration_rejects_armor_change_that_would_erase_marked_slots(self):
        saved = self.saved_state()
        saved["runtime_state"]["damage_targets"]["cangfa"]["armor_slots_marked"] = 2
        request = self.request()
        request["input"]["static_sheet"]["armor"]["armor_slots"] = 1
        with self.assertRaisesRegex(ValueError, "Marked Armor Slots exceed"):
            migrate_character_binding(saved, request, "fingerprint")

    def test_migration_rejects_incomplete_or_mutable_static_sheet(self):
        request = self.request()
        request["input"]["static_sheet"].pop("community_feature")
        with self.assertRaisesRegex(ValueError, "missing"):
            migrate_character_binding(self.saved_state(), request, "fingerprint")
        request = self.request()
        request["input"]["static_sheet"]["stress"] = 0
        with self.assertRaisesRegex(ValueError, "mutable resource"):
            migrate_character_binding(self.saved_state(), request, "fingerprint")



class AdaptabilityRerollTests(unittest.TestCase):
    def saved(self, result_delta=None, hope=2, stress=0, fear=0, last_operation="confirm_roll"):
        from bridge_runner import build_adaptability_reroll_plan
        draft = {
            "flow": "action", "actor_id": "cangfa", "description": "Cross the unstable bridge",
            "difficulty": 12, "trait_name": "灵巧", "trait_value": 1,
            "damage_roll_required": False, "target_id": None, "difficulty_visible": True,
            "modifiers": [], "experiences": [{"name": "实战自保", "value": 2}],
            "advantage_sources": [], "disadvantage_sources": [], "help_character_ids": [],
            "status": "committed",
        }
        return {
            "revision": 9,
            "last_operation": last_operation,
            "last_host_events": [{"event_type": "roll_resolved", "roll_id": "roll-1"}],
            "binding": {
                "character_bindings": {
                    "cangfa": {
                        "static_sheet": {
                            "ancestry_features": [{"name": "随机应变", "english_name": "Adaptability"}]
                        }
                    }
                }
            },
            "runtime_state": {
                "characters": {"cangfa": {"hope": hope, "stress": stress, "stress_max": 7}},
                "gm": {"fear": fear},
                "runtime_snapshot": {
                    "drafts": {"roll-1": draft},
                    "results": {
                        "roll-1": {
                            "status": "committed", "success": False, "critical": False,
                            "resource_delta": result_delta or {"hope": 0, "fear": 0, "stress": 0},
                        }
                    },
                },
            },
        }

    def test_failure_with_hope_reverses_only_outcome_and_marks_stress(self):
        from bridge_runner import build_adaptability_reroll_plan
        saved = self.saved({"hope": 0, "fear": 0, "stress": 0}, hope=2)
        plan = build_adaptability_reroll_plan(saved, "roll-1", "adapt-1")
        actor = plan["working_state"]["characters"]["cangfa"]
        self.assertEqual(actor["hope"], 1)  # Experience cost remains paid; original Hope gain is reversed.
        self.assertEqual(actor["stress"], 1)
        self.assertEqual(plan["roll_input"]["experiences"], [])
        self.assertEqual(plan["roll_input"]["modifiers"], [{"source": "Experience: 实战自保", "value": 2}])
        self.assertEqual(plan["event"]["delta"], {"hope": -1, "stress": 1, "fear": 0})

    def test_failure_with_fear_reverses_fear_without_refunding_experience(self):
        from bridge_runner import build_adaptability_reroll_plan
        saved = self.saved({"hope": -1, "fear": 1, "stress": 0}, hope=1, fear=1)
        plan = build_adaptability_reroll_plan(saved, "roll-1", "adapt-2")
        self.assertEqual(plan["working_state"]["characters"]["cangfa"]["hope"], 1)
        self.assertEqual(plan["working_state"]["gm"]["fear"], 0)
        self.assertEqual(plan["working_state"]["characters"]["cangfa"]["stress"], 1)

    def test_second_reroll_does_not_charge_experience_cost_again(self):
        from bridge_runner import build_adaptability_reroll_plan
        saved = self.saved({"hope": 1, "fear": 0, "stress": 0}, hope=2, stress=1, last_operation="adaptability_reroll")
        first_id = "roll-1-adaptability-1-r10"
        saved["last_host_events"] = [{"event_type": "roll_resolved", "roll_id": first_id}]
        snap = saved["runtime_state"]["runtime_snapshot"]
        snap["drafts"][first_id] = {"flow": "action", "actor_id": "cangfa", "status": "committed"}
        snap["results"][first_id] = {
            "status": "committed", "success": False, "critical": False,
            "resource_delta": {"hope": 1, "fear": 0, "stress": 0},
        }
        saved["adaptability_rerolls"] = {
            "roll-1": {
                "source_roll_id": "roll-1",
                "original_draft": snap["drafts"]["roll-1"],
                "latest_roll_id": first_id,
                "reroll_count": 1,
                "replaced_roll_ids": ["roll-1"],
            }
        }
        plan = build_adaptability_reroll_plan(saved, "roll-1", "adapt-3")
        self.assertEqual(plan["working_state"]["characters"]["cangfa"]["hope"], 1)
        self.assertEqual(plan["working_state"]["characters"]["cangfa"]["stress"], 2)
        self.assertEqual(plan["event"]["delta"]["hope"], -1)

    def test_adaptability_requires_free_stress_and_latest_failure(self):
        from bridge_runner import build_adaptability_reroll_plan
        full = self.saved({"hope": 0, "fear": 0, "stress": 0}, hope=2, stress=7)
        with self.assertRaisesRegex(ValueError, "available Stress"):
            build_adaptability_reroll_plan(full, "roll-1", "adapt-4")
        stale = self.saved({"hope": 0, "fear": 0, "stress": 0}, hope=2)
        stale["last_operation"] = "read_status"
        with self.assertRaisesRegex(RuntimeError, "WINDOW_CLOSED"):
            build_adaptability_reroll_plan(stale, "roll-1", "adapt-5")

    def test_failed_experience_roll_shows_adaptability_choice(self):
        from bridge_runner import attach_adaptability_notice
        card = {"component": "DaggerheartRollCard", "data": {}}
        draft = {"experiences": [{"name": "实战自保", "value": 2}]}
        result = {"success": False}
        static = {"ancestry_features": [{"name": "随机应变", "english_name": "Adaptability"}]}
        actor = {"stress": 0, "stress_max": 7}
        attach_adaptability_notice(card, draft, result, static, actor)
        self.assertIn("随机应变", card["data"]["pending_notice"])




class VolatileMagicTests(unittest.TestCase):
    def saved(self, hope=5, damage_type="magic"):
        return {
            "revision": 9,
            "last_operation": "roll_damage",
            "last_player_card": {"component": "DaggerheartDamageCard", "data": {"damage_id": "damage-1"}},
            "binding": {
                "character_bindings": {
                    "cangfa": {
                        "static_sheet": {
                            "hope_feature": {"name": "无常魔法", "english_name": "Volatile Magic", "cost": 3}
                        }
                    }
                }
            },
            "runtime_state": {
                "characters": {"cangfa": {"hope": hope, "stress": 0, "stress_max": 7}},
                "gm": {"fear": 0},
                "runtime_snapshot": {
                    "drafts": {"attack-1": {"actor_id": "cangfa", "flow": "attack"}},
                    "damage_drafts": {
                        "damage-1": {
                            "attack_roll_id": "attack-1", "target_id": "enemy-1",
                            "dice_groups": [{"count": 2, "sides": 6, "source": "长杖"}],
                            "flat_modifier": 3, "damage_type": damage_type,
                            "critical": False, "status": "rolled",
                        }
                    },
                    "damage_results": {
                        "damage-1": {
                            "damage_id": "damage-1", "attack_roll_id": "attack-1",
                            "target_id": "enemy-1", "damage_type": damage_type,
                            "groups": [{
                                "count": 2, "sides": 6, "source": "长杖",
                                "dice": [2, 5], "subtotal": 7, "maximum": 12,
                            }],
                            "dice_total": 7, "flat_modifier": 3, "critical": False,
                            "critical_bonus": 0, "total": 10, "status": "resolved",
                            "application_status": "pending",
                        }
                    },
                },
            },
        }

    def test_plan_spends_three_hope_and_selects_requested_dice(self):
        from bridge_runner import build_volatile_magic_plan
        plan = build_volatile_magic_plan(self.saved(), "damage-1", [{"group": 0, "die": 1}], "vm-1")
        self.assertEqual(plan["working_state"]["characters"]["cangfa"]["hope"], 2)
        self.assertEqual(plan["prepare_input"]["dice_groups"], [{"count": 1, "sides": 6, "source": "长杖"}])
        self.assertEqual(plan["event"]["delta"], {"hope": -3})

    def test_combined_damage_replaces_only_selected_die_and_recalculates_total(self):
        from bridge_runner import combine_volatile_magic_result
        original = self.saved()["runtime_state"]["runtime_snapshot"]["damage_results"]["damage-1"]
        selected = {"groups": [{"dice": [6]}]}
        combined = combine_volatile_magic_result(
            original, selected, [{"group": 0, "die_indices": [1]}], "damage-1-volatile"
        )
        self.assertEqual(combined["groups"][0]["dice"], [2, 6])
        self.assertEqual(combined["dice_total"], 8)
        self.assertEqual(combined["total"], 11)
        self.assertEqual(combined["application_status"], "pending")

    def test_critical_damage_keeps_full_critical_bonus_after_partial_reroll(self):
        from bridge_runner import combine_volatile_magic_result
        original = self.saved()["runtime_state"]["runtime_snapshot"]["damage_results"]["damage-1"]
        original["critical"] = True
        selected = {"groups": [{"dice": [6]}]}
        combined = combine_volatile_magic_result(
            original, selected, [{"group": 0, "die_indices": [1]}], "damage-1-volatile"
        )
        self.assertEqual(combined["critical_bonus"], 12)
        self.assertEqual(combined["total"], 23)

    def test_plan_rejects_non_magic_damage_insufficient_hope_and_bad_indices(self):
        from bridge_runner import build_volatile_magic_plan
        with self.assertRaisesRegex(ValueError, "only applies to magic"):
            build_volatile_magic_plan(self.saved(damage_type="physical"), "damage-1", [{"group": 0, "die": 0}], "vm-2")
        with self.assertRaisesRegex(ValueError, "requires 3 available Hope"):
            build_volatile_magic_plan(self.saved(hope=2), "damage-1", [{"group": 0, "die": 0}], "vm-3")
        with self.assertRaisesRegex(ValueError, "Invalid"):
            build_volatile_magic_plan(self.saved(), "damage-1", [{"group": 0, "die": 2}], "vm-4")

    def test_volatile_magic_notice_requires_magic_damage_and_three_hope(self):
        from bridge_runner import attach_volatile_magic_notice
        card = {"component": "DaggerheartDamageCard", "data": {}}
        draft = {"damage_type": "magic"}
        result = {"status": "resolved", "application_status": "pending", "damage_type": "magic"}
        static = {"hope_feature": {"name": "无常魔法", "english_name": "Volatile Magic"}}
        attach_volatile_magic_notice(card, draft, result, static, {"hope": 3})
        self.assertIn("3 Hope", card["data"]["pending_notice"])

    def test_character_resource_adjustment_enforces_caps_and_affordability(self):
        from bridge_runner import resolve_character_resource_adjustment
        event = resolve_character_resource_adjustment(5, 2, 6, "Channel Raw Power", "res-1", 10, "runtime_state.characters.cangfa.hope")
        self.assertEqual(event["after"], 6)
        self.assertEqual(event["delta"], 1)
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            resolve_character_resource_adjustment(0, -1, 7, "Manipulate Magic", "res-2", 10, "runtime_state.characters.cangfa.stress")
        with self.assertRaisesRegex(ValueError, "requires a reason"):
            resolve_character_resource_adjustment(2, -1, 6, " ", "res-3", 10, "runtime_state.characters.cangfa.hope")




class HealingTests(unittest.TestCase):
    def test_small_healing_potion_caps_at_marked_hp(self):
        from bridge_runner import resolve_healing
        event = resolve_healing(
            2, 6, 4, "小型治疗药剂", "heal-1", 11,
            "runtime_state.damage_targets.cangfa.hp_marked",
        )
        self.assertEqual(event["rolled_healing"], 4)
        self.assertEqual(event["actual_healing"], 2)
        self.assertEqual(event["hp_marked_after"], 0)
        self.assertEqual(event["hp_marked_delta"], -2)

    def test_healing_reduces_hp_marks_without_exceeding_maximum(self):
        from bridge_runner import resolve_healing
        event = resolve_healing(
            5, 6, 2, "小型治疗药剂", "heal-2", 11,
            "runtime_state.damage_targets.cangfa.hp_marked",
        )
        self.assertEqual(event["actual_healing"], 2)
        self.assertEqual(event["hp_marked_after"], 3)

    def test_healing_requires_damage_and_a_source(self):
        from bridge_runner import resolve_healing
        with self.assertRaisesRegex(ValueError, "No marked HP"):
            resolve_healing(0, 6, 4, "小型治疗药剂", "heal-3", 11, "hp")
        with self.assertRaisesRegex(ValueError, "requires a source"):
            resolve_healing(2, 6, 4, " ", "heal-4", 11, "hp")



if __name__ == "__main__":
    unittest.main()
