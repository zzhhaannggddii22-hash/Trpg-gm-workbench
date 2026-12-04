# Python Runtime Bootstrap Protocol

> 目的：只在当前游戏确实需要 Python 规则执行时，装载该系统的权威代码。Python 内存只在当前内核生命周期内有效。
> 原则：单人跑团优先简单、直接、可复用；不为工程完整感增加无收益步骤。

## 运行摘编

系统声明需要 Python 且本轮命中适用例外时，经受支持的本地适配器加载或恢复。先核对系统、运行实例及版本。普通行动复用当前状态。不可用的能力只影响依赖它的运行步骤。

## 1. 何时装载

仅在以下情况装载或初始化：
- 当前 Session 将实际使用 Python Runtime；
- 当前 Python 内核已重置；
- 系统规则版本或 Runtime 源码发生变化。

不因 TRPG 对话开始就无条件加载所有系统 Runtime。已在当前内核成功导入的模块，在内核存活期间直接复用。

## 2. 基本装载方式

1. 从当前 Campaign 入口确认系统、规则版本和该系统声明的 Runtime 入口。
2. 读取该系统 Runtime 调用说明及其声明的必要依赖。
3. 将完整权威源码和依赖装入当前 ChatGPT Python 内核；不使用摘要或手写替代实现。
4. 导入一次并保留模块；普通行动不重新读取源码、不重新导入、不重复检查协议。
5. 只有内核重置、源码/规则版本变化或实际执行错误指向加载问题时，才重新装载受影响部分。
6. 动态 Campaign 状态仍来自该 Campaign 指定的权威状态源；不要把旧的动态资源值当作永久缓存。

不要求普通游戏恢复运行测试、回归测试、healthcheck、源码哈希或字节长度核验。只有用户明确要求工程测试时才执行测试。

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

- 规则、Runtime 源码和 Campaign 状态的仓库入口为 zzhhaannggddii22-hash/Trpg-gm-workbench 的 main 分支。
- 当前 Python 内核是检定执行环境；chat_runtime_cli.py 与 roll_runtime.py 是权威执行代码。需要执行时完整装载一次并复用。
- 不执行 GitHub Actions Runtime，不调用旧 Actions Bridge，不轮询 workflow，也不把 Actions 作为故障回退路径。
- Python Runtime 负责规则计算和生成结果；Host 负责向 Runtime 提供当前 Campaign 状态，并在状态确实改变时将完整状态与结果回执一起保存到 Campaign。
- 同一活动对话中，保留当前已确认的 Campaign revision 和 Runtime 状态；每次成功保存后更新本地运行快照，不重复读取相同状态文件。
- 新对话/内核重置时，从 Campaign 权威状态恢复一次；不额外运行 read_status、healthcheck 或整套测试来重复证明同一状态。
- 若本地 Runtime 未能装载或执行失败，只暂停依赖该执行的检定/状态变更；不要改用 GitHub Actions、手工编造骰面或另建资源账本。

## 5. 其他系统

其他系统保持独立。可以使用自己的 Python Runtime、少量通用辅助函数，或在简单机制下直接按系统规则处理。不得为了统一架构而复制 Daggerheart 的类、CLI、状态结构或事务流程。
