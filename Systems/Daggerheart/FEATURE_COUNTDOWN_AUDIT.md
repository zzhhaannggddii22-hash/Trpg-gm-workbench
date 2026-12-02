# Daggerheart｜Feature Countdown 卡面审计

> 规则基准：用户指定的中文版 1.3；本审计仅将当前中文 HTML SRD 页面中可直接定位的卡面列为已核验。
> 范围：Core Set 的敌人 / 环境 Feature Countdown。不是所有卡牌的穷尽审计。
> 核对日期：2026-12-02。
> 来源索引：./CHINESE_HTML_SRD_SOURCE_INDEX.md
> 运行规则：./COUNTDOWN_AND_PROJECT_RUNTIME.md
> 交叉触发：./FEATURE_CROSS_TRIGGER_AUDIT.md

## 1. 本轮结论

1. **Feature Countdown 的触发器由卡面定义。** 不能统一按每次 PC Action Roll 推进；有的按 Fear 结果、成功行动、敌人受伤、敌人获得 Spotlight、敌人特定 Reaction 或事件推进。
2. **启动、推进、触发、取消、重掷、循环是不同字段。** 建立倒计时时至少分别记录，不能只存当前数字。
3. **Countdown 到 0 的结果可能是状态变化、Evolution、召唤、环境切换、伤害，也可能是资源恢复。** 触发后立即按卡面结算，不能只报告“倒计时结束”。
4. **触发器可能与 Spotlight 相互作用。** 例如 Colossus Crafter 在 Warlord 获得 Spotlight 时推进，触发后召唤的战争机器立即获得 Spotlight；Temporal Enforcer 的 Time Looper 也以其获得 Spotlight 为推进触发。
5. **带 Loop 标签的卡面可能另有独立重掷触发器。** Temporal Enforcer 的 Loop 2d6 在严重伤害时重掷；这项卡面明确的重掷规则不能与 Loop 的通用触发后重置语义混为一谈。
6. 中文 HTML SRD 的敌人 / 环境数据页面中英文卡面并列。下列条目以同一页面的中文卡面为规则依据，英文名称仅作检索键。

## 2. 已核验：环境 Feature

| 环境 / Feature | 启动 | 推进 / 变化 | 触发效果、取消或特殊处理 |
|---|---|---|---|
| 废弃矿井 / Impending Collapse | PC 第一次掷出 Fear 结果时启动 Countdown (2) | 每次 PC 掷出 Fear 结果 -1 | 触发时所有 PC 进行敏捷 Reaction Roll；失败承受物理伤害并被瓦砾暂时束缚 |
| 悬崖峭壁 / The Climb | 开始攀爬时启动 Progress Countdown (12) | 攀爬 Action Roll：Critical Success -3；Hope Success -2；Fear Success -1；Hope Failure 0；Fear Failure +1 | 触发时队伍登顶；使用 Pitons 的 PC 失败时可标记 Stress 代替 +1；Fall 若下一次 Action 前无人救援，倒计时 +2，伤害依当前计数区间决定 |
| 劫案 / Infiltration | 建立 Progress Countdown (12) 与 Consequence Countdown (10) 两条 Dynamic Countdown | 每次为完成劫案进行 Action Roll，按 Dynamic Countdown Advancement 表同时推进两条 | Progress 先触发：聚焦环境并执行 Exfiltration；Consequence 先触发：获得 1d4 Fear、聚焦环境并执行 Sound the Alarm |
| 炼金术士的废弃工坊 / It’s Alive! | 启动 Consequence Countdown (6)，雷暴聚集并瞄准避雷针 | 按 Dynamic Consequence Countdown 规则推进；每次减少时叙述风暴增强 | 触发时闪电击中避雷针，机械复活后爆炸；随后召唤 Failed Experiment，并按其邻近 PC 数量获得 Fear |
| 大法师之塔 / Mystical Defenses | 启动标准 Countdown (12)；PC 必须完成倒计时才能登顶 | 每次 PC Action Roll -1 | PC 掷骰失败或掷出 Fear 结果时，独立触发奥术陷阱，造成 3d10 魔法伤害；Fear Failure 额外增加等于 PC 等级的伤害 |
| 超级风暴 / Stormfront | 风暴抵达时启动标准 Countdown (8) | 每当 PC 掷出 Hope 结果时 -1 | 触发时风暴消散或转移；若 Stormheart 召唤的风暴核心敌人仍存活，倒计时暂停；该敌人被击败后风暴结束 |
| 沉没城塞 / Underwater Environment | 每名需要呼吸空气的生物启动独立 Air Supply Countdown，起始值为 3 + 其 Tier | 每次执行 Action -1；PC Action Roll 失败或掷出 Fear 时，GM 可用 GM Move 额外推进；Fear Failure 时可额外推进两次 | 归零后，PC 在水下每次执行 Action 都必须标记 Stress，直到重新浮出水面；成功 Knowledge 或 Instinct Roll 找到气穴可将倒计时重置为起始值 |
| 火山喷发 / Vent Toxic Gas | PC 进入毒云时启动个人 Air Supply Countdown，起始值为 3 + 其 Tier | 每次执行 Action -1；PC Action Roll 失败或掷出 Fear 时，GM 可用 GM Move 额外推进；Fear Failure 时可额外推进两次 | 归零后，PC 只要仍在毒云内执行 Action 就必须标记 Stress，直到逃离毒云 |
| 山隘 / Icy Winds | PC 进入山隘时启动 Loop Countdown (4) | 卡面未列专属推进触发器；按普通 Countdown 默认推进规则处理 | 触发时所有在山隘穿行的角色进行力量 Reaction Roll；失败标记 Stress；适合极寒天气的服装提供 Advantage；Loop 的通用触发后重置规则待核 |
| 鬼城 / Apocalypse Then | GM 花费 1 Fear 启动 Progress Countdown (5)，灾难幻景同时重演 | 按 Progress Countdown 的 Dynamic Advancement 表推进 | 触发时队伍完成倒计时并逃离灾难；需通过不断出现的威胁与历史线索推动进展 |
| 星界 / Matter Is Illusion | 队伍横越星界时启动 Countdown (10) | 每次使用 Knowledge、Instinct 或 Presence 进行的相关 Action Roll 按标准 Countdown 规则推进 | Fear Failure 时，一名 PC 受到 3d8 直接魔法伤害；触发时完成横越 |
| 审判 / Trial by Jury | 法庭宣布开庭、控方陈述案情后启动 Countdown (9) | 每当 PC 进行 Action Roll 时 -1 | 触发时 PC 与 GM 分别掷裁决骰；队伍总结果不低于 GM 即判无罪 |
| 休憩之地 / R&R | PC 在该环境中休息时生效；无需建立额外 Countdown | 不推进 Long-term Countdown | PC 获得额外一次 Downtime Move；GM 不获得休息 Fear，Long-term Countdown 也不推进 |
| 混沌界域 / Impossible Architecture | 穿越界域时使用 Progress Countdown (8) | 按 Progress Countdown 的 Dynamic Advancement 表推进 | 每次检定失败，PC 除正常后果外额外标记 Stress |
| 篡夺神位 / Final Preparations | 环境首次获得 Spotlight 时，指定篡位者并启动 Long-term Countdown (8) | 按 Long-term Countdown 通用规则推进；Long-term Countdown 可在休息推进 | 触发时聚焦环境并进入 Beginning of the End；环境仍在场时 GM Fear 上限临时提高到 15 |
| 篡夺神位 / Beginning of the End | Final Preparations 触发时启动标准 Divine Siege Countdown (10)，并聚焦篡位者 | 启动时立即 -1；每次 PC Action Roll 按标准规则 -1；篡位者受到重度或更严重伤害时 +1 | 触发时篡位者摧毁界域屏障并弑神；GM 获得等同于篡位者未标记 HP 的 Fear，并可免费额外执行一次 Godslayer GM Action |
| 炼金术士的废弃工坊 / It’s Alive! | 启动 Consequence Countdown (6)，雷暴聚集并瞄准避雷针 | 每次 PC Action Roll 使倒计时减少时，叙述风暴增强 | 触发时闪电击中避雷针，机械复活后爆炸；随后召唤 Failed Experiment，并按其邻近 PC 数量获得 Fear |
| 邪教仪式 / The Summoning | PC 进入场景或邪教徒开始召唤仪式时启动 Countdown (6)，并指定仪式主祭 | PC 掷出 Fear 结果时 -1 | 触发时在主祭邻近范围召唤小型恶魔；主祭提前被击败则倒计时结束、仪式失败且不产生效果 |
| 地城 / Twists and Turns | 队伍进入地城时启动 Countdown (6) | PC 成功通过穿越通道的 Action Roll 时 -1 | 触发时队伍抵达地城最深、最暗、防守最严密处 |
| 持弓警卫队长 / On My Signal | Head Guard 第一次获得 Spotlight 时启动 Countdown (5) | PC 进行 Attack Roll 时 -1 | 触发时远距离内所有 Archer Guards 对其范围内最近目标进行有优势的普通攻击；若多次攻击命中同一目标，合并伤害 |
| 护卫任务 / Bodyguards | 场景开始时启动 Task Countdown，数值等于场景中的 PC 数量 | PC 每击败一波敌人 -1 | 触发时被保护的 NPC 完成任务 |
| 护卫任务 / I Must Not Fail! | 第一波敌人出现时启动 Resolve Countdown，数值等于场景中的 PC 数量 | 敌人每次攻击被保护目标时，攻击自动成功并 -1 | 触发时被保护目标逃走、死亡或失去行动能力 |
| 船行 / Open Water | 开始航行时启用 Countdown (8) | PC 成功进行帮助船只航行的 Action Roll 时 -1 | 触发时完成航程；Rations Run Low 会在首次 Fear Failure 后增加推进前置 Reaction Roll 与 Stress 代价 |
| 船行 / Pirates! | GM 花费 1 Fear 启动 Consequence Countdown (4) | 若未到达目的地前触发，海盗追上并登船 | 触发时 GM 获得 1 Fear，并在队伍近距离范围召唤海盗船长与三群海盗劫掠者 |
| 女巫小屋 / Creepy Doll Collection | 队伍第一次进入某只玩偶视线时启动 Countdown (5) | PC 掷骰失败或掷出 Fear 结果时 -1 | 触发时玩偶活化，召唤数量为 PC 两倍的活化玩偶 |
| 沙漠 / Endless Sands | 开始穿越沙漠时启动 Progress Countdown (8) | PC 成功通过 Action Roll 辨明方向时 -1 | 触发时完成穿越 |
| 城堡围攻 / Siege Weapons | 围攻开始时启动 Consequence Countdown (6)；长期围攻改为 Long-term Countdown | 按该倒计时类型与通用规则推进；卡面没有另列专属事件触发器 | 触发时工事被攻破，GM 获得 2 Fear，切换到 Pitched Battle 环境并聚焦该环境 |
| 林木燃心 / Choking Ash | PC 进入区域时启动 Loop Countdown (6) | 卡面未列专属推进触发器；按普通 Countdown 默认推进规则处理 | 每次触发时所有 PC 进行力量或本能 Reaction Roll；失败承受直接物理伤害，成功承受半伤害；Loop 的通用触发后重置规则待中文版通用来源核验 |
| 水晶荒原 / Razor-Sharp Terrain | PC 在荒原中穿行掷骰失败且敏捷 Reaction 失败后，为该 PC 启动 Crystal Countdown (1) | 该 PC 每次休息开始时倒计时增加 1（不是减少） | 结晶化状态持续期间，Evasion 受到等于倒计时当前值的减值；成功 Knowledge Roll 清除状态后倒计时结束 |
| 巨龙巢穴 / The Dragon Wakes | PC 进入巢穴时启动 Consequence Countdown (8) | 卡面未列专属推进触发器 | 触发时巨龙苏醒；每名 PC 进行风度 Reaction Roll，失败标记 Stress，且每因此标记 1 Stress，GM 获得 1 Fear |
| 巨龙巢穴 / Treasure Hoard | 队伍开始寻宝时使用 Progress Countdown (12) | 按寻宝进展推进 | 触发时获得宝藏；队伍可以下调 Dragon Wakes 的 Consequence Countdown |
| 汇聚城 / Don’t Make Waves | 队伍抵达汇聚城时启动 Countdown (6) | PC 做出扰乱城市脆弱政治平衡的行为时 -1 | 触发时相关 PC 被通缉；被通缉 PC 掷出 Fear 结果时，GM 可以召唤 1d4 名时空执法者并立即聚焦 |
| 帝国 / Imperial Decree | 已存在与帝国议程相关的 Long-term Countdown | GM 花费 1 Fear，将其 -1d4 | 若因此触发，相关诏书在朝堂宣布，计划正式启动 |

### 环境条目注意事项（补充）

- The Climb 是结果驱动的 Progress Countdown：Fear Failure 会把进度倒计时向上推；Pitons 的替代代价是 Stress；Fall 还会直接 +2。不能用单纯的 `current -= 1` 处理。
- Infiltration 的两条 Dynamic Countdown 必须由同一次 PC Action Roll 同步推进；不能分开掷骰，也不能把一次结果只应用到其中一条。
- Underwater Environment 与 Vent Toxic Gas 都是**每名 PC 独立**的空气倒计时。每次 Action 的基础推进与 GM 因失败 / Fear 追加的推进要分开记；Fear Failure 的额外推进按卡面允许两次处理。Air Pockets 重置的是起始值，不是清除倒计时。
- Open Water 的恶劣天气 / 怪物反应会检查倒计时推进后的奇偶值；推进后必须先结算这些依赖当前数值的 Reaction，再继续其他场景处理。
- R&R 是环境对休息通则的明确覆盖：额外一次 Downtime Move、GM 不获得 Fear、Long-term Countdown 不推进。
- Stormheart 对 Stormfront 的影响是暂停推进，敌人被击败后直接结束环境；不要把暂停误记为倒计时清零或重置。
- Mystical Defenses 的卡面同时规定“失败或 Fear 结果触发陷阱”和“必须完成 Countdown 才能登顶”；其 Countdown (12) 按中文版通用定义属于标准倒计时，每次 PC Action Roll 推进。陷阱触发与 Countdown 推进是两个不同规则点，同一次掷骰可以同时满足二者。
- Beginning of the End 的 Divine Siege Countdown 是标准 Countdown (10)：启动时先下调 1；之后每次 PC Action Roll 按标准规则推进；篡位者受到重度或更严重伤害时则上调 1。每次调整都应记录事件来源，不能把伤害导致的 +1 漏掉。

### 环境条目注意事项

- 卡面未明确列出推进触发器时，必须回到该卡使用的通用 Countdown 类型定义判断；不得自行编造专属推进条件。尤其 Choking Ash、The Dragon Wakes、Siege Weapons 与 Pirates!，本表只记录卡面明确写出的启动和效果。
- Razor-Sharp Terrain 的 Crystal Countdown 是**增加**而非减少；不要用普通 Countdown 的 current -= 1 处理。
- Treasure Hoard 的完成效果允许下调另一个 Countdown，是跨倒计时影响；推进一个倒计时后必须检查是否触发另一个倒计时。
- Bodyguards 与 I Must Not Fail! 是并行的两个独立倒计时，数值相同但触发器、归零后果不同；不得合并成一个“护送进度”。

## 3. 已核验：敌人 Feature

| 敌人 / Feature | 启动 | 推进 / 变化 | 触发效果、取消或特殊处理 |
|---|---|---|---|
| 山地巨魔 / Stolen Armor | 战斗开始时启动 Countdown，数值等于 PC 数量 | 巨魔每次受到伤害后，先将该次伤害等级降低一级，再 -1 | 触发时巨魔 Evolution 为 Enraged Mountain Troll；移除 Stolen Armor 与 Flail Swipe，难度 +1，获得 Double Swipe 并替换普通攻击 |
| 火焰泰坦 / Masterwork Armor | 泰坦首次出现时启动 Countdown (3) | 泰坦受到重度或严重伤害时 -1 | 触发前每次受到的伤害减少 1d12；触发后难度与攻击掷骰 +1 |
| 龙母米特拉 / Diamond Hide | 米特拉首次出现时启动 Countdown (7) | 由 Seven-Headed Reaction 推进：受到伤害时掷 d8；结果为 8 或对应元素吐息选项已被移除时推进 | 倒计时当前值同时提供等值 Difficulty 加值；触发时米特拉 Vulnerable，且攻击掷骰 +2 |
| 无败冠军 / Circle of Defilement | 无败冠军第一次获得 Spotlight 时启动 Countdown (1d8) | 卡面未列专属推进触发器 | 触发时在冠军远距离范围内启动法阵；区域内目标 Vulnerable，直到离开法阵；对冠军造成严重伤害可移除法阵 |
| 火焰泰坦督军 / Colossus Crafter | 督军进入场景时启动 Countdown (6) | 督军每次获得 Spotlight 时 -1 | 触发时召唤巨型战争机器；其出现在战场边缘并立即获得 Spotlight |
| 至高造物主阿多尼克斯（欧米伽形态）/ Forsaken | GM 花费 1 Fear，选择一名 PC，启动其 Forsaken Countdown (1d8) | 阿多尼克斯每次获得 Spotlight 时 -1 | 触发时该 PC 必须标记全部 HP；若阿多尼克斯受到严重伤害，倒计时结束；同一时间最多一个 Forsaken Countdown |
| 时序执法者 / Time Looper | 时序执法者首次出现时启动 Loop Countdown (2d6) | 每次时序执法者获得 Spotlight 时 -1；受到严重伤害时重掷倒计时 | 触发时清除其全部 HP、Stress 与状态；Loop 标签的通用触发后重置规则待中文版通用来源核验 |
| 余烬暴君 / Apocalyptic Thrashing | GM 花费 1 Fear 启动 Countdown (1d12) | PC 每次掷出 Fear 结果时 -1 | 触发时远距离内所有目标进行力量 Reaction Roll；失败受到伤害并被瓦砾束缚，成功受到半伤害；倒计时激活期间暴君被击败，则立即触发，作为临终破坏 |
| 墓中女皇 / Accursed Caress | 女皇普通攻击成功时，GM 可花费 1 Fear 为该 PC 启动 Doom Countdown (1d6+1) | PC 掷出 Fear 结果时 -1 | 触发时该 PC 标记全部 HP 并执行 Death Move；女皇被击败或 PC 休整时，清除所有 Doom Countdowns |
| 戈尔贡 / Petrifying Gaze | 戈尔贡受到近距离攻击伤害时，GM 可花费 1 Fear；攻击者本能 Reaction 失败后标记 1 HP 并启动 Petrification Countdown (4) | 戈尔贡每次受到攻击时 -1 | 触发时目标执行 Death Move；戈尔贡被击败时，所有石化倒计时中止 |
| 幼年闪光蜓 / Hallucinatory Breath | 幼年闪光蜓第一次受到伤害时启动 Loop Countdown (1d6) | 卡面未列专属推进触发器，按 Countdown 通用规则 | 触发时对正前方远距离范围目标释放幻觉气体；失败目标标记 Stress 并失去 Hope |
| 守密人 / Summoning Ritual | 守密人第一次获得 Spotlight 时启动 Countdown (6) | 守密人每标记 1 HP，推进相同数量 | 触发时在近距离范围召唤小型恶魔 |
| 愤怒恶魔 / Blood and Souls | 恶魔视野内出现首次攻击时启动 Loop Countdown (6) | PC 使用暴力 Action 时 -1 | 触发时在近距离范围召唤 1d4 只小型恶魔 |
| 无头骑士 Dullahan / Death Glare | GM 花费 1 Fear 指定远距离范围内 PC；其 Presence Reaction 失败并标记 1 HP 后，启动 Doom Countdown (4) | 无头骑士每次获得 Spotlight 时 -1 | 触发时目标执行 Death Move；无头骑士被击败或 PC 休整时，所有 Doom Countdowns 结束 |
| 君主 / Casus Belli | 君主首次显露战争野心后，GM 花费 1 Fear 启动 Long-term Countdown (8) | 按 Long-term Countdown 通用规则，在休息时推进 | 触发时君主获得足以动员全国参战的正当理由与支持力量；GM 获得 1d4 Fear |
| 至高死灵师 / Your Life Is Mine | 至高死灵师标记 6 或更多 HP 后启动 Loop Countdown (2d6) | 卡面未列专属推进触发器，按 Countdown 通用规则 | 触发时对近距离范围内一个生物造成 2d10+6 直接魔法伤害；随后按目标因此标记的 HP 数量清除自身 Stress 或恢复 HP |
| 堕天术士 / Shackles of Guilt | 堕天术士第一次获得 Spotlight 时启动 Loop Countdown (2d6) | 卡面未列专属推进触发器，按 Countdown 通用规则 | 触发时远距离范围内目标 Vulnerable 并标记 1 Stress；目标可通过风度或力量掷骰挣脱，失败失去 Hope |
| 破域者 / All-Consuming Rage | 破域者第一次获得 Spotlight 时启动 Decreasing Countdown (8) | 卡面未完整说明 Decreasing 的通用重置 / 上限变化规则；按卡面记载并标记 VERSION_UNRESOLVED | 触发时远距离范围目标进行风度 Reaction Roll，失败受到直接魔法伤害；每标记 1 HP 召唤 1 名 Fallen Shock Troop；卡面明确写明倒计时上限降至 0 时触发额外灾难性效果：破域者与范围内目标标记所有剩余 HP 并执行 Death Move |
| 巨型战争机器 / Supercharged | 机器第一次获得 Spotlight 时启动 Loop Countdown (2d6) | 机器每次获得 Spotlight 时 -1 | 触发时在卡面放置 1 个 Token；每个 Token 提升 Difficulty、攻击掷骰与普通攻击伤害；机器受到严重伤害时移除 1 Token |
| 圣化歌者 / Celestial Coda | 歌者首次出现时启动 Loop Countdown (3) | 每当任一 PC 获得 1 Hope 时 -1 | 触发时在卡面放置 1 Token；每个 Token 提高歌者伤害掷骰。其 Aural Assault 可移除所有 Token，并对近距离范围内每名敌人每 Token 造成 1d12 直接魔法伤害 |

### 补充条目与来源边界

- 墓中女皇、戈尔贡、幼年闪光蜓、守密人、愤怒恶魔、无头骑士、君主、至高死灵师、堕天术士、破域者、巨型战争机器与圣化歌者均可在中文敌人数据页面定位。
- 卡面没有另列推进触发器时，表中明确标记“按 Countdown 通用规则”；不能将其误记为没有推进条件。
- 破域者的 Decreasing Countdown 卡面同时写有常规触发效果与“倒计时上限值降至 0”的终局效果；应分别记录当前计数与卡面所述上限值。上限如何递减、何时重置的通用语义尚未核验，不自行补全。
- 巨型战争机器与圣化歌者的 Loop Countdown 触发后会积累 Token；严重伤害或主动消耗 Token 是独立于倒计时推进的后续状态变化。Loop 的通用触发后重置语义尚未由公开中文版核心规则页确认，见 DH-I-025。
- 恶堕巨像的“横扫恐惧”虽出现在中文数据页，但页面明确标注“站点补充：非 SRD 2.0 条目”且 English source unavailable；不将其并入 Core Set / 中文版 1.3 已核验基线。它只能作为独立的站点补充候选记录，待确认来源与版本。

### 敌人条目注意事项

- 山地巨魔的伤害等级降低与 Countdown 推进是同一受伤事件中的先后处理；先结算伤害等级变化，再推进倒计时。
- 火焰泰坦的伤害减免是“触发前”持续效果，触发后改为攻击与 Difficulty 加值；不要把两阶段效果同时保留。
- 米特拉的倒计时不是每次受伤都推进，而是由 Seven-Headed 的随机结果 / 对应选项移除条件控制。
- Colossus Crafter 的推进触发器是 Warlord 获得 Spotlight；不要错误地按 PC Action Roll 推进。触发后的战争机器 Spotlight 是特性效果。
- Forsaken 的结束条件是 Adonix 受到 Severe damage；不是 PC 受到伤害、Adonix 被聚焦或 Countdown 归零。
- Time Looper 的“重掷倒计时”发生在时序执法者受到 Severe damage 时，这是卡面明确的独立重掷触发器；不要与 Loop 触发后的通用重置语义混为一事。
- Apocalyptic Thrashing 的提前触发条件是暴君在倒计时仍激活时被击败；该条件优先于等待倒计时自然归零。

## 4. 校准后的运行状态字段

每个 Feature Countdown 至少记录：

- owner：敌人、环境、NPC、PC 或项目。
- feature_id：来源卡面与 Feature 名。
- type：Standard / Dynamic / Progress / Consequence / Long-term / Feature-defined；Loop / Increasing / Decreasing / Linked 作为卡面标签另行保留，通用语义未核验时标记 VERSION_UNRESOLVED。随机起始值记录在 start_value，不另立类型。
- start_value 与 current_value：当前值；若为骰值起始，记录实际掷出的结果。
- activation_trigger：何时建立。
- advance_trigger：何种事件推进，以及每次推进量。
- on_zero：触发效果与结算顺序。
- cancel_trigger：提前结束条件。
- reroll_trigger：重掷条件。
- reset_rule：循环或重置方式。
- cross_countdown_effects：触发或推进时是否影响其他倒计时。
- last_advanced_by：最近一次推进对应的事件，防止同一事件重复扣减。

**实现原则：** 不要用一个全局的“每次 Action Roll 倒计时 -1”处理所有 Feature。应当先匹配具体 Feature 的 advance_trigger；仅当卡面没有自定义推进条件时，才回退到该 Countdown 类型的通用规则。

## 5. 本轮未覆盖范围

- 当前是对中文 HTML SRD 页面中可定位样本的卡面校准，不是全体环境与敌人 Feature 的完整穷尽审计。Loop / Increasing / Decreasing 等高级 Countdown 标签的通用定义另见 DH-I-025，尚未按中文版 1.3 完整规则书关闭。
- 仍需继续按页面逐条搜索其他 Countdown / 倒计时条目，尤其是卡面未显式写出推进条件、使用随机起始值、跨多个 Countdown 互相影响或涉及多阶段 Evolution 的情况。
- 任何只在 SRD 2.0 英文 JSON 中出现、中文 HTML SRD 无法定位的条目，均不得在此标为中文版 1.3 已核验；应另列 VERSION_UNRESOLVED 候选清单。
- 网站公开 SRD 未覆盖的 Core Rulebook 内容仍保留缺口。

## 6. 来源定位

- 中文环境数据：https://www.daggerheart.cn/SRD/adversaries-and-environments/environment-data/
  - Alchemist’s Abandoned Workshop / It’s Alive!
  - Mountain Pass / Icy Winds
  - Ghost City / Apocalypse Then
  - Astral Plane / Matter Is Illusion
  - Trial by Jury / Jury Countdown
  - R&R / Long-term Countdown suppression
  - Cliffside Ascent / The Climb
  - Heist / Infiltration
  - Abandoned Mine / Impending Collapse
  - Hold the Line / Bodyguards、I Must Not Fail!
  - Cult Ritual / The Summoning
  - Dungeon / Twists and Turns
  - Head Guard / On My Signal（敌人数据页）
  - Open Water、Pirates!、Creepy Doll Collection、Endless Sands
  - Archmage’s Tower / Mystical Defenses
  - Megastorm / Stormfront
  - Sunken Citadel / Underwater Environment
  - Volcanic Eruption / Vent Toxic Gas
  - Chaos Realm / Impossible Architecture
  - Divine Usurpation / Final Preparations、Beginning of the End
  - Castle Siege / Siege Weapons
  - Burning Heart of the Woods / Choking Ash
  - Crystal Wasteland / Razor-Sharp Terrain
  - Dragon’s Lair / The Dragon Wakes、Treasure Hoard
  - Convergence / Don’t Make Waves
  - Empire / Imperial Decree
- 中文敌人数据：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/
- 中文倒计时通用规则：https://www.daggerheart.cn/SRD/core-mechanics/（Standard / Dynamic / Progress / Consequence / Long-term）
  - Entombed Empress / Accursed Caress
  - Gorgon / Petrifying Gaze
  - Juvenile Flickerfly / Hallucinatory Breath
  - Secret-Keeper / Summoning Ritual
  - Demon of Wrath / Blood and Souls
  - Dullahan / Death Glare
  - Monarch / Casus Belli
  - Arch-Necromancer / Your Life Is Mine
  - Fallen Sorcerer / Shackles of Guilt
  - Realm-Breaker / All-Consuming Rage
  - Gargantuan War Machine / Supercharged
  - Hallowed Choir / Celestial Coda
  - Mountain Troll / Stolen Armor
  - Fire Titan / Masterwork Armor
  - Dragon Mother Mitera / Diamond Hide、Seven-Headed
  - Fallen Warlord: Undefeated Champion / Circle of Defilement
  - Fire Titan Warlord / Colossus Crafter
  - Supreme Demiurge Adonix / Forsaken
  - Temporal Enforcer / Time Looper
  - Volcanic Dragon: Ashen Tyrant / Apocalyptic Thrashing
