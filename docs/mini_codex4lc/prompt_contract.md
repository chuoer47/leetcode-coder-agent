# mini_codex4lc Prompt 契约（v2）

本文档描述 `mini_codex4lc` 当前的“提示词-工具解耦”设计，重点是：

- 提示词不硬编码具体工具名；
- 工具目录由运行时注入；
- 支持多 profile，便于后续 A/B 实验。

## 1. 配置文件与 Profile

默认配置文件：

- `src/mini_codex4lc/prompts/config.json`

当前 `schema_version` 为 `v2`，支持多个 profile。每个 profile 可使用两种模式。

### 1.1 组件化模式（推荐）

可配置键：

- `react_loop_system_core`
- `react_loop_tooling_rules`（可选）
- `react_loop_output_contract`（可选）
- `react_loop_examples`（可选）

运行时会按顺序组装 system prompt：

1. `core`
2. `tooling_rules`（若有）
3. Runtime Tool Catalog（自动注入）
4. `output_contract`（若有）
5. `examples`（若有）

### 1.2 兼容模式（legacy）

若 profile 仅配置：

- `react_loop_system`

则按旧模式加载该单文件提示词，并在末尾自动追加 Runtime Tool Catalog。

## 2. A/B 实验入口

通过环境变量切换：

- `MC4LC_PROMPT_PROFILE`：选择 profile（如 `default` / `ab_compact_v1`）
- `MC4LC_PROMPT_CONFIG_PATH`：指定另一份配置文件（便于实验分支并行）

建议：

- 稳定链路使用 `default`；
- 实验链路新增 profile，不直接覆盖 `default`。

## 3. Runtime Tool Catalog 注入

运行时每轮会注入可调用工具列表（含 `name/readonly/description`），示例结构：

```json
{
  "available_tools": [
    {
      "name": "workspace_run_solution_tests",
      "readonly": false,
      "description": "执行本次 run workspace/solution.py 的基础测试"
    }
  ]
}
```

约束：

- 模型只允许从该目录里选 `tool_name`；
- 未出现在目录中的工具名，会被运行时拒绝。

## 4. User Prompt 核心字段

每轮 `user_prompt` 至少包含：

- `schema_version`: 固定 `v2`
- `task`: 固定 `react_loop_step`
- `turn_index`
- `policy`: 预算参数
- `problem`: 题目信息
- `retrieved_memories`
- `available_tools`
- `working_state`
- `loop_metrics`
- `trace_tail`

## 5. 模型输出协议

公共字段：

- `schema_version`: 固定 `v2`
- `action_type`: `tool_call` 或 `final_answer`
- `thought`: 必填

### 5.1 `tool_call`

必填：

- `tool_name`
- `tool_arguments`（对象）

可选（用于记录工作态）：

- `candidate_code`
- `oracle_code`
- `approach`
- `time_complexity`
- `space_complexity`

### 5.2 `final_answer`

可选：

- `final_code`（若 workspace 已有可用代码可省略）
- `approach`
- `time_complexity`
- `space_complexity`

## 6. 设计收益

- 降低“提示词与工具名强绑定”带来的维护成本。
- 新增工具时通常只需：
  - 注册工具；
  - 放行白名单；
  - 无需重写系统提示词骨架。
- A/B 实验只需切 profile，不需要改运行时主流程。
