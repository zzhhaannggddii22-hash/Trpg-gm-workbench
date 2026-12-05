"""Daggerheart system adapter for generic Campaign Preflight.

Campaign-specific character IDs and source paths are read only from the
Campaign's PREFLIGHT_RUNTIME_MANIFEST.json.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

SYSTEM_ID = "daggerheart"

GM_PREFLIGHT_SOURCES = [
    {
        "path": "Systems/Daggerheart/GM_SKILL.md",
        "purpose": "Daggerheart system GM operating brief and scene/adjudication constraints",
        "sections": [
            "## 运行摘编",
            "## 0. Campaign Start Gate（强制）",
            "## 1. 主持定位",
            "## 2. 场景构建",
            "## 3. 信息与提问",
            "## 4. 检定与后果",
            "## 5. Spotlight 节奏",
            "## 6. GM Moves 与 Fear",
            "## 7. NPC 主持",
            "## 8. 敌人与环境",
            "## 10.2 休整与长期项目的规则入口",
            "## 11. 单人游戏注意事项",
            "## 12. 叙事质量检查与 GM 快速索引",
        ],
        "required": True,
    },
    {
        "path": "Systems/Daggerheart/PREFLIGHT.md",
        "purpose": "Daggerheart system Preflight runtime requirements",
        "sections": [
            "## 运行摘编",
            "## 1. Campaign Binding",
            "## 2. 规则资料与版本",
            "## 3. PC 与队伍",
            "## 4. 正式角色卡与本地 Runtime 初始状态",
            "## 5. 场景与模组",
            "## 6. 运行状态",
            "## 7. GM 准备",
            "## 8. 信息隔离与版权",
            "## 9. 开始门槛",
        ],
        "required": True,
    }
]


def validate_preflight(campaign_root: Path, manifest: dict[str, Any],
                       checkpoint: dict[str, Any] | None,
                       system_binding: dict[str, str]) -> list[str]:
    errors: list[str] = []
    if system_binding.get("system_id") != SYSTEM_ID:
        errors.append("SYSTEM_BINDING.md does not declare system_id: daggerheart")
    version = str(system_binding.get("ruleset_version") or "")
    if "1.3" not in version:
        errors.append("Campaign is not bound to the supported Daggerheart Chinese 1.3 ruleset")
    if system_binding.get("expansion_scope") != "CORE_ONLY":
        errors.append("Daggerheart adapter currently requires expansion_scope: CORE_ONLY")
    if checkpoint is None:
        errors.append("Daggerheart Runtime checkpoint is unavailable")
        return errors
    binding = checkpoint.get("binding") or {}
    if binding.get("ruleset") != SYSTEM_ID:
        errors.append("Runtime checkpoint ruleset does not match Daggerheart")
    if binding.get("ruleset_version") != "zh-CN-1.3":
        errors.append("Runtime checkpoint version does not match zh-CN-1.3")
    if not checkpoint.get("bound"):
        errors.append("Runtime checkpoint is not marked bound")
    if binding.get("resource_authority") != "campaign_runtime_state":
        errors.append("Runtime checkpoint resource authority is not campaign_runtime_state")
    return errors


def _card_resource_profile(path: Path, character: dict[str, Any],
                           runtime_binding: dict[str, Any]) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    rows: dict[str, int] = {}
    for line in raw.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        label = cells[0]
        value = re.search(r"\*\*(\d+)\*\*", cells[1])
        if not value:
            continue
        number = int(value.group(1))
        if "HP 上限" in label or "生命点 HP 上限" in label:
            rows["hp_max"] = number
        elif "Hope 上限" in label:
            rows["hope_max"] = number
        elif "Stress 上限" in label:
            rows["stress_max"] = number
        elif "Armor Slots" in label or "护甲格" in label:
            rows["armor_slots"] = number
        elif "重度" in label and "Major" in label:
            rows["major_threshold"] = number
        elif "严重" in label and "Severe" in label:
            rows["severe_threshold"] = number
        elif "Evasion" in label or "闪避值" in label:
            rows["evasion"] = number

    sheet = re.search(r"(?im)^>\s*Sheet ID[：:]\s*(\S+)", raw)
    sheet_id = sheet.group(1).strip(chr(96)) if sheet else ""
    expected_sheet = str(runtime_binding.get("sheet_id") or "")
    if not sheet_id or not expected_sheet or sheet_id != expected_sheet:
        raise ValueError(f"{path.name}: Sheet ID is missing or differs from its Manifest binding")

    section_match = re.search(
        r"(?s)### 创建时资源快照[^\n]*\n(.*?)(?=\n## |\Z)", raw
    )
    section = section_match.group(1) if section_match else ""

    def resource(pattern: str) -> tuple[int, int]:
        match = re.search(pattern, section)
        if not match:
            raise ValueError(f"{path.name}: initial resource row is missing: {pattern}")
        return int(match.group(1)), int(match.group(2))

    hp_now, hp_max = resource(r"(?m)^-\s*HP[：:]\s*(\d+)\s*/\s*(\d+)")
    hope, hope_max = resource(r"(?m)^-\s*Hope[：:]\s*(\d+)\s*/\s*(\d+)")
    stress, stress_max = resource(r"(?m)^-\s*Stress[：:]\s*(\d+)\s*/\s*(\d+)")
    armor_available, armor_total = resource(r"(?m)^-\s*Armor Slots[：:]\s*(\d+)\s*/\s*(\d+)")

    for field, value in (("hp_max", hp_max), ("hope_max", hope_max),
                         ("stress_max", stress_max), ("armor_slots", armor_total)):
        if rows.get(field) != value:
            raise ValueError(f"{path.name}: resource snapshot conflicts with stat table for {field}")
    for field in ("major_threshold", "severe_threshold"):
        if field not in rows:
            raise ValueError(f"{path.name}: {field} is missing")

    return {
        "character_id": character["id"],
        "display_name": character.get("display_name", character["id"]),
        "role": character.get("role", "companion"),
        "runtime_character_id": runtime_binding["runtime_character_id"],
        "source_sheet_id": expected_sheet,
        "source_path": str(path),
        "source_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
        "hp_marked": hp_max - hp_now,
        "hp_max": hp_max,
        "hope": hope,
        "hope_max": hope_max,
        "stress": stress,
        "stress_max": stress_max,
        "armor_slots": armor_total,
        "armor_slots_marked": armor_total - armor_available,
        "major_threshold": rows["major_threshold"],
        "severe_threshold": rows["severe_threshold"],
        "evasion": rows.get("evasion"),
    }


def build_quick_resource_state(campaign_root: Path, manifest: dict[str, Any],
                               checkpoint: dict[str, Any], checkpoint_sha256: str,
                               created_at: str) -> dict[str, Any] | None:
    config = (manifest.get("campaign_adapter") or {}).get("quick_resource_state")
    if not config:
        return None

    checkpoint_binding = checkpoint.get("binding") or {}
    runtime = checkpoint.get("runtime_state") or {}
    runtime_characters = runtime.get("characters") or {}
    damage_targets = runtime.get("damage_targets") or {}
    checkpoint_character_bindings = checkpoint_binding.get("character_bindings") or {}
    manifest_character_bindings = manifest.get("runtime_character_bindings") or {}
    characters: dict[str, Any] = {}

    for entry in config.get("player_characters", []) or []:
        character_id = str(entry.get("id") or "")
        current = runtime_characters.get(character_id)
        damage = damage_targets.get(character_id)
        source_binding = checkpoint_character_bindings.get(character_id)
        if not character_id or not current or not damage or not source_binding:
            raise ValueError(f"Player character resource binding is incomplete: {character_id}")
        characters[character_id] = {
            "character_id": character_id,
            "display_name": entry.get("display_name", source_binding.get("display_name", character_id)),
            "role": entry.get("role", "player"),
            "runtime_character_id": entry.get("runtime_character_id", character_id),
            "source_sheet_id": source_binding.get("sheet_id"),
            "source_path": source_binding.get("source_ref"),
            "source_revision": source_binding.get("sheet_revision"),
            "hope": current.get("hope"),
            "hope_max": current.get("hope_max"),
            "stress": current.get("stress"),
            "stress_max": current.get("stress_max"),
            "hp_marked": damage.get("hp_marked"),
            "hp_max": damage.get("hp_max"),
            "armor_slots": damage.get("armor_slots"),
            "armor_slots_marked": damage.get("armor_slots_marked"),
            "major_threshold": damage.get("major_threshold"),
            "severe_threshold": damage.get("severe_threshold"),
            "death_status": current.get("death_status", "alive"),
            "vulnerable": current.get("vulnerable", False),
        }

    for entry in config.get("companion_characters", []) or []:
        character_id = str(entry.get("id") or "")
        source = str(entry.get("source_path") or "")
        runtime_binding = manifest_character_bindings.get(character_id) or {}
        if not character_id or not source:
            raise ValueError("Companion resource declarations require id and source_path")
        if not runtime_binding.get("runtime_character_id") or not runtime_binding.get("sheet_id"):
            raise ValueError(f"Companion Runtime binding is incomplete: {character_id}")
        path = (campaign_root / source).resolve()
        if not path.is_relative_to(campaign_root.resolve()) or not path.is_file():
            raise ValueError(f"Companion resource card is unavailable: {source}")
        characters[character_id] = _card_resource_profile(path, entry, runtime_binding)

    return {
        "schema": config.get("schema", "daggerheart.quick-resource-state.v1"),
        "campaign_id": manifest["campaign_id"],
        "runtime_campaign_id": manifest.get("runtime_campaign_id", manifest["campaign_id"]),
        "source_checkpoint_revision": checkpoint.get("revision"),
        "source_checkpoint_sha256": checkpoint_sha256,
        "characters": characters,
        "gm": {"fear": (runtime.get("gm") or {}).get("fear", 0)},
        "active": True,
        "created_at": created_at,
    }
