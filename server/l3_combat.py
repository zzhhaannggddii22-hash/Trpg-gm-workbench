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
        registration = entries[actor_id]["l3_agent"]
        resource_key = registration.get("resource_key")
        capability = (registration.get("tactical_actions") or {}).get(directive["action"])
        character = working.get("characters", {}).get(resource_key)
        result = {"actor_id": actor_id, "name": entries[actor_id].get("name", actor_id),
                  "action": directive["action"], "target": directive["target"]}
        if (performance.get("status") == "unavailable" or capability is None
                or not character or character.get("role") != "companion"):
            result.update(status="unavailable")
        elif performance.get("combat_action") != directive["action"]:
            result.update(status="declined")
        elif directive.get("after") and outcomes.get(directive["after"]) != directive["when"]:
            result.update(status="skipped", after=directive["after"])
        else:
            result.update(resolve(working, resource_key, directive, capability, load_runtime,
                                  empower=performance.get("empower_damage", False), location=location))
        previews.append(result)
        if "result" in result:
            previous = checkpoints[-1] if checkpoints else resources
            result["resource_changes"] = session_cards.resource_changes(previous, working)
            outcomes[actor_id] = result["result"]
            result["step"] = len(checkpoints) + 1
            checkpoints.append(deepcopy(working))
    return previews, checkpoints


def format_settlement(results, steps):
    accepted = {item["actor_id"] for item in results if 1 <= item.get("step", 0) <= steps}
    lines = []
    for item in results:
        label = f"**{item['name']} · {ACTION_NAMES[item['action']]}**"
        if item["status"] == "skipped" and item["after"] in accepted:
            lines.append(f"- {label} · 前置条件未满足，未行动，资源未变")
            continue
        if item["actor_id"] not in accepted:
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


def resolve(resources, key, directive, capability, load_runtime, *, empower, location=None):
    character = resources["characters"][key]
    if character.get("death_status", "alive") != "alive" or (
        type(character.get("hp_marked")) is int and character["hp_marked"] >= character["hp_max"]
    ):
        return {"status": "unavailable"}
    if directive["action"] == "deft_maneuvers":
        if (directive["reach"] == "out_of_range" or character.get("l3_deft_used")
                or not 0 <= character["stress"] < character["stress_max"]):
            return {"status": "unavailable"}
        character["stress"] += 1
        character["vulnerable"] = character["stress"] == character["stress_max"]
        character["l3_deft_used"] = True
        return {"status": "staged", "result": "success", "stress_cost": 1,
                "effect": "移动到指定地点，无须敏捷检定。后续立即发动近战攻击时再按规则核验加值。"}
    attack = directive["action"] == "broadsword"
    legal_ranges = {"melee"} if attack else {"melee", "adjacent"}
    if directive["reach"] not in legal_ranges or "difficulty" not in directive:
        return {"status": "unavailable"}
    target_id = directive.get("target_id", "").strip()
    target = resources.get("damage_targets", {}).get(target_id)
    if target_id and (not target or target.get("kind") != "adversary" or target["hp_marked"] >= target["hp_max"]):
        return {"status": "unavailable"}
    sleep_id = target_id or directive["target"].strip()
    actor = {field: character[field] for field in ("hope", "hope_max", "stress", "stress_max")}
    runtime = load_runtime()._load_runtime({
        "characters": {key: actor}, "gm": {"fear": resources["gm"]["fear"]},
        "damage_targets": {target_id: target} if target else {},
    })
    draft = runtime.prepare(
        flow="attack" if attack else "spellcast", actor_id=key, description="阔剑" if attack else "睡眠术",
        trait_name="敏捷" if attack else "知识", trait_value=capability["trait_value"],
        difficulty=directive["difficulty"], difficulty_visible=False,
        modifiers=[{"source": "可靠", "value": 1}] if attack else [],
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
