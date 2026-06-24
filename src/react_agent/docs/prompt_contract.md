# react_agent Prompt 契约（v2）

本文档描述 `react_agent` 当前的“提示词-工具解耦”设计，重点是：

- 提示词不硬编码具体工具名；
- 工具目录由运行时注入；
- 支持多 profile，便于后续 A/B 实验；
- 不再保留旧版单文件提示词兼容链路。

## 1. 配置文件与 Profile

默认配置文件：

- `src/react_agent/prompts/config.json`

当前 `schema_version` 为 `v2`，支持多个 profile，统一采用组件化模式。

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

## 2. A/B 实验入口

通过环境变量切换：

- `RA_PROMPT_PROFILE`：选择 profile（如 `default` / `ab_compact_v1`）
- `RA_PROMPT_CONFIG_PATH`：指定另一份配置文件（便于实验分支并行）

建议：

- 稳定链路使用 `default`；
- 实验链路新增 profile，不直接覆盖 `default`。

## 3. Runtime Tool Catalog 注入

运行时会在 **system prompt** 注入可调用工具列表（含 `name/readonly/description`），示例结构：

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
- `user_prompt` 不再重复携带 `available_tools`，避免上下文重复。

## 4. User Prompt 核心字段

每轮 `user_prompt` 至少包含：

- `schema_version`: 固定 `v2`
- `task`: 固定 `react_loop_step`
- `turn_index`
- `policy`: 预算参数
- `problem`: 题目信息
- `retrieved_memories`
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

写文件类工具约束：

- 规范写法：把完整代码正文放在 `tool_arguments.content`
- 兼容字段：`code`、`final_code`、`candidate_code`、`oracle_code`、`source`、`text`
- 运行时会优先折叠为标准字段 `content`，避免模型因字段名漂移导致首轮写入失败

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

## 6. Schema 注入

提示词模板支持 `{schema}` 占位符，运行时会从 Pydantic 模型自动生成 JSON Schema 并注入：

- `generate_schema_text()` 函数从 `Pydantic BaseModel` 生成 JSON Schema 文本。
- 递归展开 `$ref` 嵌套模型（如 `ScoreCard` 嵌套在 `ScoreAgentResult` 中）。
- 模型字段变更时，提示词自动同步，无需手动更新。

示例：`{schema}` 在模板中会被替换为：

```json
{
  “type”: “object”,
  “properties”: {
    “code”: {“type”: “string”, “description”: “完整 Python 代码”},
    “approach”: {“type”: “string”, “description”: “解题思路”}
  },
  “required”: [“code”]
}
```

## 7. 设计收益

- 降低”提示词与工具名强绑定”带来的维护成本。
- 新增工具时通常只需：
  - 注册工具；
  - 放行白名单；
  - 无需重写系统提示词骨架。
- A/B 实验只需切 profile，不需要改运行时主流程。
- Pydantic 模型变更自动传播到提示词，消除手动同步成本。
