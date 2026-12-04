# Daggerheart Character Card Display Standard

Version: 1.8
Updated: 2026-12-02 (system-wide PC / PC-grade L3 NPC template)
Scope: Daggerheart-specific supplement to the shared TRPG character-card display standard at GM_Training/CHARACTER_CARD_DISPLAY_STANDARD.md. Apply the shared mobile-first visual, data-fidelity and refresh principles, then apply the Daggerheart-specific rules below.

## 运行摘编

角色信息和能力从正式卡获取，实时资源从活动状态读取。Hope、Stress、HP 格、Armor 格与各上限按本系统规定展示，明确哪些格已标记。专项卡面布局依批准模板。

## Purpose

This conversation is a character-sheet display surface. It renders the latest confirmed formal character sheet and, when available, the latest authoritative campaign Runtime state. It is not itself the authoritative mutable state store or a direct editor of the formal character sheet.

## Data sources and authority

1. Static character data (identity, attributes, experiences, class, subclass, abilities, cards, equipment, item rules and resource maxima) must be retrieved from the latest formal character-sheet file in the designated repository.
2. Dynamic campaign values must be retrieved from their declared authoritative owner. Current HP, Hope, Stress, Armor Slots and GM Fear use the bound campaign Runtime only where the binding manifest maps them. Card tokens/counters use Runtime only if the current Runtime explicitly implements and maps them; otherwise they remain in the designated Session State. Never assume all mutable counters are covered by the Runtime.
3. If the campaign is not bound or Runtime data is unavailable, explicitly identify the displayed marks as a local snapshot initialized from confirmed character-creation values. Never imply those marks are live Runtime data.
4. Never infer current values from a previous UI snapshot when newer Runtime data is available.
5. Do not write local UI marks into the formal character sheet or Runtime unless a separate, explicitly authorized state-write workflow exists.

## Refresh behavior

The character card must provide a visible **读取最新数据并刷新** control.

When activated, the control submits a refresh request to the assistant. The assistant must then:
1. Re-fetch the latest formal character-sheet file from the designated repository (default branch main).
2. Check whether the relevant campaign is bound; if bound, retrieve the latest Runtime state for this character.
3. Re-render the full card from those latest sources.
4. Refresh each mutable resource from its actual authoritative owner: Runtime-owned values from Runtime; card tokens/counters not implemented by Runtime from their designated Session State. If a source is unavailable, identify that source and do not substitute static starting values as current campaign state.
5. Never carry over stale local marks across a refresh unless the user explicitly asks to preserve them.
6. Report missing/unavailable sources honestly; do not silently substitute old values.

Important implementation boundary: the refresh control initiates a new assistant turn; it does not perform a direct network read from inside the card UI. The assistant performs the repository and Runtime reads in that follow-up turn.

## Source and fidelity rules

1. Retrieve the latest confirmed character sheet before rendering. Do not rebuild a simplified sheet from scattered memory.
2. Preserve every confirmed field, including derived values, complete abilities, cards, weapon and armor traits, consumable effects, inventory, magic items and background details.
3. If a value exists in the formal sheet, display it. Do not label it "待补充".
4. If the source sheet genuinely lacks a field, label only that field as unconfirmed; do not infer it.
5. Distinguish static sheet data from manually marked snapshot state.
6. Use Chinese 1.3 terminology as the display baseline.

## Character-sheet completeness review

Before displaying, approving or binding a Daggerheart character sheet, audit the full character build rather than checking only its visible resource totals.

Required review checklist:

1. **Identity and provenance:** character name, former identity if applicable, level/tier, ancestry, community, class, subclass, canonical source path, sheet ID/revision and Runtime character ID. Similar statistics do not establish that two differently named sheets are the same character.
2. **Ancestry:** both selected ancestry features, including creation-time bonuses to resource slots or derived statistics.
3. **Community:** the community feature and its six descriptive prompts/adjectives. Keep descriptive prompts distinct from mechanical effects.
4. **Class:** both domains, starting HP and Evasion, class item choice, all class features and the 3-Hope feature.
5. **Subclass:** Spellcast trait, unlocked Foundation feature, and explicit locked/unlocked status for Specialization and Mastery.
6. **Traits and Experiences:** all six trait values, every Experience name and modifier, and any ancestry/class modifiers that alter them.
7. **Domain loadout:** every selected card with name, domain, level, type, Recall cost, full effect, trigger, duration, token/counter capacity and reset/replenishment rules.
8. **Weapons and armor:** equipped vs inventory status; tier, trait, range, damage, damage type, proficiency-scaled dice, flat modifiers, burden, features; armor base thresholds/score, feature bonuses, final thresholds and Armor Slots.
9. **Inventory and special items:** class item, mundane gear, consumables and quantities, currency, heirlooms, confirmed magic items and their complete usage/recharge rules. Do not invent unconfirmed item effects.
10. **Background and relationships:** confirmed background, appearance/personality details, class background prompts, community prompts, relationships/connections. Explicitly mark unanswered or intentionally deferred fields; do not fill them with assumptions.
11. **Derived values and resource maxima:** HP, Hope cap, Stress cap (including ancestry bonuses), Armor Score/Slots, Evasion, damage thresholds, Proficiency and weapon damage formula.
12. **Dynamic-state boundary:** distinguish static maxima/build data from current Hope, Stress, HP marks, Armor Slots, GM Fear and card-specific counters. Identify the authoritative owner for each live field; never duplicate a mutable balance in the static sheet.

For a missing field, classify it as **not applicable**, **unconfirmed**, or **intentionally deferred**. Do not treat a blank field as confirmed zero, and do not invent values to make the sheet appear complete.

## Mobile-first visual design

Use a single-column layout readable on a phone. Avoid wide tables, dense multi-column layouts and long unbroken paragraphs.

- Use clear typographic hierarchy: character name and section titles; prominent numeric values; smaller secondary labels; readable body copy.
- Use restrained semantic colors consistently: primary/high-contrast text for names and values, secondary text for labels and explanations, and distinct but accessible accents for resource types or card categories.
- Use spacing, dividers and separate cards to distinguish abilities, domain cards, weapons, armor, consumables and magic items.
- Do not render long rules descriptions as one dense text block. Break each ability/item into name, category/cost, effect, trigger/usage and duration/recovery where applicable.
- Attributes should be visually prominent: six compact but legible stat tiles or a vertical stat list with large modifiers. Avoid a plain dense table on mobile.
- Weapons and armor must each have their own visual card with key numbers prominently surfaced and rules text grouped underneath.
- Keep touch targets large enough for mobile use.

## Resource and combat display

- HP: show current/maximum. Every slot is a **remaining/available HP** slot: checked means HP remains; unchecked means lost HP.
- Hope: show current/maximum. Checked means the Hope point is currently held.
- Stress: show current/maximum. Checked means the Stress slot is marked.
- Armor: show Armor Score and Armor Slots. Every Armor Slot is a **remaining/available armor** slot: checked means available; unchecked means consumed/marked.
- Evasion: show the numeric value.
- Damage thresholds: show Major/Severe thresholds and explain relevant armor features where useful.
- Show proficiency and calculated weapon damage dice.
- Every resource maximum must remain visible.
- Card-specific counters must be separately tracked and their reset/replenishment rules shown. For expendable card tokens (e.g. Unleash Chaos), checked means the token is available; unchecked means spent. Explain replenishment and reset timing. The current GitHub Actions Roll Runtime does not manage Unleash Chaos tokens; until a supported Runtime mapping is implemented, track them in the designated Session State rather than claiming they are Runtime-synchronized.

## Local snapshot interaction

- HP, Hope, Stress, Armor Slots and card tokens/counters must be individually markable with touch-friendly controls. Their displayed source/authority must be explicit when more than one state store is involved.
- For positive pools (HP, Hope, available Armor Slots, available card tokens), checked means remaining/available.
- For accumulating negative pools (Stress), checked means marked/accumulated.
- All marks are local to the displayed snapshot and do not write to Runtime or the formal sheet.
- Include a clear unbound/Runtime status indicator.
- Do not provide inert controls.
- Do not carry local marks over a refresh by default.

## Magic item handling

Every confirmed magic item must appear in its own dedicated section, separate from mundane equipment, heirlooms and consumables. Each entry should include its complete confirmed rules text, activation conditions, costs/charges, recharge or recovery method, and current tracked charges when applicable. Do not invent magical effects for an heirloom or item whose magic has not been confirmed.

## Snapshot footer

Every rendered card must include:
"静态人物卡快照；页面标记仅用于本地查看，不会写回正式人物卡或战役 Runtime。刷新将重新读取最新人物卡与可用的 Runtime 数据。"

## Invocation

When the user asks to display or refresh the card:
1. Fetch the latest formal character sheet from the repository.
2. Check binding status and read current Runtime values if available; separately read any card-counter Session State that is not owned by Runtime.
3. Apply this standard and render the complete mobile-first interactive card.
4. Do not start gameplay or perform Runtime writes unless separately requested.


## Canonical visual layout (required, not optional)

This is the user-approved 2026-12-02 presentation contract. New conversations must reproduce this hierarchy rather than invent a fresh Markdown summary.

### Header and combat summary
- Character name is the strongest heading; immediately show ancestry/community, class/subclass, level/tier, and concise identity.
- Keep source / Runtime binding status and **读取最新数据并刷新** near the top.
- Show Evasion, Major threshold, Severe threshold and Proficiency as prominent compact numeric tiles before detailed profile sections.

### Resource area — preserve the approved layout
**Keep the previously approved resource grouping, spacing and slot presentation unchanged. Do not redesign or reorder this area.** The approved semantic correction is:
- HP: checked = HP remaining / available; unchecked = lost HP.
- Armor Slots: checked = available armor; unchecked = spent / marked.
- Hope: checked = Hope currently held.
- Stress: checked = Stress marked / accumulated.
- Unleash Chaos: checked = token available; unchecked = spent. This counter belongs to Session State, not the current Roll Runtime.
Always show current / maximum. Controls are local snapshot marks only and never write to Runtime.

### Character profile — required order and separate blocks
1. **属性与经历** — six visual stat tiles; Experiences listed separately with modifiers.
2. **种族与社群** — both ancestry features; community feature and six descriptive prompts, separating mechanics from flavor.
3. **职业与子职业** — class features, Hope feature, Spellcast trait, unlocked subclass feature; show Specialization / Mastery as locked, not owned.
4. **领域卡** — each card independently; show domain, level, type, Recall cost, full effect, trigger, duration, token capacity, replenishment and reset.
5. **武器** — independent equipment card; trait, range, damage formula/type, proficiency, burden and features.
6. **护甲** — independent equipment card; base thresholds, Armor Score, feature and level bonuses, final thresholds and Armor Slots.
7. **装备与物品** — class item/heirloom, mundane gear, consumables with quantity/effect, currency.
8. **魔法物品** — dedicated section; only confirmed magic items and complete rules; explicitly say none confirmed when empty.
9. **背景与关系** — confirmed background, appearance, personality, interests, answered prompts and intentionally deferred mysteries/relationships.

### Visual and interaction requirements
- Mobile-first, single-column; no dense wide tables.
- Preserve the resource area's exact approved arrangement.
- Attributes, combat summary and resource slots must be quickly scannable.
- Abilities, domain cards, weapons, armor and special items each receive distinct blocks.
- Restrained semantic accents, readable typography, no decorative clutter.
- Preserve full mechanics; group details under **触发 / 消耗 / 效果 / 持续 / 恢复** where relevant.
- Every card includes the exact snapshot footer above.
- When asked to display, fetch latest formal sheet, authoritative Runtime state and separately owned Session State; validate identity, revision and ownership; then render the complete interactive card. Do not substitute stale data or output only a Markdown summary.
- This is a presentation contract, not a state store. Never write checkbox changes into Runtime or the formal sheet.


## 2026-12-02 final visual acceptance baseline (v1.6 — mandatory)

This section supersedes any generic interpretation of the visual guidance above. It records the exact user-approved structure demonstrated in the two screenshot sets supplied on 2026-12-02. It applies uniformly to all Daggerheart PCs and PC-grade L3 NPCs. It is not a character-specific standard. Individual character data and applicable resource tracks come from that character's canonical sheet and campaign state.

### A. Whole-card structure — fixed order

1. Character header and identity.
2. Combat summary values.
3. **The original resource block, as a distinct full-width block.** It is outside the profile tabs. Preserve its established grouping, order, spacing, slot treatment and visual hierarchy. Never split its resources into independent grid cards, move resources into a tab, or redesign the block.
4. Five profile tabs, in this exact order and with these exact labels:
   - 属性经历
   - 职业能力
   - 领域卡
   - 装备物品
   - 背景

The selected tab changes only the content below the tabs. It must never hide, relocate, collapse into a tab, or replace the resource block.

### B. Resource block — immutable presentation contract

- Keep the existing approved resource-block composition and slot presentation. If the exact previous component implementation is unavailable, preserve the resource block as one visually coherent section; do not improvise a new grid/card layout.
- Display HP, Armor Slots, Hope and Stress in their already-approved grouping and order.
- HP checked = remaining HP; unchecked = lost HP.
- Armor Slot checked = available armor; unchecked = spent/marked.
- Hope checked = currently held.
- Stress checked = marked/accumulated.
- Unleash Chaos token counter remains visible as part of the resource presentation / its established adjacent counter treatment, with checked = available and unchecked = spent.
- **Never display GM Fear / Fear as a player character-sheet resource.** It is not part of this player-facing card, even though it exists in the GM/Runtime data model.
- Resource values and maxima remain visible. Resource controls are local snapshot controls and do not write to Runtime or the formal sheet.

### C. Session State and Unleash Chaos — explicit lifecycle

- Unleash Chaos has a capacity of 2 tokens for Cangfa. At the start of each game session, initialize the session counter to **2/2**.
- During that session, the current token count is owned by the campaign's independent Session State, not by the Roll Runtime and not by the static character sheet.
- A new conversation continuing the same session must read and continue the existing Session State value; it must not reset the counter to 2 merely because a new chat began.
- A genuinely new game session initializes the counter to 2/2. At session end, clear remaining tokens according to the card rule.
- Marking 1 Stress through the card's replenishment rule refills the counter to 2, subject to the actual rules and current state.
- If the Session State source cannot be read, identify the counter as unavailable and request/recover that source. Do not silently replace an in-progress session's count with 2/2. The 2/2 value is the session-start initialization, not a universal fallback for every new chat.

### D. Tab content — exact information design

**Tab 1: 属性经历**
- Use the screenshot-approved two-column attribute grid at the shown breakpoint/layout; each attribute is a separate rounded bordered tile.
- Attribute name uses secondary neutral text. The modifier is large, bold and semantically colored: positive = positive accent, negative = warning/negative accent, zero = neutral.
- Experiences appear below attributes in one separate bordered list/card. Each experience name is bold and its modifier is a compact semantic tag aligned to the right.
- Do not replace this with a plain Markdown table or a vertical key-value list.

**Tab 2: 职业能力**
- Use distinct blocks grouped by class and subclass.
- Show class/subclass hierarchy and metadata with compact category tags (e.g. 子职业); show Spellcast trait as secondary metadata.
- Each feature has a clear name, cost/trigger tag where applicable, and readable effect text.
- Multi-option effects use bullets, not a single compressed paragraph.
- Preserve complete rules text and distinguish unlocked features from locked/unavailable features.

**Tab 3: 领域卡**
- Every domain card is its own full-width bordered card.
- Card title is prominent; domain + level appear as a compact tag at the upper right (e.g. 奥术 · 1级).
- Put type and Recall cost on a secondary metadata line below the title.
- Surface the core mechanical formula/result in large bold type where useful (e.g. 2 × d10 for the two currently available Unleash Chaos tokens).
- Put costs and triggers in compact semantic tags (e.g. 花费 1 希望; 标记 1 压力).
- Separate special counters and lifecycle rules under a divider and a subheading such as 指示物规则. Use bullets for start-of-session, replenishment and end-of-session reset.
- Show effect, trigger, target/range, duration, costs and recovery/reset without omitting mechanics.

**Tab 4: 装备物品**
- Weapons and armor remain distinct cards with key numbers surfaced first.
- Equipment/inventory, consumables, heirlooms and confirmed magic items remain distinguishable; magic items have their own dedicated section.
- Use semantic tags for category, range, damage type, burden, consumable usage and other relevant properties. Do not invent magic effects.

**Tab 5: 背景**
- Use readable titled sections/cards for background, appearance/personality/interests, relationships and intentionally deferred questions.
- Keep confirmed facts distinct from unresolved mysteries and unanswered prompts.

### E. Cross-conversation rendering lock

Before rendering any Daggerheart card, silently check this invariant list:
- Resource block exists as a separate top-level block above the tabs.
- No Fear resource is shown.
- The five tabs are present, ordered and named exactly as above.
- The 属性经历 tab uses the approved two-column stat tiles and separate experience list.
- 职业能力 and 领域卡 use category/cost tags and visually surfaced mechanics, not plain text dumps.
- Unleash Chaos displays the Session State-owned counter and its lifecycle correctly.
- All displayed dynamic values are sourced from the current authoritative owner.
- The same structure is used whether the request is made in a long-running chat or a brand-new chat.

If any invariant cannot be satisfied, state the precise missing source or capability rather than silently falling back to a simplified card.


## v1.7 — Screenshot-traced canonical component contract (system-wide)

**Scope correction:** This is the Daggerheart system standard for player characters (PCs) and PC-grade L3 NPCs. It is not a Cangfa-only standard. Cangfa is merely one data instance. Do not place Cangfa's ancestry, Stress maximum, class, card loadout, or token count into reusable layout rules. Do not apply this PC/L3-PC-NPC sheet to adversaries or ordinary NPC stat blocks.

### 1. Canonical resource block — reproduce the supplied screenshot

This block is a fixed visual component. Reproduce the screenshot's structure rather than approximating it with resource cards, compact grids, badges or a redesigned dashboard.

**Heading:** 战斗资源

**Rows and exact order:**
1. 生命 HP
2. 希望 Hope
3. 压力 Stress
4. 护甲槽 Armor
5. 释放混沌 · 指示物 (or the character's equivalent card-counter label where another domain card owns a counter)

Each row has:
- Resource name at upper left, with English label where shown above.
- Current / maximum count, bold and right-aligned on the same header line.
- A full-width row of individual circular mark controls beneath the heading.
- A concise semantic hint directly below the controls.
- A thin horizontal divider before the next resource row.
- The same generous vertical spacing and alignment as the reference screenshot.

**Slot layout:**
- HP: one horizontal row of individual circular controls, one per HP.
- Hope: one horizontal row of individual circular controls, one per Hope.
- Stress: one horizontal row of individual circular controls, one per Stress.
- Armor: individual named slots in a two-column row/grid (e.g. 护甲槽 1 / 护甲槽 2), each with a circular control.
- Card tokens: individual named tokens in a two-column row/grid (e.g. 指示物 1 / 指示物 2), each with a circular control.
- Controls are actual record/mark options, not decorative icons. Clicking a slot changes the local displayed snapshot and the count immediately. Every control must have a touch target and visible checked/unchecked state.

**Exact checkbox semantics and helper text:**
- HP: checked = remaining HP. Hint: **勾选 = 剩余生命**.
- Hope: checked = held Hope. Hint: **勾选 = 持有希望**.
- Stress: checked = marked Stress. Hint: **勾选 = 已标记压力**.
- Armor: checked = available Armor Slot. Hint: **勾选 = 可用护甲槽**.
- Card tokens: checked = available token. Hint: **勾选 = 可用指示物；每枚对应其卡牌规定的效果**.

**Resource action control:**
- When the configured card has a replenishment action, render its actual action control directly beneath that card-counter row, full width, as in the screenshot. For Cangfa's Unleash Chaos, the control label is **标记 1 压力，补满指示物**.
- This is an actionable record option: in the local snapshot it marks one available Stress and refills the token slots to their defined capacity. It must update both displayed tracks immediately and show the new counts.
- If the action is not legal (e.g. no unmarked Stress slot available), disable it and explain why.
- If an equivalent action is not part of another character's card, do not invent or display it.
- Unless a dedicated authorized Runtime transaction is actually invoked and confirmed, all such UI actions are local snapshot changes only. Never imply that clicking the display control has persisted campaign state.

**Resource visibility and applicability:**
- Do not display GM Fear as a player-facing PC/L3-NPC character-sheet resource.
- Show only tracks that actually apply to the character according to the canonical sheet/rules. Do not invent Armor, Hope, Stress or card-counter pools for a character that does not have them.
- Each maximum is sourced from that character's confirmed build and applicable rules; never hardcode 6 or 7 system-wide. E.g. ancestry may alter Stress capacity.
- Keep the resource block outside and above all profile tabs. Tab changes must not hide, collapse, move or reorder it.

### 2. Fixed top-level composition

1. Character identity header.
2. Combat summary (only applicable values, such as Evasion, Major/Severe thresholds, Proficiency, Armor Score).
3. The canonical full-width 战斗资源 block described above.
4. Five tabs, in fixed order and exact labels:
   - 属性经历
   - 职业能力
   - 领域卡
   - 装备物品
   - 背景

Do not replace tabs with a long vertical document or a plain Markdown table. The selected tab changes only the lower content.

### 3. Ability visual language — mandatory tags and cost prompts

Every ability must be a visually distinct card/block with:
- Ability name as title.
- Category/source tag (职业特性 / 希望特性 / 种族特性 / 社群特性 / 子职业·基础 / 子职业·进阶 / 子职业·精通, as applicable).
- Separate cost tag for each resource payment (e.g. **花费 3 希望**, **标记 1 压力**, **每长休一次**).
- Trigger tag or clearly highlighted trigger line when activation is conditional.
- Effect text separated from trigger/cost.
- Multi-choice effects as a bullet list.
- Locked features visibly tagged **未解锁**; never style them as owned abilities.

Never bury costs inside a long paragraph. The player must be able to see at a glance what a feature costs before choosing it.

### 4. Domain-card visual language — mandatory card anatomy

Each domain card is an independent full-width card with:
- Card name as prominent title.
- Domain + level tag in the top-right (e.g. **奥术 · 1级**).
- Type and Recall cost on a secondary metadata line (e.g. **法术** / **回想费用 1**).
- A prominent mechanical payload where relevant: dice formula, damage, target count, range, or duration (e.g. **1d10 魔法伤害 / 每枚指示物**).
- Separate semantic tags for costs and triggers (e.g. **花费 1 希望**, **标记 1 压力**, **远距离**).
- Effect text in its own block.
- Special counter rules under a divider and a visible subheading (e.g. **指示物规则**), with capacity, session-start state, replenishment action and session-end reset listed explicitly.
- Explicit duration / recovery / reset metadata where relevant.

Do not render a card as a plain text paragraph. Do not omit Recall cost, card type, target/range, effect, trigger, cost, duration or counter lifecycle when those are present in the canonical source.

### 5. Equipment and consumable visual language

Weapons, armor, consumables, ordinary equipment, heirlooms and magic items must be visibly distinguished.

- Weapon cards: show category/tier, trait, range, damage formula and damage type as prominent values/tags before descriptive rules text.
- Armor cards: show Armor Score, Armor Slots, base thresholds, bonuses and final thresholds in a compact stat area; describe how Armor Slots reduce damage separately.
- Consumables: show item name and quantity, a clear **消耗品** tag, and the effect as a prominent action/result line. For example, a healing potion must visually surface **恢复 1d4 HP** as a bold effect chip/line, not leave it buried in body text. If use requires rolling, show the dice expression and make the roll/action affordance explicit only when a supported action exists.
- Magic items: dedicated subsection; show activation, costs, charges, recharge and complete confirmed effect. Do not invent magic for heirlooms.
- Inventory count and use/consumption must be separately legible.

### 6. Reusable data contract — keep rules and character data separate

The renderer must receive structured character data, not character-specific hardcoded markup. At minimum, model:
- identity and level/tier
- combat summary
- attributes and Experiences
- ancestry/community and features
- class/subclass and feature records
- domain-card records (domain, level, type, Recall cost, range, trigger, cost, effect, duration, counter rules)
- weapon/armor records
- equipment/consumable/magic-item records (quantity, use, effect, cost/recharge)
- resource tracks (key, label, current, maximum, slot labels, checked semantics, authoritative owner)
- resource actions (label, legality condition, local snapshot effect, optional explicitly authorized Runtime operation)
- background/relationships and unresolved prompts

Do not make layout decisions based on character name. PC and PC-grade L3 NPC instances use the same component contract; data determines which rows/cards/features appear.

### 7. Cross-conversation acceptance test

A rendered Daggerheart PC/L3-NPC sheet is accepted only if all checks pass:
- [ ] Correct system-wide scope; no character-specific rules baked into the template.
- [ ] Resource block matches screenshot structure, order, slot controls, counts, helper labels, dividers and action placement.
- [ ] Resource recording controls are present and change local displayed counts.
- [ ] Character-specific legal replenishment actions are visible and functional.
- [ ] Resource maxima come from the character's canonical build, not template constants.
- [ ] No GM Fear resource is shown.
- [ ] Five tabs are present in the fixed order.
- [ ] Ability cards show category, cost and trigger tags.
- [ ] Domain cards show domain/level, type, Recall cost, prominent mechanics, cost/trigger tags and counter lifecycle.
- [ ] Consumables surface their effect (e.g. **恢复 1d4 HP**) as a prominent visual element.
- [ ] Equipment and magic items are separated correctly.
- [ ] Current values are read from their authoritative state owner; local controls are not misrepresented as persisted.
- [ ] The same layout is used in a new chat and an existing chat.

If any check fails, the card is not the final template and must not be presented as compliant.


## v1.8 correction — superseding older conflicting instructions

This section is the final authority where earlier sections in this document conflict. Apply the system-wide Daggerheart PC / PC-grade L3 NPC scope and the screenshot-traced resource order below. The character-specific examples in older notes are examples only, never reusable constants.

**Canonical resource order is exactly:** 生命 HP → 希望 Hope → 压力 Stress → 护甲槽 Armor → 释放混沌 · 指示物 (or the equivalent applicable card counter). This order supersedes any earlier list that places Armor before Hope.

**Canonical resource row anatomy:** left-aligned resource heading; bold current/maximum aligned right on the same line; individual circular recording controls across the available row width; helper text immediately underneath; thin divider; generous vertical spacing. HP, Hope and Stress are horizontal slot rows. Armor and card tokens are named individual slots in two columns. The replenishment action, when defined by the character's card, is a full-width rounded control immediately beneath the card-token helper text.

**The renderer is data-driven:** no character name, ancestry, Stress maximum, HP maximum, Hope maximum, Armor capacity, ability, card, consumable or resource-action rule may be hardcoded into the reusable template. Read each character's actual canonical sheet and current state. In particular, a Stress maximum of 6 or 7 is not a universal Daggerheart constant.

**Control integrity:** each slot must have exactly one click handler and one state transition. Never nest an interactive slot inside another interactive pressable. The current/maximum label must derive from the same slot array shown on screen. The replenishment control must validate legality, update the local Stress slot and token slots exactly once, and disable itself when the character has no available Stress slot. These controls are local snapshots unless an authorized state-write transaction is separately executed and confirmed.

**Session-state integrity:** a new chat is not a new game session. A card-counter value must be read from its actual Session State owner. Initialize at the card-defined amount only when a genuinely new game session begins. If Session State is unavailable, display the counter as unavailable rather than inventing a current value.

**Player-facing privacy:** never display GM Fear on a PC / PC-grade L3 NPC character card.

**No false compliance claims:** a text specification alone is not a reusable rendered component. Until the canonical DIL source template and a passing visual acceptance test are stored alongside this standard, do not claim that the UI is guaranteed stable or that an old component has been reused. A card must be checked against the screenshot acceptance checklist before it is described as final.


## Canonical reusable render source

The reusable Daggerheart PC / PC-grade L3 NPC render source is maintained separately at:
`Systems/Daggerheart/Templates/DAGGERHEART_PC_L3NPC_CARD_TEMPLATE.md`

For every character-card display request, retrieve both this system standard and the render source. The standard defines rules and acceptance requirements; the template file defines the reusable component anatomy, data contract and screenshot-traced layout. Do not reconstruct the layout from memory or from the character-specific sheet. The template is system-wide; character sheets supply only data.


## Cost Tag display rule (current)

Ability and domain-card costs are concise Tags only, such as `花费 3 希望`, `标记 1 压力`, or `每长休一次`. Do not show current resource balances, affordability checks, insufficient-resource warnings, missing amounts, or projected post-use balances inside ability/domain-card blocks. Resource balances appear only in the 战斗资源 block. This rule applies system-wide to all PCs and PC-grade L3 NPCs and supersedes any older examples that show live affordability calculations.


## Final ability Tag hierarchy (current)

This rule supersedes earlier ability-tag layout examples. Every ability/feature title row places the **ability name and its category/type Tag together on the same line** (e.g. 基础特性, 进阶特性, 精通特性, 希望特性, 种族特性, 社群特性, 职业特性). The **next line** contains applicable cost, frequency, difficulty and trigger/restriction Tags only (e.g. 花费 3 希望, 标记 1 压力, 每长休一次, 难度 10, 施法后触发). Effect text follows beneath. Never mix category/type Tags into the restriction row or place the category Tag on a separate line. This is a targeted adjustment; preserve all other approved layout, resource block and tab structures.
