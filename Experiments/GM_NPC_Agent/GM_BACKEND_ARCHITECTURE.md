# GM Backend Architecture — Research & Implementation Direction

> Date: 2026-12-04
> Status: Architecture decision for the next backend iteration; not a claim that these capabilities are already implemented.
> Scope: single-player, single GM runtime using the existing FastAPI service and current web client. Mobile client work is paused.

## 1. Research basis

Reviewed current public source/documentation from:

- `diceframe/diceframe` — current `main`: architecture, engineering rules, prompt/context construction, round processing, check planning, world-state ownership, lorebook retrieval, memory storage/summarization, and DF Agent implementation boundaries.
- `bwxnQAQ/longniang-trpg` — current `main`: GM tool loop, tool schemas/execution, scenario/world representation, prompt construction, AI transport, and persistence.

These projects are references for architectural patterns, not code dependencies. No source code is copied.

## 2. Findings worth adopting

### DiceFrame

1. **Single authority per fact/state.** The LLM may propose narrative or state changes; it must not become the owner of canonical world state. State writes pass through a server-owned application boundary.
2. **Context is composed, not dumped.** Prompt composition separates stable GM instructions, ruleset appendices, current state, recent history, worldbook results and memory. Context has explicit budgets and projections.
3. **Worldbook retrieval is not truth.** Keyword/semantic retrieval returns candidates; visibility, activation and token-budget rules still apply. Vector similarity never proves a fact or executes an event.
4. **Memory provenance matters.** Durable memory distinguishes deterministic/authoritative projections from model-extracted soft memories. Unknown provenance must not silently gain authority.
5. **Agent capabilities are registered and scoped.** Discoverable tools do not grant permission. A domain owner validates and executes actions; sensitive or destructive writes require explicit approval.
6. **Bounded history needs a loss-aware fold.** Preserve recent turns; fold older material into compact notes before discarding it. Keep structural IDs and state anchors intact.

### Longniang TRPG

1. **GM runs a bounded tool-call loop.** The model can call multiple independent tools, receive execution results, and continue reasoning; after the tool-round cap, it must narrate only from completed tool results.
2. **Tools have game semantics.** Dice, clue delivery, movement, NPC changes and state changes are explicit operations, rather than prose that the server tries to infer afterwards.
3. **Resolution is staged.** Mutations happen against a working copy and are committed only after the whole resolution succeeds; failures do not leave half-applied state.
4. **Prompt separates fixed instructions from changing state.** Scenario, characters, events, clues, player action and later events have distinct context sections.
5. **NPC knowledge is scoped.** NPCs know their authored starting knowledge and events they witnessed; they do not automatically know undiscovered clues or GM-only facts.

## 3. Decisions for our project

- Keep the existing FastAPI server, SQLite database and working web client. No mobile client work in this iteration.
- Keep the existing upstream model gateway; add orchestration above it rather than replacing transport.
- Build a modular GM backend, not a monolithic prompt function.
- First implement a single GM runtime. NPC simulation remains an internal GM capability; do not create independent NPC agents yet.
- Treat the current generic Sandbox as unbound: no campaign-specific mechanics, no invented dice, no formal campaign writes.
- Never allow model-generated prose alone to silently become canonical state.
- All source material is read-only. Session state and experimental events remain local until a later explicit save/export design.

## 4. Proposed request pipeline

```text
Web client
  -> GM request adapter
  -> Session resolver
  -> Input intent classifier (action / question / correction / OOC / other)
  -> Context assembler
       - stable GM core
       - bound system/campaign sources (only after explicit binding)
       - current scene and compact session state
       - recent turns + rolling session summary
       - triggered lore/NPC references with provenance and visibility
  -> Model orchestration loop
       - narrative response
       - or registered tool proposal
       - tool validation and execution
       - tool result returned to model
       - bounded number of iterations
  -> Output/protocol validation
  -> Session event/state persistence
  -> Stream response to web client
```

## 5. Backend modules to introduce

| Module | Responsibility | Must not own |
|---|---|---|
| `GMRuntime` | Orchestrate one GM turn | Canonical rules/state |
| `SessionStore` | Session identity, binding, lifecycle | Campaign truth |
| `ContextAssembler` | Build bounded, source-traceable context | Mutating state |
| `KnowledgeRetriever` | Keyword-first source retrieval; optional semantic later | Truth or event execution |
| `ToolRegistry` | Explicit tool schemas, scope and risk metadata | Implicit permission |
| `ToolExecutor` | Validate and execute registered operations | Arbitrary SQL/filesystem |
| `StateStore` | Persist accepted session state/events with provenance | Treating model guesses as fact |
| `MemoryService` | Summaries and soft memory candidates | Promoting soft memory to canon |
| `ModelGateway` | Provider/protocol streaming and usage metadata | GM policy |

## 6. Implementation sequence

### B0 — Session and context foundation

- Add a durable GM session associated with the existing conversation.
- Persist session mode, explicit system/campaign binding state, scene anchor, compact state and event provenance.
- Separate recent conversation history from rolling session summary.
- Expose a context-inspector endpoint: exact sources/sections, character counts, state revision and retrieval trace.
- Add bounded context assembly and deterministic fallback when optional retrieval is unavailable.

### B1 — Tool loop

- Add provider-neutral internal tool contracts.
- Implement bounded tool-call orchestration, duplicate-call detection, iteration cap, cancellation and structured errors.
- Start with safe read-only tools (inspect session, search bound knowledge).
- Add write proposals only after a server-owned state schema and confirmation flow exist.
- Keep existing plain chat and current GM single-response path compatible during migration.

### B2 — State and memory

- Use an append-only session event record for accepted changes, with source, actor, timestamp and revision.
- Keep derived compact state as a projection; avoid a second campaign canon.
- Summaries are explicitly marked as summaries, not source evidence.
- Model-extracted memory remains soft and may be contradicted; only deterministic accepted events can update authoritative session projections.
- Add export/restore tests before any Campaign write-back feature.

### B3 — Knowledge retrieval

- Begin with exact path/heading and keyword retrieval.
- Add optional embedding retrieval only if keyword retrieval demonstrably misses relevant materials.
- Retrieval output includes file/section identity, source revision, visibility and match reason.
- Retrieval results never override the authoritative campaign/system binding or grant permission to mutate state.

## 7. First test scenarios

1. A normal player action should be distinguished from an OOC question or correction.
2. The GM should use only sources explicitly bound to the session.
3. A tool proposal with an unknown ID, invalid arguments or stale revision must be rejected.
4. Two independent safe tools may execute in one model turn; dependent tools must wait for prior results.
5. A failed tool/model round must not leave partial state changes.
6. Repeated delivery of the same request must not duplicate committed events.
7. A long session must preserve recent dialogue and key accepted events without unbounded history growth.
8. A GM-private source must never enter a player-visible projection.
9. Unbound Sandbox mode must not invent system mechanics or campaign facts.
10. Existing non-GM chat requests must remain unchanged.

## 8. License and reuse boundary

Both reference repositories declare AGPL-3.0. We will study their public architecture and behavior, but this project will not copy their source code or prompt text. Implementations will be independently authored around our existing GM Workbench contracts. If a future proposal requires incorporating source code, review its license and distribution implications first.

## 9. Current implementation status

The existing v0.4 prototype currently provides:

- FastAPI + SQLite and the existing model gateway.
- GM-mode system prompt assembly from six generic GM Workbench files.
- A web client that is already available for testing.

It does **not yet** provide:

- A durable GM session/state model separate from conversation messages.
- A tool-calling loop or registered GM tool executor.
- A provenance-aware event ledger.
- A bounded rolling memory service.
- Context inspection at per-request granularity.
- Campaign/system binding and formal Preflight.

These are the backend priorities. The mobile client is out of scope for this iteration.
