# Runtime Batch Manifest｜Springs Eternal / SESSION_01 Mission Setup

- Batch ID: `triangle_agency_zafa/springs_eternal/session_01/batch/mission_setup_001`
- Target branch: `main`
- Base Git Commit (before PREPARE manifest): `ce37674dff120fd39e28508af4a89d5bcf7ab55d`
- PREPARE manifest commit: `4b0aa6b6955fcfcd2c186e06b22ab3a18efa07d9`
- Base Runtime blob: `edf87b76a35bc0573af88b7feb636386eab7a0ac`
- Target Runtime revision: `SE01-R001`
- Campaign / Module / Session: `triangle_agency_zafa / springs_eternal / SESSION_01`
- Mission identity: `springs_eternal/mission_01`
- Visibility: GM_ONLY
- Recipient scope: NOT_APPLICABLE
- Payload fingerprint: NOT_AVAILABLE (no aggregate fingerprinting tool used)

## Change Set

| Path | Base blob SHA | Purpose |
|---|---|---|
| `Campaigns/Triangle_Agency_Zafa/Modules/Springs_Eternal/03_RUNTIME_STATE.md` | `edf87b76a35bc0573af88b7feb636386eab7a0ac` | Preflight result and mission setup checkpoint; remains NOT ENTERED |
| `Campaigns/Triangle_Agency_Zafa/Modules/Springs_Eternal/08_RESOURCE_LEDGER.md` | `953c2c5e40d95db8bb64c4bb29868b6bc0cf17ac` | Pool transitions and opening resource reconciliation |
| `Campaigns/Triangle_Agency_Zafa/Modules/Springs_Eternal/07_SOURCE_AND_RULE_CROSSCHECK.md` | `96852ad11f7195a09d164317c9b35a52c955ce98` | Record Preflight completion and optional Prep QA skip/closure |
| `Campaigns/Triangle_Agency_Zafa/Modules/Springs_Eternal/README.md` | `f4c62f84ad825b8ec75a1b37270ffbf0911daf7b` | Project current preflight lifecycle status |
| `Campaigns/Triangle_Agency_Zafa/README.md` | `067045965cb15e6ba42ef942fed6f1dfda69cd0c` | Project current Campaign startup status |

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

The batch is published as one Git commit using a tree/commit/ref update with an expected main HEAD (compare-and-swap).

## Acceptance Gates

- [x] Pool creation at 0 and +0 grant are separate ledger transitions.
- [x] Weather Event count 0 is recorded; no weather dice were rolled.
- [x] Runtime remains NOT ENTERED; no scene or game time has been created.
- [x] Zafa and Lauren opening resource baselines are reconciled to their character cards.
- [x] Runtime State and Resource Ledger independently read back from main; Campaign State, Crosscheck and both README projections also reconciled and read back.

## Result

- Artifact Commit: `d86c2f7cb78f8ed17c9e0ecea1bb017a3b7bced6` (atomic five-file initial checkpoint)
- Projection Reconciliation Commit: `140f5cd9a491d70d37cd4f7adc1b8e2fa066aa96` (Campaign State, Crosscheck, Module README, Campaign README)
- Readback: PASS — Runtime State, Resource Ledger, Source & Rule Crosscheck, Campaign State, Module README and Campaign README fetched independently from main and checked against the setup events and NOT ENTERED boundary.
- Gate Results: PASS — all five acceptance gates satisfied.
- Batch State: PUBLISHED
