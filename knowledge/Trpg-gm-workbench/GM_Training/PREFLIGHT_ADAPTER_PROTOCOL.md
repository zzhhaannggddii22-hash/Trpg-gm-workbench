# Preflight Adapter Protocol｜工程与 GM Preflight 适配契约

本协议定义共享服务端、系统适配器与 Campaign 声明之间的边界。通用层不得包含某个系统的规则版本、角色 ID、人物姓名、资源字段含义或开场文件名。

## 1. 两级 Preflight

1. **Engineering Preflight** 由服务端确定性执行：绑定身份、Manifest 结构、路径安全、文件存在性、检查点解析、系统适配器身份和适配器声明的校验。它只读取元数据与适配器要求的少量校验内容，不要求模型参与。
2. **GM Preflight** 由主 GM 模型执行。首轮获得工程检查摘要、GM 核心运行摘要、当前系统运行入口和 Campaign 准备资料。恢复 PC、NPC、场景、事件和信息边界后，按需补查具体缺口，再用 `complete_gm_preflight` 提交 READY、READY_WITH_LIMITS 或 BLOCKED。服务端以 `summary` 和 `known_limits` 生成玩家回执，这两项只填写可公开的信息。
3. **Start** 需要工程检查通过、当前资料指纹仍有效、存在匹配的 GM Preflight 完成回执，以及玩家明确授权。只有这一阶段才调用系统适配器初始化活动资源并进入场景。

Engineering Preflight 通过不等于 GM 已完成准备；GM Preflight 完成也不等于玩家已授权开场。

## 2. Campaign Manifest v2

Manifest 是本 Campaign 的数据声明，不是 Python 代码。最低字段：

- schema: trpg-campaign-preflight-manifest-v2
- campaign_id: 必须与目录名及 Session Binding 一致
- runtime_campaign_id: 检查点使用的运行身份
- system_id: 唯一绑定系统
- system_adapter: Systems/<system>/ 下的 Python 适配器相对路径
- preflight_read: 工程阶段必需文件；可声明 excerpt_chars 和 checkpoint
- read_on_start_only: 开场前必须存在、但在正式授权前不向 GM 注入正文的资料
- runtime_character_bindings: Campaign 角色与 Runtime Character / Sheet 的绑定
- campaign_adapter: 本战役特有的声明

campaign_adapter 支持：

- system_binding_path: 默认 SYSTEM_BINDING.md
- checkpoint_path: 默认 Runtime/state/campaign.json
- checkpoint_requirements: 按 checkpoint.binding.character_bindings、runtime_state.characters、runtime_state.damage_targets 声明必需 ID
- required_runtime_character_bindings: Manifest 中必须具备 runtime_character_id 和 sheet_id 的角色 ID
- file_assertions: 以 path + contains_all / regex_all 声明本战役准备门槛
- opening_source: 正式开场文件 path 与 context_sections
- opening_pc_profile: 开场前允许注入的 PC 文件及 sections
- opening_character_cards: 允许装配开场表演片段的人物卡路径
- gm_preflight_read: GM Preflight 正文读取清单，可指定 path、purpose、visibility、sections、section、max_chars、required
- quick_resource_state: 可选的系统资源初始化数据声明，由系统适配器解释
- restricted_sources: 敏感人物卡等来源的访问策略；按 gm_preflight、opening、live_context 等明确用途授权完整文件或精确章节。普通交互式读取默认拒绝受限来源。

所有路径必须是 Campaign 或绑定系统目录内的相对路径；服务端对解析后的真实路径再次做目录边界检查。GM_ONLY 与 PLAYER_CHARACTER 等 visibility 是上下文语义标签，不代表玩家可以看到资料。 受限资料必须在 restricted_sources 中声明允许的访问模式及章节；通用读取工具不因 GM 身份而自动获得全文权限，内部 Preflight、开场和现场上下文装配分别使用明确 access_mode。

## 3. 系统适配器接口

系统适配器位于当前系统目录下，例如 Systems/Daggerheart/Runtime/preflight_adapter.py。必须声明：

- SYSTEM_ID：必须与 Campaign Manifest 的 system_id 完全一致
- validate_preflight(campaign_root, manifest, checkpoint, system_binding)：返回字符串数组；列表非空表示系统级阻塞项
- build_quick_resource_state(campaign_root, manifest, checkpoint, checkpoint_sha256, created_at)：返回活动 Quick Resource State 对象；若系统不需要共享 Quick Resource State，可返回 None
- GM_PREFLIGHT_SOURCES：可选系统级 GM 准备资料列表，每项可指定 path、sections、purpose、required

系统适配器可以理解自己的规则版本、资源模型和角色数据格式；不得读取或修改其他 Campaign，不得自行授权开场，不得直接写入服务端 Session 数据库。资源快照由适配器构建，最终持久化和幂等门禁由通用服务端负责。

## 4. Campaign 专属规则

角色名单、人物卡路径、PC/NPC 身份、启动条件、必需检查点 ID、开场文件和本战役的文件内容断言全部属于 Campaign Manifest。不得在 server/app.py 中写入具体角色名、角色 ID、战役 ID、Session 文件名或规则文本标记。

## 5. GM 核心运行摘要保护

GM_FILES 中已整理好的基础运行摘要是不可压缩的运行索引。服务端必须原样提取指定运行章节；预算不足时拒绝发送上游请求，不得二次摘要、截断或静默延后。历史聊天摘要属于另一层数据，不能与 GM 核心运行摘要混淆。

## 6. 可追溯性

Engineering Preflight 回执至少记录 Manifest、checkpoint、system adapter、Session state revision 和 GM Preflight 资料指纹。GM Preflight 回执只有在这些指纹与当前状态一致时才可用于 Start。任何依赖来源发生变化，都需要重新准备。

工具读取和模型自述不能取代来源读取；GM Preflight 结论必须基于本次实际装配资料，并区分已知事实、未知项和受限项。