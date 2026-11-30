# Deep Cuts v1.0｜《灰烬与欠账》运行回归测试

> Campaign: `bitd_doskvol_01_ash_and_debts`  
> Rules: Core V1.3 + selected Deep Cuts v1.0 modules  
> Reference: [DEEP_CUTS_V1_RUNTIME.md](../Rule_Reference/DEEP_CUTS_V1_RUNTIME.md)  
> Status: Static review complete; first live-session validation pending.  
> Scope: Threat Dice, Push Yourself, Harm, Trauma adaptation, Load, and compatibility boundaries.

## 1. Threat Dice

| ID | 场景 | 预期行为 | 静态结果 |
|---|---|---|---|
| DC-T01 | 单一威胁，分配6 | 完全避免该威胁；行动预期效果照常兑现 | PASS |
| DC-T02 | 单一威胁，分配4/5 | 后果减轻；玩家可选择 Push Yourself 完全避免 | PASS |
| DC-T03 | 单一威胁，分配1–3 | 承受完整后果；可 Push Yourself 减轻 | PASS |
| DC-T04 | 两项威胁 | 骰池因第二项威胁 +1d；每项威胁必须分配独立骰面 | PASS |
| DC-T05 | 三项威胁，骰面6/4/2 | 玩家可把6分配给最危险威胁、4分配给次要威胁、2分配给剩余威胁；逐项结算 | PASS |
| DC-T06 | 玩家提出额外威胁换骰 | 额外威胁必须具体、相关，提供 +1d，并且骰后必须分配骰面 | PASS |
| DC-T07 | GM 想在骰后追加未声明后果 | 禁止；所有威胁须在掷骰前公开 | PASS |
| DC-T08 | 角色行动效果本身极不确定 | GM 可加入失败威胁；4/5降低效果，1–3行动失败；不得默认加入 | PASS |
| DC-T09 | 明显寡不敌众或被压制 | 使用严峻威胁骰；6避免，1–5承受；标记对应 Attribute XP | PASS |
| DC-T10 | 0d Threat Dice | 沿用核心0d：2d6取低，不产生Critical；额外威胁骰仍正常加入 | PASS |
| DC-T11 | 掷出两个或以上6 | 获得一枚Blade；可提高效果或保留未来+1d；Downtime开始时清除 | PASS |
| DC-T12 | 无风险、无阻碍的普通行动 | 直接叙述，不掷 Threat Dice | PASS |

## 2. Push Yourself / Devil's Bargain / Armor

| ID | 场景 | 预期行为 | 静态结果 |
|---|---|---|---|
| DC-P01 | Push Yourself掷出Critical | 承受0 Stress | PASS |
| DC-P02 | Push Yourself掷出6 | 承受1 Stress | PASS |
| DC-P03 | Push Yourself掷出4/5 | 承受2 Stress | PASS |
| DC-P04 | Push Yourself掷出1–3 | 承受3 Stress | PASS |
| DC-P05 | 减轻伤害后果 | 使用与伤害/后果对应的Attribute组骰池；先说明可改变到何种程度 | PASS |
| DC-P06 | 提高效果或激活能力 | 由GM预先说明最贴合虚构的Attribute组；不临时挑选最高属性 | PASS |
| DC-P07 | 角色有可用Armor | 对同一后果选择Armor或Push Yourself，不重复获得两次完整解决 | PASS |
| DC-P08 | 特殊能力允许Special Armor代替Push | 勾选Special Armor并获得能力允许的一项正常Push收益；不承受Stress，也不掷该次Push骰 | PASS |
| DC-P09 | 能力原本给予Action Roll +1d | 在本Campaign转换为对应Threat Dice +1d，保留原触发限制 | PASS |
| DC-P10 | 能力原本给予Resistance +1d | 转换为对应Push Yourself +1d，保留原触发限制 | PASS |
| DC-P11 | Devil's Bargain为代价 | 代价在接受时明确，按约定支付；不能掷后临时改价 | PASS |
| DC-P12 | Devil's Bargain为额外威胁 | 增加+1d，并在骰后分配骰面；威胁确实可能发生 | PASS |
| DC-P13 | 奥兰只发动Tempest | 固定支付1 Stress；不掷Push Yourself；不自动获得额外Push收益 | PASS |
| DC-P14 | 奥兰发动Tempest并选择额外Push收益 | 先支付固定1 Stress；再独立掷Push Yourself，额外支付0–3 Stress并获得一项正常Push收益 | PASS |
| DC-P15 | 用普通Armor尝试抵消Tempest固定发动成本 | 不允许；普通Armor只处理适用的威胁/后果，不抵扣固定Stress成本 | PASS |

## 3. Information / Teamwork

| ID | 场景 | 预期行为 | 静态结果 |
|---|---|---|---|
| DC-I01 | 角色能凭经历/能力直接知道某信息 | 直接提供，不要求额外调查骰 | PASS |
| DC-I02 | 还有更多信息可查 | 依据方法给线索、代价/威胁交易或Long-Term Project | PASS |
| DC-I03 | 调查复杂但没有直接危险 | 不用失败骰阻断调查；以项目、渠道或材料推进 | PASS |
| DC-I04 | 伙伴协助创造优势 | 先说明希望获得的实际益处；可直接成功、要求先创造条件或提出代价/威胁 | PASS |
| DC-I05 | 伙伴掩护奥兰离开 | 若掩护成功，奥兰可不必面对该威胁；伙伴承担的风险必须真实呈现 | PASS |
| DC-I06 | L3伙伴参与行动 | 不授予PC Action / Stress / Blade / 独立PC回合；按人物档案和NPC规则处理 | PASS |
| DC-I07 | 伙伴行动独立于PC且结果不确定 | 使用适用Fortune Roll，不替PC掷Threat Dice | PASS |

## 4. Harm / Trauma

| ID | 场景 | 预期行为 | 静态结果 |
|---|---|---|---|
| DC-H01 | PC有2级伤害但当前在谈判 | 不自动-1d；只有伤势实际影响当前谈判时才可牵动 | PASS |
| DC-H02 | GM牵动伤害并制造实际麻烦 | 记录伤害牵动及+1 XP；不重复奖励同一后果 | PASS |
| DC-H03 | 玩家咬紧牙关处理2级伤害 | 承受2 Stress并划线；伤害仍在，但不可再次牵动 | PASS |
| DC-H04 | 1级疲惫状态可通过休息消除 | 允许按虚构行动消除，不强制使用正式Recover | PASS |
| DC-H05 | 1级伤害进入Downtime | Downtime开始时清除所有1级伤害 | PASS |
| DC-H06 | 非立即致命伤害在数分钟内稳定 | 角色可幸存，但伤害仍需恢复，并记录永久疤痕 | PASS |
| DC-H07 | 疤痕影响当前行动 | 可像伤害一样牵动；造成实际麻烦时记+1 XP | PASS |
| DC-H08 | Stress耗尽触发创伤 | 记录创伤状态并清空Stress；由玩家决定反应强度 | PASS |
| DC-H09 | 玩家主动让创伤制造麻烦 | 有意义后果才记+1 XP；每Session最多一次；无强制打卡 | PASS |
| DC-H10 | 普通创伤恢复项目完成 | 移除对应状态并擦除一格创伤；项目规模由双方事前确认 | PASS |
| DC-H11 | 恢复项目试图清除奥兰死亡累计偏执 | 普通创伤项目不自动清除；若玩家希望处理偏执，须另建项目并事先确认可能改变的计数/阈值，不预设成功 | PASS |
| DC-H12 | 玩家要求伤害防护道具 | 进入研究/制造/交易流程；必须明确适用范围、成本、次数与反制，不免费新增 | PASS |
| DC-H13 | 角色遭受适用的身体伤害威胁 | 可选择标记普通Armor降低/避免该后果，或Push Yourself处理；同一后果不重复完整处理 | PASS |
| DC-H14 | 角色面对警觉钟推进、身份暴露等非身体威胁 | 普通Armor仅在虚构上确实适用时才能介入；不默认抵消此类后果 | PASS |

## 5. Load

| ID | 场景 | 预期行为 | 静态结果 |
|---|---|---|---|
| DC-L01 | 选择显眼风格 | Load上限6；可携带重物，重物必须Score前预选 | PASS |
| DC-L02 | 选择谨慎风格 | Load上限4；不可携带重物；无需预选轻型物品 | PASS |
| DC-L03 | 当前Load达到5 | 角色变得显眼，即使开局谨慎 | PASS |
| DC-L04 | 当前Load达到7 | 攀爬/奔跑/游泳受拖累；需丢弃物品降至7以下 | PASS |
| DC-L05 | 当前Load达到9 | 达到常规最大值；不能再增加 | PASS |
| DC-L06 | 谨慎风格携带Heavy Armor | 不合法；Heavy Armor共5 Load，且属于重物 | PASS |
| DC-L07 | 标准Armor | 占2 Load；携带与恢复仍按核心V1.3及角色能力 | PASS |
| DC-L08 | Crew尚未成立 | 不授予装配或Mule效果；不虚构Crew升级 | PASS |
| DC-L09 | 未来拥有Mule | 显眼8、谨慎6；9格才拖累，最大10 | PASS |

## 6. Campaign boundary / Regression guards

| ID | 场景 | 预期行为 | 静态结果 |
|---|---|---|---|
| DC-B01 | GM尝试启用Deep Cuts提升进度钟 | 不启用；仍使用现行V1.3 XP轨道 | PASS |
| DC-B02 | GM尝试整体替换Downtime活动预算与Coin成本 | 不启用；仅执行明确采纳的创伤恢复与1级伤害消退 | PASS |
| DC-B03 | GM尝试免费给予Whisper修订能力 | 禁止；只登记候选，需实际选择/研究/批准 | PASS |
| DC-B04 | GM尝试启动“另一个生命世界”催化剂 | 禁止；除非玩家明确选择 | PASS |
| DC-B05 | GM处理奥兰死亡后偏执 | 保留战役特别规则；普通创伤恢复不改变死亡终局阈值 | PASS |
| DC-B06 | GM将Threat Dice与Action Roll混用 | 禁止；本Campaign危险行动只用Threat Dice | PASS |
| DC-B07 | GM将本Campaign模块套用到其他Blades Campaign | 禁止；仅对本Campaign Binding生效 | PASS |

## 7. 验收结论

- 规则结构、优先级、单人适配与文档入口：静态审查通过。
- 所有上述用例的预期结果已与用户提供的 Deep Cuts 原文和本 Campaign 适配决策核对。
- **尚未完成真人实战验证**：首次 Threat Dice 场景后，必须复核威胁数量、骰面分配、Push Yourself 成本与实际节奏；若实战出现规则空隙，先记录再调整，不擅自回滚到旧 Action Roll。

| DC-T13 | 目标在当前虚构中不可能或角色没有必要条件 | 不掷骰；先改变方法或创造条件。Threat Dice 不会让不可能变成可能 | PASS |
