# Campaign System Binding｜Lauren Cheng

```yaml
campaign_id: triangle_agency_lauren_cheng
system_id: triangle_agency
system_entry: Systems/Triangle_Agency/README.md
ruleset:
  name: "Triangle Agency / 三角机构"
  edition: "中文 v22"
  language: "zh-CN"
  authority: "用户指定的中文 v22 主规则书"
status: candidate_setup
runtime_overrides:
  mechanisms:
    chaos_runtime:
      status: DISABLED
      activation: NOT_AUTHORIZED
    dice_resolution:
      status: DISABLED
      readiness: DESIGN_NOT_ENABLED
```

## 权威入口

- 系统资料：[Systems/Triangle_Agency](../../Systems/Triangle_Agency/README.md)
- 规则检阅：[Rule_Reference](../../Systems/Triangle_Agency/Rule_Reference/README.md)
- 规则原文：[中文 v22 Markdown](https://github.com/p33333333333333l/triangle-agency-ai-zh/blob/7f6d52f40bbd3ff1a6c383ba2431c9aecda283b1/最终交付_v22/triangle_agency_zh.md)；涉及版面、图表或轨迹时回查同一提交的 PDF。
- 通用人物模拟：[CHARACTER_SIMULATION_SKILL.md](../../GM_Training/CHARACTER_SIMULATION_SKILL.md)

## Campaign 专属边界

1. 本 Campaign 只使用 Triangle Agency 中文 v22，不混入其他系统机制。
2. 不继承 Zarek Campaign 的 Chaos Runtime 授权、Starting Chaos、Loose Ends、Time 桌规、关系、人物资源或历史裁定。
3. Chaos Runtime 当前未启用；只有用户明确授权并写入本 Campaign Binding 后才可使用。
4. Dice Resolution 专属管线当前为 DISABLED；不得声称已启用。
5. Campaign 尚处于 `candidate_setup`，未选择模组、未建立 Session，也未获准开始游戏。
6. 人物静态构建数据以正式人物卡为准；动态资源在 Campaign 开始后按本 Campaign 的权威状态记录。
