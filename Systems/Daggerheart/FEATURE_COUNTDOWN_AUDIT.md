# Daggerheart｜Feature Countdown 卡面审计

> 规则基准：用户指定的中文版 1.3；本审计仅将当前中文 HTML SRD 页面中可直接定位的卡面列为已核验。
> 范围：Core Set 的敌人 / 环境 Feature Countdown。不是所有卡牌的穷尽审计。
> 核对日期：2026-12-02。
> 来源索引：./CHINESE_HTML_SRD_SOURCE_INDEX.md
> 运行规则：./COUNTDOWN_AND_PROJECT_RUNTIME.md

## 1. 本轮结论

1. **Feature Countdown 的触发器由卡面定义。** 不能统一按每次 PC Action Roll 推进；有的按 Fear 结果、成功行动、敌人受伤、敌人获得 Spotlight、敌人特定 Reaction 或事件推进。
2. **启动、推进、触发、取消、重掷、循环是不同字段。** 建立倒计时时至少分别记录，不能只存当前数字。
3. **Countdown 到 0 的结果可能是状态变化、Evolution、召唤、环境切换、伤害，也可能是资源恢复。** 触发后立即按卡面结算，不能只报告“倒计时结束”。
4. **触发器可能与 Spotlight 相互作用。** 例如 Colossus Crafter 在 Warlord 获得 Spotlight 时推进，触发后召唤的战争机器立即获得 Spotlight；Temporal Enforcer 的 Time Looper 也以其获得 Spotlight 为推进触发。
5. **循环倒计时不一定只是固定间隔重复。** Temporal Enforcer 的 Loop 2d6 在严重伤害时重掷；其循环效果为恢复 HP、Stress 与状态。
6. 中文 HTML SRD 的敌人 / 环境数据页面中英文卡面并列。下列条目以同一页面的中文卡面为规则依据，英文名称仅作检索键。

## 2. 已核验：环境 Feature

| 环境 / Feature | 启动 | 推进 / 变化 | 触发效果、取消或特殊处理 |
|---|---|---|---|
| 废弃矿井 / Impending Collapse | PC 第一次掷出 Fear 结果时启动 Countdown (2) | 每次 PC 掷出 Fear 结果 -1 | 触发时所有 PC 进行敏捷 Reaction Roll；失败承受物理伤害并被瓦砾暂时束缚 |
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
| 林木燃心 / Choking Ash | PC 进入区域时启动 Loop Countdown (6) | 卡面未列专属推进触发器 | 每次触发时所有 PC 进行力量或本能 Reaction Roll；失败承受直接物理伤害，成功承受半伤害；按 Loop 规则重置 |
| 水晶荒原 / Razor-Sharp Terrain | PC 在荒原中穿行掷骰失败且敏捷 Reaction 失败后，为该 PC 启动 Crystal Countdown (1) | 该 PC 每次休息开始时倒计时增加 1（不是减少） | 结晶化状态持续期间，Evasion 受到等于倒计时当前值的减值；成功 Knowledge Roll 清除状态后倒计时结束 |
| 巨龙巢穴 / The Dragon Wakes | PC 进入巢穴时启动 Consequence Countdown (8) | 卡面未列专属推进触发器 | 触发时巨龙苏醒；每名 PC 进行风度 Reaction Roll，失败标记 Stress，且每因此标记 1 Stress，GM 获得 1 Fear |
| 巨龙巢穴 / Treasure Hoard | 队伍开始寻宝时使用 Progress Countdown (12) | 按寻宝进展推进 | 触发时获得宝藏；队伍可以下调 Dragon Wakes 的 Consequence Countdown |
| 汇聚城 / Don’t Make Waves | 队伍抵达汇聚城时启动 Countdown (6) | PC 做出扰乱城市脆弱政治平衡的行为时 -1 | 触发时相关 PC 被通缉；被通缉 PC 掷出 Fear 结果时，GM 可以召唤 1d4 名时空执法者并立即聚焦 |
| 帝国 / Imperial Decree | 已存在与帝国议程相关的 Long-term Countdown | GM 花费 1 Fear，将其 -1d4 | 若因此触发，相关诏书在朝堂宣布，计划正式启动 |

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
| 时序执法者 / Time Looper | 时序执法者首次出现时启动 Loop Countdown (2d6) | 每次时序执法者获得 Spotlight 时 -1；受到严重伤害时重掷倒计时 | 触发时清除其全部 HP、Stress 与状态；循环继续 |
| 余烬暴君 / Apocalyptic Thrashing | GM 花费 1 Fear 启动 Countdown (1d12) | PC 每次掷出 Fear 结果时 -1 | 触发时远距离内所有目标进行力量 Reaction Roll；失败受到伤害并被瓦砾束缚，成功受到半伤害；倒计时激活期间暴君被击败，则立即触发，作为临终破坏 |

### 敌人条目注意事项

- 山地巨魔的伤害等级降低与 Countdown 推进是同一受伤事件中的先后处理；先结算伤害等级变化，再推进倒计时。
- 火焰泰坦的伤害减免是“触发前”持续效果，触发后改为攻击与 Difficulty 加值；不要把两阶段效果同时保留。
- 米特拉的倒计时不是每次受伤都推进，而是由 Seven-Headed 的随机结果 / 对应选项移除条件控制。
- Colossus Crafter 的推进触发器是 Warlord 获得 Spotlight；不要错误地按 PC Action Roll 推进。触发后的战争机器 Spotlight 是特性效果。
- Forsaken 的结束条件是 Adonix 受到 Severe damage；不是 PC 受到伤害、Adonix 被聚焦或 Countdown 归零。
- Time Looper 的“重掷倒计时”发生在时序执法者受到 Severe damage 时，不要与 Loop 触发后的重置混为一事。
- Apocalyptic Thrashing 的提前触发条件是暴君在倒计时仍激活时被击败；该条件优先于等待倒计时自然归零。

## 4. 校准后的运行状态字段

每个 Feature Countdown 至少记录：

- owner：敌人、环境、NPC、PC 或项目。
- feature_id：来源卡面与 Feature 名。
- type：Standard / Dynamic / Progress / Consequence / Loop / Long-term / Increasing / Decreasing / Random-start / Feature-defined。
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

- 当前是对中文 HTML SRD 页面中可定位样本的卡面校准，不是全体环境与敌人 Feature 的完整穷尽审计。
- 仍需继续按页面逐条搜索其他 Countdown / 倒计时条目，尤其是卡面未显式写出推进条件、使用随机起始值、跨多个 Countdown 互相影响或涉及多阶段 Evolution 的情况。
- 任何只在 SRD 2.0 英文 JSON 中出现、中文 HTML SRD 无法定位的条目，均不得在此标为中文版 1.3 已核验；应另列 VERSION_UNRESOLVED 候选清单。
- 网站公开 SRD 未覆盖的 Core Rulebook 内容仍保留缺口。

## 6. 来源定位

- 中文环境数据：https://www.daggerheart.cn/SRD/adversaries-and-environments/environment-data/
  - Abandoned Mine / Impending Collapse
  - Hold the Line / Bodyguards、I Must Not Fail!
  - Cult Ritual / The Summoning
  - Dungeon / Twists and Turns
  - Head Guard / On My Signal（敌人数据页）
  - Open Water、Pirates!、Creepy Doll Collection、Endless Sands
  - Castle Siege / Siege Weapons
  - Burning Heart of the Woods / Choking Ash
  - Crystal Wasteland / Razor-Sharp Terrain
  - Dragon’s Lair / The Dragon Wakes、Treasure Hoard
  - Convergence / Don’t Make Waves
  - Empire / Imperial Decree
- 中文敌人数据：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/
  - Mountain Troll / Stolen Armor
  - Fire Titan / Masterwork Armor
  - Dragon Mother Mitera / Diamond Hide、Seven-Headed
  - Fallen Warlord: Undefeated Champion / Circle of Defilement
  - Fire Titan Warlord / Colossus Crafter
  - Supreme Demiurge Adonix / Forsaken
  - Temporal Enforcer / Time Looper
  - Volcanic Dragon: Ashen Tyrant / Apocalyptic Thrashing
