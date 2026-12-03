# 未竟之旅｜藏法的有限长度长期战役

> Campaign Status: READY_NOT_STARTED
> Ruleset: 《匕首之心》中文版 1.3 / Daggerheart Core Set
> Expansion: CORE_ONLY
> Execution: QUICK_RESOURCE_STATE · PYTHON_RUNTIME_EXCEPTION_ONLY
> Main Arc: 约 8–10 场核心冒险；支线与个人故事按玩家兴趣自然穿插，不设战役总场数上限

## 战役定位
有限长度的单人奇幻冒险战役，主线有明确最终收束，但战役总场数不做机械限制。支线、角色成长、地方生活、探索和奇遇可以自然穿插。体验以沉浸于一个独立运转的世界为基础：冒险、生活与意外是展示这个世界的不同角度，而不是三种互不相关的任务栏目。

这不是围绕藏法灵魂转移谜团展开的单线解谜。藏法、艾妮娅与莉赛特都有独立生活、欲望、关系和选择。不是所有异常、人物和支线都与主线有关。

## 世界与主线
- 世界：埃尔维恩（暂名）；起点：灰帆镇；据点：外围旧宅。
- 世界资料：WORLD_CANON.md、WORLD_ATLAS.md、FACTIONS_AND_POWER.md、WORLD_EVENTS_AND_RUMORS.md。
- 主线暂名「失路之网」：逐渐发现古代道路稳定系统「归途网」的局部节点失序，找到中央「归途枢纽」，阻止失路现象扩张，并决定如何校准、改道或停机。开局不向玩家讲解真相。详见 MAIN_STORY_ARC_GM_ONLY.md。主线阶段不是固定场次表，玩家可提前推进或暂缓。
- 支线与个人成长：SIDE_STORIES_AND_CHARACTER_ARCS_GM_ONLY.md，包含 L3 伙伴的个人成长方向、世界化原则与奇遇灵感种子。

## Session 01
- 正式开场：《旧钟塔下的回声》。
- 目标：藏法、艾妮娅、莉赛特在共同危机中初识并合作，留下后续同行的自然理由。
- 开场 GM-only 资料：Sessions/SESSION_01_OPENING_GM_ONLY.md。
- 旧方案「涨水前的旧渡桥」已撤销，不属于当前 CANON；旧文件仅保留为退役标记。

## 既有模组
《檀木林信使》仍是可调用的早期冒险素材，不再承担三人初识/组队功能。是否运行取决于玩家路线，不是强制主线门槛。

## 运行原则
- 只使用 main，直接维护主线。
- 用户明确重置的战役进度不继承旧场景、旧检定、旧关系或旧资源变化；保留静态人物卡和未发生的 GM PREP。
- 普通检定、攻击与资源增量默认走 ROLL_INTEGRATION.md 快速路径；Python Runtime 仅在复杂联动、状态冲突/恢复、必须依赖其事务状态机或用户明确要求时调用。
- 当前活动对话以单一 Quick Resource State 维护动态资源；Runtime/state/campaign.json 是跨会话检查点。
- 玩家说「开始」之前只做准备，不进入场景。
