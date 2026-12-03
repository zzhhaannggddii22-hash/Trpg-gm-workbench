# Runtime State｜泉源永恒

- Campaign：triangle_agency_zafa
- Module：springs_eternal
- Session：SESSION_01
- Mission：springs_eternal/mission_01
- Ruleset：Triangle Agency 中文 v22
- Runtime Revision：SE01-R001
- State：MISSION INITIALIZED / NOT ENTERED
- Resume Mode：NEW START
- Current Scene ID：NONE
- Entry presented：false
- Game time：NOT STARTED
- Current location：NONE
- Player character：扎法（Zafa）
- Companion：程乐言（Lauren Cheng）
- Character resources：已按当前正式人物卡完成开场基线核对；本任务尚无资源变化。人物卡仍为角色资源权威。
- Chaos Runtime：ENABLED（Campaign 默认授权）
- Chaos Pool：CREATED — current balance 0
- Mission-start grant：Starting Chaos 0，已按独立 +0 transition 应用
- Branch identity：主要城市总部（Main City Headquarters；非中心城）
- Branch Loose Ends：0（唯一权威见 Campaign State）
- v22 Branch table row：0–10 → Starting Chaos 0；Weather Events 0；累计限制仅 Agency employment contract
- Weather Events：count 0；无需投掷天气骰；本任务尚无 Weather Event
- Session Preflight：COMPLETE — Gate READY
- Pending player action：NONE（等待开场场景呈现）
- Advance authorization：GRANTED — 用户已在本对话明确要求启动；普通推进在开场实际呈现后生效
- Last applied setup event：triangle_agency_zafa/springs_eternal/mission_01/weather_setup_001
- Applied setup events：
  - triangle_agency_zafa/springs_eternal/mission_01/chaos_pool_created_001
  - triangle_agency_zafa/springs_eternal/mission_01/branch_starting_chaos_granted_001
  - triangle_agency_zafa/springs_eternal/mission_01/weather_setup_001
- Setup batch：triangle_agency_zafa/springs_eternal/session_01/batch/mission_setup_001

## 场景状态
任务初始化已完成，但开场尚未呈现。晨会、任务简报及任何模组场景均尚未发生；不得将计划内容写成 Session CANON。

## 待办与启动边界
- 首次开场：待本对话向玩家实际呈现；呈现后沿独立 opening event 更新 Runtime 与 Session Log。
- 当前场景人物：程乐言的人物投影与正式 L3 机械边界已载入；其他命名 NPC 尚未进入本场，首次接触前按原文事实闸门核验。
- Python Runtime：当前无检定/骰子需要，不初始化；首次实际需要掷骰时按 Workflow 按需装载一次并复用。
- 规则与模组专属核验：Prep Rule Validation 已完成，见 `07_SOURCE_AND_RULE_CROSSCHECK.md`；现场遇到未覆盖例外或高影响裁定时，仍按规则调用路由回查权威原文。
- 资源流水：见 `08_RESOURCE_LEDGER.md`；人物卡为角色资源唯一权威，账本记录任务交易与引用。

## 来源
- Campaign Binding：Campaigns/Triangle_Agency_Zafa/SYSTEM_BINDING.md
- Campaign State：Campaigns/Triangle_Agency_Zafa/CAMPAIGN_STATE.md
- Chaos Runtime Protocol：Systems/Triangle_Agency/Rule_Reference/03_CHAOS_RUNTIME_PROTOCOL.md
- 扎法人物卡：Campaigns/Triangle_Agency_Zafa/人物档案/扎法_正式人物卡.md
- 程乐言人物卡：Campaigns/Triangle_Agency_Zafa/人物档案/程乐言_同行特工人物卡.md
- Resource Ledger：`08_RESOURCE_LEDGER.md`
