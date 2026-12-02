# 规则来源与版本问题登记

> 建立日期：2026-11-28  
> 范围：Daggerheart Core Set；SRD 2.0 为公开检索基础。  
> 状态：持续更新。未解决问题不得静默当成规则事实。

## DH-I-001｜SRD 2.0 同时收录 Core Set 与 Hope & Fear

- 状态：PARTIALLY_RESOLVED
- 影响：SRD 2.0 不是纯 Core Set 数据集。它同时包含扩展职业、Dread Domain、敌人、环境、种族、社群、装备、战利品与 Transformations。
- 处理：结构化数据按 Core_Set / Hope_and_Fear 分库；默认只加载 Core_Set。
- 剩余：部分通用章节列出混合选项，已整体隔离到 Mixed_Version。

## DH-I-002｜Core 与 Hope & Fear 条目分类

- 状态：SOURCE_SPLIT_CREATED
- Core Set 数据量：9 职业、18 子职业、9 领域、189 领域卡、18 种族、9 社群、24 Beastforms、129 敌人、19 环境、183 武器、34 护甲、60 物品、60 消耗品。
- Hope & Fear 数据量：4 职业、8 子职业、Dread 领域、21 Dread 卡、7 条种族数据记录（其中 Elemental Kin 是父级介绍，实际新增可选种族 6 个）、6 社群、135 敌人、28 环境、132 武器、35 护甲、60 物品、60 消耗品、6 种 Transformations。
- 依据：与旧 SRD 1.0 的结构化类别数据逐项比较，并对照 SRD 2.0 官方 Changelog 与 Core / Hope & Fear 官方 Downloads 分类。
- 处理：拆分方式与限制见 [VERSION_SPLIT_METHOD.md](../Reference_Data/VERSION_SPLIT_METHOD.md) 和 [DATASET_MANIFEST.json](../Reference_Data/DATASET_MANIFEST.json)。
- 注意：本次分类是工程来源划分，不替代对每个印刷卡牌/规则勘误的最终核验。

## DH-I-003｜Character Creation / Classes / Domains 属于混合版本章节

- 状态：ISOLATED
- 情况：SRD 2.0 的三个章节在同一段文本中列出 Core 与 Hope & Fear 的职业、领域、种族等选项。直接放入 Core 数据将导致扩展选项误加载。
- 处理：三段原始章节整体移至 `Reference_Data/Mixed_Version/mixed_rule_sections.json`。基础选项由分类 JSON 和核心角色索引提供。
- 规则运行时：不自动加载 Mixed_Version。

## DH-I-004｜Supplemental Campaign Mechanics 不属于默认基础流程

- 状态：SEPARATED
- 内容：可选战役机制章节包括 Faction Tracking、Feasts、Everyday Hero 起始装备，以及 Grimdark、Tech-based、Western、Colossal Adversaries、Floating Magic School、Fairy Tale、Monster Hunting、Hex Crawl 等可选程序。
- 处理：单独存放于 `Reference_Data/Optional_Procedures/supplemental_campaign_mechanics.json`；默认不加载。
- 注意：其中某些程序可能适用于特定 Campaign，但需先由用户选择并单独核验。

## DH-I-005｜Campaign Frames 的许可边界

- 状态：EXCLUDED
- 依据：DPCGL 2.0 将 SRD 2.0 列为 Public Game Content，但 Campaign Frame 的完整文本、地图及专有设定另受分享限制；除实际游玩内容外，不得以普通资料格式重新发布或改编成新文字作品，除非另有书面许可。
- 处理：不导入 SRD 数据仓库中的 `campaign_frames/` 文件，不复制官方地图或 Campaign Frame 正文。仅记录官方入口和一般机制摘要。
- 来源：官方 DPCGL 2.0 §1.9.3、§2.1；详见 [LICENSE_AND_ATTRIBUTION.md](../Reference_Data/LICENSE_AND_ATTRIBUTION.md)。

## DH-I-006｜九件旧 SRD 武器不在 SRD 2.0 装备表中

- 状态：CORE_RULEBOOK_ONLY_CANDIDATE / SRD2_SCOPE_CONFIRMED
- 名称：Axe of Fortunis、Blessed Anlace、Ghostblade、Runes of Ruination、Widogast Pendant、Gilded Bow、Firestaff、Mage Orb、Ilmari's Rifle。
- 发现：这些条目存在于 SRD 1.0 的 Tier 3 魔法武器表，但未出现在本工程采用的 SRD 2.0 Core / Hope & Fear 装备表中。
- 交叉来源：[Malt & Magic SRD 2.0 装备索引](https://blucreative.github.io/maltandmagic/Daggerheart/equipment.html) 将 Axe of Fortunis、Widogast Pendant 等标注为 2025 Core Rulebook 条目，并明确说明不在其 SRD 2.0 装备表中；[OG-DHSRD 3.0k](https://callmepartario.github.io/og-dhsrd/) 也将相关条目标记为 DH Core 书籍页码。两者均为第三方整理，不是官方原始书页。
- 当前判断：这些条目更可能是 Core Rulebook 专有装备，而不是从 Core Set 游戏中删除；但在未取得官方 Core Rulebook 对照前，不能将第三方转录当作最终规则源。
- 处理：保留在缺口清单，不导入 SRD 2.0 的 Core_Set/weapons.json，也不将其误归入 Hope & Fear。用户提供合法取得的 Core Rulebook 后，核对准确卡面/表格、页码和官方勘误，再将可运行摘要放入私人规则资料；公开仓库只保留许可允许的内容。

## DH-I-007｜Adversary 名称调整与别名

- 状态：NORMALIZED_WITH_ALIAS
- 六个旧版名称与 SRD 2.0 名称不同：
  - Fallen Warlord: Realm-Breaker → Realm-Breaker
  - Fallen Warlord: Undefeated Champion → Undefeated Champion
  - Outer Realms Corruptor → Outer Realms Corrupter
  - Volcanic Dragon: Obsidian Predator → Obsidian Predator
  - Volcanic Dragon: Molten Scourge → Molten Scourge
  - Volcanic Dragon: Ashen Tyrant → Ashen Tyrant
- 处理：数据采用 SRD 2.0 当前名称；今后检索旧备团笔记时可使用别名映射。

## DH-I-008｜中文译名尚未冻结

- 状态：OPEN
- 影响：中文 HTML SRD、Role Initiative、灰机 Wiki 之间可能使用不同译名；官方简体中文版尚未交付。
- 处理：英文原词是稳定检索键；当前中文仅作工作译名。官方简体中文版交付后统一复核，不静默覆盖历史译名。

## DH-I-009｜SRD 2.0 与完整 Core Rulebook 的覆盖差异

- 状态：OPEN
- 影响：SRD 是公开规则参考，但不包含核心规则书中所有完整解释、实例、叙事指导、插图、地图或专有内容。
- 处理：本工程以 SRD 2.0 建立高频规则运行基础；对 SRD 未覆盖的部分保留官方书籍章节定位。用户合法取得并提供核心规则书后，再补充私人研究笔记与定位。
- 版权处理：不从网络复制商业核心规则书全文。私人仓库可保存用户合法提供的个人资料及自写研究记录，但私人仓库本身不改变版权许可。

## DH-I-010｜Core Errata 与 SRD 2.0 的逐项对应

- 状态：PARTIALLY_RESOLVED
- 来源：官方 Core Errata（2025-09-09）https://www.daggerheart.com/wp-content/uploads/2025/09/Daggerheart-Errata-September9th2025.pdf；官方 SRD 2.0 Changelog 声明其修正拼写并落实勘误；SRD 2.0 PDF：https://www.daggerheart.com/wp-content/uploads/2026/08/DH_SRD_2_2026_08_25.pdf。
- 已抽样核对并在 SRD 2.0 数据中找到对应修正：Powerful Beast 的 Strength +3 / Evasion +1；Spear / Longsword / Glowing Rings 的核心武器数据；Sweet Moss；Glass Snake 的 Armor-Shredding Shards；Adult Flickerfly 的 Hallucinatory Breath 标为 Reaction；Battle Box 的 Relentless (2)；Whirlwind、I See It Coming、Splintering Strike、Book of Grynn 等领域卡。
- Sledgehammer 的 Massive 特性（−1 Evasion）存在于 SRD 2.0 的 Optional Supplemental Campaign Mechanics / Everyday Hero Starting Equipment，不属于默认 Core 武器清单；本工程将该章节隔离，不能将其误当成默认起始装备。
- **仍有术语差异：** 2025 Core Errata 对 Buckler 的 Deflecting 特性使用“available Armor Slots”；SRD 2.0 现行 PDF 和结构化数据写作“available Armor Score”。当前 Core 运行库遵循较新的 SRD 2.0 文本，保留此差异供未来印刷书/新版勘误核对，不擅自替换。
- 2025 Errata 还包括 Core Rulebook 的若干完整书籍示例与不在当前公开结构化数据集中的内容；SRD 2.0 没有逐项暴露的内容仍需保留缺口。
- 处理：已将抽样校验记录放入 [ERRATA_CROSSCHECK.md](./ERRATA_CROSSCHECK.md)。未来若官方更新 Errata 或 Core Rulebook 勘误，继续逐项对照并记录版本，不因 SRD 2.0 Changelog 有“implemented errata”一句就关闭所有差异。

## DH-I-011｜结构化导出源存在第三方格式整理

- 状态：DOCUMENTED
- 来源：JHerrin00/daggerheart-srd-2.0 将官方 SRD 2.0 转为 Markdown / JSON，修正抽取格式并对部分条目做整理。
- 风险：结构化文件不是官方原生数据库；可能存在格式转换、拼写修正、命名调整或字段结构差异。
- 处理：所有高影响数值、规则顺序、特殊能力和用户质疑条目回到官方 SRD 原文/官方 Errata；数据源与修改说明见 [LICENSE_AND_ATTRIBUTION.md](../Reference_Data/LICENSE_AND_ATTRIBUTION.md)。

## DH-I-012｜官方简体中文版待交付

- 状态：PENDING_PUBLICATION
- 记录：官方授权简体中文 Core Set 与 Hope & Fear 项目已完成众筹。众筹项目页曾公布 2027 年 6 月交付；官方 Daggerheart Next 页面（2026-07-30）另标为 Q4 2026。2026-11-28 再次检索官方更新，仍只找到 Q4 2026 计划，未找到 BO3 Studio 的正式发货/交付确认。两处时间不一致，需以后续履约通知确认。
- 处理：交付后统一术语、角色选项、领域卡、敌人/环境、卡牌名称与勘误记录；此前译名保持临时状态。

## 后续处理优先级

1. Core Errata 逐项核验。
2. 核心规则运行手册正反例与边界回归。
3. 结构化 JSON 与官方 SRD / 卡牌数据抽样核验。
4. 用户提供的合法核心规则书资料入库后，补充 GM 指导、示例与 SRD 未覆盖细节。
5. 完成 Preflight 与短场景实测。


## DH-I-013｜Elemental Kin 是种族家族总述，不是额外可选种族

- 状态：CLARIFIED
- 证据：SRD 2.0 `ancestries.json` 中 Elemental Kin 记录没有 Ancestry Feature；角色创建可选种族列表列出 Earthkin、Emberkin、Skykin、Tidekin，而不列 Elemental Kin。
- 处理：保留 Elemental Kin 总述数据，便于理解四种元素血统；角色创建可选项仅计四种变体。扩展实际新增可选种族为 Aetheris、Gnome、Earthkin、Emberkin、Skykin、Tidekin，共 6 个。
- 统计口径：Hope & Fear ancestry JSON 为 7 条记录，但实际可选 Ancestry 是 6 个；Core 18 + 扩展 6 = 24。


## DH-I-014｜2025 Buckler Errata 与 SRD 2.0 当前术语不同

- 状态：DOCUMENTED_DIFFERENCE
- 2025-09-09 Core Errata 将 Buckler 的 Deflecting 写为 “available Armor Slots”；2026-08-25 SRD 2.0 PDF 和结构化 JSON 写为 “available Armor Score”。
- 处理：当前运行依较新的 SRD 2.0 文本；不将旧 PDF 的措辞直接覆盖到公开数据。未来取得 Core Rulebook/最新勘误后核验是否为有意改词或印刷书版本差异。

## DH-I-015｜部分 Errata 对象属于可选程序或书本特有内容

- 状态：PARTIALLY_MAPPED
- Sledgehammer 的 Massive 特性是 Everyday Hero Starting Equipment 可选武器表的一部分，而不是标准 Core Tier 1 Weapon Tables。SRD 2.0 将其收录在 Supplemental Campaign Mechanics；公开数据单独隔离，默认不加载。
- Daktadae, The Cleaver：官方 2025 Core Errata 第 322 页确认其 Colossal Power 修正；第三方中文维基可定位到 Stat Block，但 SRD 2.0 Adversaries 数据未收录。当前将其标为 Core Rulebook-only 内容候选：公开仓库只保留 Errata 更正，不复制完整敌人数据；合法取得 Core Rulebook 后再补私人运行资料。
- Beastbound Companion 的 Ranger Companion Sheet：官方 Errata p.41 / p.352 明确增加 Physical / Magic 伤害类型选项；当前结构化 Core 数据只含 Beastbound 子职业引用，不含完整 Companion Sheet。需取得官方 Sheet 后补齐 Companion 等级选项与伤害类型结算。
- Team-Up Reaction：官方 Errata p.195 将该特定 Adversary Reaction 的触发距离改为 Very Close；当前 129 条 SRD 2.0 Core Adversary 数据中未找到该特性，按 Core Rulebook-only 候选登记，不把它扩展成通用 Team-Up 规则。
- 其他不在 SRD 2.0 Core 数据表的 Errata 对象，不能因此推断缺失或失效；可能来自完整 Core Rulebook 示例、Campaign Frame 或未导入的可选章节。需要根据页码和章节归属逐项判断。

## DH-I-016｜Buckler 的网页 Changelog 与 SRD 2.0 PDF 用语冲突

- 状态：DOCUMENTED_SOURCE_CONFLICT / LOCAL_DATA_ALIGNED_TO_PDF
- 2025 Core Errata 与官方 SRD 网页 Changelog 的条目使用 “available Armor Slots”。
- 2026-08-25 官方 SRD 2.0 PDF 第 67 页当前 Buckler 卡面则写作 “available Armor Score”。
- 第三方结构化 JSON 原先也采用 “available Armor Score”；本地曾根据网页 Changelog 将其改成 “available Armor Slots”，这一步不符合本项目当前“SRD 2.0 PDF 为运行基准”的版本选择。
- 处理：本地 Core_Set/weapons.json 已恢复为官方 SRD 2.0 PDF 的 “available Armor Score”。保留两种官方来源文本差异，不把 Changelog 引文误标为 PDF 正文。
- 规则影响：该加值究竟按 Armor Score 总值还是未标记 Armor Slots 计算，可能影响 Buckler 的防御结算；当前运行按 PDF 文本执行，遇到争议时标记 DISPUTED，不自行改写。


## DH-I-017｜SRD 2.0 已整合的 Core 机械修正抽样核验

- 状态：SAMPLE_CHECKED
- 官方 SRD 2.0 Changelog 明确记载：Core 规则的若干机械修正已实施；本轮与本地数据完成以下抽样对照：
  - Powerful Beast：Strength +3、Evasion +1，结构化数据正确。
  - Adult Flickerfly：Hallucinatory Breath 已是 Reaction，结构化数据正确。
  - Spear / Longsword：Tier 1–4 伤害修正按 SRD Changelog 记录，数据正确。
  - Glowing Rings：Tier 1 伤害为 d10+2，数据正确。
  - Splintering Strike：已采用 SRD 2.0 的多目标伤害分配文本，数据正确。
  - Buckler：SRD 2.0 PDF 第 67 页与当前 Core_Set/weapons.json 均写作 available Armor Score；网页 Changelog / 2025 Errata 文字为 available Armor Slots。按 PDF 运行基准保留 Armor Score，并将差异登记于 DH-I-016。
- 结论：SRD 2.0 是本地数据更新基准，但第三方结构化导出仍可能有个别字段错误。继续按高影响条目抽样回查；不要将抽样结果表述为完整勘误验收。


## DH-I-018｜GM 起始 Fear 的公开来源

- 状态：RESOLVED
- 核验结果：官方 Daggerheart SRD 2.0 第 86 页（Using Fear）明确写明：Campaign 开始时，GM 获得每名 PC 1 Fear。
- 官方来源：https://www.daggerheart.com/wp-content/uploads/2026/08/DH_SRD_2_2026_08_25.pdf ，PDF 第 86 页；网页 SRD 入口：https://www.daggerheart.com/srd/ 。
- 处理：核心运行手册已恢复该初始化规则；正式开团按 PC 数量初始化 Fear。原先“公开 SRD 未定位到”的判断为检索遗漏，现已更正。
- 仍需区分：初始化 Fear 与休息时 Fear 增量是不同触发；Short Rest / Long Rest 仍按 DH-REST 规则结算，不可重复套用起始资源。




## DH-I-019｜中断休息时 GM Fear 与 Long-term Countdown 的结算边界

- 状态：OPEN / TABLE_RULING_REQUIRED
- 官方明确内容：中断 Short Rest 时，PC 不获得休息收益；中断 Long Rest 时，PC 只获得 Short Rest 收益。正常 Short Rest 时 GM 获得 1d4 Fear；正常 Long Rest 时 GM 获得 1d4 + PC 数量 Fear，并推进一个 Long-term Countdown。
- 未明确内容：官方文本没有单独说明中断的 Short / Long Rest 是否仍触发 GM 的 Fear 与 Countdown 后果，也没有说明中断 Long Rest 是否改变连续 Short Rest 计数。
- 当前 Runtime 策略：中断 Short Rest 不发放 PC 休息收益；中断 Long Rest 只发放 Short Rest 的 PC 收益，必须选择 Short Rest 行动。两种情况均不自动结算 GM Fear / Long-term Countdown，并返回 GM 裁定信号；这里的“不自动结算”不等于官方确认 GM 后果为 0。
- 中断 Long Rest 后，连续 Short Rest 计数进入待裁定状态；Runtime 会阻止下一次休整，直到桌面明确选择：`count_as_short`（计为一次短休）、`reset_as_long`（计为长休并重置计数）或 `preserve`（保持原计数）。这三个选项是显式桌面裁定，不代表官方文本规定了其中任一项。
- 正常 Short Rest / Long Rest 的 Fear 与 Countdown 按各自规则自动处理；中断时的 GM 后果必须由 GM 依据 Campaign Binding / 桌面裁定决定。
- 后续处理：实际开团前在 Campaign Binding 中明确采用的桌面裁定；若后续官方 FAQ / Errata 给出明确说明，再替换本地策略。
- 来源：中文版 HTML SRD 核心机制页“休整”与“休整的后果”章节：https://www.daggerheart.cn/SRD/core-mechanics/；公开文本本身没有说明中断时 GM 后果是否触发。


## DH-I-020｜Feature 授予 Spotlight 与通用额外 GM Action Fear 成本

- 状态：PARTIALLY_RESOLVED / EXPLICIT_FEATURE_GRANTS_RESOLVED / UNLISTED_CASES_PENDING
- 中文版 HTML SRD 已确认的一般规则：
  - GM 花费 1 Fear 可以执行一次额外 GM Action；GM Action 示例明确包含“聚焦一个敌人”。
  - GM 花费 1 Fear 可以打断玩家夺取 Spotlight 并执行一次 GM Action。
  - 使用敌人或环境 Fear Feature 需要支付卡面要求的 Fear；Feature 自身成本独立于 GM 为打断玩家或执行其他 GM Action 已支付的成本。
  - Relentless (X) 明确允许同一敌人在一个 GM Turn 内多次获得 Spotlight，并要求“照常花费 Fear”聚焦；每次额外 Spotlight 仍支付常规 Fear。
- 已核实的 Feature 明确授予 Spotlight 案例：
  - Raging River 的 Patient Hunter（环境 Action）：支付 1 Fear 召唤 Glass Snake，并明确让它立即获得 Spotlight 使用 Spinning Serpent。Spotlight 是该 Action 的明示效果，不额外拆出一笔 GM Action 费用。
  - Glass Snake 的 Spitter（敌人 Action）：支付 1 Fear 引入 Spitter Die；Feature 明确允许玻璃蛇在该 GM Turn 获得第二次 Spotlight。该第二次 Spotlight 是 Feature 效果，不再额外支付通用 Fear。
  - Construct 的 Overload（Reaction）：标记 1 Stress 获得伤害加值，随后可再次获得 Spotlight；Feature 没有要求额外 Fear，因此不另收通用聚焦费用。
  - Chaos Skull 的 Siphon Magic（Action）：支付 1 Fear 发动攻击；成功后可立即再次获得 Spotlight。第二次 Spotlight 是该 Feature 的成功效果，不额外收取 Fear。
  - Shark 的 Blood in the Water（Reaction）：标记 1 Stress 后立即聚焦鲨鱼、移动并攻击；按 Feature 的完整效果处理，不另收 Fear。
  - Giant Beastmaster 的 Two as One（Passive）：巨人驯兽师被聚焦时，可同时聚焦一只受其控制的 Tier 1 动物；这是被动授予的额外 Spotlight。
  - Giant Beastmaster 的 Deadly Companion（Action）：召唤的动物立即获得 Spotlight；属于召唤 Feature 的效果。
  - Master Assassin 的 Strike as One（Action）：标记 1 Stress，聚焦数量等于其未标记 Stress 的其他刺客。
  - Jagged Knife Lieutenant 的 Tactician（Action）：标记 1 Stress，同时聚焦近距离内两名盟友。
  - Head Guard 的 Rally Guards（Action）：支付 2 Fear，聚焦警卫队长及最多 2d4 名盟友；2 Fear 是该 Feature 的总成本，不按人数重复收费。
  - 多种 Minion 的 Group Attack（Action）：支付 1 Fear，聚焦符合条件的同类杂兵并进行共享攻击；不按杂兵数量重复收费。
  - Failed Experiment 的 Lurching Lunge（Action）：标记 1 Stress，以额外 GM Action 聚焦失败实验体，卡面明确写明替代支付 Fear。
  - Skeleton Warrior 的 Won’t Stay Dead、Phase Change、环境 Surprise! 等，也在各自触发效果中直接授予 Spotlight。
- 需要特殊注意：
  - Slow / Slow Firing 只要求第一次 Spotlight 放置指示物、第二次 Spotlight 才执行行动；它本身不授予第二次 Spotlight。没有其他 Feature 授予时，按常规聚焦成本。
  - Ramp Up 等特性可能明确要求支付 Fear 才能首次聚焦该敌人；Cornered 等特性则可能允许标记 Stress 替代 Fear。
  - 若 Feature 明确写“照常花费 Fear”，按其要求支付；若 Feature 自身明示授予 Spotlight 而没有额外成本文字，按 Feature 效果处理，不追加通用 Fear。
- 规则区分：
  - Action / Reaction / Passive 是敌人 Feature 的三种类型。
  - Fear Feature 不是第四种类型，而是要求 GM 支付 Fear 的高影响效果标签；Action 或 Reaction 也可能带 Fear 成本。
  - Feature 自身成本与额外 GM Action / 打断玩家的成本只有在确实存在两笔独立费用时才分别支付。
- Runtime 处理：已新增 SPOTLIGHT_FEATURE_AUDIT.md，更新 GM_SPOTLIGHT_ADVERSARY_RUNTIME.md 与 GM_RUNTIME_FIELD_GUIDE.md 的费用区分；以上案例按 Feature 完整效果结算。
- Spotlight 次数限制：Feature 明确授予的每一次 Spotlight 仍计入目标敌人的 Relentless (X) 每 GM Turn 次数上限，除非该 Feature 明确写出例外；Fear 成本仍按 Feature 自身文本判断。
- 尚未完成：尚未逐条人工核对所有敌人和环境卡面。对未列入审计文件、且未明确写出费用覆盖关系的特殊 Feature，继续逐项核对，不把上述结论机械推广到所有未知卡面。
- 来源：中文版 HTML SRD 核心机制、运作一场游戏、敌人机制介绍、敌人数据与环境数据。详见 CHINESE_HTML_SRD_SOURCE_INDEX.md 与 SPOTLIGHT_FEATURE_AUDIT.md。

## DH-I-021｜中文版 1.3 的完整 Core Rulebook 尚未归档

- 状态：PARTIALLY_RESOLVED / FULL_RULEBOOK_NOT_ARCHIVED
- 用户约束：实际规则运行与术语以《匕首之心》中文版 1.3 为基准；用户说明中文资料分散在对应网站，没有整合好的 PDF。
- 已确认：中文版 HTML SRD 网站可按章节浏览、搜索正文并导出 Markdown。已建立 Systems/Daggerheart/CHINESE_HTML_SRD_SOURCE_INDEX.md，记录核心机制、运作一场游戏、敌人机制与敌人数据的页面级来源。
- 版本标记：USER_IDENTIFIED_CN_1_3。网站页面本身没有显示可独立验证的“1.3”版本号；按用户确认绑定，不把它写成网站元数据已独立证明。
- 影响：网站已公开章节可以直接进行逐页校准；完整 Core Rulebook 才有、网站未覆盖的规则书指导、示例或卡牌内容仍可能缺失。
- 处理：不再等待整合 PDF。以 HTML 页面为当前中文主源，SRD 2.0 仅辅助交叉检索；页面结论写入来源索引与运行手册。


## DH-I-022｜中文版 HTML SRD 的 GM Turn / Fear 支出运行定义

- 状态：SOURCE_CHECKED_CN_HTML / FEATURE_EDGE_CASES_OPEN
- 来源：
  - 核心机制：https://www.daggerheart.cn/SRD/core-mechanics/
  - 运作一场游戏：https://www.daggerheart.cn/SRD/running-a-game/
  - 敌人机制介绍：https://www.daggerheart.cn/SRD/adversaries-and-environments/adversary-mechanics/
- 已核实：
  - GM Turn 从 Spotlight 转移给 GM 时开始，到 Spotlight 回到玩家时结束。
  - GM 可在任何时候执行 GM Action；其频率与强度取决于故事类型、玩家行动与场景基调。
  - Fear Success：GM 获得 1 Fear 并执行 GM Action；Hope Failure：执行 GM Action；Fear Failure：GM 获得 1 Fear 并执行 GM Action。
  - Hope Success 主要展示世界对成功的反应；Critical Success 给予玩家额外机会或优势。
  - GM 花费 1 Fear 可以打断玩家夺取 Spotlight 并执行 GM Action、执行额外 GM Action、使用敌人/环境 Fear Feature，或为敌人掷骰添加 Experience。
  - GM Action 示例包含聚焦一个敌人；核心机制页说明可以额外消耗 Fear 聚焦更多敌人。
  - 敌人 Action 需要其获得聚焦；Reaction 在触发时生效，不要求敌人拥有 Spotlight；Passive 持续生效。
  - 敌人 Feature 消耗的 Stress 来自该敌人自身；Fear Feature 的 Fear 成本独立于此前支付的 Spotlight/其他行动成本。
  - 温和行动给予玩家回应窗口；强硬行动直接落实后果，玩家没有机会打断、改变或预见结果。
- Runtime 处理：已更新 GM_SPOTLIGHT_ADVERSARY_RUNTIME.md，并建立 CHINESE_HTML_SRD_SOURCE_INDEX.md。
- 尚未解决：个别 Spotlighting Feature 明确授予 Spotlight 时，其自身 Fear 成本是否覆盖额外 GM Action 成本；以及它与 Relentless 次数上限的具体交互。必须按具体中文版卡面逐项判断，不用统一假设覆盖所有案例。


## DH-I-023｜中文版 HTML SRD 的基础战斗结算流程

- 状态：SOURCE_CHECKED_CN_HTML / SPECIFIC_CARD_EXCEPTIONS_PENDING
- 来源：
  - 核心机制：https://www.daggerheart.cn/SRD/core-mechanics/
  - 装备规则：https://www.daggerheart.cn/SRD/core-mechanics/equipment/
  - 运作一场游戏：https://www.daggerheart.cn/SRD/running-a-game/
- 已核实并写入 GM_COMBAT_RESOLUTION_RUNTIME.md：
  - PC Reaction Roll 不产生 Hope / Fear、不触发额外 GM Action、不能使用 Help an Ally；Reaction Critical Success 可免除成功时应承受的效果，但不获得 Hope 或清除 Stress。
  - Enemy Action / Reaction Roll 使用 d20 对抗 Difficulty；GM 可花费 1 Fear 加入相关 Experience。Enemy Attack Roll 使用 d20 + ATK 对抗 PC Evasion。
  - 伤害阈值、伤害类型、Resistance / Immunity、Direct Damage、同时伤害来源、Armor Slot 降低伤害等级的顺序。
  - Armor Score 决定可用 Armor Slots；护甲基础阈值加角色等级；无甲 PC 的基础阈值；临时 Armor Score 的可用格失效。
  - Range 的抽象距离、PC / Enemy 移动差异、群体效果默认范围、视线与掩护。
  - Hidden / Restrained / Vulnerable 三种标准状态；Temporary 与 Special 状态的解除程序不同；敌人清除 Temporary 状态会消耗一次 Spotlight。
- 未决范围：特定武器、护甲、职业/领域卡、敌人或环境 Feature 对上述通则的覆盖，以具体卡面为准；不把通用结算流程覆盖到明确的特例上。


## DH-I-024｜休整、Countdown、死亡与升级的中文版 HTML SRD 校准

- 状态：SOURCE_CHECKED_CN_HTML / INTERRUPTED_REST_EDGE_CASE_OPEN
- 来源：
  - 核心机制：https://www.daggerheart.cn/SRD/core-mechanics/
  - 运作一场游戏：https://www.daggerheart.cn/SRD/running-a-game/
- 已核实并写入 CORE_RULES_RUNTIME.md：
  - Short Rest / Long Rest 的时长、PC 收益、每名 PC 两项休整行动、Loadout / Vault 免费调整、刷新与持续效果结束。
  - 连续三次 Short Rest 后，下次必须 Long Rest。
  - Short Rest 的 GM Fear 收入为 1d4；Long Rest 为 1d4 + PC 数量，并且 GM 可以推进其选择的一个 Long-term Countdown。
  - Campaign 开始时 GM Fear 初始值等于 PC 数量；Fear 上限 12，跨 Session 保留。
  - Standard / Dynamic / Progress / Consequence / Long-term Countdown 的公开通用定义及动态推进表；Loop / Increasing / Decreasing / Linked 虽出现在部分卡面或候选资料中，但其通用定义未在当前公开中文核心机制页完整呈现，单独登记待核。
  - Long Rest 的长期项目行动：需 GM 同意；项目复杂度、工具可用性与故事影响决定起始值；简单项目通常自动推进，复杂项目通常掷骰。
  - Death Move 三种选择及 Scar / Hope Slot 的后果。
  - Level-up 的四个步骤、Tier Achievement、两项 Advancement、Damage Threshold +1 与额外 Domain Card。
  - GM 运作 NPC 的基础要求：姓名、描述、动机；战斗盟友通常不需要完整 Stat Block，PC 利用其帮助时获得 Advantage。
- Runtime 文件：
  - CORE_RULES_RUNTIME.md
  - COUNTDOWN_AND_PROJECT_RUNTIME.md
  - SESSION_STATE_LEDGER.md
  - GM_SKILL.md
- 未决边界：中断休息时 GM Fear 收入、Long-term Countdown 后果与连续短休计数仍未被公开文本说明，继续按 DH-I-019 要求 Campaign Binding 桌面裁定。
- 版本说明：网站页面未独立标注“1.3”；当前按用户指定版本绑定。完整 Core Rulebook 未归档的内容仍不声称已核验。


## DH-I-025｜Loop / Increasing / Decreasing / Linked Countdown 的中文版通用定义缺口

- 状态：OPEN / CHINESE_CORE_RULEBOOK_SOURCE_REQUIRED
- 已确认的公开中文来源：
  - 核心机制页明确说明：普通 Countdown (n) 是标准倒计时，每次 PC Action Roll 推进。
  - Progress Countdown / Consequence Countdown 属于 Dynamic Countdown，按动作掷骰结果表推进。
  - Long-term Countdown 在休息而非 Action Roll 后推进；Long Rest 结束时 GM 可以推进一个由其选择的 Long-term Countdown。
- 缺口：当前可访问的中文版 HTML SRD 核心机制页没有完整给出 Loop、Increasing、Decreasing、Linked Countdown 的通用定义。敌人 / 环境卡面确实使用了这些标签，但卡面样例不足以证明所有标签的通用重置、递增或联动语义。
- 风险：若直接把候选英文 SRD 2.0 或第三方结构化数据的通用解释当成中文版 1.3 规则，可能在 Loop 重置时机、Increasing / Decreasing 上限变化、Linked 双向推进等边界上产生版本混用。
- 当前处理：
  - 保留中文卡面明确写出的启动条件、推进触发器、触发效果、取消条件与额外调整。
  - 对 Loop / Increasing / Decreasing / Linked 的通用语义标记为 VERSION_UNRESOLVED；不据此擅自推断重置数值、递增方向或联动顺序。
  - 对标准 Countdown、Dynamic Countdown、Long-term Countdown 继续按中文版公开核心机制页执行。
  - 等取得可核验的中文版 1.3 Core Rulebook 相关章节或官方补充说明后，再关闭此问题。
- 运行文件：[COUNTDOWN_AND_PROJECT_RUNTIME.md](../COUNTDOWN_AND_PROJECT_RUNTIME.md)、[FEATURE_COUNTDOWN_AUDIT.md](../FEATURE_COUNTDOWN_AUDIT.md)。
- 来源：中文版核心机制页 https://www.daggerheart.cn/SRD/core-mechanics/ 的“倒计时”与“休整”章节；当前页面公开了 Standard / Dynamic / Long-term 的定义，但未提供上述高级标签的完整通用定义。

## DH-I-026｜Phase Change 的旧状态继承规则

- 状态：OPEN / CHINESE_CORE_RULEBOOK_SOURCE_REQUIRED
- 现象：多张敌人卡将 Phase Change 标为 Reaction，写明在特定 HP / Defeated / 身份揭露事件后“替换”为另一 Stat Block，并立即聚焦新敌人；但卡面没有统一说明旧实体的 Stress、Conditions、Tokens、Countdown、位置与场景次数如何继承。
- 与 Evolution 的区别：敌人机制页单独定义 Evolution，并明确同一敌人的 Evolution 每场景不能触发超过一次。Phase Change 在具体卡面中标为 Reaction，不得自动套用 Evolution 的限制或清除规则。
- 处理：新旧 Stat Block、替换事件和立即 Spotlight 分开记录；只按卡面明示迁移状态。未说明的继承范围保留待裁定，不静默全清或全继承。
- 运行文件：[ADVERSARY_STATE_LIFECYCLE_AUDIT.md](../ADVERSARY_STATE_LIFECYCLE_AUDIT.md)。

## DH-I-027｜反射伤害的类型与 Direct Damage 属性

- 状态：OPEN / CARD_TEXT_INCOMPLETE
- 现象：Minor Chaos Elemental / Magical Reflection 与 Atototl / Archer’s Bane 的中文卡面描述反射伤害，但没有明确标注伤害类型，也没有写 Direct Damage。
- 处理：必须建立反向伤害结果并重新检查受害者防护；不得仅因其为“反射伤害”就自动认定为 Direct Damage，也不得擅自决定继承原攻击伤害类型。缺失信息保留待核。
- 运行文件：[ADVERSARY_STATE_LIFECYCLE_AUDIT.md](../ADVERSARY_STATE_LIFECYCLE_AUDIT.md)。

## DH-I-028｜HP 标记触发 Reaction 的逐点频率

- 状态：PARTIALLY_RESOLVED / CARD_TEXT_SPECIFIC
- 现象：Phoenix / Fireseed 明确“每标记 1 HP”召唤一个 Minor Fire Elemental，触发频率按实际 HP 标记数量计算。其他卡面若仅写“当敌人标记 HP 时”，措辞不一定表达逐个 HP 标记分别触发。
- 处理：Fireseed 按每 1 HP 标记逐次触发；其他 Reaction 必须按原卡面措辞逐项判断，不将 Fireseed 的逐点频率推广到所有 HP-triggered Feature。
- 运行文件：[ADVERSARY_STATE_LIFECYCLE_AUDIT.md](../ADVERSARY_STATE_LIFECYCLE_AUDIT.md)。

## DH-I-029｜复归后每场景 Feature 使用次数

- 状态：OPEN / CARD_TEXT_SPECIFIC
- 现象：Spellbound Armor / Clatter & Recombobulate 明确每场景一次；Skeleton Warrior / Won’t Stay Dead、Phantom / Lingering Haunt 等复归效果并未在卡面使用同样的每场景次数限制。
- 处理：按每张卡的明文次数限制追踪；复归本身不自动重置已经消费的场景次数。没有明示限制的卡面不得套用其他卡的次数限制，也不得仅凭复归假设可无限触发。
- 运行文件：[ADVERSARY_STATE_LIFECYCLE_AUDIT.md](../ADVERSARY_STATE_LIFECYCLE_AUDIT.md)。

## DH-I-030｜Minion (X) 的额外击败目标尚未接入 Roll Adapter

- 状态：RUNTIME_ADAPTER_GAP / GM_SIDE_RESOLUTION_REQUIRED
- 规则来源：中文版敌人机制页与敌人数据页；Giant Rat、Sellsword、Skeleton Dredge、Viper、Darkweave Crawler 等卡面。
- 规则本身明确：Minion 受到任何伤害即被击败；PC 每对该 Minion 造成 X 点伤害，可额外击败一个位于攻击范围内且该次攻击本可命中的 Minion。
- 当前实现边界：Roll Adapter 可通过单体 HP / 阈值数据处理普通 Minion 的单体击败，但没有自动选择并应用 Minion (X) 的额外合法目标。它也不掌握攻击范围内完整敌人集合，因此不能安全地自行推断目标。
- 处理：GM 必须根据场景位置和本次攻击的有效目标范围选择额外目标，并将每个额外击败作为同一攻击结果的状态变化更新。不得把额外击败数按场上总人数自动扣除，也不得声称 Adapter 已自动结算。
- 相关运行文件：[GM_COMBAT_RESOLUTION_RUNTIME.md](../GM_COMBAT_RESOLUTION_RUNTIME.md)、[ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md](../ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md)。
