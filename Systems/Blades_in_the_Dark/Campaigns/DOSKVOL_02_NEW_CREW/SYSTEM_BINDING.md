# Campaign System Binding

```yaml
campaign_id: bitd_doskvol_02_new_crew
campaign_name: "暗夜刀锋：灰栅事务所战役"
system_id: blades_in_the_dark
system_entry: Systems/Blades_in_the_Dark/README.md
system_display_name: "Blades in the Dark / 暗夜刀锋"
status: preparation
ruleset:
  edition: "中文核心规则书 V1.3（2017 Digital Release v8.2）"
  primary_source: "《暗夜刀锋》中文版核心规则书 V1.3"
  original_release: "2017 Digital Release v8.2"
  language: zh-CN
  auxiliary_sources:
    - "官方 Full Player's Kit v8.2"
    - "中文《暗夜冷锋》SRD（修订号未标明，仅辅助核对）"
  conflict_precedence: "核心 V1.3 为基础；本 Campaign 在 RULE_ADOPTION.md 明确采用的 Deep Cuts v1.0 模块覆盖对应条款"
  adoption_reference: "./RULE_ADOPTION.md"
setting:
  city: Doskvol
  city_source: "核心规则书 V1.3"
  expansion: null
  optional_rules:
    - "Deep Cuts v1.0：仅采用 RULE_ADOPTION.md 明确列出的模块"
campaign:
  play_mode: "Single-player campaign with one player-controlled PC and two GM-run PC-level core companions"
  opening_structure: "CREW_FIRST"
  module_id: null
  opening_score_id: null
  current_phase: NOT_STARTED
  canon_started: false
players:
  player_count: 1
  player_controlled_pcs: 1
  gm_run_pc_level_companions: 2
  total_pc_level_characters: 3
crew:
  exists_at_opening: true
  type: "Bravos"
  name: "灰栅事务所（Greybar Company）"
  tier: 0
  hold: "Strong"
  lair: "乌鸦区外侧或邻近平民/工人居住区的改造旧马车房/货运院落"
  hunting_grounds: "Crow's Foot（乌鸦区，约3–4个相邻街区）"
  claims: []
  upgrades:
    - "Training: Prowess"
    - "Cohort: Gang/Thugs"
    - "Bravos Rigging"
    - "Secure Lair"
  special_abilities:
    - "Forged in the Fire"
  opening_resources:
    rep: 0
    turf: 0
    crew_xp: "0/8"
    coin: 1
    vault_capacity: 4
    heat: 0
    wanted_level: 0
  faction_status:
    The_Crows: 0
    Bluecoats: -1
    Lampblacks: 1
    upgrade_beneficiary_and_harmed_factions: "玩家保留，尚未指定"
runtime:
  phase: NOT_STARTED
  current_score_id: null
  active_factions: []
  active_clocks: []
  open_rule_issues: []
start_gate:
  required_player_phrase: "开始"
  may_start_without_explicit_authorization: false
```

## 绑定约束

1. 本 Campaign 只使用 `system_id: blades_in_the_dark`，规则版本锁定为中文核心规则书 V1.3。
2. Deep Cuts v1.0 不是系统全局默认规则；本 Campaign 只启用 `RULE_ADOPTION.md` 列明的模块。
3. 《灰烬与欠账》的 Crew、PC、派系、关系、状态、个人桌规、单人战役特例与事件均不继承。
4. 本 Campaign 的两名核心伙伴具有完整 PC-level 角色资源。不得套用旧单人战役中「L3 伙伴不是额外 PC」的限制，也不得把他们降为 Cohort、普通 NPC 或免费辅助骰来源。
5. 本 Campaign 的角色特殊能力、装备与超自然能力，必须在角色机械卡中按选定 Playbook、能力来源和本桌批准适配建立；不得仅凭叙事设定自动赋予规则效果。
6. Crew 在开局时已成立，但 Crew Type、名称、Tier、Hold、Lair、Claim、Upgrade、Coin 与派系关系尚未确认；不得从旧 Crew 复制数值。
7. 正式游戏只在玩家明确说「开始」后启动。Preflight 未通过时，只暂停受影响的规则裁定，不擅自开始剧情。
