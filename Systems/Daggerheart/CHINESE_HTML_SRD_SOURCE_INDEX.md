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
- Raging River 的 Patient Hunter：Action，支付 1 Fear 召唤 Glass Snake，并明确使其立即获得 Spotlight 使用 Spinning Serpent。这里 Spotlight 是该 Action 的明示效果，应按一项 Feature 的完整效果执行，不额外拆成第二笔 GM Action。
- Glass Snake 的 Spitter：Action，支付 1 Fear 引入 Spitter Die，并写明 Glass Snake 可在本 GM Turn 获得第二次 Spotlight；文本没有明确写出第二次 Spotlight 是否还需按常规支付 Fear，保留为具体边界问题。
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

- 某个 Feature 明确授予敌人 Spotlight 时，必须先判断 Spotlight 是否就是该 Feature 的效果（如 Patient Hunter），还是另行授予额外 Spotlight 次数（如 Spitter）。前者按 Feature 完整效果处理；后者是否还需支付常规额外 GM Action 的 Fear，需结合卡面与 GM Action 通则核对。
- Feature 授予的再次 Spotlight 与 Relentless (X) 的次数如何交互：需要结合具体卡面与版本文本。
- 用户称网站内容对应中文版 1.3；网站页面没有显示可独立读取的 1.3 版本号。工程按用户指定绑定，但应记录该版本识别来源。
- 网站是公开 SRD，不等于完整 Core Rulebook。SRD 未覆盖的规则书示例、完整主持指导和特定卡牌仍可能缺失。

## 8. 引用与维护方式

- 本地文档引用本索引中的具体 URL，不复制整章原文。
- 重要规则的核对记录应保留章节标题、关键结论、核对日期和未解决边界。
- 页面若改版或章节拆分，更新链接和索引；不要因网页 URL 改变而直接丢失既有结论。
- 规则运行优先读本地手册；只有规则缺项、争议、网站更新或用户提出质疑时才回查网站。
