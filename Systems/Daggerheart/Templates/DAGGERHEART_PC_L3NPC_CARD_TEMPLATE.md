# Daggerheart PC / PC-grade L3 NPC Character Card — Canonical Render Template

Template version: 1.0
Status: Canonical source template
Scope: All Daggerheart player characters (PCs) and PC-grade L3 NPCs. Not for ordinary NPCs or adversary stat blocks.
Visual authority: user-approved screenshots supplied on 2026-12-02.
Rules terminology: Chinese 1.3 baseline.

> This file is the reusable render source. The system display standard defines the contract; this file defines the component composition. A new conversation must retrieve this file and reproduce its structure, replacing only the structured character data. Do not redesign the layout.

## 1. Separation of template and character data

The template must never contain character-specific constants. Before rendering, construct a `card` data object from the target character's canonical sheet and authoritative state sources.

Required shape (omit non-applicable optional records; do not invent them). For each track, `slots.length === maximum` and `current === slots.filter(Boolean).length` at initialization. The slot array is the source of truth for local UI marks.

```ts
type ResourceTrack = {
  key: string;
  label: string;          // e.g. "生命 HP", "希望 Hope", "压力 Stress"
  current: number;
  maximum: number;
  checkedMeaning: string; // explicit semantic meaning of checked state
  owner: "runtime" | "session_state" | "local_snapshot";
  slotLabels?: string[];  // named slots for Armor / card tokens
  layout: "horizontal" | "two_column";
  slots: boolean[];       // one boolean per markable slot; length must equal maximum
};

type ResourceAction = {
  key: string;
  label: string;          // e.g. "标记 1 压力，补满指示物"
  requiresTrack: string;  // key of the accumulating track
  requiresAvailableSlot: boolean;
  affectedTrack: string;  // key of token/counter track
  effect: "mark_one_and_refill";
  scope: "local_snapshot"; // only local unless a separately authorized transaction exists
};

type Ability = {
  name: string;
  categoryTag: string;    // 职业特性 / 希望特性 / 种族特性 / 社群特性 / 子职业·基础 ...
  costTags: string[];     // 花费 1 希望 / 标记 1 压力 / 每长休一次
  triggerTag?: string;
  metadata?: string[];
  effect: string;
  choices?: string[];
  locked?: boolean;
};

type DomainCard = {
  name: string;
  domain: string;
  level: number;
  type: string;
  recallCost: number;
  metadataTags: string[];
  prominentEffect?: string; // formula, damage, target count, range or other key payload
  costTags: string[];
  triggerTags: string[];
  effect: string;
  duration?: string;
  counterRules?: string[];
};

type EquipmentItem = {
  name: string;
  category: "weapon" | "armor" | "consumable" | "mundane" | "heirloom" | "magic";
  quantity?: number;
  tags: string[];
  keyValues?: { label: string; value: string }[];
  prominentEffect?: string; // e.g. "恢复 1d4 HP"
  effect?: string;
  usage?: string;
};

type DaggerheartCardData = {
  identity: {
    name: string; formerName?: string; level: number; tier: number;
    ancestry: string; community: string; class: string; subclass?: string;
    characterType: "PC" | "PC-grade L3 NPC";
    conciseDetails?: string[];
  };
  combat: { label: string; value: string; applicable: boolean }[];
  resources: {
    hp: ResourceTrack;
    hope: ResourceTrack;
    stress: ResourceTrack;
    armor?: ResourceTrack;
    cardCounters?: ResourceTrack[];
    actions?: ResourceAction[];
  };
  attributes: { name: string; value: number }[];
  experiences: { name: string; modifier: number }[];
  ancestryFeatures: Ability[];
  communityFeature?: Ability;
  communityPrompts?: string[];
  classFeatures: Ability[];
  subclassFeatures: Ability[];
  domainCards: DomainCard[];
  equipment: EquipmentItem[];
  backgroundSections: { title: string; content: string }[];
  unresolvedSections?: { title: string; items: string[] }[];
  sourceStatus: { sheetRevision: string; runtimeRevision?: number; sessionId?: string; notes?: string[] };
};
```

Data-source rules:
- Identity, build, abilities, cards, equipment and maxima: canonical character sheet.
- HP / Hope / Stress / Armor current values: bound campaign Runtime where mapped.
- Card-specific counters: their declared owner, commonly independent Session State.
- New chat does not mean new game Session.
- If a source is unavailable, render the affected current value as unavailable. Do not silently substitute a starting value.
- GM Fear is never a player-facing resource row.
- No character name, ancestry, maximum, card, feature or item effect is hardcoded into this template.

## 2. Canonical top-level order

1. Character identity header.
2. Compact combat summary.
3. Full-width **战斗资源** block, outside all tabs.
4. Five tabs in this exact order:
   - 属性经历
   - 职业能力
   - 领域卡
   - 装备物品
   - 背景

Tab changes only replace content below the tabs. Header, combat summary and resource block remain in place.

## 3. Resource block — screenshot-traced composition

Reproduce the supplied screenshot. Do not convert this into dashboard tiles, four small cards, badges, or a dense grid.

Heading: **战斗资源**

Exact row order:
1. 生命 HP
2. 希望 Hope
3. 压力 Stress
4. 护甲槽 Armor
5. 释放混沌 · 指示物 (or applicable card-counter label)

Every row:
- Left-aligned resource title.
- Bold current / maximum at far right on the same line.
- Individual circular recording controls below.
- Helper text directly beneath the controls.
- Thin horizontal divider before the next row.
- Generous vertical spacing.

Slot arrangements:
- HP, Hope, Stress: one horizontal row of individual circular controls, one per slot.
- Armor: individually named slots in two columns, e.g. 护甲槽 1 / 护甲槽 2.
- Card counters: individually named tokens in two columns, e.g. 指示物 1 / 指示物 2.
- Checked slots use a dark filled circle with a white check. Unchecked slots use a white/transparent circle with a thin neutral outline.
- Each slot is a real recording control with a touch target. Clicking it toggles exactly one slot and immediately recalculates current / maximum from the same state array.

Exact helper text:
- HP: **勾选 = 剩余生命**
- Hope: **勾选 = 持有希望**
- Stress: **勾选 = 已标记压力**
- Armor: **勾选 = 可用护甲槽**
- Card counter: **勾选 = 可用指示物；每枚对应其卡牌规定的效果**

Resource action:
- If the card defines a replenishment action, show it as a full-width rounded control immediately beneath the card-counter helper text.
- For Unleash Chaos, label: **标记 1 压力，补满指示物**.
- The action must check that an unmarked Stress slot exists. If none exists, disable it and explain why.
- On activation, update exactly one Stress slot and refill the card-counter slots to capacity in the local snapshot. Update both counts immediately.
- Do not nest one pressable/button inside another interactive element. Every slot has exactly one handler and one state transition.
- Unless a separately authorized Runtime transaction is invoked and confirmed, this is a local snapshot operation only.

## 4. Canonical profile tabs

### Tab: 属性经历

- Attributes: two-column grid of separate rounded bordered tiles.
- Attribute label: neutral secondary text.
- Modifier: large, bold and semantically colored:
  - positive: positive accent
  - negative: warning accent
  - zero: neutral accent
- Experiences: one separate bordered list/card below attributes.
- Each Experience name is bold; its modifier is a compact semantic Tag aligned right.
- Do not replace the grid/list with a plain Markdown table or vertical key-value dump.

### Tab: 职业能力

- Group cards by class and subclass.
- Each ability is its own visual block.
- Ability title is prominent.
- Category/source Tag is mandatory.
- Resource-cost Tag is mandatory whenever the feature costs a resource. Show only the cost itself, e.g. **花费 3 希望**, **标记 1 压力**, **每长休一次**.
- Do not show current resource balance, affordability checks, insufficient-resource warnings, remaining amount needed, or projected post-use balance inside ability/domain-card blocks.
- Resource balances belong only in the 战斗资源 block; never duplicate them in ability cards.
- Trigger / frequency Tag is mandatory when applicable.
- Keep effect text separate from cost and trigger.
- Multi-choice effects use bullets.
- Locked features must visibly say **未解锁** and must not look owned.
- Never bury a cost such as "花费 3 希望" inside a paragraph.

### Tab: 领域卡

Each domain card is an independent full-width bordered card:
- Prominent title.
- Domain + level Tag at top-right, e.g. **奥术 · 1级**.
- Type and Recall cost on a secondary metadata line, e.g. **法术 · 回想费用 1**.
- Prominent mechanical payload: dice formula, damage, target count, range or duration.
- Cost and trigger Tags separated from the effect, e.g. **花费 1 希望**, **标记 1 压力**, **远距离**. Show the cost only; never add current-balance or affordability commentary.
- Effect in a readable block.
- Counter/lifecycle rules beneath a divider and a subheading such as **指示物规则**.
- Explicitly show capacity, session-start state, replenishment, duration and session-end reset when present in the source.
- Never omit Recall cost, target/range, trigger, cost, duration or reset rule when the canonical card defines it.

### Tab: 装备物品

Keep these groups distinct:
- Weapons
- Armor
- Equipment / ordinary inventory
- Consumables
- Heirlooms
- Magic items (dedicated subsection)

Weapon card:
- Category / tier Tag.
- Trait, range, damage formula, damage type, proficiency, burden and special features as visible key values.
- Do not combine flat modifiers with proficiency-scaled dice incorrectly.

Armor card:
- Armor Score and Armor Slots.
- Base thresholds, bonuses and final thresholds.
- Explain Armor Slot damage reduction separately.

Consumable card:
- Item name and quantity.
- **消耗品** Tag.
- Effect as a prominent result line, e.g. **恢复 1d4 HP**.
- Show usage/consumption information. Do not bury the effect in body text.
- Do not invent a roll button unless a supported action is actually available.

Magic items:
- Dedicated subsection.
- Complete confirmed activation, cost, charge, recharge and effect information.
- Never invent magical effects for an unconfirmed heirloom.

### Tab: 背景

- Use titled sections/cards for confirmed background, appearance, personality, interests and relationships.
- Keep answered facts separate from unanswered prompts and intentionally deferred mysteries.
- Do not fill unresolved facts by inference.

## 5. DIL render-source skeleton

The following is the canonical component anatomy. When rendering, use the current Daggerheart DIL component set and bind the actual character data into these slots. Do not change the hierarchy or interactions. The example uses named resource arrays to make the recording behavior explicit for a character with HP, Hope, Stress, Armor and one card-counter track. If a character lacks Armor or a card counter, omit that row and its state hook. If a character has multiple card-counter tracks, render each applicable track using the same row anatomy and give each its own state array.

```jsx
{@body const [activeTab, setActiveTab] = DIL.useState("属性经历")}
{@body const [hpSlots, setHpSlots] = DIL.useState(card.resources.hp.slots)}
{@body const [hopeSlots, setHopeSlots] = DIL.useState(card.resources.hope.slots)}
{@body const [stressSlots, setStressSlots] = DIL.useState(card.resources.stress.slots)}
{@body const [armorSlots, setArmorSlots] = DIL.useState(card.resources.armor?.slots ?? [])}
{@body const [counterSlots, setCounterSlots] = DIL.useState(card.resources.cardCounters?.[0]?.slots ?? [])}
{@body const toggle = (slots, setter, index) => setter(old => old.map((v,i) => i === index ? !v : v))}
{@body const filled = slots => slots.filter(Boolean).length}
{@body const canReplenish = stressSlots.some(v => !v)}
<box gap={3}>
  <CharacterHeader data={card.identity} />
  <CombatSummary values={card.combat} />
  <box gap={3}>
    <title size="lg">战斗资源</title>
    <ResourceRow label="生命 HP" slots={hpSlots} maximum={card.resources.hp.maximum}
      helper="勾选 = 剩余生命" onToggle={i => toggle(hpSlots,setHpSlots,i)} layout="horizontal" />
    <divider color="subtle" />
    <ResourceRow label="希望 Hope" slots={hopeSlots} maximum={card.resources.hope.maximum}
      helper="勾选 = 持有希望" onToggle={i => toggle(hopeSlots,setHopeSlots,i)} layout="horizontal" />
    <divider color="subtle" />
    <ResourceRow label="压力 Stress" slots={stressSlots} maximum={card.resources.stress.maximum}
      helper="勾选 = 已标记压力" onToggle={i => toggle(stressSlots,setStressSlots,i)} layout="horizontal" />
    <divider color="subtle" />
    <ResourceRow label="护甲槽 Armor" slots={armorSlots} maximum={card.resources.armor.maximum}
      slotLabels={card.resources.armor.slotLabels} helper="勾选 = 可用护甲槽"
      onToggle={i => toggle(armorSlots,setArmorSlots,i)} layout="two_column" />
    <divider color="subtle" />
    <ResourceRow label={card.resources.cardCounters[0].label} slots={counterSlots}
      maximum={card.resources.cardCounters[0].maximum}
      slotLabels={card.resources.cardCounters[0].slotLabels}
      helper="勾选 = 可用指示物；每枚对应其卡牌规定的效果"
      onToggle={i => toggle(counterSlots,setCounterSlots,i)} layout="two_column" />
    {#if card.resources.actions?.length}
      <button block disabled={!canReplenish}
        onClick={() => {
          const firstFree = stressSlots.findIndex(v => !v);
          if (firstFree >= 0) {
            setStressSlots(old => old.map((v,i) => i === firstFree ? true : v));
            setCounterSlots(old => old.map(() => true));
          }
        }}>
        {card.resources.actions[0].label}
      </button>
      {#if !canReplenish}
        <caption color="danger">没有可标记的压力槽，无法执行此补充操作。</caption>
      {/if}
    {/if}
  </box>
  <ProfileTabs value={activeTab} onChange={setActiveTab}
    options={["属性经历","职业能力","领域卡","装备物品","背景"]} />
  <ProfileContent tab={activeTab} data={card} />
  <SnapshotFooter />
</box>
```

Implementation note: `CharacterHeader`, `CombatSummary`, `ResourceRow`, `ProfileTabs`, `ProfileContent` and `SnapshotFooter` above are named component responsibilities / pseudocomponent slots, not native DIL tags. In an actual DIL response, expand them into the supported DIL primitives (box, row, grid, title, text, badge, divider, pressable, button, checkbox, etc.). Do not emit undefined custom components as if the runtime supports them. Preserve the exact component hierarchy and interactions when expanding.

The code skeleton is a source blueprint, not a claim that DIL can import this Markdown file at runtime. A new conversation must retrieve this source and expand it into the current response's supported DIL components.

## 6. Required visual acceptance test

Before calling any card final, compare it against the reference screenshots and verify all items:

### Resource block
- [ ] Heading is 战斗资源.
- [ ] Row order is HP → Hope → Stress → Armor → card tokens.
- [ ] Each row has left label, right current/maximum, circular slot controls, helper text and divider.
- [ ] HP / Hope / Stress are single horizontal slot rows.
- [ ] Armor / card tokens are individually named two-column controls.
- [ ] Replenishment action is full width and directly under the card-counter row when defined.
- [ ] Each click changes exactly one slot; counts update from those same arrays.
- [ ] Replenishment marks exactly one Stress and refills tokens; disabled when illegal.
- [ ] No nested interactive controls.
- [ ] No Fear resource appears.

### Tabs and card content
- [ ] Five tabs exist in the exact order and labels.
- [ ] Attributes use two-column tiles and semantic modifier colors.
- [ ] Experiences use a separate bordered list with right-side modifier Tags.
- [ ] Abilities show category, cost and trigger Tags; cost Tags state only the cost, with no current-balance or affordability commentary.
- [ ] Domain cards show domain/level, type, Recall cost, prominent mechanics, cost/trigger Tags and lifecycle rules.
- [ ] Consumables surface effects prominently, e.g. 恢复 1d4 HP.
- [ ] Weapons, armor, consumables, heirlooms and magic items are distinguished.
- [ ] Background and unresolved prompts remain separate.

### Data and state integrity
- [ ] Data is for the requested PC / PC-grade L3 NPC and comes from its canonical sheet.
- [ ] Maxima are data-driven, not hardcoded.
- [ ] Runtime-owned current values come from current Runtime state.
- [ ] Card counters come from their actual Session State owner.
- [ ] New chat does not reset an ongoing Session.
- [ ] Local snapshot operations are not claimed as persisted state.
- [ ] The same source template is used in a new chat and an existing chat.

Any failed item means the output is not final and must be corrected before presentation.


## v1.1 cost display simplification

Costs are concise declarative Tags only: `花费 3 希望`, `标记 1 压力`, `每长休一次`. Do not display current Hope/Stress values, whether the character can currently afford the ability, missing amounts, or projected post-use values within ability or domain-card descriptions. Current resource values are displayed exclusively in the 战斗资源 block. This applies to every PC and PC-grade L3 NPC.


## v1.2 ability-tag hierarchy — final visual rule

For every ability/feature card, use exactly this two-line tag hierarchy:

1. **Title line:** ability name on the left; its category/type Tag on the same line, e.g. `基础特性`, `进阶特性`, `精通特性`, `希望特性`, `种族特性`, `社群特性`, or `职业特性`. Do not place category/type Tags in the restriction row.
2. **Metadata line immediately below:** show only applicable restriction / activation Tags, e.g. `花费 3 希望`, `标记 1 压力`, `每长休一次`, `难度 10`, `施法后触发`. These are visually subordinate to the title line.
3. **Effect text:** starts below the metadata line, with choices in bullets.

Do not put the category Tag on a separate line above or below the ability title. Do not mix category Tags with cost, frequency, trigger or difficulty Tags. The category answers **这是什么类型的能力**; the second line answers **使用限制/触发条件是什么**.

This hierarchy is mandatory for all PC and PC-grade L3 NPC ability cards, including class, subclass, ancestry, community and Hope features. Preserve the established card styling, spacing and resource block; this is a targeted hierarchy adjustment, not a redesign.
