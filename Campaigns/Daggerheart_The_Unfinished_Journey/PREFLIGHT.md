# Preflight｜未竟之旅

状态：PASSED / READY_NOT_STARTED。正式开场仍须等待玩家明确输入「开始」。

## 战役绑定
- [x] 正式长期 Campaign：未竟之旅
- [x] 规则：Daggerheart Core Set / 中文版 1.3
- [x] Hope & Fear 扩展关闭，Core 基础 Hope / Fear 正常启用
- [x] 世界起点：埃尔维恩（暂名）／灰帆镇（暂名）
- [x] Session 01 采用快速入场短遭遇；属于正式战役 CANON
- [x] 短遭遇后尽快引入首位 PC 级 L3 NPC

## 人物卡与 Runtime
- [x] 藏法职业、子职业、种族、社群、六项属性、经历、施法属性、等级与领域卡已核对
- [x] 主武器长杖（双手法杖）保留原选择；攻击属性、范围、伤害骰与固定加值已录入
- [x] 护甲法师布衣（法师长袍）保留原选择；Armor Score、附魔阈值加值与最终阈值已核对
- [x] 家族戒指、小型治疗药剂及携行物保留
- [x] HP、Evasion、Armor Slots、伤害阈值、Stress 上限 7（人类「精力充沛」加成已计入）、Hope 初始值、Proficiency 已核对
- [x] 普通检定与攻击默认走快速路径；Python Runtime 仅在明确的 Runtime 例外条件成立时装载并调用。Host / Bridge / Actions 已废弃
- [x] 藏法正式人物卡绑定已保留；历史迁移记录曾标记 Runtime Revision 13，不作为当前活动资源或 Runtime 实例版本依据
- [x] 人物卡静态数据已核对；活动对话中的 Quick Resource State 是普通快速路径的动态资源权威，`Runtime/state/campaign.json` 是跨会话存档检查点；Python Runtime state 仅在例外事务期间使用并回写同一活动记录
- [x] GM 根据正式人物卡提供 Trait、Experience、Spellcast Trait、主武器伤害、Evasion 与 HP/Armor 结算所需输入
- [x] 已废弃 Bridge 专项接口；正常 Preflight 与游戏中不运行测试或 healthcheck

## 开场与规则准备
- [x] 完成正式开场遭遇：涨水前的旧渡桥
- [x] 三只食腐小兽采用中文版 1.3 SRD 巨鼠位阶 1 杂兵数据作外观重塑；没有改写数值与特性
- [x] Minion（3）与 Group Attack 的触发时机、恐惧成本、共享攻击掷骰与伤害合并方式已写入 GM Prep
- [x] 单 PC 风险与非战斗解决路径已审查
- [x] Spotlight、GM Turn、Adversary Passive / Action / Reaction / Fear Feature 的运行边界已写入 GM Prep
- [x] 首位 L3 NPC 私有档案已补齐外貌、家庭、关系网、近期计划、个人矛盾与独立行动逻辑
- [x] 艾妮娅的完整 GM-only 档案与正式 PC 级人物卡已纳入本场 Preflight 资料；人格/表达/行动模型与机械能力数据分层使用
- [x] 已将艾妮娅的稳定人格、表达声音、注意力落点、目标顾虑、知识边界与当前场景状态装配为活动人物上下文；不以场景 Prep 的功能性摘要替代人物档案
- [x] 首位 PC 级 L3 NPC 正式静态人物卡已建立（艾妮娅·洛温，1级 / Tier 1）；当前未绑定 Runtime、尚未正式引入
- [x] 明确 L3 是 NPC 模拟优先级，不冒充 Daggerheart Tier；角色等级与 NPC 模拟等级分别记录
- [x] 运行时资源唯一权威与 Session State 投影边界已明确

## 当前状态
- [x] Session 01 State 已初始化；当前活动状态以本对话 Quick Resource State 为准，Runtime 例外返回的成功变化并回同一活动记录
- [x] GM Fear 初始值按中文版 1.3 与 PC 数量核对；之后按核心规则获取并跨场次保留
- [x] Session Log 保持空白；没有发生任何投掷、伤害、资源消耗或剧情事件
- [x] 已完成 Preflight；等待玩家明确输入「开始」
- [ ] 玩家尚未说「开始」；因此不得打开场景或推进剧情

## 结论
没有阻止正式开场的准备问题。正式人物卡来源与初始 Runtime state 已核对；本地 Python Runtime 文件可直接执行，Campaign 目录保存跨会话检查点。唯一剩余门槛是玩家明确开始；在此之前保持 NOT_STARTED / NOT_OPENED。
