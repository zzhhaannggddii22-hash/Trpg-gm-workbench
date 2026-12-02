# Daggerheart｜本地优先检索协议

> 运行基准：用户指定的《匕首之心》中文版 1.3；默认 Core Set，Hope & Fear 扩展关闭。
> 首先读取根目录 VERSION_BINDING.md。

## 1. 版本与裁定权威

中文版 1.3 是用户指定的实际运行基准。公开 Workbench 当前保存的规则摘要与结构化数据主要来自官方 SRD 2.0 的 Core 子集；它们是本地辅助资料，不代表已逐条通过中文版 1.3 核验。

当前中文主源是分散的 HTML SRD 页面，页面级定位与核对结论见 CHINESE_HTML_SRD_SOURCE_INDEX.md。完整 Core Rulebook 尚未归档；这不妨碍校准网站已公开的章节。因此：
- 已核对的中文 HTML 页面文本优先于英文 SRD 2.0 辅助资料；
- 不以英文术语覆盖中文版 1.3 已确认的译名；
- 对网站未覆盖、页面存在歧义或具体卡面尚未核对的行动成本、Spotlight 时机、敌人行动次数、特性效果、伤害或生死相关缺口，标记 DISPUTED / VERSION_UNRESOLVED；
- 不为填补缺口自行猜测或引入其他 TRPG 的相似机制。

## 2. 日常检索顺序

1. 读取根目录 VERSION_BINDING.md、CHINESE_HTML_SRD_SOURCE_INDEX.md 与当前 Campaign 的 SYSTEM_BINDING.md。
2. 按 Rule ID 查 CORE_RULE_INDEX.md。
3. 阅读 CORE_RULES_RUNTIME.md 对应规则步骤，并留意其 SRD 2.0 来源警示。
4. Spotlight / GM Turn / Adversary Feature 查根目录 GM_SPOTLIGHT_ADVERSARY_RUNTIME.md。
5. 数值和完整条目查 LOOKUP_TABLES.md、Markdown Index 与 Reference_Data/Core_Set/ JSON。
6. 需要确认具体中文译名或卡牌文本时，先查 CHINESE_HTML_SRD_SOURCE_INDEX.md，再定位对应 HTML 章节或具体敌人/环境卡面；若网站没有该条目、文本歧义或版本信息不明，明确报告缺口，不假装已经核对。
7. Hope & Fear 扩展默认不加载；Mixed_Version 与 Optional_Procedures 不得自动载入。

## 3. 各类问题的本地入口

- Action Roll、Hope/Fear、GM Move、Spotlight：CORE_RULES_RUNTIME.md、GM_RUNTIME_FIELD_GUIDE.md、GM_SPOTLIGHT_ADVERSARY_RUNTIME.md。
- Adversary / Environment：ADVERSARY_INDEX.md、ENVIRONMENT_INDEX.md 与对应 JSON；实际特性以绑定版本的 HTML 卡面为准，Spotlight 与 Feature 费用边界见 CHINESE_HTML_SRD_SOURCE_INDEX.md 和 RULE_ISSUES.md。
- 伤害、Armor、Reaction、Range、Conditions：CORE_RULES_RUNTIME.md 对应 Rule ID。
- Domain Cards、武器、护甲、物品：对应 Markdown Index 与 Core_Set JSON。
- 休息、Countdown、Death、成长：CORE_RULES_RUNTIME.md 与专门运行文件。
- 版本差异和未解决边界：VERSION_BINDING.md、SOURCE_REGISTER.md、RULE_ISSUES.md。

## 4. 什么时候联网

仅在以下情况定向回查：
- 本地 Rule ID 未覆盖；
- 用户指定版本与本地资料出现差异；
- 官方勘误或版本变化可能改变结论；
- 数据疑似抽取错误；
- 特定卡牌、敌人、环境的触发条件、成本或例外无法确认；
- 用户明确要求寻找新资料或最新更新。

常规主持不重复搜索网页。已核验结论写回本地资料，之后优先复用。单纯因为后果严重，不自动重复联网；先检查本地规则是否覆盖输入、结算顺序和例外。

## 5. 版权与来源边界

SRD 2.0 Public Game Content 可按 DPCGL 条件整理；商业规则书非 SRD 正文、Campaign Frame 全文、地图、艺术与付费工具不得因放入私人仓库就视为可自由复制。用户提供合法材料时，可按其授权范围建立私人检索摘要、页码索引与 Rule ID 映射。
