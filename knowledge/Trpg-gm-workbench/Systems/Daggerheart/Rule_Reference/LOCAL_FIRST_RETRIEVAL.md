# Daggerheart｜本地优先检索协议

> 运行基准：用户指定的《匕首之心》中文版 1.3；默认 Core Set，Hope & Fear 扩展关闭。
> 目标：常见行动快速命中本地规则；只有例外和缺口才展开完整来源。

## 1. 新 Campaign / 规则版本变化时

仅在新 Campaign 初始化、规则版本变化或来源冲突时，核对：
- 根目录 `VERSION_BINDING.md`；
- `CHINESE_HTML_SRD_SOURCE_INDEX.md`；
- 当前 Campaign 的 `SYSTEM_BINDING.md`（若该 Campaign 使用独立文件）。

同一 Campaign 的普通行动不重复读取这些总入口。已确认的版本与扩展范围沿用当前 Campaign Binding。

## 2. 每次行动的检索顺序

1. 先查 `ACTION_QUICK_INDEX.md`，匹配玩家行动意图。
2. 若属于索引覆盖的常见行动，直接按其规则摘要和 Rule ID 路由；不重读整份规则手册。
3. 只有涉及例外、卡牌特性、敌人专属机制、版本争议或索引未覆盖字段时，才读取 `CORE_RULES_RUNTIME.md` 对应 Rule ID / 对应卡面。
4. 数值、武器、护甲、敌人、环境或领域卡数据，按需查对应 Markdown Index 或 `Reference_Data/Core_Set/` JSON。
5. 只有本地资料缺失、版本冲突、勘误可能改变结论或用户明确要求研究时，才定向回查中文 HTML SRD / 官方来源。

## 3. 常用入口

- Action / Attack / Unarmed Attack / Movement / Reaction：`ACTION_QUICK_INDEX.md`。
- Action Roll、Hope/Fear、GM Move：`CORE_RULES_RUNTIME.md` 对应 DH-ACTION / DH-HOPE-FEAR / DH-GM-MOVE。
- 伤害、阈值、Armor、Range、Conditions：DH-DAMAGE / DH-RANGE / DH-CONDITION。
- Adversary / Environment：`ADVERSARY_INDEX.md`、`ENVIRONMENT_INDEX.md` 与对应 JSON；专属特性以绑定版本卡面为准。
- Domain Cards、武器、护甲、物品：对应 Markdown Index 与 Core_Set JSON。
- 休息、Countdown、Death、成长：对应 Rule ID 和专门运行文件。
- 版本差异与未解决边界：`VERSION_BINDING.md`、`SOURCE_REGISTER.md`、`RULE_ISSUES.md`。

## 4. 版本与来源权威

中文版 1.3 是实际运行基准。公开 Workbench 中部分结构化规则数据来自官方 SRD 2.0 Core 子集，属于本地辅助资料，不代表完整 Core Rulebook 已归档，也不自动覆盖中文版 1.3。

- 已核对的中文 HTML 页面文本优先于英文 SRD 2.0 辅助资料。
- 不以英文术语覆盖中文版 1.3 已确认的译名。
- 网站未覆盖、页面歧义或具体卡面未核对的机制标记 DISPUTED / VERSION_UNRESOLVED。
- 不为填补缺口自行猜测或引入其他 TRPG 的相似机制。
- Hope & Fear 扩展默认不加载；Mixed_Version 与 Optional_Procedures 不得自动载入。

## 5. 什么时候联网

仅在以下情况定向回查：
- 本地 Rule ID 未覆盖；
- 用户指定版本与本地资料出现差异；
- 官方勘误或版本变化可能改变结论；
- 数据疑似抽取错误；
- 特定卡牌、敌人、环境的触发条件、成本或例外无法确认；
- 用户明确要求寻找新资料或最新更新。

常规主持不重复搜索网页。已核验结论写回本地运行手册、数据索引或 RULE_ISSUES。

## 6. 版权与来源边界

SRD 2.0 Public Game Content 可按 DPCGL 条件整理；商业规则书非 SRD 正文、Campaign Frame 全文、地图、艺术与付费工具不得因放入私人仓库就视为可自由复制。用户提供合法材料时，可按其授权范围建立私人检索摘要、页码索引与 Rule ID 映射。
