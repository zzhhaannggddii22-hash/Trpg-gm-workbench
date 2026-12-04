# GM Agent P0 — Daggerheart Implementation Progress

Date: 2026-12-04  
Target package: local `TRPG-Agent-P0-Windows-v0.8-dev.zip`  
Workbench branch: `main`

## Verified local implementation

| Area | Result |
|---|---|
| Baseline | v0.7 source and 22 original tests were inspected; original suite passed before changes. |
| Durable turn | Added unique conversation/client-turn identity, persisted turn lifecycle, replay of completed response, and conflict rejection when a key is reused for different input. |
| Trusted history | GM mode rebuilds history from server-owned SQLite messages, not the client-supplied history array. |
| Atomic proposal | Proposal row and proposal event now commit in one SQLite transaction. |
| Tool output | Historical tool observations are excluded from inspect snapshots; model-facing outputs have 6k per-result / 12k per-turn character caps. |
| Delivery | Added status lookup and acknowledgement. The GM client acknowledges a committed response after receiving the stream. |
| Daggerheart | Added synthetic Core Set / Chinese 1.3 test binding, paired Runtime module loading, source revision binding, checkpoint persistence, operation receipts, expected-state revision checks, and player-card-only response projection. |
| Failure semantics | An uncertain operation is marked indeterminate and cannot be automatically rerun. |
| Performance visibility | Reuses one HTTPX connection pool per bounded tool loop and captures upstream call duration/provider usage where supplied. |
| Regression | 33 local pytest tests pass; Python compilation and JS syntax checks pass; extracted deployment ZIP passes all 33 tests. |

## Important boundaries

- The Daggerheart test fixture is synthetic. It does not represent a canonical character sheet or formal Campaign.
- Ordinary Daggerheart checks remain on the Workbench fast path and do not automatically call Python Runtime.
- The Runtime adapter is loaded from the configured local Workbench checkout. The paired source revision is recorded and mismatched checkpoint revisions are rejected.
- The GM response is committed before delivery, but the current SSE implementation still buffers until generation is complete. It is not genuine token streaming.
- If the process crashes after Runtime execution begins but before the result checkpoint commits, the receipt prevents a second roll, but the original random result may be unavailable. This remains a reliability gap.
- No real relay request was possible in the isolated development environment; no real-provider TTFT, usage, cost, or 30-turn narrative benchmark is claimed.
- Isolated L3 NPC speaker generation and strict knowledge filtering before model generation are not yet implemented.

## Remaining P0 gates

1. Close the Runtime random-result crash window with a durable pre-resolution randomness receipt or equivalent transaction-safe design.
2. Implement speaker-scoped NPC generation using only that NPC's allowed knowledge, and test cross-NPC / GM-secret non-disclosure.
3. Implement genuine upstream streaming and resumable delivery chunks without exposing uncommitted state.
4. Run real relay acceptance for tool calling, streaming, cancellation, usage and cost.
5. Run the 30-turn synthetic Daggerheart slice across at least three scenes and two cold restarts, then complete blind narrative evaluation.
6. Only after these pass, bind a real Campaign and canonical character data.
