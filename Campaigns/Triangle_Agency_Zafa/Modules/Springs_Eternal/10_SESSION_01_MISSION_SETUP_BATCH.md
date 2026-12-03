# Runtime Batch Manifest｜Springs Eternal / SESSION_01 Mission Setup

- Batch ID: `triangle_agency_zafa/springs_eternal/session_01/batch/mission_setup_001`
- Target branch: `main`
- Base Git Commit: `ce37674dff120fd39e28508af4a89d5bcf7ab55d`
- Base Runtime blob: `edf87b76a35bc0573af88b7feb636386eab7a0ac`
- Target Runtime revision: `SE01-R001`
- Campaign / Module / Session: `triangle_agency_zafa / springs_eternal / SESSION_01`
- Mission identity: `springs_eternal/mission_01`
- Visibility: GM_ONLY
- Recipient scope: NOT_APPLICABLE
- Payload fingerprint: NOT_AVAILABLE (no aggregate fingerprinting tool used)

## Event Set

| Event ID | Meaning | Projection targets |
|---|---|---|
| `triangle_agency_zafa/springs_eternal/mission_01/chaos_pool_created_001` | Create this mission's Chaos Pool at 0 | Runtime State; Resource Ledger |
| `triangle_agency_zafa/springs_eternal/mission_01/branch_starting_chaos_granted_001` | Apply the 0–10 Branch row grant (+0) as a separate transition | Runtime State; Resource Ledger |
| `triangle_agency_zafa/springs_eternal/mission_01/weather_setup_001` | Record Weather Event count = 0; no weather dice/events occur | Runtime State; Resource Ledger |

## Verified Inputs

- Campaign Binding: Triangle Agency 中文 v22; Chaos Runtime ENABLED for all modules in this Campaign.
- Campaign State: Main City Headquarters (not Central City); Branch Loose Ends = 0.
- v22 printed page 165, 0–10 row: Starting Chaos 0; Weather Events 0; cumulative restriction = only Agency employment contract.
- Mission setup procedure: create Pool at 0, then apply Starting Chaos as a separate grant.
- No previous mission Pool exists; this is the first mission in this Campaign.
- Character resource baselines read from the current official Zafa and Lauren character cards. Character cards remain authoritative; Resource Ledger records this as the mission opening reference, not a replacement authority.
- Prep Rule Validation: CLOSED.
- Prep QA: NOT RUN as a separate formal QA pass. The documented second-pass review is same-model review, not an independent QA claim. Prep QA is optional and its window closes when this first Session Preflight is executed.

## Apply Plan

1. PREPARE: save and read back this manifest before changing Runtime State or Resource Ledger.
2. APPLY: publish Runtime revision `SE01-R001` and the three setup event projections to the two authoritative targets.
3. RECONCILE: independently fetch both targets from `main`; verify event identity, pool creation/grant order, current balance, branch row, weather count, resource baseline references, and NOT ENTERED boundary.
4. PUBLISH: only after all required targets read back correctly, mark the batch PUBLISHED below.

## Acceptance Gates

- [ ] Pool creation at 0 and +0 grant are separate ledger transitions.
- [ ] Weather Event count 0 is recorded; no weather dice were rolled.
- [ ] Runtime remains NOT ENTERED; no scene or game time has been created.
- [ ] Zafa and Lauren opening resource baselines are reconciled to their character cards.
- [ ] Both authoritative targets are independently read back from main.

## Result

- Artifact Commit: PENDING
- Readback: PENDING
- Gate Results: PENDING
- Batch State: PREPARED
