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


class DaggerheartChatRuntimeCliTests(unittest.TestCase):
    def test_healthcheck_does_not_require_campaign_state(self):
        result = process_request({
            "schema": REQUEST_SCHEMA, "schema_version": 1,
            "request_id": "health-1", "operation": "healthcheck",
        })
        self.assertTrue(result["ok"])
        self.assertIn("prepare_roll", result["supported_operations"])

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
        state = prepared["state"]
        state["runtime_snapshot"] = prepared["runtime_snapshot"]
        result = process_request(request(
            "confirm_roll", state=state,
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
        self.assertNotIn("gm_fear", card)
        self.assertEqual(result["host_events"][0]["event_type"], "roll_resolved")

    def test_injected_dice_are_rejected_outside_test_mode(self):
        prepared = process_request(request(
            "prepare_roll",
            input_data={
                "actor_id": "pc-1", "description": "test", "difficulty": 1,
                "trait_name": "敏捷", "trait_value": 0, "roll_id": "roll-2",
            },
        ))
        state = prepared["state"]
        state["runtime_snapshot"] = prepared["runtime_snapshot"]
        with self.assertRaisesRegex(ValueError, "test_mode"):
            process_request(request(
                "confirm_roll", state=state,
                input_data={"roll_id": "roll-2", "dice": {"hope": 1, "fear": 1}},
            ))

    def test_unknown_operation_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported operation"):
            process_request(request("delete_everything"))


if __name__ == "__main__":
    unittest.main()
