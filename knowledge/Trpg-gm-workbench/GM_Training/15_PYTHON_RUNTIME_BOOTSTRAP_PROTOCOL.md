# Python Runtime Bootstrap Protocol

> 目的：只在当前游戏确实需要 Python 规则执行时，装载该系统的权威代码。Python 内存只在当前内核生命周期内有效。
> 原则：单人跑团优先简单、直接、可复用；不为工程完整感增加无收益步骤。

## 运行摘编

系统声明需要 Python 且本轮命中适用例外时，经受支持的本地适配器加载或恢复。先核对系统、运行实例及版本。普通行动复用当前状态。不可用的能力只影响依赖它的运行步骤。

## 1. 何时装载

当前系统声明需要 Python 且本轮命中实际例外时装载。内核重置、规则或源码变化后按需恢复，活动内核复用有效模块。

## 2. 基本装载方式

按 Campaign 绑定确定系统、版本与执行入口。读取专属调用说明，加载完整权威代码和必要依赖。内核、版本变化或实际加载出错时定向重载。运行状态来自 Campaign 权威来源。开发诊断按实际工程任务触发。

## 3. 系统声明

使用 Python 的系统只需说明：
- Runtime 入口文件；
- 调用方式和必要依赖；
- 对应规则版本；
- 动态状态来源；
- 状态变化如何保存；
- 已知限制。

不强制采用统一接口、统一状态结构或额外 Host 架构。

## 4. Daggerheart

中文版 1.3 / Core Set 从 [系统入口](../Systems/Daggerheart/README.md) 和 [快速路径 §7](../Systems/Daggerheart/Runtime/RUNTIME_PERFORMANCE_FAST_PATH.md) 确定是否调用 Python。普通检定与资源增量使用 Quick Resource State。命中例外才按 [本地执行协议](../Systems/Daggerheart/Runtime/LOCAL_PYTHON_RUNTIME_EXECUTION.md) 装载 `chat_runtime_cli.py` 与 `roll_runtime.py`，用当前 Quick Resource State 及权威检查点构造执行状态，复用一致的实例。核验实际差分后并回活动状态，按 [聊天调用协议](../Systems/Daggerheart/Runtime/CHAT_RUNTIME_CALL_PROTOCOL.md) 的时机保存检查点。内核重置按最新权威状态恢复。执行失败仅暂停依赖项，沿专属协议保留骰面/回执并处理恢复。

## 5. 其他系统

其他系统保持独立。可以使用自己的 Python Runtime、少量通用辅助函数，或在简单机制下直接按系统规则处理。不得为了统一架构而复制 Daggerheart 的类、CLI、状态结构或事务流程。
