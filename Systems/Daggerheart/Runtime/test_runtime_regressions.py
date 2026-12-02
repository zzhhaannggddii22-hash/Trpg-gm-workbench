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


class CliIntegrationTests(unittest.TestCase):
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
