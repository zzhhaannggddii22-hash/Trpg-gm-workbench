"""Daggerheart roll runtime adapter.

A small, deterministic-core adapter for Action and Reaction rolls.
The host supplies character/scene data and may inject dice for tests.
This module is not a complete GM runtime or character-sheet database.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from copy import deepcopy
from math import ceil
import json
import secrets
import uuid


FLOW_IDS = {
    "action": "DH-ROLL-ACTION",
    "attack": "DH-ROLL-ATTACK",
    "spellcast": "DH-ROLL-SPELLCAST",
    "reaction": "DH-ROLL-REACTION",
}
ROLL_SHORTCUTS = {
    "/行动": "action",
    "/攻击": "attack",
    "/施法": "spellcast",
    "/反应": "reaction",
}


def resolve_roll_shortcut(command: str) -> str | None:
    """Resolve the first slash-command token to a shared roll flow."""
    if not isinstance(command, str) or not command.strip():
        return None
    token = command.strip().split(maxsplit=1)[0]
    return ROLL_SHORTCUTS.get(token)
MAX_HOPE = 6
MAX_FEAR = 12
PLAYER_RESULT_LABELS = {
    "critical_success": "暴击成功",
    "success_with_hope": "希望成功",
    "success_with_fear": "恐惧成功",
    "failure_with_hope": "希望失败",
    "failure_with_fear": "恐惧失败",
    "reaction_success": "反应成功",
    "reaction_failure": "反应失败",
    "reaction_critical": "反应暴击",
}
PLAYER_PENDING_LABELS = {
    "confirm_roll": "等待确认投掷",
    "damage_roll": "等待伤害掷骰",
    "spell_effect_resolution": "等待施法效果结算",
    "apply_reaction_outcome": "等待反应效果结算",
    "gm_consequence": "等待场景后果处理",
    "gm_move": "等待场景推进",
    "narrative_resolution": "等待叙事结果确认",
    "apply_damage": "等待伤害应用",
    "damage_applied": "伤害已应用",
    "confirm_damage_roll": "等待确认伤害掷骰",
    "incoming_damage_roll": "等待承受伤害",
    "attack_missed": "攻击未命中",
}


def _player_pending_notice(value: str) -> str:
    return PLAYER_PENDING_LABELS.get(value, "等待后续结算")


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
    hope_max: int = MAX_HOPE
    death_status: str = "alive"
    scars: list[dict] = field(default_factory=list)

    def validate(self) -> None:
        if not self.character_id:
            raise ValueError("character_id is required")
        if not isinstance(self.hope_max, int) or isinstance(self.hope_max, bool) or not 0 <= self.hope_max <= MAX_HOPE:
            raise ValueError("Hope maximum must be between 0 and 6")
        if not isinstance(self.hope, int) or isinstance(self.hope, bool) or not 0 <= self.hope <= self.hope_max:
            raise ValueError("Hope is outside its available Hope Slots")
        if not isinstance(self.stress, int) or isinstance(self.stress, bool) or not 0 <= self.stress <= self.stress_max:
            raise ValueError("Stress is outside its valid range")
        if self.vulnerable != (self.stress == self.stress_max):
            raise ValueError("Vulnerable must reflect a fully marked Stress track")
        if self.death_status not in {"alive", "awaiting_death_move", "blaze_of_glory_pending", "unconscious", "dead"}:
            raise ValueError("Unsupported character death status")
        if not isinstance(self.scars, list):
            raise ValueError("Scars must be a list")


@dataclass
class DamageTargetState:
    target_id: str
    kind: str
    hp_marked: int
    hp_max: int
    major_threshold: int
    severe_threshold: int
    armor_slots: int = 0
    armor_slots_marked: int = 0
    armor_slots_per_hit_limit: int = 1
    armor_reduction_per_slot: int = 1
    resistances: list[str] = field(default_factory=list)
    immunities: list[str] = field(default_factory=list)

    def validate(self) -> None:
        if not self.target_id or self.kind not in {"pc", "adversary"}:
            raise ValueError("Damage target requires an id and kind pc/adversary")
        if self.hp_max < 1 or not 0 <= self.hp_marked <= self.hp_max:
            raise ValueError("Invalid HP state")
        if self.major_threshold < 0 or self.severe_threshold < self.major_threshold:
            raise ValueError("Invalid damage thresholds")
        if self.kind == "adversary" and (self.armor_slots or self.armor_slots_marked):
            raise ValueError("Adversaries do not use PC Armor Slots in this adapter")
        if not 0 <= self.armor_slots_marked <= self.armor_slots:
            raise ValueError("Invalid Armor Slot state")
        if self.armor_slots_per_hit_limit < 1 or self.armor_reduction_per_slot < 1:
            raise ValueError("Armor Slot limits and reduction must be positive")
        valid_types = {"physical", "magic"}
        if not set(self.resistances).issubset(valid_types) or not set(self.immunities).issubset(valid_types):
            raise ValueError("Resistance and immunity types must be physical or magic")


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
    weapon_profile: dict | None = None
    difficulty_visible: bool = True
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
        # Work on isolated copies; the host's Resource Ledger / Runtime State
        # remains authoritative until it applies the returned event payloads.
        self.characters = deepcopy(characters)
        self.gm = deepcopy(gm)
        self.drafts: dict[str, RollDraft] = {}
        self.results: dict[str, dict] = {}
        self.events: dict[str, dict] = {}
        self.cost_events: dict[str, dict] = {}
        self.damage_drafts: dict[str, dict] = {}
        self.damage_results: dict[str, dict] = {}
        self.damage_targets: dict[str, DamageTargetState] = {}
        self.damage_applications: dict[str, dict] = {}
        self.adversary_attack_drafts: dict[str, dict] = {}
        self.adversary_attack_results: dict[str, dict] = {}
        self.adversary_attack_cost_events: dict[str, dict] = {}
        self.rest_state: dict = {
            "consecutive_short_rests": 0,
            "last_rest_type": None,
            "last_rest_interrupted": None,
            "counter_resolution_pending": False,
        }
        self.countdowns: dict[str, dict] = {}
        self.countdown_events_by_roll: dict[str, list[dict]] = {}
        for character in self.characters.values():
            character.validate()
        self.gm.validate()

    def prepare(
        self, *, flow: str = "action", actor_id: str, description: str,
        difficulty: int, trait_name: str, trait_value: int,
        damage_roll_required: bool = False, target_id: str | None = None,
        weapon_profile: dict | None = None,
        difficulty_visible: bool = True,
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
        if self.characters[actor_id].death_status != "alive":
            raise ValueError("A character who is defeated, unconscious, or dead cannot take an ordinary action")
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
            weapon_profile=deepcopy(weapon_profile) if weapon_profile else None,
            difficulty_visible=difficulty_visible,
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
        net = len(draft.advantage_sources) + len(draft.help_character_ids) - len(draft.disadvantage_sources)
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
        net_advantage = (
            len(draft.advantage_sources) + len(draft.help_character_ids)
            - len(draft.disadvantage_sources)
        )
        situational_die = dice.get("advantage")
        if net_advantage == 0:
            situational_die = None
        elif net_advantage < 0:
            if situational_die is None:
                situational_die = _die(6)
        elif draft.advantage_sources and situational_die is None:
            situational_die = _die(6)
        elif not draft.advantage_sources:
            situational_die = None
        if situational_die is not None and (
            not isinstance(situational_die, int) or not 1 <= situational_die <= 6
        ):
            raise ValueError("Situational d6 must be between 1 and 6")
        # Help contributes Advantage sources and participates in one-for-one
        # Advantage / Disadvantage cancellation. If net Advantage remains,
        # only the highest applicable advantage die is added.
        advantage_candidates = list(help_dice) if net_advantage > 0 else []
        if net_advantage > 0 and draft.advantage_sources and situational_die is not None:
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
        before = {"actor_hope": actor.hope,
                  "actor_stress": actor.stress, "gm_fear": self.gm.fear,
                  "helper_hope": {key: self.characters[key].hope for key in draft.help_character_ids}}
        deltas = {"hope": 0, "fear": 0, "stress": 0, "helpers": {}}
        if draft.flow != "reaction":
            if result["result"] in {"critical_success", "success_with_hope", "failure_with_hope"}:
                actor.hope, deltas["hope"] = _bounded_delta(actor.hope, 1, actor.hope_max)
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
            "hope": deltas["hope"] - len(draft.experiences),
            "fear": deltas["fear"],
            "stress": deltas["stress"],
            "helpers": {helper: -1 for helper in draft.help_character_ids},
        }
        result["resource_after"] = after
        result["status"] = "committed"
        draft.status = "committed"
        self.events[roll_id] = deepcopy(event)
        self.advance_action_countdowns(roll_id)
        return deepcopy(event)


    def to_snapshot(self) -> dict:
        """Serialize a bounded recent history while retaining unresolved drafts."""
        def bounded(mapping: dict, limit: int = 12, keep=None) -> dict:
            retained = {
                k: deepcopy(v) for k, v in mapping.items()
                if keep is not None and keep(v)
            }
            recent = {k: deepcopy(v) for k, v in list(mapping.items())[-limit:]}
            return {**retained, **recent}

        drafts = bounded({k: asdict(v) for k, v in self.drafts.items()},
                         keep=lambda v: v.get("status") == "draft")
        damage_drafts = bounded(self.damage_drafts, keep=lambda v: v.get("status") == "draft")
        damage_results = bounded(self.damage_results,
                                  keep=lambda v: v.get("application_status") == "pending")
        adversary_drafts = bounded(self.adversary_attack_drafts,
                                   keep=lambda v: v.get("status") == "draft")
        applications = bounded(self.damage_applications, limit=24)
        results = bounded(self.results)
        # The host Runtime State is the sole live resource authority.
        # Historical roll snapshots retain deltas and event refs, not balances.
        for result in results.values():
            result["resource_after"] = {}
        for result in damage_results.values():
            for app in [result.get("application"), *result.get("applications", {}).values()]:
                if app:
                    app.pop("before", None)
                    app.pop("after", None)
        return {
            "schema": "daggerheart-roll-runtime", "schema_version": 1,
            "rest_state": deepcopy(self.rest_state),
            "countdowns": bounded(self.countdowns, limit=64),
            "countdown_events_by_roll": bounded(self.countdown_events_by_roll, limit=12),
            "drafts": drafts, "results": results,
            "committed_event_refs": {k: {"event_id": v.get("event_id"), "event_type": v.get("event_type")}
                                     for k, v in bounded(self.events).items()},
            "cost_event_refs": {k: {"event_id": v.get("event_id"), "event_type": v.get("event_type")}
                                for k, v in bounded(self.cost_events).items()},
            "damage_drafts": damage_drafts, "damage_results": damage_results,
            "adversary_attack_drafts": adversary_drafts,
            "adversary_attack_results": bounded(self.adversary_attack_results),
            "adversary_attack_cost_refs": {
                k: {"event_id": v.get("event_id"), "event_type": v.get("event_type")}
                for k, v in bounded(self.adversary_attack_cost_events).items()
            },
            "damage_application_refs": {
                k: {
                    "event_id": v.get("event_id"), "event_type": v.get("event_type"),
                    "damage_id": v.get("damage_id"), "target_id": v.get("target_id"),
                    "hp_delta": v.get("hp_delta", 0),
                    "armor_slots_marked_now": v.get("armor_slots_marked_now", 0),
                    "status": v.get("status"),
                    "death_move_required": v.get("death_move_required", False),
                    "adversary_defeated": v.get("adversary_defeated", False),
                } for k, v in applications.items()
            },
        }

    def to_snapshot_json(self) -> str:
        return json.dumps(self.to_snapshot(), ensure_ascii=False, sort_keys=True)

    @classmethod
    def from_snapshot(
        cls, snapshot: dict, *, characters: dict[str, CharacterState], gm: GMState,
        damage_targets: dict[str, DamageTargetState],
    ) -> "DaggerheartRollRuntime":
        if snapshot.get("schema") != "daggerheart-roll-runtime" or snapshot.get("schema_version") != 1:
            raise ValueError("Unsupported Daggerheart runtime snapshot")
        runtime = cls(characters, gm)
        runtime.drafts = {
            key: RollDraft(**value)
            for key, value in snapshot.get("drafts", {}).items()
        }
        runtime.results = deepcopy(snapshot.get("results", {}))
        runtime.rest_state = deepcopy(snapshot.get("rest_state", {
            "consecutive_short_rests": 0,
            "last_rest_type": None,
            "last_rest_interrupted": None,
            "counter_resolution_pending": False,
        }))
        if not isinstance(runtime.rest_state, dict):
            raise ValueError("Runtime rest_state must be an object")
        runtime.rest_state.setdefault("counter_resolution_pending", False)
        runtime.countdowns = deepcopy(snapshot.get("countdowns", {}))
        runtime.countdown_events_by_roll = deepcopy(snapshot.get("countdown_events_by_roll", {}))
        if not isinstance(runtime.countdowns, dict) or len(runtime.countdowns) > 64:
            raise ValueError("Snapshot Countdowns must be an object with at most 64 entries")
        for countdown_id, countdown in runtime.countdowns.items():
            if not isinstance(countdown, dict) or countdown.get("countdown_id") != countdown_id:
                raise ValueError("Snapshot Countdown entry is malformed")
            if countdown.get("countdown_type") not in {"standard", "progress", "consequence", "long_term", "feature"}:
                raise ValueError("Snapshot contains an unsupported Countdown type")
            start = countdown.get("start")
            current = countdown.get("current")
            if not isinstance(start, int) or isinstance(start, bool) or not 1 <= start <= 1000:
                raise ValueError("Snapshot Countdown start is invalid")
            if not isinstance(current, int) or isinstance(current, bool) or not 0 <= current <= start:
                raise ValueError("Snapshot Countdown current value is invalid")
            if countdown.get("status") not in {"active", "triggered", "ended"}:
                raise ValueError("Snapshot Countdown status is invalid")
            applied = countdown.get("applied_event_ids", [])
            if not isinstance(applied, list) or len(applied) > 256 or any(not isinstance(item, str) for item in applied):
                raise ValueError("Snapshot Countdown idempotency history is invalid")
        if not isinstance(runtime.countdown_events_by_roll, dict) or len(runtime.countdown_events_by_roll) > 12:
            raise ValueError("Snapshot Countdown event history is invalid")
        consecutive = runtime.rest_state.get("consecutive_short_rests", 0)
        if not isinstance(consecutive, int) or isinstance(consecutive, bool) or not 0 <= consecutive <= 3:
            raise ValueError("Snapshot consecutive Short Rest counter is invalid")
        if not isinstance(runtime.rest_state.get("counter_resolution_pending"), bool):
            raise ValueError("Snapshot rest counter pending flag must be boolean")
        if runtime.rest_state.get("last_rest_type") not in {None, "short", "long"}:
            raise ValueError("Snapshot last rest type is invalid")
        if runtime.rest_state.get("last_rest_interrupted") not in {None, True, False}:
            raise ValueError("Snapshot last rest interruption flag is invalid")
        runtime.events = {
            key: {"event_id": value.get("event_id"), "event_type": value.get("event_type"),
                  "roll_id": key, "status": "committed"}
            for key, value in snapshot.get("committed_event_refs", {}).items()
        }
        runtime.cost_events = {
            key: {"event_id": value.get("event_id"), "event_type": value.get("event_type"),
                  "roll_id": key, "status": "committed"}
            for key, value in snapshot.get("cost_event_refs", {}).items()
        }
        runtime.damage_drafts = deepcopy(snapshot.get("damage_drafts", {}))
        runtime.damage_results = deepcopy(snapshot.get("damage_results", {}))
        runtime.adversary_attack_drafts = deepcopy(snapshot.get("adversary_attack_drafts", {}))
        runtime.adversary_attack_results = deepcopy(snapshot.get("adversary_attack_results", {}))
        runtime.adversary_attack_cost_events = {
            key: {"event_id": value.get("event_id"), "event_type": value.get("event_type"),
                  "attack_id": key, "status": "committed"}
            for key, value in snapshot.get("adversary_attack_cost_refs", {}).items()
        }
        runtime.damage_targets = deepcopy(damage_targets)
        for target in runtime.damage_targets.values():
            target.validate()
        runtime.damage_applications = deepcopy(snapshot.get("damage_application_refs", {}))
        for application_key, event in list(runtime.damage_applications.items()):
            damage_id = event.get("damage_id") or application_key.split(":", 1)[0]
            target_id = event.get("target_id")
            if target_id and application_key == damage_id:
                application_key = f"{damage_id}:{target_id}"
                runtime.damage_applications.pop(damage_id, None)
                runtime.damage_applications[application_key] = event
            result = runtime.damage_results.get(damage_id)
            if result is not None:
                result.setdefault("applications", {})[target_id] = deepcopy(event)
                result["application_status"] = "applied"
                result["application"] = deepcopy(event)
        return runtime

    @classmethod
    def from_snapshot_json(
        cls, snapshot_json: str, *, characters: dict[str, CharacterState], gm: GMState,
        damage_targets: dict[str, DamageTargetState],
    ) -> "DaggerheartRollRuntime":
        try:
            snapshot = json.loads(snapshot_json)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("Invalid runtime snapshot JSON") from exc
        if not isinstance(snapshot, dict):
            raise ValueError("Runtime snapshot must be a JSON object")
        return cls.from_snapshot(
            snapshot, characters=characters, gm=gm, damage_targets=damage_targets
        )

    def prepare_adversary_attack(
        self, *, attacker_id: str, target_id: str, attack_modifier: int,
        target_evasion: int, damage_groups: list[dict],
        flat_modifier: int = 0, damage_type: str = "physical",
        description: str = "Adversary attack", attack_id: str | None = None,
        advantage_sources: list[str] | None = None,
        disadvantage_sources: list[str] | None = None,
        experience: dict | None = None,
    ) -> dict:
        """Prepare an adversary d20 attack; not a PC Duality Dice roll."""
        if not attacker_id or not target_id:
            raise ValueError("Attacker and target IDs are required")
        if not isinstance(attack_modifier, int) or not isinstance(target_evasion, int):
            raise ValueError("Attack modifier and target Evasion must be integers")
        if target_evasion < 0 or not isinstance(flat_modifier, int):
            raise ValueError("Target Evasion must be non-negative and flat damage modifier an integer")
        target = self.damage_targets.get(target_id)
        if target is None or target.kind != "pc":
            raise ValueError("Adversary attacks must target a registered PC damage target")
        character = self.characters.get(target_id)
        if character is None or character.death_status != "alive":
            raise ValueError("A defeated or unconscious PC cannot be targeted by an adversary attack")
        if damage_type not in {"physical", "magic", "mixed"}:
            raise ValueError("Unsupported damage type")
        if not damage_groups:
            raise ValueError("At least one damage dice group is required")
        normalized = []
        for group in damage_groups:
            count, sides = group.get("count"), group.get("sides")
            if not isinstance(count, int) or count < 0 or not isinstance(sides, int) or sides < 2:
                raise ValueError("Invalid adversary damage dice group")
            normalized.append({"count": count, "sides": sides, "source": group.get("source", "adversary")})
        experience_data = deepcopy(experience) if experience else None
        if experience_data:
            if not experience_data.get("name") or not isinstance(experience_data.get("value"), int):
                raise ValueError("Adversary Experience requires a name and integer modifier")
            if self.gm.fear < 1:
                raise ValueError("Spending 1 Fear is required to add an adversary Experience")
        attack_id = attack_id or str(uuid.uuid4())
        if attack_id in self.adversary_attack_drafts or attack_id in self.adversary_attack_results:
            raise ValueError("attack_id already exists")
        draft = {
            "attack_id": attack_id,
            "attacker_id": attacker_id,
            "target_id": target_id,
            "attack_modifier": attack_modifier,
            "target_evasion": target_evasion,
            "description": description,
            "damage_groups": normalized,
            "flat_modifier": flat_modifier,
            "damage_type": damage_type,
            "advantage_sources": list(advantage_sources or []),
            "disadvantage_sources": list(disadvantage_sources or []),
            "experience": experience_data,
            "status": "draft",
        }
        self.adversary_attack_drafts[attack_id] = draft
        return {"card_type": "adversary_attack_draft", **deepcopy(draft), "requires_confirmation": True}

    def roll_adversary_attack(
        self, attack_id: str, *, d20: int | None = None, extra_d20: int | None = None
    ) -> dict:
        if attack_id in self.adversary_attack_results:
            return deepcopy(self.adversary_attack_results[attack_id])
        draft = self.adversary_attack_drafts.get(attack_id)
        if draft is None:
            raise KeyError("Unknown adversary attack")
        if draft["status"] != "draft":
            raise ValueError("Adversary attack is not awaiting confirmation")
        net = len(draft["advantage_sources"]) - len(draft["disadvantage_sources"])
        if draft["experience"] and self.gm.fear < 1:
            raise ValueError("Not enough Fear to add an adversary Experience")
        first_die = _die(20) if d20 is None else d20
        if not isinstance(first_die, int) or not 1 <= first_die <= 20:
            raise ValueError("Adversary attack die must be d20")
        second_die = None
        if net != 0:
            second_die = _die(20) if extra_d20 is None else extra_d20
            if not isinstance(second_die, int) or not 1 <= second_die <= 20:
                raise ValueError("Second adversary attack die must be d20")
            selected_die = max(first_die, second_die) if net > 0 else min(first_die, second_die)
        else:
            if extra_d20 is not None:
                raise ValueError("A second d20 is not used when Advantage and Disadvantage cancel")
            selected_die = first_die

        experience = draft["experience"]
        if experience and self.gm.fear < 1:
            raise ValueError("Not enough Fear to add an adversary Experience")
        fear_before = self.gm.fear
        fear_cost = 1 if experience else 0
        if fear_cost:
            self.gm.fear -= fear_cost
            self.adversary_attack_cost_events[attack_id] = {
                "event_id": f"adversary-attack-cost:{attack_id}",
                "attack_id": attack_id,
                "event_type": "adversary_experience_cost",
                "before": {"gm_fear": fear_before},
                "delta": {"gm_fear": -1},
                "after": {"gm_fear": self.gm.fear},
                "status": "committed",
            }
        experience_modifier = int(experience["value"]) if experience else 0
        total = selected_die + draft["attack_modifier"] + experience_modifier
        critical = selected_die == 20
        success = critical or total >= draft["target_evasion"]
        result = {
            "card_type": "adversary_attack_result",
            "attack_id": attack_id,
            "attacker_id": draft["attacker_id"],
            "target_id": draft["target_id"],
            "description": draft["description"],
            "d20": [first_die] + ([second_die] if second_die is not None else []),
            "selected_d20": selected_die,
            "advantage_state": "advantage" if net > 0 else "disadvantage" if net < 0 else "none",
            "attack_modifier": draft["attack_modifier"],
            "experience": deepcopy(experience),
            "experience_modifier": experience_modifier,
            "fear_cost": fear_cost,
            "total": total,
            "target_evasion": draft["target_evasion"],
            "success": success,
            "critical": critical,
            "damage_groups": deepcopy(draft["damage_groups"]),
            "flat_modifier": draft["flat_modifier"],
            "damage_type": draft["damage_type"],
            "resource_delta": {"gm_fear": -fear_cost},
            "next_step": "incoming_damage_roll" if success else "attack_missed",
            "status": "resolved",
        }
        draft["status"] = "rolled"
        self.adversary_attack_results[attack_id] = result
        return deepcopy(result)

    def host_adversary_attack_event_payload(self, attack_id: str, *, gm_fear_field: str) -> dict | None:
        event = self.adversary_attack_cost_events.get(attack_id)
        if event is None:
            return None
        if not gm_fear_field:
            raise ValueError("GM Fear Resource Ledger field is required")
        return {
            "event_id": event.get("event_id", f"adversary-attack-cost:{attack_id}"),
            "event_type": event.get("event_type", "adversary_experience_cost"),
            "resource_deltas": {gm_fear_field: -1},
            "player_reply_payload": deepcopy(self.player_adversary_attack_payload(attack_id)),
        }

    def prepare_adversary_damage(self, attack_id: str, *, damage_id: str | None = None) -> dict:
        attack = self.adversary_attack_results.get(attack_id)
        if attack is None:
            raise KeyError("Unknown adversary attack")
        if not attack["success"]:
            raise ValueError("Damage cannot be rolled after a missed adversary attack")
        damage_id = damage_id or str(uuid.uuid4())
        if damage_id in self.damage_drafts or damage_id in self.damage_results:
            raise ValueError("damage_id already exists")
        draft = {
            "damage_id": damage_id,
            "attack_roll_id": None,
            "adversary_attack_id": attack_id,
            "target_id": attack["target_id"],
            "dice_groups": deepcopy(attack["damage_groups"]),
            "flat_modifier": attack["flat_modifier"],
            "damage_type": attack["damage_type"],
            "critical": attack["critical"],
            "status": "draft",
        }
        self.damage_drafts[damage_id] = draft
        return {"card_type": "damage_draft", **deepcopy(draft), "requires_confirmation": True}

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
            "attack_roll_id": draft.get("attack_roll_id"),
            "adversary_attack_id": draft.get("adversary_attack_id"),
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

    def register_damage_target(self, target: DamageTargetState) -> None:
        target.validate()
        if target.target_id in self.damage_targets:
            raise ValueError("Damage target already registered")
        self.damage_targets[target.target_id] = deepcopy(target)

    def add_countdown(
        self, *, countdown_id: str, name: str, countdown_type: str,
        effect: str, start: int | None = None,
        start_die_sides: int | None = None, advance_trigger: str | None = None,
    ) -> dict:
        allowed = {"standard", "progress", "consequence", "long_term", "feature"}
        if countdown_type not in allowed:
            raise ValueError("Countdown type must be standard, progress, consequence, long_term, or feature")
        if not isinstance(countdown_id, str) or not countdown_id.strip():
            raise ValueError("countdown_id is required")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Countdown name is required")
        if not isinstance(effect, str) or not effect.strip():
            raise ValueError("Countdown effect at zero is required")
        if (start is None) == (start_die_sides is None):
            raise ValueError("Provide exactly one of start or start_die_sides")
        if start_die_sides is not None and (
            not isinstance(start_die_sides, int) or isinstance(start_die_sides, bool)
            or start_die_sides not in {4, 6, 8, 10, 12}
        ):
            raise ValueError("Random Countdown start die must be d4, d6, d8, d10, or d12")
        if countdown_type == "feature" and (
            not isinstance(advance_trigger, str) or not advance_trigger.strip()
        ):
            raise ValueError("Feature-defined Countdown requires its explicit advance trigger")
        if countdown_type != "feature" and advance_trigger is not None:
            raise ValueError("Only Feature-defined Countdowns accept a custom advance trigger")
        default_triggers = {
            "standard": "Every PC Action Roll",
            "progress": "Dynamic progress based on PC Action Roll outcome",
            "consequence": "Dynamic consequence based on PC Action Roll outcome",
            "long_term": "GM-selected advancement after a completed Long Rest",
        }
        effective_trigger = advance_trigger.strip() if isinstance(advance_trigger, str) else default_triggers.get(countdown_type)
        if countdown_id in self.countdowns:
            existing = self.countdowns[countdown_id]
            expected = (
                name.strip(), countdown_type, start, start_die_sides,
                effect.strip(), effective_trigger,
            )
            actual = (
                existing["name"], existing["countdown_type"],
                existing.get("requested_start"), existing.get("start_die_sides"),
                existing["effect"], existing.get("advance_trigger"),
            )
            if actual != expected:
                raise ValueError("Countdown ID already exists with different definition")
            return {
                "event_id": existing["created_event_id"],
                "event_type": "countdown_registered",
                "countdown_id": countdown_id,
                "duplicate": True,
                "countdown": deepcopy(existing),
                "status": "committed",
            }
        if len(self.countdowns) >= 64:
            raise ValueError("Runtime supports at most 64 active and archived Countdowns")
        rolled_start = None
        if start_die_sides is not None:
            rolled_start = secrets.randbelow(start_die_sides) + 1
            start = rolled_start
        if not isinstance(start, int) or isinstance(start, bool) or not 1 <= start <= 1000:
            raise ValueError("Countdown start must be between 1 and 1000")
        advance_trigger = effective_trigger
        event_id = f"countdown-create:{countdown_id}:{uuid.uuid4()}"
        countdown = {
            "countdown_id": countdown_id,
            "name": name.strip(),
            "countdown_type": countdown_type,
            "requested_start": None if start_die_sides is not None else start,
            "start_die_sides": start_die_sides,
            "start": start,
            "current": start,
            "effect": effect.strip(),
            "advance_trigger": advance_trigger.strip() if isinstance(advance_trigger, str) else None,
            "status": "active",
            "created_event_id": event_id,
            "last_advanced_by": None,
            "applied_event_ids": [],
        }
        self.countdowns[countdown_id] = countdown
        return {
            "event_id": event_id,
            "event_type": "countdown_registered",
            "countdown_id": countdown_id,
            "rolled_start": rolled_start,
            "start_die_sides": start_die_sides,
            "countdown": deepcopy(countdown),
            "status": "committed",
        }

    def _advance_countdown(
        self, countdown_id: str, amount: int, *, source_event_id: str,
        reason: str, allow_automatic: bool,
    ) -> dict:
        countdown = self.countdowns.get(countdown_id)
        if countdown is None:
            raise KeyError("Unknown Countdown")
        if countdown["status"] != "active":
            raise ValueError("Only an active Countdown can advance")
        if not isinstance(source_event_id, str) or not source_event_id.strip():
            raise ValueError("Countdown advance requires a stable source_event_id")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Countdown advance requires a reason")
        if not isinstance(amount, int) or isinstance(amount, bool) or not 0 <= amount <= 3:
            raise ValueError("Countdown advance must be between 0 and 3")
        if source_event_id in countdown["applied_event_ids"]:
            return {
                "event_id": f"countdown:{countdown_id}:{source_event_id}",
                "event_type": "countdown_advance_duplicate",
                "countdown_id": countdown_id,
                "source_event_id": source_event_id,
                "current": countdown["current"],
                "duplicate": True,
                "status": "committed",
            }
        if allow_automatic:
            if countdown["countdown_type"] not in {"standard", "progress", "consequence"}:
                raise ValueError("This Countdown is not advanced by generic Action Roll rules")
        elif countdown["countdown_type"] not in {"long_term", "feature"}:
            raise ValueError("Only Long-term or Feature-defined Countdowns accept manual advancement")
        before = countdown["current"]
        after = max(0, before - amount)
        countdown["current"] = after
        countdown["last_advanced_by"] = source_event_id
        countdown["applied_event_ids"].append(source_event_id)
        countdown["applied_event_ids"] = countdown["applied_event_ids"][-256:]
        triggered = after == 0
        if triggered:
            countdown["status"] = "triggered"
        return {
            "event_id": f"countdown:{countdown_id}:{source_event_id}",
            "event_type": "countdown_triggered" if triggered else "countdown_advanced" if amount else "countdown_evaluated",
            "countdown_id": countdown_id,
            "name": countdown["name"],
            "countdown_type": countdown["countdown_type"],
            "source_event_id": source_event_id,
            "reason": reason.strip(),
            "before": before,
            "delta": -min(amount, before),
            "amount": amount,
            "after": after,
            "triggered": triggered,
            "trigger_effect": countdown["effect"] if triggered else None,
            "status": "committed",
        }

    def advance_countdown(
        self, countdown_id: str, *, amount: int = 1,
        source_event_id: str, reason: str,
    ) -> dict:
        countdown = self.countdowns.get(countdown_id)
        if countdown is None:
            raise KeyError("Unknown Countdown")
        if countdown["countdown_type"] == "long_term" and amount != 1:
            raise ValueError("A Long-term Countdown advances one segment per GM-selected Long Rest")
        if not isinstance(amount, int) or isinstance(amount, bool) or amount < 1:
            raise ValueError("Manual Countdown advancement must be a positive integer")
        return self._advance_countdown(
            countdown_id, amount, source_event_id=source_event_id,
            reason=reason, allow_automatic=False,
        )

    def close_countdown(self, countdown_id: str, *, reason: str) -> dict:
        countdown = self.countdowns.get(countdown_id)
        if countdown is None:
            raise KeyError("Unknown Countdown")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Closing a Countdown requires a reason")
        if countdown["status"] == "ended":
            return {
                "event_id": countdown.get("closed_event_id"),
                "event_type": "countdown_closed",
                "countdown_id": countdown_id,
                "duplicate": True,
                "status": "committed",
            }
        event_id = f"countdown-close:{countdown_id}:{uuid.uuid4()}"
        countdown["status"] = "ended"
        countdown["closed_event_id"] = event_id
        countdown["close_reason"] = reason.strip()
        return {
            "event_id": event_id,
            "event_type": "countdown_closed",
            "countdown_id": countdown_id,
            "reason": reason.strip(),
            "status": "committed",
        }

    def advance_action_countdowns(self, roll_id: str) -> list[dict]:
        if roll_id in self.countdown_events_by_roll:
            return deepcopy(self.countdown_events_by_roll[roll_id])
        draft = self.drafts.get(roll_id)
        result = self.results.get(roll_id)
        if draft is None or result is None or result.get("status") != "committed":
            raise ValueError("Commit a PC Action Roll before advancing Countdowns")
        events = []
        if draft.flow == "reaction":
            self.countdown_events_by_roll[roll_id] = []
            return []
        outcome = result["result"]
        dynamic_amounts = {
            "failure_with_fear": {"progress": 0, "consequence": 3},
            "failure_with_hope": {"progress": 0, "consequence": 2},
            "success_with_fear": {"progress": 1, "consequence": 1},
            "success_with_hope": {"progress": 2, "consequence": 0},
            "critical_success": {"progress": 3, "consequence": 0},
        }
        if outcome not in dynamic_amounts:
            raise ValueError(f"Unsupported Action Roll result for Countdown advancement: {outcome}")
        source_event_id = f"pc-action-roll:{roll_id}"
        for countdown_id, countdown in self.countdowns.items():
            if countdown["status"] != "active":
                continue
            if countdown["countdown_type"] == "standard":
                amount = 1
            elif countdown["countdown_type"] in {"progress", "consequence"}:
                amount = dynamic_amounts[outcome][countdown["countdown_type"]]
            else:
                continue
            events.append(self._advance_countdown(
                countdown_id, amount, source_event_id=source_event_id,
                reason=f"PC {draft.flow} Action Roll: {outcome}",
                allow_automatic=True,
            ))
        self.countdown_events_by_roll[roll_id] = deepcopy(events)
        self.countdown_events_by_roll = dict(list(self.countdown_events_by_roll.items())[-12:])
        return deepcopy(events)

    def resolve_rest(
        self, *, rest_type: str, moves: list[dict], tiers: dict[str, int],
        pc_count: int, interrupted: bool = False,
        gm_fear_die: int | None = None,
        environment_override: dict | None = None,
    ) -> dict:
        if rest_type not in {"short", "long"}:
            raise ValueError("Rest type must be short or long")
        if not isinstance(interrupted, bool):
            raise ValueError("interrupted must be boolean")
        if not isinstance(moves, list) or not isinstance(tiers, dict):
            raise ValueError("Rest moves and tier mapping are required")
        if not isinstance(pc_count, int) or isinstance(pc_count, bool) or pc_count < 1:
            raise ValueError("pc_count must be a positive integer")
        if pc_count != len(self.characters):
            raise ValueError("pc_count must match the bound player-character state")
        if self.rest_state.get("counter_resolution_pending"):
            raise ValueError("Resolve the interrupted Long Rest counter ruling before starting another rest")
        consecutive = self.rest_state.get("consecutive_short_rests", 0)
        if not isinstance(consecutive, int) or isinstance(consecutive, bool) or not 0 <= consecutive <= 3:
            raise ValueError("Consecutive Short Rest counter is outside its valid range")
        if rest_type == "short" and consecutive >= 3:
            raise ValueError("Three consecutive Short Rests require the next rest to be Long")
        if environment_override is not None and not isinstance(environment_override, dict):
            raise ValueError("environment_override must be an object")
        override = deepcopy(environment_override or {})
        allowed_override = {"source", "extra_downtime_moves", "suppress_gm_fear", "suppress_long_term_countdown"}
        if set(override) - allowed_override:
            raise ValueError("Unsupported environment rest override field")
        if override and (not isinstance(override.get("source"), str) or not override["source"].strip()):
            raise ValueError("Environment rest override requires a source")
        extra_moves = override.get("extra_downtime_moves", 0)
        if not isinstance(extra_moves, int) or isinstance(extra_moves, bool) or not 0 <= extra_moves <= 2:
            raise ValueError("Environment extra downtime moves must be between 0 and 2")
        for flag in ("suppress_gm_fear", "suppress_long_term_countdown"):
            if flag in override and not isinstance(override[flag], bool):
                raise ValueError(f"Environment override {flag} must be boolean")

        normalized_moves = []
        used = {character_id: 0 for character_id in self.characters}
        for raw in moves:
            if not isinstance(raw, dict):
                raise ValueError("Each downtime move must be an object")
            actor_id = raw.get("character_id")
            move_name = raw.get("move")
            if actor_id not in self.characters:
                raise ValueError(f"Unknown downtime move character: {actor_id}")
            if self.characters[actor_id].death_status != "alive":
                raise ValueError(f"Unconscious or dead character cannot take a Downtime Move: {actor_id}")
            valid_moves = {"tend_to_wounds", "clear_stress", "repair_armor", "prepare",
                           "tend_to_all_wounds", "clear_all_stress", "repair_all_armor", "work_on_project"}
            if move_name not in valid_moves:
                raise ValueError(f"Unsupported Downtime Move: {move_name}")
            if (rest_type == "short" or interrupted) and move_name not in {"tend_to_wounds", "clear_stress", "repair_armor", "prepare"}:
                raise ValueError(f"Unsupported Short Rest move: {move_name}")
            if rest_type == "long" and not interrupted and move_name not in {"tend_to_all_wounds", "clear_all_stress", "repair_all_armor", "prepare", "work_on_project"}:
                raise ValueError(f"Unsupported Long Rest move: {move_name}")
            if actor_id not in tiers or not isinstance(tiers[actor_id], int) or isinstance(tiers[actor_id], bool) or not 1 <= tiers[actor_id] <= 4:
                raise ValueError(f"Missing valid Tier for {actor_id}")
            participants = raw.get("participants")
            if move_name == "prepare":
                participants = participants or [actor_id]
                if not isinstance(participants, list) or actor_id not in participants:
                    raise ValueError("Prepare participants must include the acting character")
                if len(participants) != len(set(participants)):
                    raise ValueError("A character may join a Prepare action only once")
                for participant in participants:
                    if participant not in self.characters or participant not in tiers:
                        raise ValueError(f"Unknown Prepare participant: {participant}")
                    if self.characters[participant].death_status != "alive":
                        raise ValueError(f"Unconscious or dead character cannot join Prepare: {participant}")
                    used[participant] += 1
            else:
                participants = [actor_id]
                used[actor_id] += 1
            project_description = raw.get("project_description")
            if move_name == "work_on_project" and (
                not isinstance(project_description, str) or not project_description.strip()
            ):
                raise ValueError("Work on a Project requires a project description for GM review")
            normalized_moves.append({
                "character_id": actor_id, "move": move_name,
                "target_id": raw.get("target_id", actor_id),
                "participants": participants,
                "project_description": project_description,
            })
        limits = {key: 2 + extra_moves for key in used}
        if any(count > limits[key] for key, count in used.items()):
            raise ValueError("Each PC may take at most two Downtime Moves, plus explicit environment-granted moves")

        allowed_short = {"tend_to_wounds", "clear_stress", "repair_armor", "prepare"}
        allowed_long = {"tend_to_all_wounds", "clear_all_stress", "repair_all_armor", "prepare", "work_on_project"}
        effective_short_benefits = rest_type == "short" or (rest_type == "long" and interrupted)
        applied = []
        if not (rest_type == "short" and interrupted):
            for move in normalized_moves:
                actor_id = move["character_id"]
                move_name = move["move"]
                target_id = move["target_id"]
                participants = move["participants"]
                if effective_short_benefits:
                    if move_name not in allowed_short:
                        raise ValueError(f"Interrupted rest requires a Short Rest move: {move_name}")
                    effective_move = move_name
                else:
                    if move_name not in allowed_long:
                        raise ValueError(f"Unsupported Long Rest move: {move_name}")
                    effective_move = move_name

                if effective_move == "prepare":
                    gain = 1 if len(participants) == 1 else 2
                    for participant in participants:
                        actor = self.characters[participant]
                        before = actor.hope
                        actor.hope = min(actor.hope_max, actor.hope + gain)
                        applied.append({
                            "move": "prepare", "character_id": participant,
                            "hope_gained": actor.hope - before, "hope_after": actor.hope,
                        })
                    continue
                if effective_move == "work_on_project":
                    applied.append({
                        "move": "work_on_project", "character_id": actor_id,
                        "project_description": move.get("project_description"),
                        "gm_project_decision_required": True,
                    })
                    continue

                target = self.damage_targets.get(target_id)
                if target is None or target.kind != "pc":
                    raise ValueError(f"Downtime Move target must be a bound PC: {target_id}")
                tier = tiers[actor_id]
                if effective_move in {"tend_to_wounds", "tend_to_all_wounds"}:
                    target_actor = self.characters.get(target_id)
                    if target_actor is None or target_actor.death_status in {"awaiting_death_move", "blaze_of_glory_pending", "dead"}:
                        raise ValueError("A character must resolve its Death Move before receiving healing")
                if effective_move == "tend_to_wounds":
                    die = secrets.randbelow(4) + 1
                    rolled = die + tier
                    before = target.hp_marked
                    actual = min(before, rolled)
                    target.hp_marked -= actual
                    wake = self.wake_unconscious_character(target_id, source="healing") if actual else None
                    applied.append({
                        "move": effective_move, "character_id": actor_id, "target_id": target_id,
                        "die": die, "tier_bonus": tier, "rolled": rolled,
                        "hp_healed": actual, "hp_marked_after": target.hp_marked,
                        "wake_event": wake,
                    })
                elif effective_move == "tend_to_all_wounds":
                    before = target.hp_marked
                    target.hp_marked = 0
                    wake = self.wake_unconscious_character(target_id, source="healing") if before else None
                    applied.append({
                        "move": effective_move, "character_id": actor_id, "target_id": target_id,
                        "hp_healed": before, "hp_marked_after": 0, "wake_event": wake,
                    })
                elif effective_move == "clear_stress":
                    actor = self.characters[actor_id]
                    die = secrets.randbelow(4) + 1
                    rolled = die + tier
                    before = actor.stress
                    actual = min(before, rolled)
                    actor.stress -= actual
                    actor.vulnerable = actor.stress == actor.stress_max
                    applied.append({
                        "move": effective_move, "character_id": actor_id,
                        "die": die, "tier_bonus": tier, "rolled": rolled,
                        "stress_cleared": actual, "stress_after": actor.stress,
                        "vulnerable": actor.vulnerable,
                    })
                elif effective_move == "clear_all_stress":
                    actor = self.characters[actor_id]
                    before = actor.stress
                    actor.stress = 0
                    actor.vulnerable = False
                    applied.append({
                        "move": effective_move, "character_id": actor_id,
                        "stress_cleared": before, "stress_after": 0, "vulnerable": False,
                    })
                elif effective_move == "repair_armor":
                    die = secrets.randbelow(4) + 1
                    rolled = die + tier
                    before = target.armor_slots_marked
                    actual = min(before, rolled)
                    target.armor_slots_marked -= actual
                    applied.append({
                        "move": effective_move, "character_id": actor_id, "target_id": target_id,
                        "die": die, "tier_bonus": tier, "rolled": rolled,
                        "armor_slots_repaired": actual,
                        "armor_slots_marked_after": target.armor_slots_marked,
                    })
                elif effective_move == "repair_all_armor":
                    before = target.armor_slots_marked
                    target.armor_slots_marked = 0
                    applied.append({
                        "move": effective_move, "character_id": actor_id, "target_id": target_id,
                        "armor_slots_repaired": before, "armor_slots_marked_after": 0,
                    })

        if rest_type == "short" and not interrupted:
            next_consecutive = consecutive + 1
        elif rest_type == "long" and not interrupted:
            next_consecutive = 0
        else:
            next_consecutive = consecutive

        fear_event = None
        if not interrupted and not override.get("suppress_gm_fear", False):
            die = secrets.randbelow(4) + 1 if gm_fear_die is None else gm_fear_die
            if not isinstance(die, int) or isinstance(die, bool) or not 1 <= die <= 4:
                raise ValueError("Rest GM Fear die must be a d4")
            requested_gain = die if rest_type == "short" else die + pc_count
            before_fear = self.gm.fear
            self.gm.fear = min(MAX_FEAR, self.gm.fear + requested_gain)
            fear_event = {
                "event_id": f"rest-fear:{uuid.uuid4()}",
                "event_type": "rest_fear_gained",
                "resource_path": "gm.fear",
                "before": before_fear,
                "delta": self.gm.fear - before_fear,
                "after": self.gm.fear,
                "die": die, "pc_count_bonus": 0 if rest_type == "short" else pc_count,
                "requested_gain": requested_gain, "actual_gain": self.gm.fear - before_fear,
                "fear_before": before_fear, "fear_after": self.gm.fear,
                "overflow_lost": max(0, requested_gain - (self.gm.fear - before_fear)),
                "status": "committed",
            }
        wake_events = []
        if rest_type == "long" and not interrupted:
            for character_id, actor in self.characters.items():
                if actor.death_status == "unconscious":
                    actor.death_status = "alive"
                    wake_events.append({
                        "event_id": f"death-wake:{character_id}:{uuid.uuid4()}",
                        "event_type": "death_move_wake",
                        "character_id": character_id,
                        "source": "long_rest",
                        "death_status": "alive",
                        "status": "committed",
                    })

        receives_rest_benefits = not (rest_type == "short" and interrupted)
        if effective_short_benefits and receives_rest_benefits:
            refresh_triggers = ["per_rest", "per_short_rest", "effects_until_next_rest"]
        elif rest_type == "long" and not interrupted:
            refresh_triggers = ["per_rest", "per_long_rest", "effects_until_next_rest", "effects_until_next_long_rest"]
        elif rest_type == "short" and interrupted:
            refresh_triggers = []
        else:
            refresh_triggers = ["per_rest", "per_short_rest", "effects_until_next_rest"]

        counter_pending = rest_type == "long" and interrupted
        self.rest_state = {
            "consecutive_short_rests": next_consecutive,
            "last_rest_type": rest_type,
            "last_rest_interrupted": interrupted,
            "counter_resolution_pending": counter_pending,
        }
        return {
            "event_id": f"rest:{uuid.uuid4()}",
            "event_type": "rest_resolved",
            "rest_type": rest_type,
            "interrupted": interrupted,
            "rest_benefits": "none" if rest_type == "short" and interrupted else "short" if effective_short_benefits else "long",
            "domain_card_adjustment_available": receives_rest_benefits,
            "moves_used": used,
            "moves_applied": applied,
            "consecutive_short_rests": next_consecutive,
            "consecutive_short_rest_resolution_required": counter_pending,
            "fear_event": fear_event,
            "wake_events": wake_events,
            "gm_consequence_required": interrupted,
            "gm_fear_resolution_required": interrupted and not override.get("suppress_gm_fear", False),
            "gm_countdown_resolution_required": (
                interrupted and rest_type == "long"
                and not override.get("suppress_long_term_countdown", False)
            ),
            "long_term_countdown_choice_required": (
                rest_type == "long" and not interrupted
                and not override.get("suppress_long_term_countdown", False)
            ),
            "environment_override": override or None,
            "refresh_triggers": refresh_triggers,
            "domain_card_loadout_vault_swap_allowed": receives_rest_benefits,
            "domain_card_usage_refresh_required": receives_rest_benefits,
            "status": "committed",
        }

    def resolve_interrupted_long_rest_counter(self, decision: str) -> dict:
        if not self.rest_state.get("counter_resolution_pending"):
            raise ValueError("There is no interrupted Long Rest counter ruling pending")
        if decision not in {"count_as_short", "reset_as_long", "preserve"}:
            raise ValueError("Decision must be count_as_short, reset_as_long, or preserve")
        before = self.rest_state["consecutive_short_rests"]
        if decision == "count_as_short":
            after = min(3, before + 1)
        elif decision == "reset_as_long":
            after = 0
        else:
            after = before
        self.rest_state["consecutive_short_rests"] = after
        self.rest_state["counter_resolution_pending"] = False
        return {
            "event_id": f"rest-counter-ruling:{uuid.uuid4()}",
            "event_type": "interrupted_long_rest_counter_ruled",
            "rule_issue": "DH-I-019",
            "decision": decision,
            "before": before,
            "after": after,
            "counter_resolution_pending": False,
            "status": "committed",
        }

    def mark_stress(self, character_id: str, amount: int = 1) -> dict:
        if not isinstance(amount, int) or isinstance(amount, bool) or amount < 1:
            raise ValueError("Stress amount must be a positive integer")
        actor = self.characters.get(character_id)
        target = self.damage_targets.get(character_id)
        if actor is None or target is None or target.kind != "pc":
            raise ValueError("Stress marking requires a PC with an HP track")
        actor.validate()
        target.validate()
        if actor.death_status != "alive":
            raise ValueError("Character cannot mark Stress while not alive")
        before = {"stress": actor.stress, "hp_marked": target.hp_marked}
        stress_marked = min(amount, actor.stress_max - actor.stress)
        overflow = amount - stress_marked
        actor.stress += stress_marked
        actor.vulnerable = actor.stress == actor.stress_max
        hp_marked = min(overflow, target.hp_max - target.hp_marked)
        target.hp_marked += hp_marked
        death_move_required = target.hp_marked == target.hp_max and before["hp_marked"] < target.hp_max
        if death_move_required:
            actor.death_status = "awaiting_death_move"
        return {
            "event_id": f"stress-mark:{uuid.uuid4()}",
            "event_type": "stress_marked",
            "character_id": character_id,
            "stress_marked": stress_marked,
            "hp_marked_instead": hp_marked,
            "stress_after": actor.stress,
            "hp_marked_after": target.hp_marked,
            "vulnerable": actor.vulnerable,
            "death_move_required": death_move_required,
            "before": before,
            "status": "committed",
        }

    def clear_stress(self, character_id: str, amount: int) -> dict:
        if not isinstance(amount, int) or isinstance(amount, bool) or amount < 1:
            raise ValueError("Stress clearance must be a positive integer")
        actor = self.characters.get(character_id)
        if actor is None:
            raise KeyError("Unknown character")
        actor.validate()
        if actor.death_status != "alive":
            raise ValueError("Only an active character can clear Stress directly")
        before = actor.stress
        cleared = min(before, amount)
        actor.stress -= cleared
        actor.vulnerable = actor.stress == actor.stress_max
        return {
            "event_id": f"stress-clear:{uuid.uuid4()}",
            "event_type": "stress_cleared",
            "character_id": character_id,
            "stress_cleared": cleared,
            "stress_before": before,
            "stress_after": actor.stress,
            "vulnerable": actor.vulnerable,
            "status": "committed",
        }

    def resolve_death_move(
        self, character_id: str, choice: str, *, level: int,
        gm_approved: bool = False, hope_die: int | None = None,
        fear_die: int | None = None, hp_recovery: int = 0,
        stress_clearance: int = 0,
    ) -> dict:
        actor = self.characters.get(character_id)
        target = self.damage_targets.get(character_id)
        if actor is None or target is None or target.kind != "pc":
            raise ValueError("Death Move requires a player character")
        actor.validate()
        target.validate()
        if actor.death_status != "awaiting_death_move" or target.hp_marked < target.hp_max:
            raise ValueError("Character is not awaiting a Death Move")
        if not isinstance(level, int) or isinstance(level, bool) or not 1 <= level <= 10:
            raise ValueError("Character level must be between 1 and 10")
        before = {
            "death_status": actor.death_status, "hope": actor.hope,
            "hope_max": actor.hope_max, "stress": actor.stress,
            "hp_marked": target.hp_marked,
        }
        if choice == "blaze_of_glory":
            if gm_approved is not True:
                raise ValueError("Blaze of Glory requires explicit GM approval")
            actor.death_status = "blaze_of_glory_pending"
            outcome = {
                "event_type": "death_move_blaze_of_glory_final_action",
                "automatic_critical_success": True,
                "final_action_required": True,
                "death_status": "blaze_of_glory_pending",
            }
        elif choice == "avoid_death":
            die = secrets.randbelow(12) + 1 if hope_die is None else hope_die
            if not isinstance(die, int) or isinstance(die, bool) or not 1 <= die <= 12:
                raise ValueError("Avoid Death Hope Die must be a d12")
            scarred = die <= level
            if scarred:
                actor.hope_max = max(0, actor.hope_max - 1)
                actor.hope = min(actor.hope, actor.hope_max)
                actor.scars.append({
                    "source": "avoid_death", "hope_die": die,
                    "level": level, "hope_slot_lost": True,
                })
            actor.death_status = "dead" if actor.hope_max == 0 else "unconscious"
            outcome = {
                "event_type": "death_move_avoid_death",
                "hope_die": die, "scarred": scarred,
                "hope_max_after": actor.hope_max,
                "death_status": actor.death_status,
                "scar_narrative_details_required": scarred,
                "wake_condition": (
                    "ally_heals_at_least_1_hp_or_party_completes_long_rest"
                    if actor.death_status == "unconscious" else None
                ),
            }
        elif choice == "risk_it_all":
            hope = secrets.randbelow(12) + 1 if hope_die is None else hope_die
            fear = secrets.randbelow(12) + 1 if fear_die is None else fear_die
            if any(not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= 12 for v in (hope, fear)):
                raise ValueError("Risk It All requires two d12 results")
            if hope == fear:
                hp_before, stress_before = target.hp_marked, actor.stress
                target.hp_marked = 0
                actor.stress = 0
                actor.vulnerable = False
                actor.death_status = "alive"
                outcome = {
                    "event_type": "death_move_risk_it_all_critical",
                    "hope_die": hope, "fear_die": fear,
                    "hp_recovered": hp_before, "stress_cleared": stress_before,
                    "death_status": "alive",
                }
            elif hope > fear:
                if any(not isinstance(v, int) or isinstance(v, bool) or v < 0 for v in (hp_recovery, stress_clearance)):
                    raise ValueError("Recovery allocations must be non-negative integers")
                if hp_recovery + stress_clearance != hope:
                    raise ValueError("HP recovery plus Stress clearance must equal the Hope Die result")
                hp_actual = min(hp_recovery, target.hp_marked)
                stress_actual = min(stress_clearance, actor.stress)
                target.hp_marked -= hp_actual
                actor.stress -= stress_actual
                actor.vulnerable = actor.stress == actor.stress_max
                actor.death_status = "alive"
                outcome = {
                    "event_type": "death_move_risk_it_all_survived",
                    "hope_die": hope, "fear_die": fear,
                    "hp_recovered": hp_actual, "stress_cleared": stress_actual,
                    "unused_recovery": hope - hp_actual - stress_actual,
                    "death_status": "alive",
                }
            else:
                actor.death_status = "dead"
                outcome = {
                    "event_type": "death_move_risk_it_all_death",
                    "hope_die": hope, "fear_die": fear,
                    "death_status": "dead",
                }
        else:
            raise ValueError("Death Move choice must be blaze_of_glory, avoid_death, or risk_it_all")
        outcome.update({
            "event_id": f"death-move:{character_id}:{uuid.uuid4()}",
            "character_id": character_id, "choice": choice,
            "before": before,
            "after": {
                "death_status": actor.death_status, "hope": actor.hope,
                "hope_max": actor.hope_max, "stress": actor.stress,
                "hp_marked": target.hp_marked,
            },
            "status": "committed",
        })
        return outcome

    def complete_blaze_of_glory(self, character_id: str, action_description: str) -> dict:
        actor = self.characters.get(character_id)
        if actor is None or actor.death_status != "blaze_of_glory_pending":
            raise ValueError("Character has no approved Blaze of Glory action awaiting completion")
        if not isinstance(action_description, str) or not action_description.strip():
            raise ValueError("Blaze of Glory completion requires a final action description")
        actor.death_status = "dead"
        return {
            "event_id": f"blaze-complete:{character_id}:{uuid.uuid4()}",
            "event_type": "death_move_blaze_of_glory_completed",
            "character_id": character_id,
            "automatic_critical_success": True,
            "final_action_description": action_description.strip(),
            "death_status": "dead",
            "status": "committed",
        }

    def wake_unconscious_character(self, character_id: str, *, source: str) -> dict | None:
        actor = self.characters.get(character_id)
        target = self.damage_targets.get(character_id)
        if actor is None or target is None:
            raise KeyError("Unknown character")
        if actor.death_status != "unconscious":
            return None
        if actor.death_status in {"awaiting_death_move", "blaze_of_glory_pending", "dead"}:
            raise ValueError("A character must resolve its Death Move before waking")
        if source == "healing" and target.hp_marked >= target.hp_max:
            raise ValueError("At least 1 HP must be restored before waking")
        if source not in {"healing", "long_rest"}:
            raise ValueError("Unsupported wake source")
        actor.death_status = "alive"
        return {
            "event_id": f"death-wake:{character_id}:{uuid.uuid4()}",
            "event_type": "death_move_wake",
            "character_id": character_id, "source": source,
            "death_status": "alive", "status": "committed",
        }

    def apply_damage(
        self, damage_id: str, target_id: str, *,
        armor_slots_to_mark: int = 0, direct_damage: bool = False,
    ) -> dict:
        """Apply resolved damage using resistance, immunity, thresholds and Armor Slots."""
        application_key = f"{damage_id}:{target_id}"
        if application_key in self.damage_applications:
            return deepcopy(self.damage_applications[application_key])
        result = self.damage_results.get(damage_id)
        if result is None:
            raise KeyError("Damage must be rolled before application")
        if result.get("status") != "resolved":
            raise ValueError("Damage must be resolved before application")
        target = self.damage_targets.get(target_id)
        if target is None:
            raise KeyError("Unknown damage target")
        target.validate()
        if target.kind == "pc":
            actor = self.characters.get(target_id)
            if actor is None:
                raise ValueError("PC damage target has no bound character state")
            if actor.death_status != "alive":
                raise ValueError("A defeated or unconscious PC cannot be targeted")
        if not isinstance(armor_slots_to_mark, int) or armor_slots_to_mark < 0:
            raise ValueError("Armor Slots to mark must be a non-negative integer")
        if armor_slots_to_mark > target.armor_slots_per_hit_limit:
            raise ValueError(
                f"Target can mark at most {target.armor_slots_per_hit_limit} Armor Slot(s) on this incoming attack"
            )
        if direct_damage and armor_slots_to_mark:
            raise ValueError("Direct damage cannot be reduced by marking Armor Slots")
        available_slots = target.armor_slots - target.armor_slots_marked
        if armor_slots_to_mark > available_slots:
            raise ValueError("Not enough unmarked Armor Slots")
        if target.kind != "pc" and armor_slots_to_mark:
            raise ValueError("Only PCs can mark Armor Slots in this adapter")

        damage_type = result["damage_type"]
        if damage_type == "mixed":
            immune = {"physical", "magic"}.issubset(set(target.immunities))
            resisted = {"physical", "magic"}.issubset(set(target.resistances))
        else:
            immune = damage_type in target.immunities
            resisted = damage_type in target.resistances
        raw_damage = max(0, result["total"])
        after_immunity = 0 if immune else raw_damage
        after_resistance = ceil(after_immunity / 2) if resisted else after_immunity

        if after_resistance <= 0:
            initial_severity = 0
        elif after_resistance >= target.severe_threshold:
            initial_severity = 3
        elif after_resistance >= target.major_threshold:
            initial_severity = 2
        else:
            initial_severity = 1
        if initial_severity == 0 and armor_slots_to_mark:
            raise ValueError("No Armor Slot can be spent when no damage severity applies")
        final_severity = max(
            0, initial_severity - armor_slots_to_mark * target.armor_reduction_per_slot
        )
        hp_to_mark = min(final_severity, target.hp_max - target.hp_marked)
        before = {
            "hp_marked": target.hp_marked,
            "armor_slots_marked": target.armor_slots_marked,
        }
        target.hp_marked += hp_to_mark
        target.armor_slots_marked += armor_slots_to_mark
        after = {
            "hp_marked": target.hp_marked,
            "armor_slots_marked": target.armor_slots_marked,
        }
        if target.kind == "pc" and target_id in self.characters and (
            target.hp_marked == target.hp_max and before["hp_marked"] < target.hp_max
        ):
            self.characters[target_id].death_status = "awaiting_death_move"
        event = {
            "event_id": f"damage-apply:{damage_id}:{target_id}",
            "damage_id": damage_id,
            "target_id": target_id,
            "event_type": "damage_applied",
            "damage_type": damage_type,
            "raw_damage": raw_damage,
            "immune": immune,
            "resisted": resisted,
            "damage_after_resistance": after_resistance,
            "initial_severity": initial_severity,
            "armor_slots_marked_now": armor_slots_to_mark,
            "final_severity": final_severity,
            "hp_delta": hp_to_mark,
            "before": before,
            "after": after,
            "death_move_required": target.kind == "pc" and target.hp_marked == target.hp_max and before["hp_marked"] < target.hp_max,
            "adversary_defeated": target.kind == "adversary" and target.hp_marked == target.hp_max,
            "status": "committed",
        }
        result.setdefault("applications", {})[target_id] = deepcopy(event)
        result["application"] = deepcopy(event)  # compatibility: latest application
        result["application_status"] = "applied"
        self.damage_applications[application_key] = event
        return deepcopy(event)

    def render_damage_payload(self, damage_id: str) -> dict:
        if damage_id in self.damage_results:
            return {"component": "DaggerheartDamageCard",
                    "data": deepcopy(self.damage_results[damage_id])}
        if damage_id in self.damage_drafts:
            return {"component": "DaggerheartDamageCard",
                    "data": deepcopy(self.damage_drafts[damage_id])}
        raise KeyError("Unknown damage roll")

    def player_adversary_attack_payload(self, attack_id: str) -> dict:
        if attack_id in self.adversary_attack_results:
            result = self.adversary_attack_results[attack_id]
            target = self.damage_targets[result["target_id"]]
            return {
                "kind": "adversary_attack_result",
                "headline": result["description"],
                "result": "命中" if result["success"] else "未命中",
                "dice": {"d20": list(result["d20"]), "selected_d20": result["selected_d20"]},
                "choices": {
                    "attack_modifier": result["attack_modifier"],
                    "advantage_state": result["advantage_state"],
                    "experience": deepcopy(result["experience"]),
                    "experience_modifier": result["experience_modifier"],
                    "total": result["total"],
                    "target_evasion": result["target_evasion"],
                    "critical": result["critical"],
                    "damage_type": result["damage_type"],
                },
                "resource_changes": {"fear": result["resource_delta"]["gm_fear"]},
                "current_resources": {
                    "fear": self.gm.fear,
                    "hp_marked": target.hp_marked,
                    "armor_slots_marked": target.armor_slots_marked,
                },
                "narrative": None,
                "pending_notice": _player_pending_notice(result["next_step"]),
            }
        draft = self.adversary_attack_drafts.get(attack_id)
        if draft is None:
            raise KeyError("Unknown adversary attack")
        target = self.damage_targets[draft["target_id"]]
        return {
            "kind": "adversary_attack_draft",
            "headline": draft["description"],
            "result": "等待确认",
            "dice": None,
            "choices": {
                "attack_modifier": draft["attack_modifier"],
                "target_evasion": draft["target_evasion"],
                "damage_type": draft["damage_type"],
            },
            "resource_changes": {"fear": 0},
            "current_resources": {
                "fear": self.gm.fear,
                "hp_marked": target.hp_marked,
                "armor_slots_marked": target.armor_slots_marked,
            },
            "narrative": None,
            "pending_notice": "等待确认敌人攻击",
        }

    def render_adversary_attack_payload(self, attack_id: str, *, viewer: str = "player") -> dict:
        if viewer == "player":
            return {"component": "DaggerheartAdversaryAttackCard",
                    "data": self.player_adversary_attack_payload(attack_id)}
        if viewer == "gm":
            if attack_id in self.adversary_attack_results:
                return {"component": "DaggerheartAdversaryAttackCard",
                        "data": deepcopy(self.adversary_attack_results[attack_id])}
            if attack_id in self.adversary_attack_drafts:
                return {"component": "DaggerheartAdversaryAttackCard",
                        "data": deepcopy(self.adversary_attack_drafts[attack_id])}
            raise KeyError("Unknown adversary attack")
        raise ValueError("viewer must be player or gm")

    def player_reply_payload(self, roll_id: str) -> dict:
        """Create the strict player-facing projection; never includes GM Fear or internal IDs."""
        if roll_id in self.results:
            result = self.results[roll_id]
            draft = self.drafts[roll_id]
            actor = self.characters[draft.actor_id]
            difficulty = result["difficulty"] if draft.difficulty_visible else None
            dice = {
                "hope": result["dice"]["hope"],
                "fear": result["dice"]["fear"],
                "situational_die": result["dice"]["situational_die"],
                "situational_die_type": (
                    "优势" if result["dice"]["situational_die_type"] == "advantage"
                    else "劣势" if result["dice"]["situational_die_type"] == "disadvantage"
                    else None
                ),
                "help": list(result["dice"]["help"]),
                "selected_bonus_die": result["dice"]["selected_bonus_die"],
                "disadvantage_penalty": result["dice"]["disadvantage_penalty"],
            }
            choices = {
                "trait": deepcopy(result["trait"]),
                "difficulty": difficulty,
                "modifiers": deepcopy(result["modifiers"]),
                "experiences": deepcopy(result["experiences"]),
                "formula": result["formula"],
                "total": result["total"],
                "damage_roll_required": draft.damage_roll_required,
            }
            return {
                "kind": "roll_result",
                "headline": result["description"],
                "result": PLAYER_RESULT_LABELS.get(result["result"], "投掷完成"),
                "dice": dice,
                "choices": choices,
                "resource_changes": {
                    "hope": result["resource_delta"]["hope"],
                    "fear": result["resource_delta"]["fear"],
                    "stress": result["resource_delta"]["stress"],
                    "experience_hope_cost": result["experience_hope_cost"],
                    "help_count": len(draft.help_character_ids),
                },
                "current_resources": {
                    "hope": actor.hope, "fear": self.gm.fear, "stress": actor.stress,
                },
                "narrative": None,
                "pending_notice": _player_pending_notice(result["next_step"]),
            }
        draft = self.drafts.get(roll_id)
        if draft is None:
            raise KeyError("Unknown roll")
        actor = self.characters[draft.actor_id]
        card = self._draft_card(draft)
        choices = {
            "trait": {"name": draft.trait_name, "value": draft.trait_value},
            "difficulty": draft.difficulty if draft.difficulty_visible else None,
            "modifiers": deepcopy(draft.modifiers),
            "experiences": deepcopy(draft.experiences),
            "advantage_state": card["advantage_state"],
            "help_count": len(draft.help_character_ids),
            "hope_cost": card["pre_roll_hope_cost"],
        }
        return {
            "kind": "roll_draft",
            "headline": draft.description,
            "result": "等待确认",
            "dice": None,
            "choices": choices,
            "resource_changes": {"hope": 0, "fear": 0, "stress": 0},
            "current_resources": {
                "hope": actor.hope, "fear": self.gm.fear, "stress": actor.stress,
            },
            "narrative": None,
            "pending_notice": _player_pending_notice("confirm_roll"),
        }

    def render_payload(self, roll_id: str, *, viewer: str = "player") -> dict:
        if viewer == "player":
            return {"component": "DaggerheartRollCard",
                    "data": self.player_reply_payload(roll_id)}
        if viewer == "gm":
            if roll_id in self.results:
                return {"component": "DaggerheartRollCard",
                        "data": deepcopy(self.results[roll_id])}
            if roll_id in self.drafts:
                return {"component": "DaggerheartRollCard",
                        "data": self._draft_card(self.drafts[roll_id])}
            raise KeyError("Unknown roll")
        raise ValueError("viewer must be player or gm")

    def player_damage_payload(self, damage_id: str, target_id: str | None = None) -> dict:
        if damage_id in self.damage_results:
            result = self.damage_results[damage_id]
            target_id = target_id or result.get("target_id")
            application = result.get("applications", {}).get(target_id) if target_id else result.get("application")
            return {
                "kind": "damage_result",
                "headline": "伤害结算",
                "result": result["total"],
                "dice": deepcopy(result["groups"]),
                "choices": {
                    "damage_type": result["damage_type"],
                    "damage_type_label": {"physical": "物理", "magic": "魔法", "mixed": "混合"}.get(result["damage_type"], "未知"),
                    "flat_modifier": result["flat_modifier"],
                    "critical": result["critical"],
                    "critical_bonus": result["critical_bonus"],
                    "formula": result["formula"],
                },
                "resource_changes": (
                    {"hp": application["hp_delta"],
                     "armor_slots": application["armor_slots_marked_now"],
                     "fear": 0}
                    if application else {"fear": 0}
                ),
                "current_resources": (
                    {
                        "fear": self.gm.fear,
                        "hp_marked": self.damage_targets[application["target_id"]].hp_marked,
                        "armor_slots_marked": self.damage_targets[application["target_id"]].armor_slots_marked,
                    } if application else {"fear": self.gm.fear}
                ),
                "narrative": None,
                "pending_notice": _player_pending_notice("damage_applied" if application else "apply_damage"),
            }
        draft = self.damage_drafts.get(damage_id)
        if draft is None:
            raise KeyError("Unknown damage roll")
        return {
            "kind": "damage_draft",
            "headline": "伤害结算",
            "result": "等待确认",
            "dice": None,
            "choices": {
                "dice_groups": deepcopy(draft["dice_groups"]),
                "flat_modifier": draft["flat_modifier"],
                "damage_type": draft["damage_type"],
                "critical": draft["critical"],
            },
            "resource_changes": {"fear": 0},
            "current_resources": {"fear": self.gm.fear},
            "narrative": None,
            "pending_notice": _player_pending_notice("confirm_damage_roll"),
        }

    def host_damage_event_payload(
        self, damage_id: str, *, damage_fields: dict, target_id: str | None = None
    ) -> dict:
        result = self.damage_results.get(damage_id, {})
        target_id = target_id or result.get("target_id")
        application_key = f"{damage_id}:{target_id}" if target_id else damage_id
        application = self.damage_applications.get(application_key)
        if application is None:
            raise ValueError("Damage must be applied to this target before building its host event")
        target_id = application["target_id"]
        target_map = damage_fields.get(target_id, {})
        hp_field = target_map.get("hp")
        if not hp_field:
            raise ValueError(f"Missing HP ledger field for target {target_id}")
        damage_deltas = {hp_field: int(application["hp_delta"])}
        armor_delta = int(application["armor_slots_marked_now"])
        if armor_delta:
            armor_field = target_map.get("armor_slots")
            if not armor_field:
                raise ValueError(f"Missing Armor Slot ledger field for target {target_id}")
            damage_deltas[armor_field] = armor_delta
        return {
            "event_id": application["event_id"],
            "event_type": application["event_type"],
            "resource_deltas": damage_deltas,
            "trigger_signals": {
                "death_move_required": bool(application.get("death_move_required")),
                "adversary_defeated": bool(application.get("adversary_defeated")),
            },
            "player_reply_payload": deepcopy(self.player_damage_payload(damage_id, target_id)),
        }

    def host_event_payloads(
        self, roll_id: str, *,
        resource_fields: dict, damage_id: str | None = None,
        damage_fields: dict | None = None, target_id: str | None = None,
    ) -> list[dict]:
        """Adapt committed Daggerheart events to the host's generic Resource Ledger contract.

        The host supplies canonical field paths and revision/batch metadata. This
        method does not write files, mutate the ledger, or create a second balance store.
        """
        if roll_id not in self.events:
            raise ValueError("Commit the roll before building host event payloads")
        draft = self.drafts[roll_id]
        cost_event = self.cost_events.get(roll_id, {})
        outcome_event = self.events[roll_id]
        result = self.results[roll_id]
        player_payload = self.player_reply_payload(roll_id)
        payloads = []

        if cost_event:
            deltas = {}
            actor_cost = -len(draft.experiences)
            if actor_cost:
                field = resource_fields.get("actor_hope")
                if not field:
                    raise ValueError("resource_fields.actor_hope is required for Experience costs")
                deltas[field] = actor_cost
            helper_fields = resource_fields.get("helpers", {})
            for helper_id in draft.help_character_ids:
                delta = -1
                field = helper_fields.get(helper_id)
                if not field:
                    raise ValueError(f"Missing Resource Ledger field for helper {helper_id}")
                deltas[field] = delta
            if deltas:
                payloads.append({
                    "event_id": cost_event.get("event_id", f"roll-cost:{roll_id}"),
                    "event_type": cost_event.get("event_type", "roll_pre_costs_paid"),
                    "resource_deltas": deltas,
                    "player_reply_payload": deepcopy(player_payload),
                })

        outcome_deltas = {}
        automatic_deltas = {
            "hope": int(result["resource_delta"]["hope"]) + len(draft.experiences),
            "fear": int(result["resource_delta"]["fear"]),
            "stress": int(result["resource_delta"]["stress"]),
        }
        mapping = {
            "hope": resource_fields.get("actor_hope"),
            "fear": resource_fields.get("gm_fear"),
            "stress": resource_fields.get("actor_stress"),
        }
        for key, field in mapping.items():
            delta = automatic_deltas[key]
            if delta:
                if not field:
                    raise ValueError(f"resource_fields mapping is required for {key}")
                outcome_deltas[field] = delta
        if outcome_deltas:
            payloads.append({
                "event_id": outcome_event.get("event_id", f"roll-commit:{roll_id}"),
                "event_type": outcome_event.get("event_type", "roll_resolved"),
                "resource_deltas": outcome_deltas,
                "player_reply_payload": deepcopy(player_payload),
            })
        payloads.extend(deepcopy(self.countdown_events_by_roll.get(roll_id, [])))

        if damage_id is not None:
            if target_id is None:
                matching = [
                    event for event in self.damage_applications.values()
                    if event.get("damage_id") == damage_id
                ]
                if len(matching) == 1:
                    target_id = matching[0].get("target_id")
                elif len(matching) > 1:
                    raise ValueError("target_id is required when damage was applied to multiple targets")
            payloads.append(self.host_damage_event_payload(
                damage_id, damage_fields=damage_fields or {}, target_id=target_id
            ))
        return payloads

    def render_damage_payload(
        self, damage_id: str, *, viewer: str = "player", target_id: str | None = None
    ) -> dict:
        if viewer == "player":
            return {"component": "DaggerheartDamageCard",
                    "data": self.player_damage_payload(damage_id, target_id)}
        if viewer == "gm":
            if damage_id in self.damage_results:
                return {"component": "DaggerheartDamageCard",
                        "data": deepcopy(self.damage_results[damage_id])}
            if damage_id in self.damage_drafts:
                return {"component": "DaggerheartDamageCard",
                        "data": deepcopy(self.damage_drafts[damage_id])}
            raise KeyError("Unknown damage roll")
        raise ValueError("viewer must be player or gm")
