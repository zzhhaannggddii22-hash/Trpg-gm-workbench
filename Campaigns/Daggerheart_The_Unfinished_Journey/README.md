# 未竟之旅｜藏法的长期战役

> Campaign Status: READY_NOT_STARTED  
> Canon: FORMAL_CAMPAIGN  
> system_id: daggerheart  
> Ruleset: 《匕首之心》中文版 1.3 / Daggerheart Core Set  
> Expansion: CORE_ONLY（Hope & Fear 扩展关闭；Core 基础 Hope / Fear 规则正常使用）  
> Execution: QUICK_RESOURCE_STATE · PYTHON_RUNTIME_EXCEPTION_ONLY

## 战役定位
《未竟之旅》是一场长期单人冒险战役。体验方向参考《诡秘之主》所呈现的长期世界沉浸感：世界有自身历史、社会结构、组织、传闻、隐秘和日常生活；角色从具体的人与事出发，逐渐认识世界更深处的层次。采用传统冒险、探索、奇遇的基调。

这不是围绕灵魂转移谜团展开的单线解谜。藏法有自己的生活、欲望、选择和冒险理由；灵魂转移只是人物背景的一部分。

## 世界与起点
- 世界：埃尔维恩（暂名）
- 起点：边境贸易城镇「灰帆镇」（暂名）
- 据点：灰帆镇外围的一处旧宅，属于藏法当前的独立落脚点
- 初始状态：离开家族庇护、没有稳定收入，靠委托与个人能力维持生活

## Session 结构
- Session 01：以一个快速入场的短遭遇开场，让玩家迅速进入行动状态并熟悉核心机制。
- 短遭遇是正式长战役的第一段内容，不是测试桌、独立模组或非正史事件。
- 开场之后自然进入更广阔的灰帆镇生活、委托、探索与人际网络。
- 尽快引入第一位 PC 级 L3 NPC 伙伴；该 NPC 有自己的目标、判断、行动和成长，不是玩家的附属工具人。

## 当前冒险模组

- **《檀木林信使》**：作为《未竟之旅》Campaign 下的新 Module 运行，沿用藏法的角色与战役连续性，不建立独立 Campaign。模组资料位于 [Modules/Thornwood_Messenger](./Modules/Thornwood_Messenger/README.md)；两位既有 L3 伙伴的组队与互动准备见 [GM-only 伙伴整合计划](./Modules/Thornwood_Messenger/03_COMPANION_INTEGRATION_GM_ONLY.md)。

## 目录
- SYSTEM_BINDING.md：规则系统与版本绑定
- CAMPAIGN_STATE.md：当前战役状态
- WORLD_CANON.md：世界与起点 CANON
- PC_CANGFA.md：玩家人物卡
- NPC_ROSTER.md：NPC 总表与角色独立性要求
- NPC_01_WOLF_GIRL_CHARACTER_CARD.md：首位 PC 级 L3 NPC 正式人物卡（静态 canonical sheet，当前未绑定 Runtime）
- NPC_01_WOLF_GIRL_GM_ONLY.md：首位 L3 伙伴私有档案
- NPC_02_LISETTE_VEYLAN_CHARACTER_CARD.md：第二位 PC 级 L3 NPC 正式静态人物卡（尚未引入、未绑定 Runtime）
- NPC_02_LISETTE_VEYLAN_GM_ONLY.md：莉赛特的 GM 私有档案
- ROLL_INTEGRATION.md：藏法人物卡与 Daggerheart 检定器绑定契约
- Sessions/SESSION_01_PREP_GM_ONLY.md：Session 01 幕后准备
- Sessions/SESSION_01_QUICK_ENCOUNTER_GM_ONLY.md：正式开场短遭遇
- Sessions/SESSION_01_STATE.md：Session 01 状态
- Sessions/SESSION_01_LOG.md：Session 01 实际记录
- PREFLIGHT.md：开团前检查
- 人物卡展示入口：先读取 `../../GM_Training/CHARACTER_CARD_DISPLAY_STANDARD.md`，再读取 `../../Systems/Daggerheart/Templates/CHARACTER_CARD_DISPLAY_STANDARD.md` 与 `../../Systems/Daggerheart/Templates/DAGGERHEART_PC_L3NPC_CARD_TEMPLATE.md`，最后读取本战役正式人物卡与 Runtime / Session State。

## 运行原则
- 只使用 main，直接维护主线。
- 过去发生的事实不被随意改写；可以补充此前未知但合理的细节。
- 当下与未来的行动会改变人物、关系、组织与世界状态。
- 规则服务于沉浸和叙事；但规则触发、数值与资源结算必须准确。
- 普通检定、攻击与资源增量默认按 `ROLL_INTEGRATION.md` 的快速路径执行；Python Runtime 仅用于明确的复杂联动、状态冲突/恢复/对账、必须依赖其事务状态机的机制，或用户明确要求 Runtime。
- 当前活动对话以单一 Quick Resource State 维护动态资源；`Runtime/state/campaign.json` 是跨会话检查点。Python Runtime 的常驻实例只服务于例外事务，不与 Quick Resource State 并列成为第二份活动账本。
- 玩家说「开始」之前只做准备，不进入场景。
