# Campaign System Binding｜Zafa

```yaml
campaign_id: triangle_agency_zafa
system_id: triangle_agency
system_entry: Systems/Triangle_Agency/README.md
ruleset_version: "中文 v22"
ruleset:
  name: "Triangle Agency / 三角机构"
  edition: "中文 v22"
  language: "zh-CN"
  authority: "用户指定的中文 v22 主规则书"
status: active
runtime_overrides:
  mechanisms:
    chaos_runtime:
      status: ENABLED
      activation: DEFAULT_AUTHORIZED_FOR_THIS_CAMPAIGN
      scope: ALL_MODULES_IN_THIS_CAMPAIGN
      mission_pool: INITIALIZE_PER_V22_MISSION_SETUP
```

## 权威入口

- 系统资料：[Systems/Triangle_Agency](../../Systems/Triangle_Agency/README.md)
- 规则检阅：[Rule_Reference](../../Systems/Triangle_Agency/Rule_Reference/README.md)
- 规则原文：[中文 v22 Markdown](https://github.com/p33333333333333l/triangle-agency-ai-zh/blob/7f6d52f40bbd3ff1a6c383ba2431c9aecda283b1/最终交付_v22/triangle_agency_zh.md)

## Campaign 隔离

1. 本 Campaign 独立使用 Triangle Agency 中文 v22。
2. 不继承 Campaigns/Zarek 的任何 Campaign Binding、桌面裁定、Runtime 状态、模组状态或角色状态。
3. 不继承扎雷克的职级、Competency 轨迹、Playwall 解锁、QA、Harm、Burnout、嘉奖、处分、补给、装备、Time、关系数值或 NPC 共同经历。
4. 扎法的旧世界记忆仅为模糊、零碎的主观印象；不能用作规则知识、机构权限、调查情报或角色资源。
5. Chaos Runtime 已获用户默认授权，在本 Campaign 所有任务中启用，不需要每个模组重复征求授权。
6. 每个任务仍须按中文 v22 任务准备流程独立创建 Chaos Pool；不得跨任务继承池值。任务开始时必须读取当前 Branch Loose Ends，按 v22 表格确定 Starting Chaos、Weather Events 与分部限制。若权威数值无法核验，相关初始化保持 PENDING，不得以 0 代替。
7. 新模组必须在本 Campaign 内独立建立状态与记录。

## Chaos Runtime 授权

用户明确确认：“授权使用，默认授权使用”。本授权适用于 `triangle_agency_zafa` 的所有模组。它不代表跳过规则规定的任务初始化，也不自动改变其他系统或其他 Campaign 的 Binding。

本文件只绑定系统与规则版本及本 Campaign 运行授权，不替代人物卡、NPC 档案或后续模组 Preflight。
