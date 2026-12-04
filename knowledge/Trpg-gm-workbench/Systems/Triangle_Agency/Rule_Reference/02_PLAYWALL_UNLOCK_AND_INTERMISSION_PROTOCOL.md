# Playwall Unlock & Intermission Integrity Protocol

> System: `triangle_agency`  
> Ruleset: 《三角机构》中文 v22  
> Authority: system-specific execution protocol; the full rulebook and the active Campaign's approved house rules remain authoritative.  
> Scope: all Work/Life Balance track marks, Playwall authorization, document handling, and intermission reconciliation.

## 运行摘编

以玩家实际标记并含文档代码的格授权该代码。分别结算标记、Time、私有阅读与各项收益，按中文 v22 核对应有顺序。记录授权、获取与应用状态，重复恢复时按原格和原事件去重。

## 1. Governing rule

A Playwall document is authorized by a **marked track box that actually contains that document's code**. The code on the marked box—not the track name, character questionnaire, promotion label, mission narrative, or a GM's expectation—controls access.

The Chinese v22 rulebook's Spending Time section (printed p.123) states that when a marked box contains a Playwall document code, the Agent is authorized to find and privately read that document and obtain its listed benefits. The Work/Life Balance sheet (VISUAL_299) separately instructs the table to visit documents matching codes that were marked.

Therefore:

- Check every box mark, not only marks produced by spending Time.
- A free Competency mark from Mission MVP, a free Anomaly mark from Probation, and any other rule-authorized box mark can unlock a code if the marked box contains one.
- A crossed-out box is unavailable; crossing it out does not unlock its code.
- An ordinary benefit that does not mark a box (for example, the Participant connection increase) does not unlock a Playwall document.
- Never read ahead, browse adjacent codes, or treat a code printed elsewhere on the character sheet as authorization.

## 2. Separate the mark event from the Time transaction

### Spending Time

For each actual Time expenditure:

1. Confirm the Campaign's available-Time balance and the chosen track.
2. Mark the earliest available, unmarked box on that track.
3. Cross out one last available box from each of the other two tracks, as required by the rulebook.
4. Apply the chosen track's printed primary benefit.
5. Inspect the newly marked box for a Playwall code and run §3.
6. Record the complete transaction before proceeding to the next Time expenditure.

A Campaign house rule may change **when/how much Time is awarded**. It does not silently change what a marked box does, the cross-out rule, or Playwall authorization. Record the house rule in the Campaign's adjudication file and apply it only within that Campaign.

### Other mark sources

- **Mission MVP:** mark one Competency box; do not cross out boxes on the other tracks. Check the marked box for a code.
- **Probation:** mark one Anomaly box; do not cross out boxes on the other tracks. Check the marked box for a code.
- **Other explicit rule effects:** if they instruct the Agent to mark a Work/Life Balance box, apply the code check unless that rule explicitly overrides it.
- **Participant:** its Connection increase is not a track mark and does not itself unlock a document.

Do not assume a free mark is exempt from Playwall. Do not assume a Time mark is the only way to unlock a document.

## 3. Mandatory Playwall handling for every newly marked box

For each marked box, record and resolve:

1. **Track and exact box position** (1–30, following the printed path direction).
2. **Mark source**: TIME_SPEND / MISSION_MVP / PROBATION / OTHER_RULE.
3. **Code printed in that exact box**: exact code or NONE.
4. **Authorization result**: UNLOCKED / NO_CODE / BLOCKED_OR_UNKNOWN.
5. If unlocked, retrieve **only that exact document** from the authorized v22 source and verify its identity/version.
6. Resolve the document's listed benefits and conditions. Apply only effects whose prerequisites are met; record effects as APPLIED / PARTIAL / DEFERRED / NOT_APPLICABLE / UNKNOWN. Do not silently grant future, conditional, or purchasable benefits.
7. Preserve GM-only information boundaries in player-facing narration and notes. Do not expose neighboring or locked documents, and do not turn document retrieval into automatic disclosure of every GM-only detail.

### Single-player default

This Campaign framework currently runs with one player. Once a code is unlocked, the GM may retrieve and read the **entire exact authorized document** directly, use it to adjudicate the character's benefits, and prepare any required scene. Do not wait for a separate player-private-read confirmation or track whether the player chose to share the document with other players; neither is a progression gate in a one-player game. Present the information and effects that belong in the player's experience at the appropriate time, while keeping genuinely GM-only secrets and future conditional content within their normal boundaries.

The rulebook's private-reading and player-controlled-sharing distinction remains the default for multiplayer tables. If a Campaign later becomes multiplayer, restore that table's player-private access and disclosure handling explicitly. This single-player simplification changes recordkeeping and execution only; it does **not** change which box unlocks a document, permit browsing adjacent codes, or waive any document prerequisites.

If a newly authorized document cannot be retrieved or its source/version cannot be verified, record BLOCKED_OR_UNKNOWN and pause only effects dependent on it. Do not infer the content from a later document, a wiki, model memory, or an adjacent code.

## 4. Code lookup and source discipline

- Use the exact Work/Life Balance sheet and the current character's actual marked/crossed-out state.
- Follow the printed track path; do not sort codes alphabetically or assume a code list is the path order.
- The Competency track's reconstructed path in v22 proceeds from the upper-left start across the top row, turns at the right, then returns along the bottom row from right to left. Its Playwall codes occur at marked positions 3, 6, 9, 12, 15, 18, 21, 24, and 27: **A3 → D4 → G3 → J3 → N3 → Q3 → T3 → W8 → Y2**.
- Reality and Anomaly codes must be read from the exact v22 track diagram and the actual character sheet. Do not infer their box positions from an unordered list of codes. If the diagram/character sheet is unavailable or ambiguous, keep the position/code UNKNOWN until verified.
- ARC self-assessment codes (for example, the codes printed beside Anomaly questionnaire answers) are not Work/Life Balance marks and do not authorize those documents.

## 5. Intermission sequence

Run this sequence whenever the Campaign reaches its authorized growth point:

1. Confirm the module is closed and determine which rewards/penalties actually apply.
2. Reconcile persistent resources and automatic module-end resets according to the Campaign's resource-scope rules.
3. Determine Time awarded under the active Campaign rule; record award and available balance separately.
4. Determine all applicable Superlatives and their free track marks.
5. Resolve each mark as an independent event in actual order. For each mark, apply cross-outs if and only if required, grant its track benefit, and check its code.
6. Read and resolve newly unlocked Playwall documents before moving to later dependent choices.
7. Complete required scenes and player choices. Do not convert a proposed plan into a completed event.
8. Update the character sheet, Work/Life Balance sheet, Campaign Playwall ledger, relevant module Runtime/Session records, and Player Notes projection as applicable.
9. Independently read back the updated records and reconcile every mark, code, document, effect, and balance.
10. Close the intermission only when no required mark/document/effect is pending or explicitly recorded as BLOCKED/DEFERRED with a reason.

A module may be narratively closed while its intermission remains OPEN. Do not begin the next module's Preflight as though growth were complete if a mandatory Playwall item remains unresolved.

### 5.1 Intermission as playable experience

The transaction sequence in §5 is mandatory for mechanical integrity. It does not require the intermission to be presented as a dry checklist or a single reward screen. Use the system's Life Scene, Work Scene, and Power Scene concepts as playable scene forms, guided by the character, campaign state, relationships, and the actual aftermath of the closed module.

**Scene selection**
- A **Life Scene** may follow the Agent into home, relationships, community, food, rest, errands, or personal obligations.
- A **Work Scene** may show colleagues, department culture, management, reports, evaluations, internal requests, institutional routines, or friction between departments.
- A **Power Scene** may explore the Agent's relationship with Reality, their Anomaly, abilities, identity, or the consequences of power.
- A single scene may combine these concerns. A break may also be handled briefly when there is no meaningful scene to play. Do not force all three scene types into every intermission or assign a fixed scene quota.

**Make scenes responsive and alive**
- Let established NPCs act from their own goals, relationships, knowledge, schedules, and current circumstances. They may contact the Agent, invite them somewhere, ask for help, disagree, share ordinary life, or remain occupied with their own affairs.
- Give the player room to initiate, decline, negotiate, investigate, experiment, socialize, or simply spend time. NPC initiative creates an opportunity, not an obligation or a decision on the player's behalf.
- Let institutional absurdity emerge from specific policies, procedures, workplace habits, and people taking their jobs seriously. Do not make every interaction a joke or invent arbitrary bureaucracy to obstruct the player.
- A scene does not need to hide a clue, foreshadow the next mission, or change a relationship score. Ordinary life and quiet recovery are valid outcomes.
- Preserve the distinction between a character's lived experience, what the player has been shown, NPC private knowledge, and GM-only information.

**Mechanical boundary**
- A scene is not itself a Time expenditure, track mark, reward, purchase, recovery, or automatic passage of in-game time.
- Resolve every actual Time spend, track mark, cross-out, Playwall authorization, benefit, purchase, and resource change through the relevant rule and ledger procedure. A scene may frame a choice, but it cannot silently commit it.
- Do not narrate a proposed purchase, planned conversation, intended training, or possible ability use as completed. Wait for the player's choice and verify prerequisites before applying the state change.
- Required official procedures remain required even when the scene is fast-forwarded. Optional narrative scenes remain optional even when they would be entertaining.
- The player may request either a concise mechanical summary or a fully played scene. Respect the requested level of detail.

**Closeout and handoff**
- Before closing the intermission, confirm all mandatory marks and exact-code Playwall documents have been resolved or explicitly marked BLOCKED/DEFERRED with reasons.
- Record only decisions and events that actually occurred. Keep unresolved offers, plans, and player choices open.
- Preserve the character's current resources, track state, relationships, NPC commitments, time anchor, and next-module readiness in the existing authoritative records; do not create a parallel intermission ledger.

## 6. Required ledger fields

Each mark event must preserve:

- `mark_event_id`, Campaign, module, and source Session/event;
- track, exact box position, prior state, new state;
- mark source and whether Time was spent;
- cross-outs applied to the other tracks, including exact positions;
- track benefit and its application status;
- exact Playwall code or NONE;
- authorization, source document/version, and retrieval status;
- document effects: APPLIED / PARTIAL / DEFERRED / NOT_APPLICABLE / UNKNOWN, with evidence for consequential applications;
- character-sheet / Runtime / Player Notes synchronization references.

Do not invent historical applications or player choices. In the single-player default, a separate private-read receipt or player-sharing record is not required; retain UNKNOWN / NOT_RECORDED only for facts that materially affect authorization, effects, or campaign continuity. Corrections are append-only; do not erase the original history.

## 7. Failure handling

- **A marked code was not checked:** intermission integrity failure. Stop dependent progression, reconstruct the mark from source records, then retrieve only the now-authorized document and resolve it.
- **A code was unlocked but document effects were omitted:** append a corrective entry; preserve what the player already experienced; do not rewrite prior scenes.
- **A document was read before authorization:** record the access incident; do not treat the content as player/character knowledge or grant its effects. Follow the Campaign's incident protocol.
- **Track position or source evidence is missing:** do not guess. Keep the affected mark/document status UNKNOWN and request/locate the authoritative sheet or historical evidence.
- **A historical audit has incomplete evidence:** distinguish confirmed omission from missing proof. Absence of a log entry is not proof that the document was never read; applied benefits may be corroborating evidence but should be identified as such.

## 8. Rule references

- 《三角机构》中文 v22, printed p.123, “Spending Time”.
- 《三角机构》中文 v22, printed pp.127–128, “Competency in Detail” and related track rules.
- 《三角机构》中文 v22, printed p.134, Mission Superlatives (MVP / Probation / Participant).
- Work/Life Balance sheet, `VISUAL_299`, including the instruction to visit documents matching marked codes.
- Playwalled Documents section, beginning at printed p.198.

This protocol operationalizes those rules; it does not replace the rulebook or authorize any currently locked document.
