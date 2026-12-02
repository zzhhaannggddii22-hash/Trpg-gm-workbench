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
- [x] 旧私有 GitHub Actions Bridge 的历史调用通道已验证；当前正常路径为本地 Python Host 编排
- [x] 藏法正式人物卡绑定已保留；迁移后 Runtime Revision 13
- [x] 绑定后 read_status 独立读回成功；资源唯一权威为本战役 `Runtime/state/campaign.json`
- [x] Runtime Host 从绑定人物卡解析 Trait、Experience、Spellcast Trait、主武器伤害、Evasion 与 HP/Armor 结算映射
- [x] Bridge 专项自动测试 4/4 通过；生产绑定没有进行测试投掷

## 开场与规则准备
- [x] 完成正式开场遭遇：涨水前的旧渡桥
- [x] 三只食腐小兽采用中文版 1.3 SRD 巨鼠位阶 1 杂兵数据作外观重塑；没有改写数值与特性
- [x] Minion（3）与 Group Attack 的触发时机、恐惧成本、共享攻击掷骰与伤害合并方式已写入 GM Prep
- [x] 单 PC 风险与非战斗解决路径已审查
- [x] Spotlight、GM Turn、Adversary Passive / Action / Reaction / Fear Feature 的运行边界已写入 GM Prep
- [x] 首位 L3 NPC 私有档案已补齐外貌、家庭、关系网、近期计划、个人矛盾与独立行动逻辑
- [x] 首位 PC 级 L3 NPC 正式静态人物卡已建立（艾妮娅·洛温，1级 / Tier 1）；当前未绑定 Runtime、尚未正式引入
- [x] 明确 L3 是 NPC 模拟优先级，不冒充 Daggerheart Tier；角色等级与 NPC 模拟等级分别记录
- [x] 运行时资源唯一权威与 Session State 投影边界已明确

## 当前状态
- [x] Session 01 State 已初始化并与 Runtime Revision 13 对照
- [x] GM Fear 初始为 0：新战役尚无 Fear 收入；之后按核心规则获取并跨场次保留
- [x] Session Log 保持空白；没有发生任何投掷、伤害、资源消耗或剧情事件
- [x] 已完成 Preflight；等待玩家明确输入「开始」
- [ ] 玩家尚未说「开始」；因此不得打开场景或推进剧情

## 结论
没有阻止正式开场的准备问题。正式人物卡绑定已保留；Runtime State 位于本战役目录，规则和遭遇数据已准备就绪。唯一剩余门槛是玩家明确开始；在此之前保持 NOT_STARTED / NOT_OPENED。
