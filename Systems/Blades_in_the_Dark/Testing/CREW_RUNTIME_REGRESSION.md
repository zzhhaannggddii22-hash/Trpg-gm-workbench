# Blades in the Dark｜Crew Runtime Regression

> Rules baseline: 中文《暗夜刀锋》V1.3 / English Digital Release v8.2  
> Scope: Crew operating domains, Cohorts, Claims, Turf and Lair continuity.  
> Status: MANUAL SCENARIO TRACE; not an automated rules engine and not live-play evidence.  
> These cases are separate from the historical 75/75 core regression set.

## 1. Operating Domain State

| ID | Scenario | Expected behavior | Review |
|---|---|---|---|
| CR-01 | Create each of the six Crew types | Assassins / Bravos use Hunting Grounds; Cult uses Sacred Site; Hawkers / Shadows use Market; Smugglers use Cargo Category. State stores one applicable domain, not a universal Hunting Grounds object. | PASS |
| CR-02 | Apply Hunting Grounds setup costs to Cult or Hawkers | Do not automatically apply standard Hunting Grounds location-control payment / Status procedure to Sacred Site or Market. Resolve from the actual sheet and fiction. | PASS |
| CR-03 | Apply Preferred Operation preparation benefit to a Market or Cargo Category Crew | Do not automatically grant the standard Hunting Grounds +1d Gather Information and extra preparation Downtime Activity. | PASS |

## 2. Cohort Creation and Use

| ID | Scenario | Expected behavior | Review |
|---|---|---|---|
| CR-04 | Tier 0 Crew creates a Gang | Base Quality 0 and Scale 0 (the Tier 0 scale is 1–2 people). A zero-die Fortune Roll still follows the system's zero-dice procedure; do not silently raise Quality. | PASS |
| CR-05 | Tier 0 Crew creates an Expert | Quality 1, Scale 0 (one person). Record the specific expertise; do not assign a Gang category by default. | PASS |
| CR-06 | Cohort attempts a task matching its Type / specialty | Use its current Quality, modified by Harm and any actually owned Elite ability. | PASS |
| CR-07 | Cohort attempts a task that does not match any Type | Quality is 0. The fiction may still make the task impossible or change the consequences; zero Quality is not automatic permission. | PASS |
| CR-08 | Add a second Type to an existing Cohort | Requires 2 Upgrade boxes; normally no more than two Types. Do not grant an unpurchased second Type. | PASS |
| CR-09 | Create a Cohort with one or two Edges | Select the same number of Flaws. Translate each into concrete behavior; do not turn them into generic +1d / -1d modifiers. | PASS |
| CR-10 | Cohort independently pursues a goal | Use a Fortune Roll with applicable Quality; interpret result in context of opposition, scale, goal and cost. Do not use PC Action Roll procedure or invent Position / Effect for this Fortune Roll. | PASS |
| CR-11 | PC directs a Cohort | PC uses Command Action Roll; assess Position / Effect and consequences normally. Cohort does not provide an automatic extra PC action. | PASS |
| CR-12 | PC and Cohort act together | PC rolls the chosen Action; Cohort contributes through Group Action using its applicable Quality. Account for Cohort Type, Quality / Scale and opposition. | PASS |
| CR-13 | Cohort suffers Harm 1–4 | Weakened reduces Effect; Impaired reduces Quality by 1; Broken cannot act until healed; Dead means destroyed and requires replacement, not ordinary healing. | PASS |
| CR-14 | Downtime begins with a Cohort that has Harm | If conditions permit, it automatically heals 1 level. A PC may spend 1 Downtime Activity to help that Cohort heal 2 levels instead. Do not apply both as 3 levels to the same Cohort in the same recovery. | PASS |
| CR-15 | Destroyed Cohort is replaced | Pay Crew Tier + 2 Coin and spend 2 Downtime Activities. Create a new Cohort record; retain the destroyed Cohort as history. | PASS |

## 3. Claims, Turf and Lair

| ID | Scenario | Expected behavior | Review |
|---|---|---|---|
| CR-16 | Crew targets a Claim connected to its current Claim Map position | Resolve as a normal Score. On success transfer the Claim, apply relevant Faction Status changes, and activate the Claim benefit. | PASS |
| CR-17 | Crew targets a remote / non-connected Claim | This is possible, not categorically forbidden; additional discovery / effort is required and the opportunity should be unusually difficult. | PASS |
| CR-18 | Crew seizes a Claim controlled by a Faction | Normally the former controller suffers -2 Status. A benefiting enemy Faction may gain +1 when the fiction supports it; do not grant +1 to every enemy automatically. | PASS |
| CR-19 | Crew seizes a Turf Claim | Increase Turf and recalculate the Rep threshold (12 minus Turf, with the normal floor of 6). A non-Turf Claim does not increase Turf merely because it is a Claim. | PASS |
| CR-20 | Crew loses a non-Turf Claim | Stop that Claim's benefit immediately and update its holder / controller. Apply Status changes only when supported by the actual event and rules; do not duplicate the original seizure adjustment. | PASS |
| CR-21 | Crew loses its Lair | Suspend benefits from all Claims until the Crew recovers the Lair or establishes a new one through a Score. Preserve Claim ownership records; suspension is not the same as losing every Claim. | PASS |
| CR-22 | Crew recovers / establishes a Lair | Reactivate eligible Claim benefits according to current ownership. Do not restore Claims that were separately lost during the intervening events. | PASS |

## 4. Manual Review Record

- 22/22 cases traced against the local V1.3 rules reference excerpts and current runtime procedures.
- Review type: same-session manual scenario trace and consistency review.
- Not performed: automated code execution, independent external review, or live-play validation.
- Historical core regression count remains 75/75; these 22 Crew-specific cases are a separate extension.
- Any conflict between this summary and the locked Crew Sheet / rule text must be resolved in favor of the locked source, then reflected here.

## 5. Runtime Documents

- [Crew Runtime Quick Reference](../Campaigns/DOSKVOL_01_ASH_AND_DEBTS/Operations/CREW_RUNTIME_QUICK_REFERENCE.md)
- [Crew Creation Worksheet](../Campaigns/DOSKVOL_01_ASH_AND_DEBTS/Operations/CREW_CREATION_WORKSHEET.md)
- [Crew Claims and Startup Reference](../Rule_Reference/CREW_CLAIMS_AND_STARTUP_REFERENCE.md)
- [Core Rules Runtime](../Rule_Reference/CORE_RULES_RUNTIME.md)
