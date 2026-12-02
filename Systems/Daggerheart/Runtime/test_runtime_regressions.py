"""Regression tests for Daggerheart Runtime damage, snapshots, and event payloads."""
import unittest
from dataclasses import asdict

from chat_runtime_cli import process_request
from roll_runtime import (
    CharacterState, DamageTargetState, DaggerheartRollRuntime, GMState, RollDraft,
)


def make_target(target_id, kind="pc"):
    return DamageTargetState(
        target_id=target_id, kind=kind, hp_marked=0, hp_max=6,
        major_threshold=4, severe_threshold=8,
    )


class MultiTargetDamageTests(unittest.TestCase):
    def setUp(self):
        self.runtime = DaggerheartRollRuntime(
            {"hero": CharacterState("hero")}, GMState()
        )
        self.runtime.damage_targets = {
            "hero": make_target("hero"),
            "enemy": make_target("enemy", "adversary"),
        }
        self.runtime.damage_results["shared-hit"] = {
            "damage_id": "shared-hit", "status": "resolved",
            "application_status": "pending", "target_id": None,
            "damage_type": "physical", "total": 5, "groups": [],
            "flat_modifier": 0, "critical": False, "critical_bonus": 0,
            "formula": "5 + 0 + 0",
        }

    def test_one_damage_result_applies_once_to_each_target(self):
        hero_event = self.runtime.apply_damage("shared-hit", "hero")
        enemy_event = self.runtime.apply_damage("shared-hit", "enemy")
        self.assertEqual(hero_event["hp_delta"], 2)
        self.assertEqual(enemy_event["hp_delta"], 2)
        self.assertEqual(self.runtime.damage_targets["hero"].hp_marked, 2)
        self.assertEqual(self.runtime.damage_targets["enemy"].hp_marked, 2)
        self.assertNotEqual(hero_event["event_id"], enemy_event["event_id"])
        self.assertEqual(self.runtime.apply_damage("shared-hit", "hero"), hero_event)
        self.assertEqual(self.runtime.damage_targets["hero"].hp_marked, 2)

    def test_target_applications_survive_snapshot_round_trip(self):
        self.runtime.apply_damage("shared-hit", "hero")
        self.runtime.apply_damage("shared-hit", "enemy")
        restored = DaggerheartRollRuntime.from_snapshot(
            self.runtime.to_snapshot(),
            characters=self.runtime.characters,
            gm=self.runtime.gm,
            damage_targets=self.runtime.damage_targets,
        )
        self.assertEqual(restored.apply_damage("shared-hit", "enemy")["target_id"], "enemy")
        self.assertEqual(restored.damage_targets["enemy"].hp_marked, 2)
        self.assertEqual(
            restored.player_damage_payload("shared-hit", "hero")["current_resources"]["hp_marked"],
            2,
        )


class SnapshotAndWeaponTests(unittest.TestCase):
    def test_snapshot_bounds_completed_history_but_keeps_open_drafts(self):
        runtime = DaggerheartRollRuntime({"hero": CharacterState("hero")}, GMState())
        for index in range(40):
            runtime.results[f"roll-{index}"] = {
                "roll_id": f"roll-{index}", "resource_after": {"hope": 2},
                "pre_roll_cost_event": {},
            }
        runtime.drafts["pending"] = RollDraft(
            roll_id="pending", flow="action", actor_id="hero",
            description="pending", difficulty=10, trait_name="灵巧",
            trait_value=1, status="draft",
        )
        snapshot = runtime.to_snapshot()
        self.assertLessEqual(len(snapshot["results"]), 12)
        self.assertIn("pending", snapshot["drafts"])

    def test_selected_weapon_profile_persists_in_attack_draft_snapshot(self):
        runtime = DaggerheartRollRuntime({"hero": CharacterState("hero")}, GMState())
        runtime.prepare(
            flow="attack", actor_id="hero", description="Shoot",
            difficulty=10, trait_name="灵巧", trait_value=1,
            weapon_profile={"name": "短弓", "damage_die_sides": 8},
        )
        restored = DaggerheartRollRuntime.from_snapshot(
            runtime.to_snapshot(), characters=runtime.characters,
            gm=runtime.gm, damage_targets={},
        )
        self.assertEqual(next(iter(restored.drafts.values())).weapon_profile["name"], "短弓")


class CountdownResolutionTests(unittest.TestCase):
    def make_runtime(self):
        return DaggerheartRollRuntime({"hero": CharacterState("hero")}, GMState())

    def action_roll(self, runtime, hope, fear, difficulty):
        draft = runtime.prepare(
            flow="action", actor_id="hero", description="Countdown test",
            difficulty=difficulty, trait_name="本能", trait_value=0,
        )
        runtime.roll(draft["roll_id"], dice={"hope": hope, "fear": fear})
        runtime.commit(draft["roll_id"])
        return draft["roll_id"], runtime.results[draft["roll_id"]]["result"]

    def test_standard_countdown_advances_on_action_but_not_reaction(self):
        runtime = self.make_runtime()
        runtime.add_countdown(
            countdown_id="standard-1", name="巡逻队抵达",
            countdown_type="standard", start=3,
            effect="巡逻队抵达现场",
        )
        roll_id, _ = self.action_roll(runtime, 10, 2, 0)
        self.assertEqual(runtime.countdowns["standard-1"]["current"], 2)
        self.assertEqual(
            runtime.countdown_events_by_roll[roll_id][0]["event_type"],
            "countdown_advanced",
        )
        reaction = runtime.prepare(
            flow="reaction", actor_id="hero", description="Dodge",
            difficulty=10, trait_name="敏捷", trait_value=0,
        )
        runtime.roll(reaction["roll_id"], dice={"hope": 10, "fear": 2})
        runtime.commit(reaction["roll_id"])
        self.assertEqual(runtime.countdowns["standard-1"]["current"], 2)
        self.assertEqual(runtime.countdown_events_by_roll[reaction["roll_id"]], [])

    def test_dynamic_countdown_uses_the_five_result_mapping(self):
        cases = [
            (2, 10, 100, "failure_with_fear", 0, 3),
            (10, 2, 100, "failure_with_hope", 0, 2),
            (2, 10, 0, "success_with_fear", 1, 1),
            (10, 2, 0, "success_with_hope", 2, 0),
            (6, 6, 0, "critical_success", 3, 0),
        ]
        for hope, fear, difficulty, expected, progress, consequence in cases:
            with self.subTest(result=expected):
                runtime = self.make_runtime()
                runtime.add_countdown(
                    countdown_id="progress", name="援军到达",
                    countdown_type="progress", start=10, effect="援军到达",
                )
                runtime.add_countdown(
                    countdown_id="consequence", name="警报升级",
                    countdown_type="consequence", start=10, effect="警报升级",
                )
                roll_id, actual = self.action_roll(runtime, hope, fear, difficulty)
                self.assertEqual(actual, expected)
                events = {e["countdown_id"]: e for e in runtime.countdown_events_by_roll[roll_id]}
                self.assertEqual(events["progress"]["amount"], progress)
                self.assertEqual(events["consequence"]["amount"], consequence)
                self.assertEqual(runtime.countdowns["progress"]["current"], 10 - progress)
                self.assertEqual(runtime.countdowns["consequence"]["current"], 10 - consequence)

    def test_countdown_zero_emits_effect_and_can_be_closed(self):
        runtime = self.make_runtime()
        runtime.add_countdown(
            countdown_id="last-step", name="门锁解除",
            countdown_type="standard", start=1,
            effect="门锁完全解除",
        )
        roll_id, _ = self.action_roll(runtime, 10, 2, 0)
        event = runtime.countdown_events_by_roll[roll_id][0]
        self.assertEqual(event["event_type"], "countdown_triggered")
        self.assertEqual(event["trigger_effect"], "门锁完全解除")
        closed = runtime.close_countdown("last-step", reason="效果已处理")
        self.assertEqual(closed["event_type"], "countdown_closed")
        self.assertEqual(runtime.countdowns["last-step"]["status"], "ended")

    def test_long_term_and_feature_countdowns_require_manual_advancement(self):
        runtime = self.make_runtime()
        runtime.add_countdown(
            countdown_id="long-1", name="调查期限",
            countdown_type="long_term", start=3, effect="期限届满",
        )
        runtime.add_countdown(
            countdown_id="feature-1", name="仪式蓄能",
            countdown_type="feature", start=2, effect="仪式完成",
            advance_trigger="每当施法者受到伤害时",
        )
        roll_id, _ = self.action_roll(runtime, 10, 2, 0)
        self.assertEqual(runtime.countdowns["long-1"]["current"], 3)
        self.assertEqual(runtime.countdowns["feature-1"]["current"], 2)
        with self.assertRaisesRegex(ValueError, "manual advancement"):
            runtime.advance_countdown(
                "long-1", source_event_id="rest-1", reason="长休"
            ) if False else runtime.advance_countdown(
                "feature-1", amount=1, source_event_id="feature-1", reason="manual"
            ) if False else runtime._advance_countdown(
                "long-1", 1, source_event_id="not-manual",
                reason="test", allow_automatic=True,
            )
        long_event = runtime.advance_countdown(
            "long-1", source_event_id="rest-1", reason="长休选择推进"
        )
        feature_event = runtime.advance_countdown(
            "feature-1", amount=2, source_event_id="feature-trigger-1",
            reason="仪式受到伤害触发",
        )
        self.assertEqual(long_event["after"], 2)
        self.assertEqual(feature_event["event_type"], "countdown_triggered")

    def test_countdown_registration_random_start_and_idempotency(self):
        runtime = self.make_runtime()
        first = runtime.add_countdown(
            countdown_id="random-1", name="随机倒计时",
            countdown_type="long_term", start_die_sides=8,
            effect="随机事件发生",
        )
        start = first["countdown"]["start"]
        self.assertIn(start, range(1, 9))
        duplicate = runtime.add_countdown(
            countdown_id="random-1", name="随机倒计时",
            countdown_type="long_term", start_die_sides=8,
            effect="随机事件发生",
        )
        self.assertTrue(duplicate["duplicate"])
        self.assertEqual(duplicate["countdown"]["start"], start)
        with self.assertRaisesRegex(ValueError, "Countdown type"):
            runtime.add_countdown(
                countdown_id="linked", name="Linked",
                countdown_type="linked", start=4, effect="Unsupported",
            )

    def test_countdown_idempotency_and_state_survive_snapshot(self):
        runtime = self.make_runtime()
        runtime.add_countdown(
            countdown_id="standard-1", name="巡逻队抵达",
            countdown_type="standard", start=3, effect="巡逻队抵达",
        )
        roll_id, _ = self.action_roll(runtime, 10, 2, 0)
        snapshot = runtime.to_snapshot()
        restored = DaggerheartRollRuntime.from_snapshot(
            snapshot, characters=runtime.characters,
            gm=runtime.gm, damage_targets={},
        )
        before = restored.countdowns["standard-1"]["current"]
        restored.commit(roll_id)
        self.assertEqual(restored.countdowns["standard-1"]["current"], before)
        self.assertEqual(len(restored.countdown_events_by_roll[roll_id]), 1)

    def test_quick_roll_cli_returns_automatic_countdown_events(self):
        runtime = self.make_runtime()
        runtime.add_countdown(
            countdown_id="standard-1", name="巡逻队抵达",
            countdown_type="standard", start=3, effect="巡逻队抵达",
        )
        state = {
            "characters": {k: asdict(v) for k, v in runtime.characters.items()},
            "gm": asdict(runtime.gm), "damage_targets": {},
            "runtime_snapshot": runtime.to_snapshot(),
        }
        response = process_request({
            "schema": "daggerheart-chat-runtime-request", "schema_version": 1,
            "request_id": "cli-countdown-1", "operation": "quick_roll",
            "state": state,
            "input": {
                "flow": "action", "actor_id": "hero",
                "description": "Test action", "difficulty": 0,
                "trait_name": "本能", "trait_value": 0,
                "dice": {"hope": 10, "fear": 2},
            },
            "test_mode": True,
        })
        self.assertTrue(response["ok"])
        self.assertEqual(response["runtime_snapshot"]["countdowns"]["standard-1"]["current"], 2)
        self.assertIn(
            "countdown_advanced",
            [event["event_type"] for event in response["host_events"]],
        )


class RestResolutionTests(unittest.TestCase):
    def make_runtime(self, *, stress=0, hp_marked=0, hope=2, pc_count=1, death_status="alive"):
        characters = {
            "hero": CharacterState(
                "hero", hope=hope, stress=stress, stress_max=6,
                vulnerable=(stress == 6), death_status=death_status,
            )
        }
        targets = {"hero": make_target("hero")}
        targets["hero"].hp_marked = hp_marked
        if pc_count == 2:
            characters["ally"] = CharacterState("ally", hope=2)
            targets["ally"] = make_target("ally")
        runtime = DaggerheartRollRuntime(characters, GMState())
        runtime.damage_targets = targets
        return runtime

    def test_short_rest_applies_two_moves_and_gm_fear(self):
        runtime = self.make_runtime(stress=4, hp_marked=2)
        event = runtime.resolve_rest(
            rest_type="short",
            moves=[
                {"character_id": "hero", "move": "tend_to_wounds"},
                {"character_id": "hero", "move": "clear_stress"},
            ],
            tiers={"hero": 1}, pc_count=1, gm_fear_die=2,
        )
        self.assertEqual(runtime.damage_targets["hero"].hp_marked, 0)
        self.assertLess(runtime.characters["hero"].stress, 4)
        self.assertEqual(event["fear_event"]["requested_gain"], 2)
        self.assertEqual(event["consecutive_short_rests"], 1)
        self.assertIn("per_short_rest", event["refresh_triggers"])
        self.assertTrue(event["domain_card_loadout_vault_swap_allowed"])
        self.assertTrue(event["domain_card_usage_refresh_required"])

    def test_long_rest_restores_tracks_and_adds_pc_count_to_fear(self):
        runtime = self.make_runtime(stress=6, hp_marked=6)
        runtime.characters["hero"].vulnerable = True
        event = runtime.resolve_rest(
            rest_type="long",
            moves=[
                {"character_id": "hero", "move": "tend_to_all_wounds"},
                {"character_id": "hero", "move": "clear_all_stress"},
            ],
            tiers={"hero": 1}, pc_count=1, gm_fear_die=1,
        )
        self.assertEqual(runtime.damage_targets["hero"].hp_marked, 0)
        self.assertEqual(runtime.characters["hero"].stress, 0)
        self.assertFalse(runtime.characters["hero"].vulnerable)
        self.assertEqual(event["fear_event"]["requested_gain"], 2)
        self.assertTrue(event["long_term_countdown_choice_required"])
        self.assertEqual(event["consecutive_short_rests"], 0)

    def test_interrupted_short_rest_grants_no_pc_or_gm_benefits(self):
        runtime = self.make_runtime(stress=4, hp_marked=2)
        event = runtime.resolve_rest(
            rest_type="short", interrupted=True,
            moves=[{"character_id": "hero", "move": "clear_stress"}],
            tiers={"hero": 1}, pc_count=1,
        )
        self.assertEqual(runtime.characters["hero"].stress, 4)
        self.assertEqual(runtime.damage_targets["hero"].hp_marked, 2)
        self.assertEqual(runtime.gm.fear, 0)
        self.assertTrue(event["gm_consequence_required"])
        self.assertTrue(event["gm_fear_resolution_required"])
        self.assertFalse(event["gm_countdown_resolution_required"])
        self.assertFalse(event["domain_card_adjustment_available"])
        self.assertEqual(event["refresh_triggers"], [])
        self.assertFalse(event["domain_card_loadout_vault_swap_allowed"])
        self.assertFalse(event["domain_card_usage_refresh_required"])

    def test_completed_long_rest_wakes_unconscious_pcs_and_emits_wake_event(self):
        runtime = self.make_runtime(hp_marked=6, death_status="unconscious")
        event = runtime.resolve_rest(
            rest_type="long", moves=[], tiers={"hero": 1},
            pc_count=1, gm_fear_die=1,
        )
        self.assertEqual(runtime.characters["hero"].death_status, "alive")
        self.assertEqual(event["wake_events"][0]["event_type"], "death_move_wake")
        self.assertEqual(event["wake_events"][0]["source"], "long_rest")

    def test_interrupted_long_rest_grants_short_rest_benefit_only(self):
        runtime = self.make_runtime(hp_marked=6, pc_count=2, death_status="unconscious")
        event = runtime.resolve_rest(
            rest_type="long", interrupted=True,
            moves=[{"character_id": "ally", "move": "tend_to_wounds", "target_id": "hero"}],
            tiers={"hero": 1, "ally": 1}, pc_count=2,
        )
        self.assertGreater(runtime.damage_targets["hero"].hp_marked, 0)
        self.assertLess(runtime.damage_targets["hero"].hp_marked, 6)
        self.assertEqual(runtime.characters["hero"].death_status, "alive")
        self.assertEqual(runtime.gm.fear, 0)
        self.assertTrue(event["gm_consequence_required"])
        self.assertTrue(event["gm_fear_resolution_required"])
        self.assertTrue(event["gm_countdown_resolution_required"])
        self.assertTrue(event["consecutive_short_rest_resolution_required"])
        self.assertFalse(event["long_term_countdown_choice_required"])
        with self.assertRaisesRegex(ValueError, "counter ruling"):
            runtime.resolve_rest(
                rest_type="short", moves=[], tiers={"hero": 1, "ally": 1},
                pc_count=2, gm_fear_die=1,
            )
        ruling = runtime.resolve_interrupted_long_rest_counter("preserve")
        self.assertEqual(ruling["rule_issue"], "DH-I-019")
        self.assertFalse(runtime.rest_state["counter_resolution_pending"])

    def test_interrupted_long_rest_requires_short_rest_move_choices(self):
        runtime = self.make_runtime(pc_count=2)
        with self.assertRaisesRegex(ValueError, "Unsupported Short Rest move"):
            runtime.resolve_rest(
                rest_type="long", interrupted=True,
                moves=[{"character_id": "ally", "move": "tend_to_all_wounds", "target_id": "hero"}],
                tiers={"hero": 1, "ally": 1}, pc_count=2,
            )

    def test_interrupted_long_rest_counter_can_be_ruled_as_short_or_long(self):
        count_as_short = self.make_runtime()
        count_as_short.rest_state["consecutive_short_rests"] = 1
        count_as_short.resolve_rest(
            rest_type="long", interrupted=True, moves=[],
            tiers={"hero": 1}, pc_count=1,
        )
        count_as_short.resolve_interrupted_long_rest_counter("count_as_short")
        self.assertEqual(count_as_short.rest_state["consecutive_short_rests"], 2)

        reset_as_long = self.make_runtime()
        reset_as_long.rest_state["consecutive_short_rests"] = 2
        reset_as_long.resolve_rest(
            rest_type="long", interrupted=True, moves=[],
            tiers={"hero": 1}, pc_count=1,
        )
        reset_as_long.resolve_interrupted_long_rest_counter("reset_as_long")
        self.assertEqual(reset_as_long.rest_state["consecutive_short_rests"], 0)

    def test_interrupted_rest_counter_ruling_survives_snapshot_restore(self):
        runtime = self.make_runtime()
        runtime.resolve_rest(
            rest_type="long", interrupted=True, moves=[],
            tiers={"hero": 1}, pc_count=1,
        )
        restored = DaggerheartRollRuntime.from_snapshot(
            runtime.to_snapshot(), characters=runtime.characters,
            gm=runtime.gm, damage_targets=runtime.damage_targets,
        )
        self.assertTrue(restored.rest_state["counter_resolution_pending"])
        ruling = restored.resolve_interrupted_long_rest_counter("count_as_short")
        self.assertEqual(ruling["after"], 1)

    def test_three_completed_short_rests_require_long_rest(self):
        runtime = self.make_runtime()
        for _ in range(3):
            runtime.resolve_rest(
                rest_type="short", moves=[], tiers={"hero": 1},
                pc_count=1, gm_fear_die=1,
            )
        with self.assertRaisesRegex(ValueError, "Three consecutive Short Rests"):
            runtime.resolve_rest(
                rest_type="short", moves=[], tiers={"hero": 1},
                pc_count=1, gm_fear_die=1,
            )
        runtime.resolve_rest(
            rest_type="long", moves=[], tiers={"hero": 1},
            pc_count=1, gm_fear_die=1,
        )
        self.assertEqual(runtime.rest_state["consecutive_short_rests"], 0)

    def test_rest_counter_survives_runtime_snapshot_round_trip(self):
        runtime = self.make_runtime()
        runtime.resolve_rest(
            rest_type="short", moves=[], tiers={"hero": 1},
            pc_count=1, gm_fear_die=1,
        )
        restored = DaggerheartRollRuntime.from_snapshot(
            runtime.to_snapshot(), characters=runtime.characters,
            gm=runtime.gm, damage_targets=runtime.damage_targets,
        )
        self.assertEqual(restored.rest_state["consecutive_short_rests"], 1)
        for _ in range(2):
            restored.resolve_rest(
                rest_type="short", moves=[], tiers={"hero": 1},
                pc_count=1, gm_fear_die=1,
            )
        with self.assertRaisesRegex(ValueError, "Three consecutive Short Rests"):
            restored.resolve_rest(
                rest_type="short", moves=[], tiers={"hero": 1},
                pc_count=1, gm_fear_die=1,
            )

    def test_group_prepare_uses_one_move_per_participant(self):
        runtime = self.make_runtime(pc_count=2)
        event = runtime.resolve_rest(
            rest_type="short",
            moves=[{"character_id": "hero", "move": "prepare", "participants": ["hero", "ally"]}],
            tiers={"hero": 1, "ally": 1}, pc_count=2, gm_fear_die=1,
        )
        self.assertEqual(runtime.characters["hero"].hope, 4)
        self.assertEqual(runtime.characters["ally"].hope, 4)
        self.assertEqual(event["moves_used"], {"hero": 1, "ally": 1})

    def test_work_on_project_is_recorded_for_gm_decision_not_auto_advanced(self):
        runtime = self.make_runtime()
        with self.assertRaisesRegex(ValueError, "project description"):
            runtime.resolve_rest(
                rest_type="long",
                moves=[{"character_id": "hero", "move": "work_on_project"}],
                tiers={"hero": 1}, pc_count=1, gm_fear_die=1,
            )
        event = runtime.resolve_rest(
            rest_type="long",
            moves=[{
                "character_id": "hero", "move": "work_on_project",
                "project_description": "调查旧港仓库失踪的货物",
            }],
            tiers={"hero": 1}, pc_count=1, gm_fear_die=1,
        )
        self.assertTrue(event["moves_applied"][0]["gm_project_decision_required"])
        self.assertEqual(
            event["moves_applied"][0]["project_description"],
            "调查旧港仓库失踪的货物",
        )

    def test_environment_override_can_suppress_rest_fear_and_countdown(self):
        runtime = self.make_runtime()
        event = runtime.resolve_rest(
            rest_type="long", moves=[], tiers={"hero": 1}, pc_count=1,
            environment_override={
                "source": "Beach Day: R&R",
                "suppress_gm_fear": True,
                "suppress_long_term_countdown": True,
                "extra_downtime_moves": 1,
            },
        )
        self.assertIsNone(event["fear_event"])
        self.assertFalse(event["long_term_countdown_choice_required"])
        self.assertEqual(runtime.gm.fear, 0)


class StressAndDeathMoveTests(unittest.TestCase):
    def make_runtime(self, *, stress=0, stress_max=6, hp_marked=0, hp_max=6, hope=2, hope_max=6):
        actor = CharacterState(
            "hero", hope=hope, stress=stress, stress_max=stress_max,
            vulnerable=(stress == stress_max), hope_max=hope_max,
        )
        runtime = DaggerheartRollRuntime({"hero": actor}, GMState())
        runtime.damage_targets = {
            "hero": DamageTargetState(
                target_id="hero", kind="pc", hp_marked=hp_marked,
                hp_max=hp_max, major_threshold=4, severe_threshold=8,
            )
        }
        return runtime

    def test_stress_track_becomes_vulnerable_and_clears(self):
        runtime = self.make_runtime(stress=5, stress_max=6)
        marked = runtime.mark_stress("hero", 1)
        self.assertEqual(marked["stress_marked"], 1)
        self.assertTrue(runtime.characters["hero"].vulnerable)
        cleared = runtime.clear_stress("hero", 1)
        self.assertEqual(cleared["stress_after"], 5)
        self.assertFalse(runtime.characters["hero"].vulnerable)

    def test_excess_stress_marks_hp_and_can_trigger_death_move(self):
        runtime = self.make_runtime(stress=5, stress_max=6, hp_marked=5, hp_max=6)
        event = runtime.mark_stress("hero", 2)
        self.assertEqual(event["stress_marked"], 1)
        self.assertEqual(event["hp_marked_instead"], 1)
        self.assertTrue(event["death_move_required"])
        self.assertEqual(runtime.characters["hero"].death_status, "awaiting_death_move")

    def test_unconscious_pc_cannot_act_be_targeted_or_clear_stress(self):
        runtime = self.make_runtime(hp_marked=6)
        runtime.characters["hero"].death_status = "unconscious"
        with self.assertRaisesRegex(ValueError, "cannot take an ordinary action"):
            runtime.prepare(
                actor_id="hero", description="Act", difficulty=10,
                trait_name="本能", trait_value=1,
            )
        runtime.damage_results["incoming"] = {
            "status": "resolved", "damage_type": "physical", "total": 3,
        }
        with self.assertRaisesRegex(ValueError, "cannot be targeted"):
            runtime.apply_damage("incoming", "hero")
        with self.assertRaisesRegex(ValueError, "Only an active character"):
            runtime.clear_stress("hero", 1)

    def test_rest_cannot_heal_a_pc_before_their_pending_death_move(self):
        runtime = self.make_runtime(hp_marked=6)
        runtime.characters["hero"].death_status = "awaiting_death_move"
        runtime.characters["ally"] = CharacterState("ally")
        runtime.damage_targets["ally"] = make_target("ally")
        with self.assertRaisesRegex(ValueError, "resolve its Death Move"):
            runtime.resolve_rest(
                rest_type="long",
                moves=[{"character_id": "ally", "move": "tend_to_all_wounds", "target_id": "hero"}],
                tiers={"hero": 1, "ally": 1}, pc_count=2, gm_fear_die=1,
            )

    def test_automatic_hope_gain_respects_scar_reduced_hope_slots(self):
        runtime = DaggerheartRollRuntime(
            {"hero": CharacterState("hero", hope=5, hope_max=5)}, GMState()
        )
        draft = runtime.prepare(
            actor_id="hero", description="Test", difficulty=0,
            trait_name="本能", trait_value=0,
        )
        runtime.roll(draft["roll_id"], dice={"hope": 10, "fear": 2})
        runtime.commit(draft["roll_id"])
        self.assertEqual(runtime.characters["hero"].hope, 5)
        self.assertEqual(runtime.characters["hero"].hope_max, 5)

    def test_avoid_death_applies_scar_and_leaves_character_unconscious(self):
        runtime = self.make_runtime(hp_marked=6, hp_max=6)
        runtime.characters["hero"].death_status = "awaiting_death_move"
        event = runtime.resolve_death_move(
            "hero", "avoid_death", level=1, hope_die=1
        )
        self.assertTrue(event["scarred"])
        self.assertEqual(runtime.characters["hero"].hope_max, 5)
        self.assertEqual(runtime.characters["hero"].death_status, "unconscious")
        wake = runtime.wake_unconscious_character("hero", source="long_rest")
        self.assertEqual(wake["death_status"], "alive")

    def test_avoid_death_without_scar_has_no_hope_slot_loss(self):
        runtime = self.make_runtime(hp_marked=6, hp_max=6)
        runtime.characters["hero"].death_status = "awaiting_death_move"
        event = runtime.resolve_death_move(
            "hero", "avoid_death", level=1, hope_die=12
        )
        self.assertFalse(event["scarred"])
        self.assertEqual(runtime.characters["hero"].hope_max, 6)
        self.assertEqual(runtime.characters["hero"].death_status, "unconscious")

    def test_last_hope_slot_scar_ends_the_journey_without_wake_condition(self):
        runtime = self.make_runtime(hp_marked=6, hp_max=6, hope=1, hope_max=1)
        runtime.characters["hero"].death_status = "awaiting_death_move"
        event = runtime.resolve_death_move(
            "hero", "avoid_death", level=1, hope_die=1
        )
        self.assertEqual(runtime.characters["hero"].hope_max, 0)
        self.assertEqual(runtime.characters["hero"].death_status, "dead")
        self.assertIsNone(event["wake_condition"])

    def test_risk_it_all_hope_higher_survives_with_allocated_recovery(self):
        runtime = self.make_runtime(stress=3, hp_marked=6, hp_max=6)
        runtime.characters["hero"].death_status = "awaiting_death_move"
        event = runtime.resolve_death_move(
            "hero", "risk_it_all", level=1, hope_die=8, fear_die=3,
            hp_recovery=5, stress_clearance=3,
        )
        self.assertEqual(event["death_status"], "alive")
        self.assertEqual(runtime.damage_targets["hero"].hp_marked, 1)
        self.assertEqual(runtime.characters["hero"].stress, 0)

    def test_risk_it_all_critical_restores_all_hp_and_stress(self):
        runtime = self.make_runtime(stress=4, hp_marked=6, hp_max=6)
        runtime.characters["hero"].death_status = "awaiting_death_move"
        event = runtime.resolve_death_move(
            "hero", "risk_it_all", level=1, hope_die=7, fear_die=7
        )
        self.assertEqual(event["event_type"], "death_move_risk_it_all_critical")
        self.assertEqual(runtime.damage_targets["hero"].hp_marked, 0)
        self.assertEqual(runtime.characters["hero"].stress, 0)
        self.assertEqual(runtime.characters["hero"].death_status, "alive")

    def test_risk_it_all_fear_higher_dies(self):
        runtime = self.make_runtime(hp_marked=6, hp_max=6)
        runtime.characters["hero"].death_status = "awaiting_death_move"
        event = runtime.resolve_death_move(
            "hero", "risk_it_all", level=1, hope_die=3, fear_die=8
        )
        self.assertEqual(event["death_status"], "dead")

    def test_blaze_of_glory_requires_gm_approval(self):
        runtime = self.make_runtime(hp_marked=6, hp_max=6)
        runtime.characters["hero"].death_status = "awaiting_death_move"
        with self.assertRaisesRegex(ValueError, "GM approval"):
            runtime.resolve_death_move(
                "hero", "blaze_of_glory", level=1, gm_approved=False
            )
        event = runtime.resolve_death_move(
            "hero", "blaze_of_glory", level=1, gm_approved=True
        )
        self.assertTrue(event["automatic_critical_success"])
        self.assertTrue(event["final_action_required"])
        self.assertEqual(event["death_status"], "blaze_of_glory_pending")
        with self.assertRaisesRegex(ValueError, "final action description"):
            runtime.complete_blaze_of_glory("hero", " ")
        completed = runtime.complete_blaze_of_glory("hero", "以最后一击击碎封印")
        self.assertEqual(completed["death_status"], "dead")
        self.assertTrue(completed["automatic_critical_success"])


class CliIntegrationTests(unittest.TestCase):
    def test_rest_resolution_cli_persists_rest_counter_and_fear(self):
        runtime = DaggerheartRollRuntime(
            {"hero": CharacterState("hero")}, GMState()
        )
        runtime.damage_targets = {"hero": make_target("hero")}
        state = {
            "characters": {k: asdict(v) for k, v in runtime.characters.items()},
            "gm": asdict(runtime.gm),
            "damage_targets": {k: asdict(v) for k, v in runtime.damage_targets.items()},
            "runtime_snapshot": runtime.to_snapshot(),
        }
        response = process_request({
            "schema": "daggerheart-chat-runtime-request", "schema_version": 1,
            "request_id": "cli-rest-1", "operation": "resolve_rest",
            "state": state,
            "input": {
                "rest_type": "short", "moves": [], "tiers": {"hero": 1},
                "pc_count": 1, "gm_fear_die": 1,
            },
            "test_mode": True,
        })
        self.assertTrue(response["ok"])
        self.assertEqual(response["state"]["gm"]["fear"], 1)
        self.assertEqual(response["runtime_snapshot"]["rest_state"]["consecutive_short_rests"], 1)
        self.assertEqual(response["host_events"][0]["event_type"], "rest_resolved")
        self.assertEqual(response["host_events"][1]["event_type"], "rest_fear_gained")

    def test_mark_stress_cli_persists_vulnerable_and_overflow_hp(self):
        runtime = DaggerheartRollRuntime(
            {"hero": CharacterState("hero", hope=2, stress=5, stress_max=6)},
            GMState(),
        )
        runtime.damage_targets = {"hero": make_target("hero")}
        state = {
            "characters": {k: asdict(v) for k, v in runtime.characters.items()},
            "gm": asdict(runtime.gm),
            "damage_targets": {k: asdict(v) for k, v in runtime.damage_targets.items()},
            "runtime_snapshot": runtime.to_snapshot(),
        }
        response = process_request({
            "schema": "daggerheart-chat-runtime-request", "schema_version": 1,
            "request_id": "cli-stress-1", "operation": "mark_stress",
            "state": state, "input": {"character_id": "hero", "amount": 2},
        })
        self.assertTrue(response["ok"])
        self.assertEqual(response["state"]["characters"]["hero"]["stress"], 6)
        self.assertTrue(response["state"]["characters"]["hero"]["vulnerable"])
        self.assertEqual(response["state"]["damage_targets"]["hero"]["hp_marked"], 1)

    def test_death_move_cli_requires_test_mode_for_injected_dice(self):
        runtime = DaggerheartRollRuntime(
            {"hero": CharacterState("hero", death_status="awaiting_death_move")},
            GMState(),
        )
        runtime.damage_targets = {"hero": make_target("hero")}
        runtime.damage_targets["hero"].hp_marked = 6
        state = {
            "characters": {k: asdict(v) for k, v in runtime.characters.items()},
            "gm": asdict(runtime.gm),
            "damage_targets": {k: asdict(v) for k, v in runtime.damage_targets.items()},
            "runtime_snapshot": runtime.to_snapshot(),
        }
        request = {
            "schema": "daggerheart-chat-runtime-request", "schema_version": 1,
            "request_id": "cli-death-1", "operation": "resolve_death_move",
            "state": state,
            "input": {"character_id": "hero", "choice": "avoid_death", "level": 1, "hope_die": 1},
        }
        with self.assertRaisesRegex(ValueError, "Injected dice are allowed only in test_mode"):
            process_request(request)
        request["test_mode"] = True
        accepted = process_request(request)
        self.assertTrue(accepted["ok"])
        self.assertEqual(accepted["state"]["characters"]["hero"]["death_status"], "unconscious")
        self.assertEqual(accepted["state"]["characters"]["hero"]["hope_max"], 5)

    def test_apply_damage_returns_the_selected_targets_updated_card(self):
        runtime = DaggerheartRollRuntime(
            {"hero": CharacterState("hero")}, GMState()
        )
        runtime.damage_targets = {"hero": make_target("hero")}
        runtime.damage_results["cli-hit"] = {
            "damage_id": "cli-hit", "status": "resolved",
            "application_status": "pending", "target_id": None,
            "damage_type": "physical", "total": 5, "groups": [],
            "flat_modifier": 0, "critical": False, "critical_bonus": 0,
            "formula": "5 + 0 + 0",
        }
        state = {
            "characters": {k: asdict(v) for k, v in runtime.characters.items()},
            "gm": asdict(runtime.gm),
            "damage_targets": {k: asdict(v) for k, v in runtime.damage_targets.items()},
            "runtime_snapshot": runtime.to_snapshot(),
        }
        response = process_request({
            "schema": "daggerheart-chat-runtime-request", "schema_version": 1,
            "request_id": "cli-apply-1", "operation": "apply_damage",
            "state": state, "input": {"damage_id": "cli-hit", "target_id": "hero"},
        })
        self.assertTrue(response["ok"])
        self.assertEqual(
            response["player_card"]["data"]["current_resources"]["hp_marked"], 2
        )
        self.assertTrue(response["host_events"][0]["death_move_required"] is False)

    def test_confirm_roll_returns_cost_and_outcome_host_events(self):
        runtime = DaggerheartRollRuntime(
            {"hero": CharacterState("hero", hope=2)}, GMState()
        )
        draft = runtime.prepare(
            actor_id="hero", description="Test", difficulty=0,
            trait_name="本能", trait_value=1,
            experiences=[{"name": "经历", "value": 2}],
        )
        state = {
            "characters": {k: asdict(v) for k, v in runtime.characters.items()},
            "gm": asdict(runtime.gm), "damage_targets": {},
            "runtime_snapshot": runtime.to_snapshot(),
        }
        response = process_request({
            "schema": "daggerheart-chat-runtime-request", "schema_version": 1,
            "request_id": "cli-roll-1", "operation": "confirm_roll",
            "state": state,
            "input": {"roll_id": draft["roll_id"], "dice": {"hope": 10, "fear": 2}},
            "test_mode": True,
        })
        self.assertTrue(response["ok"])
        self.assertEqual(
            [event["event_type"] for event in response["host_events"]],
            ["roll_pre_costs_paid", "roll_resolved"],
        )


class HostEventTests(unittest.TestCase):
    def test_roll_cost_and_outcome_events_are_both_emitted(self):
        runtime = DaggerheartRollRuntime(
            {"hero": CharacterState("hero", hope=2)}, GMState()
        )
        draft = runtime.prepare(
            actor_id="hero", description="Test", difficulty=0,
            trait_name="本能", trait_value=1,
            experiences=[{"name": "经历", "value": 2}],
        )
        runtime.roll(draft["roll_id"], dice={"hope": 10, "fear": 2})
        runtime.commit(draft["roll_id"])
        events = runtime.host_event_payloads(
            draft["roll_id"],
            resource_fields={
                "actor_hope": "characters.hero.hope",
                "actor_stress": "characters.hero.stress",
                "gm_fear": "gm.fear", "helpers": {},
            },
        )
        self.assertEqual(events[0]["event_type"], "roll_pre_costs_paid")
        self.assertEqual(events[0]["resource_deltas"], {"characters.hero.hope": -1})
        self.assertEqual(events[1]["event_type"], "roll_resolved")


if __name__ == "__main__":
    unittest.main()
