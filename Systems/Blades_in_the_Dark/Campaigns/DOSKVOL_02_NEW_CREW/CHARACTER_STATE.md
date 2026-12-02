# CHARACTER STATE｜人物动态状态

> 当前状态：ACTIVE / SESSION_001。开场锚点：Campaign Day 1 上午，灰栅事务所巢穴；开场事件 EVT_GB_001_OPENING。

人物稳定身份、过去经历、人格基线与成长方向以各自人物卡为准。本文件只记录会影响后续行为、选择、关系、知识或资源的动态变化。

## 1. 更新原则

- 只在实际游戏事件造成持续变化时更新；普通闲谈、瞬时情绪与无后续影响的小动作留在场景叙事中。
- 区分短期情绪、阶段性状态与长期人格/信念变化。
- 每项长期变化记录触发事件、人物自己的理解、可观察行为变化与仍未解决的矛盾。
- 不暗中修改既有事实。新证据或新理解补充旧事时，保留原记录并标明新增依据。
- 玩家角色知道什么、伙伴各自知道什么必须分别维护；不把 GM 真相自动注入角色认知。
- 伙伴离场时不逐轮模拟。只保留最近时间锚点、当前目标/事务、承诺、下一项相关触发条件与会影响重逢的事件。

## 2. 藏法（玩家 PC）

- 当前时间/位置：Campaign Day 1 上午 / 灰栅事务所巢穴（乌鸦区外缘；具体门牌未建立）
- 当前情绪与身体状态：Stress 0/9、Trauma 无、Harm 无；即时情绪未预设
- 当前个人目标与事务：尚未声明本场行动；由玩家决定。职业背景为超自然领域研究者
- 已知过去：曾参与超自然相关任务；只记得在废墟中醒来并见到另外两名伙伴；事故细节不建立额外既定事实
- 已确立关系：与斯克洛克互利合作；与回响道途（The Path of Echoes）个人关系 +1；与赤烛会（The Crimson Candle）个人关系 −2
- 欲望满足者：塞琳·瓦莱特（Céline Valette），夜莺俱乐部经营者
- 以上个人派系关系不改变灰栅事务所的 Crew Faction Status
- 重要承诺、知识变化与关系变化：无新增（尚未开始）

## 3. 小狼女

- 当前时间/位置：Campaign Day 1 上午 / 灰栅事务所巢穴；开场时在内院
- 当前情绪与身体状态：Stress 0/9、Trauma 无、Harm 无；即时情绪未预设
- 当前个人目标与事务：没有已建立的长期事务；开场时正在比较几条鲜艳布带与外套的搭配
- 当前狼人控制经验：初始基线见人物卡；实际变化以游戏事件记录
- 对玩家 PC 的关系状态：共同经历已知；具体情绪与信任程度待实际互动
- 对融合骑士的关系状态：共同经历已知；具体情绪与信任程度待实际互动
- 重要承诺、知识变化与关系变化：无（尚未开始）

## 4. 融合骑士

- 当前时间/位置：Campaign Day 1 上午 / 灰栅事务所巢穴；开场时在办公室
- 当前情绪与身体状态：Stress 0/9、Trauma 无、Harm 无；即时情绪未预设
- 当前个人目标与事务：没有已建立的长期事务；开场时正在阅读并做笔记
- 当前理想/判断的阶段性变化：初始基线见人物卡；实际变化以游戏事件记录
- 对玩家 PC 的关系状态：共同经历已知；具体情绪与信任程度待实际互动
- 对小狼女的关系状态：共同经历已知；具体情绪与信任程度待实际互动
- 重要承诺、知识变化与关系变化：无（尚未开始）

## 5. 单次更新记录模板

每次只记录有持续影响的变化：

```yaml
event_id: "<session/event reference>"
in_game_time: "<confirmed game-time anchor>"
character: "<character id>"
change_type: "<short_state | goal | strategy | relationship | knowledge | resource | long_arc>"
previous_state: "<only relevant prior state>"
new_state: "<confirmed change>"
cause: "<specific event / choice / evidence>"
character_interpretation: "<what the character believes or feels, if established>"
behavioral_consequence: "<what may be observably different>"
duration_or_trigger: "<temporary / ongoing / until condition>"
knowledge_scope: "<who knows this>"
```
