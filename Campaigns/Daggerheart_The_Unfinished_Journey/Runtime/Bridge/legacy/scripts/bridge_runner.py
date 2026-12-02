"""Persistent single-user runner for the private Daggerheart Chat Runtime bridge."""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import hashlib
import os
import re
import secrets
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[6]
BRIDGE = ROOT / "Campaigns" / "Daggerheart_The_Unfinished_Journey" / "Runtime" / "Bridge"
REQUEST = BRIDGE / "requests" / "current.json"
STATE = BRIDGE.parent / "state" / "campaign.json"
ARCHIVES = BRIDGE.parent / "archives"
CLI = Path(os.environ["DAGGERHEART_RUNTIME_CLI"])


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_atomic(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name, dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)




def _nonempty_string(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} is required")
    return value.strip()


def validate_campaign_binding(binding: dict, initial_state: dict) -> dict:
    """Validate a formal sheet binding while keeping mutable resources in Runtime state only."""
    if not isinstance(binding, dict):
        raise ValueError("First campaign bind requires a binding object")
    campaign_id = _nonempty_string(binding.get("campaign_id"), "binding.campaign_id")
    campaign_name = _nonempty_string(binding.get("campaign_name"), "binding.campaign_name")
    ruleset = _nonempty_string(binding.get("ruleset"), "binding.ruleset")
    ruleset_version = _nonempty_string(binding.get("ruleset_version"), "binding.ruleset_version")
    if ruleset.lower() != "daggerheart":
        raise ValueError("binding.ruleset must be daggerheart")
    if ruleset_version != "zh-CN-1.3":
        raise ValueError("binding.ruleset_version must match the project's zh-CN-1.3 baseline")

    sheets = binding.get("character_bindings")
    if not isinstance(sheets, dict) or not sheets:
        raise ValueError("binding.character_bindings must be a non-empty object")
    characters = initial_state.get("characters", {})
    targets = initial_state.get("damage_targets", {})
    if set(sheets) != set(characters):
        raise ValueError("Every Runtime character must have exactly one bound character sheet")
    canonical = {}
    seen_sheet_ids = set()
    forbidden = {
        "hope", "current_hope", "fear", "current_fear", "stress", "current_stress",
        "hp", "current_hp", "hp_marked", "armor_slots_marked", "current_armor_slots",
    }

    def reject_mutable_resource_fields(value, path):
        if isinstance(value, dict):
            for key, child in value.items():
                if str(key).lower() in forbidden:
                    raise ValueError(
                        f"Character sheet snapshot contains mutable resource field {path}.{key}; "
                        "current resources belong only to Runtime state"
                    )
                reject_mutable_resource_fields(child, f"{path}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                reject_mutable_resource_fields(child, f"{path}[{index}]")

    for character_id, raw in sheets.items():
        if not isinstance(raw, dict):
            raise ValueError(f"character_bindings.{character_id} must be an object")
        sheet_id = _nonempty_string(raw.get("sheet_id"), f"{character_id}.sheet_id")
        if sheet_id in seen_sheet_ids:
            raise ValueError(f"Duplicate sheet_id binding: {sheet_id}")
        seen_sheet_ids.add(sheet_id)
        sheet_revision = _nonempty_string(raw.get("sheet_revision"), f"{character_id}.sheet_revision")
        display_name = _nonempty_string(raw.get("display_name"), f"{character_id}.display_name")
        source_ref = _nonempty_string(raw.get("source_ref"), f"{character_id}.source_ref")
        static_sheet = raw.get("static_sheet")
        if not isinstance(static_sheet, dict) or not static_sheet:
            raise ValueError(f"{character_id}.static_sheet must contain the imported non-resource sheet data")
        reject_mutable_resource_fields(static_sheet, f"{character_id}.static_sheet")
        target = targets.get(character_id)
        if not isinstance(target, dict) or target.get("kind") != "pc":
            raise ValueError(f"Player character {character_id} requires a matching PC damage target")
        canonical[character_id] = {
            "sheet_id": sheet_id,
            "sheet_revision": sheet_revision,
            "display_name": display_name,
            "source_ref": source_ref,
            "static_sheet": static_sheet,
            "resource_paths": {
                "hope": f"runtime_state.characters.{character_id}.hope",
                "stress": f"runtime_state.characters.{character_id}.stress",
                "hp_marked": f"runtime_state.damage_targets.{character_id}.hp_marked",
                "armor_slots_marked": f"runtime_state.damage_targets.{character_id}.armor_slots_marked",
            },
        }
    return {
        "campaign_id": campaign_id,
        "campaign_name": campaign_name,
        "ruleset": "daggerheart",
        "ruleset_version": ruleset_version,
        "character_bindings": canonical,
        "gm_resource_paths": {"fear": "runtime_state.gm.fear"},
        "resource_authority": "campaign_runtime_state",
    }



def build_character_status(binding: dict, runtime_state: dict, revision: int) -> dict:
    """Build the live character-card resource projection from the one authoritative Runtime state."""
    projected = {}
    characters = runtime_state.get("characters", {})
    targets = runtime_state.get("damage_targets", {})
    for character_id, sheet in binding.get("character_bindings", {}).items():
        character = characters[character_id]
        target = targets[character_id]
        armor_total = target.get("armor_slots", 0)
        armor_marked = target.get("armor_slots_marked", 0)
        projected[character_id] = {
            "character_id": character_id,
            "display_name": sheet["display_name"],
            "sheet_id": sheet["sheet_id"],
            "evasion": sheet["static_sheet"].get("evasion"),
            "sheet_revision": sheet["sheet_revision"],
            "hope": character["hope"],
            "hope_max": character.get("hope_max", 6),
            "stress": character["stress"],
            "stress_max": character["stress_max"],
            "vulnerable": character.get("vulnerable", character["stress"] == character["stress_max"]),
            "death_status": character.get("death_status", "alive"),
            "scars": deepcopy(character.get("scars", [])),
            "hp_marked": target["hp_marked"],
            "hp_max": target["hp_max"],
            "armor_slots_marked": armor_marked,
            "armor_slots_total": armor_total,
            "armor_slots_remaining": armor_total - armor_marked,
        }
    return {
        "campaign_id": binding["campaign_id"],
        "revision": revision,
        "characters": projected,
        "gm_fear": runtime_state.get("gm", {}).get("fear", 0),
        "gm_fear_max": 12,
        "resource_authority": "private_bridge_runtime_state",
    }


def enrich_request_from_binding(request: dict, binding: dict) -> dict:
    """Resolve PC mechanical inputs from the one bound static sheet before calling the CLI."""
    operation = request.get("operation")
    args = request.setdefault("input", {})
    if not isinstance(args, dict):
        raise ValueError("request.input must be an object")

    sheets = binding.get("character_bindings", {})

    def sheet_for(character_id):
        entry = sheets.get(character_id)
        if not isinstance(entry, dict):
            return None
        static = entry.get("static_sheet")
        if not isinstance(static, dict):
            raise ValueError(f"Bound static sheet is missing for {character_id}")
        return static

    def resolve_trait(static, trait_name):
        traits = static.get("traits", {})
        if trait_name not in traits:
            raise ValueError(f"Trait {trait_name!r} is not present on the bound character sheet")
        value = traits[trait_name]
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"Bound trait {trait_name!r} must have an integer value")
        return value

    def resolve_experiences(static):
        supplied = args.pop("experience_names", None)
        if supplied is None:
            supplied = args.get("experiences", [])
        if supplied is None:
            supplied = []
        if not isinstance(supplied, list):
            raise ValueError("input.experiences or input.experience_names must be a list")
        known = {
            item.get("name"): item.get("value")
            for item in static.get("experiences", [])
            if isinstance(item, dict)
        }
        resolved = []
        for item in supplied:
            name = item if isinstance(item, str) else item.get("name") if isinstance(item, dict) else None
            if name not in known:
                raise ValueError(f"Experience {name!r} is not present on the bound character sheet")
            value = known[name]
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(f"Bound Experience {name!r} must have an integer value")
            resolved.append({"name": name, "value": value})
        args["experiences"] = resolved

    if operation in {"prepare_roll", "quick_roll"}:
        actor_id = args.get("actor_id")
        static = sheet_for(actor_id)
        if static is None:
            return request
        flow = args.get("flow", "action")
        if flow == "spellcast":
            spellcast_trait = static.get("spellcast_trait")
            if isinstance(spellcast_trait, dict):
                trait_name = spellcast_trait.get("name")
            else:
                trait_name = spellcast_trait
            if not trait_name:
                raise ValueError("Bound character sheet has no Spellcast Trait")
            args["trait_name"] = trait_name
        elif flow == "attack":
            weapon_name = args.pop("weapon_name", None)
            weapon = static.get("primary_weapon")
            if weapon_name:
                weapon = next(
                    (item for item in static.get("weapons", []) if item.get("name") == weapon_name),
                    weapon if isinstance(weapon, dict) and weapon.get("name") == weapon_name else None,
                )
            if not isinstance(weapon, dict):
                raise ValueError("No matching weapon is available on the bound character sheet")
            args["trait_name"] = weapon.get("attack_trait")
            args["weapon_profile"] = dict(weapon)
            args["damage_roll_required"] = True
        trait_name = args.get("trait_name")
        if not trait_name:
            raise ValueError("input.trait_name is required for this Action Roll")
        args["trait_value"] = resolve_trait(static, trait_name)
        resolve_experiences(static)

    elif operation == "prepare_damage":
        attack_id = args.get("attack_roll_id")
        state = request.get("state", {})
        snapshot = state.get("runtime_snapshot") if isinstance(state, dict) else None
        drafts = snapshot.get("drafts", {}) if isinstance(snapshot, dict) else {}
        attack_draft = drafts.get(attack_id) if isinstance(drafts, dict) else None
        if isinstance(attack_draft, dict) and attack_draft.get("flow") == "attack":
            static = sheet_for(attack_draft.get("actor_id"))
            weapon = attack_draft.get("weapon_profile")
            if not isinstance(weapon, dict):
                # Legacy drafts predate persisted weapon selection.
                weapon = static.get("primary_weapon") if static else None
            if isinstance(weapon, dict):
                proficiency = static.get("proficiency", 1)
                if not isinstance(proficiency, int) or isinstance(proficiency, bool) or proficiency < 1:
                    raise ValueError("Bound Proficiency must be a positive integer")
                args.setdefault("dice_groups", [{
                    "count": proficiency,
                    "sides": weapon["damage_die_sides"],
                    "source": weapon["name"],
                }])
                args.setdefault("flat_modifier", weapon.get("flat_damage", 0))
                args.setdefault("damage_type", weapon.get("damage_type", "physical"))
                if not args.get("target_id") and attack_draft.get("target_id"):
                    args["target_id"] = attack_draft["target_id"]

    elif operation == "prepare_adversary_attack":
        target_static = sheet_for(args.get("target_id"))
        if target_static is not None:
            evasion = target_static.get("evasion")
            if not isinstance(evasion, int) or isinstance(evasion, bool):
                raise ValueError("Bound character sheet has no valid Evasion value")
            args["target_evasion"] = evasion

    elif operation == "resolve_death_move":
        character_id = args.get("character_id")
        static = sheet_for(character_id)
        if static is None:
            raise ValueError("Death Move target is not a bound PC")
        level = static.get("level")
        if not isinstance(level, int) or isinstance(level, bool) or not 1 <= level <= 10:
            raise ValueError("Bound character sheet must supply a valid level for Death Move")
        args["level"] = level

    elif operation == "resolve_rest":
        tiers = {}
        for character_id, entry in sheets.items():
            static = entry.get("static_sheet", {})
            tier = static.get("tier")
            if not isinstance(tier, int) or isinstance(tier, bool) or not 1 <= tier <= 4:
                level = static.get("level")
                if not isinstance(level, int) or isinstance(level, bool) or not 1 <= level <= 10:
                    raise ValueError(f"Bound character sheet must supply a valid level or Tier for {character_id}")
                tier = 1 if level == 1 else 2 if level <= 4 else 3 if level <= 7 else 4
            tiers[character_id] = tier
        args["tiers"] = tiers
        args["pc_count"] = len(sheets)

    elif operation == "roll_adversary_attack":
        args.setdefault("gm_fear_field", "gm.fear")

    elif operation == "apply_damage":
        target_id = args.get("target_id")
        if sheet_for(target_id) is not None:
            args.setdefault("damage_fields", {
                target_id: {
                    "hp": f"characters.{target_id}.hp",
                    "armor_slots": f"characters.{target_id}.armor_slots_marked",
                }
            })

    return request


def resolve_gm_fear_adjustment(current: int, delta: int, reason: str, request_id: str, sequence: int) -> dict:
    """Validate and produce an auditable GM Fear resource event."""
    if not isinstance(current, int) or isinstance(current, bool) or not 0 <= current <= 12:
        raise ValueError("Current GM Fear must be an integer from 0 to 12")
    if not isinstance(delta, int) or isinstance(delta, bool) or delta == 0:
        raise ValueError("GM Fear delta must be a non-zero integer")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("GM Fear adjustment requires a reason")
    after = current + delta
    if after < 0:
        raise ValueError("Insufficient GM Fear for this cost")
    if after > 12:
        raise ValueError("GM Fear cannot exceed 12")
    return {
        "event_id": request_id,
        "event_type": "GM_FEAR_ADJUSTED",
        "sequence": sequence,
        "resource_path": "runtime_state.gm.fear",
        "before": current,
        "delta": delta,
        "after": after,
        "reason": reason.strip(),
        "visibility": "player",
        "status": "committed",
    }


def migrate_character_binding(saved: dict, request: dict, request_fingerprint: str) -> tuple[dict, dict]:
    """Atomically migrate one active PC's static sheet snapshot without resetting campaign resources."""
    if not saved.get("bound") or not isinstance(saved.get("binding"), dict):
        raise RuntimeError("CAMPAIGN_NOT_BOUND: cannot migrate a character without an active campaign")
    binding = saved["binding"]
    runtime_state = saved.get("runtime_state")
    if not isinstance(runtime_state, dict):
        raise RuntimeError("RUNTIME_STATE_MISSING: active campaign state is unavailable")

    args = request.get("input")
    if not isinstance(args, dict):
        raise ValueError("migrate_character_binding requires an input object")
    character_id = _nonempty_string(args.get("character_id"), "input.character_id")
    current = binding.get("character_bindings", {}).get(character_id)
    if not isinstance(current, dict):
        raise ValueError(f"No active character binding exists for {character_id}")

    expected = {
        "sheet_id": args.get("expected_sheet_id"),
        "sheet_revision": args.get("expected_sheet_revision"),
        "source_ref": args.get("expected_source_ref"),
    }
    for field, value in expected.items():
        if not isinstance(value, str) or current.get(field) != value:
            raise RuntimeError(f"MIGRATION_SOURCE_CONFLICT: current {field} does not match the expected source")

    new_sheet_id = _nonempty_string(args.get("sheet_id"), "input.sheet_id")
    new_sheet_revision = _nonempty_string(args.get("sheet_revision"), "input.sheet_revision")
    new_source_ref = _nonempty_string(args.get("source_ref"), "input.source_ref")
    display_name = _nonempty_string(args.get("display_name"), "input.display_name")
    static_sheet = args.get("static_sheet")
    if not isinstance(static_sheet, dict) or not static_sheet:
        raise ValueError("input.static_sheet must contain the complete static character snapshot")
    required = {
        "identity", "ancestry_features", "community_feature", "traits", "experiences",
        "class", "class_features", "hope_feature", "subclass", "subclass_features",
        "spellcast_trait", "domains", "domain_cards", "primary_weapon", "armor",
        "inventory", "level", "tier", "proficiency", "evasion",
    }
    missing = sorted(required - set(static_sheet))
    if missing:
        raise ValueError("Static sheet migration is incomplete; missing: " + ", ".join(missing))
    if static_sheet.get("identity", {}).get("name") != display_name:
        raise ValueError("Static sheet identity does not match display_name")

    forbidden = {
        "hope", "current_hope", "fear", "current_fear", "stress", "current_stress",
        "hp", "current_hp", "hp_marked", "armor_slots_marked", "current_armor_slots",
    }
    def reject_mutable(value, path):
        if isinstance(value, dict):
            for key, child in value.items():
                if str(key).lower() in forbidden:
                    raise ValueError(f"Static sheet contains mutable resource field {path}.{key}")
                reject_mutable(child, f"{path}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                reject_mutable(child, f"{path}[{index}]")
    reject_mutable(static_sheet, "input.static_sheet")

    new_stress_max = args.get("stress_max")
    if not isinstance(new_stress_max, int) or isinstance(new_stress_max, bool) or new_stress_max < 1:
        raise ValueError("input.stress_max must be a positive integer")
    characters = runtime_state.get("characters", {})
    character = characters.get(character_id)
    if not isinstance(character, dict):
        raise RuntimeError(f"RUNTIME_CHARACTER_MISSING: {character_id}")
    current_stress = character.get("stress")
    if not isinstance(current_stress, int) or isinstance(current_stress, bool) or not 0 <= current_stress <= new_stress_max:
        raise ValueError("Current Stress is outside the migrated character's valid range")

    # Refresh derived combat values from the new static sheet while preserving
    # already-marked HP and Armor Slots. Never silently clamp away live damage.
    damage_targets = runtime_state.get("damage_targets", {})
    current_target = damage_targets.get(character_id)
    if not isinstance(current_target, dict):
        raise RuntimeError(f"RUNTIME_DAMAGE_TARGET_MISSING: {character_id}")
    next_target = dict(current_target)
    armor = static_sheet.get("armor")
    if isinstance(armor, dict):
        armor_slots = armor.get("armor_slots", next_target.get("armor_slots"))
        armor_reduction = armor.get("armor_reduction_per_slot", next_target.get("armor_reduction_per_slot"))
        armor_limit = armor.get("armor_slots_per_hit_limit", next_target.get("armor_slots_per_hit_limit"))
        thresholds = armor.get("final_thresholds", {})
        major = thresholds.get("major", next_target.get("major_threshold")) if isinstance(thresholds, dict) else next_target.get("major_threshold")
        severe = thresholds.get("severe", next_target.get("severe_threshold")) if isinstance(thresholds, dict) else next_target.get("severe_threshold")
        for label, value in (("armor_slots", armor_slots), ("armor_reduction_per_slot", armor_reduction),
                             ("armor_slots_per_hit_limit", armor_limit), ("major_threshold", major),
                             ("severe_threshold", severe)):
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError(f"Migrated armor {label} must be a non-negative integer")
        if armor_reduction < 1 or armor_limit < 1 or severe < major:
            raise ValueError("Migrated armor reduction, per-hit limit, or damage thresholds are invalid")
        if next_target.get("armor_slots_marked", 0) > armor_slots:
            raise ValueError("Marked Armor Slots exceed the migrated armor's total slots")
        next_target.update({
            "armor_slots": armor_slots,
            "armor_reduction_per_slot": armor_reduction,
            "armor_slots_per_hit_limit": armor_limit,
            "major_threshold": major,
            "severe_threshold": severe,
        })

    new_hp_max = static_sheet.get("hp_max", next_target.get("hp_max"))
    if not isinstance(new_hp_max, int) or isinstance(new_hp_max, bool) or new_hp_max < 1:
        raise ValueError("Migrated HP maximum must be a positive integer")
    if next_target.get("hp_marked", 0) > new_hp_max:
        raise ValueError("Marked HP exceeds the migrated character's HP maximum")
    next_target["hp_max"] = new_hp_max

    next_revision = saved["revision"] + 1
    next_binding = {
        **binding,
        "character_bindings": {
            **binding["character_bindings"],
            character_id: {
                **current,
                "sheet_id": new_sheet_id,
                "sheet_revision": new_sheet_revision,
                "source_ref": new_source_ref,
                "display_name": display_name,
                "static_sheet": static_sheet,
            },
        },
    }
    next_runtime_state = {
        **runtime_state,
        "characters": {
            **characters,
            character_id: {
                **character,
                "stress_max": new_stress_max,
                "vulnerable": current_stress == new_stress_max,
            },
        },
        "damage_targets": {
            **damage_targets,
            character_id: next_target,
        },
    }
    # Preserve every other runtime field, including Hope, Stress, HP/Armor marks,
    # GM Fear, runtime_snapshot and all Session State external to this bridge.
    status = build_character_status(next_binding, next_runtime_state, next_revision)
    record = {
        "request_fingerprint": request_fingerprint,
        "revision": next_revision,
        "operation": "migrate_character_binding",
        "player_card": None,
        "host_events": [],
        "character_status": status,
        "campaign_id": binding["campaign_id"],
    }
    processed = dict(saved.get("processed_requests", {}))
    processed[request["request_id"]] = record
    processed = dict(list(processed.items())[-100:])
    next_saved = {
        **saved,
        "revision": next_revision,
        "binding": next_binding,
        "runtime_state": next_runtime_state,
        "last_request_id": request["request_id"],
        "last_operation": "migrate_character_binding",
        "last_player_card": None,
        "last_host_events": [],
        "last_character_status": status,
        "processed_requests": processed,
    }
    response = {
        "ok": True,
        "request_id": request["request_id"],
        "operation": "migrate_character_binding",
        "campaign_id": binding["campaign_id"],
        "revision": next_revision,
        "campaign_bound": True,
        "character_status": status,
        "migration": {
            "character_id": character_id,
            "sheet_id": new_sheet_id,
            "sheet_revision": new_sheet_revision,
            "source_ref": new_source_ref,
            "stress_max": new_stress_max,
            "dynamic_resources_preserved": True,
        },
        "duplicate": False,
    }
    return next_saved, response



def has_adaptability(static_sheet: dict) -> bool:
    return any(
        isinstance(feature, dict)
        and (feature.get("english_name") == "Adaptability" or feature.get("name") == "随机应变")
        for feature in static_sheet.get("ancestry_features", [])
    )


def build_adaptability_reroll_plan(saved: dict, source_roll_id: str, request_id: str) -> dict:
    """Build a replacement Runtime roll while preserving the already-paid Experience cost."""
    state = saved.get("runtime_state")
    if not isinstance(state, dict):
        raise RuntimeError("RUNTIME_STATE_MISSING: active campaign state is unavailable")
    snapshot = state.get("runtime_snapshot")
    if not isinstance(snapshot, dict):
        raise ValueError("No Runtime roll snapshot is available for Adaptability")
    drafts = snapshot.get("drafts", {})
    results = snapshot.get("results", {})
    chains = saved.get("adaptability_rerolls", {})
    chain = chains.get(source_roll_id) if isinstance(chains, dict) else None

    if isinstance(chain, dict):
        original_draft = deepcopy(chain.get("original_draft"))
        current_roll_id = chain.get("latest_roll_id")
        reroll_count = chain.get("reroll_count", 0)
    else:
        original_draft = deepcopy(drafts.get(source_roll_id))
        current_roll_id = source_roll_id
        reroll_count = 0
    if not isinstance(original_draft, dict):
        raise ValueError("Unknown source roll for Adaptability")
    if not isinstance(current_roll_id, str) or not isinstance(reroll_count, int):
        raise ValueError("Adaptability reroll chain is malformed")

    current_result = results.get(current_roll_id)
    if not isinstance(current_result, dict) or current_result.get("status") != "committed":
        raise ValueError("Adaptability can only replace a committed roll result")
    if current_result.get("success") is not False or current_result.get("critical") is True:
        raise ValueError("Adaptability is only available after a failed non-critical roll")

    experiences = original_draft.get("experiences", [])
    if not isinstance(experiences, list) or not experiences:
        raise ValueError("Adaptability requires a failed roll that used at least one Experience")
    actor_id = original_draft.get("actor_id")
    binding = saved.get("binding", {})
    entry = binding.get("character_bindings", {}).get(actor_id, {})
    static_sheet = entry.get("static_sheet", {})
    if not has_adaptability(static_sheet):
        raise ValueError("The bound character does not have the Adaptability feature")

    if saved.get("last_operation") not in {"confirm_roll", "adaptability_reroll"}:
        raise RuntimeError("ADAPTABILITY_WINDOW_CLOSED: another operation has occurred since the failed roll")
    if not any(
        event.get("event_type") == "roll_resolved" and event.get("roll_id") == current_roll_id
        for event in saved.get("last_host_events", [])
        if isinstance(event, dict)
    ):
        raise RuntimeError("ADAPTABILITY_WINDOW_CLOSED: the failed roll is no longer the latest resolved event")

    actor = state.get("characters", {}).get(actor_id)
    gm = state.get("gm", {})
    if not isinstance(actor, dict) or not isinstance(gm, dict):
        raise RuntimeError("ADAPTABILITY_RESOURCE_STATE_MISSING")
    stress = actor.get("stress")
    stress_max = actor.get("stress_max")
    if not isinstance(stress, int) or not isinstance(stress_max, int) or stress >= stress_max:
        raise ValueError("Adaptability requires one available Stress slot")

    resource_delta = current_result.get("resource_delta", {})
    if not isinstance(resource_delta, dict):
        raise ValueError("Failed roll is missing its committed resource delta")
    experience_cost_to_keep = len(experiences) if reroll_count == 0 else 0
    auto_hope_delta = int(resource_delta.get("hope", 0)) + experience_cost_to_keep
    fear_delta = int(resource_delta.get("fear", 0))
    stress_delta = int(resource_delta.get("stress", 0))
    if auto_hope_delta < 0 or fear_delta < 0 or stress_delta != 0:
        raise ValueError("The failed roll has an unsupported resource outcome for Adaptability")
    if actor.get("hope", 0) < auto_hope_delta or gm.get("fear", 0) < fear_delta:
        raise RuntimeError("Cannot reverse the previous roll outcome from the current resource state")

    new_roll_id = f"{source_roll_id}-adaptability-{reroll_count + 1}-r{saved['revision'] + 1}"
    working_state = deepcopy(state)
    working_actor = working_state["characters"][actor_id]
    working_gm = working_state["gm"]
    before = {"hope": working_actor["hope"], "stress": working_actor["stress"], "fear": working_gm["fear"]}
    working_actor["hope"] -= auto_hope_delta
    working_actor["stress"] += 1
    working_gm["fear"] -= fear_delta
    after_cost = {"hope": working_actor["hope"], "stress": working_actor["stress"], "fear": working_gm["fear"]}
    old_result = working_state["runtime_snapshot"]["results"][current_roll_id]
    old_result["status"] = "superseded"
    old_result["superseded_by"] = new_roll_id

    modifiers = deepcopy(original_draft.get("modifiers", []))
    for item in experiences:
        modifiers.append({"source": f"Experience: {item['name']}", "value": item["value"]})
    advantage_sources = list(original_draft.get("advantage_sources", []))
    advantage_sources.extend(f"Help: {helper_id}" for helper_id in original_draft.get("help_character_ids", []))
    roll_input = {
        "flow": original_draft["flow"],
        "actor_id": actor_id,
        "description": original_draft["description"],
        "difficulty": original_draft["difficulty"],
        "trait_name": original_draft["trait_name"],
        "trait_value": original_draft["trait_value"],
        "damage_roll_required": original_draft.get("damage_roll_required", False),
        "target_id": original_draft.get("target_id"),
        "difficulty_visible": original_draft.get("difficulty_visible", True),
        "modifiers": modifiers,
        "experiences": [],
        "advantage_sources": advantage_sources,
        "disadvantage_sources": list(original_draft.get("disadvantage_sources", [])),
        "help_character_ids": [],
        "roll_id": new_roll_id,
    }
    event = {
        "event_id": f"adaptability-reroll:{request_id}",
        "event_type": "ADAPTABILITY_REROLL",
        "actor_id": actor_id,
        "source_roll_id": source_roll_id,
        "replaced_roll_id": current_roll_id,
        "replacement_roll_id": new_roll_id,
        "before": before,
        "delta": {"hope": -auto_hope_delta, "stress": 1, "fear": -fear_delta},
        "after_before_replacement_roll": after_cost,
        "reason": "人类传承「随机应变」：标记 1 压力，重掷失败的经历检定",
        "status": "committed",
    }
    next_chain = deepcopy(chain) if isinstance(chain, dict) else {
        "source_roll_id": source_roll_id,
        "original_draft": original_draft,
        "replaced_roll_ids": [],
        "reroll_count": 0,
    }
    next_chain["original_draft"] = original_draft
    next_chain["latest_roll_id"] = new_roll_id
    next_chain["reroll_count"] = reroll_count + 1
    next_chain["replaced_roll_ids"] = list(next_chain.get("replaced_roll_ids", [])) + [current_roll_id]
    next_chains = deepcopy(chains) if isinstance(chains, dict) else {}
    next_chains[source_roll_id] = next_chain
    return {
        "working_state": working_state,
        "roll_input": roll_input,
        "event": event,
        "adaptability_rerolls": next_chains,
        "new_roll_id": new_roll_id,
        "original_experiences": experiences,
        "original_modifiers": original_draft.get("modifiers", []),
    }


def attach_adaptability_notice(player_card: dict, draft: dict, result: dict, static_sheet: dict, actor_state: dict) -> dict:
    if (
        not isinstance(player_card, dict)
        or not isinstance(draft, dict)
        or not isinstance(result, dict)
        or result.get("success") is not False
        or not draft.get("experiences")
        or not has_adaptability(static_sheet)
        or actor_state.get("stress", 0) >= actor_state.get("stress_max", 0)
    ):
        return player_card
    data = player_card.setdefault("data", {})
    if isinstance(data, dict):
        data["pending_notice"] = "你使用经历的检定失败了。可选择使用人类传承「随机应变」：标记 1 压力并重掷；经历的 Hope 成本不会重复支付。"
    return player_card


def has_volatile_magic(static_sheet: dict) -> bool:
    feature = static_sheet.get("hope_feature", {})
    return isinstance(feature, dict) and (
        feature.get("english_name") == "Volatile Magic" or feature.get("name") == "无常魔法"
    )



def resolve_healing(
    hp_marked: int, hp_max: int, rolled_amount: int, source: str,
    request_id: str, sequence: int, resource_path: str,
) -> dict:
    if not isinstance(hp_marked, int) or isinstance(hp_marked, bool) or not 0 <= hp_marked <= hp_max:
        raise ValueError("Current HP marks are outside their valid range")
    if hp_marked == 0:
        raise ValueError("No marked HP is available to heal")
    if not isinstance(rolled_amount, int) or isinstance(rolled_amount, bool) or rolled_amount < 1:
        raise ValueError("Healing roll must be a positive integer")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("Healing requires a source")
    actual_healing = min(rolled_amount, hp_marked)
    return {
        "event_id": request_id,
        "event_type": "HEALING_APPLIED",
        "sequence": sequence,
        "resource_path": resource_path,
        "source": source.strip(),
        "rolled_healing": rolled_amount,
        "actual_healing": actual_healing,
        "hp_marked_before": hp_marked,
        "hp_marked_delta": -actual_healing,
        "hp_marked_after": hp_marked - actual_healing,
        "visibility": "player",
        "status": "committed",
    }


def resolve_character_resource_adjustment(
    current: int, delta: int, max_value: int, reason: str, request_id: str,
    sequence: int, resource_path: str,
) -> dict:
    if not isinstance(current, int) or isinstance(current, bool) or not 0 <= current <= max_value:
        raise ValueError("Current character resource is outside its valid range")
    if not isinstance(delta, int) or isinstance(delta, bool) or delta == 0:
        raise ValueError("Character resource delta must be a non-zero integer")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("Character resource adjustment requires a reason")
    requested_after = current + delta
    if requested_after < 0:
        raise ValueError("Insufficient character resource for this cost")
    after = min(max_value, requested_after)
    actual_delta = after - current
    return {
        "event_id": request_id,
        "event_type": "CHARACTER_RESOURCE_ADJUSTED",
        "sequence": sequence,
        "resource_path": resource_path,
        "before": current,
        "requested_delta": delta,
        "delta": actual_delta,
        "after": after,
        "reason": reason.strip(),
        "visibility": "player",
        "status": "committed",
    }


def build_volatile_magic_plan(saved: dict, source_damage_id: str, die_indices: list, request_id: str) -> dict:
    state = saved.get("runtime_state", {})
    snapshot = state.get("runtime_snapshot", {})
    damage_drafts = snapshot.get("damage_drafts", {})
    damage_results = snapshot.get("damage_results", {})
    original_draft = damage_drafts.get(source_damage_id)
    original_result = damage_results.get(source_damage_id)
    if not isinstance(original_draft, dict) or not isinstance(original_result, dict):
        raise ValueError("Unknown damage roll for Volatile Magic")
    if saved.get("last_operation") != "roll_damage":
        raise RuntimeError("VOLATILE_MAGIC_WINDOW_CLOSED: damage is no longer awaiting this choice")
    last_card = saved.get("last_player_card", {})
    if last_card.get("data", {}).get("damage_id") != source_damage_id:
        raise RuntimeError("VOLATILE_MAGIC_WINDOW_CLOSED: another damage card is now active")
    if original_result.get("status") != "resolved" or original_result.get("application_status") != "pending":
        raise ValueError("Volatile Magic can only be used before damage is applied")
    if original_result.get("damage_type") != "magic":
        raise ValueError("Volatile Magic only applies to magic damage")
    if original_result.get("volatile_magic_reroll_of"):
        raise ValueError("Volatile Magic has already been used on this damage roll")

    attack_roll_id = original_result.get("attack_roll_id") or original_draft.get("attack_roll_id")
    attack_draft = snapshot.get("drafts", {}).get(attack_roll_id)
    if not isinstance(attack_draft, dict):
        raise ValueError("Volatile Magic requires a player attack or spellcast damage roll")
    actor_id = attack_draft.get("actor_id")
    binding_entry = saved.get("binding", {}).get("character_bindings", {}).get(actor_id, {})
    static_sheet = binding_entry.get("static_sheet", {})
    if not has_volatile_magic(static_sheet):
        raise ValueError("The bound character does not have Volatile Magic")

    actor = state.get("characters", {}).get(actor_id)
    if not isinstance(actor, dict) or actor.get("hope", 0) < 3:
        raise ValueError("Volatile Magic requires 3 available Hope")
    if not isinstance(die_indices, list) or not die_indices:
        raise ValueError("Select at least one damage die to reroll")

    groups = original_result.get("groups", [])
    selected = {}
    seen = set()
    for item in die_indices:
        if not isinstance(item, dict):
            raise ValueError("Each selected die must specify group and die indices")
        group_index, die_index = item.get("group"), item.get("die")
        if (
            not isinstance(group_index, int) or isinstance(group_index, bool)
            or not isinstance(die_index, int) or isinstance(die_index, bool)
            or group_index < 0 or group_index >= len(groups)
        ):
            raise ValueError("Invalid damage die selection")
        dice = groups[group_index].get("dice", [])
        if die_index < 0 or die_index >= len(dice) or (group_index, die_index) in seen:
            raise ValueError("Invalid or duplicate damage die selection")
        seen.add((group_index, die_index))
        selected.setdefault(group_index, []).append(die_index)

    selected_groups = []
    mapping = []
    for group_index in sorted(selected):
        group = groups[group_index]
        die_list = sorted(selected[group_index])
        selected_groups.append({
            "count": len(die_list),
            "sides": group["sides"],
            "source": group.get("source", "Damage"),
        })
        mapping.append({"group": group_index, "die_indices": die_list})

    new_damage_id = f"{source_damage_id}-volatile-r{saved['revision'] + 1}"
    working_state = deepcopy(state)
    before_hope = working_state["characters"][actor_id]["hope"]
    working_state["characters"][actor_id]["hope"] -= 3
    event = {
        "event_id": f"volatile-magic:{request_id}",
        "event_type": "VOLATILE_MAGIC_REROLL",
        "actor_id": actor_id,
        "source_damage_id": source_damage_id,
        "replacement_damage_id": new_damage_id,
        "before": {"hope": before_hope},
        "delta": {"hope": -3},
        "after": {"hope": working_state["characters"][actor_id]["hope"]},
        "die_indices": [{"group": g, "die": d} for g, ds in selected.items() for d in sorted(ds)],
        "reason": "术士希望特性「无常魔法」：花费 3 Hope 重掷所选魔法伤害骰",
        "visibility": "player",
        "status": "committed",
    }
    prepare_input = {
        "attack_roll_id": attack_roll_id,
        "target_id": original_result["target_id"],
        "damage_id": new_damage_id,
        "dice_groups": selected_groups,
        "flat_modifier": 0,
        "damage_type": "magic",
    }
    return {
        "working_state": working_state,
        "prepare_input": prepare_input,
        "mapping": mapping,
        "event": event,
        "actor_id": actor_id,
        "source_damage_id": source_damage_id,
        "new_damage_id": new_damage_id,
        "original_draft": deepcopy(original_draft),
        "original_result": deepcopy(original_result),
    }


def combine_volatile_magic_result(original_result: dict, selected_result: dict, mapping: list, new_damage_id: str) -> dict:
    combined = deepcopy(original_result)
    groups = deepcopy(original_result["groups"])
    selected_groups = selected_result["groups"]
    for selected_group_index, map_item in enumerate(mapping):
        original_group = groups[map_item["group"]]
        new_values = selected_groups[selected_group_index]["dice"]
        for selected_die_index, original_die_index in enumerate(map_item["die_indices"]):
            original_group["dice"][original_die_index] = new_values[selected_die_index]
        original_group["subtotal"] = sum(original_group["dice"])
    dice_total = sum(sum(group["dice"]) for group in groups)
    critical_bonus = sum(group["maximum"] for group in groups) if original_result.get("critical") else 0
    flat_modifier = original_result.get("flat_modifier", 0)
    combined.update({
        "damage_id": new_damage_id,
        "groups": groups,
        "dice_total": dice_total,
        "flat_modifier": flat_modifier,
        "critical_bonus": critical_bonus,
        "total": dice_total + flat_modifier + critical_bonus,
        "formula": f"{dice_total} + {flat_modifier} + {critical_bonus}",
        "status": "resolved",
        "application_status": "pending",
        "volatile_magic_reroll_of": original_result["damage_id"],
    })
    return combined


def attach_volatile_magic_notice(player_card: dict, damage_draft: dict, damage_result: dict, static_sheet: dict, actor_state: dict) -> dict:
    if (
        not isinstance(player_card, dict)
        or not isinstance(damage_draft, dict)
        or not isinstance(damage_result, dict)
        or damage_result.get("status") != "resolved"
        or damage_result.get("application_status") != "pending"
        or damage_result.get("damage_type") != "magic"
        or damage_result.get("volatile_magic_reroll_of")
        or not has_volatile_magic(static_sheet)
        or actor_state.get("hope", 0) < 3
    ):
        return player_card
    data = player_card.setdefault("data", {})
    if isinstance(data, dict):
        data["pending_notice"] = "你可以花费 3 Hope 使用「无常魔法」，重掷任意数量的魔法伤害骰；选择骰组与骰序号，或直接应用当前伤害。"
    return player_card

def validate_production_request(request: dict) -> None:
    """Reject test-only dice injection at the trusted production boundary."""
    if request.get("operation") == "healthcheck":
        return
    if request.get("test_mode") is True:
        raise ValueError("Production Bridge rejects test_mode; injected dice are test-only")
    supplied = request.get("input", {})
    if not isinstance(supplied, dict):
        raise ValueError("request.input must be an object")
    injected_keys = {"dice", "d20", "extra_d20", "hope_die", "fear_die", "gm_fear_die"}
    forbidden = injected_keys.intersection(supplied)
    if forbidden:
        raise ValueError(
            "Production Bridge rejects injected dice fields: " + ", ".join(sorted(forbidden))
        )


def main() -> int:
    request = read_json(REQUEST)
    validate_production_request(request)
    if not STATE.exists():
        raise RuntimeError("Persistent state file is missing")
    saved = read_json(STATE)
    operation = request.get("operation")
    request_id = request.get("request_id")
    request_fingerprint = hashlib.sha256(
        json.dumps(request, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    # Health checks are read-only and do not require a bound campaign.
    if operation == "healthcheck":
        result = subprocess.run(
            [sys.executable, str(CLI)], input=json.dumps(request),
            text=True, capture_output=True, check=False,
        )
        sys.stdout.write(result.stdout)
        if result.stderr:
            sys.stderr.write(result.stderr)
        return result.returncode

    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("request_id is required")
    processed = saved.get("processed_requests", {})
    if request_id in processed:
        # A retried delivery must never execute a roll twice, even after later turns.
        previous = processed[request_id]
        previous_fingerprint = previous.get("request_fingerprint")
        if previous_fingerprint is not None and previous_fingerprint != request_fingerprint:
            raise ValueError("request_id was already used with a different request payload")
        print(json.dumps({
            "ok": True, "duplicate": True, "request_id": request_id,
            "revision": previous["revision"],
            "operation": previous["operation"],
            "player_card": previous.get("player_card"),
            "host_events": previous.get("host_events", []),
            "character_status": previous.get("character_status"),
            "campaign_id": previous.get("campaign_id"),
            "archive_ref": previous.get("archive_ref"),
        }, ensure_ascii=False, sort_keys=True))
        return 0

    if operation == "read_status":
        if not saved.get("bound") or not isinstance(saved.get("binding"), dict):
            print(json.dumps({
                "ok": True, "operation": "read_status", "campaign_bound": False,
                "revision": saved["revision"], "character_status": None,
                "last_archived_campaign": saved.get("last_archived_campaign"),
            "adaptability_rerolls": saved.get("adaptability_rerolls", {}),
            }, ensure_ascii=False, sort_keys=True))
            return 0
        status = build_character_status(saved["binding"], saved["runtime_state"], saved["revision"])
        print(json.dumps({
            "ok": True, "operation": "read_status", "campaign_bound": True,
            "revision": saved["revision"],
            "character_status": status,
        }, ensure_ascii=False, sort_keys=True))
        return 0

    expected = request.get("expected_revision")
    if not isinstance(expected, int) or isinstance(expected, bool):
        raise ValueError("expected_revision integer is required")
    if expected != saved["revision"]:
        raise RuntimeError(
            f"STATE_CONFLICT: expected revision {expected}, current revision {saved['revision']}"
        )

    if operation == "migrate_character_binding":
        next_saved, migration_response = migrate_character_binding(saved, request, request_fingerprint)
        write_atomic(STATE, next_saved)
        print(json.dumps(migration_response, ensure_ascii=False, sort_keys=True))
        return 0

    if operation == "close_campaign":
        if not saved.get("bound") or not isinstance(saved.get("binding"), dict):
            raise RuntimeError("CAMPAIGN_NOT_BOUND: there is no active campaign to close")
        if request.get("confirm_close") is not True:
            raise ValueError("close_campaign requires confirm_close=true")
        active_campaign_id = saved["binding"]["campaign_id"]
        requested_campaign_id = _nonempty_string(request.get("campaign_id"), "campaign_id")
        if requested_campaign_id != active_campaign_id:
            raise RuntimeError("CAMPAIGN_ID_MISMATCH: close request does not match the active campaign")
        safe_slug = re.sub(r"[^A-Za-z0-9._-]+", "-", active_campaign_id).strip(".-")[:48] or "campaign"
        campaign_hash = hashlib.sha256(active_campaign_id.encode("utf-8")).hexdigest()[:12]
        archive_ref = f"TRPG/Daggerheart_Runtime_Bridge/archives/{safe_slug}-{campaign_hash}.json"
        archive_path = BRIDGE / "archives" / f"{safe_slug}-{campaign_hash}.json"
        if archive_path.exists():
            raise RuntimeError("CAMPAIGN_ARCHIVE_EXISTS: refusing to overwrite an existing campaign archive")
        next_revision = saved["revision"] + 1
        close_record = {
            "request_fingerprint": request_fingerprint,
            "revision": next_revision,
            "operation": operation,
            "campaign_id": active_campaign_id,
            "archive_ref": archive_ref,
            "player_card": None,
            "host_events": [],
            "character_status": None,
        }
        archived_requests = dict(saved.get("processed_requests", {}))
        archived_requests[request_id] = close_record
        archived_state = {**saved, "processed_requests": dict(list(archived_requests.items())[-100:])}
        archive_document = {
            "schema": "daggerheart-campaign-archive",
            "schema_version": 1,
            "campaign_id": active_campaign_id,
            "campaign_name": saved["binding"].get("campaign_name"),
            "archived_at_revision": saved["revision"],
            "closed_at_revision": next_revision,
            "close_request_id": request_id,
            "archive_ref": archive_ref,
            "campaign_state": archived_state,
        }
        write_atomic(archive_path, archive_document)
        processed[request_id] = close_record
        processed = dict(list(processed.items())[-100:])
        next_saved = {
            "schema": "daggerheart-private-campaign-state",
            "schema_version": 1,
            "revision": next_revision,
            "bound": False,
            "binding": None,
            "runtime_state": None,
            "last_request_id": request_id,
            "last_operation": operation,
            "last_player_card": None,
            "last_host_events": [],
            "last_character_status": None,
            "last_archived_campaign": {
                "campaign_id": active_campaign_id,
                "campaign_name": saved["binding"].get("campaign_name"),
                "archive_ref": archive_ref,
                "closed_at_revision": next_revision,
            },
            "processed_requests": processed,
        }
        write_atomic(STATE, next_saved)
        print(json.dumps({
            "ok": True, "request_id": request_id, "operation": operation,
            "campaign_id": active_campaign_id, "archive_ref": archive_ref,
            "revision": next_revision, "campaign_bound": False,
            "duplicate": False,
        }, ensure_ascii=False, sort_keys=True))
        return 0

    if operation == "bind_campaign":
        if saved.get("bound"):
            raise RuntimeError("CAMPAIGN_ALREADY_BOUND: close or explicitly replace the active campaign before binding another")
        initial = request.get("state")
        if not isinstance(initial, dict):
            raise ValueError("bind_campaign requires the complete initial state")
        binding = validate_campaign_binding(request.get("binding"), initial)
        characters = initial.get("characters", {})
        targets = initial.get("damage_targets", {})
        gm = initial.get("gm", {})
        if not isinstance(gm, dict) or not isinstance(gm.get("fear"), int) or isinstance(gm.get("fear"), bool):
            raise ValueError("Initial state requires integer gm.fear")
        for character_id, character in characters.items():
            if not isinstance(character, dict):
                raise ValueError(f"Initial character state for {character_id} must be an object")
            for field in ("hope", "stress", "stress_max"):
                if not isinstance(character.get(field), int) or isinstance(character.get(field), bool):
                    raise ValueError(f"Initial character {character_id} requires integer {field}")
            target = targets[character_id]
            for field in ("hp_marked", "hp_max", "armor_slots", "armor_slots_marked", "major_threshold", "severe_threshold"):
                if not isinstance(target.get(field), int) or isinstance(target.get(field), bool):
                    raise ValueError(f"Initial PC target {character_id} requires integer {field}")
        next_revision = saved["revision"] + 1
        initial_state = {**initial, "runtime_snapshot": initial.get("runtime_snapshot")}
        character_status = build_character_status(binding, initial_state, next_revision)
        processed[request_id] = {
            "request_fingerprint": request_fingerprint,
            "revision": next_revision,
            "operation": operation,
            "player_card": None,
            "host_events": [],
            "character_status": character_status,
        }
        processed = dict(list(processed.items())[-100:])
        next_saved = {
            "schema": "daggerheart-private-campaign-state",
            "schema_version": 1,
            "revision": next_revision,
            "bound": True,
            "binding": binding,
            "runtime_state": initial_state,
            "last_request_id": request_id,
            "last_operation": operation,
            "last_player_card": None,
            "last_host_events": [],
            "last_character_status": character_status,
            "last_archived_campaign": saved.get("last_archived_campaign"),
            "processed_requests": processed,
        }
        write_atomic(STATE, next_saved)
        print(json.dumps({
            "ok": True, "request_id": request_id, "operation": operation,
            "revision": next_revision, "campaign_bound": True,
            "character_status": character_status, "duplicate": False,
        }, ensure_ascii=False, sort_keys=True))
        return 0

    if operation == "adjust_gm_fear":
        if not saved.get("bound") or not isinstance(saved.get("binding"), dict):
            raise RuntimeError("CAMPAIGN_NOT_BOUND: cannot adjust Fear without an active campaign")
        gm_state = saved["runtime_state"].get("gm", {})
        next_revision = saved["revision"] + 1
        event = resolve_gm_fear_adjustment(
            gm_state.get("fear"), request.get("delta"), request.get("reason"),
            request_id, next_revision,
        )
        next_runtime_state = {
            **saved["runtime_state"],
            "gm": {**gm_state, "fear": event["after"]},
        }
        character_status = build_character_status(saved["binding"], next_runtime_state, next_revision)
        processed[request_id] = {
            "request_fingerprint": request_fingerprint,
            "revision": next_revision,
            "operation": operation,
            "player_card": None,
            "host_events": [event],
            "character_status": character_status,
        }
        processed = dict(list(processed.items())[-100:])
        next_saved = {
            "schema": "daggerheart-private-campaign-state",
            "schema_version": 1,
            "revision": next_revision,
            "bound": True,
            "binding": saved["binding"],
            "runtime_state": next_runtime_state,
            "last_request_id": request_id,
            "last_operation": operation,
            "last_player_card": None,
            "last_host_events": [event],
            "last_character_status": character_status,
            "last_archived_campaign": saved.get("last_archived_campaign"),
            "processed_requests": processed,
        }
        write_atomic(STATE, next_saved)
        print(json.dumps({
            "ok": True,
            "request_id": request_id,
            "operation": operation,
            "revision": next_revision,
            "resource_change": event,
            "character_status": character_status,
            "duplicate": False,
        }, ensure_ascii=False, sort_keys=True))
        return 0


    if operation == "roll_healing":
        if not saved.get("bound") or not isinstance(saved.get("binding"), dict):
            raise RuntimeError("CAMPAIGN_NOT_BOUND: cannot heal without an active campaign")
        args = request.get("input", {})
        character_id = args.get("character_id", "cangfa")
        if character_id not in saved["binding"].get("character_bindings", {}):
            raise ValueError("Healing target is not a bound player character")
        target = saved["runtime_state"].get("damage_targets", {}).get(character_id)
        if not isinstance(target, dict):
            raise ValueError("Healing target state is missing")
        character_state = saved["runtime_state"].get("characters", {}).get(character_id, {})
        if character_state.get("death_status", "alive") in {"awaiting_death_move", "blaze_of_glory_pending", "dead"}:
            raise ValueError("A character must resolve their Death Move before healing")
        die_sides = args.get("die_sides", 4)
        if not isinstance(die_sides, int) or isinstance(die_sides, bool) or not 2 <= die_sides <= 20:
            raise ValueError("Healing die_sides must be an integer from 2 to 20")
        rolled_amount = secrets.randbelow(die_sides) + 1
        event = resolve_healing(
            target.get("hp_marked", 0), target.get("hp_max", 0), rolled_amount,
            args.get("source"), request_id, saved["revision"] + 1,
            f"runtime_state.damage_targets.{character_id}.hp_marked",
        )
        next_state = deepcopy(saved["runtime_state"])
        next_state["damage_targets"][character_id]["hp_marked"] = event["hp_marked_after"]
        host_events = [event]
        character = next_state.get("characters", {}).get(character_id, {})
        if event["actual_healing"] > 0 and character.get("death_status") == "unconscious":
            character["death_status"] = "alive"
            host_events.append({
                "event_id": f"{request_id}:wake",
                "event_type": "death_move_wake",
                "character_id": character_id,
                "source": "healing",
                "death_status": "alive",
                "status": "committed",
            })
        next_revision = saved["revision"] + 1
        character_status = build_character_status(saved["binding"], next_state, next_revision)
        player_card = {
            "component": "DaggerheartHealingCard",
            "data": {
                "source": event["source"],
                "die": f"1d{die_sides}",
                "rolled_healing": rolled_amount,
                "actual_healing": event["actual_healing"],
                "hp_marked_before": event["hp_marked_before"],
                "hp_marked_after": event["hp_marked_after"],
                "pending_notice": "治疗已结算；请同步消耗对应物品数量。",
            },
        }
        processed[request_id] = {
            "request_fingerprint": request_fingerprint,
            "revision": next_revision,
            "operation": operation,
            "player_card": player_card,
            "host_events": host_events,
            "character_status": character_status,
        }
        processed = dict(list(processed.items())[-100:])
        next_saved = {
            "schema": "daggerheart-private-campaign-state",
            "schema_version": 1,
            "revision": next_revision,
            "bound": True,
            "binding": saved["binding"],
            "runtime_state": next_state,
            "last_request_id": request_id,
            "last_operation": operation,
            "last_player_card": player_card,
            "last_host_events": host_events,
            "last_character_status": character_status,
            "last_archived_campaign": saved.get("last_archived_campaign"),
            "adaptability_rerolls": saved.get("adaptability_rerolls", {}),
            "processed_requests": processed,
        }
        write_atomic(STATE, next_saved)
        print(json.dumps({
            "ok": True, "request_id": request_id, "operation": operation,
            "revision": next_revision, "player_card": player_card,
            "host_events": host_events, "character_status": character_status,
            "duplicate": False,
        }, ensure_ascii=False, sort_keys=True))
        return 0

    if operation == "adaptability_reroll":
        if not saved.get("bound") or not isinstance(saved.get("binding"), dict):
            raise RuntimeError("CAMPAIGN_NOT_BOUND: cannot use Adaptability without an active campaign")
        source_roll_id = request.get("input", {}).get("source_roll_id")
        if not isinstance(source_roll_id, str) or not source_roll_id:
            raise ValueError("input.source_roll_id is required for Adaptability")
        plan = build_adaptability_reroll_plan(saved, source_roll_id, request_id)
        cli_request = {
            "schema": "daggerheart-chat-runtime-request",
            "schema_version": 1,
            "request_id": f"{request_id}:replacement",
            "operation": "quick_roll",
            "input": plan["roll_input"],
            "state": plan["working_state"],
        }
        completed = subprocess.run(
            [sys.executable, str(CLI)],
            input=json.dumps(cli_request, ensure_ascii=False),
            text=True,
            capture_output=True,
            timeout=120,
        )
        if completed.returncode != 0:
            print(completed.stderr or completed.stdout, file=sys.stderr)
            return completed.returncode
        response = json.loads(completed.stdout)
        if response.get("ok") is not True:
            print(json.dumps(response, ensure_ascii=False, sort_keys=True))
            return 1
        runtime_snapshot = response["runtime_snapshot"]
        new_result = runtime_snapshot.get("results", {}).get(plan["new_roll_id"])
        if isinstance(new_result, dict):
            new_result["experiences"] = plan["original_experiences"]
            new_result["experience_hope_cost"] = 0
            new_result["adaptability_reroll_of"] = source_roll_id
            breakdown = new_result.get("modifier_breakdown")
            if isinstance(breakdown, dict):
                breakdown["experiences"] = plan["original_experiences"]
                breakdown["other_modifiers"] = plan["original_modifiers"]
        player_card = response.get("player_card")
        if isinstance(player_card, dict):
            data = player_card.setdefault("data", {})
            if isinstance(data, dict):
                data["pending_notice"] = "已使用人类传承「随机应变」：标记 1 压力并以本次重掷替代上一结果；经历的 Hope 成本不重复支付。"
                data["experiences"] = plan["original_experiences"]
        host_events = [plan["event"]] + response.get("host_events", [])
        next_revision = saved["revision"] + 1
        character_status = build_character_status(saved["binding"], response["state"], next_revision)
        processed[request_id] = {
            "request_fingerprint": request_fingerprint,
            "revision": next_revision,
            "operation": operation,
            "player_card": player_card,
            "host_events": host_events,
            "character_status": character_status,
        }
        processed = dict(list(processed.items())[-100:])
        next_saved = {
            "schema": "daggerheart-private-campaign-state",
            "schema_version": 1,
            "revision": next_revision,
            "bound": True,
            "binding": saved["binding"],
            "runtime_state": {**response["state"], "runtime_snapshot": runtime_snapshot},
            "last_request_id": request_id,
            "last_operation": operation,
            "last_player_card": player_card,
            "last_host_events": host_events,
            "last_character_status": character_status,
            "last_archived_campaign": saved.get("last_archived_campaign"),
            "adaptability_rerolls": plan["adaptability_rerolls"],
            "processed_requests": processed,
        }
        write_atomic(STATE, next_saved)
        print(json.dumps({
            "ok": True,
            "request_id": request_id,
            "operation": operation,
            "source_roll_id": source_roll_id,
            "replacement_roll_id": plan["new_roll_id"],
            "revision": next_revision,
            "player_card": player_card,
            "host_events": host_events,
            "character_status": character_status,
            "duplicate": False,
        }, ensure_ascii=False, sort_keys=True))
        return 0

    if operation == "adjust_character_resource":
        if not saved.get("bound") or not isinstance(saved.get("binding"), dict):
            raise RuntimeError("CAMPAIGN_NOT_BOUND: cannot adjust a character resource without an active campaign")
        args = request.get("input", {})
        character_id = args.get("character_id", "cangfa")
        resource = args.get("resource")
        if resource not in {"hope", "stress"}:
            raise ValueError("resource must be 'hope' or 'stress'")
        if character_id not in saved["binding"].get("character_bindings", {}):
            raise ValueError("Character is not bound to this campaign")
        actor = saved["runtime_state"].get("characters", {}).get(character_id)
        if not isinstance(actor, dict):
            raise ValueError("Bound character resource state is missing")
        maximum = actor.get("hope_max", 6) if resource == "hope" else actor.get("stress_max", 0)
        delta = args.get("delta")
        if resource == "stress":
            if not isinstance(delta, int) or isinstance(delta, bool) or delta == 0:
                raise ValueError("Character resource delta must be a non-zero integer")
            if not isinstance(args.get("reason"), str) or not args["reason"].strip():
                raise ValueError("Character resource adjustment requires a reason")
            current = actor.get("stress", 0)
            target = saved["runtime_state"].get("damage_targets", {}).get(character_id)
            if not isinstance(current, int) or isinstance(current, bool) or not 0 <= current <= maximum:
                raise ValueError("Current Stress is outside its valid range")
            if not isinstance(target, dict):
                raise ValueError("Character HP target state is missing")
            before_stress = current
            before_hp = target.get("hp_marked", 0)
            hp_max = target.get("hp_max", 0)
            if not isinstance(before_hp, int) or isinstance(before_hp, bool) or not isinstance(hp_max, int) or isinstance(hp_max, bool) or not 0 <= before_hp <= hp_max:
                raise ValueError("Current HP marks are outside their valid range")
            if delta > 0:
                if actor.get("death_status", "alive") != "alive":
                    raise ValueError("Character cannot mark Stress while not alive")
                stress_delta = min(delta, maximum - current)
                overflow = delta - stress_delta
                hp_delta = min(overflow, hp_max - before_hp)
            else:
                if current + delta < 0:
                    raise ValueError("Insufficient Stress to clear the requested amount")
                stress_delta = delta
                hp_delta = 0
            after_stress = current + stress_delta
            after_hp = before_hp + hp_delta
            death_move_required = after_hp == hp_max and before_hp < hp_max
            event = {
                "event_id": request_id,
                "event_type": "CHARACTER_RESOURCE_ADJUSTED",
                "sequence": saved["revision"] + 1,
                "resource_path": f"runtime_state.characters.{character_id}.stress",
                "resource_deltas": {
                    f"runtime_state.characters.{character_id}.stress": stress_delta,
                    **({f"runtime_state.damage_targets.{character_id}.hp_marked": hp_delta} if hp_delta else {}),
                },
                "before": current, "requested_delta": delta,
                "delta": stress_delta, "after": after_stress,
                "hp_marked_before": before_hp, "hp_marked_instead": hp_delta,
                "hp_marked_after": after_hp,
                "death_move_required": death_move_required,
                "reason": args["reason"].strip(), "visibility": "player", "status": "committed",
            }
            next_state = deepcopy(saved["runtime_state"])
            next_state["characters"][character_id]["stress"] = after_stress
            next_state["characters"][character_id]["vulnerable"] = after_stress == maximum
            next_state["damage_targets"][character_id]["hp_marked"] = after_hp
            if event["death_move_required"]:
                next_state["characters"][character_id]["death_status"] = "awaiting_death_move"
        else:
            event = resolve_character_resource_adjustment(
                actor.get(resource), delta, maximum, args.get("reason"),
                request_id, saved["revision"] + 1,
                f"runtime_state.characters.{character_id}.{resource}",
            )
            next_state = deepcopy(saved["runtime_state"])
            next_state["characters"][character_id][resource] = event["after"]
        next_revision = saved["revision"] + 1
        character_status = build_character_status(saved["binding"], next_state, next_revision)
        host_events = [event]
        processed[request_id] = {
            "request_fingerprint": request_fingerprint,
            "revision": next_revision,
            "operation": operation,
            "player_card": None,
            "host_events": host_events,
            "character_status": character_status,
        }
        processed = dict(list(processed.items())[-100:])
        next_saved = {
            "schema": "daggerheart-private-campaign-state",
            "schema_version": 1,
            "revision": next_revision,
            "bound": True,
            "binding": saved["binding"],
            "runtime_state": next_state,
            "last_request_id": request_id,
            "last_operation": operation,
            "last_player_card": None,
            "last_host_events": host_events,
            "last_character_status": character_status,
            "last_archived_campaign": saved.get("last_archived_campaign"),
            "adaptability_rerolls": saved.get("adaptability_rerolls", {}),
            "processed_requests": processed,
        }
        write_atomic(STATE, next_saved)
        print(json.dumps({
            "ok": True, "request_id": request_id, "operation": operation,
            "revision": next_revision, "resource_change": event,
            "character_status": character_status, "duplicate": False,
        }, ensure_ascii=False, sort_keys=True))
        return 0

    if operation == "volatile_magic_reroll":
        if not saved.get("bound") or not isinstance(saved.get("binding"), dict):
            raise RuntimeError("CAMPAIGN_NOT_BOUND: cannot use Volatile Magic without an active campaign")
        args = request.get("input", {})
        source_damage_id = args.get("damage_id")
        plan = build_volatile_magic_plan(saved, source_damage_id, args.get("die_indices"), request_id)
        prepare_request = {
            "schema": "daggerheart-chat-runtime-request",
            "schema_version": 1,
            "request_id": f"{request_id}:prepare",
            "operation": "prepare_damage",
            "input": plan["prepare_input"],
            "state": plan["working_state"],
        }
        prepared = subprocess.run(
            [sys.executable, str(CLI)],
            input=json.dumps(prepare_request, ensure_ascii=False),
            text=True, capture_output=True, timeout=120,
        )
        if prepared.returncode != 0:
            print(prepared.stderr or prepared.stdout, file=sys.stderr)
            return prepared.returncode
        prepare_response = json.loads(prepared.stdout)
        if prepare_response.get("ok") is not True:
            print(json.dumps(prepare_response, ensure_ascii=False, sort_keys=True))
            return 1
        roll_request = {
            "schema": "daggerheart-chat-runtime-request",
            "schema_version": 1,
            "request_id": f"{request_id}:roll",
            "operation": "roll_damage",
            "input": {"damage_id": plan["new_damage_id"]},
            "state": {**prepare_response["state"], "runtime_snapshot": prepare_response["runtime_snapshot"]},
        }
        rolled = subprocess.run(
            [sys.executable, str(CLI)],
            input=json.dumps(roll_request, ensure_ascii=False),
            text=True, capture_output=True, timeout=120,
        )
        if rolled.returncode != 0:
            print(rolled.stderr or rolled.stdout, file=sys.stderr)
            return rolled.returncode
        response = json.loads(rolled.stdout)
        if response.get("ok") is not True:
            print(json.dumps(response, ensure_ascii=False, sort_keys=True))
            return 1
        runtime_snapshot = response["runtime_snapshot"]
        old_result = runtime_snapshot["damage_results"][source_damage_id]
        old_result["status"] = "superseded"
        old_result["application_status"] = "superseded"
        old_result["superseded_by"] = plan["new_damage_id"]
        old_draft = runtime_snapshot["damage_drafts"][source_damage_id]
        old_draft["status"] = "superseded"
        selected_result = runtime_snapshot["damage_results"][plan["new_damage_id"]]
        combined_result = combine_volatile_magic_result(
            plan["original_result"], selected_result, plan["mapping"], plan["new_damage_id"]
        )
        runtime_snapshot["damage_results"][plan["new_damage_id"]] = combined_result
        new_draft = runtime_snapshot["damage_drafts"][plan["new_damage_id"]]
        for field in ("attack_roll_id", "target_id", "dice_groups", "flat_modifier", "damage_type", "critical"):
            if field in plan["original_draft"]:
                new_draft[field] = deepcopy(plan["original_draft"][field])
        new_draft["status"] = "rolled"
        player_card = response.get("player_card")
        if isinstance(player_card, dict):
            player_card["data"] = deepcopy(combined_result)
            player_card["data"]["pending_notice"] = "无常魔法已生效：已支付 3 Hope；这是替代后的最终伤害，接下来可以应用护甲与伤害。"
        host_events = [plan["event"]]
        next_revision = saved["revision"] + 1
        character_status = build_character_status(saved["binding"], response["state"], next_revision)
        processed[request_id] = {
            "request_fingerprint": request_fingerprint,
            "revision": next_revision,
            "operation": operation,
            "player_card": player_card,
            "host_events": host_events,
            "character_status": character_status,
        }
        processed = dict(list(processed.items())[-100:])
        next_saved = {
            "schema": "daggerheart-private-campaign-state",
            "schema_version": 1,
            "revision": next_revision,
            "bound": True,
            "binding": saved["binding"],
            "runtime_state": {**response["state"], "runtime_snapshot": runtime_snapshot},
            "last_request_id": request_id,
            "last_operation": operation,
            "last_player_card": player_card,
            "last_host_events": host_events,
            "last_character_status": character_status,
            "last_archived_campaign": saved.get("last_archived_campaign"),
            "adaptability_rerolls": saved.get("adaptability_rerolls", {}),
            "processed_requests": processed,
        }
        write_atomic(STATE, next_saved)
        print(json.dumps({
            "ok": True, "request_id": request_id, "operation": operation,
            "source_damage_id": source_damage_id,
            "replacement_damage_id": plan["new_damage_id"],
            "revision": next_revision, "player_card": player_card,
            "host_events": host_events, "character_status": character_status,
            "duplicate": False,
        }, ensure_ascii=False, sort_keys=True))
        return 0

    if saved.get("bound"):
        if "state" in request or "binding" in request:
            raise ValueError("Do not submit state or binding after campaign binding; persisted campaign data is authoritative")
        binding = saved.get("binding")
        if not isinstance(binding, dict):
            raise RuntimeError("BOUND_STATE_MISSING_BINDING: campaign identity / sheet binding is missing")
        request["state"] = saved["runtime_state"]
        enrich_request_from_binding(request, binding)
    else:
        raise RuntimeError("CAMPAIGN_NOT_BOUND: run the explicit bind_campaign start step before any game operation")

    result = subprocess.run(
        [sys.executable, str(CLI)], input=json.dumps(request),
        text=True, capture_output=True, check=False,
    )
    if result.stderr:
        sys.stderr.write(result.stderr)
    try:
        response = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Runtime CLI returned invalid JSON") from exc
    if result.returncode != 0 or not response.get("ok"):
        print(json.dumps(response, ensure_ascii=False, sort_keys=True))
        return result.returncode or 1

    if operation == "roll_damage":
        damage_id = request.get("input", {}).get("damage_id")
        snapshot = response.get("runtime_snapshot", {})
        damage_draft = snapshot.get("damage_drafts", {}).get(damage_id)
        damage_result = snapshot.get("damage_results", {}).get(damage_id)
        attack_id = damage_result.get("attack_roll_id") if isinstance(damage_result, dict) else None
        attack_draft = snapshot.get("drafts", {}).get(attack_id)
        actor_id = attack_draft.get("actor_id") if isinstance(attack_draft, dict) else None
        static_sheet = binding.get("character_bindings", {}).get(actor_id, {}).get("static_sheet", {})
        actor_state = response.get("state", {}).get("characters", {}).get(actor_id, {})
        response["player_card"] = attach_volatile_magic_notice(
            response.get("player_card"), damage_draft, damage_result, static_sheet, actor_state
        )

    if operation == "confirm_roll":
        roll_id = request.get("input", {}).get("roll_id")
        new_snapshot = response.get("runtime_snapshot", {})
        draft = new_snapshot.get("drafts", {}).get(roll_id)
        roll_result = new_snapshot.get("results", {}).get(roll_id)
        actor_id = draft.get("actor_id") if isinstance(draft, dict) else None
        static_sheet = binding.get("character_bindings", {}).get(actor_id, {}).get("static_sheet", {})
        actor_state = response.get("state", {}).get("characters", {}).get(actor_id, {})
        response["player_card"] = attach_adaptability_notice(
            response.get("player_card"), draft, roll_result, static_sheet, actor_state
        )

    next_revision = saved["revision"] + 1
    character_status = build_character_status(binding, response["state"], next_revision)
    processed[request_id] = {
        "request_fingerprint": request_fingerprint,
        "revision": next_revision,
        "operation": operation,
        "player_card": response.get("player_card"),
        "host_events": response.get("host_events", []),
        "character_status": character_status,
    }
    # Keep a bounded retry window without turning this into an event database.
    processed = dict(list(processed.items())[-100:])
    next_saved = {
        "schema": "daggerheart-private-campaign-state",
        "schema_version": 1,
        "revision": next_revision,
        "bound": True,
        "binding": binding,
        "runtime_state": {
            **response["state"],
            "runtime_snapshot": response["runtime_snapshot"],
        },
        "last_request_id": request_id,
        "last_operation": operation,
        "last_player_card": response.get("player_card"),
        "last_host_events": response.get("host_events", []),
        "last_character_status": character_status,
        "adaptability_rerolls": saved.get("adaptability_rerolls", {}),
        "processed_requests": processed,
    }
    write_atomic(STATE, next_saved)
    print(json.dumps({
        "ok": True,
        "request_id": request_id,
        "operation": operation,
        "revision": next_revision,
        "player_card": response.get("player_card"),
        "host_events": response.get("host_events", []),
        "character_status": character_status,
        "duplicate": False,
    }, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(json.dumps({
            "ok": False,
            "error": {"type": type(exc).__name__, "message": str(exc)},
        }, ensure_ascii=False, sort_keys=True))
        raise SystemExit(1)
