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
GM 在调用 Runtime 前，根据本文件提供机械输入。静态角色数据包含：
- traits：六项属性；
- experiences：高城社交礼仪 +2、实战自保 +2；
- spellcast_trait：本能；
- class / subclass / level / tier；
- domains 与当前配置领域卡；
- primary_weapon：长杖（双手法杖）的攻击属性、伤害骰、固定加值、伤害类型与范围；
- armor：法师布衣（法师长袍）的 Armor Score、基础阈值、附魔特性与最终阈值；
- evasion、proficiency、携行物和职业/子职业能力。

GM 在调用 CLI 前根据正式人物卡解析：
- Action Roll：根据 GM 选定的 trait_name 自动读取对应属性值。
- Experience：只对玩家/GM 明确选择的经历读取卡面加值；不擅自自动选经历，也不接受外部传入的伪造加值。
- Spellcast：强制使用原初起源指定的本能。
- Attack：默认使用已绑定主武器，自动读取攻击属性；成功后准备伤害时自动读取熟练值、伤害骰、固定加值与伤害类型。
- Adversary Attack：目标为藏法时自动读取 Evasion。
- Incoming Damage：HP 与 Armor Slot 结算写入同一 Runtime State。

卡牌专属效果（例如释放混沌消耗多少指示物、伤害骰数量）仍需根据实际卡牌选择与玩家声明提供对应输入；不可把所有法术都错误套用主武器伤害。

## 运行资源的唯一权威
当前对话中最新 Runtime 返回的 `state` 是实时资源权威；`Runtime/state/campaign.json` 是跨会话存档检查点：
- Hope / Stress：runtime_state.characters.cangfa
- HP / Armor Slots：runtime_state.damage_targets.cangfa
- GM Fear：runtime_state.gm.fear

静态角色卡不存放当前资源余额。Session State 只保存必要的场景投影、领域卡指示物和未纳入 Runtime 的状态；不得另建 Hope、Stress、HP、Armor 的第二账本。

## 默认调用协议
- 每个新的 ChatGPT Python 环境加载 `chat_runtime_cli.py` 与 `roll_runtime.py` 各一次；环境存续期间复用，直接调用 `process_request()`。
- 每次请求传入当前完整 state 与 runtime_snapshot；每次成功返回后，用返回状态更新活动对话快照。
- 同一玩家行动的自动后续阶段在一次 Python 工具调用内连续执行；只有真实玩家选择或规则缺口才暂停。
- 新对话恢复时读取最近存档检查点、Session State 与交接记录；不调用 read_status、bind_campaign、close_campaign 或任何 Host / Bridge 生命周期接口。
- 普通检定不提交 GitHub。Session 结束、用户明确要求保存、对话交接/切换或重大状态变化时，才更新 Campaign 检查点。
- 正式调用不得设置 test_mode 或注入骰面。
- 若 Python 执行失败或返回结构不完整，暂停受影响机制，不猜测结果、不重掷。
- GitHub Actions、Vercel Bridge、远程队列和轮询均已废弃。

## 迁移与重置记录
2026-12-02：Runtime 状态从旧 Bridge 目录迁移至本 Campaign。正式人物卡静态数据保留；旧 Bridge 请求、远程轮询与生命周期接口已废弃。此后每个新 Python 环境直接加载两份 Runtime 文件并调用 process_request；当前对话状态与 Campaign 存档检查点分离维护。

## 当前边界
- Runtime 负责规则数值计算、骰面、资源与伤害状态提交。
- GM 负责是否需要检定、难度、风险说明、卡牌时机裁定、Spotlight / GM Turn 与叙事后果。
- 领域卡指示物、装备/物品清单、世界位置、NPC 状态及完整 GM 后果不全部属于 Roll Runtime；按各自明确的战役状态来源维护。
