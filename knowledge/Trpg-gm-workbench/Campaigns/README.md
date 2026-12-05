# Campaigns｜战役目录

每个 Campaign 独立维护人物、世界 CANON、NPC、模组与 Session 状态，并通过 SYSTEM_BINDING 绑定规则系统与精确版本。系统成熟度与 Campaign 是否获准进入受控运行是两个独立维度。

## 当前正式战役
- [未竟之旅｜藏法的长期战役](./Daggerheart_The_Unfinished_Journey/README.md) — Daggerheart Core Set，中文版 1.3；旧钟塔开场，Workbench 支持加载当前场景与在场人物。
- [灰烬与欠账｜奥兰单人战役](./Blades_Orlan_Ashes_and_Debts/README.md) — Blades in the Dark，中文版 V1.3；活动战役，当前阶段以权威战役状态为准。
- [Zarek / 扎雷克](./Zarek/README.md) — Triangle Agency，中文 v22。

## 待激活 Campaign
- [扎法｜三角机构新战役](./Triangle_Agency_Zafa/README.md) — Triangle Agency 中文 v22；《泉源永恒》已备团，现有任务初始化与场次检查记录齐备，尚未呈现开场。
- [Twin Lakes｜双湖区冒险（CA01_Zaf）](./CA01_Zaf/README.md) — Cairn 2e；人物卡与 EBB 模组资料已恢复；Campaign 为 candidate_setup，activation pending，尚未开始。
- [灰栅事务所｜独立暗夜刀锋战役](../Systems/Blades_in_the_Dark/Campaigns/DOSKVOL_02_NEW_CREW/README.md) — 开团准备，以本战役自己的状态、开场核验和机会池为准。

## Candidate 隔离验证桌
- [Twin Lakes VR｜Cairn 候选系统验证容器](./TEST_ONLY_Cairn_VR_Twin_Lakes/README.md) — TEST_ONLY_NON_CANON，不替代 CA01_Zaf 的 Campaign CANON。
- [NQB-01｜雨脚客栈测试](./NQB01_Runtime_Test/README.md) — 独立三角机构测试桌。
- [奥兰单人预演](./TEST_ONLY_Blades_Orlan_Solo_Preflight/README.md) — 独立暗夜刀锋开团验证档案。

## 约定
- Workbench 通过 [战役清单](./CAMPAIGN_CATALOG.json) 登记可选目录。新战役登记为 `campaign`，验证桌登记为 `test`。
- 左上角菜单的「战役管理」可标记结束。结束时间保存在本地工作台，同一台服务端的电脑和手机共用该状态。战役档案库可查看资料、打开相关会话或恢复战役。
- 在 Workbench 绑定战役后，清单的 `lookup_sections` 可按名称或别名找到准确章节。正式开场和自动换场仍由该战役的运行门禁授权。目前只有《未竟之旅》配置了正式开场和现场场景装配。
- 正式战役可以跨模组延续，但默认不能跨规则系统。
- 新建 Campaign 时先建立 SYSTEM_BINDING，再建立人物卡与模组资料。
- Candidate 系统的资料恢复不代表系统已通过激活门槛。
- 同一角色移植到另一系统时应建立新的 Campaign/角色副本，不覆盖原系统 CANON。
- 战役状态、角色资源、NPC 关系与模组秘密只保存在对应 Campaign。
