"""Lightweight per-turn workflow gate for TRPG GM sessions."""
from dataclasses import dataclass, field
from copy import deepcopy

ROUTES = {
    "META": ("GREEN", ("intent", "response_scope")),
    "SCENE": ("GREEN", ("intent", "scene_context", "continuity", "npc_scope")),
    "NPC": ("GREEN", ("intent", "scene_context", "npc_projection", "npc_simulation")),
    "ACTION": ("YELLOW", ("intent", "current_state", "authority", "risk_and_choice", "npc_scope", "resolution", "state_delta", "downstream")),
    "RULE": ("RED", ("intent", "authority", "npc_scope", "rule_validation", "resolution")),
    "PREFLIGHT": ("RED", ("campaign_binding", "state_checkpoint", "scene_context", "npc_scope", "npc_projection", "rules_quickref", "entry_gate")),
    "SAVE": ("YELLOW", ("npc_scope", "state_delta", "write_receipt", "readback")),
}
NPC_AWARE_ROUTES = {"SCENE", "ACTION", "RULE", "PREFLIGHT", "SAVE"}
REQUIRED = {
    "intent": ("task_summary",), "response_scope": ("scope",),
    "scene_context": ("scene_status",), "continuity": ("continuity_check",),
    "npc_scope": ("involved", "npc_ids", "reason"),
    "current_state": ("state_source", "state_status"),
    "authority": ("sources", "checked_scope"),
    "risk_and_choice": ("risk_status", "choice_status"),
    "resolution": ("result_status",), "state_delta": ("changes",),
    "downstream": ("checked",),
    "rule_validation": ("trigger", "cost_order_exceptions"),
    "campaign_binding": ("campaign_id", "system_id", "ruleset_version"),
    "state_checkpoint": ("checkpoint_source", "checkpoint_status"),
    "rules_quickref": ("sources", "scope"), "entry_gate": ("gate",),
    "write_receipt": ("write_result",), "readback": ("readback_result",),
}
NPC_ANCHORS = ("stable_traits", "interests_attention", "goals_concerns", "behavior_voice", "relationships_boundaries", "knowledge_limits", "current_situation")
NPC_SIM_FIELDS = ("attention", "knowledge_scope", "relationship_stance", "available_behaviors", "selected_behavior", "behavior_basis")


class WorkflowError(RuntimeError):
    pass


def present(value):
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, dict, set)):
        return bool(value)
    return True


@dataclass
class _Turn:
    number: int
    task: str
    risk: str
    payload: dict
    required: list
    done: dict = field(default_factory=dict)


class TurnRuntime:
    """Instantiate once per active Python kernel; reuse validated NPC projections."""

    def __init__(self, campaign_id=None):
        self.campaign_id = campaign_id
        self.counter = 0
        self.active = None
        self.last_receipt = None
        self.npc_projections = {}

    def begin_turn(self, task, payload=None):
        task = task.upper().strip()
        if task not in ROUTES:
            raise WorkflowError(f"Unknown task route: {task}")
        if self.active:
            raise WorkflowError("Previous turn is still open; finalize or abort it first.")
        payload = deepcopy(payload or {})
        if task == "NPC":
            ids = payload.get("npc_ids")
            if not isinstance(ids, list) or not ids or any(not isinstance(x, str) or not x for x in ids):
                raise WorkflowError("NPC route requires a non-empty npc_ids list.")
        self.counter += 1
        risk, required = ROUTES[task]
        self.active = _Turn(self.counter, task, risk, payload, list(required))
        return self.status()

    def submit_turn(self, task, evidence=None, payload=None):
        """One-call gate. NPC-aware routes require npc_scope and, when involved,
        a validated projection plus a fresh NPC simulation for this reply."""
        task = task.upper().strip()
        self.begin_turn(task, payload)
        turn = self._need_active()
        if evidence is None:
            evidence = {}
        if not isinstance(evidence, dict):
            return self._blocked_and_close(turn, "Turn evidence must be a dict.")
        evidence = deepcopy(evidence)
        allowed = set(turn.required)
        if task in NPC_AWARE_ROUTES:
            allowed.update(("npc_projection", "npc_simulation"))
        unexpected = [key for key in evidence if key not in allowed]
        if unexpected:
            return self._blocked_and_close(turn, f"Unexpected evidence steps: {', '.join(map(str, unexpected))}")
        try:
            # Iterate the live route: npc_scope inserts NPC substeps before downstream work.
            for step in turn.required:
                if step in evidence:
                    self.complete_step(step, evidence[step])
                elif step == "npc_projection":
                    ids = turn.payload.get("npc_ids", [])
                    cached = [self.npc_projections.get(npc) for npc in ids]
                    if ids and all(cached):
                        self.complete_step("npc_projection", {"characters": cached})
            receipt = self.finalize_turn()
            if receipt["gate"] == "BLOCKED":
                self.active = None
                self.last_receipt = deepcopy(receipt)
            return receipt
        except WorkflowError as exc:
            return self._blocked_and_close(turn, str(exc))
        except Exception:
            if self.active is turn:
                self.abort_turn("Unexpected runtime error during one-shot submission.")
            raise

    def submit_scene(self, intent, scene_context, continuity, npc_ids=None,
                     npc_simulation=None, npc_projection=None, npc_scope_reason=None):
        """Scene fast path. Omitting npc_ids is an error; use [] when no NPC is involved."""
        evidence = {
            "intent": {"task_summary": intent},
            "scene_context": {"scene_status": scene_context},
            "continuity": {"continuity_check": continuity},
        }
        if npc_ids is not None:
            ids = list(npc_ids)
            evidence["npc_scope"] = {
                "involved": bool(ids),
                "npc_ids": ids,
                "reason": npc_scope_reason or (
                    "NPCs are active in the current scene." if ids
                    else "No NPC is involved in this reply."
                ),
            }
        if npc_projection is not None:
            evidence["npc_projection"] = npc_projection
        if npc_simulation is not None:
            evidence["npc_simulation"] = npc_simulation
        return self.submit_turn("SCENE", evidence)

    def submit_meta(self, intent, response_scope):
        return self.submit_turn("META", {
            "intent": {"task_summary": intent},
            "response_scope": {"scope": response_scope},
        })

    def _blocked_and_close(self, turn, reason):
        receipt = {
            "turn": turn.number, "task": turn.task, "risk": turn.risk,
            "gate": "BLOCKED", "reason": reason,
            "missing": [step for step in turn.required if step not in turn.done],
            "campaign_id": self.campaign_id,
        }
        self.last_receipt, self.active = deepcopy(receipt), None
        return receipt

    def complete_step(self, step, evidence):
        turn = self._need_active()
        if step not in turn.required:
            raise WorkflowError(f"Step {step} is not required for {turn.task}.")
        if step in turn.done:
            raise WorkflowError(f"Step {step} has already been completed for this turn.")
        if not isinstance(evidence, dict):
            raise WorkflowError("Evidence must be a dict.")

        if turn.task in NPC_AWARE_ROUTES and step in turn.required:
            index = turn.required.index(step)
            scope_index = turn.required.index("npc_scope")
            if index > scope_index and "npc_scope" not in turn.done:
                raise WorkflowError(f"{step} cannot be completed before mandatory npc_scope.")
            if "npc_scope" in turn.done and turn.done["npc_scope"].get("involved"):
                if index > turn.required.index("npc_simulation") and "npc_simulation" not in turn.done:
                    raise WorkflowError(f"{step} cannot be completed before mandatory npc_simulation.")

        status = evidence.get("status", "DONE")
        if status == "NOT_APPLICABLE" and step in {"npc_scope", "npc_projection", "npc_simulation"}:
            raise WorkflowError(f"{step} cannot be marked NOT_APPLICABLE.")
        if status == "NOT_APPLICABLE":
            if not present(evidence.get("reason")):
                raise WorkflowError(f"{step}: NOT_APPLICABLE needs a reason.")
        elif status != "DONE":
            raise WorkflowError(f"{step}: invalid status.")
        else:
            if step == "npc_scope":
                missing = [
                    key for key in ("involved", "npc_ids", "reason")
                    if key not in evidence or evidence[key] is None
                    or (isinstance(evidence[key], str) and not evidence[key].strip())
                ]
            else:
                missing = [key for key in REQUIRED.get(step, ()) if not present(evidence.get(key))]
            if missing:
                raise WorkflowError(f"{step}: missing {', '.join(missing)}")
            if step == "authority" and not isinstance(evidence["sources"], list):
                raise WorkflowError("authority.sources must be a list of actual source refs.")
            if step == "npc_scope":
                self._check_npc_scope(turn, evidence)
            if step == "npc_projection":
                self._check_npc_projection(turn, evidence)
            if step == "npc_simulation":
                if "npc_projection" in turn.required and "npc_projection" not in turn.done:
                    raise WorkflowError("npc_simulation requires a validated npc_projection first.")
                self._check_npc_simulation(turn, evidence)

        turn.done[step] = deepcopy(evidence)
        if step == "npc_projection":
            for character in evidence["characters"]:
                self.npc_projections[character["npc_id"]] = deepcopy(character)
        return self.status()

    def _check_npc_scope(self, turn, evidence):
        involved = evidence.get("involved")
        ids = evidence.get("npc_ids")
        if not isinstance(involved, bool):
            raise WorkflowError("npc_scope.involved must be a bool.")
        if not isinstance(ids, list) or any(not isinstance(x, str) or not x for x in ids):
            raise WorkflowError("npc_scope.npc_ids must be a list of non-empty strings.")
        if len(ids) != len(set(ids)):
            raise WorkflowError("npc_scope.npc_ids must not contain duplicates.")
        if involved != bool(ids):
            raise WorkflowError("npc_scope.involved must match whether npc_ids is non-empty.")
        turn.payload["npc_ids"] = list(ids)
        if involved:
            if turn.task == "PREFLIGHT":
                insert_at = turn.required.index("npc_projection") + 1
                turn.required.insert(insert_at, "npc_simulation")
            else:
                insert_at = turn.required.index("npc_scope") + 1
                turn.required[insert_at:insert_at] = ["npc_projection", "npc_simulation"]

    def _check_npc_projection(self, turn, evidence):
        characters = evidence.get("characters")
        if not isinstance(characters, list):
            raise WorkflowError("npc_projection.characters must be a list.")
        by_id = {c.get("npc_id"): c for c in characters if isinstance(c, dict)}
        for npc in turn.payload["npc_ids"]:
            character = by_id.get(npc)
            if not character:
                raise WorkflowError(f"Missing NPC projection: {npc}")
            if not present(character.get("source_refs")):
                raise WorkflowError(f"{npc}: missing source refs")
            anchors = character.get("anchors", {})
            missing = [key for key in NPC_ANCHORS if not present(anchors.get(key))]
            if missing:
                raise WorkflowError(f"{npc}: projection is too shallow; missing {', '.join(missing)}")

    def _check_npc_simulation(self, turn, evidence):
        characters = evidence.get("characters")
        if not isinstance(characters, list):
            raise WorkflowError("npc_simulation.characters must be a list.")
        by_id = {c.get("npc_id"): c for c in characters if isinstance(c, dict)}
        for npc in turn.payload["npc_ids"]:
            character = by_id.get(npc)
            if not character:
                raise WorkflowError(f"Missing NPC simulation: {npc}")
            missing = [key for key in NPC_SIM_FIELDS if not present(character.get(key))]
            if missing:
                raise WorkflowError(f"{npc}: missing simulation fields {', '.join(missing)}")

    def finalize_turn(self):
        turn = self._need_active()
        missing = [step for step in turn.required if step not in turn.done]
        if missing:
            return {"turn": turn.number, "task": turn.task, "risk": turn.risk, "gate": "BLOCKED", "missing": missing}
        receipt = {
            "turn": turn.number, "task": turn.task, "risk": turn.risk,
            "gate": "ALLOW", "completed": list(turn.required),
            "campaign_id": self.campaign_id,
        }
        self.last_receipt, self.active = receipt, None
        return deepcopy(receipt)

    def abort_turn(self, reason):
        turn = self._need_active()
        receipt = {"turn": turn.number, "task": turn.task, "risk": turn.risk, "gate": "ABORTED", "reason": reason}
        self.last_receipt, self.active = receipt, None
        return receipt

    def status(self):
        turn = self._need_active()
        return {
            "turn": turn.number, "task": turn.task, "risk": turn.risk,
            "required": list(turn.required), "done": list(turn.done),
            "remaining": [step for step in turn.required if step not in turn.done],
            "gate": "IN_PROGRESS",
        }

    def _need_active(self):
        if not self.active:
            raise WorkflowError("No active turn; call begin_turn first.")
        return self.active
