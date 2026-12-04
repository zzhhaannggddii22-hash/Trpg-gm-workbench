# 《匕首心》规则项目

> system_id: `daggerheart`  
> 标识：Daggerheart™ Compatible（非官方个人研究工作台）  
> 运行规则基准：用户指定的《匕首之心》中文版 1.3（以分散的中文版 HTML SRD 页面为当前主源）  
> 公开参考：Official Daggerheart SRD v2.0（2026-08-25；混合收录 Core Set 与 Hope & Fear 内容）  
> 状态：active（ACTIVE_WITH_LIMITS；允许在已核实的规则与 Runtime 能力范围内运行中文版 1.3 / Core Set；完整 Core Rulebook 未归档、中文 HTML SRD 未覆盖内容仍待核验；Core 参考执行器 109 项、Roll Adapter 83 项、Chat Runtime CLI 9 项历史专项测试通过；普通检定默认走 GM 快速路径，Python Runtime 仅用于明确的例外结算；当前对话维护 Quick Resource State，Campaign 文件保存跨会话检查点；Short / Long Rest、Stress / Vulnerable、Death Move 与中断休息裁定入口已实现；一般 Conditions、Countdown 与敌人特性调度仍未由 Runtime 自动实现；真实短场景仍需继续验证）

本目录是《匕首心》系统级规则资料的唯一入口。与 Triangle Agency、Cairn、Blades in the Dark 完全隔离。当前已开放正式 Campaign 运行，默认规则集为基础版 Core Set，正式运行版本以各 Campaign 明确绑定的中文版 1.3 为准。`active` 仅表示可在已核实的规则与 Runtime 能力范围内正式运行，不代表完整 Core Rulebook 已归档或所有机制均已实现。遇到来源未覆盖、版本无法确认或 Runtime 未实现的机制，必须按本目录规则缺口处理：只暂停受影响的裁定，继续不依赖该缺口的互动；不得以其他系统规则或即兴机制填补。Core Set 自带 Hope / Fear 基础资源机制；默认关闭的是名为 Hope & Fear 的扩展内容，不关闭基础 Hope / Fear。

## 正式运行范围与已知限制

- **接入状态：** `active`；就绪级别 `ACTIVE_WITH_LIMITS`。允许正式 Campaign 绑定并运行 Daggerheart Core Set / Campaign 指定的中文版 1.3。
- **默认边界：** Hope & Fear 扩展关闭；只有 Campaign 明确启用才可加载扩展内容。
- **已具备的运行能力：** 正式角色卡静态绑定、Campaign Runtime 状态所有权、Duality / Action / Attack / Spellcast / Reaction 等已实现投掷路径、PC / Adversary 攻防伤害链路，以及已实现的休整、Stress、Vulnerable、Death Move 处理；具体以 Runtime 协议和当前代码为准。
- **未实现或未完成自动调度：** 一般 Conditions、Countdown、Adversary Stress 与卡面 Feature 的专属调度、Evolution / Phase Change / Minion / Horde 等特定生命周期仍由 GM 按中文版 1.3 原文和卡面人工裁定与维护；凡涉及 Runtime 所有资源，仍必须经 Runtime 操作提交。
- **来源缺口：** 完整 Core Rulebook 尚未归档；中文 HTML SRD 未覆盖的规则主题仍属待核验范围。SRD 2.0 仅作交叉参考，不得自动覆盖中文版 1.3。
- **运行原则：** 具体行动依赖未核实原文、未实现机制或存在版本冲突时，将该项标为 UNKNOWN / BLOCKED，只冻结依赖该项的裁定；其他已具备依据的互动可以继续。不得把测试通过等同于所有规则完整，也不得把本次正式接入解释为全系统无缺口验收。

## 规则版本与范围

- **默认规则集：Daggerheart Core Set。** 核心角色选项、九大领域、核心装备、敌人/环境和核心 GM 规则属于默认范围。
- **公开检索基准：官方 SRD v2.0（2026-08-25）。** 官方将 SRD 2.0 纳入 DPCGL 2.0 Public Game Content，但它同时收录 Core Set 与 Hope & Fear 内容；不能将整个 SRD 直接视作纯基础版。当前结构化数据是 SRD 2.0 的 Core Set 子集，不等同于完整 Core Rulebook：九件 Tier 3 魔法武器被第三方索引标为 Core Rulebook 专有条目、未列入 SRD 2.0 表，待取得合法 Core Rulebook 来源后再核验，不视为已从 Core Set 删除。
- **扩展默认关闭：Hope & Fear。** 四个新职业、Dread Domain、转化、扩展种族/社群/装备/敌人/环境均单独存放。只有用户明确启用或 Campaign Binding 指定时才加载。
- **混合章节隔离。** SRD 2.0 的 Character Creation、Classes、Domains 章节列出 Core 与扩展选项，整段单独存档；默认 Core 数据库不加载它们。
- **可选战役程序隔离。** Supplemental Campaign Mechanics 单独保存，不默认纳入常规流程。
- 条目来源无法区分时标记 `VERSION_UNRESOLVED`，不擅自进入默认运行。
- SRD 2.0 对基础规则的措辞修订不得自动覆盖中文版 1.3；先确认版本适用性与差异，再记录是否采纳。

## 权威来源与中文资料

1. **当前运行权威**：用户指定的中文版 1.3。当前资料分散在中文版 HTML SRD 网站，按章节页面逐项核对；完整 Core Rulebook 尚未归档，网站未覆盖的内容仍保留缺口。官方 Core Rulebook / Core Errata 用于版本和差异交叉核验。
2. **公开规则参考**：[官方 SRD 2.0](https://www.daggerheart.com/srd/)。它属于 DPCGL 2.0 明确列出的 Public Game Content，可按许可条件使用。
3. **官方辅助材料**：[官方 Downloads](https://www.daggerheart.com/downloads/)，其中 Core 与 Hope & Fear 的角色卡、卡牌、GM Guide、地图材料和勘误分栏。
4. **中文主源**：[匕首之心 HTML SRD](https://www.daggerheart.cn/SRD/)，用于中文阅读、正文搜索和页面 Markdown 导出；按页面与章节进行校准，不等待整合 PDF。版本识别按用户确认绑定，网站未覆盖的内容继续标记缺口。
5. **中文主持研究**：[Role Initiative｜匕首之心](https://ttrpg.shinkan42.cn/rule/dagger_heart/)，用于机制解释、角色创建、战斗、敌人与主持方法研究；不替代官方原文。
6. **官方简体中文版**：核心规则书与《希望与恐惧》中文版项目已完成众筹；众筹项目页曾公布预计 2027 年 6 月交付；但官方 2026-07-30 的 Daggerheart Next 更新将简体中文版 Core Set 与 Hope & Fear 标为 Q4 2026。两个公开时间点不一致，当前应视为待确认的出版计划，不以任一日期保证实际到货。交付前不将未取得的中文版作为规则来源。

来源、许可和版本详情见 [SOURCE_REGISTER.md](./Rule_Reference/SOURCE_REGISTER.md) 与 [数据许可说明](./Reference_Data/LICENSE_AND_ATTRIBUTION.md)。

## 快速入口

- [骰子结果展示模板](./Templates/DAGGERHEART_DICE_RESULT_CARD_TEMPLATE.md)：系统级骰子、伤害、敌方攻击与资源结果卡唯一展示模板；测试和正式跑团均必须使用。
- [常用行动快速检索](./Rule_Reference/ACTION_QUICK_INDEX.md)：徒手攻击、武器攻击、移动、施法、反应、伤害等高频行动的快速规则入口。
- [骰子结果模板与 Runtime 验证记录 Run 01](./Testing/DICE_RESULT_CARD_TEMPLATE_RUN_01.md)：Duality 五类结果、Attack→Damage、Adversary d20、真实战役状态只读探测、隔离事务与并发冲突验证。
- [Daggerheart 人物卡展示标准](./Templates/CHARACTER_CARD_DISPLAY_STANDARD.md)：PC / PC 级 L3 NPC 的系统专属展示规范、固定布局与验收要求。
- [PC / PC 级 L3 NPC 可复用渲染模板](./Templates/DAGGERHEART_PC_L3NPC_CARD_TEMPLATE.md)：人物卡 DIL 组件结构、数据契约与渲染骨架。展示人物卡时必须同时读取本标准与此模板。

- [规则检阅协议](./Rule_Reference/README.md)：来源优先级、规则分类、缺口处理。
- [核心规则索引](./Rule_Reference/CORE_RULE_INDEX.md)：Rule Area 与 Rule ID 导航。
- [Countdown 与长期项目运行程序](./Rule_Reference/COUNTDOWN_AND_PROJECT_RUNTIME.md)：Standard / Dynamic / Long-term Countdown、Work on a Project 与休息期间的世界推进。
- [核心规则运行手册](./Rule_Reference/CORE_RULES_RUNTIME.md)：已规范化的高频核心机制，可按触发直接调用。
- [通用 TRPG Python Runtime 使用原则](../../GM_Training/16_GENERIC_TRPG_RUNTIME_EXECUTION_ARCHITECTURE.md)：Python 加载、复杂检定、随机数与状态处理的轻量可选实践；Daggerheart 保留独立 Runtime。
- [投掷 Runtime 流程规范](./Runtime/ROLL_RUNTIME_SPEC.md)：Action / Reaction / Attack / Spellcast 等投掷的调用流程、UI 契约、资源事务与验收矩阵。
- [Runtime 加固与剩余缺口（2026-12-02）](./Runtime/RUNTIME_HARDENING_2026-12-02.md)：多目标伤害、武器绑定、Stress / Death Move / Rest 状态闭环、事件回传、快照限长及剩余边界。
- [Roll Adapter 实现](./Runtime/roll_runtime.py)：可执行的投掷流程组件，输出 UI-ready 结果数据。
- [Chat Runtime 调用协议](./Runtime/CHAT_RUNTIME_CALL_PROTOCOL.md)：自然语言 / 快捷入口如何稳定调用、确认、恢复、提交和呈现玩家安全结果。
- [本地 Python Runtime 执行规范](./Runtime/LOCAL_PYTHON_RUNTIME_EXECUTION.md)：每个新 Python 环境加载两个 Runtime 文件一次，直接调用 process_request；活动状态传递与存档检查点规则。
- [Roll Adapter 自动测试](../../tests/test_daggerheart_roll_runtime.py)：28 项专项自动化回归。
- [Roll Adapter 自动执行记录 Run 01](./Testing/ROLL_RUNTIME_ADAPTER_RUN_01.md)：初版 28 项测试。
- [Roll Adapter 自动执行记录 Run 02](./Testing/ROLL_RUNTIME_ADAPTER_RUN_02.md)：47/47 投掷与伤害 Runtime 测试、109/109 规则 Oracle 测试。
- [Roll Adapter 自动执行记录 Run 03](./Testing/ROLL_RUNTIME_ADAPTER_RUN_03.md)：54/54 投掷、伤害、快照恢复与玩家投影测试、109/109 规则 Oracle 测试。
- [Roll Adapter 自动执行记录 Run 04](./Testing/ROLL_RUNTIME_ADAPTER_RUN_04.md)：57/57 投掷、伤害、快照、玩家投影与宿主事件映射测试、109/109 规则 Oracle 测试。
- [Roll Adapter 自动执行记录 Run 05](./Testing/ROLL_RUNTIME_ADAPTER_RUN_05.md)：61/61 规则、伤害、投影、宿主事件、资源安全快照与隔离测试、109/109 规则 Oracle 测试。
- [Roll Adapter 自动执行记录 Run 06](./Testing/ROLL_RUNTIME_ADAPTER_RUN_06.md)：63/63 规则、伤害、投影、宿主事件、资源安全快照与 Help/Disadvantage 抵消测试、109/109 规则 Oracle 测试。
- [Roll Adapter 自动执行记录 Run 07](./Testing/ROLL_RUNTIME_ADAPTER_RUN_07.md)：64/64 规则、伤害、投影、宿主事件、资源安全快照、Help 抵消与 Armor Slot 限制测试、109/109 规则 Oracle 测试。
- [Roll Adapter 自动执行记录 Run 08](./Testing/ROLL_RUNTIME_ADAPTER_RUN_08.md)：66/66 规则、伤害、投影、宿主事件、资源安全快照、Help 抵消与 Armor 特性覆盖测试、109/109 规则 Oracle 测试。
- [Roll Adapter 自动执行记录 Run 09](./Testing/ROLL_RUNTIME_ADAPTER_RUN_09.md)：72/72 PC / Adversary 投掷、伤害、投影、宿主事件与状态恢复测试、109/109 规则 Oracle 测试。
- [Roll Adapter 自动执行记录 Run 10](./Testing/ROLL_RUNTIME_ADAPTER_RUN_10.md)：74/74 PC / Adversary 投掷、伤害、投影、宿主事件、状态恢复与快捷入口测试、109/109 规则 Oracle 测试。
- [Roll Adapter 自动执行记录 Run 11](./Testing/ROLL_RUNTIME_ADAPTER_RUN_11.md)：75/75 PC / Adversary 投掷、伤害、投影、宿主事件、状态恢复、快捷入口与免疫伤害边界测试、109/109 规则 Oracle 测试。
- [Roll Adapter 自动执行记录 Run 12](./Testing/ROLL_RUNTIME_ADAPTER_RUN_12.md)：83/83 PC / Adversary 投掷、敌方优势劣势、Fear/Experience、伤害、投影、宿主事件与快照恢复测试、109/109 规则 Oracle 测试。
- [版本绑定](./VERSION_BINDING.md)：中文版 1.3 的运行权威、来源优先级和版本冲突处理。
- [Spotlight 与敌人特性运行流程](./GM_SPOTLIGHT_ADVERSARY_RUNTIME.md)：GM Turn、聚焦转移、Action / Reaction / Passive / Fear Feature 的触发路由及叙事转译。
- [战斗结算运行流程](./GM_COMBAT_RESOLUTION_RUNTIME.md)：Reaction、伤害、Armor、Range 与 Conditions 的触发顺序、结算和叙事呈现。
- [专属 GM Skill](./GM_SKILL.md)：Core Set 主持原则、场景节奏、GM Move、Fear、NPC 与战斗准备。
- [GM 运行专题：Hope / Fear、GM Moves 与 Spotlight](./GM_RUNTIME_FIELD_GUIDE.md)：细化骰子结果、聚焦转移、GM Move 严重度、Fear 收支、敌人 Spotlight 和运行测试。
- [GM 设计专题：后果选择、战斗叙事与敌人行为](./GM_DESIGN_FIELD_GUIDE.md)：后果选择、战斗节奏、敌人动机与类型、环境使用、敌人设计及轻量备团方法。
- [单人 PC 适配研究](./Rule_Reference/SINGLE_PC_ADAPTATION_RESEARCH.md)：仅在 1 PC Campaign 中使用的非默认桌面适配边界与测试计划。
- [常用规则检索表](./Rule_Reference/LOOKUP_TABLES.md)：六属性难度基准、敌人/环境 Tier、遭遇 BP、范围、休息和 Fear 预算。
- [二元骰概率与行动经济研究](./Rule_Reference/DICE_PROBABILITY_AND_ACTION_ECONOMY.md)：144 种基础骰面枚举、成功率、Hope/Fear 分布与 GM Spotlight 转移率。
- [核心角色选项索引](./Rule_Reference/CHARACTER_OPTIONS_INDEX.md)：九职业、领域和子职业导航。
- [领域卡索引](./Rule_Reference/DOMAIN_CARD_INDEX.md)：189 张 Core 领域卡按 Domain / Level 检索。
- [武器索引](./Rule_Reference/WEAPON_INDEX.md)：183 件 Core 武器按 Tier / Primary / Secondary 检索。
- [护甲索引](./Rule_Reference/ARMOR_INDEX.md)：34 件 Core 护甲的阈值与 Armor Score。
- [物品与消耗品索引](./Rule_Reference/LOOT_INDEX.md)：Core 物品与消耗品 d12 表格检索。
- [Beastform 索引](./Rule_Reference/BEASTFORM_INDEX.md)：24 种 Core Beastform 检索。
- [敌人检索索引](./Rule_Reference/ADVERSARY_INDEX.md)：按 Tier 检索 Core 敌人。
- [环境检索索引](./Rule_Reference/ENVIRONMENT_INDEX.md)：按 Tier 检索 Core 环境。
- [装备检索索引](./Rule_Reference/GEAR_INDEX.md)：Core 武器、护甲、物品与消耗品。
- [本地优先检索协议](./Rule_Reference/LOCAL_FIRST_RETRIEVAL.md)：运行时如何先查本地资料。
- [Countdown 与长期项目 Runtime](./COUNTDOWN_AND_PROJECT_RUNTIME.md)：倒计时类型、推进时机、长期项目与特性触发流程。
- [Spotlight Feature 卡面审计](./SPOTLIGHT_FEATURE_AUDIT.md)：区分 Feature 自身授予 Spotlight 与通用额外 GM Action 的费用。
- [Feature Countdown 卡面审计](./FEATURE_COUNTDOWN_AUDIT.md)：核对环境 / 敌人特性倒计时的启动、推进、触发、取消、重掷与跨倒计时效果。
- [Feature 交叉触发审计](./FEATURE_CROSS_TRIGGER_AUDIT.md)：核对 Countdown × Spotlight × Reaction × Damage 的事件交叉、触发顺序与防重规则。
- [中文版 HTML SRD 来源索引](./CHINESE_HTML_SRD_SOURCE_INDEX.md)：中文版网站各章节的页面级定位与已核验规则摘要。
- [结构化规则与检索数据](./Reference_Data/README.md)：Core 与 Hope & Fear 分开的 JSON 数据集合。
- [规则来源登记](./Rule_Reference/SOURCE_REGISTER.md)：官方、中文和社区资料。
- [规则疑点登记](./Rule_Reference/RULE_ISSUES.md)：来源差异、版本疑点和未解决问题。
- [Core Errata 交叉核验](./Rule_Reference/ERRATA_CROSSCHECK.md)：旧版官方勘误与 SRD 2.0 当前条目逐项抽样对照。
- [Preflight](./PREFLIGHT.md)：Campaign / Session 开始前核验；确认人物卡、初始 Runtime state 与场景资料，不依赖 Host / Bridge 绑定接口。
- [角色卡数据与资源所有权](./Runtime/CHARACTER_BINDING_AND_RESOURCE_OWNERSHIP.md)：静态人物卡、活动 Runtime state 与跨会话存档检查点的边界。
- [低延迟检定与性能约定](./Runtime/RUNTIME_PERFORMANCE_FAST_PATH.md)：普通行动直接推进；快速投掷与资源增量为默认路径，Python Runtime 仅在例外情况下使用。
- [回归测试矩阵](./Testing/CORE_RULE_RUNTIME_REGRESSION.md)：64 项规则与 GM 专项已完成桌面逻辑模拟（非程序自动测试）；参考执行器 109 项代码自动化测试全部通过（Run 11），新增 Countdown / Project 与 Long Rest Move 限制回归已通过；详见 [自动化执行记录 Run 11](./Testing/AUTOMATED_REFERENCE_EXECUTION_11.md)、[GM 专项桌面模拟记录](./Testing/GM_DESK_SIMULATION_01.md) 与 [第二轮 GM 场景复核](./Testing/GM_SCENARIO_REVALIDATION_02.md)。内部 GM 场景模拟已覆盖社交、探索和战斗流程；[外部盲测执行协议](./Testing/EXTERNAL_BLIND_GM_TEST_01_EXECUTION_PROTOCOL.md)、[玩家简报](./Testing/EXTERNAL_BLIND_GM_TEST_01_PLAYER_BRIEF.md)、[GM Oracle](./Testing/EXTERNAL_BLIND_GM_TEST_01_GM_ORACLE.md) 与 [评估表](./Testing/EXTERNAL_BLIND_GM_TEST_01_SCORECARD.md) 已准备，实际执行仍待验证。
- [术语表](./Rule_Reference/GLOSSARY.md)：中英术语与暂定工作译名。
- [Hope & Fear 扩展隔离清单](./Expansions/Hope_and_Fear/README.md)：扩展默认关闭及启用条件。

## 本地优先规则

日常主持不应每次联网检索。默认顺序：

1. 确认 Campaign Binding / 规则版本 / 扩展范围。
2. 查本地 Rule ID 与 `CORE_RULES_RUNTIME.md`。
3. 查 `LOOKUP_TABLES.md` 与 `Reference_Data/Core_Set/` 的 JSON。
4. 本地数据不足或遇到来源冲突，再读取 SRD 对应章节或官方勘误。
5. 核验结论写回本地运行手册、数据索引或 RULE_ISSUES。

公开仓库保存已授权的 SRD 2.0 Public Game Content 结构化数据、自写摘要、索引与运行协议；不收录商业 Core Rulebook 未公开的精确正文、Campaign Frame 全文/地图、艺术插画或未获许可的模组。私人仓库用于保存个人研究与用户合法提供的原始材料索引；私人仓库本身不改变版权许可。

## Runtime 分层边界

Daggerheart 保留自己的 Python Runtime、执行入口和状态处理方式。本系统可以参考 GM_Training 中沉淀的通用 Python 使用经验与小型工具，但不依赖强制统一的跨系统 Host 或事务框架。本目录的 Duality Dice、Hope/Fear、Stress、HP、Armor Slot、Proficiency、Experience、Help、Action/Reaction/Attack/Spellcast、Adversary d20、伤害阈值、领域卡、Spotlight、Fear Feature 与 Countdown 等均属于 Daggerheart 专属规则。其他系统可按需借鉴工程做法，不需要复制本系统代码或结构。

## 系统专属运行分派（runtime_dispatch）

Campaign Binding 锁定本系统与精确版本后，按以下入口分派；普通行动不因本节而启动 Python。

```yaml
runtime_dispatch:
  rule_entry: Systems/Daggerheart/Rule_Reference/CORE_RULE_INDEX.md
  progression_entry: Systems/Daggerheart/Rule_Reference/CORE_RULES_RUNTIME.md#24-dh-level-up
  readiness: ACTIVE_WITH_LIMITS
  mechanisms:
    quick_resolution:
      status: ENABLED
      scope: CORE_SET_DEFAULT
      entry: Systems/Daggerheart/Runtime/RUNTIME_PERFORMANCE_FAST_PATH.md
    python_runtime:
      status: ENABLED
      scope: EXPLICIT_EXCEPTION_ONLY
      entry: Systems/Daggerheart/Runtime/LOCAL_PYTHON_RUNTIME_EXECUTION.md
```

`rule_entry` 用于定位常规规则与 Rule ID；具体裁定按中文版 1.3 核验适用原文。`progression_entry` 指向包含 §24 `DH-LEVEL-UP` 的系统成长规则。普通检定、攻击和资源增量按快速路径；只有复杂联动、状态冲突/恢复/对账、必须依赖 Runtime 事务状态机的机制或用户明确要求时，才进入 Python Runtime 例外路径。`ENABLED` 表示该路径在声明范围内可用，不表示逐轮调用。

## 运行边界

- 当前状态为 `active`，就绪级别 `ACTIVE_WITH_LIMITS`；仅在已核实的 Core Set / 中文版 1.3 范围内正式运行。
- 正式 Campaign 必须建立独立 `SYSTEM_BINDING.md`，绑定精确规则版本、官方勘误、扩展范围和桌面适配，并填写本系统 `system_entry`。
- 不借用 Triangle Agency 的 Chaos / QA / Burnout、Cairn 的豁免 / Fatigue / 库存程序或 Blades in the Dark 的 Position / Effect / Score 流程。
- 已核验规则从本地调用；未知规则标记并定向回查，不冻结无关互动。
- 叙事节奏优先：将复杂动作合并处理，减少无意义确认；规则步骤仍须正确结算。

## 初版建设状态

已完成：来源与许可登记、Core / Hope & Fear 数据拆分、规则索引、核心运行手册、常用难度与遭遇检索表、敌人/环境索引、译名表、版本差异登记、Errata 抽样核验、GM Skill、Preflight 草案、64 项规则/GM 桌面逻辑模拟、109 项已验证参考执行器自动化测试（Run 11），以及 GM 专题与二元骰概率研究。

待完成：将 Roll Adapter 接入持久化角色卡 / 战役状态和实际聊天 UI；补齐 Group Action、Tag Team、自动读取卡牌伤害数据及 Countdown 事务衔接；穷尽核对官方 Core Errata、取得合法核心规则书后补齐 SRD 未覆盖的 GM 指导与示例、执行剩余规则正反例回归、外部 Blind GM 测试（测试包已准备）和实际短场景实测。

角色卡绑定与实时资源单一权威源契约：[CHARACTER_BINDING_AND_RESOURCE_OWNERSHIP.md](./Runtime/CHARACTER_BINDING_AND_RESOURCE_OWNERSHIP.md)。

## 敌人协同与多单位战场

- [ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md](./ADVERSARY_TEAMPLAY_AND_REACTION_CHAINS.md)：多目标 Spotlight、敌人协同、跨敌人 Reaction、共享伤害事务的规则审计。
- [ADVERSARY_STATE_LIFECYCLE_AUDIT.md](./ADVERSARY_STATE_LIFECYCLE_AUDIT.md)：敌人被击败、复归、重组、召回、Evolution、Phase Change 与状态继承规则审计。

