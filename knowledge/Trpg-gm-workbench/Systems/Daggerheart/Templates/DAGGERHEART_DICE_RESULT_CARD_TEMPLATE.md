# Daggerheart Dice Result Card — Canonical Render Template

> Template version: 1.0
> Status: Canonical system-level dice-result template
> Rules baseline: Daggerheart Core Set / Chinese 1.3 terminology
> Scope: all Daggerheart campaigns, all PC and Adversary rolls, damage, resource and follow-up result cards
> Renderer: ChatGPT response using supported DIL primitives
> Data authority: committed player-safe `player_card` and `character_status` from the canonical Runtime host receipt

This is the required visual source for every Daggerheart dice/result presentation in tests and actual play. It is separate from the PC character-sheet template. Do not substitute another system's dice UI, a generic Markdown table, or an improvised card.

## 1. Non-negotiable rendering rules

1. Render only after the host has confirmed the campaign state + receipt commit and read-back.
2. Use the exact `player_card.component` and `player_card.data` returned by the Runtime. Never recalculate, reroll, rename a result, infer missing fields or fabricate a delta.
3. Do not pass `host_events`, `runtime_snapshot`, internal IDs, GM payloads or private binding fields into the player renderer.
4. Keep Hope and Fear dice visually distinct and separately labelled. A result must remain understandable without color.
5. Show the total and formula prominently; show each modifier by source. Never compress all modifiers into one unexplained number.
6. Show resource changes as before → signed delta → after. If unchanged, show “无变化”; do not hide zero changes when the payload includes them.
7. Hide Difficulty when the player-safe payload omits it. Do not recover hidden Difficulty from private fields.
8. Show only the next actionable step returned by the payload. Do not invent a confirmation button when no player choice exists.
9. If the payload lacks a field, omit that row or show the explicit unavailable state; never fill it from an old card.
10. Render multiple `player_cards` in returned order. Each card remains a distinct stage; do not merge attack, damage and damage-application results into one invented result.
11. On an unknown component, use the compact safe fallback in §7 while preserving all supplied public data. Never guess a component-specific mechanic.
12. This template is display-only. Controls that mutate Hope, Fear, HP, Stress or Armor must use a separately authorized host transaction; the result card itself is not a state editor.

## 2. Visual hierarchy

- **Header:** small system / roll-type eyebrow; action headline; result badge.
- **Dice stage:** two equally prominent labelled dice for Hope and Fear. If a situational d6 exists, place it below as a secondary die. Help dice remain individually labelled.
- **Outcome stage:** total is the largest numeric element; formula directly beneath; success/failure/result label remains textual.
- **Breakdown:** Trait, Experiences, modifiers, Difficulty (only if player-visible), and any damage-roll handoff.
- **Resource stage:** compact delta rows for Hope, Fear and Stress, including before / change / after when derivable from the same committed projection. Do not derive “before” by reading stale chat state; if only delta/current are supplied, display delta and current.
- **Next step:** pending notice or explicit next flow, if present.
- **Footer:** optional status / source note. Never expose internal roll_id, event_id, revision, commit SHA or private state.

Visual tone: restrained dark-neutral surfaces, clear spacing, one accent per semantic category. Avoid decorative gradients, oversized emoji, fake 3D dice, and excessive badges. Hope and Fear may use different accent colors, but always retain their text labels.

## 3. Canonical player-safe data mapping

### DaggerheartRollCard

| Display element | Source path | Rule |
|---|---|---|
| Headline | `data.headline` | Exact text |
| Result badge | `data.result` | Exact text |
| Hope die | `data.dice.hope` | Label “希望骰 · d12” |
| Fear die | `data.dice.fear` | Label “恐惧骰 · d12” |
| Situational die | `data.dice.situational_die` | Render only when non-null; include `situational_die_type` |
| Help dice | `data.dice.help[]` | One small d6 per helper die; never collapse their individual faces |
| Selected bonus die | `data.dice.selected_bonus_die` | Display the selected die value and source only when supplied |
| Trait | `data.choices.trait` | Name and signed value |
| Modifiers | `data.choices.modifiers[]` | Preserve source labels and values |
| Experiences | `data.choices.experiences[]` | Preserve names and values |
| Difficulty | `data.choices.difficulty` | Only if present in player-safe payload |
| Formula | `data.choices.formula` | Exact formula string |
| Total | `data.choices.total` | Exact numeric total |
| Damage handoff | `data.choices.damage_roll_required` | Show next damage stage only when true |
| Resource deltas | `data.resource_changes` | Hope / Fear / Stress and any supplied costs |
| Current resources | `data.current_resources` | Display exact current values |
| Narrative | `data.narrative` | Only when non-null |
| Pending notice | `data.pending_notice` | Exact next-step notice |

### DaggerheartDamageCard

Use the same card frame, but replace the dual-dice stage with the damage dice groups supplied by the payload. Show damage type, dice faces, fixed modifier, total, threshold/result and Armor choice only when present in the player-safe payload. Never infer damage from the prior attack card.

### DaggerheartAdversaryAttackCard

Use a separate **敌方攻击 · d20** stage. Show d20 face(s), attack modifier, target Evasion, total and hit/miss only when the player-safe payload supplies them. Do not display Hope/Fear dice or imply that this adversary attack generated Hope/Fear.

### DaggerheartResourceCard / RestCard / DeathMoveCard / CountdownCard

Use the same header, outcome, resource-delta and next-step hierarchy. Omit the dual-dice panel unless the payload explicitly contains dice. Keep the card type visible in the eyebrow.

## 4. Canonical DIL component blueprint

The following is the canonical composition. Replace each `{{path}}` placeholder with the corresponding value from the committed player-safe payload; omit optional rows when absent. The blueprint is expanded into supported DIL components in the assistant response, not imported as executable code.

```jsx
<card padding={3} gap={3}>
  <row align="center" justify="between">
    <col gap={1}>
      <text size="xs" color="secondary">匕首之心 · {{roll_type}}</text>
      <title size="lg">{{headline}}</title>
    </col>
    <badge>{{result}}</badge>
  </row>
  <grid columns={2} gap={2}>
    <grid-item>
      <box border radius="lg" padding={3} gap={1}>
        <text size="xs" color="secondary">希望骰 · d12</text>
        <title size="2xl" tabularNums>{{dice.hope}}</title>
      </box>
    </grid-item>
    <grid-item>
      <box border radius="lg" padding={3} gap={1}>
        <text size="xs" color="secondary">恐惧骰 · d12</text>
        <title size="2xl" tabularNums>{{dice.fear}}</title>
      </box>
    </grid-item>
  </grid>
  <box background="surface-secondary" radius="lg" padding={3} gap={1}>
    <text size="xs" color="secondary">最终结果</text>
    <title size="2xl" tabularNums>{{choices.total}}</title>
    <text>{{choices.formula}}</text>
  </box>
  <divider color="subtle"/>
  {{modifier_breakdown}}
  {{resource_delta_rows}}
  {{optional_damage_handoff}}
  {{pending_notice}}
</card>
```

The template's DIL component names and props must be supported by the current ChatGPT renderer. Do not emit literal placeholder braces in the player-facing card.

## 5. Resource delta presentation

Use a compact table-like row or three-column grid. For each resource, preserve the distinction between delta and current balance.

- If both previous and current values are available from the same transaction receipt: `before → delta → after`.
- If only `resource_changes` and `current_resources` are available: show `本次变化 +N` and `当前 N`; do not reconstruct the previous balance from conversation history.
- A zero delta is rendered as “无变化”.
- Hope and Fear remain separate rows. Fear is GM-owned even if the Campaign makes its balance player-visible.
- Never show GM-only resource fields if absent from the player projection.

## 6. Multi-stage results

For Attack → Damage → Apply Damage, render the actual returned cards in order:
1. Attack result card.
2. Damage roll card.
3. Damage application / Armor choice card, if returned.

Do not collapse them into a single card and do not present the damage result before the damage Runtime returns. The final resource status must come from the committed transaction projection, not a locally simulated update.

## 7. Safe fallback for unknown / partial payloads

If `component` is unknown or optional fields are absent:
- Render a compact card with the supplied headline, result, any supplied dice, formula, total, resource changes, current resources and pending notice.
- Omit unsupported mechanics and private fields.
- Label unavailable values as unavailable only when the missing value is necessary to understand the outcome.
- Do not replace a missing duality die with a guessed value or substitute a generic d20.

## 8. Acceptance checklist

- [ ] Component type matches the Runtime payload.
- [ ] Headline and result text are exact.
- [ ] Hope and Fear dice are separate and correctly labelled for Duality Dice.
- [ ] Non-Duality rolls use their own dice type.
- [ ] Formula and total exactly match the payload.
- [ ] Trait, Experience, modifiers and situational dice retain their sources.
- [ ] Difficulty is shown only when player-visible.
- [ ] Resource changes and current values exactly match the committed projection.
- [ ] No private host fields, internal IDs or GM-only data leak into the card.
- [ ] Pending notice / next stage is faithful to the payload.
- [ ] Multi-stage cards preserve returned order.
- [ ] No control claims to persist a change without a separate host transaction.
- [ ] Same template is used in tests, resumed sessions and actual play.

Any failed item blocks a claim of template-compliant rendering.

## 9. Change control

This template is system-level and applies to every Daggerheart campaign. Character-sheet templates remain separate. Any visual revision must update this file and the Daggerheart README entry; do not create campaign-specific forks.
