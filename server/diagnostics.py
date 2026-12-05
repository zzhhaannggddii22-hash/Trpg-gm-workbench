"""Background server logging and local export of content-free GM diagnostics."""

import argparse
from collections import deque
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import logging
from logging.handlers import QueueHandler, QueueListener, RotatingFileHandler
from pathlib import Path
import queue
import sys
import time


DIAGNOSTICS_FILE = "gm-diagnostics.jsonl"
BACKUPS = 3


class _QueueHandler(QueueHandler):
    dropped = 0

    def prepare(self, record):
        # Same-process queue. The listener can handle formatting after enqueue.
        return record

    def enqueue(self, record):
        try:
            self.queue.put_nowait(record)
        except queue.Full:
            self.dropped += 1


class _QueueListener(QueueListener):
    def enqueue_sentinel(self):
        self.queue.put(self._sentinel)


class _DiagnosticFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "schema_version": 1,
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            **record.diagnostic,
        }, separators=(",", ":"), ensure_ascii=True)


@contextmanager
def server_logging(directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    console = logging.StreamHandler()
    diagnostic_file = RotatingFileHandler(directory / DIAGNOSTICS_FILE, maxBytes=2_000_000,
                                          backupCount=BACKUPS, encoding="utf-8", delay=True)
    formatter = _DiagnosticFormatter()
    console.setFormatter(formatter)
    diagnostic_file.setFormatter(formatter)
    queued = _QueueHandler(queue.Queue(maxsize=1024))
    listener = _QueueListener(queued.queue, console, diagnostic_file)
    listener.start()
    try:
        yield queued
    finally:
        listener.stop()
        if queued.dropped:
            print(f"GM diagnostics dropped {queued.dropped} queued events.", file=sys.stderr)
        for handler in (queued, console, diagnostic_file):
            handler.close()


class UpstreamFailure(RuntimeError):
    """Carry fixed diagnostic metadata separately from the user-facing error."""

    def __init__(self, message: str, *, reason: str, http_status: int | None = None):
        super().__init__(message)
        self.reason = reason
        self.http_status = http_status


class TurnDiagnostics:
    def __init__(self, queued, turn_id: str, attempt_id: str, request_started: float, *,
                 context_build_ms: float, stream: bool, detailed: bool):
        self.queued = queued
        self.turn_id = turn_id
        self.attempt_id = attempt_id
        self.request_started = request_started
        self.context_build_ms = context_build_ms
        self.stream = stream
        self.detailed = detailed

    def event(self, name: str, **measurements):
        try:
            record = logging.LogRecord("gm-diagnostics", logging.INFO, __file__, 0, name, (), None)
            record.diagnostic = {"event": name, "turn_id": self.turn_id, "attempt_id": self.attempt_id,
                                 "context_build_ms": self.context_build_ms, "stream": self.stream, **measurements}
            self.queued.handle(record)
        except Exception:
            # A diagnostic failure must not change the GM turn or its delivery.
            pass

    def completed(self, trace: dict, save_started: float, first_text_ms: float | None = None):
        try:
            upstream_call_ms = trace.get("upstream_call_ms", [])
            requests = trace.get("provider_requests", [])
            first_upstream_text_by_call_ms = [item.get("first_upstream_text_ms") for item in requests]
            first_upstream_text_ms = next((value for value in first_upstream_text_by_call_ms if value is not None), None)
            last_upstream_response_ms = requests[-1].get("upstream_response_received_ms") if requests else None
            details = {}
            if self.detailed:
                details = {
                    "upstream_call_ms": upstream_call_ms,
                    "upstream_request_bytes": [item.get("request_bytes") for item in requests],
                    "first_upstream_text_by_call_ms": first_upstream_text_by_call_ms,
                }
            self.event("gm_turn_completed", elapsed_ms=elapsed_ms(self.request_started),
                       save_ms=elapsed_ms(save_started), first_text_ms=first_text_ms,
                       first_upstream_text_ms=first_upstream_text_ms,
                       last_upstream_response_ms=last_upstream_response_ms,
                       delivery_mode=trace.get("delivery_mode"),
                       orchestration_ms=trace.get("orchestration_ms"),
                       context_refresh_ms=trace.get("context_refresh_ms"),
                       upstream_calls=len(upstream_call_ms), upstream_total_ms=round(sum(upstream_call_ms), 2),
                       tool_calls=len(trace.get("tool_calls", [])),
                       npc_batch_ms=trace.get("l3_npc_batch", {}).get("elapsed_ms", 0), **details)
        except (AttributeError, TypeError):
            self.event("gm_diagnostics_metrics_unavailable")

    def failed(self, exc: Exception, stage: str):
        fields = {}
        if isinstance(exc, UpstreamFailure):
            fields["reason"] = exc.reason
            if exc.http_status is not None:
                fields["http_status"] = exc.http_status
        self.event("gm_turn_failed", elapsed_ms=elapsed_ms(self.request_started),
                   stage=stage, error_type=type(exc).__name__, **fields)


def elapsed_ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 2)


def read_events(directory: Path, turn_id: str | None, limit: int) -> list[dict]:
    events = deque(maxlen=limit)
    for suffix in [f".{i}" for i in range(BACKUPS, 0, -1)] + [""]:
        path = directory / (DIAGNOSTICS_FILE + suffix)
        try:
            with path.open(encoding="utf-8") as stream:
                for line in stream:
                    try:
                        entry = json.loads(line)
                    except json.JSONDecodeError:
                        continue  # The server may still be appending the final line.
                    if isinstance(entry, dict) and (turn_id is None or entry.get("turn_id") == turn_id):
                        events.append(entry)
        except FileNotFoundError:
            continue
    return list(events)


def main():
    parser = argparse.ArgumentParser(description="Export local GM diagnostics to a shareable JSON file.")
    parser.add_argument("--turn-id", help="Export events for this turn, including its retries.")
    parser.add_argument("--limit", type=int, default=200, help="Maximum events (default 200).")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not 1 <= args.limit <= 10000:
        parser.error("--limit must be between 1 and 10000")
    directory = Path(__file__).resolve().parents[1] / "logs"
    events = read_events(directory, args.turn_id, args.limit)
    if not events:
        parser.exit(1, "No matching GM diagnostic events found.\n")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    destination = args.output or directory / f"gm-diagnostics-export-{stamp}.json"
    try:
        with destination.open("x", encoding="utf-8") as output:
            json.dump(events, output, indent=2, ensure_ascii=False)
            output.write("\n")
    except OSError as exc:
        parser.exit(1, f"Cannot write export: {exc}\n")
    print(f"Exported {len(events)} events to {destination}")


if __name__ == "__main__":
    main()
