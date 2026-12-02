"""Automated conformance tests for the Daggerheart roll runtime adapter."""
import sys
import unittest
from pathlib import Path

RUNTIME_DIR = Path(__file__).resolve().parents[1] / "Systems" / "Daggerheart" / "Runtime"
sys.path.insert(0, str(RUNTIME_DIR))
from roll_runtime import CharacterState, DamageTargetState, GMState, DaggerheartRollRuntime, resolve_roll_shortcut


class DaggerheartRollRuntimeTests(unittest.TestCase):
    def make_runtime(self, *, character_id="pc", hope=2, stress=0, fear=0, helpers=None):
        characters = {character_id: CharacterState(character_id, hope=hope, stress=stress)}
        for helper_id, helper_hope in (helpers or {}).items():
            characters[helper_id] = CharacterState(helper_id, hope=helper_hope)
        return DaggerheartRollRuntime(characters, GMState(fear=fear))

    def draft(self, runtime, **kwargs):
        values = dict(actor_id="pc", description="测试行动", difficulty=10,
                      trait_name="敏捷", trait_value=2, roll_id="roll-1")
        values.update(kwargs)
        return runtime.prepare(**values)

    def test_01_success_with_hope_increases_hope(self):
        rt = self.make_runtime(hope=2)
        self.draft(rt)
        result = rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.commit("roll-1")
        self.assertEqual(result["result"], "success_with_hope")
        self.assertEqual(rt.characters["pc"].hope, 3)
        self.assertEqual(rt.gm.fear, 0)

    def test_02_success_with_fear_preserves_success_and_increases_fear(self):
        rt = self.make_runtime()
        self.draft(rt)
        result = rt.roll("roll-1", dice={"hope": 2, "fear": 8})
        rt.commit("roll-1")
        self.assertTrue(result["success"])
        self.assertEqual(result["result"], "success_with_fear")
        self.assertEqual(rt.gm.fear, 1)

    def test_03_failure_with_hope_increases_hope(self):
        rt = self.make_runtime()
        self.draft(rt, difficulty=30)
        result = rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.commit("roll-1")
        self.assertFalse(result["success"])
        self.assertEqual(result["result"], "failure_with_hope")
        self.assertEqual(rt.characters["pc"].hope, 3)

    def test_04_failure_with_fear_increases_fear(self):
        rt = self.make_runtime()
        self.draft(rt, difficulty=30)
        result = rt.roll("roll-1", dice={"hope": 2, "fear": 8})
        rt.commit("roll-1")
        self.assertEqual(result["result"], "failure_with_fear")
        self.assertEqual(rt.gm.fear, 1)

    def test_05_critical_is_success_even_below_difficulty(self):
        rt = self.make_runtime()
        self.draft(rt, difficulty=30)
        result = rt.roll("roll-1", dice={"hope": 4, "fear": 4})
        rt.commit("roll-1")
        self.assertTrue(result["success"])
        self.assertEqual(result["result"], "critical_success")

    def test_06_critical_gains_hope_and_clears_one_stress(self):
        rt = self.make_runtime(hope=2, stress=3)
        self.draft(rt)
        rt.roll("roll-1", dice={"hope": 6, "fear": 6})
        event = rt.commit("roll-1")
        self.assertEqual((rt.characters["pc"].hope, rt.characters["pc"].stress), (3, 2))
        self.assertEqual(event["delta"]["stress"], -1)

    def test_07_critical_leaves_stress_at_zero(self):
        rt = self.make_runtime(stress=0)
        self.draft(rt)
        rt.roll("roll-1", dice={"hope": 5, "fear": 5})
        rt.commit("roll-1")
        self.assertEqual(rt.characters["pc"].stress, 0)

    def test_08_critical_clears_vulnerable_when_stress_was_full(self):
        rt = self.make_runtime(stress=6)
        rt.characters["pc"].vulnerable = True
        self.draft(rt)
        rt.roll("roll-1", dice={"hope": 7, "fear": 7})
        rt.commit("roll-1")
        self.assertFalse(rt.characters["pc"].vulnerable)

    def test_09_hope_cap_records_actual_delta(self):
        rt = self.make_runtime(hope=6)
        self.draft(rt)
        rt.roll("roll-1", dice={"hope": 9, "fear": 1})
        event = rt.commit("roll-1")
        self.assertEqual((rt.characters["pc"].hope, event["delta"]["hope"]), (6, 0))

    def test_10_fear_cap_records_actual_delta(self):
        rt = self.make_runtime(fear=12)
        self.draft(rt)
        rt.roll("roll-1", dice={"hope": 1, "fear": 9})
        event = rt.commit("roll-1")
        self.assertEqual((rt.gm.fear, event["delta"]["fear"]), (12, 0))

    def test_11_reaction_success_does_not_change_resources(self):
        rt = self.make_runtime(hope=2, fear=3)
        self.draft(rt, flow="reaction")
        result = rt.roll("roll-1", dice={"hope": 9, "fear": 1})
        rt.commit("roll-1")
        self.assertEqual(result["result"], "reaction_success")
        self.assertEqual((rt.characters["pc-target"].hope, rt.gm.fear), (2, 3))

    def test_12_reaction_failure_does_not_change_resources(self):
        rt = self.make_runtime(hope=2, fear=3)
        self.draft(rt, flow="reaction", difficulty=30)
        result = rt.roll("roll-1", dice={"hope": 1, "fear": 9})
        rt.commit("roll-1")
        self.assertEqual(result["result"], "reaction_failure")
        self.assertEqual((rt.characters["pc"].hope, rt.gm.fear), (2, 3))

    def test_13_reaction_critical_does_not_award_hope_or_clear_stress(self):
        rt = self.make_runtime(hope=2, stress=4, fear=3)
        self.draft(rt, flow="reaction", difficulty=30)
        result = rt.roll("roll-1", dice={"hope": 3, "fear": 3})
        rt.commit("roll-1")
        self.assertEqual(result["result"], "reaction_critical")
        self.assertEqual((rt.characters["pc"].hope, rt.characters["pc"].stress, rt.gm.fear), (2, 4, 3))

    def test_14_equal_difficulty_is_success(self):
        rt = self.make_runtime()
        self.draft(rt, difficulty=12, trait_value=0)
        result = rt.roll("roll-1", dice={"hope": 7, "fear": 5})
        self.assertTrue(result["success"])

    def test_15_advantage_and_disadvantage_cancel(self):
        rt = self.make_runtime()
        self.draft(rt, advantage_sources=["high ground"], disadvantage_sources=["darkness"])
        card = rt.render_payload("roll-1", viewer="gm")["data"]
        self.assertEqual(card["advantage_state"], "none")
        result = rt.roll("roll-1", dice={"hope": 5, "fear": 2, "advantage": 6})
        self.assertIsNone(result["dice"]["selected_bonus_die"])
        self.assertEqual(result["total"], 9)

    def test_16_advantage_adds_one_d6(self):
        rt = self.make_runtime()
        self.draft(rt, advantage_sources=["helpful position"])
        result = rt.roll("roll-1", dice={"hope": 4, "fear": 2, "advantage": 5})
        self.assertEqual(result["total"], 13)
        self.assertEqual(result["dice"]["selected_bonus_die"], 5)

    def test_17_disadvantage_subtracts_one_d6(self):
        rt = self.make_runtime()
        self.draft(rt, disadvantage_sources=["poor visibility"])
        result = rt.roll("roll-1", dice={"hope": 8, "fear": 2, "advantage": 5})
        self.assertEqual(result["total"], 7)

    def test_18_multiple_helpers_pay_once_and_only_highest_die_applies(self):
        rt = self.make_runtime(helpers={"ally-a": 2, "ally-b": 1})
        self.draft(rt, help_character_ids=["ally-a", "ally-b"])
        result = rt.roll("roll-1", dice={"hope": 5, "fear": 2, "help": [2, 6]})
        self.assertEqual(result["total"], 15)
        self.assertEqual(result["resource_delta"]["helpers"], {"ally-a": -1, "ally-b": -1})
        self.assertEqual((rt.characters["ally-a"].hope, rt.characters["ally-b"].hope), (1, 0))
        rt.commit("roll-1")
        self.assertEqual((rt.characters["ally-a"].hope, rt.characters["ally-b"].hope), (1, 0))

    def test_19_cancelled_draft_has_no_state_side_effects(self):
        rt = self.make_runtime()
        self.draft(rt, help_character_ids=[])
        rt.cancel("roll-1")
        self.assertEqual((rt.characters["pc"].hope, rt.gm.fear), (2, 0))
        with self.assertRaises(ValueError):
            rt.roll("roll-1", dice={"hope": 1, "fear": 2})

    def test_20_roll_retry_returns_same_result_without_reroll(self):
        rt = self.make_runtime()
        self.draft(rt)
        first = rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        second = rt.roll("roll-1", dice={"hope": 1, "fear": 1})
        self.assertEqual(first, second)

    def test_21_commit_retry_is_idempotent(self):
        rt = self.make_runtime()
        self.draft(rt)
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        first = rt.commit("roll-1")
        second = rt.commit("roll-1")
        self.assertEqual(first, second)
        self.assertEqual(rt.characters["pc"].hope, 3)

    def test_22_attack_success_routes_to_damage_step(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack")
        result = rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        self.assertEqual(result["next_step"], "damage_roll")

    def test_23_attack_failure_does_not_route_to_damage_step(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack", difficulty=30)
        result = rt.roll("roll-1", dice={"hope": 2, "fear": 8})
        self.assertEqual(result["next_step"], "gm_move")

    def test_24_result_card_contains_renderable_dice_and_resource_fields(self):
        rt = self.make_runtime()
        self.draft(rt)
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        payload = rt.render_payload("roll-1")
        self.assertEqual(payload["component"], "DaggerheartRollCard")
        self.assertIn("dice", payload["data"])
        self.assertIn("resource_changes", payload["data"])
        self.assertIn("formula", payload["data"]["choices"])

    def test_25_invalid_d12_is_rejected_without_state_change(self):
        rt = self.make_runtime()
        self.draft(rt)
        with self.assertRaises(ValueError):
            rt.roll("roll-1", dice={"hope": 13, "fear": 2})
        self.assertEqual((rt.characters["pc"].hope, rt.gm.fear), (2, 0))

    def test_26_helper_cannot_assist_without_hope(self):
        rt = self.make_runtime(helpers={"ally": 0})
        with self.assertRaises(ValueError):
            self.draft(rt, help_character_ids=["ally"])

    def test_28_helper_resources_are_revalidated_at_roll_confirmation(self):
        rt = self.make_runtime(helpers={"ally": 1})
        self.draft(rt, help_character_ids=["ally"])
        rt.characters["ally"].hope = 0
        with self.assertRaises(ValueError):
            rt.roll("roll-1", dice={"hope": 8, "fear": 2, "help": [4]})
        self.assertEqual(rt.characters["pc"].hope, 2)
        self.assertEqual(rt.gm.fear, 0)

    def test_29_one_help_source_cancels_one_disadvantage_source(self):
        rt = self.make_runtime(helpers={"ally": 2})
        self.draft(rt, disadvantage_sources=["bad footing"], help_character_ids=["ally"])
        result = rt.roll("roll-1", dice={"hope": 8, "fear": 2, "advantage": 5, "help": [4]})
        self.assertEqual(result["total"], 12)
        self.assertIsNone(result["dice"]["selected_bonus_die"])
        self.assertEqual(result["dice"]["disadvantage_penalty"], 0)

    def test_30_help_dice_compete_with_actor_advantage(self):
        rt = self.make_runtime(helpers={"ally": 2})
        self.draft(rt, advantage_sources=["high ground"], help_character_ids=["ally"])
        result = rt.roll("roll-1", dice={"hope": 8, "fear": 2, "advantage": 2, "help": [6]})
        self.assertEqual(result["total"], 18)
        self.assertEqual(result["dice"]["selected_bonus_die"], 6)
        self.assertEqual(result["dice"]["selected_bonus_source"], "help")

    def test_31_experience_is_added_and_paid_before_result(self):
        rt = self.make_runtime(hope=2)
        self.draft(rt, experiences=[{"name": "街头老练", "value": 2}])
        result = rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        self.assertEqual(result["total"], 14)
        self.assertEqual(rt.characters["pc"].hope, 1)
        self.assertEqual(result["resource_delta"]["hope"], -1)
        self.assertEqual(result["pre_roll_cost_event"]["event_type"], "roll_pre_costs_paid")
        rt.commit("roll-1")
        self.assertEqual(rt.characters["pc"].hope, 2)

    def test_32_experience_cannot_be_used_without_hope(self):
        rt = self.make_runtime(hope=0)
        with self.assertRaises(ValueError):
            self.draft(rt, experiences=[{"name": "街头老练", "value": 2}])

    def test_33_spellcast_without_damage_routes_to_effect_resolution(self):
        rt = self.make_runtime()
        self.draft(rt, flow="spellcast")
        result = rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        self.assertEqual(result["next_step"], "spell_effect_resolution")

    def test_34_spellcast_with_damage_routes_to_damage_roll(self):
        rt = self.make_runtime()
        self.draft(rt, flow="spellcast", damage_roll_required=True)
        result = rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        self.assertEqual(result["next_step"], "damage_roll")

    def test_35_damage_roll_uses_proficiency_dice_and_flat_modifier_once(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.commit("roll-1")
        rt.prepare_damage("roll-1", damage_id="damage-1",
                          dice_groups=[{"count": 2, "sides": 8, "source": "weapon"}],
                          flat_modifier=2, damage_type="physical", target_id="enemy")
        result = rt.roll_damage("damage-1", dice={"0": [2, 8]})
        self.assertEqual(result["dice_total"], 10)
        self.assertEqual(result["flat_modifier"], 2)
        self.assertEqual(result["total"], 12)
        self.assertEqual(result["target_id"], "enemy")

    def test_36_critical_attack_adds_maximum_of_damage_dice_not_flat_modifier(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 7, "fear": 7})
        rt.commit("roll-1")
        rt.prepare_damage("roll-1", damage_id="damage-1",
                          dice_groups=[{"count": 2, "sides": 8, "source": "weapon"}],
                          flat_modifier=1)
        result = rt.roll_damage("damage-1", dice={"0": [2, 8]})
        self.assertEqual(result["critical_bonus"], 16)
        self.assertEqual(result["total"], 27)

    def test_37_damage_cannot_follow_failed_attack(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack", difficulty=30)
        rt.roll("roll-1", dice={"hope": 2, "fear": 8})
        with self.assertRaises(ValueError):
            rt.prepare_damage("roll-1", dice_groups=[{"count": 1, "sides": 8}])

    def test_38_non_damaging_spellcast_cannot_open_damage_roll(self):
        rt = self.make_runtime()
        self.draft(rt, flow="spellcast")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        with self.assertRaises(ValueError):
            rt.prepare_damage("roll-1", dice_groups=[{"count": 1, "sides": 8}])

    def test_39_damaging_spellcast_can_open_damage_roll(self):
        rt = self.make_runtime()
        self.draft(rt, flow="spellcast", damage_roll_required=True)
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1",
                          dice_groups=[{"count": 1, "sides": 10, "source": "spell"}],
                          flat_modifier=2, damage_type="magic")
        result = rt.roll_damage("damage-1", dice={"0": [7]})
        self.assertEqual(result["total"], 9)
        self.assertEqual(result["damage_type"], "magic")

    def test_40_damage_roll_retry_returns_same_result(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1",
                          dice_groups=[{"count": 1, "sides": 8}])
        first = rt.roll_damage("damage-1", dice={"0": [3]})
        second = rt.roll_damage("damage-1", dice={"0": [8]})
        self.assertEqual(first, second)

    def test_41_damage_card_is_renderable(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1",
                          dice_groups=[{"count": 1, "sides": 8}])
        rt.roll_damage("damage-1", dice={"0": [3]})
        payload = rt.render_damage_payload("damage-1", viewer="gm")
        self.assertEqual(payload["component"], "DaggerheartDamageCard")
        self.assertEqual(payload["data"]["application_status"], "pending")

    def test_42_adversary_damage_application_marks_hp_by_threshold(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1", dice_groups=[{"count": 2, "sides": 8}], flat_modifier=2)
        rt.roll_damage("damage-1", dice={"0": [8, 8]})
        rt.register_damage_target(DamageTargetState("enemy", "adversary", 0, 5, 7, 12))
        event = rt.apply_damage("damage-1", "enemy")
        self.assertEqual(event["hp_delta"], 3)
        self.assertEqual(rt.damage_targets["enemy"].hp_marked, 3)

    def test_43_pc_armor_slot_reduces_damage_severity_by_one_threshold(self):
        rt = self.make_runtime(character_id="pc-target", )
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1", dice_groups=[{"count": 2, "sides": 8}], flat_modifier=2)
        rt.roll_damage("damage-1", dice={"0": [8, 8]})
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        event = rt.apply_damage("damage-1", "pc-target", armor_slots_to_mark=1)
        self.assertEqual((event["initial_severity"], event["final_severity"], event["hp_delta"]), (3, 2, 2))
        self.assertEqual(rt.damage_targets["pc-target"].armor_slots_marked, 1)

    def test_44_resistance_halves_damage_rounding_up_before_thresholds(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1", dice_groups=[{"count": 1, "sides": 10}])
        rt.roll_damage("damage-1", dice={"0": [9]})
        rt.register_damage_target(DamageTargetState("resistant", "adversary", 0, 5, 7, 12, resistances=["physical"]))
        event = rt.apply_damage("damage-1", "resistant")
        self.assertEqual(event["damage_after_resistance"], 5)
        self.assertEqual(event["hp_delta"], 1)

    def test_45_immunity_reduces_damage_to_zero(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1", dice_groups=[{"count": 1, "sides": 10}])
        rt.roll_damage("damage-1", dice={"0": [9]})
        rt.register_damage_target(DamageTargetState("immune", "adversary", 0, 5, 7, 12, immunities=["physical"]))
        event = rt.apply_damage("damage-1", "immune")
        self.assertTrue(event["immune"])
        self.assertEqual(event["hp_delta"], 0)

    def test_46_direct_damage_cannot_be_reduced_by_armor_slots(self):
        rt = self.make_runtime(character_id="pc-target", )
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1", dice_groups=[{"count": 1, "sides": 10}])
        rt.roll_damage("damage-1", dice={"0": [9]})
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        with self.assertRaises(ValueError):
            rt.apply_damage("damage-1", "pc-target", armor_slots_to_mark=1, direct_damage=True)

    def test_47_damage_application_is_idempotent(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1", dice_groups=[{"count": 1, "sides": 10}])
        rt.roll_damage("damage-1", dice={"0": [9]})
        rt.register_damage_target(DamageTargetState("enemy", "adversary", 0, 5, 7, 12))
        first = rt.apply_damage("damage-1", "enemy")
        second = rt.apply_damage("damage-1", "enemy")
        self.assertEqual(first, second)
        self.assertEqual(rt.damage_targets["enemy"].hp_marked, 2)

    def test_48_snapshot_restore_preserves_pending_roll_and_pre_costs(self):
        rt = self.make_runtime(hope=2, helpers={"ally": 1})
        self.draft(rt, experiences=[{"name": "街头老练", "value": 2}], help_character_ids=["ally"])
        first = rt.roll("roll-1", dice={"hope": 8, "fear": 2, "help": [4]})
        restored = DaggerheartRollRuntime.from_snapshot_json(
            rt.to_snapshot_json(),
            characters={"pc": CharacterState("pc", hope=1),
                        "ally": CharacterState("ally", hope=0)},
            gm=GMState(fear=0), damage_targets={},
        )
        retry = restored.roll("roll-1", dice={"hope": 1, "fear": 1, "help": [1]})
        self.assertEqual((first["total"], first["result"], first["dice"]),
                         (retry["total"], retry["result"], retry["dice"]))
        self.assertEqual((restored.characters["pc"].hope, restored.characters["ally"].hope), (1, 0))
        restored.commit("roll-1")
        self.assertEqual((restored.characters["pc"].hope, restored.characters["ally"].hope), (2, 0))

    def test_49_snapshot_restore_preserves_damage_application_idempotency(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1", dice_groups=[{"count": 1, "sides": 8}])
        rt.roll_damage("damage-1", dice={"0": [8]})
        rt.register_damage_target(DamageTargetState("enemy", "adversary", 0, 5, 7, 12))
        first = rt.apply_damage("damage-1", "enemy")
        restored = DaggerheartRollRuntime.from_snapshot(
            rt.to_snapshot(), characters={"pc": CharacterState("pc", hope=2)},
            gm=GMState(fear=0),
            damage_targets={"enemy": DamageTargetState("enemy", "adversary", 2, 5, 7, 12)},
        )
        second = restored.apply_damage("damage-1", "enemy")
        self.assertEqual(first["event_id"], second["event_id"])
        self.assertEqual(restored.damage_targets["enemy"].hp_marked, 2)

    def test_50_snapshot_rejects_unknown_schema_version(self):
        with self.assertRaises(ValueError):
            DaggerheartRollRuntime.from_snapshot(
                {"schema": "daggerheart-roll-runtime", "schema_version": 99},
                characters={"pc": CharacterState("pc")}, gm=GMState(), damage_targets={},
            )

    def test_51_player_roll_projection_shows_public_fear_pool_without_internal_ids(self):
        rt = self.make_runtime(fear=4)
        self.draft(rt)
        rt.roll("roll-1", dice={"hope": 2, "fear": 8})
        rt.commit("roll-1")
        payload = rt.render_payload("roll-1")["data"]
        self.assertEqual(set(payload), {"kind", "headline", "result", "dice", "choices", "resource_changes", "current_resources", "narrative", "pending_notice"})
        self.assertEqual(payload["resource_changes"]["fear"], 1)
        self.assertEqual(payload["current_resources"]["fear"], 5)
        encoded = str(payload)
        self.assertNotIn("gm_fear", encoded)
        self.assertNotIn("roll-1", encoded)
        self.assertNotIn("event_id", encoded)

    def test_52_hidden_difficulty_is_not_in_player_projection(self):
        rt = self.make_runtime()
        self.draft(rt, difficulty=17, difficulty_visible=False)
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        payload = rt.render_payload("roll-1")["data"]
        self.assertIsNone(payload["choices"]["difficulty"])

    def test_53_gm_roll_payload_retains_internal_audit_and_fear_fields(self):
        rt = self.make_runtime(fear=4)
        self.draft(rt)
        rt.roll("roll-1", dice={"hope": 2, "fear": 8})
        rt.commit("roll-1")
        payload = rt.render_payload("roll-1", viewer="gm")["data"]
        self.assertEqual(payload["roll_id"], "roll-1")
        self.assertEqual(payload["resource_after"]["gm_fear"], 5)

    def test_54_player_damage_projection_excludes_internal_event_and_target_ids(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack", target_id="enemy-secret-01")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-secret-01", dice_groups=[{"count": 1, "sides": 8}])
        rt.roll_damage("damage-secret-01", dice={"0": [6]})
        payload = rt.render_damage_payload("damage-secret-01")["data"]
        self.assertEqual(set(payload), {"kind", "headline", "result", "dice", "choices", "resource_changes", "current_resources", "narrative", "pending_notice"})
        self.assertEqual(payload["resource_changes"]["fear"], 0)
        self.assertEqual(payload["current_resources"]["fear"], rt.gm.fear)
        self.assertNotIn("damage-secret-01", str(payload))
        self.assertNotIn("enemy-secret-01", str(payload))

    def test_55_host_event_payload_separates_pre_cost_and_roll_reward(self):
        rt = self.make_runtime(hope=2, helpers={"ally": 1})
        self.draft(rt, experiences=[{"name": "街头老练", "value": 2}], help_character_ids=["ally"])
        rt.roll("roll-1", dice={"hope": 8, "fear": 2, "help": [4]})
        rt.commit("roll-1")
        events = rt.host_event_payloads("roll-1", resource_fields={
            "actor_hope": "pc.zarek.hope", "actor_stress": "pc.zarek.stress",
            "gm_fear": "gm.fear", "helpers": {"ally": "pc.ally.hope"},
        })
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["resource_deltas"], {"pc.zarek.hope": -1, "pc.ally.hope": -1})
        self.assertEqual(events[1]["resource_deltas"], {"pc.zarek.hope": 1})
        self.assertIn("fear", events[0]["player_reply_payload"]["current_resources"])
        self.assertNotIn("gm_fear", str(events[0]["player_reply_payload"]))

    def test_56_host_event_payload_maps_gm_fear_and_shows_public_pool_to_player(self):
        rt = self.make_runtime(fear=0)
        self.draft(rt)
        rt.roll("roll-1", dice={"hope": 2, "fear": 8})
        rt.commit("roll-1")
        events = rt.host_event_payloads("roll-1", resource_fields={"gm_fear": "gm.fear"})
        self.assertEqual(events[0]["resource_deltas"], {"gm.fear": 1})
        self.assertEqual(events[0]["player_reply_payload"]["resource_changes"]["fear"], 1)
        self.assertEqual(events[0]["player_reply_payload"]["current_resources"]["fear"], 1)
        self.assertNotIn("gm_fear", str(events[0]["player_reply_payload"]))

    def test_57_host_event_payload_maps_damage_and_armor_slot_fields(self):
        rt = self.make_runtime(character_id="pc-target", )
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.commit("roll-1")
        rt.prepare_damage("roll-1", damage_id="damage-1", dice_groups=[{"count": 2, "sides": 8}])
        rt.roll_damage("damage-1", dice={"0": [8, 8]})
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.apply_damage("damage-1", "pc-target", armor_slots_to_mark=1)
        events = rt.host_event_payloads("roll-1", resource_fields={"actor_hope": "pc.zarek.hope"}, damage_id="damage-1",
            damage_fields={"pc-target": {"hp": "pc.target.hp", "armor_slots": "pc.target.armor_slots"}})
        self.assertEqual(events[-1]["resource_deltas"], {"pc.target.hp": 2, "pc.target.armor_slots": 1})

    def test_58_snapshot_does_not_duplicate_resource_balances(self):
        rt = self.make_runtime(hope=2, helpers={"ally": 1})
        self.draft(rt, experiences=[{"name": "街头老练", "value": 2}], help_character_ids=["ally"])
        rt.roll("roll-1", dice={"hope": 8, "fear": 2, "help": [4]})
        rt.commit("roll-1")
        snapshot = rt.to_snapshot()
        self.assertNotIn("characters", snapshot)
        self.assertNotIn("gm", snapshot)
        self.assertNotIn("damage_targets", snapshot)
        self.assertEqual(snapshot["results"]["roll-1"]["resource_after"], {})
        self.assertNotIn("before", snapshot["cost_event_refs"]["roll-1"])

    def test_59_host_event_payloads_rebuild_after_snapshot_restore(self):
        rt = self.make_runtime(hope=2, helpers={"ally": 1})
        self.draft(rt, experiences=[{"name": "街头老练", "value": 2}], help_character_ids=["ally"])
        rt.roll("roll-1", dice={"hope": 8, "fear": 2, "help": [4]})
        rt.commit("roll-1")
        restored = DaggerheartRollRuntime.from_snapshot(
            rt.to_snapshot(),
            characters={"pc": CharacterState("pc", hope=2), "ally": CharacterState("ally", hope=0)},
            gm=GMState(fear=0), damage_targets={},
        )
        events = restored.host_event_payloads("roll-1", resource_fields={
            "actor_hope": "pc.zarek.hope", "helpers": {"ally": "pc.ally.hope"},
        })
        self.assertEqual(events[0]["resource_deltas"], {"pc.zarek.hope": -1, "pc.ally.hope": -1})
        self.assertEqual(events[1]["resource_deltas"], {"pc.zarek.hope": 1})

    def test_60_runtime_mutations_do_not_touch_host_resource_objects(self):
        actor = CharacterState("pc", hope=2)
        gm = GMState(fear=0)
        rt = DaggerheartRollRuntime({"pc": actor}, gm)
        self.draft(rt)
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.commit("roll-1")
        self.assertEqual(actor.hope, 2)
        self.assertEqual(gm.fear, 0)
        self.assertEqual(rt.characters["pc"].hope, 3)

    def test_61_runtime_damage_mutations_do_not_touch_host_target_object(self):
        rt = self.make_runtime()
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1", dice_groups=[{"count": 1, "sides": 8}])
        rt.roll_damage("damage-1", dice={"0": [8]})
        target = DamageTargetState("enemy", "adversary", 0, 5, 7, 12)
        rt.register_damage_target(target)
        rt.apply_damage("damage-1", "enemy")
        self.assertEqual(target.hp_marked, 0)
        self.assertEqual(rt.damage_targets["enemy"].hp_marked, 2)

    def test_62_two_help_sources_overcome_one_disadvantage_and_take_highest(self):
        rt = self.make_runtime(helpers={"ally-a": 2, "ally-b": 2})
        self.draft(rt, disadvantage_sources=["bad footing"], help_character_ids=["ally-a", "ally-b"])
        result = rt.roll("roll-1", dice={"hope": 8, "fear": 2, "help": [2, 6]})
        self.assertEqual(result["total"], 18)
        self.assertEqual(result["dice"]["selected_bonus_die"], 6)
        self.assertEqual(result["dice"]["disadvantage_penalty"], 0)

    def test_63_help_sources_do_not_stack_with_remaining_disadvantage(self):
        rt = self.make_runtime(helpers={"ally": 2})
        self.draft(rt, disadvantage_sources=["darkness", "bad footing"], help_character_ids=["ally"])
        result = rt.roll("roll-1", dice={"hope": 8, "fear": 2, "advantage": 5, "help": [6]})
        self.assertEqual(result["total"], 7)
        self.assertIsNone(result["dice"]["selected_bonus_die"])
        self.assertEqual(result["dice"]["disadvantage_penalty"], 5)

    def test_64_only_one_armor_slot_can_be_marked_per_incoming_attack(self):
        rt = self.make_runtime(character_id="pc-target", )
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1", dice_groups=[{"count": 2, "sides": 8}])
        rt.roll_damage("damage-1", dice={"0": [8, 8]})
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=3))
        with self.assertRaises(ValueError):
            rt.apply_damage("damage-1", "pc-target", armor_slots_to_mark=2)
        self.assertEqual(rt.damage_targets["pc-target"].armor_slots_marked, 0)

    def test_65_explicit_armor_feature_can_allow_additional_slot(self):
        rt = self.make_runtime(character_id="pc-target", )
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1", dice_groups=[{"count": 2, "sides": 8}])
        rt.roll_damage("damage-1", dice={"0": [8, 8]})
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=3, armor_slots_per_hit_limit=2))
        event = rt.apply_damage("damage-1", "pc-target", armor_slots_to_mark=2)
        self.assertEqual(event["final_severity"], 1)
        self.assertEqual(event["hp_delta"], 1)

    def test_66_armor_feature_can_reduce_two_thresholds_per_slot(self):
        rt = self.make_runtime(character_id="pc-target", )
        self.draft(rt, flow="attack")
        rt.roll("roll-1", dice={"hope": 8, "fear": 2})
        rt.prepare_damage("roll-1", damage_id="damage-1", dice_groups=[{"count": 2, "sides": 8}])
        rt.roll_damage("damage-1", dice={"0": [8, 8]})
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=3, armor_reduction_per_slot=2))
        event = rt.apply_damage("damage-1", "pc-target", armor_slots_to_mark=1)
        self.assertEqual(event["final_severity"], 1)
        self.assertEqual(event["hp_delta"], 1)

    def test_67_adversary_d20_attack_hits_pc_evasion_without_duality_dice(self):
        rt = self.make_runtime(character_id="pc-target", hope=2, fear=3)
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=2,
            target_evasion=16, damage_groups=[{"count": 2, "sides": 8}], attack_id="enemy-attack")
        result = rt.roll_adversary_attack("enemy-attack", d20=15)
        self.assertTrue(result["success"])
        self.assertEqual(result["total"], 17)
        self.assertEqual(result["next_step"], "incoming_damage_roll")
        self.assertEqual((rt.characters["pc"].hope, rt.gm.fear), (2, 3))

    def test_68_adversary_attack_miss_cannot_roll_damage(self):
        rt = self.make_runtime(character_id="pc-target", )
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=2,
            target_evasion=16, damage_groups=[{"count": 2, "sides": 8}], attack_id="enemy-attack")
        result = rt.roll_adversary_attack("enemy-attack", d20=4)
        self.assertFalse(result["success"])
        with self.assertRaises(ValueError):
            rt.prepare_adversary_damage("enemy-attack")

    def test_69_adversary_natural_twenty_adds_maximum_damage_dice(self):
        rt = self.make_runtime(character_id="pc-target", )
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=0,
            target_evasion=20, damage_groups=[{"count": 2, "sides": 6}],
            flat_modifier=2, attack_id="enemy-attack")
        result = rt.roll_adversary_attack("enemy-attack", d20=20)
        self.assertTrue(result["critical"])
        rt.prepare_adversary_damage("enemy-attack", damage_id="incoming-damage")
        damage = rt.roll_damage("incoming-damage", dice={"0": [1, 1]})
        self.assertEqual(damage["critical_bonus"], 12)
        self.assertEqual(damage["total"], 16)

    def test_70_player_adversary_attack_projection_has_no_internal_ids(self):
        rt = self.make_runtime(character_id="pc-secret", )
        rt.register_damage_target(DamageTargetState("pc-secret", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy-secret", target_id="pc-secret", attack_modifier=1,
            target_evasion=12, damage_groups=[{"count": 1, "sides": 6}], attack_id="attack-secret")
        rt.roll_adversary_attack("attack-secret", d20=12)
        payload = rt.render_adversary_attack_payload("attack-secret")["data"]
        self.assertEqual(set(payload), {"kind", "headline", "result", "dice", "choices", "resource_changes", "current_resources", "narrative", "pending_notice"})
        self.assertNotIn("attack-secret", str(payload))
        self.assertNotIn("pc-secret", str(payload))
        self.assertNotIn("enemy-secret", str(payload))

    def test_71_adversary_damage_applies_to_pc_and_maps_to_host_ledger(self):
        rt = self.make_runtime(character_id="pc-target", )
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=2,
            target_evasion=10, damage_groups=[{"count": 2, "sides": 8}], attack_id="enemy-attack")
        rt.roll_adversary_attack("enemy-attack", d20=15)
        rt.prepare_adversary_damage("enemy-attack", damage_id="incoming-damage")
        rt.roll_damage("incoming-damage", dice={"0": [8, 8]})
        event = rt.apply_damage("incoming-damage", "pc-target", armor_slots_to_mark=1)
        self.assertEqual((event["hp_delta"], event["armor_slots_marked_now"]), (2, 1))
        host_event = rt.host_damage_event_payload("incoming-damage", damage_fields={
            "pc-target": {"hp": "pc.zarek.hp", "armor_slots": "pc.zarek.armor_slots"}
        })
        self.assertEqual(host_event["resource_deltas"], {"pc.zarek.hp": 2, "pc.zarek.armor_slots": 1})

    def test_72_adversary_natural_one_is_not_an_automatic_miss(self):
        rt = self.make_runtime(character_id="pc-target", )
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=20,
            target_evasion=15, damage_groups=[{"count": 1, "sides": 6}], attack_id="enemy-attack")
        result = rt.roll_adversary_attack("enemy-attack", d20=1)
        self.assertTrue(result["success"])
        self.assertFalse(result["critical"])

    def test_73_common_slash_shortcuts_resolve_to_shared_flow_ids(self):
        self.assertEqual(resolve_roll_shortcut("/行动"), "action")
        self.assertEqual(resolve_roll_shortcut("/攻击 目标"), "attack")
        self.assertEqual(resolve_roll_shortcut("/施法"), "spellcast")
        self.assertEqual(resolve_roll_shortcut("/反应"), "reaction")

    def test_74_unknown_or_empty_shortcut_does_not_create_a_roll_flow(self):
        self.assertIsNone(resolve_roll_shortcut("/资源"))
        self.assertIsNone(resolve_roll_shortcut("普通文本"))
        self.assertIsNone(resolve_roll_shortcut(""))

    def test_75_immune_damage_cannot_consume_an_armor_slot(self):
        rt = self.make_runtime(character_id="pc-target", )
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2, immunities=["magic"]))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=0,
            target_evasion=10, damage_groups=[{"count": 1, "sides": 8}],
            damage_type="magic", attack_id="enemy-attack")
        rt.roll_adversary_attack("enemy-attack", d20=15)
        rt.prepare_adversary_damage("enemy-attack", damage_id="incoming-damage")
        rt.roll_damage("incoming-damage", dice={"0": [8]})
        with self.assertRaises(ValueError):
            rt.apply_damage("incoming-damage", "pc-target", armor_slots_to_mark=1)
        event = rt.apply_damage("incoming-damage", "pc-target")
        self.assertEqual(event["hp_delta"], 0)
        self.assertEqual(rt.damage_targets["pc-target"].armor_slots_marked, 0)

    def test_76_adversary_advantage_rolls_two_d20_and_uses_higher(self):
        rt = self.make_runtime(character_id="pc-target", )
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=1,
            target_evasion=15, damage_groups=[{"count": 1, "sides": 6}],
            advantage_sources=["ambush"], attack_id="enemy-attack")
        result = rt.roll_adversary_attack("enemy-attack", d20=5, extra_d20=17)
        self.assertEqual(result["d20"], [5, 17])
        self.assertEqual(result["selected_d20"], 17)
        self.assertEqual(result["total"], 18)
        self.assertTrue(result["success"])

    def test_77_adversary_disadvantage_rolls_two_d20_and_uses_lower(self):
        rt = self.make_runtime(character_id="pc-target", )
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=1,
            target_evasion=15, damage_groups=[{"count": 1, "sides": 6}],
            disadvantage_sources=["blinded"], attack_id="enemy-attack")
        result = rt.roll_adversary_attack("enemy-attack", d20=18, extra_d20=4)
        self.assertEqual(result["selected_d20"], 4)
        self.assertEqual(result["total"], 5)
        self.assertFalse(result["success"])

    def test_78_adversary_advantage_and_disadvantage_cancel_to_one_d20(self):
        rt = self.make_runtime(character_id="pc-target", )
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=1,
            target_evasion=15, damage_groups=[{"count": 1, "sides": 6}],
            advantage_sources=["high ground"], disadvantage_sources=["darkness"], attack_id="enemy-attack")
        result = rt.roll_adversary_attack("enemy-attack", d20=14)
        self.assertEqual(result["d20"], [14])
        self.assertEqual(result["advantage_state"], "none")

    def test_79_adversary_experience_spends_one_fear_and_maps_ledger_event(self):
        rt = self.make_runtime(character_id="pc-target", fear=2)
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=1,
            target_evasion=14, damage_groups=[{"count": 1, "sides": 6}],
            experience={"name": "猎手", "value": 3}, attack_id="enemy-attack")
        result = rt.roll_adversary_attack("enemy-attack", d20=10)
        self.assertEqual(result["total"], 14)
        self.assertEqual(result["resource_delta"]["gm_fear"], -1)
        self.assertEqual(rt.gm.fear, 1)
        event = rt.host_adversary_attack_event_payload("enemy-attack", gm_fear_field="gm.fear")
        self.assertEqual(event["resource_deltas"], {"gm.fear": -1})
        self.assertEqual(event["player_reply_payload"]["resource_changes"]["fear"], -1)
        self.assertEqual(event["player_reply_payload"]["current_resources"]["fear"], 1)
        self.assertNotIn("gm_fear", str(event["player_reply_payload"]))

    def test_80_adversary_experience_cannot_be_prepared_without_fear(self):
        rt = self.make_runtime(character_id="pc-target", fear=0)
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        with self.assertRaises(ValueError):
            rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=1,
                target_evasion=14, damage_groups=[{"count": 1, "sides": 6}],
                experience={"name": "猎手", "value": 3})

    def test_81_adversary_experience_revalidates_fear_at_roll_confirmation(self):
        rt = self.make_runtime(character_id="pc-target", fear=1)
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=1,
            target_evasion=14, damage_groups=[{"count": 1, "sides": 6}],
            experience={"name": "猎手", "value": 3}, attack_id="enemy-attack")
        rt.gm.fear = 0
        with self.assertRaises(ValueError):
            rt.roll_adversary_attack("enemy-attack", d20=10)
        self.assertEqual(rt.gm.fear, 0)

    def test_82_adversary_experience_roll_retry_does_not_spend_fear_twice(self):
        rt = self.make_runtime(character_id="pc-target", fear=2)
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=1,
            target_evasion=14, damage_groups=[{"count": 1, "sides": 6}],
            experience={"name": "猎手", "value": 3}, attack_id="enemy-attack")
        first = rt.roll_adversary_attack("enemy-attack", d20=10)
        second = rt.roll_adversary_attack("enemy-attack", d20=1)
        self.assertEqual(first, second)
        self.assertEqual(rt.gm.fear, 1)

    def test_83_adversary_fear_cost_event_survives_snapshot_restore(self):
        rt = self.make_runtime(character_id="pc-target", fear=2)
        rt.register_damage_target(DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2))
        rt.prepare_adversary_attack(attacker_id="enemy", target_id="pc-target", attack_modifier=1,
            target_evasion=14, damage_groups=[{"count": 1, "sides": 6}],
            experience={"name": "猎手", "value": 3}, attack_id="enemy-attack")
        first = rt.roll_adversary_attack("enemy-attack", d20=10)
        restored = DaggerheartRollRuntime.from_snapshot(
            rt.to_snapshot(), characters={"pc-target": CharacterState("pc-target")},
            gm=GMState(fear=1),
            damage_targets={"pc-target": DamageTargetState("pc-target", "pc", 0, 6, 7, 12, armor_slots=2)},
        )
        retry = restored.roll_adversary_attack("enemy-attack", d20=1)
        event = restored.host_adversary_attack_event_payload("enemy-attack", gm_fear_field="gm.fear")
        self.assertEqual(first["total"], retry["total"])
        self.assertEqual(restored.gm.fear, 1)
        self.assertEqual(event["resource_deltas"], {"gm.fear": -1})

    def test_27_unknown_flow_is_rejected(self):
        rt = self.make_runtime()
        with self.assertRaises(ValueError):
            self.draft(rt, flow="enemy_attack")


if __name__ == "__main__":
    unittest.main(verbosity=2)
