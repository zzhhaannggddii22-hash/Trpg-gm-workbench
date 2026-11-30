# Campaign 01｜灰烬与欠账

> campaign_id: `bitd_doskvol_01_ash_and_debts`  
> system_id: `blades_in_the_dark`  
> 状态：ACTIVE / 正在进行初期独立行动与合作试用；正式 Crew 尚未成立  
> 规则基准：核心规则书《暗夜刀锋》中文版 V1.3（英文原版 2017 Digital Release v8.2）

## 战役定位

一场以多斯科沃为舞台的开放式犯罪与独立行动者战役。奥兰目前以个人身份承接工作，逐步验证业务方向、合作关系与未来组织形态；是否以及何时正式成立 Crew，由玩家决定。战役不沿预写剧情推进，而由玩家目标、城市利益网络、实际行动与后果共同推动。

**暂定工作名：灰烬与欠账。** 名称只用于识别战役，不预设主题走向或角色立场。

## 快速入口

- **当前战役状态：** [CAMPAIGN_STATE.md](./CAMPAIGN_STATE.md)（历史状态基线；恢复时同时读取最新 Session Log）
- **当前委托事实锚点：** [CURRENT_SCORE_RECORD.md](./CURRENT_SCORE_RECORD.md)（维斯珀仓库调查第一阶段已完成；第二阶段调查格雷森尚未开始）
- **当前 Session 日志：** [SESSION_LOG_2026-11-30_VESPER_WAREHOUSE.md](./Sessions/SESSION_LOG_2026-11-30_VESPER_WAREHOUSE.md)（最新 Downtime 收束记录）。当前状态以 [CAMPAIGN_STATE.md](./CAMPAIGN_STATE.md)、[CURRENT_SCORE_RECORD.md](./CURRENT_SCORE_RECORD.md) 与 [DOWNTIME_RUNTIME.md](./Operations/DOWNTIME_RUNTIME.md) 为准。
- **历史会话交接：** [SESSION_HANDOFF_2026-11-29_DOWNTIME.md](./Sessions/SESSION_HANDOFF_2026-11-29_DOWNTIME.md)（仅作历史参考，不作为当前续接入口）
- **奥兰人物卡（PC）：** [CHARACTERS/ORLAN_PANDREN.md](./CHARACTERS/ORLAN_PANDREN.md)（复制自私人角色库，战役内维护）
- **装备与 Load 速查：** [STANDARD_ITEMS_AND_LOAD_REFERENCE.md](../../Rule_Reference/STANDARD_ITEMS_AND_LOAD_REFERENCE.md)（标准物品、护甲与现金 Load 数值；本战役负载风格按 Deep Cuts 运行手册）
- **Deep Cuts 运行规则：** [DEEP_CUTS_V1_RUNTIME.md](../../Rule_Reference/DEEP_CUTS_V1_RUNTIME.md)（本战役已启用的威胁骰、伤害、创伤适配与负载规则）
- **Crew 规则速查：** [CREW_RUNTIME_QUICK_REFERENCE.md](./Operations/CREW_RUNTIME_QUICK_REFERENCE.md)（正式建团、派系关系、组织成长、Claims、Cohorts、经济与运行时结算）
- **奥兰的私人住宅：** [RESIDENCE_ORLAN.md](./World/RESIDENCE_ORLAN.md)（地址、格局、居住条件与场景边界）
- **薇拉人物卡（L3 候选 / 合作试用）：** [CHARACTERS/VERA.md](./CHARACTERS/VERA.md)
- **罗文人物档案（核心成员候选 / 试合作）：** [CHARACTERS/ROWAN_SAYE.md](./CHARACTERS/ROWAN_SAYE.md)
- **重要 NPC 现场表现速查（每次续团/重要 NPC 出场时必须调用）：** [CHARACTERS/NPC_PERFORMANCE_RUNTIME.md](./CHARACTERS/NPC_PERFORMANCE_RUNTIME.md)
- **罗文声音回归测试（验证跨场景、跨轮稳定性）：** [ROWAN_VOICE_REGRESSION.md](../../Testing/ROWAN_VOICE_REGRESSION.md)
- **莉莎人物卡（L3 候选 / 待合作试用）：** [CHARACTERS/LYSA_FENN.md](./CHARACTERS/LYSA_FENN.md)
- **具名 NPC 快速索引：** [NPC_ROSTER.md](./World/NPC_ROSTER.md)
- **当前会话/事件记录模板：** [SESSION_LOG_TEMPLATE.md](./Sessions/SESSION_LOG_TEMPLATE.md)

## 当前锁定项

- 系统：Blades in the Dark /《暗影之刃》
- 规则：核心规则书 V1.3；对应英文原版 v8.2
- 城市：Doskvol / 多斯科沃
- 核心循环：Free Play → Score → Downtime
- 玩法：单人玩家驱动；世界人物与合作伙伴按各自目标行动
- 模组：不绑定预制模组；Score 由玩家选择的业务、关系和行动形成
- 扩展：初始不启用红水之城、义警、利维坦之歌等扩展

## 文件入口

- **系统级 Score 创作方法：** [SCORE_DESIGN_SKILL.md](../../SCORE_DESIGN_SKILL.md)（所有自主生成/完善 Score 机会时先调用；本战役规范在此基础上追加约束）
- **委托设计规范：** [SCORE_DESIGN_GUIDELINES.md](./Operations/SCORE_DESIGN_GUIDELINES.md)
- **当前行动准备：** [SCORE_01_WAREHOUSE_TRANSFER.md](./Operations/SCORE_01_WAREHOUSE_TRANSFER.md)
- **罗文人物档案（核心成员候选）：** [CHARACTERS/ROWAN_SAYE.md](./CHARACTERS/ROWAN_SAYE.md)

- [SYSTEM_BINDING.md](./SYSTEM_BINDING.md)：系统与版本锁定。
- [CAMPAIGN_STATE.md](./CAMPAIGN_STATE.md)：当前战役状态与状态维护规则。
- [WORLD_AND_FACTIONS.md](./World/WORLD_AND_FACTIONS.md)：城市环境、相关派系调用原则。
- [NPC_ROSTER.md](./World/NPC_ROSTER.md)：具名 NPC 快速索引与建档规范。
- [CHARACTERS/](./CHARACTERS)：长期人物卡目录；目前包含薇拉、罗文与莉莎的候选人物卡。
- [SCORE_SEEDS.md](./Operations/SCORE_SEEDS.md)：潜在工作机会与任务生成规范。
- [EMERGENT_CAMPAIGN_RUNTIME.md](./Operations/EMERGENT_CAMPAIGN_RUNTIME.md)：开放式战役的持续运行方法。
- [DOWNTIME_RUNTIME.md](./Operations/DOWNTIME_RUNTIME.md)：Downtime 活动、治疗、消压、L3 与世界推进的流程化运行手册。
- [SCORE_PREP_TEMPLATE.md](./Operations/SCORE_PREP_TEMPLATE.md)：选定目标后的 Score 准备模板。
- [CREW_CREATION_WORKSHEET.md](./Operations/CREW_CREATION_WORKSHEET.md)：未来正式成立 Crew 时使用的建团工作表。
- [CREW_RUNTIME_QUICK_REFERENCE.md](./Operations/CREW_RUNTIME_QUICK_REFERENCE.md)：建团顺序、六类 Crew、派系关系、经营成长、Claims、Cohorts、经济与运行时结算速查。
- [SESSION_01_PREP.md](./Sessions/SESSION_01_PREP.md)：首次游戏准备与开场流程参考。
- [SESSION_LOG_TEMPLATE.md](./Sessions/SESSION_LOG_TEMPLATE.md)：会话日志模板。
- [PREP_AUDIT_2026-11-28.md](./Archive/PREP_AUDIT_2026-11-28.md)：战役框架自审、规则依赖核查与未完成事项。
- [GM_ONLY/GM_CAMPAIGN_DOSSIER.md](./GM_ONLY/GM_CAMPAIGN_DOSSIER.md)：主持人专用备团资料。遵守 GM-only 信息隔离。

## 仍待玩家决定

1. 是否以及何时正式成立 Crew；成立后的 Crew Type、名称、声望、Lair、Hunting Grounds 与起始升级。
2. 薇拉、罗文与莉莎是否在试合作后正式成为核心成员；三人目前均未形成正式隶属。
3. 组织的正式业务范围、边界与核心成员规模。
4. 是否接受暂定战役工作名，或另行命名。

## 备团与运行边界

- 不替玩家决定 Crew 是否成立或薇拉是否正式加入。
- 不提前指定 Score 的唯一正确路线；允许失败、放弃、追加目标与临场闪回。
- 不把所有城市派系都变成活跃模拟对象；只追踪与当前行动和既有因果有关的势力。
- 原始规则书、完整商业文本与未授权工具包不复制到公开目录。
- 人物卡中的已确立事实、GM 初始配置与未知项必须分开；没有来源的背景不补造。
- 每次新 Session / 新对话续团时，除读取状态与最新 Session Log 外，必须读取 `CHARACTERS/NPC_PERFORMANCE_RUNTIME.md`；凡 L2/L3 人物进入持续互动，按其运行锚点生成，不得只依赖通用人物卡摘要。

## 当前规则版本覆盖

本战役在核心 V1.3 基础上，选择性启用 Deep Cuts v1.0 的 Threat Dice、Harm、Trauma（战役适配）与 Load。具体执行以 [SYSTEM_BINDING.md](./SYSTEM_BINDING.md) 和 [DEEP_CUTS_V1_RUNTIME.md](../../Rule_Reference/DEEP_CUTS_V1_RUNTIME.md) 为准。提升进度钟、整套休整期、Whisper 能力修订和世界扩展尚未启用。
