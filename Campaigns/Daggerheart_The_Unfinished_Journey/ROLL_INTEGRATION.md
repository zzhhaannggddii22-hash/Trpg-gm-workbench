# Daggerheart 检定器｜角色卡绑定说明

状态：DATA_CONTRACT_READY / CHAT_RUNTIME_BRIDGE_PENDING

## 角色数据源
正式角色卡：[`PC_CANGFA.md`](PC_CANGFA.md)
角色显示名：藏法

## 检定数据映射
- 属性：本能、风度、灵巧、知识、敏捷、力量。
- 经历：高城社交礼仪 +2；实战自保 +2。
- 施法属性：本能。
- 职业：术士；子职业：原初起源。
- 等级：1；Tier：1。
- 武器、护甲、领域卡与职业能力：以人物卡和经核验的中文版 1.3 卡面数据为准。
- HP、Stress、Hope、Evasion、Proficiency、阈值、护甲格等动态/运行数值：必须从完整人物卡数据读取并持续更新。

## 运行要求
- 行动检定按所用属性与适用经历构成骰池；不得无理由叠加不相关经历。
- 攻击、施法、反应、伤害与资源结算按检定器既有规则实现执行。
- 检定结果、Hope/Fear 归属、Stress 变化、伤害与状态应返回结构化结果，并更新本战役 Session State。
- GM 不应手工重算已经由检定器成功执行的同一项结算。
- 不得以此绑定说明代替规则原文；遇到规则字段缺失或版本差异时暂停该字段并核对中文版 1.3。

## 集成边界
既有 Daggerheart 检定器实现曾包括 `roll_runtime.py`、`test_daggerheart_roll_runtime.py`、`HOST_INTEGRATION.md`，并定义过 `DaggerheartRollCard` / `DaggerheartDamageCard` 数据契约。此前状态记录显示：规则执行器与测试存在，但角色卡数据绑定、生产 Runtime 调用和 ChatGPT 聊天 UI 宿主桥接尚未完成。

本战役仓库目前保存角色卡数据源与上述绑定契约；这不等于聊天运行时已经真正调用了外部 Python 执行器。不得向玩家声称已经自动接通。完成实际调用还需要在可执行的宿主集成层接入检定器，并验证返回值与 Session State 的同步。

## 当前未核验字段
长杖与法师布衣的中文版 1.3 卡面名称、攻击属性、伤害骰、护甲值，以及角色完整运行数值。保留玩家已选装备，不得擅自替换。
