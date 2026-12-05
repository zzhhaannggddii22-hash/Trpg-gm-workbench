# Cairn 2e 工作台接入准备

## 验证范围

采用 Cairn Second Edition。首次验证使用合成角色和固定骰面，覆盖一次有风险的属性豁免、一次伤害事务和断线后恢复。正式战役仍在准备阶段，开局需玩家明确授权。

| 用途 | 入口 | 已有条件 |
|---|---|---|
| 有人物卡的战役候选 | [CA01_Zaf／Escape to Blackboot Bog](../../../Campaigns/CA01_Zaf/PREFLIGHT_REPORT.md) | Zaf 为玩家角色，茱比洛为拥有独立资源的 L3 队员。凯瑟琳休止，Lorenz 是护送对象。保留既有建卡结果与本桌已批准裁定。 |
| 隔离短团 | [Twin Lakes VR／CAS-1](../../../Campaigns/TEST_ONLY_Cairn_VR_Twin_Lakes/CANDIDATE_VALIDATION_MANIFEST.md) | 双人冒险，用户的 PC 与凯瑟琳各有完整账本。两张卡确认后才可作为实际输入。 |

## 规则来源和执行边界

- **普通行动与豁免。** 先按虚构条件判断是否有真实风险，再从当前角色状态取 STR、DEX 或 WIL。GM 使用 [CR-SAVE](../Rule_Reference/CORE_RULES_RUNTIME.md#cr-save属性豁免--verified_core) 和 [Warden 规则索引](../Rule_Reference/WARDEN_GUIDE_INDEX.md)。仅在需要核对特殊效果、版本冲突或速查缺项时，定位 [官方 Cairn 2e 玩家手册](https://cairnrpg.com/second-edition/players-guide/) 或 [监守手册](https://cairnrpg.com/second-edition/wardens-guide/) 的相关小节。
- **伤害。** 从适用护甲和当前 HP/STR 开始，沿 [CR-DAMAGE-TX](../Rule_Reference/CORE_RULES_RUNTIME.md#cr-damage-tx伤害事务与状态提交--verified_core--workbench-transaction) 分支。普通攻击直接进入伤害。恰好归零、溢出，以及库存满导致的零 HP 使用各自的规则。
- **模组。** EBB 的路线时间和八小时边界只来自该战役已批准资料。Path 7 计一小时，恰好八小时抵达算及时。CAS-1 使用自己的旅行和事件触发。开场素材见 [EBB 玩家入口](../../../Campaigns/CA01_Zaf/MODULES/EBB_Escape_to_Blackboot_Bog/PLAYER_START.md) 和各模组准备资料。
- **工作台。** 复用战役绑定、按需加载、玩家确认、检定回执、版本与事件校验、归档恢复。Cairn 适配器负责豁免语义、伤害分支和资源字段。一次已保存的伤害事务应携带同一事件标识和骰面，恢复时先查回执再继续。

## 第一轮验收输入

以下为合成数据。前四组只验证目标规则，最后两组验证工作台接线。

| 场景 | 输入 | 预期 |
|---|---|---|
| 豁免边界 | DEX 13，分别投出 13、14、自然 1、自然 20 | 13 和 1 成功。14 和 20 失败。 |
| 护甲完全抵消 | HP 2、Armor 1，伤害骰 1 | HP 与 STR 无变化。 |
| HP 恰好归零 | HP 2、Armor 1，伤害骰 3 | HP 为 0，按实际损失 2 查 Scars。 |
| 伤害溢出 | HP 2、STR 6、Armor 1，伤害骰 5 | HP 为 0，STR 为 4，Critical Damage 使用新 STR。溢出使 STR 归零时直接进入死亡分支。 |
| 刷新与重试 | 结算已保存，确认响应在返回前丢失 | 凭原事件标识取回结果，资源只结算一次。 |
| 系统与模组隔离 | 请求读取另一桌的参数或模组特例 | 工作台拒绝跨桌输入。本桌仍能读取锁定版本的速查章节。 |

## 本轮准备结果

20 项状态协议参考测试与 5 项文件持久化合约测试通过。Windows 验证了进程中断后的恢复与去重。目录元数据的刷盘检查仍由 POSIX 路径覆盖。

下一阶段从独立的 Cairn 2e 豁免入口开始，再验证伤害、Scars、Critical Damage 和工作台数据库恢复。现有参考模型与此处的验收输入供接入测试使用。
