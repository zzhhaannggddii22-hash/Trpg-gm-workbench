# Campaign System Binding

```yaml
campaign_id: bitd_doskvol_01_ash_and_debts
campaign_name: "灰烬与欠账"
system_id: blades_in_the_dark
system_entry: Systems/Blades_in_the_Dark/README.md
system_display_name: "Blades in the Dark / 暗影之刃"
status: active
ruleset:
  edition: "中文核心规则书 V1.3（2017 Digital Release v8.2）"
  primary_source: "《暗夜刀锋》中文版核心规则书 V1.3"
  original_release: "2017 Digital Release v8.2"
  language: zh-CN
  auxiliary_sources:
    - "官方 Full Player's Kit v8.2"
    - "中文《暗夜冷锋》SRD（修订号未标明，仅辅助核对）"
  conflict_precedence: "核心 V1.3 为基础；Deep Cuts v1.0 明确启用模块覆盖对应条款"
  active_modules:
    source: "《灰烬与欠账》已批准的 Deep Cuts v1.0 桌面适配；原始规则文本本次未重新取得/核验"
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
# 以下 campaign / players / crew / runtime 为建档历史字段。当前状态由战役入口定位。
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

当前阶段、进行中的行动、人物与 Crew 数据从[战役入口](./README.md)定位到有效快照和事件；此处保留的建档值只用于追溯初始配置。

## 绑定约束

1. 本 Campaign 只使用 `system_id: blades_in_the_dark`。
2. 任何其他系统的属性、骰型、资源、伤害或阶段规则均不得混入。
3. 角色卡与 Crew Sheet 建立后，按其实际能力触发式加载规则；不扫描未选择能力。
4. 规则疑点优先查本系统 V1.3 私人原始资料，再查公开运行摘要。
5. 如确需使用扩展或社区规则，必须先由玩家明确同意，并记录名称、版本和来源。
6. 角色、Crew、派系、时钟和 Score 的状态变化必须有游戏事件依据。

## 本战役行动节奏与连续 Scope 适配

本节记录玩家已明确批准的 Campaign-level pacing adaptation；它不修改核心 V1.3 的 Score、Payoff、Heat、Entanglements 或单项 Downtime Activity 规则。

- **默认玩法重心：** 探索、行动与挑战遭遇优先；调查、信息拼凑和推理作为行动辅料。具体主持要求见系统级 [INVESTIGATION_PACING_GUIDANCE.md](../../INVESTIGATION_PACING_GUIDANCE.md)。
- **Scope 规模：** 倾向紧凑、可独立完成的 Score。长任务可以由多个子 Scope 组成；每个子 Scope 有独立即时目标、遭遇和结果，父级只维护总体目标与跨阶段状态。
- **子 Scope 收束：** 每个子 Scope 都正常完成 Score Closeout。长任务仍在继续，不构成跳过 Payoff、Heat 或 Entanglements 的理由。
- **正常 Downtime：** 子 Scope 之间有充足虚构时间时，按本 Campaign 现行 V1.3 Downtime 预算正常进行（通常每名 PC 2 项基础活动；其他已批准的活动/费用约定继续有效）。
- **压缩 Downtime（本战役桌面适配）：** 子 Scope 之间时间有限、但仍存在短暂休整窗口时，每名 PC 可进行 **1 项标准 Downtime Activity**。该活动按 V1.3 对应规则正常执行；不改变骰型、成功档位、Coin 成本、项目进度或活动内容。
- **连续行动：** 若局势确实没有可用休整间隔，玩家可选择直接进入下一子 Scope；未使用的活动不累积、不兑换，也不自动转移到之后的 Downtime。此时仍完成 Score Closeout 的 Payoff、Heat、Entanglements 等结算，但不虚构 PC 活动窗口；NPC/Faction 也不因结算流程本身自动获得一轮行动，只有现实中确实发生的时间、机会或触发事件才推动其行动。
- **不得机械压缩：** 不因“任务很长”就默认只给一项活动；也不因“Score 刚结束”就无视世界中的紧急程度。按实际经过的时间、角色状态和当前压力判断，并在玩家选择前说明可用窗口。

这项适配只影响本 Campaign 的 Downtime 活动窗口，不是 Deep Cuts Downtime，也不适用于其他 Campaign。

## 当前战役运行模块

本 Campaign 可先用 [Deep Cuts 战役规则汇总](../../Rule_Reference/DEEP_CUTS_RULES_COMPENDIUM.md) 定位已启用范围，具体运行条文查 [Deep Cuts v1.0 运行手册](../../Rule_Reference/DEEP_CUTS_V1_RUNTIME.md)。汇总与详细条目有实质出入时，从已核的适用原文、现行绑定和有效战役适配确认该条的处理。核心 V1.3 仍作为基础规则来源；Deep Cuts 只覆盖手册启用清单中明确列出的规则。不得将整本扩展视为全部启用，也不得把其他 Campaign 的规则状态套用到本战役。
