# Campaign System Binding

```yaml
campaign_id: bitd_doskvol_01_ash_and_debts
campaign_name: "灰烬与欠账"
system_id: blades_in_the_dark
system_display_name: "Blades in the Dark / 暗影之刃"
status: ACTIVE
ruleset:
  primary_source: "《暗夜刀锋》中文版核心规则书 V1.3"
  original_release: "2017 Digital Release v8.2"
  language: zh-CN
  auxiliary_sources:
    - "官方 Full Player's Kit v8.2"
    - "中文《暗夜冷锋》SRD（修订号未标明，仅辅助核对）"
  conflict_precedence: "核心 V1.3 为基础；Deep Cuts v1.0 明确启用模块覆盖对应条款"
  active_modules:
    source: "用户提供《暗夜刀锋：深度切割 Deep Cuts v1.0》中文文本"
    runtime_reference: "../../Rule_Reference/DEEP_CUTS_V1_RUNTIME.md"
    enabled:
      - "Threat Dice 行动系统（含 Push Yourself、Devil's Bargain、Gather Information、Teamwork 改版）"
      - "Harm 伤害牵动与咬紧牙关"
      - "Trauma 长期项目恢复（叙事化适配）"
      - "Load 显眼6 / 谨慎4"
    deferred:
      - "提升进度钟与递增成长门槛"
      - "整套 Deep Cuts Downtime"
      - "Whisper 修订能力"
      - "新科技、派系与另一个生命世界催化剂"
  errata_policy: "如发现与锁定版本相关的勘误，登记后再决定是否纳入；不静默改版"
setting:
  city: Doskvol
  city_source: "核心规则书 V1.3"
  expansion: null
  optional_rules:
    - "Deep Cuts v1.0：仅启用 ruleset.active_modules.enabled 所列模块"
campaign:
  play_mode: "Single-player open campaign; independent operator; Crew not yet established"
  module_id: null
  opening_score_id: null
  current_phase: FREE_PLAY
  canon_started: true
players:
  pc_count: 1
  player_count: 1
  pcs:
    - "Orlan Pandren"
crew:
  type: null
  name: null
  tier: null
  hold: null
  lair: null
  hunting_grounds: null
  claims: []
  upgrades: []
  special_abilities: []
runtime:
  current_score_id: null
  active_factions: []
  active_clocks: []
  open_rule_issues: []
```

## 绑定约束

1. 本 Campaign 只使用 `system_id: blades_in_the_dark`。
2. 任何其他系统的属性、骰型、资源、伤害或阶段规则均不得混入。
3. 角色卡与 Crew Sheet 建立后，按其实际能力触发式加载规则；不扫描未选择能力。
4. 规则疑点优先查本系统 V1.3 私人原始资料，再查公开运行摘要。
5. 如确需使用扩展或社区规则，必须先由玩家明确同意，并记录名称、版本和来源。
6. 角色、Crew、派系、时钟和 Score 的状态变化必须有游戏事件依据。

## 当前战役运行模块

本 Campaign 的运行时规则入口为 [Deep Cuts v1.0 运行手册](../../Rule_Reference/DEEP_CUTS_V1_RUNTIME.md)。核心 V1.3 仍作为基础规则来源；Deep Cuts 只覆盖手册启用清单中明确列出的规则。不得将整本扩展视为全部启用，也不得把其他 Campaign 的规则状态套用到本战役。
