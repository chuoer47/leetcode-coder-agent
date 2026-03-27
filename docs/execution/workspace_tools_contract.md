# Workspace Tools 协议（v1）

本协议描述 `src/execution/workspace_tools/` 的“运行级 workspace 工具”。

目标：

- 为 LLM 提供“固定 run_root 下的文件读写 + 补丁修改 + 测试/对拍”能力。
- 工具**不暴露文件路径参数**，只暴露固定文件名（`solution.py/oracle.py/gen_cases.py/cases.json`）。
- 每次工具调用建议落盘审计产物，便于回溯（patch/observation）。

## 1. RunRoot 目录结构

对每次运行（run），运行时会创建：

- `run_root/workspace/`
  - `solution.py`：候选解（主解）
  - `oracle.py`：对拍 oracle（可选）
  - `gen_cases.py`：自定义数据生成脚本（可选）
  - `cases.json`：对拍输入集合（由工具生成/写入）
- `run_root/patches/`
  - `step_XXXX.diff`：补丁审计落盘（当调用 `workspace_apply_unified_diff`）
- `run_root/observations/`
  - `step_XXXX.json`：工具观测审计落盘（每次工具调用建议写入）

说明：

- `step_XXXX` 由上层运行时传入 `__audit_step__`（通常等于 ReAct 的 turn_index）。
- `observations` 的字段会包含 `tool_name/call_id/status/...`，便于追踪“哪一步做了什么”。

## 2. 白名单文件约束

workspace 工具只允许读写以下文件（白名单）：

- `solution.py`
- `oracle.py`
- `gen_cases.py`
- `cases.json`

不允许访问子目录、上级目录或其它任意路径。

## 3. 工具接口（抽象）

> 注意：对 LLM 暴露的 tool_name 在 `Tool Executor` 配置中定义（如 `workspace_write_solution`），具体 handler 由执行层实现。

### 3.1 写入工具

- `workspace_write_solution`
- `workspace_write_oracle`
- `workspace_write_gen_cases`

入参核心字段：

- `content`：完整文件文本（规范字段）

兼容字段：

- `code`
- `final_code`
- `candidate_code`
- `oracle_code`
- `source`
- `text`

说明：

- 对外推荐始终使用 `content`
- 执行层会兼容常见别名，减少模型因字段漂移导致的写入失败

输出核心字段：

- `filename`：写入的文件名
- `bytes_written`：写入字节数

### 3.2 读取工具

- `workspace_read_solution`
- `workspace_read_oracle`
- `workspace_read_gen_cases`

入参字段：

- `start_line`：起始行（1-based）
- `end_line`：结束行（0 表示读到结尾）
- `max_chars`：最大返回字符数（超出会截断并标记）

输出核心字段：

- `filename`：读取的文件名
- `line_start`：实际起始行
- `line_end`：实际结束行（或 `null`）
- `total_lines`：文件总行数
- `content`：文本片段（可能截断）
- `truncated`：是否截断

### 3.3 补丁工具（Unified Diff）

- `workspace_apply_unified_diff`

入参核心字段：

- `patch_text`：unified diff 文本

强约束：

- 只能修改白名单文件。
- 不允许重命名/复制/创建/删除文件（禁止 `/dev/null`、`rename from/to` 等）。
- patch 路径必须是单文件名（例如 `solution.py`），不允许 `../` 或包含目录分隔符。

输出核心字段：

- `applied`：是否应用成功
- `changed_files`：受影响的文件名列表
- `stats`：简单行数统计（`added/deleted`）
- `patch_path`：审计落盘 patch 文件路径（`run_root/patches/step_XXXX.diff`）

### 3.4 运行测试

- `workspace_run_solution_tests`

行为：

- 读取 `workspace/solution.py` 并按题目 `function_name` + `tests` 执行。

输出核心字段：

- `total/passed_count/failed_count/pass_ratio/elapsed_ms`
- `runtime_error_type/runtime_error`
- `results[]`（逐用例结果；上层可做摘要裁剪以避免上下文膨胀）
- `all_passed`

### 3.5 对拍数据集生成与对拍

- `workspace_generate_duel_dataset`
- `workspace_run_duel`

`workspace_generate_duel_dataset`：

- 输入通常来自题目样例 `tests` 的 input 部分（上层可注入 `base_tests`/`base_inputs`）。
- 输出会落盘：
  - `run_root/duel/duel_dataset.json`：完整数据集（审计/复用）
  - `run_root/workspace/cases.json`：对拍输入集合（运行对拍读取该文件）

`workspace_run_duel`：

- 读取：
  - `workspace/solution.py`
  - `workspace/oracle.py`
  - `workspace/cases.json`
- 输出建议只保留失败摘要（`top_k` mismatches），避免把大量 case 灌入评审上下文。

## 4. 审计落盘（建议开启）

每次工具调用，上层应传入：

- `__audit_step__`：整数 step（例如 turn_index）
- `__call_id__`：调用 ID（用于观测关联）

工具实现会落盘：

- `run_root/observations/step_XXXX.json`
- 若调用补丁工具，还会落盘：
  - `run_root/patches/step_XXXX.diff`

## 5. 关键实现位置

- `src/execution/workspace_tools/layout.py`
- `src/execution/workspace_tools/audit.py`
- `src/execution/workspace_tools/service.py`
