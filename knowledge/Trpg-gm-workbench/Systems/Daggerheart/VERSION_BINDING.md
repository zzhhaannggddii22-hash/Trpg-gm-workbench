# Daggerheart｜版本绑定与规则权威

> 当前 Campaign 运行基准：用户指定的《匕首之心》中文版 1.3。
> 默认规则集：Core Set。
> 默认扩展范围：CORE_ONLY。
> 状态：USER_BASELINE_SELECTED / HTML_SOURCE_INDEXED / FULL_RULEBOOK_NOT_ARCHIVED。

## 运行摘编

用户绑定中文版 1.3 Core Set，默认 CORE_ONLY。权威为当前 Campaign 采用的中文原文、卡面与适用勘误。本地已核验资料可复用，英文 SRD 2.0 只辅助定位与比对。公开中文 HTML 暂未覆盖的内容保留缺口。

## 1. 绑定结论

本工程后续实际主持与规则裁定，以用户指定的**中文版 1.3**为准。中文术语、规则表达和卡牌名称优先沿用该版本，不再默认以英文 SRD 2.0 的措辞覆盖中文基准。

当前私人档案与公开 Workbench 的资料盘点结果：
- 已保存中文版 HTML SRD 入口：https://www.daggerheart.cn/SRD/；网站以分散 HTML 章节提供公开规则，支持正文搜索与 Markdown 导出。
- 已建立页面级索引：CHINESE_HTML_SRD_SOURCE_INDEX.md，覆盖核心机制、运作一场游戏、敌人机制和敌人数据。
- 已保存官方英文 SRD 2.0 及其结构化 Core / Hope & Fear 数据。
- 已保存官方 Core Errata 的来源和抽样核对记录。
- **尚未找到整合 PDF 或完整 Core Rulebook 原件。** 这不再作为继续校准的前置条件：用户确认中文版 1.3 资料分散在网站，当前按 HTML 页面逐章核对。
- 网站页面标注为公开 SRD，抓取页面未显示可独立验证的“1.3”版本号；“对应中文版 1.3”按用户确认绑定，并在来源索引中标注 USER_IDENTIFIED_CN_1_3。
- 私人档案的 PRIVATE_SOURCE_INTAKE.md 与 SOURCE_REGISTER.md 均记录：截至 2026-11-28，未收到用户提供的完整 Core Rulebook 原始文件。

因此，“中文版 1.3”是用户明确指定的运行基准；中文版 HTML SRD 是当前主要校准材料，按页面和章节逐项核对。英文 SRD 2.0 资料仍是辅助交叉检索材料，不应覆盖中文页面文本。没有 PDF 不妨碍对网站已公开章节进行逐项校准，但网站未覆盖的完整规则书内容仍保持缺口状态。

## 2. 规则来源优先级

1. 当前 Campaign 明确绑定的中文版 1.3 规则文本、角色卡和卡牌文本。
2. 与该版本适用的官方勘误；若勘误与中文版 1.3 文本存在版本/翻译差异，先登记差异，不静默覆盖。
3. 本地已确认与中文版 1.3 一致的运行摘要、规则索引和结构化数据。
4. 官方英文 SRD 2.0：用于补充定位、理解和交叉核验；不能自动覆盖中文版 1.3。
5. 中文社区 SRD、Role Initiative、灰机 Wiki 与社区文章：用于检索、术语比较和发现问题，不作为冲突时的最终裁判。
6. GM 推论与桌面适配：必须明确标记，不能伪装成官方规则。

## 3. 现有资料的使用状态

| 资料 | 当前用途 | 版本状态 |
|---|---|---|
| CORE_RULES_RUNTIME.md | 高频规则运行摘要 | 已按中文版 HTML SRD 校准主要公开规则；未覆盖的完整规则书内容保留缺口 |
| GM_RUNTIME_FIELD_GUIDE.md | Hope/Fear、GM Move、Spotlight 运行参考 | 已按中文版 HTML SRD 校准主要主持流程；具体卡面例外仍逐项核对 |
| GM_SKILL.md | 主持原则与叙事方法 | 可沿用通用主持原则；规则细节受版本绑定约束 |
| GM_SPOTLIGHT_ADVERSARY_RUNTIME.md | Spotlight / GM Turn / 敌人特性运行流程 | 已按中文版 HTML SRD 核对 GM Turn 边界、GM Action、Fear 支出用途及 Feature 路由；特定 Feature 的覆盖/叠加仍逐项核对 |
| GM_COMBAT_RESOLUTION_RUNTIME.md | Reaction / Damage / Armor / Range / Conditions 战斗结算 | 已按中文版 HTML SRD 核对基础结算顺序、PC/敌人掷骰差异、护甲、范围移动与标准状态；特定卡牌效果仍逐项核对 |
| COUNTDOWN_AND_PROJECT_RUNTIME.md | 标准/动态/长期倒计时与长期项目 | 已按中文版 HTML SRD 校准倒计时类型、推进时机与项目推进；特性专属触发按卡面处理 |
| SPOTLIGHT_FEATURE_AUDIT.md | Feature 授予 Spotlight 与额外 GM Action 费用 | 已核对代表性敌人/环境卡面；尚未穷尽全部 Feature |
| SESSION_STATE_LEDGER.md | 角色、资源、休整、倒计时与死亡/升级状态 | 已增加休整、倒计时、升级与死亡所需状态字段 |
| Reference_Data/Core_Set/*.json | 角色、卡牌、敌人、环境与装备检索候选 | 来自 SRD 2.0 Core 子集；不得假定所有条目均与中文版 1.3 完全一致 |
| GLOSSARY.md | 中英检索键与当前工作译名 | 待与中文版 1.3 术语逐项统一 |

## 4. 版本冲突处理

遇到规则差异时，记录：
- Rule ID；
- 中文版 1.3 的原文位置（章节/页码/卡牌）；
- 对照来源及版本；
- 差异类型：翻译差异、版本更新、SRD 摘录差异、勘误或本地数据错误；
- 对当前结算的影响；
- 当前采用的临时处理。

未核实前使用 VERSION_UNRESOLVED 或 DISPUTED。若差异影响行动成本、行动次数、触发时机、伤害或角色生死，暂停该项推断并优先核对来源；不得因为 SRD 2.0 有明确文字就直接替代中文版 1.3。

## 5. 本地优先原则

日常主持不重复搜索网页：
1. 先读取本文件和 Campaign SYSTEM_BINDING.md。
2. 按 Rule ID 查本地运行手册。
3. 查本地索引和结构化数据。
4. 只有缺项、冲突、版本变化或用户提出质疑时，才定向回查。
5. 核验结论写回本地资料，后续直接复用。

## 6. 后续补齐条件

对网站已公开的中文版规则章节，直接按 HTML 页面建立来源定位并完成校准；对网站未覆盖、但完整 Core Rulebook 才有的材料，若用户之后提供可读取的原始文件/章节材料：
- 保留原件及其版本信息；
- 建立章节、页码、卡牌到 Rule ID 的定位索引；
- 优先继续核对网站已公开章节中尚未穷尽的具体 Adversary / Environment / Domain / Equipment 卡面与规则例外；
- 对公开网站未覆盖的完整 Core Rulebook 主持指导、示例和卡牌资料，取得可读取原件后再补齐；
- 只将完成同版核对的条目标记为 SOURCE_CHECKED_CN_HTML / USER_IDENTIFIED_CN_1_3，并保留网站版本标识缺失这一限制。

在完整 Core Rulebook 尚未归档前，本工程可以继续依据网站已公开章节完善主持流程和本地检索结构；网站未覆盖的规则书内容仍保留缺口，不得宣称所有机制已通过中文版 1.3 的逐条验收。
