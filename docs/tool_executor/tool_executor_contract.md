# Tool Executor 协议（v2）

## 1. 版本约束

- 协议版本：`v2`
- 作用域：`src/tool_executor/*`

`v2` 协议对象必须包含 `schema_version`（在结果对象中体现）。

## 2. 核心数据结构

### 2.1 ToolCallRequest

字段：

- `tool_name: str` 工具名（支持 `name`、`builtin:name`、`builtin.name`）
- `arguments: dict` 工具入参
- `call_id: str` 调用 ID（可空，执行器会补齐）
- `metadata: dict` 扩展元数据

### 2.2 ToolCallResult

字段：

- `schema_version: "v2"`
- `tool_name: str`
- `call_id: str`
- `success: bool`
- `attempts: int`
- `output: any`
- `error: ToolError | null`
- `routed_source: str`
- `sandbox: str | null`
- `duration_ms: float`
- `metadata: dict`

### 2.3 ToolError

字段：

- `error_type: str`
- `message: str`
- `retryable: bool`
- `details: dict`

### 2.4 ToolDefinition

字段：

- `name`
- `source`（`builtin/mcp/special`）
- `handler`
- `readonly`
- `approval_required`
- `sandbox`
- `retry_attempts`
- `retry_backoff_seconds`
- `degrade_to`
- `timeout_seconds`
- `aliases`

## 3. 配置文件规范（tools.v2.json）

顶层字段：

- `schema_version: "v2"`
- `tools: list[object]`

工具对象关键字段：

- `name`
- `source`
- `handler`（格式：`python.module:path`）
- `readonly`
- `approval_required`
- `sandbox`
- `retry_attempts`
- `degrade_to`
- `timeout_seconds`
- `aliases`
- `enabled`

## 4. 执行策略

- 只读工具：默认 `sandbox=none`；当工具配置显式声明 `process/nsjail` 时，按配置执行
- 非只读工具：进入执行编排层，统一处理审批、沙箱、重试与降级
- 审批未通过：返回 `ApprovalDenied`
- 调用异常：封装为 `ToolError`

## 4.1 Shell 工具约定（v2）

- shell 工具名：`shell_list_directory` / `shell_read_file` / `shell_write_file` / `shell_environment_info`
- 注册位置：`src/tool_executor/config/tools.v2.json`
- 适配入口：`src/tool_executor/adapters.py`
- 默认策略：
  - 读工具：`readonly=true`，可配置 `sandbox=process/nsjail`
  - 写工具：`readonly=false`，建议 `approval_required=true`
- 安全边界：
  - 路径越界检查与写权限校验由 `src/execution/shell_tools/base.py` 统一处理
  - 命令执行统一经 `execution.run_command`，复用沙盒后端

## 4.2 Duel 工具约定（v2）

- 工具名：`generate_duel_cases` / `run_duel`
- 注册位置：`src/tool_executor/config/tools.v2.json`
- 适配入口：`src/tool_executor/adapters.py`
- 执行实现：`src/execution/duel_case_generator.py`、`src/execution/duel_runner.py`
- 输出原则：
  - `run_duel` 仅返回 `top_k` 个失败明细，避免评审上下文膨胀
  - 失败明细必须包含 `error_type` 与 `message`

## 5. 兼容策略

- `v2` 内允许新增可选字段
- 删除/重命名现有字段属于不兼容变更，需升级 `v3`
