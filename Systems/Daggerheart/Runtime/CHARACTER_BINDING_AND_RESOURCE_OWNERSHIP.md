# Daggerheart Character Binding & Resource Ownership

## Decision

Formal character binding is a mandatory Campaign Start Gate. It happens once after Preflight and before the first scene or game mechanic. It is not deferred until the first roll, and it is not repeated at each Session within the same Campaign. Continuing a bound Campaign uses `read_status` instead.

The private Chat Runtime Bridge campaign state is the **only authoritative source** for live mutable Daggerheart resources handled by this Runtime. A character sheet is bound reference data and a presentation source, not a second live resource ledger.

The ChatGPT conversation remains the only player-facing interface. GitHub Actions remains the current low-frequency execution transport.

## Ownership table

| Field | Single authority | Meaning |
|---|---|---|
| PC Hope | `runtime_state.characters.<character_id>.hope` | Current Hope, bounded 0–6 |
| PC Stress | `runtime_state.characters.<character_id>.stress` | Current marked Stress |
| PC HP | `runtime_state.damage_targets.<character_id>.hp_marked` | Current marked HP |
| PC Armor Slots | `runtime_state.damage_targets.<character_id>.armor_slots_marked` | Current marked Armor Slots |
| PC HP maximum / Armor capacity / thresholds | `runtime_state.damage_targets.<character_id>` | Bound mechanical limits used by damage resolution |
| GM Fear | `runtime_state.gm.fear` | Current Fear pool, bounded 0–12 |
| Adversary HP | `runtime_state.damage_targets.<adversary_id>.hp_marked` | Current marked Adversary HP |

The character sheet snapshot may contain static identity, traits, Experiences, class/subclass, ancestry/community, domains, cards, equipment, weapon definitions and other reference text. It must not contain a second current value for Hope, Stress, Fear, HP marked or Armor Slots marked. Static capacity values may be imported once into the Runtime target state at binding.

## Binding envelope

The dedicated first Campaign operation is `bind_campaign`; it must include a `binding` object and the complete initial `state`:

```json
{
  "campaign_id": "stable-campaign-id",
  "campaign_name": "Campaign display name",
  "ruleset": "daggerheart",
  "ruleset_version": "zh-CN-1.3",
  "character_bindings": {
    "pc-id": {
      "sheet_id": "stable-sheet-id",
      "sheet_revision": "source-revision-or-content-hash",
      "display_name": "Character name",
      "source_ref": "private repository path or canonical source reference",
      "static_sheet": {
        "identity": {},
        "traits": {},
        "experiences": [],
        "domains": [],
        "equipment": []
      }
    }
  }
}
```

The bridge validates that every Runtime character has exactly one sheet binding, every bound PC has a matching PC damage target, all required identity/source fields are present, and the static sheet snapshot does not duplicate mutable resource fields. It generates fixed resource paths rather than accepting caller-defined paths.

`bind_campaign` is a distinct, non-roll initialization transaction: it does not invoke the game Runtime, roll dice, advance time or trigger a GM Move. Ordinary game operations are rejected while unbound. After the first successful bind, callers must omit both `state` and `binding`. The private bridge restores the binding and live resources from `state/campaign.json`. A subsequent request cannot silently replace the character sheet or campaign identity.

## Rendering rule

After every successful Runtime commit, the Bridge returns a `character_status` projection containing current Hope, Stress, HP, Armor Slot marks, capacities, sheet revision and campaign revision. The read-only `read_status` operation returns the same projection during session recovery without incrementing revision or rolling dice.

A displayed character card is composed from:
1. the bound static sheet snapshot; and
2. the current resource values read from the authoritative Runtime state.

The renderer must use the latest `character_status` projection for all current resources and must never prefer old values embedded in the original character-sheet file or chat history. After each successful state-changing request, the host confirms the new revision and uses the returned authoritative state for the next player-facing card. If the state commit fails or the revision does not advance as expected, do not announce that the character sheet has updated.

## Transaction mapping

- Hope changes from an Action Roll are committed in the Runtime character state.
- Fear changes / costs are committed in the Runtime GM state.
- HP and Armor Slot changes are committed in the Runtime damage-target state.
- The bridge commits the resulting Runtime state and revision together after a successful CLI response.
- `host_events` remain an audit / future adapter envelope. They are not evidence that a separate Resource Ledger has been updated.
- Do not apply the same resource delta again to a second character-sheet store.

## Reconciliation and sheet edits

The source sheet is versioned by `sheet_revision`. A changed source sheet is not silently re-imported during play. Static changes require an explicit rebind/reconciliation step that preserves live resource values unless the user explicitly authorizes a mechanical reset. Rebinding must compare the source revision, preserve campaign identity, validate capacity changes, and produce a before/after diff.

A sheet change must never overwrite live Hope, Stress, HP, Armor Slots or GM Fear merely because the source file contains stale values.

## Current implementation boundary

The private Bridge now persists campaign identity, formal sheet references, a static sheet snapshot, and fixed resource ownership paths on first bind. It rejects missing sheet bindings, missing PC damage targets and mutable resource duplication in the static snapshot. Every successful operation returns a current character-status projection; duplicate retries return the original projection; `read_status` provides a read-only recovery path. The Runtime's live resource state remains in one place.

The actual 阿蔻洛斯 sheet is not yet ready for binding: the current character-building work has not finalized all mechanical fields or established a canonical complete sheet source. Do not bind a partial or synthetic card as the production character. A synthetic binding can be used for isolated contract tests only.

A dedicated `close_campaign` lifecycle operation is implemented. It requires explicit `confirm_close=true`, the exact active `campaign_id` and current `expected_revision`. It writes an immutable full campaign snapshot under the private Bridge `archives/` directory before clearing the active slot; the archive path is deterministic and an existing archive is never overwritten. The close operation increments the global revision and preserves the bounded idempotency history. The GitHub Actions workflow commits the archive and cleared active state together. Only after close succeeds and `read_status` confirms `campaign_bound=false` may a new `bind_campaign` run. A failed close leaves the active campaign intact.
