# 开团前核验（Preflight）

> 系统：daggerheart  
> 默认规则集：Daggerheart Core Set  
> 默认扩展范围：CORE_ONLY  
> 当前系统状态：active（ACTIVE_WITH_LIMITS）；本文件是系统级 Preflight 入口。正式运行范围与未实现机制边界以系统 README 和当前 Campaign Binding 为准。

Preflight 用于在任何正式 Session 开始前确认规则、资料、角色状态与主持条件。完成 Preflight 不等于自动开始游戏；只有用户明确说“开始”后才进入正式场景。

## 1. Campaign Binding

- [ ] 存在独立的 SYSTEM_BINDING.md。
- [ ] system_id 为 daggerheart，规则版本明确为 Core Set 或明确指定的版本。
- [ ] Campaign 运行基准绑定为用户指定的中文版 1.3；当前以分散的中文版 HTML SRD 页面为主源，完整 Core Rulebook 未归档的缺口如实记录。SRD 2.0 只作辅助参考，不自动覆盖中文版页面文本。
- [ ] 官方勘误的适用版本与采用范围已记录；存在冲突的条目标记 DISPUTED。
- [ ] 扩展范围明确；默认 CORE_ONLY。若启用 Hope & Fear，逐项列明，不用“整套扩展”含混授权。
- [ ] 任何桌面适配与可选规则都有明确记录及用户批准。
- [ ] 这是新 Campaign / 新 Session / Candidate 测试，不继承其他系统角色卡或状态。

## 2. 规则资料与版本

- [ ] 读取 Systems/Daggerheart/README.md、VERSION_BINDING.md 与 CHINESE_HTML_SRD_SOURCE_INDEX.md。
- [ ] 读取当前版本对应的 CORE_RULES_RUNTIME.md、LOOKUP_TABLES.md 与 CORE_RULE_INDEX.md。
- [ ] 角色、卡牌、敌人、环境和装备数据优先从本地 Reference_Data/Core_Set/ 检索。
- [ ] 若本次使用的规则包含未核实条目，先检查 RULE_ISSUES.md。
- [ ] 检查官方 Core Errata 是否有新增版本；只在版本改变或具体条目未核实时回查。
- [ ] 不把 Mixed_Version/、Optional_Procedures/ 或 Hope_and_Fear/ 自动加载到基础游戏。

## 3. PC 与队伍

- [ ] 所有 PC 的职业、子职业、Ancestry、Community、六项 Traits 已确认。
- [ ] Evasion、HP、Stress、Hope、Proficiency、Level、Tier 已按 Core 规则计算。
- [ ] 两个 Experiences 的名称、适用范围与 +2 修正已确认；避免过于宽泛或直接给予超常能力。
- [ ] Active Weapons、Armor、Armor Score、Damage Thresholds、Inventory、Gold、Consumables 已核对。
- [ ] Domain Loadout 最多 5 张；Vault 与 Recall Cost 记录清楚。
- [ ] 每张领域卡的级别、职业领域归属、使用次数和刷新条件已核验。
- [ ] 单人队伍或特殊人数配置已明确标注；不自动补入 NPC 队友资源。

## 4. 正式角色卡绑定（Campaign Start Gate）

本节是每次新 Campaign 开始时的强制步骤，不是可选的后台整理。必须在第一幕、第一次检定、第一次资源变化之前完成。Session 延续同一 Campaign 时不重复绑定，但必须先读取权威状态。

- [ ] 从当前 Campaign `Runtime/state/campaign.json` 执行只读 `read_status` 投影，确认当前是否已有活动 Campaign、campaign_id 与 revision。
- [ ] 若已有活动 Campaign：确认用户是继续该 Campaign，还是明确结束它。若结束，必须先调用 `close_campaign`，提供 `confirm_close=true`、准确的 campaign_id 和最新 revision；等待完整归档成功并确认活动槽变为未绑定后，才可绑定新战役。禁止直接覆盖或手工清空活动状态。
- [ ] 确认正式角色卡的唯一 canonical 来源、sheet_id、sheet_revision；不能用聊天摘要、临时草稿或合成测试卡代替。
- [ ] 逐项核对角色卡：身份、Ancestry、Community、Class / Subclass、六项 Traits、Experiences、Evasion、HP、Stress、Hope、Proficiency、Level / Tier、武器、护甲、Thresholds、Domain Loadout、Vault、装备与携带物。
- [ ] 明确所有会影响 Runtime 的数值从角色卡和中文版 1.3 规则计算；不得沿用旧系统技能值或从旧聊天猜测。
- [ ] 将静态角色资料与实时资源分开。静态快照只保存身份、属性、经历、职业、卡牌、装备等定义；当前 Hope / Stress / HP / Armor Slots 不在静态快照中重复保存。
- [ ] 建立初始 Runtime State：每名 PC 的 Hope / Stress；PC HP / Armor Slots / Thresholds；GM Fear；所有初始敌人/可伤害目标的 HP / Thresholds。GM Fear 初始值按中文版 1.3 规则及 PC 数量核对。
- [ ] 构造 campaign binding manifest：稳定 campaign_id、campaign_name、ruleset=`daggerheart`、ruleset_version=`zh-CN-1.3`，以及每名 PC 唯一 sheet_id / sheet_revision / source_ref / static_sheet。
- [ ] 向玩家展示非剧透绑定摘要：战役名称、规则版本、角色卡版本、角色基础属性、初始 Hope / Stress / HP / Armor Slots。确认这是本次要使用的正式卡。
- [ ] 在用户明确开始战役后，单独调用 `bind_campaign`，一次性提交完整 binding 与初始 state；该操作只建立战役和资源权威源，不掷骰、不推进场景。
- [ ] 等待 Bridge 成功，确认 revision 递增、campaign_id 正确、每名 PC 的 `character_status` 与角色卡逐项一致；随后再调用 `read_status` 独立回读一次。
- [ ] 只有绑定提交与独立回读均一致，才允许进入第一幕。任何缺字段、数值不一致、绑定失败或 revision 冲突均停止开团，先修复再继续。

绑定完成后：私有 Bridge Runtime State 是 Hope / Stress / HP / Armor Slots / GM Fear 的唯一实时权威源。角色卡文件是静态定义来源；聊天中的人物状态栏只展示 Bridge 返回的最新 `character_status`。禁止把资源差分再写入第二份账本。

## 5. 场景与模组

- [ ] 模组/战役资料来源、版本、许可和使用范围明确。
- [ ] 场景入口、角色可知信息、NPC 动机、威胁与至少一个可行动目标已准备。
- [ ] 若有战斗，检查 Battle Points、敌人 Tier/Type、目标、场地、危险和退出路径。
- [ ] 环境 Feature、敌人 Action / Reaction / Passive / Fear Feature 的触发条件与资源成本清楚。
- [ ] Countdown 已区分：普通 Countdown (n) = Standard；Progress / Consequence Countdown = Dynamic；Long-term 按休息推进。Loop / Increasing / Decreasing / Linked 的通用语义仍按 DH-I-025 标记待核，不凭标签自行推断重置或上限变化。每条倒计时均记录起始值、专属推进条件、触发结果与取消 / 重掷状态。
- [ ] 为需要的信息设置多个可行调查/互动路径，不把唯一线索或单一成功检定作为硬锁。

## 6. 运行状态

- [ ] 当前 PC / NPC / Enemy 状态快照已建立，并与已绑定的 Bridge Runtime State 一致。
- [ ] Hope 与 Fear 资源初始值正确；Campaign 开始时 GM Fear = PC 数量（每名 PC 1 Fear）；Fear 上限 12。
- [ ] HP、Stress、Hope、Fear、Armor Slots、Conditions、敌人 Spotlight 次数、Countdown、休整计数、升级与死亡后果均可追踪。
- [ ] 已明确休息次数、上次 Short / Long Rest 与待刷新效果。
- [ ] 关键敌人的共享 Pool / Evolution / Token 状态有记录。
- [ ] 当前时间、地点和场景危险有足够记录，不模拟与结果无关的琐碎时间。

## 7. GM 准备

- [ ] 阅读 GM_SKILL.md、GM_SPOTLIGHT_ADVERSARY_RUNTIME.md、SPOTLIGHT_FEATURE_AUDIT.md、FEATURE_COUNTDOWN_AUDIT.md、FEATURE_CROSS_TRIGGER_AUDIT.md、ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md、ADVERSARY_STATE_LIFECYCLE_AUDIT.md、GM_COMBAT_RESOLUTION_RUNTIME.md 与 COUNTDOWN_AND_PROJECT_RUNTIME.md，确认场景叙事、Spotlight、敌人特性、战斗结算、休整、Countdown 和长期项目流程。
- [ ] 场景以局势和动机为主，不预写固定剧情。
- [ ] GM Moves 与 Fear 消耗有明确叙事目的。
- [ ] 玩家知道角色可观察到的事实与主要风险。
- [ ] 无需检定的行动不强制掷骰；有意义的掷骰先说明赌注。
- [ ] 玩家重要选择、角色行为与 NPC 信息权限得到尊重。

## 8. 信息隔离与版权

- [ ] GM-only 信息与玩家可见信息分离。
- [ ] 不把角色未知信息作为玩家已知。
- [ ] 不在公开输出中泄露隐藏 Stat Block、幕后动机或模组解答，除非角色已取得。
- [ ] 不把商业 Core Rulebook 未公开正文、地图、插画或 Campaign Frame 全文写入公开仓库。
- [ ] 公开 SRD 数据按 DPCGL 2.0 署名；私人资料仍遵守实际取得许可。

## 9. 开始门槛

Preflight 完成后，向用户简要报告：
- 采用规则版本与扩展范围；
- PC / 队伍状态是否就绪；
- 本次场景的主要风险与规则缺口；
- 尚未解决的 UNKNOWN / DISPUTED。

**等待用户明确说“开始”后，先执行第 4 节正式角色卡绑定与独立回读；全部通过后，才进入正式游戏场景。**

## 10. 敌人协同与 Reaction 链预检

正式进入包含多个敌人的战斗前，读取 `ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md`，并确认：

- [ ] 已读取本场所有敌人的 Stat Block；不只读取主要敌人。
- [ ] 已识别会聚焦盟友、召唤后立即聚焦、或在盟友获得 Spotlight 时触发的 Feature。
- [ ] 已识别会响应“另一名敌人造成伤害”的 Reaction，以及会修改原伤害掷骰的效果。
- [ ] 已识别群体攻击、同一目标伤害合并、代替承伤和伤害抵消等特殊处理。
- [ ] 多目标 Spotlight 的 Feature 成本只按卡面结算；每名实际被聚焦敌人的 Spotlight 次数与触发器分别记录。
- [ ] 多个符合条件的 Reaction 均会被检查；同一 Reaction 对同一事件不会重复结算。
- [ ] 规则未定义的多重 Reaction 顺序、混合伤害类型或多目标 Reaction 触发频率已标记待核，不在战斗中临时假定。
- [ ] 叙事呈现不会替代规则检查，也不会把内部事件队列逐条暴露给玩家。
## 11. 敌人状态生命周期预检

本场战斗若包含复归、重组、召回、Evolution 或 Phase Change，读取 `ADVERSARY_STATE_LIFECYCLE_AUDIT.md`，并确认：

- [ ] 已区分 Defeated 与死亡；敌人最后 HP 标记后按卡面检查击败触发器。
- [ ] 已区分 Damage、HPMarked、LastHP 与 Defeated，不将它们当成同一事件。
- [ ] 已识别每个敌人的 Evolution，并追踪本场景是否已触发；同一敌人的 Evolution 不会在同场景触发第二次。
- [ ] 已将 Evolution 与标为 Reaction 的 Phase Change 分开处理。
- [ ] 已逐项核对复归 / 召回时恢复哪些 HP、Stress、Conditions、Tokens 与位置；不把“清除 HP”扩大为全状态重置。
- [ ] 已确认是否明确授予立即 Spotlight；没有明文时不自动聚焦。
- [ ] 已为同一 Stat Block 的不同敌人建立独立实例状态；替换后的旧实体不会继续行动。
- [ ] 反射伤害的 Direct Damage 标记与伤害类型仅在卡面明确时使用，缺少说明的边界已登记待核。

## 12. Minion / Horde 特殊伤害预检

若本场包含 Minion、Horde 或 Group Attack：

- [ ] 读取每个 Minion 的 Minion (X) 数值；确认其受到任何伤害即被击败。
- [ ] 额外击败目标必须处于该次攻击范围内，且该攻击本可命中；按 PC 实际造成的伤害与 X 计算。
- [ ] 区分 Horde 类型的 X/HP 群体规模与 Horde (X) 特性的一半 HP 攻击变化。
- [ ] Group Attack 使用一次共享攻击掷骰；同一目标受到的同时伤害按规则合并。
- [ ] 若使用 Roll Adapter，明确 Minion (X) 的额外目标由 GM / 场景状态层处理，不能误以为已自动应用。
