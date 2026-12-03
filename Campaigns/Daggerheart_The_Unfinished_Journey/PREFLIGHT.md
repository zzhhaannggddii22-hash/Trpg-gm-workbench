# Preflight｜未竟之旅

状态：PREPARATION_READY / NOT_STARTED。当前准备不等于正式开场；只有用户明确输入「开始」后才进入场景。

## 战役绑定
- [x] Campaign：未竟之旅；单人玩家角色为藏法。
- [x] 规则：Daggerheart Core Set / 用户指定中文版 1.3。
- [x] Hope & Fear 扩展关闭；Core 基础 Hope / Fear 正常使用。
- [x] 世界起点：埃尔维恩／灰帆镇；世界地理、势力、动态事件与主线准备已建立。
- [x] 目标长度：约 10–12 场 Session；主线最终目标为找到并处理归途枢纽，阻止失路现象扩张。
- [x] Session 01 新开场：《旧钟塔下的回声》。
- [x] 旧开场「涨水前的旧渡桥」已退役，不属于当前 CANON。

## 人物与关系
- [x] 藏法正式静态人物卡保留；初始创建值为 HP 6、Hope 2、Stress 上限 7、Armor Score 2、Evasion 10、阈值 7/13、Proficiency 1。
- [x] 艾妮娅与莉赛特的正式静态人物卡和 GM 私有档案保留。
- [x] 两位 NPC 的 L3 模拟投入等级与角色等级 1 / Tier 1 明确区分。
- [x] 重置后藏法、艾妮娅、莉赛特尚未相识；旧桥互动与旧关系推进不恢复。
- [x] 两位伙伴各自拥有独立资源状态的初始化设计；不复制藏法资源，不建立共享账本。正式开始前按活动 Quick Resource State 初始化并纳入状态维护。

## 世界与战役准备
- [x] WORLD_CANON：世界基调、起点与事实边界。
- [x] WORLD_ATLAS：灰帆镇、周边道路与探索地点。
- [x] FACTIONS_AND_POWER：镇务厅、商路会、旧迹勘测社及关系。
- [x] WORLD_EVENTS_AND_RUMORS：当前地方事务、传闻与推进边界。
- [x] MAIN_STORY_ARC_GM_ONLY：主线真相、阶段揭示、约 10–12 场弹性结构、最终目标与结局边界。
- [x] SESSION_01_OPENING_GM_ONLY：共同危机、三人相识、协作路径与后续钩子。

## 运行与连续性
- [x] 活动对话采用单一 Quick Resource State；Python Runtime 仅在明确例外条件触发时使用。
- [x] Runtime/state/campaign.json 已同步为 Revision 0 的开局前基线；旧检定草稿、结果与事件已清除。
- [x] Session 01 State / Log 已同步为 NOT_STARTED / NOT_OPENED。
- [x] 旧场景文件已标记 RETIRED，防止误恢复。
- [x] NPC roster 与模组伙伴整合资料已同步重置后的初识关系边界。

## 开场门槛
- [x] 准备资料已写入 main 并读回核验。
- [ ] 本次对话尚未执行正式开场 Preflight 的动态恢复，也尚未初始化活动 Quick Resource State。
- [ ] 玩家尚未输入「开始」；不得进入场景、生成场景旁白或掷骰。

## 结论
备团资料已准备完成；本文件不声称正式开团 Preflight 已通过。下一次实际开场前仍须按 GM 工作流程执行本次对话的动态状态恢复、人物投影装配、规则速查与最终 Gate。
