# mini_codex4lc Prompt 契约（v2）

## 1. 配置文件

默认配置：`src/mini_codex4lc/prompts/config.json`

每个 profile 至少要声明 6 个状态级提示词模板：

- `state_analyze_system`
- `state_implement_system`
- `state_base_test_system`
- `state_duel_generate_system`
- `state_duel_validate_system`
- `state_finalize_system`

## 2. Prompt 设计要求

每个状态的提示词都要明确：

- 当前状态目标是什么
- 哪些动作允许做
- 哪些工具允许用
- 什么条件下才能结束当前状态
- 下一步只允许去哪些状态

## 3. `duel_generate` 状态提示词特别约束

`state_duel_generate_system.md` 需要明确要求模型：

- 产出可用的暴力 / 基准程序
- 关注“小范围可对拍样例”
- 补充个别极端样例
- 最终通过 `generate_duel_dataset` 落盘，而不是只给一堆自然语言描述

## 4. `implement` 状态提示词特别约束

`state_implement_system.md` 需要明确要求模型：

- 进入 `implement` 后先读模板库根目录 `README.md`
- 当实现结构不稳定、题目属于竞赛题或需要熟悉模板时，优先使用模板探索工具
- 推荐顺序：
  - `shell_read_file(path='README.md')`
  - `shell_list_directory(...)` 或 `shell_search_text(...)`
  - `shell_read_file(path='<category>/<file>.py')`
- 不允许把这些 shell 工具当成普通项目文件浏览器
- 运行时会把 `workspace_root` 固定到仓库根目录 `templates/`
- 模型看到的路径是相对 `templates/` 的相对路径，不写 `templates/` 前缀

## 5. User Prompt 核心字段

由运行时拼装，常见字段有：

- `schema_version`
- `state`
  - 当前状态名、目标、允许工具、允许迁移
- `policy`
  - 最大步数、最大错误数、观察窗口等
- `problem`
  - 题目描述、签名、样例、约束
- `retrieved_memories`
  - 命中记忆（若开启）
- `working_state`
  - 当前代码、当前摘要、上一轮结果
  - 若做过模板探索，还会包含最近一次模板列目录 / 搜索 / 读文件摘要
- `trace_tail`
  - 近期轨迹，用于保持上下文连续

## 6. 模型输出协议

公共字段：

- `schema_version`
- `action_type`
- `thought`

### 6.1 `tool_call`

必填：

- `tool_name`
- `tool_arguments`

### 6.2 `state_done`

必填：

- `state_summary`

可选但常见：

- `next_state`
- `candidate_code`
- `oracle_code`
- `approach`
- `time_complexity`
- `space_complexity`

### 6.3 `final_answer`

必填：

- `final_code`

## 7. 容错策略

- `action_type` 写成状态名时，会被归一为 `state_done`。
- `action_type` 缺失时：
  - 有 `tool_name` -> 推断为 `tool_call`
  - 有 `final_code` -> 推断为 `final_answer`
  - 有 `state_summary / candidate_code / next_state` -> 推断为 `state_done`
