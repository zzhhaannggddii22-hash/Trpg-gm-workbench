import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "GM_Training" / "Runtime"))
from gm_turn_workflow_runtime import TurnRuntime


def projection(npc_id="anya"):
    anchors = {
        "stable_traits": "direct",
        "interests_attention": "notices surroundings",
        "goals_concerns": "keep group safe",
        "behavior_voice": "plain-spoken",
        "relationships_boundaries": "cares about companions",
        "knowledge_limits": "only witnessed events",
        "current_situation": "resting after escape",
    }
    return {"characters": [{
        "npc_id": npc_id,
        "source_refs": ["character-sheet", "gm-only-profile"],
        "anchors": anchors,
    }]}


def simulation(npc_id="anya"):
    return {"characters": [{
        "npc_id": npc_id,
        "attention": "watching the passage",
        "knowledge_scope": "only witnessed the escape",
        "relationship_stance": "concerned",
        "available_behaviors": ["keep watch", "ask a question"],
        "selected_behavior": "keep watch",
        "behavior_basis": "the group needs time to recover",
    }]}


class TestNpcCrossRoute(unittest.TestCase):
    def scene_evidence(self, with_npc=True, include_projection=True, include_sim=True):
        ev = {
            "intent": {"task_summary": "observe companions"},
            "scene_context": {"scene_status": "companions are present"},
            "continuity": {"continuity_check": "same scene"},
            "npc_scope": {
                "involved": with_npc,
                "npc_ids": ["anya"] if with_npc else [],
                "reason": "active companion" if with_npc else "no NPC involved",
            },
        }
        if with_npc and include_projection:
            ev["npc_projection"] = projection()
        if with_npc and include_sim:
            ev["npc_simulation"] = simulation()
        return ev

    def test_scene_without_scope_fails_closed(self):
        rt = TurnRuntime()
        receipt = rt.submit_scene("observe", "two companions nearby", "same passage")
        self.assertEqual(receipt["gate"], "BLOCKED")
        self.assertIn("npc_scope", receipt["missing"])

    def test_scene_with_no_npc_requires_explicit_empty_scope(self):
        rt = TurnRuntime()
        receipt = rt.submit_turn("SCENE", self.scene_evidence(with_npc=False))
        self.assertEqual(receipt["gate"], "ALLOW")
        self.assertNotIn("npc_simulation", receipt["completed"])

    def test_scene_with_npc_requires_projection_and_simulation(self):
        rt = TurnRuntime()
        receipt = rt.submit_turn("SCENE", self.scene_evidence())
        self.assertEqual(receipt["gate"], "ALLOW")
        self.assertIn("npc_simulation", receipt["completed"])

    def test_missing_simulation_blocks(self):
        rt = TurnRuntime()
        receipt = rt.submit_turn("SCENE", self.scene_evidence(include_sim=False))
        self.assertEqual(receipt["gate"], "BLOCKED")
        self.assertIn("npc_simulation", receipt["missing"])

    def test_projection_cached_but_simulation_repeats_each_turn(self):
        rt = TurnRuntime()
        self.assertEqual(rt.submit_turn("SCENE", self.scene_evidence())["gate"], "ALLOW")
        receipt = rt.submit_turn("SCENE", self.scene_evidence(include_projection=False))
        self.assertEqual(receipt["gate"], "ALLOW")
        self.assertIn("npc_projection", receipt["completed"])
        self.assertIn("npc_simulation", receipt["completed"])

    def test_action_runs_npc_subflow_before_resolution(self):
        rt = TurnRuntime()
        ev = {
            "intent": {"task_summary": "approach companion"},
            "current_state": {"state_source": "active scene", "state_status": "current"},
            "authority": {"sources": ["active scene"], "checked_scope": "current action"},
            "risk_and_choice": {"risk_status": "low", "choice_status": "choice preserved"},
            "npc_scope": {"involved": True, "npc_ids": ["anya"], "reason": "directly affects companion"},
            "npc_projection": projection(), "npc_simulation": simulation(),
            "resolution": {"result_status": "resolved"},
            "state_delta": {"changes": "none"},
            "downstream": {"checked": "no persistent change"},
        }
        receipt = rt.submit_turn("ACTION", ev)
        self.assertEqual(receipt["gate"], "ALLOW")
        self.assertLess(receipt["completed"].index("npc_simulation"), receipt["completed"].index("resolution"))

    def test_rule_runs_npc_subflow(self):
        rt = TurnRuntime()
        ev = {
            "intent": {"task_summary": "resolve NPC reaction"},
            "authority": {"sources": ["system rules"], "checked_scope": "NPC action"},
            "npc_scope": {"involved": True, "npc_ids": ["anya"], "reason": "ruling determines NPC action"},
            "npc_projection": projection(), "npc_simulation": simulation(),
            "rule_validation": {"trigger": "applicable", "cost_order_exceptions": "none"},
            "resolution": {"result_status": "resolved"},
        }
        self.assertEqual(rt.submit_turn("RULE", ev)["gate"], "ALLOW")

    def test_save_simulates_before_state_write(self):
        rt = TurnRuntime()
        ev = {
            "npc_scope": {"involved": True, "npc_ids": ["anya"], "reason": "NPC state changed"},
            "npc_projection": projection(), "npc_simulation": simulation(),
            "state_delta": {"changes": "anya location updated"},
            "write_receipt": {"write_result": "saved"},
            "readback": {"readback_result": "verified"},
        }
        receipt = rt.submit_turn("SAVE", ev)
        self.assertEqual(receipt["gate"], "ALLOW")
        self.assertLess(receipt["completed"].index("npc_simulation"), receipt["completed"].index("state_delta"))

    def test_preflight_simulation_follows_projection(self):
        rt = TurnRuntime()
        ev = {
            "campaign_binding": {"campaign_id": "test", "system_id": "test", "ruleset_version": "1"},
            "state_checkpoint": {"checkpoint_source": "test", "checkpoint_status": "current"},
            "scene_context": {"scene_status": "anya present"},
            "npc_scope": {"involved": True, "npc_ids": ["anya"], "reason": "active scene NPC"},
            "npc_projection": projection(), "npc_simulation": simulation(),
            "rules_quickref": {"sources": ["rules"], "scope": "entry"},
            "entry_gate": {"gate": "ready"},
        }
        receipt = rt.submit_turn("PREFLIGHT", ev)
        self.assertEqual(receipt["gate"], "ALLOW")
        self.assertLess(receipt["completed"].index("npc_projection"), receipt["completed"].index("npc_simulation"))

    def test_npc_scope_cannot_be_marked_not_applicable(self):
        rt = TurnRuntime()
        ev = {
            "intent": {"task_summary": "observe"},
            "scene_context": {"scene_status": "anya present"},
            "continuity": {"continuity_check": "same scene"},
            "npc_scope": {"status": "NOT_APPLICABLE", "reason": "skip"},
        }
        self.assertEqual(rt.submit_turn("SCENE", ev)["gate"], "BLOCKED")

    def test_manual_route_cannot_skip_npc_simulation(self):
        rt = TurnRuntime()
        rt.begin_turn("ACTION")
        rt.complete_step("intent", {"task_summary": "approach companion"})
        rt.complete_step("current_state", {"state_source": "scene", "state_status": "current"})
        rt.complete_step("authority", {"sources": ["scene"], "checked_scope": "action"})
        rt.complete_step("risk_and_choice", {"risk_status": "low", "choice_status": "preserved"})
        rt.complete_step("npc_scope", {"involved": True, "npc_ids": ["anya"], "reason": "affected"})
        with self.assertRaisesRegex(Exception, "before mandatory npc_simulation"):
            rt.complete_step("resolution", {"result_status": "resolved"})

    def test_dedicated_npc_route_remains_valid(self):
        rt = TurnRuntime()
        ev = {
            "intent": {"task_summary": "decide what anya does"},
            "scene_context": {"scene_status": "anya present"},
            "npc_projection": projection(), "npc_simulation": simulation(),
        }
        receipt = rt.submit_turn("NPC", ev, payload={"npc_ids": ["anya"]})
        self.assertEqual(receipt["gate"], "ALLOW")


if __name__ == "__main__":
    unittest.main()
