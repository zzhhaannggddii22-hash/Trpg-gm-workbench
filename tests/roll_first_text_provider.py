"""Run an isolated Workbench with a paced SSE provider for the browser timing probe."""

import argparse
import asyncio
import json
import logging
import re
import tempfile
from pathlib import Path

import uvicorn
from fastapi import Request
from fastapi.responses import StreamingResponse

from server import app as server


AUTH_KEY = "first-text-local-probe"
MARKER = re.compile(r"QA_(DIRECT|GM|ROLL)_\d+")
TOOL = {
    "type": "function", "name": "probe_roll",
    "description": "执行本测试桌已确认的行动，回传唯一已结算收据。",
    "parameters": {
        "type": "object", "properties": {"action": {"type": "string"}},
        "required": ["action"], "additionalProperties": False,
    },
}


def synthetic_context(characters):
    locations = ("档案库", "高架桥", "旧天文台", "南货场", "潮汐站")
    records = []
    while sum(map(len, records)) < characters:
        index = len(records) + 1
        site = locations[index % len(locations)]
        records.append(
            f"记录 {index:04d}。{site}的值班员登记了两次交接。"
            f"门牌 {index * 3} 的借钥人尚未归还。"
            f"记录时间在第 {index % 17 + 1} 天，目击者说只看见雨棚下的影子。"
            f"玩家已确认可从侧门进入，需要在下一班巡逻前完成；"
            f"归档页 {index + 801} 保留了原话与待确认线索。\n"
        )
    return "".join(records)[:characters]


def install_probe(port, context):
    server.LOCAL_API_KEY = AUTH_KEY
    server.UPSTREAM_BASE_URL = f"http://127.0.0.1:{port}/_probe"
    server.UPSTREAM_API_KEY = AUTH_KEY
    server.UPSTREAM_API_MODE = "chat_completions"
    server.GM_TOOL_SCHEMAS = [*server.GM_TOOL_SCHEMAS, TOOL]
    server.GM_ALLOW_GITHUB_FALLBACK = False
    actual_tool = server.execute_gm_tool
    actual_context = server.build_gm_context
    router = server.roll_workflow.create_router(
        server.check_local_auth, server.db_connect, server._execute_daggerheart_operation,
    )
    submit = next(route.endpoint for route in router.routes if "POST" in route.methods)
    samples = {}

    def build_context(*args, **kwargs):
        messages, inspector = actual_context(*args, **kwargs)
        messages[0] = {**messages[0], "content": messages[0]["content"] + "\n" + context}
        return messages, inspector

    server.build_gm_context = build_context

    def execute_tool(name, args, session_id, request_key="", *rest, **flags):
        if name != "probe_roll":
            return actual_tool(name, args, session_id, request_key, *rest, **flags)
        marker = MARKER.search(args["action"]).group()
        roll = server.roll_workflow.RollRequest(
            action="翻过矮墙", operation_id=marker, expected_state_revision=0,
            input={"trait": "敏捷", "modifier": 1, "difficulty": 12},
        )
        receipt = submit(session_id, roll, "Bearer " + AUTH_KEY)
        sample = samples[marker]
        sample["tool_calls"] += 1
        sample["receipt_bytes"] = len(json.dumps(receipt, ensure_ascii=False, separators=(",", ":")).encode())
        assert receipt["status"] == "completed"
        return receipt

    server.execute_gm_tool = execute_tool

    @server.app.get("/_probe/samples")
    def read_samples():
        return samples

    @server.app.get("/_probe/context")
    def read_context():
        return {"text": context}

    @server.app.post("/_probe/chat/completions")
    async def paced_stream(request: Request):
        raw = await request.body()
        body = json.loads(raw)
        messages = body["messages"]
        marker = next(
            MARKER.search(str(item.get("content") or "")).group()
            for item in reversed(messages)
            if item["role"] == "user" and MARKER.search(str(item.get("content") or ""))
        )
        sample = samples.setdefault(marker, {"model_calls": 0, "tool_calls": 0, "request_bytes": []})
        sample["model_calls"] += 1
        sample["request_bytes"].append(len(raw))
        pick_tool = marker.startswith("QA_ROLL") and messages[-1]["role"] != "tool"
        if pick_tool:
            assert any(item["function"]["name"] == "probe_roll" for item in body["tools"])

        def frame(delta, stop=None):
            return "data: " + json.dumps({"choices": [{"delta": delta, "finish_reason": stop}]}) + "\n\n"

        async def stream():
            await asyncio.sleep(0.080)
            if pick_tool:
                yield frame({"tool_calls": [{"index": 0, "id": "probe-tool-call",
                                             "function": {"name": "probe_roll",
                                                          "arguments": json.dumps({"action": marker})}}]})
            else:
                yield frame({"content": "你稳住脚步。"})
            await asyncio.sleep(0.160)
            if not pick_tool:
                yield frame({"content": " 矮墙就在眼前。"})
            yield frame({}, "tool_calls" if pick_tool else "stop")
            yield "data: [DONE]\n\n"

        return StreamingResponse(stream(), media_type="text/event-stream")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18575)
    parser.add_argument("--context-chars", type=int, default=110_000)
    args = parser.parse_args()
    logging.getLogger().setLevel(logging.WARNING)
    with tempfile.TemporaryDirectory() as directory:
        server.DB_PATH = Path(directory) / "benchmark.sqlite"
        server.init_db()
        install_probe(args.port, synthetic_context(args.context_chars))
        uvicorn.run(server.app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
