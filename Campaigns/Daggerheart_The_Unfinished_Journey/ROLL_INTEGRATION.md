# Daggerheart 检定器｜角色卡绑定与运行说明

状态：LOCAL_PYTHON_RUNTIME / CAMPAIGN_BOUND / QUICK_RESUME_READY / READY_NOT_STARTED

## 唯一角色卡数据源
- 正式人物卡：本战役 PC_CANGFA.md
- Runtime character_id：cangfa
- 显示名：藏法
- Sheet ID：unfinished-journey-cangfa-v1
- Sheet Revision：PC_CANGFA:ce01683ba47b80a48293b3da8a6a9d25a0317816
- 绑定规则版本：zh-CN-1.3
- 扩展范围：CORE_ONLY
- 当前 Runtime Revision：13（已迁入本 Campaign 的 Runtime 目录，保留正式人物卡绑定并清空测试/错误检定历史）

不得以其他角色名或旧卡片替换本战役正式身份。长杖（双手法杖）、法师布衣（法师长袍）、家族戒指保持不变。

## 自动数据解析
正式绑定时将本文件的静态数据导入 Runtime 的 `binding.character_bindings.cangfa.static_sheet`。静态快照包含：
- traits：六项属性；
- experiences：高城社交礼仪 +2、实战自保 +2；
- spellcast_trait：本能；
- class / subclass / level / tier；
- domains 与当前配置领域卡；
- primary_weapon：长杖（双手法杖）的攻击属性、伤害骰、固定加值、伤害类型与范围；
- armor：法师布衣（法师长袍）的 Armor Score、基础阈值、附魔特性与最终阈值；
- evasion、proficiency、携行物和职业/子职业能力。

Host 在调用 CLI 前根据绑定人物卡解析：
- Action Roll：根据 GM 选定的 trait_name 自动读取对应属性值。
- Experience：只对玩家/GM 明确选择的经历读取卡面加值；不擅自自动选经历，也不接受外部传入的伪造加值。
- Spellcast：强制使用原初起源指定的本能。
- Attack：默认使用已绑定主武器，自动读取攻击属性；成功后准备伤害时自动读取熟练值、伤害骰、固定加值与伤害类型。
- Adversary Attack：目标为藏法时自动读取 Evasion。
- Incoming Damage：HP 与 Armor Slot 结算写入同一 Runtime State。

卡牌专属效果（例如释放混沌消耗多少指示物、伤害骰数量）仍需根据实际卡牌选择与玩家声明提供对应输入；不可把所有法术都错误套用主武器伤害。

## 运行资源的唯一权威
`Runtime/state/campaign.json` 是本战役实时资源唯一权威：
- Hope / Stress：runtime_state.characters.cangfa
- HP / Armor Slots：runtime_state.damage_targets.cangfa
- GM Fear：runtime_state.gm.fear

静态角色卡不存放当前资源余额。Session State 只保存必要的场景投影、领域卡指示物和未纳入 Runtime 的状态；不得另建 Hope、Stress、HP、Armor 的第二账本。

## 默认调用协议
- 所有正式 Action / Attack / Spellcast / Reaction、伤害骰、Adversary 攻击和伤害应用，默认由 ChatGPT Host 调用本地 Python 内核中的权威 Daggerheart Runtime 执行。
- Host 从当前 Campaign 的 Runtime State 读取最新状态，在 Python 内核执行一次，并将完整 campaign state 与 receipt 写入本仓库同一个 Git commit；具体遵循 `Systems/Daggerheart/Runtime/LOCAL_PYTHON_HOST_ORCHESTRATION_PROTOCOL.md`。
- 每次请求使用唯一 request_id 与当前 expected_revision；只有状态与回执提交并回读确认后，才展示结果和最新 character_status。
- 新对话恢复既有战役时，正常执行本战役 Preflight 与正式人物卡 / Runtime 绑定审计，再读取一次 Runtime 状态恢复实时资源；不执行自动化测试、回归测试或工程验收。绑定只执行一次，普通操作不得携带 state 或 binding。
- 正式调用不得设置 test_mode 或注入骰面。
- 若 Python 执行失败、revision 冲突、Git 提交失败或结果无法读回，停止本次机制推进，不猜测结果、不重掷。
- GitHub Actions 不作为正常路径，也不得静默回退。

## 迁移与重置记录
2026-12-02：Runtime 状态从 `personal-context-archive/TRPG/Daggerheart_Runtime_Bridge/` 迁移至本 Campaign。正式角色卡绑定保留；旧测试请求、检定快照、事件历史与幂等记录清空。藏法恢复本战役初始资源：Hope 2/6、Stress 0/7、HP 0/6 已标记、Armor Slots 0/2 已标记、GM Fear 0/12。Runtime Revision 递增至 13。Session 01 仍未开始。

## 当前边界
- Runtime 负责规则数值计算、骰面、资源与伤害状态提交。
- GM 负责是否需要检定、难度、风险说明、卡牌时机裁定、Spotlight / GM Turn 与叙事后果。
- 领域卡指示物、装备/物品清单、世界位置、NPC 状态及完整 GM 后果不全部属于 Roll Runtime；按各自明确的战役状态来源维护。
