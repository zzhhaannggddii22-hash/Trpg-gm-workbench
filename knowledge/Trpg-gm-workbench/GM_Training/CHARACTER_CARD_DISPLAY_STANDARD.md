# TRPG Character Card Display Standard

Version: 1.1
Updated: 2026-12-02
Scope: Shared presentation principles for player character sheets across TRPG systems.

## 运行摘编

静态卡与当前 Runtime 资源各取其权威字段，按实际系统和用户要求显示。标记格明确方向、上限和来源。查询静态字段无需读入整场状态。已批准的系统专属布局优先。

## Purpose

Provide a readable, mobile-first, interactive character-sheet snapshot that preserves the actual rules and character data of the system being played. This is a display standard, not a universal ruleset. Each TRPG system must retain its own terminology, resource logic, sheet structure and rules.

## Shared visual principles

1. **Mobile-first:** Prefer a single-column vertical layout, compact sections and touch-friendly controls. Avoid wide tables and dense multi-column layouts.
2. **Clear visual hierarchy:** Character name and section titles establish structure; key numbers are prominent; labels and explanations use quieter secondary styling.
3. **Readable typography:** Use restrained, consistent text colors and emphasis. Use accent colors to distinguish meaningful categories, not as decoration. Keep body copy comfortably readable.
4. **Information grouping:** Separate attributes, resources, abilities, equipment, inventory, magic/special items and background into distinct sections or cards.
5. **Stat visualization:** Present attributes and derived statistics as prominent values or compact stat tiles rather than burying them in dense tables.
6. **Rules readability:** Give each ability, spell, weapon, armor piece and special item its own clearly named block. Surface cost, trigger, effect, duration, damage, range, charges and recovery separately where relevant. Avoid long unbroken rules paragraphs.
7. **No decorative clutter:** Visual design should make decisions and state easier to read, not imitate a specific game's UI at the cost of clarity.

## Data fidelity and authority

1. Retrieve the latest confirmed formal character sheet before rendering whenever a maintained character-sheet source exists.
2. Preserve all confirmed fields: identity, attributes, derived values, resources and caps, abilities, selected cards, equipment, weapons, armor, consumables, currencies, special/magic items, background and relationships.
3. Do not simplify away mechanics-bearing information or replace confirmed content with generic placeholders.
4. If a value is genuinely absent from the source, identify only that field as unconfirmed. Do not infer it from a superficially similar system.
5. Keep rules terminology and mechanics specific to the currently selected TRPG system. Never mix systems.
6. Separate static character build data from mutable session/campaign state.

## Resource interaction semantics

The display must follow the semantics of the actual game system, not force every resource into one convention.

- For positive pools that represent remaining capacity (e.g. remaining HP, available armor slots, unspent tokens), checked/filled means **remaining or available**.
- For accumulating negative pools (e.g. stress, fatigue, harm tracks when the system defines them that way), checked/filled means **marked or accumulated**.
- For currencies or counters with different semantics, label the meaning explicitly.
- Always show current value and maximum/cap where applicable.
- Use individually markable slots or suitable counters when they help play.
- Do not use a checkbox direction that feels counterintuitive for the resource; provide a short legend if ambiguity remains.

## Dynamic state and refresh

When the platform supports a formal character source and campaign runtime:
1. Static character data comes from the latest formal character sheet.
2. Mutable values come from the authoritative campaign/runtime state when bound.
3. If no runtime is bound or available, clearly label the card as an initial/local snapshot and do not claim the displayed marks are live campaign data.
4. Provide a visible refresh action when appropriate. It should initiate a new assistant turn that re-reads the formal sheet and available runtime state, then rebuilds the snapshot.
5. Refresh dynamic resources from the latest authoritative state; do not silently preserve stale local marks.
6. Local visual marks must not be represented as writes to the formal sheet or campaign runtime. State writes require a separate, explicit and authorized workflow.

## Special items and equipment

- Weapons and armor deserve their own visual blocks with full confirmed mechanics, not merely inventory names.
- Special or magic items must have a dedicated section, separate from mundane equipment, heirlooms and consumables.
- Each special/magic item should include its complete confirmed effect, activation conditions, costs/charges, duration, recharge/recovery and current tracked uses where applicable.
- Do not invent magical effects for a named heirloom or unusual item unless its rules confirm them.

## System-specific adaptation

This document defines shared presentation principles only. When a campaign is started in a particular TRPG:
1. Read that system's official/selected rules and the character's actual sheet.
2. Identify its resource semantics, derived values, abilities, equipment fields and state-reset timing.
3. Create or refine a system-specific display supplement.
4. Do not pre-emptively invent system-specific mechanics or force the Daggerheart layout onto another game.

## Snapshot footer

Where local-only marks are used, state clearly that they are a local display snapshot and do not update the authoritative character sheet or campaign runtime.


## Approved system-specific layouts take precedence

A system-specific character-card supplement may define a user-approved, concrete layout with fixed resource blocks, tabs, colors, tags and component hierarchy. When such a supplement exists, it is mandatory and takes precedence over generic visual interpretation. Do not simplify, rearrange, or replace an accepted layout merely to satisfy generic mobile-first preferences. New conversations must retrieve and apply the current system-specific supplement before rendering.

## Character-card display scope — avoid unnecessary state retrieval

When the user asks only to display, render, refresh, or update the presentation of an existing character card:

1. Read the character's latest formal character sheet and the applicable current display standard/template.
2. Do **not** additionally read campaign Runtime, Session State, campaign state, roll history, or other runtime/session artifacts merely as a default part of character-card rendering.
3. Do not run Preflight, audits, tests, or unrelated project workflows for a display-only request.
4. Use the static character data from the formal sheet. For mutable resource values that are not already explicitly supplied in the current request/context, label them as not synchronized / unavailable in this display snapshot; do not invent current values or silently reset them to starting values.
5. Read Runtime or Session State only when the user explicitly asks to synchronize live resource values, inspect current session state, resolve/continue play, or perform another task that actually depends on those sources.
6. A request to refresh the **display** means refresh the sheet/template rendering, not automatically refresh every campaign subsystem.

This is a scope-control rule: retrieve only the authoritative sources necessary for the task the user actually requested. It overrides broader default retrieval suggestions in display workflows unless the user explicitly requests live-state synchronization.
