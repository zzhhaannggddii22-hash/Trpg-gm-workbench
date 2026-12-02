# Daggerheart Dice Result Template & Runtime Verification — Run 01

Date: 2026-12-02
Template: `DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md` v1.0
Rules baseline: Daggerheart Core / Chinese 1.3 terminology
Runtime source blobs:
- `chat_runtime_cli.py`: `3541f3c1b05d9533613ac1d1971aebf6e9ab45c4` (14,415 bytes)
- `roll_runtime.py`: `5dde0163b25b511f55bd98111d5ca11b6f61f402` (110,508 bytes)
Template blob: `bfb72c3ac9bb796fadb03255d27cb55a44ce8d57`

## 1. Python Runtime tests

Both canonical modules were loaded in the active Python 3.13.5 kernel and Git Blob SHA-1 hashes were recomputed from the actual loaded files. Both hashes matched the canonical Workbench blobs.

Deterministic injected dice were used only with `test_mode=true` for isolated acceptance tests:

| Case | Dice / inputs | Runtime result | Verified |
|---|---|---|---|
| Hope success | Hope 9, Fear 2, Trait +2, Difficulty 10 | Total 13, 希望成功, Hope +1 | PASS |
| Fear success | Hope 2, Fear 9, Trait +2, Difficulty 10 | Total 13, 恐惧成功, Fear +1 | PASS |
| Hope failure | Hope 9, Fear 2, Trait 0, Difficulty 20 | Total 11, 希望失败, Hope +1 | PASS |
| Fear failure | Hope 2, Fear 9, Trait 0, Difficulty 20 | Total 11, 恐惧失败, Fear +1 | PASS |
| Critical | Hope 6, Fear 6, Trait -1, Difficulty 20 | Total 11, 暴击成功, automatic success, Hope +1 | PASS |

Additional flow tests:
- PC Attack: Hope 8 + Fear 3 + Trait 2 = 13 vs Difficulty 10; successful Attack handed off to Damage. PASS.
- Damage: 1d6 result 4 + flat modifier 3 = 7 magic damage; player card preserved group, die, formula and pending application. PASS.
- Adversary attack: d20 15 + modifier 2 = 17 vs Evasion 10; hit. Player card correctly used the Adversary d20 component, not Duality Dice. PASS.
- Player projection allowlist checked; no host events or runtime snapshot were included in the player card. PASS.

## 2. Actual campaign-state read-only probe

The private campaign file was freshly read from `personal-context-archive/main`:
- Campaign: `daggerheart-the-unfinished-journey`
- Revision: 12
- Cangfa Hope 3/6, Stress 0/7
- GM Fear 0
- HP 0/6, Armor Slots 0/2

A production-mode `quick_roll` (no `test_mode`, no injected dice) was executed in Python against an in-memory copy of those current resource values. It returned:
- Hope d12 = 3; Fear d12 = 11
- 本能 +2; Difficulty 10
- Total 16; 恐惧成功
- Candidate state: GM Fear 0 → 1; Cangfa resources unchanged

This was a dry-run copy only. No player action was declared, so the result was not applied to the live campaign. The actual campaign remains revision 12 with Fear 0.

## 3. Host transaction verification

A test-only state document and matching receipt were written together using:
Git blobs → one tree based on the exact current private main tree → one commit → fast-forward-only update of `main` with `force=false`.

Both files were fetched again from main and checked:
- state Hope 3, Fear 1 and candidate revision 13 matched;
- receipt player-card total 16 and character-status revision 13 matched;
- commit was visible at the branch head.

The two temporary test files were then deleted in one cleanup commit. A final recursive tree read confirmed that neither probe file remains. No live campaign file was changed.

## 4. Concurrency collision test

Two sibling commits were constructed from the same private main parent:
- Candidate A updated main with `force=false`: success.
- Candidate B attempted to update main from the same stale parent with `force=false`: GitHub returned HTTP 422, `Update is not a fast forward`.
- A subsequent head read confirmed main remained at Candidate A; Candidate B did not overwrite it.
- The temporary winning probe file was removed in a cleanup commit and verified absent.

This verifies the production safety property: same-base concurrent writers cannot both replace main. The losing transaction must re-read the latest state/revision and be re-evaluated; it must never force-push or blindly reroll.

## 5. DIL template spot-check

The actual player-safe Runtime payloads were mapped to the v1.0 DIL hierarchy:
- Duality Roll: Hope/Fear dice, result badge, formula/total, Trait/modifier breakdown, resource deltas/current balances and pending notice.
- Damage: grouped dice, damage type, fixed modifier, total/formula and next step.
- Adversary attack: d20-only presentation with attack modifier and target Evasion; no Hope/Fear dice.

The conversation renderer uses supported DIL primitives; the GitHub file is the canonical layout and data-mapping source. This is a renderer spot-check, not a screenshot-based browser UI automation test.

## 6. Result and remaining activation boundary

PASS:
- Canonical Runtime source integrity.
- Five Duality result branches.
- Attack → Damage result path.
- Adversary d20 result path.
- Player-safe payload projection.
- Actual campaign-state read-only hydration.
- Isolated atomic state+receipt persistence and read-back.
- Fast-forward-only concurrent sibling-write rejection.
- Test artifacts cleaned from private main.

Not yet claimed:
- A production mutation against the live campaign. This is intentionally deferred until a real player action is authorized; the dry-run result must not alter the campaign.
- Automated pixel/screenshot validation of the ChatGPT DIL renderer.

Current production status: `BLOCKED_LIVE_CAMPAIGN_TRANSACTION_ON_FIRST_AUTHORIZED_ACTION`. The next actual player action can exercise the full production transaction without a fake test action or a manual resource change.
