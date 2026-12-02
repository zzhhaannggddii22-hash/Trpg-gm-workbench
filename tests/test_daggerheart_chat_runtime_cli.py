import unittest

from Systems.Daggerheart.Runtime.chat_runtime_cli import (
    REQUEST_SCHEMA, process_request,
)


def base_state():
    return {
        "characters": {
            "pc-1": {
                "character_id": "pc-1", "hope": 2, "stress": 0,
                "stress_max": 6, "vulnerable": False,
            }
        },
        "gm": {"fear": 0},
        "damage_targets": {},
        "runtime_snapshot": None,
    }


def adversary_target_state():
    state = base_state()
    state["damage_targets"] = {
        "enemy-1": {
            "target_id": "enemy-1", "kind": "adversary",
            "hp_marked": 0, "hp_max": 6,
            "major_threshold": 5, "severe_threshold": 10,
        }
    }
    return state


def pc_target_state():
    state = base_state()
    state["damage_targets"] = {
        "pc-1": {
            "target_id": "pc-1", "kind": "pc",
            "hp_marked": 0, "hp_max": 6,
            "major_threshold": 5, "severe_threshold": 10,
            "armor_slots": 2, "armor_slots_marked": 0,
        }
    }
    return state


def request(operation, *, state=None, input_data=None, test_mode=False):
    return {
        "schema": REQUEST_SCHEMA,
        "schema_version": 1,
        "request_id": "test-request-1",
        "operation": operation,
        "state": base_state() if state is None else state,
        "input": {} if input_data is None else input_data,
        "test_mode": test_mode,
    }


def continue_state(response):
    state = response["state"]
    state["runtime_snapshot"] = response["runtime_snapshot"]
    return state


class DaggerheartChatRuntimeCliTests(unittest.TestCase):
    def test_healthcheck_does_not_require_campaign_state(self):
        result = process_request({
            "schema": REQUEST_SCHEMA, "schema_version": 1,
            "request_id": "health-1", "operation": "healthcheck",
        })
        self.assertTrue(result["ok"])
        self.assertIn("prepare_roll", result["supported_operations"])
        self.assertIn("apply_damage", result["supported_operations"])

    def test_prepare_returns_player_card_and_persistable_snapshot(self):
        result = process_request(request(
            "prepare_roll",
            input_data={
                "flow": "action", "actor_id": "pc-1",
                "description": "翻越湿滑的围墙", "difficulty": 10,
                "trait_name": "敏捷", "trait_value": 1,
                "roll_id": "roll-1",
            },
        ))
        self.assertTrue(result["ok"])
        self.assertEqual(result["player_card"]["data"]["kind"], "roll_draft")
        self.assertEqual(result["player_card"]["data"]["pending_notice"], "等待确认投掷")
        self.assertEqual(result["runtime_snapshot"]["drafts"]["roll-1"]["status"], "draft")
        self.assertNotIn("fear", result["player_card"]["data"])

    def test_confirm_uses_runtime_and_returns_player_safe_result(self):
        prepared = process_request(request(
            "prepare_roll",
            input_data={
                "flow": "action", "actor_id": "pc-1",
                "description": "翻越湿滑的围墙", "difficulty": 10,
                "trait_name": "敏捷", "trait_value": 1,
                "roll_id": "roll-1",
            },
        ))
        result = process_request(request(
            "confirm_roll", state=continue_state(prepared),
            input_data={"roll_id": "roll-1", "dice": {"hope": 6, "fear": 3}},
            test_mode=True,
        ))
        self.assertTrue(result["ok"])
        card = result["player_card"]["data"]
        self.assertEqual(card["kind"], "roll_result")
        self.assertEqual(card["result"], "希望成功")
        self.assertEqual(card["dice"]["hope"], 6)
        self.assertEqual(card["dice"]["fear"], 3)
        self.assertEqual(result["state"]["characters"]["pc-1"]["hope"], 3)
        self.assertEqual(result["state"]["gm"]["fear"], 0)
        self.assertEqual(card["resource_changes"]["fear"], 0)
        self.assertEqual(card["current_resources"]["fear"], 0)
        self.assertNotIn("gm_fear", card)
        self.assertEqual(result["host_events"][0]["event_type"], "roll_resolved")

    def test_confirm_fear_roll_increments_public_fear_track(self):
        prepared = process_request(request(
            "prepare_roll",
            input_data={
                "actor_id": "pc-1", "description": "面对危险", "difficulty": 1,
                "trait_name": "敏捷", "trait_value": 0, "roll_id": "roll-fear",
            },
        ))
        result = process_request(request(
            "confirm_roll", state=continue_state(prepared),
            input_data={"roll_id": "roll-fear", "dice": {"hope": 2, "fear": 8}},
            test_mode=True,
        ))
        card = result["player_card"]["data"]
        self.assertEqual(card["result"], "恐惧成功")
        self.assertEqual(card["resource_changes"]["fear"], 1)
        self.assertEqual(card["current_resources"]["fear"], 1)
        self.assertNotIn("gm_fear", card)

    def test_injected_action_dice_are_rejected_outside_test_mode(self):
        prepared = process_request(request(
            "prepare_roll",
            input_data={
                "actor_id": "pc-1", "description": "test", "difficulty": 1,
                "trait_name": "敏捷", "trait_value": 0, "roll_id": "roll-2",
            },
        ))
        with self.assertRaisesRegex(ValueError, "test_mode"):
            process_request(request(
                "confirm_roll", state=continue_state(prepared),
                input_data={"roll_id": "roll-2", "dice": {"hope": 1, "fear": 1}},
            ))

    def test_pc_attack_damage_and_application_lifecycle(self):
        prepared = process_request(request(
            "prepare_roll", state=adversary_target_state(),
            input_data={
                "flow": "attack", "actor_id": "pc-1", "target_id": "enemy-1",
                "description": "攻击测试目标", "difficulty": 1,
                "trait_name": "力量", "trait_value": 0, "roll_id": "attack-1",
            },
        ))
        rolled = process_request(request(
            "confirm_roll", state=continue_state(prepared),
            input_data={"roll_id": "attack-1", "dice": {"hope": 6, "fear": 3}},
            test_mode=True,
        ))
        damage_draft = process_request(request(
            "prepare_damage", state=continue_state(rolled),
            input_data={
                "attack_roll_id": "attack-1",
                "dice_groups": [{"count": 1, "sides": 8, "source": "武器"}],
                "damage_type": "physical", "damage_id": "damage-1",
            },
        ))
        self.assertEqual(damage_draft["player_card"]["data"]["kind"], "damage_draft")
        damage_roll = process_request(request(
            "roll_damage", state=continue_state(damage_draft),
            input_data={"damage_id": "damage-1", "dice": {"0": [5]}},
            test_mode=True,
        ))
        self.assertEqual(damage_roll["player_card"]["data"]["result"], 5)
        self.assertEqual(damage_roll["player_card"]["data"]["current_resources"]["fear"], 0)
        applied = process_request(request(
            "apply_damage", state=continue_state(damage_roll),
            input_data={
                "damage_id": "damage-1", "target_id": "enemy-1",
                "damage_fields": {"enemy-1": {"hp": "adversaries.enemy-1.hp"}},
            },
        ))
        self.assertEqual(applied["state"]["damage_targets"]["enemy-1"]["hp_marked"], 2)
        self.assertEqual(applied["player_card"]["data"]["current_resources"]["fear"], 0)
        self.assertEqual(
            applied["host_events"][0]["resource_deltas"],
            {"adversaries.enemy-1.hp": 2},
        )
        self.assertEqual(applied["player_card"]["data"]["pending_notice"], "伤害已应用")

    def test_adversary_attack_and_damage_lifecycle(self):
        initial_state = pc_target_state()
        initial_state["gm"]["fear"] = 1
        prepared = process_request(request(
            "prepare_adversary_attack", state=initial_state,
            input_data={
                "attacker_id": "enemy-1", "target_id": "pc-1",
                "attack_modifier": 2, "target_evasion": 10,
                "damage_groups": [{"count": 1, "sides": 6}],
                "experience": {"name": "猎手", "value": 2},
                "description": "敌方攻击测试", "attack_id": "enemy-attack-1",
            },
        ))
        rolled = process_request(request(
            "roll_adversary_attack", state=continue_state(prepared),
            input_data={
                "attack_id": "enemy-attack-1", "d20": 12,
                "gm_fear_field": "gm.fear",
            },
            test_mode=True,
        ))
        self.assertEqual(rolled["player_card"]["data"]["result"], "命中")
        self.assertEqual(rolled["player_card"]["data"]["resource_changes"]["fear"], -1)
        self.assertEqual(rolled["player_card"]["data"]["current_resources"]["fear"], 0)
        self.assertEqual(rolled["host_events"][0]["resource_deltas"], {"gm.fear": -1})
        damage_draft = process_request(request(
            "prepare_adversary_damage", state=continue_state(rolled),
            input_data={"attack_id": "enemy-attack-1", "damage_id": "enemy-damage-1"},
        ))
        damage_roll = process_request(request(
            "roll_damage", state=continue_state(damage_draft),
            input_data={"damage_id": "enemy-damage-1", "dice": {"0": [5]}},
            test_mode=True,
        ))
        applied = process_request(request(
            "apply_damage", state=continue_state(damage_roll),
            input_data={
                "damage_id": "enemy-damage-1", "target_id": "pc-1",
                "armor_slots_to_mark": 1,
                "damage_fields": {"pc-1": {
                    "hp": "characters.pc-1.hp",
                    "armor_slots": "characters.pc-1.armor_slots_marked",
                }},
            },
        ))
        target = applied["state"]["damage_targets"]["pc-1"]
        self.assertEqual(target["hp_marked"], 1)
        self.assertEqual(target["armor_slots_marked"], 1)
        self.assertEqual(
            applied["host_events"][0]["resource_deltas"],
            {"characters.pc-1.hp": 1, "characters.pc-1.armor_slots_marked": 1},
        )

    def test_unknown_operation_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported operation"):
            process_request(request("delete_everything"))


if __name__ == "__main__":
    unittest.main()
