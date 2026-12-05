"""Stage supported Daggerheart NPC actions on a copy of the live resource ledger."""

from copy import deepcopy

from server import session_cards


ACTION_NAMES = {"deft_maneuvers": "灵巧机动", "slumber": "睡眠术", "broadsword": "阔剑"}


def sleeping_targets(resources, location):
    return dict(resources.get("combat_sleep", {}).get(location, {})) if location else {}


def set_sleep(resources, location, target_id, name=None):
    if not location:
        return
    locations = resources.setdefault("combat_sleep", {})
    if name is None:
        sleepers = locations.get(location, {})
        sleepers.pop(target_id, None)
        if not sleepers:
            locations.pop(location, None)
        if not locations:
            resources.pop("combat_sleep", None)
    else:
        locations.setdefault(location, {})[target_id] = name


def stage(resources, actors, performances, entries, load_runtime, *, location=None):
    working = deepcopy(resources)
    outcomes = {}
    previews = []
    checkpoints = []
    for actor, performance in zip(actors, performances, strict=True):
        directive = actor.get("combat")
        if not directive:
            continue
        actor_id = actor["actor_id"]
        registration = entries[actor_id].get("l3_agent") or {}
        resource_key = registration.get("resource_key")
        capabilities = registration.get("tactical_actions") or {}
        result = {"actor_id": actor_id, "name": entries[actor_id].get("name", actor_id),
                  "action": directive["action"], "target": directive["target"]}
        prerequisite = outcomes.get((directive.get("after"), directive.get("after_action")))
        reason = unavailable_reason(working, resource_key, directive, capabilities)
        if reason or performance.get("status") == "unavailable":
            result.update(status="unavailable", reason=reason or "人物演出未返回可用结果。")
        elif directive.get("after") and not prerequisite:
            result.update(status="unavailable", reason="前置行动没有可用结果。")
        elif prerequisite and prerequisite["result"] != directive["when"]:
            result.update(status="skipped", after=directive["after"], depends_on_step=prerequisite["step"])
        elif performance.get("combat_action") != directive["action"]:
            result.update(status="declined")
        else:
            result.update(resolve(working, resource_key, directive, capabilities[directive["action"]], load_runtime,
                                  empower=performance.get("empower_damage", False), location=location))
        previews.append(result)
        if "result" not in result:
            continue
        record_step(result, resources, working, checkpoints)
        outcomes[actor_id, None] = outcomes[actor_id, result["action"]] = result
        if directive.get("immediate_attack") and performance.get("attack_performance"):
            attack = {"action": "broadsword", **directive["immediate_attack"]}
            followup = {"actor_id": actor_id, "name": result["name"], "action": attack["action"],
                        "target": attack["target"], "after_step": result["step"]}
            reason = unavailable_reason(working, resource_key, attack, capabilities)
            if reason:
                followup.update(status="unavailable", reason=reason)
            else:
                followup.update(resolve(working, resource_key, attack, capabilities["broadsword"], load_runtime,
                                        empower=performance.get("empower_damage", False),
                                        location=location, after_maneuver=True))
                record_step(followup, resources, working, checkpoints)
                outcomes[actor_id, followup["action"]] = followup
            previews.append(followup)
    return previews, checkpoints


def record_step(result, initial, working, checkpoints):
    previous = checkpoints[-1] if checkpoints else initial
    result["resource_changes"] = session_cards.resource_changes(previous, working)
    result["step"] = len(checkpoints) + 1
    checkpoints.append(deepcopy(working))


def public_performances(performances, previews):
    staged = {item["actor_id"]: item for item in previews if "after_step" not in item}
    attacks = {item["actor_id"]: item["step"] for item in previews if "after_step" in item and "step" in item}
    projected = []
    for performance in performances:
        actor_id = performance["actor_id"]
        primary = staged.get(actor_id, {})
        result = {key: value for key, value in performance.items()
                  if key not in {"combat_action", "empower_damage", "fallback_performance", "attack_performance"}}
        if primary.get("status") in {"unavailable", "skipped"}:
            result.pop("requires_ruling", None)
            if not result.pop("portrayal_only", False):
                result.pop("performance", None)
                if primary["status"] == "skipped" and performance.get("fallback_performance"):
                    result["performance"] = performance["fallback_performance"]
                    result["depends_on_step"] = primary["depends_on_step"]
                else:
                    result["status"] = "unavailable"
        if primary.get("step"):
            result["step"] = primary["step"]
        if actor_id in attacks:
            result["followup"] = {"step": attacks[actor_id], "performance": performance["attack_performance"]}
        projected.append(result)
    return projected


def gm_receipts(previews):
    return [
        {
            **{key: value for key, value in item.items() if key not in {"roll", "damage", "stress_cost"}},
            **({"damage_total": item["damage"]["total"]} if "damage" in item and "target_hp_marked" not in item else {}),
        }
        for item in previews
    ]


def format_settlement(results, steps):
    lines = []
    for item in results:
        label = f"**{item['name']} · {ACTION_NAMES[item['action']]}**"
        if item["status"] == "skipped" and item["depends_on_step"] <= steps:
            lines.append(f"- {label} · 前置条件未满足，未行动，资源未变")
            continue
        if not 1 <= item.get("step", 0) <= steps:
            continue
        if roll := item.get("roll"):
            choices = roll["choices"]
            hope, fear = roll["dice"]["hope"], roll["dice"]["fear"]
            modifier = choices["total"] - hope - fear
            detail = f"{roll['result']} · 希望骰 {hope} ＋ 恐惧骰 {fear}"
            if modifier:
                detail += f"，净修正 {modifier:+d}"
            detail += f" → **{choices['total']}**"
            if choices.get("difficulty") is not None:
                detail += f" · 难度 {choices['difficulty']}"
        else:
            detail = "到位 · 无需检定"
        if damage := item.get("damage"):
            detail += f" · 物理伤害骰 {damage['total']}"
            if "target_hp_marked" in item:
                detail += f" · {item['target']}新增标记 {item['target_hp_marked']} HP"
                if item.get("woke_target"):
                    detail += " · 受伤惊醒"
            else:
                detail += "（待裁定承伤）"
        if item["action"] == "slumber" and item["result"] == "success":
            detail += " · 陷入睡眠"
        changes = [
            f"{'GM ' if change['owner'] == 'GM' else ''}{change['label']} {change['before']} → {change['after']}"
            for change in item["resource_changes"]
        ]
        if changes:
            detail += " · " + "，".join(changes)
        lines.append(f"- {label} · {detail}")
    if lines:
        return "### 战斗结算\n\n" + "\n".join(lines)
    return ""


def unavailable_reason(resources, key, directive, capabilities):
    character = resources.get("characters", {}).get(key)
    action = directive["action"]
    if not character or character.get("role") != "companion" or action not in capabilities:
        return "同伴或能力未绑定。"
    if character.get("death_status", "alive") != "alive" or (
        type(character.get("hp_marked")) is int and character["hp_marked"] >= character["hp_max"]
    ):
        return "同伴当前无法行动。"
    if action == "deft_maneuvers":
        if directive["reach"] == "out_of_range":
            return "目的地超出灵巧机动的范围。"
        if character.get("l3_deft_used"):
            return "灵巧机动已在本次休息后使用。"
        if not 0 <= character["stress"] < character["stress_max"]:
            return "同伴无法再标记所需的压力。"
        return ""
    legal_ranges = {"melee"} if action == "broadsword" else {"melee", "adjacent"}
    if directive["reach"] not in legal_ranges:
        return "目标超出能力范围。"
    if "difficulty" not in directive:
        return "这次检定缺少难度。"
    target_id = directive.get("target_id", "").strip()
    if target_id:
        target = resources.get("damage_targets", {}).get(target_id)
        if not target or target.get("kind") != "adversary" or target["hp_marked"] >= target["hp_max"]:
            return "登记的敌人当前不可作为目标。"
    return ""


def resolve(resources, key, directive, capability, load_runtime, *, empower, location=None, after_maneuver=False):
    character = resources["characters"][key]
    if directive["action"] == "deft_maneuvers":
        character["stress"] += 1
        character["vulnerable"] = character["stress"] == character["stress_max"]
        character["l3_deft_used"] = True
        return {"status": "staged", "result": "success", "stress_cost": 1,
                "effect": "移动到指定地点，无须敏捷检定。"}
    attack = directive["action"] == "broadsword"
    target_id = directive.get("target_id", "").strip()
    target = resources.get("damage_targets", {}).get(target_id)
    sleep_id = target_id or directive["target"].strip()
    actor = {field: character[field] for field in ("hope", "hope_max", "stress", "stress_max")}
    runtime = load_runtime()._load_runtime({
        "characters": {key: actor}, "gm": {"fear": resources["gm"]["fear"]},
        "damage_targets": {target_id: target} if target else {},
    })
    modifiers = [{"source": "可靠", "value": 1}] if attack else []
    if after_maneuver:
        modifiers.append({"source": "灵巧机动", "value": 1})
    draft = runtime.prepare(
        flow="attack" if attack else "spellcast", actor_id=key, description="阔剑" if attack else "睡眠术",
        trait_name="敏捷" if attack else "知识", trait_value=capability["trait_value"],
        difficulty=directive["difficulty"], difficulty_visible=False,
        modifiers=modifiers,
    )
    roll_id = draft["roll_id"]
    roll = runtime.roll(roll_id)
    runtime.commit(roll_id)
    rolled = runtime.characters[key]
    character.update(hope=rolled.hope, stress=rolled.stress, vulnerable=rolled.vulnerable)
    resources["gm"]["fear"] = runtime.gm.fear
    result = {"status": "staged", "result": "success" if roll["success"] else "failure",
              "roll": runtime.render_payload(roll_id, viewer="player")["data"]}
    if attack and roll["success"]:
        enhanced = empower and character["stress"] < character["stress_max"]
        damage = runtime.prepare_damage(
            roll_id, dice_groups=[{"count": 2 if enhanced else 1, "sides": 8, "source": "阔剑"}],
            flat_modifier=2, damage_type="physical",
        )
        result["damage"] = runtime.roll_damage(damage["damage_id"])
        if enhanced:
            character["stress"] += 1
            character["vulnerable"] = character["stress"] == character["stress_max"]
        result["stress_cost"] = int(enhanced)
        result["effect"] = "伤害骰已完成。目标的伤害承受及严重伤害触发的压力由 GM 裁定。"
        if target:
            runtime.apply_damage(damage["damage_id"], target_id)
            next_hp = runtime.damage_targets[target_id].hp_marked
            result["target_hp_marked"] = next_hp - target["hp_marked"]
            target["hp_marked"] = next_hp
            if result["target_hp_marked"] and sleep_id in sleeping_targets(resources, location):
                set_sleep(resources, location, sleep_id)
                result["woke_target"] = True
            result["effect"] = "已按已登记目标的伤害阈值和抗性标记 HP。能力附带效果仍由 GM 裁定。"
    elif not attack:
        result["effect"] = "成功时目标陷入睡眠，受伤或 GM 在其轮次花费 1 恐惧结束。"
        if roll["success"]:
            set_sleep(resources, location, sleep_id, directive["target"])
    return result


def apply_followup(resources, location, *, recover, wake):
    updated = deepcopy(resources)
    for character_id in recover:
        character = updated.get("characters", {}).get(character_id)
        if not character or character.get("role") != "companion" or not character.pop("l3_deft_used", False):
            raise ValueError("只能恢复本次完成休息且能力已用过的 L3 同伴。")
    for item in wake:
        if item.target_id not in sleeping_targets(updated, location):
            raise ValueError("只能更新当前地点仍受睡眠术影响的目标。")
        if item.cause == "fear":
            if updated["gm"]["fear"] < 1:
                raise ValueError("恐惧不足，无法用恐惧解除睡眠。")
            updated["gm"]["fear"] -= 1
        set_sleep(updated, location, item.target_id)
    return updated
