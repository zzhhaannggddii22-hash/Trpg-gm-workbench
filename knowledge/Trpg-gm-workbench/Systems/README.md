# 规则系统目录

本目录保存每套 TRPG 规则系统的独立知识环境。每个 system_id 有唯一规范入口。按下列登记表提供的精确路径加载。目录名与 ID 独立。

## 当前系统

- [Triangle Agency / 三角机构](./Triangle_Agency/README.md) — `system_id: triangle_agency`；当前正式实战规则版本为用户指定的中文 v22。
- [Cairn /《石冢》](./Cairn/README.md) — `system_id: cairn`；Cairn Second Edition；已接入工作台，待首场跑团验证。
- [Blades in the Dark /《暗影之刃》（中文 SRD 译名：《暗夜冷锋》）](./Blades_in_the_Dark/README.md) — `system_id: blades_in_the_dark`；已在《灰烬与欠账》运行中文核心规则书 V1.3（英文原版 v8.2）。战役扩展按其绑定启用。

- [Daggerheart™ Compatible /《匕首心》](./Daggerheart/README.md) — `system_id: daggerheart`；默认规则集 Daggerheart Core Set；SRD 2.0 混合收录 Core 与 Hope & Fear，已分库并默认关闭扩展；`status: active`，`readiness: ACTIVE_WITH_LIMITS`（允许正式 Campaign 运行，未实现或来源未覆盖的机制按系统入口标记为限制，不得臆测补齐）。
- [Mothership / 母舰](./Mothership/README.md) — `system_id: mothership`；Mothership 1E；已接入《黑犬》工作台隔离测试桌，正式运行仍为 candidate。
- [Wildsea / 树海](./Wildsea/README.md) — `system_id: wildsea`；The Wildsea Core Rules Yewtide 1.3，Wild Words SRD v1.0 作为底层机制参考；研究专用 candidate，未接入正式运行。

```yaml
systems:
  - system_id: triangle_agency
    system_entry: Systems/Triangle_Agency/README.md
    aliases: ["三角机构"]
    runtime_support: true
    ruleset_versions: ["中文 v22"]
    status: active
  - system_id: cairn
    system_entry: Systems/Cairn/README.md
    aliases: ["石冢"]
    runtime_support: true
    ruleset_versions: ["Cairn Second Edition"]
    status: candidate
    operational_scope: GM Runtime 已接入，CA01_Zaf 开团预检已通过，待首场跑团验证
  - system_id: blades_in_the_dark
    system_entry: Systems/Blades_in_the_Dark/README.md
    aliases: ["BitD","暗影之刃","暗夜冷锋","暗夜刀锋"]
    runtime_support: true
    ruleset_versions: ["中文核心规则书 V1.3（2017 Digital Release v8.2）"]
    status: active
  - system_id: daggerheart
    system_entry: Systems/Daggerheart/README.md
    aliases: ["匕首心","匕首之心"]
    runtime_support: true
    ruleset_versions: ["Daggerheart Core Set", "Official SRD v2.0 (2026-08-25; mixed Core + Hope & Fear reference)"]
    default_expansion_scope: CORE_ONLY
    status: active
    readiness: ACTIVE_WITH_LIMITS
    operational_scope: Core Set / zh-CN-1.3; Hope & Fear expansion disabled; unresolved mechanics remain gated
  - system_id: mothership
    system_entry: Systems/Mothership/README.md
    aliases: ["母舰"]
    runtime_support: true
    ruleset_versions: ["Mothership 1E"]
    status: candidate
  - system_id: wildsea
    system_entry: Systems/Wildsea/README.md
    aliases: ["树海"]
    runtime_support: false
    ruleset_versions: ["The Wildsea Core Rules Yewtide 1.3", "Wild Words SRD v1.0 (engine reference)"]
    status: candidate
    scope: research_only
```


## 按任务调用系统专属工作流

四个桌外入口共用本页的系统登记。先确定用户明确指定的系统及版本，或读取所指定战役的 `SYSTEM_BINDING.md`。若两者冲突，先核实采用范围。再按登记的 `system_entry` 找到同目录的 `AUTHORING.md`，只读当前任务的二级标题：`模组检索与选本`、`模组设计`、`备团`、`人物卡制作`。

系统章节指向自己的规则、选项、模板与来源，并说明本系统的适用边界。通用方法留在对应的 [GM Training 工作流](../GM_Training/README.md#模组设计备团与现场运行)。新增系统时更新本页登记并按需维护该文件。缺少系统、版本、对应章节或权威原文时，可继续通用部分，把依赖缺失规则的项目标为待核。工作台使用本页同一份登记定位现场和桌外资料。未绑定战役时，桌外任务可指定单一系统，例如「按 Cairn 2e 建卡」，本轮检索和读回使用该系统，后续现场运行仍按正式绑定。若请求涉及多个系统，或所指系统与既有绑定冲突，先确认本次采用范围。Context Inspector 会列出所用系统、资料路径和章节。

登记中的 `aliases` 是可以在请求里使用的简称或译名。系统 ID、目录名与英文显示名称也可用于定位。`runtime_support` 表示 Workbench 是否装配该系统的现场资料，正式开团仍以系统接入状态和战役 Preflight 为准。

## 跨系统规则运行集成

- [System Rule Runtime Integration Protocol](./SYSTEM_RULE_RUNTIME_INTEGRATION_PROTOCOL.md)：跨系统共享的规则运行集成契约。它只规定系统规则如何按触发进入运行、如何连接资源与世界状态，不包含任何具体游戏机制。

## 接入约定

每个系统目录必须有 README，记录正式名称、system_id、规则版本、权威来源、状态、规则索引、专属 Skill 与适配边界。

系统之间完全隔离。研究或 Candidate 验证某系统不代表它已被正式 Campaign 采用；正式 Campaign 以 SYSTEM_BINDING 为准。Candidate 验证必须使用 TEST_ONLY_NON_CANON Validation Manifest，禁止继承/写入正式战役状态。不要仅凭仓库默认系统、用户过去玩过的系统或常见 TRPG 习惯推断当前系统。

通用 GM 能力统一维护在 `GM_Training/`。系统规则、术语、裁定和专属研究只维护在登记的对应系统目录，不复制到通用 Skill。

## Daggerheart 正式接入范围

Daggerheart 已开放正式 Campaign 运行（`active`），但采用有限范围就绪：运行基准为 Campaign 明确绑定的中文版 1.3 / Core Set，Hope & Fear 扩展关闭。`active` 表示允许在该明确范围内主持，不表示完整 Core Rulebook 已归档、所有规则主题均已实现或所有机制均已通过真实桌面验收。具体来源缺口、Runtime 未实现项和手工裁定边界以 `Systems/Daggerheart/README.md` 为准；触及未核实原文或未实现机制时，只暂停受影响的裁定，不得用其他系统规则或臆测补齐。

## Cairn 接入状态

Cairn 2e 的独立 Python 适配器由绑定战役按需加载。三属性豁免、单骰伤害、重伤、救助和短休已通过隔离回归测试，常用裁定可读[规则速查](./Cairn/Rule_Reference/CHECK_QUICK_REFERENCE.md)对应小节。

[CA01_Zaf](../Campaigns/CA01_Zaf/) 已通过 EBB 的只读开团预检，等待玩家开始。系统保留 `candidate` 状态，待首场跑团验证。

## Wildsea 研究状态

Wildsea 当前仅作为研究专用 candidate。已建立独立研究入口与第一轮研究记录；不创建正式 Campaign、不启用 Runtime/Skill/Preflight。详见 [Wildsea 初步研究](./Wildsea/Research/INITIAL_RESEARCH.md)。
