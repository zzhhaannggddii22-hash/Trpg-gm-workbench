# 战役世界状态与连续性

Knowledge 的 `07_RUNTIME_CONTROL_PROTOCOL.md` 与 `CONTINUOUS_ADVENTURE_RUNTIME.md` 规定如何确认场景、在场者和空间关系。`13_PREP_TO_RUNTIME_HANDOFF_STANDARD.md` 规定开场、资料索引与现场摘编。已登记的资料、人物卡和历史叙述可以提供线索。本桌的现状以已提交的运行状态和更正为准。

启用场景登记的战役会保存当前场景、在场名单、NPC 最后确认地点。换景时，每位到场 NPC 都需有自己的移动或到场依据。队伍离开后，留下的人仍保有最后确认地点。再次登场时，GM 可用地点 ID 核对起点。未登记地点使用固定称呼。更新与最终叙事一起提交，校验失败时可以重试该回合。

## 写入和回滚

本地工作台 API 用 `PATCH /api/gm/sessions/{session_id}/state` 更新结构化世界记录。传入当前 `expected_revision`，并在 `state.campaign_world` 提交 `reason` 和本次涉及的记录。NPC 修改提交该 NPC 的完整记录。事件一经确认，后续事件用 `causes` 引用已有事件。本次新增的事件按请求中的顺序处理。后果由已确认事件触发，`resolved_by` 为空表示待结算。结算事件的 `causes` 应包含触发事件。

```json
{
  "expected_revision": 4,
  "state": {
    "campaign_world": {
      "reason": "桌上已确认玩家把路线图交给值守者",
      "npcs": {
        "npc.keeper": {
          "name": "值守者",
          "goal": "守住村口",
          "activity": "检查路线图",
          "relationships": {"pc": "初步信任"}
        }
      },
      "events": {
        "map_handover": {
          "kind": "player_action",
          "description": "玩家交出路线图",
          "actors": ["pc", "npc.keeper"]
        }
      },
      "consequences": {
        "patrol": {
          "trigger": "map_handover",
          "description": "一队巡逻员会去核对南路",
          "due": "日落前"
        }
      }
    }
  }
}
```

`POST /api/gm/sessions/{session_id}/state/rollback` 接收当前 `expected_revision` 和 `reason`，撤销当前版本对应的最近一次结构化更新或可回滚的换景。回滚创建新版本和更正记录。已经交付的旧叙事留作审计。换景之后已有下一次叙事时拒绝场景回滚。

## 动态检索接入

现有 `inspect_session` 用 `fact_query` 查找世界条目，用 `fact_key` 读回原记录。条目键为 `campaign_world.npcs.<ID>`、`campaign_world.events.<ID>` 和 `campaign_world.consequences.<ID>`。NPC 条目以相同 ID 读取最后确认地点。检索结果带状态版本。建议在动态检索联调时用战役、状态版本和条目 ID 校验缓存，并以当前状态定向读回条目。已发生事件可供解释因果，待结算后果只供 GM 评估下一步。

运行时自动写入场景与位置。NPC 目标、关系、行为以及因果和后果通过本地 API 确认写入。模型可以使用这些记录继续叙事。当前的空间验证覆盖结构化登记及登记原文的交付，需要真实模型测试其发起登记的稳定性。
