# mini_codex4lc Prompt 契约（v2）

本契约描述 `mini_codex4lc` 在“单 ReAct loop”模式下的提示词配置与 I/O 协议。

## 1. 配置文件

默认配置：

- `src/mini_codex4lc/prompts/config.json`

当前 `default` profile 只需要声明一个系统提示词键：

- `react_loop_system`

对应默认模板文件：

- `src/mini_codex4lc/prompts/templates/react_loop_system.md`

## 2. System Prompt 设计要求

`react_loop_system` 必须明确：

- 运行模式是“循环”，不包含外部状态机编排。
- 输出只能是一个 JSON 对象，且必须可被 JSON 解析。
- `action_type` 只能是：
  - `tool_call`
  - `final_answer`
- `tool_call` 时如何填 `tool_name/tool_arguments`。
- `final_answer` 时如何填 `final_code`（顶层函数名等于题目 `function_name`，不输出 `class Solution`）。
- 模板检索必须走 `template_retrieve(query)`，并说明其返回结构。

## 3. User Prompt 核心字段

由运行时拼装后作为 `user_prompt` 传入模型，通常包含：

- `schema_version`
  - 固定 `"v2"`。
- `task`
  - 固定 `"react_loop_step"`。
- `turn_index`
  - 当前轮次（从 1 开始）。
- `policy`
  - 预算与关键参数，例如 `max_steps/max_tool_errors/observation_window` 等。
- `problem`
  - 题目元信息：`slug/title/description/function_name/signature/constraints/sample_tests`。
- `retrieved_memories`
  - 记忆检索命中结果（若开启）。
- `available_tools`
  - 当前允许使用的工具列表（运行时白名单过滤后的结果）。
- `working_state`
  - 当前 workspace 状态（是否写入 solution/oracle、补丁次数）、上一次运行摘要、对拍数据摘要、模板检索结果等。
- `loop_metrics`
  - 运行时统计，例如剩余步数、累计工具错误数等。
- `trace_tail`
  - 近期轨迹（工具调用与观测摘要），用于上下文连续性。

## 4. 模型输出协议

公共字段：

- `schema_version`: 必填，固定 `"v2"`
- `action_type`: 必填，`tool_call` 或 `final_answer`
- `thought`: 必填（建议简洁）

### 4.1 `tool_call`

必填字段：

- `tool_name`
- `tool_arguments`（对象）

可选字段（用于更新运行时 working_state）：

- `candidate_code`
- `oracle_code`
- `approach`
- `time_complexity`
- `space_complexity`

### 4.2 `final_answer`

可选字段：

- `final_code`
  - 若省略，表示代码已经通过工具写入 `workspace/solution.py`。

- 其他可选字段：

- `approach`
- `time_complexity`
- `space_complexity`

## 5. 协议容错

运行时对以下情况做轻量容错：

- 代码字段可能被模型输出为转义字符串（包含 `\\n`），运行时会尝试解码还原为真实换行。
- `action_type` 缺失时：
  - 有 `tool_name` -> 推断为 `tool_call`
  - 有 `final_code` -> 推断为 `final_answer`

注意：为稳定性起见，依然强烈建议模型按协议显式输出 `action_type`。
