# Session 001｜灰栅事务所的第一日

## 基本信息

- Session：SESSION_001
- Campaign：bitd_doskvol_02_new_crew
- Run：RUN_GB_001
- 游戏内时间：Campaign Day 1，上午；具体历法日期未建立
- 系统与版本：Blades in the Dark /《暗夜刀锋》；中文核心规则书 V1.3（2017 Digital Release v8.2）
- Module：无（Campaign Free Play）
- 玩家角色：藏法（Whisper）
- 核心伙伴：小狼女（Cutter）、融合骑士（Spider）
- 实际游玩时长：进行中

## 事实记录

### EVT_GB_001_OPENING｜开场场景呈现

~~~yaml
event_id: EVT_GB_001_OPENING
event_revision_id: EVT_GB_001_OPENING_R2_PRESENTED
revision_of: EVT_GB_001_OPENING_R1
batch_id: BATCH_GB_001_PRESENT
base_revision: GB-R1-INITIAL
target_revision: GB-R2-OPENING
occurred_at: "Campaign Day 1, morning"
presentation_status: PRESENTED
response_status: RESPONDED
visibility: PLAYER_VISIBLE
recipient_scope: PLAYER_PC_ZANGFA
affected_entities:
  - SCN_GB_001_OPENING
  - PC_PLAYER_ZANGFA
  - PC_COMPANION_LYCAN
  - PC_COMPANION_FUSED_KNIGHT
source_ref:
  - "Campaign CREW_STATE.md: lair concept and location band"
  - "Campaign CHARACTER_STATE.md and character dossiers"
  - "GM scene presentation in current conversation"
payload_version: R2
payload_fingerprint: NOT_AVAILABLE
commit_status: APPLIED_PENDING_READBACK
presentation_segments:
  - segment_id: SEG_GB_001_OPENING
    content_ref: "Assistant message headed 灰栅事务所 · 第一日"
    recipient_scope: PLAYER_PC_ZANGFA
    delivery_channel: ChatGPT conversation
    delivery_state: PRESENTED
    presented_at: "2026-12-03 (conversation date)"
    evidence_ref: "Current conversation transcript"
runtime_application:
  status: APPLIED
  applied_to_revision: GB-R2-OPENING
  reconciliation_ref: "RUNTIME/GM_BATCHES/GB_001_PRESENT_PUBLISHED.md"
  applied_field_paths:
    - runtime.phase
    - runtime.current_scene_id
    - runtime.scene_status
    - runtime.entry_presented
    - runtime.game_time
    - runtime.location
    - runtime.present_characters
    - resume.can_advance
~~~

**场景与事件：**

- 开场位于灰栅事务所的巢穴：乌鸦区外缘、邻近平民工人区的旧马车房／货运院落；具体街道门牌尚未建立。
- 时间为 Campaign Day 1 上午，雨刚停。院内石板潮湿，临街货运门半开，街上有车轮声，远处传来工厂汽笛。
- 事务所的临街区域用于货箱和工具存放，后院留有集合与训练空间，办公室窗户开着，桌上有文件。
- 小狼女在内院比较几条颜色鲜艳的布带与外套搭配，并向藏法询问意见。
- 融合骑士在办公室阅读一本书并做笔记。
- 藏法在场；玩家尚未声明本场第一项行动。

### 玩家行动与选择

- 尚无已声明的游戏内行动。等待玩家选择。

### 判定与规则

- 本次开场没有触发骰子判定、资源消耗、Score 或 Downtime。
- 无初始 Clock。

### 资源与世界状态

- 三名 PC 初始资源保持人物卡记录：Stress 0/9、无 Trauma、无 Harm、XP 0。
- Crew 维持开局基线；本事件未改变 Coin、Heat、Wanted、Rep、Tier、Hold、Turf、Claims 或派系关系。
- 当前阶段：FREE_PLAY；活动 Score：无。

## 未解决事项

- 当前没有由开场事件产生的待处理威胁或任务。
- 下一步由玩家选择。

## 场景续接信息

- 当前场景 ID：SCN_GB_001_OPENING
- 场景状态：ACTIVE
- 本场模式：NEW START
- 入口描述已向玩家呈现：是
- 最后一个已呈现事件：EVT_GB_001_OPENING
- 玩家最近一次行动：尚无游戏内行动
- 当前尚待回应的玩家意图：无；等待玩家作出第一项选择
- 游戏内时间与地点：Campaign Day 1 上午；灰栅事务所巢穴，乌鸦区外缘
- 在场人物：藏法、小狼女、融合骑士
- 尚未合并进 Runtime State 的事件增量：无
