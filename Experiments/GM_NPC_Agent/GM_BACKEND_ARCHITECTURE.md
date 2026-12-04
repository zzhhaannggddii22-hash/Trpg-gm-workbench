# GM Backend Architecture — Research & Runtime Decisions

> Date: 2026-12-04
> Status: Implementation direction and verified local runtime status
> Scope: single-player GM backend using the existing FastAPI service, SQLite and current web client. Mobile work is paused.

## 1. Purpose and governing principle

This work does **not** redesign, simplify or replace our GM Skill, NPC simulation Skill, narrative Skill, runtime protocols or Campaign canon.

The existing Trpg-gm-workbench materials remain the behavioral authority. The backend's job is to make those materials usable at the right time, preserve state and provenance, provide bounded tools, and keep ordinary interaction efficient. A successful architecture must improve operational reliability without flattening GM/NPC performance or adding procedural friction to normal play.

Other repositories are architecture references only. No source code or prompt text is copied.

## 2. Research references

Reviewed public source/documentation from:

- `diceframe/diceframe`: context composition, world-state ownership, retrieval, memory provenance, bounded history and agent boundaries.
- `bwxnQAQ/longniang-trpg`: bounded tool-call loop, semantic tools, staged execution, scenario/world separation and NPC knowledge boundaries.

Useful patterns adopted:

1. The model may propose or narrate; the runtime owns persisted state and validates writes.
2. Context is composed from separately traceable sources rather than dumping the whole repository.
3. Retrieval results are references, not facts; source scope and visibility remain authoritative.
4. Recent dialogue and structural state anchors must survive history folding.
5. Tool capability is explicitly registered and scoped. A tool being available does not imply write permission.
6. Tool loops are bounded, duplicate-aware and fail without partially committing state.

## 3. Project decisions

- Keep the existing FastAPI, SQLite, upstream gateway and working web client.
- Preserve the existing GM/NPC/Narrative Skills as the authoritative behavioral baseline. Do not rewrite them as part of backend implementation.
- Implement one GM runtime first. NPC simulation is an existing GM capability; do not create a second autonomous NPC agent layer merely for architectural fashion.
- Keep Sandbox unbound unless a system/campaign is explicitly bound. Never invent rules, campaign facts or formal Preflight completion.
- Model narration, player input and tool observations are event records with provenance; narration alone never becomes canonical state.
- Source material is read-only. Session events/state stay local; no automatic GitHub or Campaign write-back.
- Keep the current web UI as the test surface. No mobile/PWA work in this iteration.

## 4. Runtime pipeline

```text
Web client
  -> request adapter / conversation resolver
  -> GM Session resolver
  -> context assembler
       - existing GM Skills and selected sections
       - explicit session binding (none in generic Sandbox)
       - session state and event projection
       - bounded recent dialogue and labelled historical excerpt
       - scoped knowledge retrieval with source provenance
  -> bounded model orchestration
       - final narrative, or registered tool calls
       - schema validation / permission checks
       - read-only retrieval / inspection
       - optional state proposal -> explicit player approval -> state projection
       - bounded continuation / finalization without further tools
  -> event persistence (idempotent)
  -> OpenAI-compatible response / SSE
```

## 5. Runtime responsibilities

| Component | Owns | Must not own |
|---|---|---|
| GM Runtime | Turn orchestration and protocol | Campaign canon or GM policy |
| Session Store | Session identity, binding, lifecycle | Campaign truth |
| Context Assembler | Bounded, source-traceable prompt context | State mutation |
| Knowledge Retriever | Scoped source excerpts and retrieval trace | Declaring retrieved text true |
| Tool Registry | Tool schemas, scope and risk metadata | Implicit permission |
| Tool Executor | Validated registered operations | Arbitrary SQL/filesystem access |
| State/Event Store | Local session projection and append-only events | Treating prose as canon |
| Memory Service | Historical excerpts and summary metadata | Promoting soft memory to canon |
| Model Gateway | Provider protocol, timeout and transport | GM policy |

## 6. Implementation status

### Implemented in local runtime v0.7

- Durable `gm_sessions` associated one-to-one with existing conversations.
- `gm_events` provenance ledger with idempotency keys.
- Optimistic state revision checks for explicit local API state updates.
- Context Inspector with source list, section headings, content revision hashes, character counts, history window, summary state and event count.
- Existing six generic GM Workbench sources are loaded without changing their contents.
- Bounded recent-history context and deterministic historical excerpts explicitly labelled non-canon.
- Provider-neutral internal tool registry:
  - `inspect_session` — read session state and recent events.
  - `search_knowledge` — retrieve from the six generic GM sources only.
  - `propose_state_change` — create a pending local state proposal; never applies it.
- Explicit proposal approval/rejection endpoints. Approval requires the exact base state revision; stale proposals are rejected. Only approval creates a `user_approved` / `system_applied` event and increments the state revision.
- Responses API and Chat Completions tool-call protocol adapters.
- Bounded tool rounds, duplicate-call detection, structured tool errors and a final no-tools narration request at the iteration cap.
- GM narration and player inputs are recorded with provenance and request-level idempotency.
- Existing non-GM chat path remains a direct upstream pass-through.
- Existing browser client remains the test client; GM stream response uses SSE framing.

### Deliberately not enabled

- No direct model write access to session state, source files, Campaign canon or GitHub. State mutation is only possible after a player-approved proposal or explicit local API update.
- No formal campaign/system binding or Preflight UI.
- No automatic model-generated rolling summaries. Current history folding uses deterministic excerpts and labels them as non-authoritative.
- No vector database or embedding retrieval; keyword retrieval is the initial implementation.
- No independent NPC Agent or multi-agent orchestration. The existing NPC Skill remains part of GM capability; separate NPC execution should be added only if a later test demonstrates a real need.
- No formal Campaign write-back, source-file mutation or GitHub mutation from the runtime.

## 7. Automated acceptance coverage

Current local suite: **22 automated tests passing twice consecutively**. Coverage includes:

1. Session creation and one-to-one conversation association.
2. State revision conflict rejection and provenance of approved changes.
3. Context Inspector source loading, section/revision trace and missing conversation handling.
4. Read-only tool scope and exclusion of unbound Campaign files from Sandbox retrieval.
5. Responses API tool-call round trip, including function-call output.
6. Chat Completions multi-tool ordering and tool result messages.
7. Tool argument validation and rejection of unknown/write tools.
8. Pending state proposal, explicit approval/rejection, stale revision rejection and idempotency.
9. Iteration cap and final narration with tools disabled.
10. Duplicate tool-call blocking and event idempotency.
11. Provider timeout propagation.
12. GM route event recording without promoting narration into state.
13. SSE frame delimiters.
14. Incremental deterministic history folding and summary provenance.
15. Plain chat regression for both Responses and Chat Completions paths.
16. Context-budget overflow fails explicitly instead of silently dropping sources.

All automated tests use an isolated temporary SQLite database and a mocked model gateway. They verify runtime logic and protocol construction, not the user's live relay's support for function calling. A real-gateway smoke test remains part of final unified acceptance.

## 8. Final unified acceptance

Before asking the user to perform any high-cost roleplay test, complete:

- Full automated regression suite on an isolated temporary SQLite database.
- Responses and Chat Completions adapter tests.
- Session/state/event/summary migration and restart persistence tests.
- Retrieval scope and source provenance tests.
- Tool-loop bounds, duplicate calls, malformed arguments, provider failures and timeout tests.
- Proposal approval, rejection and stale-revision tests.
- Plain chat regression and browser SSE compatibility tests.
- Packaging checks: no `.env`, API key, database, local knowledge clone or runtime logs in the update archive.
- Windows deployment layout and manual-workbench-folder compatibility checks.

Only after those pass, provide one update package and one concise unified acceptance script for the user. Live provider tool-call support must be reported separately from mocked protocol tests.

## 9. License and reuse boundary

The reference projects declare AGPL-3.0. Their architecture and observable behavior are research references; this project independently implements its own runtime around the existing GM Workbench contracts. Do not copy source code or prompt text without a separate license review.
