from __future__ import annotations

import base64
import hashlib
import hmac
import importlib.util
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request as URLRequest, urlopen

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse

app = FastAPI(title="TRPG Daggerheart Runtime Bridge", docs_url=None, redoc_url=None)

REPO = "zzhhaannggddii22-hash/Trpg-gm-workbench"
BRANCH = "main"
CAMPAIGN_ID = "daggerheart-the-unfinished-journey"
CAMPAIGN_PATH = "Campaigns/Daggerheart_The_Unfinished_Journey/Runtime/state/campaign.json"
RECEIPT_PATH = "Campaigns/Daggerheart_The_Unfinished_Journey/Runtime/state/last_response.json"
PENDING_PATH = "Campaigns/Daggerheart_The_Unfinished_Journey/Runtime/bridge/pending_request.json"
TEST_PENDING_PATH = "bridge/selftest/pending_request.json"
TEST_CAMPAIGN_PATH = "bridge/selftest/campaign.json"
TEST_RECEIPT_PATH = "bridge/selftest/last_response.json"
CLI_PATH = "Systems/Daggerheart/Runtime/chat_runtime_cli.py"
ROLL_PATH = "Systems/Daggerheart/Runtime/roll_runtime.py"

RUNTIME_CACHE: dict[str, Any] = {}
INJECTED_DICE_KEYS = {"dice", "hope_die", "fear_die", "d20", "extra_d20", "gm_fear_die"}


def _env(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"Missing Vercel environment variable: {name}")
    return value


def _github(method: str, path: str, payload: dict | None = None) -> dict:
    token = _env("GITHUB_TOKEN")
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = URLRequest(
        "https://api.github.com" + path,
        data=body,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "trpg-gm-workbench-runtime-bridge",
        },
    )
    try:
        with urlopen(req, timeout=18) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API {method} {path} returned {exc.code}: {detail[:800]}") from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"GitHub API connection failed: {exc}") from exc


def _read_file(path: str, ref: str) -> tuple[bytes, str]:
    encoded = quote(path, safe="/")
    item = _github("GET", f"/repos/{REPO}/contents/{encoded}?ref={quote(ref, safe='')}")
    if item.get("type") != "file" or item.get("encoding") != "base64":
        raise RuntimeError(f"Expected a base64 GitHub file at {path}")
    raw = base64.b64decode(item["content"])
    return raw, item["sha"]


def _git_blob_sha(raw: bytes) -> str:
    header = f"blob {len(raw)}\0".encode("ascii")
    return hashlib.sha1(header + raw).hexdigest()


def _load_runtime(source_commit: str):
    cached = RUNTIME_CACHE.get(source_commit)
    if cached:
        return cached

    runtime_dir = Path(tempfile.gettempdir()) / ("daggerheart-runtime-" + source_commit[:12])
    runtime_dir.mkdir(parents=True, exist_ok=True)
    loaded_paths = []
    for repo_path, local_name in ((ROLL_PATH, "roll_runtime.py"), (CLI_PATH, "chat_runtime_cli.py")):
        raw, blob_sha = _read_file(repo_path, source_commit)
        if _git_blob_sha(raw) != blob_sha:
            raise RuntimeError(f"Git blob SHA verification failed for {repo_path}")
        target = runtime_dir / local_name
        target.write_bytes(raw)
        loaded_paths.append((repo_path, target, blob_sha, len(raw)))

    sys.path.insert(0, str(runtime_dir))
    for name in ("chat_runtime_cli", "roll_runtime"):
        sys.modules.pop(name, None)

    roll_spec = importlib.util.spec_from_file_location("roll_runtime", loaded_paths[0][1])
    if roll_spec is None or roll_spec.loader is None:
        raise RuntimeError("Cannot load canonical roll_runtime.py")
    roll_module = importlib.util.module_from_spec(roll_spec)
    sys.modules["roll_runtime"] = roll_module
    roll_spec.loader.exec_module(roll_module)

    cli_spec = importlib.util.spec_from_file_location("chat_runtime_cli", loaded_paths[1][1])
    if cli_spec is None or cli_spec.loader is None:
        raise RuntimeError("Cannot load canonical chat_runtime_cli.py")
    cli_module = importlib.util.module_from_spec(cli_spec)
    sys.modules["chat_runtime_cli"] = cli_module
    cli_spec.loader.exec_module(cli_module)

    info = {
        "source_commit": source_commit,
        "files": [
            {"path": p, "blob_sha": sha, "bytes": size}
            for p, _, sha, size in loaded_paths
        ],
        "cli": cli_module,
    }
    RUNTIME_CACHE[source_commit] = info
    return info


def _main_head() -> str:
    ref = _github("GET", f"/repos/{REPO}/git/ref/heads/{BRANCH}")
    return ref["object"]["sha"]


def _commit_tree_sha(commit_sha: str) -> str:
    commit = _github("GET", f"/repos/{REPO}/git/commits/{commit_sha}")
    return commit["tree"]["sha"]


def _write_atomic(base_sha: str, tree_sha: str, updates: dict[str, bytes | None], message: str) -> str:
    tree_entries = []
    for path, raw in updates.items():
        if raw is None:
            tree_entries.append({"path": path, "mode": "100644", "type": "blob", "sha": None})
        else:
            blob = _github("POST", f"/repos/{REPO}/git/blobs", {
                "content": base64.b64encode(raw).decode("ascii"),
                "encoding": "base64",
            })
            tree_entries.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})

    new_tree = _github("POST", f"/repos/{REPO}/git/trees", {
        "base_tree": tree_sha,
        "tree": tree_entries,
    })
    new_commit = _github("POST", f"/repos/{REPO}/git/commits", {
        "message": message,
        "tree": new_tree["sha"],
        "parents": [base_sha],
    })
    commit_sha = new_commit["sha"]
    _github("PATCH", f"/repos/{REPO}/git/refs/heads/{BRANCH}", {
        "sha": commit_sha,
        "force": False,
    })
    return commit_sha


def _canonical_fingerprint(request_data: dict) -> str:
    raw = json.dumps(
        request_data, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _contains_injected_dice(value: Any) -> bool:
    if isinstance(value, dict):
        return any(
            key in INJECTED_DICE_KEYS or _contains_injected_dice(child)
            for key, child in value.items()
        )
    if isinstance(value, list):
        return any(_contains_injected_dice(child) for child in value)
    return False


def _character_status(campaign: dict, runtime_state: dict, revision: int) -> dict:
    characters = {}
    bindings = campaign["binding"]["character_bindings"]
    for character_id, current in runtime_state["characters"].items():
        binding = bindings.get(character_id, {})
        static = binding.get("static_sheet", {})
        damage = runtime_state.get("damage_targets", {}).get(character_id, {})
        armor_total = int(damage.get("armor_slots", 0))
        armor_marked = int(damage.get("armor_slots_marked", 0))
        characters[character_id] = {
            "character_id": character_id,
            "display_name": binding.get("display_name", character_id),
            "sheet_id": binding.get("sheet_id"),
            "sheet_revision": binding.get("sheet_revision"),
            "evasion": static.get("evasion"),
            "hope": current.get("hope"),
            "hope_max": current.get("hope_max", 6),
            "stress": current.get("stress"),
            "stress_max": current.get("stress_max", 6),
            "vulnerable": current.get("vulnerable", False),
            "death_status": current.get("death_status", "alive"),
            "scars": current.get("scars", []),
            "hp_marked": damage.get("hp_marked"),
            "hp_max": damage.get("hp_max"),
            "armor_slots_marked": armor_marked,
            "armor_slots_total": armor_total,
            "armor_slots_remaining": armor_total - armor_marked,
        }
    fear = runtime_state.get("gm", {}).get("fear", 0)
    return {
        "campaign_id": campaign["binding"]["campaign_id"],
        "revision": revision,
        "characters": characters,
        "gm_fear": fear,
        "gm_fear_max": 12,
        "resource_authority": "campaign_runtime_state",
    }


def _receipt(request_id: str, fingerprint: str | None, operation: str, source_commit: str,
             base_commit: str, revision: int, runtime: dict, player_card=None,
             host_events=None, character_status=None) -> dict:
    return {
        "schema": "daggerheart-runtime-execution-receipt",
        "schema_version": 1,
        "request_id": request_id,
        "request_fingerprint": fingerprint,
        "operation": operation,
        "source_commit": source_commit,
        "base_commit": base_commit,
        "resulting_revision": revision,
        "runtime": runtime,
        "player_card": player_card,
        "host_events": host_events or [],
        "character_status": character_status,
    }


def _json_bytes(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


PRODUCTION_OPERATIONS = {"prepare_roll", "quick_roll", "confirm_roll", "cancel_roll"}


def _resolve_roll_input(campaign: dict, operation: str, raw_input: dict) -> dict:
    """Resolve PC mechanical values from the bound sheet; never trust caller-supplied duplicates."""
    args = dict(raw_input)
    if operation in {"confirm_roll", "cancel_roll"}:
        if set(args) != {"roll_id"}:
            raise RuntimeError(f"{operation} accepts only roll_id")
        return args

    actor_id = args.get("actor_id")
    bindings = campaign["binding"]["character_bindings"]
    binding = bindings.get(actor_id)
    if not binding:
        raise RuntimeError("actor_id is not a bound player character")
    static = binding.get("static_sheet", {})
    traits = static.get("traits", {})
    flow = args.get("flow", "action")
    if flow not in {"action", "attack", "spellcast", "reaction"}:
        raise RuntimeError("Unsupported roll flow")
    if "trait_value" in args or "weapon_profile" in args:
        raise RuntimeError("trait_value and weapon_profile are resolved from the bound character sheet")

    if flow == "attack":
        weapon = static.get("primary_weapon")
        if not isinstance(weapon, dict):
            raise RuntimeError("Bound primary weapon profile is missing")
        trait_name = weapon.get("attack_trait")
        if args.get("trait_name") not in (None, trait_name):
            raise RuntimeError("Attack trait must match the bound primary weapon")
        args["trait_name"] = trait_name
        args["weapon_profile"] = dict(weapon)
        if not args.get("target_id"):
            raise RuntimeError("Attack requires a scene target_id")
    elif flow == "spellcast":
        trait_name = static.get("spellcast_trait")
        if not trait_name:
            raise RuntimeError("Bound spellcast trait is missing")
        if args.get("trait_name") not in (None, trait_name):
            raise RuntimeError("Spellcast trait must match the bound character sheet")
        args["trait_name"] = trait_name
    else:
        trait_name = args.get("trait_name")
        if trait_name not in traits:
            raise RuntimeError("Action / Reaction requires a valid bound trait_name")

    args["trait_value"] = traits.get(args["trait_name"])
    if not isinstance(args["trait_value"], int):
        raise RuntimeError("Bound trait value is missing or invalid")
    if not isinstance(args.get("difficulty"), int) or not isinstance(args.get("description"), str):
        raise RuntimeError("difficulty and description are required")

    selected = args.get("experiences", [])
    if not isinstance(selected, list):
        raise RuntimeError("experiences must be a list of selected Experience names")
    bound_experiences = {item["name"]: item["value"] for item in static.get("experiences", [])}
    resolved = []
    for item in selected:
        name = item if isinstance(item, str) else item.get("name") if isinstance(item, dict) and set(item) == {"name"} else None
        if not name or name not in bound_experiences:
            raise RuntimeError("Experience selection must match a name on the bound character sheet")
        resolved.append({"name": name, "value": bound_experiences[name]})
    args["experiences"] = resolved

    helpers = args.get("help_character_ids", [])
    if not isinstance(helpers, list) or any(helper not in bindings for helper in helpers):
        raise RuntimeError("Help may reference only bound player characters")
    if operation == "quick_roll" and (resolved or helpers):
        raise RuntimeError("quick_roll cannot spend Hope; use prepare_roll and confirm_roll")
    return args



def _process_test_pending() -> dict | None:
    """Execute one real roll against an isolated copy; never mutate campaign state."""
    base_sha = _main_head()
    tree_sha = _commit_tree_sha(base_sha)
    try:
        pending_raw, _ = _read_file(TEST_PENDING_PATH, base_sha)
    except RuntimeError as exc:
        if "returned 404" in str(exc):
            return None
        raise
    queued = json.loads(pending_raw.decode("utf-8"))
    if not isinstance(queued, dict) or queued.get("schema") != "daggerheart-bridge-selftest" or queued.get("schema_version") != 1:
        raise RuntimeError("Invalid isolated self-test request")
    request_id = queued.get("request_id")
    if not isinstance(request_id, str) or not request_id.startswith("bridge-selftest-"):
        raise RuntimeError("Invalid self-test request_id")
    source_raw, _ = _read_file(CAMPAIGN_PATH, base_sha)
    source_campaign = json.loads(source_raw.decode("utf-8"))
    try:
        test_raw, _ = _read_file(TEST_CAMPAIGN_PATH, base_sha)
        test_campaign = json.loads(test_raw.decode("utf-8"))
    except RuntimeError as exc:
        if "returned 404" not in str(exc):
            raise
        test_campaign = json.loads(json.dumps(source_campaign))
        test_campaign["processed_requests"] = {}
        test_campaign["last_request_id"] = None
    if test_campaign.get("binding", {}).get("campaign_id") != CAMPAIGN_ID or not test_campaign.get("bound"):
        raise RuntimeError("Isolated test copy has invalid campaign binding")
    if queued.get("expected_revision") != test_campaign.get("revision"):
        raise RuntimeError("SELFTEST_STATE_CONFLICT: isolated test revision changed")
    operation = queued.get("operation")
    if operation != "quick_roll":
        raise RuntimeError("Self-test permits only quick_roll")
    raw_input = queued.get("input")
    if not isinstance(raw_input, dict) or raw_input.get("flow") != "action":
        raise RuntimeError("Self-test permits only a harmless Action Roll")
    if _contains_injected_dice(raw_input):
        raise RuntimeError("Self-test rejects injected dice")
    resolved = _resolve_roll_input(test_campaign, operation, raw_input)
    runtime_request = {
        "schema": "daggerheart-chat-runtime-request",
        "schema_version": 1,
        "request_id": request_id,
        "operation": operation,
        "input": resolved,
        "state": test_campaign["runtime_state"],
    }
    fingerprint = _canonical_fingerprint(runtime_request)
    prior = test_campaign.setdefault("processed_requests", {}).get(request_id)
    if prior:
        if prior.get("request_fingerprint") != fingerprint:
            raise RuntimeError("SELFTEST_IDEMPOTENCY_REJECTED")
        return {"status": "duplicate", "request_id": request_id}
    info = _load_runtime(base_sha)
    response = info["cli"].process_request(runtime_request)
    if not response.get("ok"):
        raise RuntimeError("Canonical Runtime self-test returned ok=false")
    revision = int(test_campaign["revision"]) + 1
    next_state = dict(response["state"])
    next_state["runtime_snapshot"] = response["runtime_snapshot"]
    status = _character_status(test_campaign, next_state, revision)
    card = response.get("player_card")
    events = response.get("host_events", [])
    test_campaign["runtime_state"] = next_state
    test_campaign["revision"] = revision
    test_campaign["last_request_id"] = request_id
    test_campaign["last_operation"] = operation
    test_campaign["last_player_card"] = card
    test_campaign["last_host_events"] = events
    test_campaign["last_character_status"] = status
    test_campaign["processed_requests"][request_id] = {
        "request_fingerprint": fingerprint, "revision": revision, "operation": operation,
        "player_card": card, "host_events": events, "character_status": status,
    }
    receipt = _receipt(request_id, fingerprint, operation, base_sha, base_sha, revision,
        {"exit_code": 0, "ok": True, "response": response, "isolated_test": True},
        card, events, status)
    new_sha = _write_atomic(base_sha, tree_sha, {
        TEST_CAMPAIGN_PATH: _json_bytes(test_campaign),
        TEST_RECEIPT_PATH: _json_bytes(receipt),
        TEST_PENDING_PATH: None,
    }, f"Daggerheart isolated Runtime self-test: {request_id}")
    verified_raw, _ = _read_file(TEST_RECEIPT_PATH, new_sha)
    verified = json.loads(verified_raw.decode("utf-8"))
    if verified.get("request_id") != request_id or verified.get("request_fingerprint") != fingerprint:
        raise RuntimeError("Isolated self-test receipt verification failed")
    return {"status": "selftest_processed", "request_id": request_id,
        "revision": revision, "main_commit": new_sha, "isolated": True,
        "player_card": card, "character_status": status}


def _process_pending() -> dict:
    isolated = _process_test_pending()
    if isolated is not None:
        return isolated
    base_sha = _main_head()
    tree_sha = _commit_tree_sha(base_sha)
    try:
        pending_raw, _ = _read_file(PENDING_PATH, base_sha)
    except RuntimeError as exc:
        if "returned 404" in str(exc):
            return {"status": "idle", "main_commit": base_sha}
        raise

    if len(pending_raw) > 256 * 1024:
        raise RuntimeError("Pending request exceeds 256 KiB")
    try:
        queued = json.loads(pending_raw.decode("utf-8"))
    except Exception as exc:
        raise RuntimeError(f"Pending request is not valid JSON: {exc}") from exc

    request_id = queued.get("request_id") if isinstance(queued, dict) else None
    request_id = request_id if isinstance(request_id, str) and request_id else "invalid-request"
    operation = queued.get("operation", "unknown") if isinstance(queued, dict) else "unknown"

    campaign_raw, _ = _read_file(CAMPAIGN_PATH, base_sha)
    campaign = json.loads(campaign_raw.decode("utf-8"))
    if campaign.get("binding", {}).get("campaign_id") != CAMPAIGN_ID or not campaign.get("bound"):
        raise RuntimeError("Active Campaign binding does not match this bridge")

    queue_fingerprint = _canonical_fingerprint(queued) if isinstance(queued, dict) else None
    processed = campaign.setdefault("processed_requests", {})
    prior = processed.get(request_id) if isinstance(processed, dict) else None
    if prior:
        if prior.get("queue_fingerprint") != queue_fingerprint:
            raise RuntimeError("IDEMPOTENCY_REJECTED: request_id was already used with a different payload")
        if request_id == campaign.get("last_request_id"):
            # The previous commit already contains the canonical receipt. Only remove this duplicate queue item.
            new_sha = _write_atomic(base_sha, tree_sha, {PENDING_PATH: None}, f"Bridge: discard duplicate {request_id}")
            return {"status": "duplicate", "request_id": request_id, "main_commit": new_sha}
        duplicate_receipt = _receipt(
            request_id, prior.get("request_fingerprint"), prior.get("operation", operation), base_sha, base_sha,
            int(prior.get("revision", campaign.get("revision", 0))),
            {"exit_code": 0, "ok": True, "duplicate": True},
            prior.get("player_card"), prior.get("host_events"),
            prior.get("character_status"),
        )
        new_sha = _write_atomic(
            base_sha, tree_sha,
            {RECEIPT_PATH: _json_bytes(duplicate_receipt), PENDING_PATH: None},
            f"Bridge: restore idempotent receipt {request_id}",
        )
        return {"status": "duplicate", "request_id": request_id, "main_commit": new_sha}

    required = {
        "schema": "daggerheart-chat-runtime-request",
        "schema_version": 1,
        "campaign_id": CAMPAIGN_ID,
    }
    for key, expected in required.items():
        if queued.get(key) != expected:
            raise RuntimeError(f"Invalid request field {key}")
    if queued.get("test_mode") or "state" in queued or "binding" in queued:
        raise RuntimeError("Production bridge rejects test_mode, caller-supplied state and binding")
    if _contains_injected_dice(queued.get("input", {})):
        raise RuntimeError("Production bridge rejects injected dice")
    if not isinstance(queued.get("expected_revision"), int):
        raise RuntimeError("expected_revision must be an integer")
    if queued["expected_revision"] != campaign.get("revision"):
        raise RuntimeError(
            f"STATE_CONFLICT: expected revision {queued['expected_revision']}, current {campaign.get('revision')}"
        )
    if not isinstance(queued.get("input", {}), dict):
        raise RuntimeError("input must be a JSON object")

    info = _load_runtime(base_sha)
    cli = info["cli"]
    if operation not in cli.SUPPORTED_OPERATIONS or operation not in PRODUCTION_OPERATIONS:
        raise RuntimeError(f"Operation is not enabled in this bridge release: {operation}")

    resolved_input = _resolve_roll_input(campaign, operation, queued.get("input", {}))
    runtime_request = {
        "schema": queued["schema"],
        "schema_version": queued["schema_version"],
        "request_id": request_id,
        "operation": operation,
        "input": resolved_input,
        "state": campaign["runtime_state"],
    }
    request_fingerprint = _canonical_fingerprint(runtime_request)
    runtime_response = cli.process_request(runtime_request)
    if not runtime_response.get("ok"):
        raise RuntimeError("Canonical Runtime returned ok=false")

    next_revision = int(campaign["revision"]) + 1
    next_state = dict(runtime_response["state"])
    next_state["runtime_snapshot"] = runtime_response["runtime_snapshot"]
    status = _character_status(campaign, next_state, next_revision)
    player_card = runtime_response.get("player_card")
    host_events = runtime_response.get("host_events", [])

    campaign["runtime_state"] = next_state
    campaign["revision"] = next_revision
    campaign["last_request_id"] = request_id
    campaign["last_operation"] = operation
    campaign["last_player_card"] = player_card
    campaign["last_host_events"] = host_events
    campaign["last_character_status"] = status
    processed[request_id] = {
        "request_fingerprint": request_fingerprint,
        "queue_fingerprint": queue_fingerprint,
        "revision": next_revision,
        "operation": operation,
        "player_card": player_card,
        "host_events": host_events,
        "character_status": status,
    }
    if len(processed) > 100:
        for old_id in list(processed)[:-100]:
            processed.pop(old_id, None)

    receipt = _receipt(
        request_id, request_fingerprint, operation, base_sha, base_sha, next_revision,
        {"exit_code": 0, "ok": True, "response": runtime_response},
        player_card, host_events, status,
    )
    campaign_bytes = _json_bytes(campaign)
    receipt_bytes = _json_bytes(receipt)

    try:
        new_sha = _write_atomic(
            base_sha, tree_sha,
            {CAMPAIGN_PATH: campaign_bytes, RECEIPT_PATH: receipt_bytes, PENDING_PATH: None},
            f"Daggerheart Runtime: {operation} ({request_id})",
        )
    except Exception as commit_error:
        # A timed-out ref update may have succeeded. Verify before ever considering a retry.
        latest_sha = _main_head()
        latest_raw, _ = _read_file(CAMPAIGN_PATH, latest_sha)
        latest_campaign = json.loads(latest_raw.decode("utf-8"))
        committed = latest_campaign.get("processed_requests", {}).get(request_id)
        if committed and committed.get("request_fingerprint") == request_fingerprint:
            return {"status": "committed_after_recovery_check", "request_id": request_id, "main_commit": latest_sha}
        if latest_sha != base_sha:
            return {
                "status": "conflict",
                "request_id": request_id,
                "message": "main advanced; execution was not found in processed_requests. Do not retry automatically.",
                "main_commit": latest_sha,
            }
        raise RuntimeError(f"Commit failed before main advanced; no result was persisted: {commit_error}") from commit_error

    verified_raw, _ = _read_file(RECEIPT_PATH, new_sha)
    verified = json.loads(verified_raw.decode("utf-8"))
    if verified.get("request_id") != request_id or verified.get("resulting_revision") != next_revision:
        raise RuntimeError("Post-commit receipt verification failed")
    return {
        "status": "processed",
        "request_id": request_id,
        "operation": operation,
        "revision": next_revision,
        "main_commit": new_sha,
    }


@app.get("/", response_class=HTMLResponse)
async def home():
    return HTMLResponse(PAGE)


@app.post("/api/bridge/healthcheck")
async def healthcheck(authorization: str | None = Header(default=None)):
    _authorize(authorization)
    try:
        source_commit = _main_head()
        info = _load_runtime(source_commit)
        result = info["cli"].process_request({
            "schema": info["cli"].REQUEST_SCHEMA,
            "schema_version": info["cli"].SCHEMA_VERSION,
            "request_id": "bridge-healthcheck-" + str(int(time.time())),
            "operation": "healthcheck",
        })
        return {
            "ok": bool(result.get("ok")),
            "runtime": result.get("runtime"),
            "runtime_supported_operations": result.get("supported_operations", []),
            "enabled_operations": sorted(PRODUCTION_OPERATIONS),
            "source_commit": source_commit,
            "source_files": info["files"],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/bridge/poll")
async def poll(authorization: str | None = Header(default=None)):
    _authorize(authorization)
    try:
        return _process_pending()
    except Exception as exc:
        raise HTTPException(status_code=409 if "STATE_CONFLICT" in str(exc) or "IDEMPOTENCY_REJECTED" in str(exc) else 500, detail=str(exc)) from exc


def _authorize(authorization: str | None):
    expected = "Bearer " + _env("BRIDGE_ACCESS_TOKEN")
    if not authorization or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


PAGE = r"""
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Daggerheart Runtime Bridge</title>
<style>
body{font:16px/1.55 system-ui,sans-serif;max-width:720px;margin:48px auto;padding:0 20px;background:#10151d;color:#e8edf4}
main{border:1px solid #344052;border-radius:14px;padding:24px;background:#18212d}
h1{font-size:22px;margin-top:0} .state{font-weight:650} .muted{color:#a9b6c6}
code{background:#0d131b;padding:2px 5px;border-radius:4px;overflow-wrap:anywhere}
button{padding:10px 16px;border:0;border-radius:8px;background:#b8d4ff;color:#142033;font-weight:650;cursor:pointer}
#log{white-space:pre-wrap;overflow-wrap:anywhere;background:#0d131b;padding:12px;border-radius:8px;min-height:64px}
</style>
</head>
<body><main>
<h1>TRPG · Daggerheart Runtime Bridge</h1>
<p class="muted">本页面在当前游戏会话期间保持打开，自动检查 GitHub 请求队列。检定仍由仓库中的权威 Python Runtime 执行。</p>
<p>状态：<span id="state" class="state">正在初始化…</span></p>
<p><button id="check">检查 Runtime</button> <button id="pause">暂停轮询</button></p>
<div id="log">等待连接…</div>
<p class="muted">不要关闭此标签页。每个新 ChatGPT 会话打开一次即可；不需要为每次检定点击按钮。</p>
</main>
<script>
(function(){
  var stateEl=document.getElementById("state");
  var logEl=document.getElementById("log");
  var checkBtn=document.getElementById("check");
  var pauseBtn=document.getElementById("pause");
  var token=sessionStorage.getItem("trpg_bridge_token")||"";
  if(location.hash.length>1){
    token=decodeURIComponent(location.hash.slice(1));
    sessionStorage.setItem("trpg_bridge_token",token);
    history.replaceState(null,"",location.pathname);
  }
  var active=true, busy=false, timer=null, healthy=false;
  function log(message){logEl.textContent=new Date().toLocaleTimeString()+"  "+message+"\n"+logEl.textContent.slice(0,1800);}
  async function call(path){
    var response=await fetch(path,{method:"POST",headers:{"Authorization":"Bearer "+token}});
    var body=await response.json().catch(function(){return {};});
    if(!response.ok) throw new Error(body.detail||("HTTP "+response.status));
    return body;
  }
  async function health(){
    if(!token){stateEl.textContent="缺少访问密钥";log("请使用带有 #访问密钥 的书签打开此页面。");return false;}
    try{
      var result=await call("/api/bridge/healthcheck");
      healthy=!!result.ok;
      stateEl.textContent=healthy?"Runtime 已连接，正在监听队列":"Runtime 检查失败";
      log("Runtime "+(healthy?"可用":"不可用")+"；源码 commit "+result.source_commit+"；支持操作 "+result.enabled_operations.length+" 项。");
      return healthy;
    }catch(error){healthy=false;stateEl.textContent="连接失败";log("Healthcheck: "+error.message);return false;}
  }
  async function poll(){
    if(!active||busy||!healthy||!token)return;
    busy=true;
    try{
      var result=await call("/api/bridge/poll");
      if(result.status!=="idle") log("队列结果："+JSON.stringify(result));
    }catch(error){
      log("队列处理暂停："+error.message);
      active=false;clearInterval(timer);stateEl.textContent="发生错误，已暂停；请让 ChatGPT 检查状态与回执后再恢复。";
    }finally{busy=false;}
  }
  checkBtn.addEventListener("click",health);
  pauseBtn.addEventListener("click",function(){active=!active;pauseBtn.textContent=active?"暂停轮询":"恢复轮询";if(active)poll();});
  health().then(function(ok){if(ok){timer=setInterval(poll,1000);poll();}});
})();
</script>
</body>
</html>
"""
