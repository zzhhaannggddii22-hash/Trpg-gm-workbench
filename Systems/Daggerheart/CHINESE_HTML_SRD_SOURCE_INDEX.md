# 中文版 HTML SRD｜规则来源索引

> 用途：为中文版 1.3 运行基准建立可复查的页面级来源索引。
> 用户确认：当前可用的中文版资料分散在匕首之心 HTML SRD 网站，没有整合好的 PDF。
> 版本标记：USER_IDENTIFIED_CN_1_3。网站页面本身展示的是公开 SRD，并非完整 Core Rulebook；页面抓取内容未显示独立的“1.3”版本号，因此“对应 1.3”依据用户提供的版本识别，不能伪装成网站元数据已独立证明。
> 最近核对：2026-12-02。

## 1. 主来源入口

- 中文 HTML SRD：https://www.daggerheart.cn/SRD/
- 网站说明其以 HTML 整理公开 System Reference Document，由民间翻译组持续校对；提供章节目录、正文搜索和页面导出 Markdown 功能。
- 本地使用原则：以页面 URL + 章节标题 + 规则主题定位，不等待整合 PDF。
- 页面内容可变；遇到重要规则变化时记录核对日期。不要把搜索引擎摘要作为最终文本，优先打开具体章节页面。

## 2. Spotlight / GM Turn / GM Action

### 核心机制
来源：https://www.daggerheart.cn/SRD/core-mechanics/

已核对主题：
- “聚焦”：Spotlight 是桌上即时叙述与机制焦点；聚焦会自然在玩家间流转，也可能由机制指定。
- “轮次顺序与动作经济”：无传统固定先攻；聚焦转移前没有固定行动次数/类别。
- 动作掷骰结果：Hope Success、Fear Success、Hope Failure、Fear Failure、Critical Success 对 Hope、Fear 与 Spotlight 的影响。
- “游戏主持人行动与敌人动作”：GM 可在恐惧结果、失败、带后果行为、黄金机会或玩家等待揭晓时考虑行动。
- GM Turn 结束后 Spotlight 回到玩家角色。
- GM 获得 Spotlight 后，可聚焦一个敌人，让其移动并普通攻击、移动并使用敌人 Action、清除临时状态、冲刺或执行适合叙事的行为。
- GM 可额外消耗 Fear 聚焦更多敌人。

### 运作一场游戏
来源：https://www.daggerheart.cn/SRD/running-a-game/

已核对主题：
- “执行行动”：GM Turn 从 Spotlight 转移给 GM 时开始，到 Spotlight 回到玩家时结束。
- GM 可在任何时候执行 GM Action；频率与强度受故事类型、玩家行动和基调影响。
- Fear Success：玩家成功，GM 获得 1 Fear 并执行 GM Action，通常引入轻微后果、复杂情况或代价。
- Hope Failure：执行 GM Action，通常引入轻微后果、复杂情况或代价。
- Fear Failure：GM 获得 1 Fear 并执行 GM Action，引入严重后果、复杂情况或代价。
- Hope Success：展示世界对玩家成功的反应；不机械追加惩罚性 GM Action。
- Critical Success：玩家描述成功过程，获得额外机会或优势。
- 温和行动提供信息并给予玩家回应机会；强硬行动直接落实后果，玩家没有机会打断、改变或预见结果。
- GM 花费 1 Fear 可打断玩家夺取 Spotlight 并执行 GM Action；执行额外 GM Action；使用敌人或环境 Fear Feature；或将敌人 Experience 加值加入掷骰。
- GM Action 示例包含“聚焦一个敌人”。
- 敌人攻击多目标时，只进行一次攻击掷骰，并分别与每个目标的 Evasion 比较。

## 3. Adversary Features

来源：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-mechanics/

已核对主题：
- 敌人 Feature 分为 Action、Reaction、Passive。
- Action：聚焦于敌人时可执行的特殊攻击或独特动作。
- Reaction：触发条件发生时生效，无论敌人是否拥有 Spotlight。
- Passive：默认保持生效，不需要资源或触发条件来激活。
- 单独追踪每个敌人的 Stress；激活 Feature 所需 Stress 必须来自该敌人自身。
- Feature 要求 GM 支付 Fear 时，该费用独立于 GM 已支付的打断 Spotlight 或其他行动费用。
- Fear Feature：需支付 Fear 才能激活、影响力较大的效果。
- Relentless (X)：每个 GM Turn 中，敌人最多可被 Spotlight X 次；按常规支付 Fear。
- Slow：第一次聚焦时放置指示物并描述准备行动；再次聚焦时移除指示物，敌人才行动。
- Evolution：满足触发条件后改变敌人状态；同一敌人的 Evolution 在同一场景中不能触发超过一次。

## 4. Adversary Data 页面

来源：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/

用途：
- 按敌人名称定位完整 Stat Block。
- 核对具体敌人的中文 Feature 名称、英文检索键、类型、数值、触发时机和资源成本。
- 对涉及 Spotlight 次数、Reaction、Stress/Fear 成本或复杂效果的敌人，必须回到具体卡面，不能只依赖通用机制摘要。

抽样定位样本：
- Construct：Relentless (2)、Weak Structure、Trample、Overload（Reaction）、Death Quake（Reaction）。
- Minor Demon：Relentless (2)、All Must Fall（Passive）、Hellfire（Action）、Reaper（Reaction）、Momentum（Reaction）。
- Construct 的 Overload（Reaction）：标记 1 Stress 获得伤害加值后，可再次获得 Spotlight；卡面没有额外 Fear 成本。
- Glass Snake 的 Spitter（Action）：支付 1 Fear 引入 Spitter Die，且明确允许玻璃蛇在本 GM Turn 获得第二次 Spotlight；第二次 Spotlight 属于该 Feature 效果，不额外支付通用 Fear。
- Jagged Knife Lieutenant 的 Tactician（Action）：标记 1 Stress，同时聚焦近距离内两名盟友。
- Master Assassin 的 Strike as One（Action）：标记 1 Stress，聚焦数量等于其未标记 Stress 的其他刺客。
- Head Guard 的 Rally Guards（Action）：支付 2 Fear，聚焦警卫队长及最多 2d4 名盟友。
- Giant Beastmaster 的 Two as One（Passive）与 Deadly Companion（Action）：分别允许聚焦其控制的 Tier 1 动物，以及召唤后立即聚焦动物。
- Chaos Skull 的 Siphon Magic（Action）：支付 1 Fear，成功后立即再次获得 Spotlight。
- Failed Experiment 的 Lurching Lunge（Action）：标记 1 Stress，以额外 GM Action 聚焦自己，明确替代支付 Fear。
- Shark 的 Blood in the Water（Reaction）：标记 1 Stress，立即聚焦鲨鱼并移动攻击。
- Skeleton Warrior 的 Won't Stay Dead（Reaction）与 Realm-Breaker 的 Phase Change：在满足条件时授予聚焦。
- 这些样本可用于检查“同一敌人同时具有多种 Feature 时，是否按类型正确路由”，但不能替代其他敌人卡面核对。

## 5. 已可直接写入 Runtime 的结论

1. GM Turn 是一个 Spotlight 状态区间，不是固定敌人回合序列。
2. GM Action 可以是敌人行动，也可以是环境变化、信息揭示、NPC 动机行动、危险升级等。
3. Fear Success / Hope Failure / Fear Failure 的 GM 回应强度不同；不能将三者统一成同一种“敌人攻击”。
4. 额外 GM Action、打断并夺取 Spotlight、敌人 Fear Feature、环境 Fear Feature、敌人 Experience 加值，都是独立列出的 1 Fear 用途。
5. Enemy Action 与 Reaction / Passive 必须分流；Reaction 不等待敌人获得 Spotlight。
6. Stress 属于具体敌人；Fear 属于 GM，不能混账。
7. 温和/强硬行动决定玩家是否拥有回应窗口，叙事不能模糊这个差异。

## 6. 暂不写死的边界

- 已明确写入具体卡面并完成区分：Feature 明确授予 Spotlight / 再次 Spotlight 时，按其完整效果处理，不额外追加通用 Fear；Relentless (X) 明确要求照常支付 Fear。代表性卡面审计见 SPOTLIGHT_FEATURE_AUDIT.md。
- 尚未穷尽全部敌人和环境卡面；未列入审计的特殊 Feature 仍需逐项核对，不能机械推广。
- Feature 明确授予的 Spotlight 仍计入 Relentless (X) 的每 GM Turn 次数上限，除非特定 Feature 明确写出例外；Relentless (X) 本身要求照常支付 Fear。具体卡面费用与次数限制见 SPOTLIGHT_FEATURE_AUDIT.md。
- 用户称网站内容对应中文版 1.3；网站页面没有显示可独立读取的 1.3 版本号。工程按用户指定绑定，但应记录该版本识别来源。
- 网站是公开 SRD，不等于完整 Core Rulebook。SRD 未覆盖的规则书示例、完整主持指导和特定卡牌仍可能缺失。

## 8. 休整、Fear 经济、死亡、成长与倒计时

### 核心机制
来源：https://www.daggerheart.cn/SRD/core-mechanics/

已核对主题：
- Hope：每名 PC 创建时拥有 2 Hope；上限 6；可跨 Session 保留。
- Fear：GM 每当 PC 掷出 Fear 结果时获得 1 Fear；GM 同时最多持有 12 Fear；Fear 可跨 Session 保留。
- 生命点：标记最后一个 HP 时角色被击败；PC 被击败后必须进行 Death Move。
- 压力点：所有职业开始时拥有 6 Stress Slots；标记最后一个 Stress 时进入 Vulnerable，直到至少清除 1 Stress；无法继续标记 Stress 时改为标记 1 HP。
- Short Rest：约 1 小时；每名 PC 免费调整 Loadout / Vault，然后执行最多两项休整行动（可重复）。中断时 PC 不获得短休收益。
- Short Rest 行动：处理伤口（自己或盟友恢复 1d4 + Tier HP）；缓解压力（清除 1d4 + Tier Stress）；修理护甲（自己或盟友清除 1d4 + Tier Armor Slots）；做好准备（独自 1 Hope，组队准备则参与者各 2 Hope）。
- Short Rest 结束：刷新“每次休息 X 次”与“每短休 X 次”；结束“持续至下次休息”效果。
- Long Rest：扎营/放松/睡眠数小时；中断时 PC 只获得 Short Rest 收益。
- Long Rest 行动：处理所有伤口（自己或盟友恢复全部 HP）；缓解所有压力；修理所有护甲；做好充分准备（独自 1 Hope，组队则参与者各 2 Hope）；推进长期项目（需 GM 同意）。
- Long Rest 结束：刷新“每次休息一次”与“每长休一次”；结束“持续至下次休息”与“持续至下次长休”效果。
- Short Rest 的 GM 后果：获得 1d4 Fear；Long Rest 的 GM 后果：获得 1d4 + PC 数量 Fear，并且可以推进 GM 选择的一个 Long-term Countdown。
- 连续 3 次 Short Rest 后，下次休整必须为 Long Rest。
- Death Move：光荣就义、回避死亡、孤注一掷三选一。回避死亡的 Hope Die 结果若 ≤ 角色等级则获得 Scar，永久划去一个 Hope Slot；最后一个 Hope Slot 被划去则角色旅程终结。
- Level-up：GM 判断达到叙事重要节点时全队同步升级，通常约每 3 场游戏；共 10 级、4 位阶。升级包括 Tier Achievement、两项 Advancement、全部伤害阈值 +1，以及获取一张符合等级/职业领域限制的新 Domain Card。

### 运作一场游戏
来源：https://www.daggerheart.cn/SRD/running-a-game/

已核对主题：
- Campaign 开始时，GM Fear 初始数量等于 PC 数量；上限 12，跨 Session 保留。
- 恐惧点支出包括打断玩家夺取 Spotlight 并执行 GM Action、执行额外 GM Action、使用敌人或环境 Fear Feature、为敌人掷骰加入相关 Experience。
- GM 可以在任何时候执行 GM Action；其频率和强度由故事类型、玩家行动与场景基调决定。
- 标准 Countdown：每次 PC 进行 Action Roll 时推进。
- 动态 Countdown：根据 Action Roll 结果推进；Progress / Consequence 推进表见下。
- 进阶 Countdown：随机起始值、Loop、Increasing、Decreasing、Linked、Long-term。
- Long-term Countdown 在休息而非 Action Roll 后推进。
- 长休的“推进长期项目”行动需 GM 同意；项目起始值考虑复杂性、工具可用性和故事影响。简单项目通常自动推进，复杂项目通常需要掷骰。
- NPC 的基本构成是姓名、描述、动机；若 PC 可能对其行动掷骰，可考虑为其设置 Difficulty。
- 成为战斗盟友的 NPC 不需要完整 Stat Block；聚焦其行动并展示参与造成的故事转折。PC 利用其帮助时，给予 PC Advantage。
- 没有 HP / Stress 的 NPC 仍可因剧情需要受伤或死亡。

### Dynamic Countdown 推进表

| PC Action Roll 结果 | Progress 减少 | Consequence 减少 |
|---|---:|---:|
| Fear Failure | 0 | 3 |
| Hope Failure | 0 | 2 |
| Fear Success | 1 | 1 |
| Hope Success | 2 | 0 |
| Critical Success | 3 | 0 |

### Level-up 具体步骤
来源：https://www.daggerheart.cn/SRD/core-mechanics/

- Tier 1：1 级；Tier 2：2–4 级；Tier 3：5–7 级；Tier 4：8–10 级。
- Lv2 / Lv5 / Lv8 Tier Achievement：各获得一个 +2 Experience、Proficiency 永久 +1；Lv5 / Lv8 还清除已标记的 Trait 提升标记。
- 每次升级从当前或更低 Tier 中选择两项仍有空位的 Advancement；有多格的选项可多次选取，黑框选项需要两个 Advancement 槽。
- Advancement 包括：提高两个 Traits、增加 HP Slots、增加 Stress Slots、提高两项 Experiences、额外 Domain Card、Evasion +1、升级 Subclass、Proficiency +1（两格）、Multiclass（两格）。
- 每次升级所有 Damage Threshold +1。
- 每次升级再获取一张等级不高于当前等级、来自角色可用 Domain 的新领域卡；可放 Loadout / Vault，并可用一张同级或更低级卡替换已持有领域卡。
- Lv5 起可选择 Multiclass；兼职会限制本 Tier 的 Subclass 升级与所有 Tier 的其他 Multiclass 选项。

### 尚未解决
- 中断 Short / Long Rest 时，GM Fear 收入、Long-term Countdown 后果及连续短休计数如何处理，公开页面没有明确说明，见 DH-I-019。
- 网站公开 SRD 并非完整 Core Rulebook；规则书专有主持建议、示例和未公开内容仍有缺口。
- 网站页面没有独立显示“1.3”版本号；当前按用户确认绑定中文版 1.3。

## 9. GM 主持实践、NPC 与经济

来源：https://www.daggerheart.cn/SRD/running-a-game/
已核对主题：
- GM 守则：以虚构为始、以虚构为终；保持合作；让世界充满生机与危险；提出问题并将答案融入冒险；让每次掷骰有意义；跟随角色行动与成长。
- GM 实践：营造好奇氛围、赢得玩家信任、推动故事、跳过无聊部分、帮助玩家掌握机制、提供场外交流空间、告知角色本应知道的信息、以 NPC 动机赋予世界真实感、让机制融入叙事。
- 应避免：削弱英雄作用、总是替玩家决定掷骰属性、场景节奏拖沓、唯一解思维、过度预设剧情、囤积 Fear。
- GM 应只在有意义的时刻要求掷骰；掷骰前说明风险与收益、不可避免后果，并可允许玩家放弃掷骰换取有趣结果或代价。
- NPC 基本要素：姓名、描述、动机。若 PC 可能对 NPC 进行动作掷骰，可为其设定 Difficulty。
- 战斗盟友 NPC 通常不需要完整 Stat Block；聚焦其行动并呈现其参与造成的故事转折。PC 利用盟友帮助时获得 Advantage。
- 没有 HP / Stress 的 NPC 仍可因剧情需要受伤或死亡。
- 休整时鼓励玩家共同构建场景；长期项目需 GM 投入与推进管理；延长休整可用 Montage 表现时间流逝，每名 PC 使 GM 获得 1d6 Fear，并按情况推进合适的 Long-term Countdown。

来源：https://www.daggerheart.cn/SRD/core-mechanics/
已核对主题：
- Group Action：指定一名 Leader；其他参与者各自进行适合情境的 Reaction Roll；Leader 的 Action Roll 每有一次成功协助 +1、每有一次失败协助 -1。
- Tag Team Roll：每位玩家每场游戏一次，可花费 3 Hope 发起；双方分别进行 Action Roll，结算前选择其中一个结果应用于双方；Hope 结果让参与者各获得 1 Hope，Fear 结果让 GM 按参与者人数获得 Fear；成功攻击时双方分别掷伤害并合并为单一来源；Countdown 将其视为一次 Action Roll。
- Domain Cards（来源：https://www.daggerheart.cn/SRD/core-resources/domains/）：Loadout 最多 5 张；Vault 中的卡牌不生效；休息开始、Downtime Moves 前可免费在 Loadout / Vault 间调换；其他时间从 Vault 调回 Loadout 需标记对应 Recall Cost 数量的 Stress；升级获得的新领域卡可免费加入 Loadout。种族、社群、子职业卡不占 Loadout 上限。
- Domain Card 全部卡面与中文名称检索：https://www.daggerheart.cn/SRD/domain-cards/；卡牌本身按职业可用 Domain、等级、Recall Cost 与 Feature 文本核对。
- Class / Subclass 具体特性与职业专属规则：https://www.daggerheart.cn/SRD/core-resources/classes/；职业能力、子职业特性与 Multiclass 不从英文 SRD 2.0 自动推定中文译名。
- 装备：装备 Tier 不得高于角色 Tier；Active / Inventory Weapon 数量、武器 Burden、投掷武器回收、Consumable 数量上限与换装时点，按装备规则页面和对应装备卡面核对。
- 金币使用把、袋、箱三个单位；10 把 = 1 袋，10 袋 = 1 箱；角色最多持有 1 箱，全部金币槽满后需先花费或存放才能继续获得。
- 可选规则允许使用“枚”作为更细单位：10 枚 = 1 把。
- Gold / Gear / Loot 的重要性与价格可按战役基调调整；GM 可选择不追踪金币，改用符合地点和设定的简短购买清单。

## 10. Feature 交叉触发审计

来源：
- 中文敌人数据：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/
- 中文核心机制：https://www.daggerheart.cn/SRD/core-mechanics/
- 中文主持规则：https://www.daggerheart.cn/SRD/running-a-game/

已核验代表性敌人卡面：Phantom / Lingering Haunt、Mortal Hunter / Rampage、Secret-Keeper / Summoning Ritual 与 Fallen Hounds、Shark / Blood in the Water、Drake / Guard Dog、Gorgon / Petrifying Gaze、Dullahan / Death Glare、Fire Titan / Masterwork Armor、Temporal Enforcer / Time Looper、Fire Titan Warlord / Colossus Crafter。

交叉触发、事件队列、伤害与 Spotlight 触发边界见 [FEATURE_CROSS_TRIGGER_AUDIT.md](./FEATURE_CROSS_TRIGGER_AUDIT.md)。其中 Masterwork Armor 同一击的减伤与倒计时推进顺序、Loop 标签的通用推进 / 重置语义仍保留待核，不当作已解决规则。

## 11. Countdown Feature 卡面审计

来源：
- 环境数据：https://www.daggerheart.cn/SRD/adversaries-and-environments/environment-data/
- 敌人数据：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/

已逐项核验并记录的代表性卡面包括：环境侧的 It’s Alive!、The Climb、Infiltration、Impending Collapse、The Summoning、Twists and Turns、On My Signal、Bodyguards、I Must Not Fail!、Open Water、Pirates!、Creepy Doll Collection、Endless Sands、Mystical Defenses、Siege Weapons、Choking Ash、Stormfront、Underwater Environment、Vent Toxic Gas、Impossible Architecture、Razor-Sharp Terrain、The Dragon Wakes、Treasure Hoard、Don’t Make Waves、Final Preparations、Beginning of the End、Imperial Decree；敌人侧的 Accursed Caress、Petrifying Gaze、Hallucinatory Breath、Summoning Ritual、Blood and Souls、Death Glare、Casus Belli、Your Life Is Mine、Shackles of Guilt、All-Consuming Rage、Stolen Armor、Masterwork Armor、Diamond Hide、Circle of Defilement、Colossus Crafter、Supercharged、Celestial Coda、Forsaken、Time Looper、Apocalyptic Thrashing。

完整启动 / 推进 / 归零 / 取消 / 重掷 / 跨倒计时效果表见 [FEATURE_COUNTDOWN_AUDIT.md](./FEATURE_COUNTDOWN_AUDIT.md)。本轮属于页面可定位样本的代表性卡面核验，不代表全体 Feature 穷尽审计。中文版通用定义明确：普通 Countdown (n) 是标准倒计时；Progress / Consequence Countdown 是 Dynamic Countdown。卡面专属推进触发器覆盖对应默认规则；卡面未列专属触发器时，回退到该 Countdown 类型的通用规则。

## 11. 引用与维护方式

- 本地文档引用本索引中的具体 URL，不复制整章原文。
- Spotlight Feature 的具体费用分类与代表性卡面处理见 SPOTLIGHT_FEATURE_AUDIT.md。
- 重要规则的核对记录应保留章节标题、关键结论、核对日期和未解决边界。
- 页面若改版或章节拆分，更新链接和索引；不要因网页 URL 改变而直接丢失既有结论。
- 规则运行优先读本地手册；只有规则缺项、争议、网站更新或用户提出质疑时才回查网站。

## 12. 敌人协同与跨单位 Reaction

来源：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/

已核对的代表性卡面：
- Jagged Knife Lieutenant / Tactician：聚焦领袖时标记 Stress，同时聚焦两名盟友。
- Head Guard / Rally Guards、On My Signal：一次 Feature 聚焦多名盟友；倒计时触发弓箭手攻击，并按卡面合并同一目标伤害。
- Spellblade / Move as a Unit：一次支付 2 Fear 聚焦最多五名盟友。
- Secret-Keeper / Seize Your Moment、Our Master’s Will、Fallen Hounds：多目标聚焦与盟友聚焦 Reaction 的交叉触发；多目标 Reaction 频率保留待核。
- Giant Beastmaster / Two as One、Deadly Companion：Passive 扩展聚焦与召唤后立即聚焦。
- Master Assassin / Strike as One：按未标记 Stress 数量聚焦其他刺客。
- Vault Guardian Turret / Concentrate Fire：另一敌人造成伤害时，将炮台伤害加到原伤害掷骰；混合伤害类型交互保留待核。
- Vampire Lord / Hellwing、Bloodbath：受伤触发与后续 Spotlight 触发分属不同事件。

具体事件边界、成本记账、伤害事务区分及未决问题见 [ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md](./ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md)。以上为代表性卡面核验，不代表敌人数据页全部协同 Feature 已穷尽。
## 13. 敌人状态生命周期

来源：
- 敌人机制：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-mechanics/
- 敌人数据：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/

已核对通则：敌人标记最后 HP 即被击败；被击败的叙事结果可以是失能、绑缚、溃散或死亡。Evolution 会改变敌人状态，且同一敌人的 Evolution 在同一场景中不能触发超过一次。

已核对代表性卡面：Spellbound Armor / Clatter & Recombobulate、Skeleton Warrior / Won’t Stay Dead、Phantom / Lingering Haunt、Spectral Captain / Unending Battle、Phoenix / Fireseed 与 Resurrection、Mountain Troll / Stolen Armor、Bugboar / Warheart、Minor Chaos Elemental / Magical Reflection、Atototl / Archer’s Bane，以及 Entombed Empress、Guahalan Fang Lord、Shapeshifting Fiend 和 Volcanic Dragon 的 Phase Change。

状态恢复范围、HP 与 Stress 的差异、复归后的 Spotlight、Evolution 与 Phase Change 的边界及未决继承问题见 [ADVERSARY_STATE_LIFECYCLE_AUDIT.md](./ADVERSARY_STATE_LIFECYCLE_AUDIT.md)。

## 14. Minion / Horde / Group Attack 伤害规则

来源：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-mechanics/ 与 https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-data/

已核对通则与代表性卡面：
- Minion (X)：受到任何伤害即被击败；PC 每造成 X 点伤害，可额外击败一个攻击范围内、该次攻击本可命中的 Minion。
- Giant Rat / Sellsword / Skeleton Dredge / Viper / Darkweave Crawler 等卡面均使用 Minion (X) 与 Group Attack。
- Group Attack：一次共享攻击掷骰，成功后按每名参与敌人的卡面伤害结算，并合并同一目标受到的同时伤害。
- Mosquitoes / Horde (1d4+1)：当集群标记一半或更多 HP 时，普通攻击改为造成特性指定伤害。
- Horde 类型的 X/HP 表示每个 HP 所代表的生物数量；不等同于 Horde (X) 特性。

Roll Adapter 对 Minion (X) 的额外合法目标尚未自动化，运行边界见 [GM_COMBAT_RESOLUTION_RUNTIME.md](./GM_COMBAT_RESOLUTION_RUNTIME.md) 与 [ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md](./ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md)。
