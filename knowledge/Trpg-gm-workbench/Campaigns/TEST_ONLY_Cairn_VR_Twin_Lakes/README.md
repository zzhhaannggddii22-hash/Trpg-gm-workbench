# Twin Lakes VR｜双湖区冒险

> **性质：** TEST_ONLY_NON_CANON / Cairn Candidate Validation
> **system_id：** cairn（Cairn Second Edition）
> **验证编号：** CAIRN-VR-TWIN-LAKES-01
> **当前状态：** PREPARATION
> **重要：** 这是 Cairn candidate 的隔离验证桌，不是正式 active Campaign。不得建立或伪造正式 SYSTEM_BINDING.md，不得将其状态写回 Zarek 或其他正式战役。

## 战役概念

用户与凯瑟琳正在游玩一款沉浸式 VR TRPG 游戏。游戏中的两名冒险者在 Cairn 2e 世界中行动；现实层的 VR 玩家身份是角色扮演框架，游戏世界中的人物不会自动知道自己身处 VR。

本次选择的冒险是官方 Cairn 2e 模组 **CAS-1: Trouble in Twin Lakes**。模组备团、隐藏信息和主持判断由当前 GM 会话维护；玩家侧记录不披露 GM-only 信息。

## 队伍与难度基准

- **玩家角色（PC）：** 用户控制。
- **凯瑟琳：** 由助理控制的另一名完整玩家角色（PC），以 Triangle Agency 战役中的人格表现作为本次 VR 角色扮演基础，但不继承 Triangle Agency 的规则能力、数值、资源、经历或物品。
- **队伍基准：** 两名冒险者。遭遇、资源压力、危险评估以两名具备完整玩家级资源账本的冒险者为基准，而不是单 PC。
- **规则平等：** 凯瑟琳与用户 PC 完全适用 Cairn 2e 玩家角色规则，包括伤害、生存、成长、死亡和资源消耗。她不采用普通 NPC 的简化处理，也不享有特殊保护。
- **资源平等：** 双方使用相同粒度的角色资源记录：STR/DEX/WIL、HP、Armor、库存格、装备、Fatigue/Deprived、食物、光源、金钱、工具、伤势/条件及成长。凯瑟琳的资源不能被当作无限 GM 工具。
- **控制权区别：** 用户决定自己的 PC；助理决定凯瑟琳 PC 的行动。凯瑟琳拥有独立目标、判断、偏好、知识边界和拒绝/协商/主动行动的权利。
- **GM 隔离：** GM 掌握的模组秘密不会自动成为凯瑟琳的角色知识；她只能根据角色背景、观察、交流和实际经历行动。
- L3 是 Workbench 人物模拟投入等级，不是 Cairn 官方等级，也不改变凯瑟琳的 PC 身份。

## 重要文件

- [候选验证清单](./CANDIDATE_VALIDATION_MANIFEST.md)：系统版本、范围、隔离约束。
- [现场条目](./PREFLIGHT_RUNTIME_MANIFEST.json)：候选首遇、客栈和 Deadmill 可按名称直接回读。首遇点在获准开场后由本桌实际选择确定。
- [VR 框架与人物关系设定](./VR_FRAME_CANON.md)：本次战役独有的设定。
- [角色卡创建交接](./CHARACTER_CREATION_HANDOFF.md)：角色创建参考；角色卡不作为模组备团的前置条件。
- [官方模组原文归档](./SOURCE/CAS1_OFFICIAL_SOURCE.md)：已保存当前 Cairn 官方仓库 Markdown 原文、来源与 CC-BY-SA 4.0 署名信息；正常主持优先读取本地归档。
- [GM-only Prep](./GM_ONLY_PREP.md)：地点、NPC、事件时序、线索、遭遇、危险、特殊物品与规则路由；禁止进入玩家侧资料。
- [Runtime State](./03_RUNTIME_STATE.md)：当前运行快照。
- [Session Log](./04_SESSION_LOG.md)：真实发生的行动与结算记录。

## Prep QA｜非剧透状态

- 已将当前可访问的 Cairn 官方上游 CAS-1 Markdown 原文完整归档至 SOURCE/CAS1_OFFICIAL_SOURCE.md，并保留作者、来源、检索日期及 CC-BY-SA 4.0 署名信息。
- 已建立 GM_ONLY_PREP.md，覆盖地点、NPC、线索、事件时钟、旅行、危险、物品、规则路由、首次接触与未决项；玩家侧不得读取。
- Cairn Press 2026-03-31 官方发布说明称已补入 Fasha HP 并修正事件时序；官方上游 Markdown 仍缺该数值。另一个 PDF 文本副本显示 Fasha 为 10 HP，因此当前按 GM_INFERENCE 暂用 10 HP，绝不标为官方 SOURCE；官方 PDF 仍待直接核验。
- 模组旅行程序、Dungeon Events 与两个独立事件时钟已在 GM-only Prep 中明确分流；此前合成测试仍仅属于同一助手自审。
- 本轮是 GM 自审与合成场景检查，不是独立盲测，也不是实际玩家 Session；不能据此宣称现场主持能力已经通过验证。
- 角色卡相关的具体生存率与装备可行性尚未测试；本次模组备团不依赖任何未提供的人物属性或装备。

## 运行约束

1. 仅使用 Cairn Second Edition；不导入 Triangle Agency 的规则、术语、数值或资源。
2. Triangle Agency 的凯瑟琳人格只作为角色扮演参考；两名角色在 VR 游戏中的经历从本战役开始独立形成。
3. 角色卡若后续同步，以用户确认的最终版本为准；本次模组备团不根据任何尚未提供的人物属性、装备或背景进行调整。
4. 未开始的场景、未发生的行动、GM-only 模组事实不得写入玩家角色记忆。
5. 本目录的所有角色、事件和状态均为测试数据；短团结束后保留报告，不自动迁移到正式战役。
6. 现实时间流逝不会自动推进游戏世界或凯瑟琳的离场模拟。

## 当前进度

- [x] 建立独立 TEST_ONLY 战役目录。
- [x] 确认双玩家角色与完整规则平等。
- [x] 确认双冒险者难度基准。
- [x] 确认 VR 角色扮演框架。
- [x] 完成 CAS-1 模组结构、时间线、地点、NPC、线索与风险备团；不依赖用户人物卡。
- [x] 完成官方规则交叉核对与 GM 自审/桌面逻辑回归（非独立盲测）。
- [x] 归档当前官方 CAS-1 Markdown 原文及来源许可信息。
- [x] 建立 GM-only 运行 Prep，支持后续本地恢复。
- [ ] 核实 Fasha HP 的最新 PDF 数值并解决上游 Markdown / 发布说明差异。
- [ ] 同步并核验两张最终人物卡与初始资源账本。
- [ ] 实际跑团中的现场表现验证。
- [ ] 用户明确说“开始”后进入游戏。
