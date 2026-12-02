"""Daggerheart roll runtime adapter.

A small, deterministic-core adapter for Action and Reaction rolls.
The host supplies character/scene data and may inject dice for tests.
This module is not a complete GM runtime or character-sheet database.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from copy import deepcopy
import secrets
import uuid


FLOW_IDS = {
    "action": "DH-ROLL-ACTION",
    "attack": "DH-ROLL-ATTACK",
    "spellcast": "DH-ROLL-SPELLCAST",
    "reaction": "DH-ROLL-REACTION",
}
MAX_HOPE = 6
MAX_FEAR = 12


def _die(sides: int) -> int:
    return secrets.randbelow(sides) + 1


def _bounded_delta(value: int, delta: int, maximum: int) -> tuple[int, int]:
    after = min(maximum, max(0, value + delta))
    return after, after - value


@dataclass
class CharacterState:
    character_id: str
    hope: int = 2
    stress: int = 0
    stress_max: int = 6
    vulnerable: bool = False

    def validate(self) -> None:
        if not self.character_id:
            raise ValueError("character_id is required")
        if not 0 <= self.hope <= MAX_HOPE:
            raise ValueError("Hope must be between 0 and 6")
        if not 0 <= self.stress <= self.stress_max:
            raise ValueError("Stress is outside its valid range")


@dataclass
class GMState:
    fear: int = 0

    def validate(self) -> None:
        if not 0 <= self.fear <= MAX_FEAR:
            raise ValueError("Fear must be between 0 and 12")


@dataclass
class RollDraft:
    roll_id: str
    flow: str
    actor_id: str
    description: str
    difficulty: int
    trait_name: str
    trait_value: int
    damage_roll_required: bool = False
    target_id: str | None = None
    modifiers: list[dict] = field(default_factory=list)
    experiences: list[dict] = field(default_factory=list)
    advantage_sources: list[str] = field(default_factory=list)
    disadvantage_sources: list[str] = field(default_factory=list)
    help_character_ids: list[str] = field(default_factory=list)
    status: str = "draft"

    @property
    def modifier_total(self) -> int:
        return (
            self.trait_value
            + sum(int(item["value"]) for item in self.modifiers)
            + sum(int(item["value"]) for item in self.experiences)
        )


class DaggerheartRollRuntime:
    """Stateful roll lifecycle with idempotent resolution and UI-ready payloads."""

    def __init__(self, characters: dict[str, CharacterState], gm: GMState):
        self.characters = characters
        self.gm = gm
        self.drafts: dict[str, RollDraft] = {}
        self.results: dict[str, dict] = {}
        self.events: dict[str, dict] = {}
        self.cost_events: dict[str, dict] = {}
        self.damage_drafts: dict[str, dict] = {}
        self.damage_results: dict[str, dict] = {}
        for character in self.characters.values():
            character.validate()
        self.gm.validate()

    def prepare(
        self, *, flow: str = "action", actor_id: str, description: str,
        difficulty: int, trait_name: str, trait_value: int,
        damage_roll_required: bool = False, target_id: str | None = None,
        modifiers: list[dict] | None = None,
        experiences: list[dict] | None = None,
        advantage_sources: list[str] | None = None,
        disadvantage_sources: list[str] | None = None,
        help_character_ids: list[str] | None = None,
        roll_id: str | None = None,
    ) -> dict:
        if flow not in FLOW_IDS:
            raise ValueError("Unsupported roll flow")
        if actor_id not in self.characters:
            raise ValueError("Unknown acting character")
        if difficulty < 0:
            raise ValueError("Difficulty cannot be negative")
        if not trait_name:
            raise ValueError("Trait name is required")
        if not isinstance(trait_value, int):
            raise ValueError("Trait value must be an integer")
        roll_id = roll_id or str(uuid.uuid4())
        if roll_id in self.drafts or roll_id in self.results:
            raise ValueError("roll_id already exists")
        help_ids = list(help_character_ids or [])
        if len(help_ids) != len(set(help_ids)):
            raise ValueError("A helper may only assist once")
        if actor_id in help_ids:
            raise ValueError("The acting character cannot help themselves")
        if flow == "reaction" and help_ids:
            raise ValueError("Reaction Rolls cannot use Help an Ally")
        for helper_id in help_ids:
            if helper_id not in self.characters:
                raise ValueError(f"Unknown helper: {helper_id}")
            if self.characters[helper_id].hope < 1:
                raise ValueError(f"Helper {helper_id} cannot afford 1 Hope")
        draft = RollDraft(
            roll_id=roll_id, flow=flow, actor_id=actor_id,
            description=description, difficulty=difficulty,
            trait_name=trait_name, trait_value=trait_value,
            damage_roll_required=(flow == "attack" or damage_roll_required),
            target_id=target_id,
            modifiers=deepcopy(modifiers or []),
            experiences=deepcopy(experiences or []),
            advantage_sources=list(advantage_sources or []),
            disadvantage_sources=list(disadvantage_sources or []),
            help_character_ids=help_ids,
        )
        for item in draft.modifiers:
            if not isinstance(item.get("value"), int) or not item.get("source"):
                raise ValueError("Each modifier requires integer value and source")
        experience_names = [item.get("name") for item in draft.experiences]
        if any(not name for name in experience_names) or len(experience_names) != len(set(experience_names)):
            raise ValueError("Each Experience must have a unique non-empty name")
        for item in draft.experiences:
            if not isinstance(item.get("value"), int):
                raise ValueError("Each Experience requires an integer modifier")
        required_actor_hope = len(draft.experiences)
        if self.characters[actor_id].hope < required_actor_hope:
            raise ValueError("Not enough Hope to utilize selected Experiences")
        self.drafts[roll_id] = draft
        return self._draft_card(draft)

    @staticmethod
    def _draft_card(draft: RollDraft) -> dict:
        net = len(draft.advantage_sources) - len(draft.disadvantage_sources)
        return {
            "card_type": "roll_draft",
            "roll_id": draft.roll_id,
            "flow": draft.flow,
            "flow_id": FLOW_IDS[draft.flow],
            "actor_id": draft.actor_id,
            "description": draft.description,
            "trait": {"name": draft.trait_name, "value": draft.trait_value},
            "difficulty": draft.difficulty,
            "target_id": draft.target_id,
            "damage_roll_required": draft.damage_roll_required,
            "modifiers": deepcopy(draft.modifiers),
            "experiences": deepcopy(draft.experiences),
            "experience_hope_cost": len(draft.experiences),
            "pre_roll_hope_cost": len(draft.experiences) + len(draft.help_character_ids),
            "advantage_sources": list(draft.advantage_sources),
            "disadvantage_sources": list(draft.disadvantage_sources),
            "advantage_state": "advantage" if net > 0 else "disadvantage" if net < 0 else "none",
            "help_character_ids": list(draft.help_character_ids),
            "helper_hope_cost": len(draft.help_character_ids),
            "status": draft.status,
            "requires_confirmation": True,
        }

    def cancel(self, roll_id: str) -> dict:
        draft = self.drafts.get(roll_id)
        if draft is None:
            raise KeyError("Unknown roll draft")
        if draft.status != "draft":
            raise ValueError("Only an unconfirmed draft can be cancelled")
        draft.status = "cancelled"
        return {"roll_id": roll_id, "status": "cancelled", "state_changed": False}

    def roll(self, roll_id: str, *, dice: dict | None = None) -> dict:
        """Confirm and roll once. Inject dice as {hope, fear, advantage?, help:[...]} for tests."""
        if roll_id in self.results:
            return deepcopy(self.results[roll_id])
        draft = self.drafts.get(roll_id)
        if draft is None:
            raise KeyError("Unknown roll draft")
        if draft.status != "draft":
            raise ValueError("Roll draft is not awaiting confirmation")
        for helper_id in draft.help_character_ids:
            if self.characters[helper_id].hope < 1:
                raise ValueError(f"Helper {helper_id} can no longer afford 1 Hope")
        dice = deepcopy(dice or {})
        hope_die = int(dice["hope"] if "hope" in dice else _die(12))
        fear_die = int(dice["fear"] if "fear" in dice else _die(12))
        if not 1 <= hope_die <= 12 or not 1 <= fear_die <= 12:
            raise ValueError("Hope and Fear dice must each be d12")
        help_dice = list(dice.get("help", []))
        if len(help_dice) != len(draft.help_character_ids):
            raise ValueError("One d6 result is required for each helper")
        if any(not isinstance(value, int) or not 1 <= value <= 6 for value in help_dice):
            raise ValueError("Help dice must be d6")
        net_advantage = len(draft.advantage_sources) - len(draft.disadvantage_sources)
        situational_die = dice.get("advantage")
        if net_advantage == 0:
            situational_die = None
        elif situational_die is None:
            situational_die = _die(6)
        if situational_die is not None and (
            not isinstance(situational_die, int) or not 1 <= situational_die <= 6
        ):
            raise ValueError("Situational d6 must be between 1 and 6")
        # Help dice are external advantage dice. They stack with the actor's
        # own disadvantage, but compete with the actor's own advantage die.
        advantage_candidates = list(help_dice)
        if net_advantage > 0 and situational_die is not None:
            advantage_candidates.append(situational_die)
        selected_bonus_die = max(advantage_candidates) if advantage_candidates else None
        selected_bonus_source = None
        if selected_bonus_die is not None:
            if net_advantage > 0 and situational_die == selected_bonus_die:
                selected_bonus_source = "advantage"
            else:
                selected_bonus_source = "help"
        disadvantage_penalty = situational_die if net_advantage < 0 else 0
        modifier_total = draft.modifier_total
        if selected_bonus_die is not None:
            modifier_total += selected_bonus_die
        if disadvantage_penalty:
            modifier_total -= disadvantage_penalty

        # Hope costs are paid at roll confirmation, before the dice result is
        # exposed. Replays return the stored result and never charge again.
        actor = self.characters[draft.actor_id]
        actor_hope_cost = len(draft.experiences)
        if actor.hope < actor_hope_cost:
            raise ValueError("Not enough Hope to utilize selected Experiences")
        for helper_id in draft.help_character_ids:
            if self.characters[helper_id].hope < 1:
                raise ValueError(f"Helper {helper_id} can no longer afford 1 Hope")
        cost_before = {
            "actor_hope": actor.hope,
            "helper_hope": {key: self.characters[key].hope for key in draft.help_character_ids},
        }
        if actor_hope_cost:
            actor.hope -= actor_hope_cost
        for helper_id in draft.help_character_ids:
            self.characters[helper_id].hope -= 1
        cost_after = {
            "actor_hope": actor.hope,
            "helper_hope": {key: self.characters[key].hope for key in draft.help_character_ids},
        }
        cost_delta = {
            "actor_hope": -actor_hope_cost,
            "helper_hope": {key: -1 for key in draft.help_character_ids},
        }
        cost_event = {
            "event_id": f"roll-cost:{roll_id}",
            "roll_id": roll_id,
            "event_type": "roll_pre_costs_paid",
            "before": cost_before,
            "delta": cost_delta,
            "after": cost_after,
            "status": "committed",
        }
        self.cost_events[roll_id] = cost_event
        total = hope_die + fear_die + modifier_total
        critical = hope_die == fear_die
        success = True if critical else total >= draft.difficulty
        if draft.flow == "reaction":
            result_kind = "reaction_critical" if critical else (
                "reaction_success" if success else "reaction_failure"
            )
        elif critical:
            result_kind = "critical_success"
        elif success and hope_die > fear_die:
            result_kind = "success_with_hope"
        elif success:
            result_kind = "success_with_fear"
        elif hope_die > fear_die:
            result_kind = "failure_with_hope"
        else:
            result_kind = "failure_with_fear"
        draft.status = "rolled"
        result = {
            "card_type": "roll_result",
            "roll_id": roll_id,
            "flow": draft.flow,
            "flow_id": FLOW_IDS[draft.flow],
            "actor_id": draft.actor_id,
            "description": draft.description,
            "trait": {"name": draft.trait_name, "value": draft.trait_value},
            "difficulty": draft.difficulty,
            "target_id": draft.target_id,
            "dice": {
                "hope": hope_die, "fear": fear_die,
                "situational_die": situational_die,
                "situational_die_type": "advantage" if net_advantage > 0 else "disadvantage" if net_advantage < 0 else None,
                "help": help_dice,
                "selected_bonus_die": selected_bonus_die,
                "selected_bonus_source": selected_bonus_source,
                "disadvantage_penalty": disadvantage_penalty,
            },
            "modifiers": deepcopy(draft.modifiers),
            "experiences": deepcopy(draft.experiences),
            "experience_hope_cost": actor_hope_cost,
            "pre_roll_cost_event": deepcopy(cost_event),
            "modifier_breakdown": {
                "trait": draft.trait_value,
                "experiences": deepcopy(draft.experiences),
                "other_modifiers": deepcopy(draft.modifiers),
                "selected_bonus_die": selected_bonus_die,
                "disadvantage_penalty": disadvantage_penalty,
            },
            "modifier_total": modifier_total,
            "formula": f"{hope_die} + {fear_die} + {modifier_total}",
            "total": total,
            "success": success,
            "critical": critical,
            "result": result_kind,
            "resource_delta": {
                "hope": -actor_hope_cost,
                "fear": 0,
                "stress": 0,
                "helpers": {helper: -1 for helper in draft.help_character_ids},
            },
            "resource_after": deepcopy(cost_after),
            "next_step": self._next_step(
                draft.flow, result_kind, damage_roll_required=draft.damage_roll_required
            ),
            "status": "awaiting_commit",
        }
        self.results[roll_id] = result
        return deepcopy(result)

    @staticmethod
    def _next_step(
        flow: str, result_kind: str, *, damage_roll_required: bool = False
    ) -> str:
        if result_kind in {"critical_success", "success_with_hope", "success_with_fear"}:
            if flow == "attack" or (flow == "spellcast" and damage_roll_required):
                return "damage_roll"
            if flow == "spellcast":
                return "spell_effect_resolution"
        if flow == "reaction":
            return "apply_reaction_outcome"
        if result_kind == "success_with_fear":
            return "gm_consequence"
        if result_kind in {"failure_with_hope", "failure_with_fear"}:
            return "gm_move"
        return "narrative_resolution"

    def commit(self, roll_id: str) -> dict:
        if roll_id in self.events:
            return deepcopy(self.events[roll_id])
        result = self.results.get(roll_id)
        draft = self.drafts.get(roll_id)
        if result is None or draft is None:
            raise KeyError("Roll must be rolled before commit")
        if result["status"] != "awaiting_commit":
            raise ValueError("Roll is not awaiting commit")
        actor = self.characters[draft.actor_id]
        cost_event = self.cost_events.get(roll_id, {
            "before": {"actor_hope": actor.hope, "helper_hope": {}},
            "delta": {"actor_hope": 0, "helper_hope": {}},
            "after": {"actor_hope": actor.hope, "helper_hope": {}},
        })
        before = {"actor_hope": cost_event["after"]["actor_hope"],
                  "actor_stress": actor.stress, "gm_fear": self.gm.fear,
                  "helper_hope": deepcopy(cost_event["after"]["helper_hope"])}
        deltas = {"hope": 0, "fear": 0, "stress": 0, "helpers": {}}
        if draft.flow != "reaction":
            if result["result"] in {"critical_success", "success_with_hope", "failure_with_hope"}:
                actor.hope, deltas["hope"] = _bounded_delta(actor.hope, 1, MAX_HOPE)
            elif result["result"] in {"success_with_fear", "failure_with_fear"}:
                self.gm.fear, deltas["fear"] = _bounded_delta(self.gm.fear, 1, MAX_FEAR)
            if result["critical"]:
                was_full = actor.stress == actor.stress_max
                actor.stress = max(0, actor.stress - 1)
                deltas["stress"] = actor.stress - before["actor_stress"]
                if was_full and actor.stress < actor.stress_max:
                    actor.vulnerable = False
        after = {"actor_hope": actor.hope, "actor_stress": actor.stress,
                 "gm_fear": self.gm.fear,
                 "helper_hope": {key: self.characters[key].hope for key in draft.help_character_ids},
                 "actor_vulnerable": actor.vulnerable}
        event = {
            "event_id": f"roll-commit:{roll_id}",
            "roll_id": roll_id,
            "event_type": "roll_resolved",
            "before": before,
            "delta": deltas,
            "after": after,
            "status": "committed",
        }
        result["resource_delta"] = {
            "hope": deltas["hope"] + int(cost_event["delta"]["actor_hope"]),
            "fear": deltas["fear"],
            "stress": deltas["stress"],
            "helpers": deepcopy(cost_event["delta"]["helper_hope"]),
        }
        result["resource_after"] = after
        result["status"] = "committed"
        draft.status = "committed"
        self.events[roll_id] = deepcopy(event)
        return deepcopy(event)


    def prepare_damage(
        self, attack_roll_id: str, *, dice_groups: list[dict],
        flat_modifier: int = 0, damage_type: str = "physical",
        target_id: str | None = None, damage_id: str | None = None,
    ) -> dict:
        """Prepare a damage roll linked to a successful PC Attack/Spellcast roll."""
        attack = self.results.get(attack_roll_id)
        if attack is None:
            raise KeyError("Unknown attack roll")
        if attack["flow"] not in {"attack", "spellcast"}:
            raise ValueError("Damage must be linked to an Attack or damaging Spellcast")
        if not attack["success"]:
            raise ValueError("Damage cannot be rolled after a failed attack")
        if attack["flow"] == "spellcast" and not self.drafts[attack_roll_id].damage_roll_required:
            raise ValueError("This Spellcast does not require a damage roll")
        if damage_type not in {"physical", "magic", "mixed"}:
            raise ValueError("Unsupported damage type")
        if not isinstance(flat_modifier, int):
            raise ValueError("Flat damage modifier must be an integer")
        if not dice_groups:
            raise ValueError("At least one damage dice group is required")
        normalized = []
        for group in dice_groups:
            count, sides = group.get("count"), group.get("sides")
            if not isinstance(count, int) or count < 0:
                raise ValueError("Damage dice count must be a non-negative integer")
            if not isinstance(sides, int) or sides < 2:
                raise ValueError("Damage die sides must be an integer of at least 2")
            normalized.append({
                "count": count, "sides": sides,
                "source": group.get("source", "damage"),
            })
        damage_id = damage_id or str(uuid.uuid4())
        if damage_id in self.damage_drafts or damage_id in self.damage_results:
            raise ValueError("damage_id already exists")
        draft = {
            "damage_id": damage_id,
            "attack_roll_id": attack_roll_id,
            "target_id": target_id or attack.get("target_id"),
            "dice_groups": normalized,
            "flat_modifier": flat_modifier,
            "damage_type": damage_type,
            "critical": bool(attack["critical"]),
            "status": "draft",
        }
        self.damage_drafts[damage_id] = draft
        return {
            "card_type": "damage_draft",
            **deepcopy(draft),
            "requires_confirmation": True,
        }

    def roll_damage(self, damage_id: str, *, dice: dict | None = None) -> dict:
        """Roll each damage group once; critical adds max value of all damage dice."""
        if damage_id in self.damage_results:
            return deepcopy(self.damage_results[damage_id])
        draft = self.damage_drafts.get(damage_id)
        if draft is None:
            raise KeyError("Unknown damage draft")
        if draft["status"] != "draft":
            raise ValueError("Damage draft is not awaiting confirmation")
        dice = deepcopy(dice or {})
        group_results = []
        all_values = []
        critical_bonus = 0
        for index, group in enumerate(draft["dice_groups"]):
            key = str(index)
            values = dice.get(key)
            if values is None:
                values = [_die(group["sides"]) for _ in range(group["count"])]
            if len(values) != group["count"]:
                raise ValueError(f"Damage group {index} requires {group['count']} dice")
            if any(not isinstance(value, int) or not 1 <= value <= group["sides"] for value in values):
                raise ValueError(f"Damage group {index} contains an invalid die result")
            subtotal = sum(values)
            maximum = group["count"] * group["sides"]
            all_values.extend(values)
            critical_bonus += maximum
            group_results.append({
                **deepcopy(group),
                "dice": list(values),
                "subtotal": subtotal,
                "maximum": maximum,
            })
        rolled_total = sum(all_values)
        applied_critical_bonus = critical_bonus if draft["critical"] else 0
        total = rolled_total + draft["flat_modifier"] + applied_critical_bonus
        result = {
            "card_type": "damage_result",
            "damage_id": damage_id,
            "attack_roll_id": draft["attack_roll_id"],
            "target_id": draft["target_id"],
            "damage_type": draft["damage_type"],
            "groups": group_results,
            "dice_total": rolled_total,
            "flat_modifier": draft["flat_modifier"],
            "critical": draft["critical"],
            "critical_bonus": applied_critical_bonus,
            "total": total,
            "formula": f"{rolled_total} + {draft['flat_modifier']} + {applied_critical_bonus}",
            "status": "resolved",
            "application_status": "pending",
        }
        draft["status"] = "rolled"
        self.damage_results[damage_id] = result
        return deepcopy(result)

    def render_damage_payload(self, damage_id: str) -> dict:
        if damage_id in self.damage_results:
            return {"component": "DaggerheartDamageCard",
                    "data": deepcopy(self.damage_results[damage_id])}
        if damage_id in self.damage_drafts:
            return {"component": "DaggerheartDamageCard",
                    "data": deepcopy(self.damage_drafts[damage_id])}
        raise KeyError("Unknown damage roll")

    def render_payload(self, roll_id: str) -> dict:
        """Return one UI-ready envelope for the current draft or resolved result."""
        if roll_id in self.results:
            return {"component": "DaggerheartRollCard",
                    "data": deepcopy(self.results[roll_id])}
        if roll_id in self.drafts:
            return {"component": "DaggerheartRollCard",
                    "data": self._draft_card(self.drafts[roll_id])}
        raise KeyError("Unknown roll")
