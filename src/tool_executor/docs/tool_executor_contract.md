# Tool Executor 协议（v2）

本文档描述 `src/tool_executor/` 的稳定协议。

## 1. 协议版本

- 当前版本：`v2`
- 作用范围：`src/tool_executor/*`

## 2. 核心数据结构

### 2.1 `ToolCallRequest`

字段：

- `tool_name`
  - 要调用的工具名。
  - 支持别名，路由阶段会统一解析。
- `arguments`
  - 工具入参，必须是字典。
- `call_id`
  - 调用 ID；可空，执行器会补默认值。
- `metadata`
  - 调用侧附加元数据。

### 2.2 `ToolCallResult`

字段：

- `schema_version`
  - 当前固定为 `v2`。
- `tool_name`
  - 最终执行的工具名。
- `call_id`
  - 本次调用 ID。
- `success`
  - 是否成功。
- `attempts`
  - 实际尝试次数，包含重试。
- `output`
  - 成功时的工具输出。
- `error`
  - 失败时的结构化错误。
- `routed_source`
  - 该工具来自哪里，例如 `builtin`。
- `sandbox`
  - 实际使用的沙盒策略；只读工具可能为空。
- `duration_ms`
  - 工具总耗时。
- `metadata`
  - 执行附加信息。

### 2.3 `ToolError`

字段：

- `error_type`
  - 错误类型，供上层分类处理。
- `message`
  - 错误文本。
- `retryable`
  - 是否适合自动重试。
- `details`
  - 额外结构化信息。

### 2.4 `ToolDefinition`

字段：

- `name`
  - 规范工具名。
- `source`
  - 工具来源，如 `builtin / mcp / special`。
- `handler`
  - Python 处理函数路径。
- `readonly`
  - 是否只读工具。
- `approval_required`
  - 是否需要审批。
- `sandbox`
  - 建议沙盒策略。
- `retry_attempts`
  - 最大重试次数。
- `retry_backoff_seconds`
  - 重试间隔。
- `degrade_to`
  - 失败后可降级到哪个工具。
- `timeout_seconds`
  - 单次工具超时。
- `aliases`
  - 工具别名列表。

## 3. 配置文件 `tools.v2.json`

顶层字段：

- `schema_version`
  - 当前固定 `v2`。
- `tools`
  - 工具配置数组。

每个工具对象至少要明确：

- `name`
- `source`
- `handler`
- `readonly`

## 4. 执行策略

### 4.1 只读工具

- 默认可直接执行。
- 若配置了 `sandbox=process/nsjail`，则仍走执行编排层。

### 4.2 有副作用工具

- 进入执行编排层。
- 统一处理审批、沙盒、重试、降级。

### 4.3 错误处理

- 审批未通过：返回 `ApprovalDenied`
- 调用异常：封装成 `ToolError`
- 业务层使用 `ToolExecutionService.invoke_or_raise(...)` 时，会再映射为 Python 异常

## 5. 特殊工具约定

### 5.1 Shell 工具

- `shell_list_directory`
- `shell_read_file`
- `shell_search_text`
- `shell_write_file`
- `shell_environment_info`

约束：

- 路径越界检查由 `execution.shell_tools.base` 统一处理。
- `shell_search_text` 适合做“先导航、再关键词定位、最后精读文件”的渐进式探索。
- `shell_write_file` 属于有副作用工具，通常需要审批。

### 5.2 Duel 工具

- `generate_duel_cases`
- `generate_duel_dataset`
- `run_duel`

约束：

- `generate_duel_dataset` 可生成并落盘对拍数据集。
- `run_duel` 只返回失败摘要，不返回全量评审上下文。
- 失败摘要必须包含 `error_type` 和 `message`。

### 5.3 模板检索约定（`template_retrieve`）

主调侧（如 `mini_codex4lc`）只应调用 `template_retrieve`，不应直接调用模板 shell 工具。

入参约束：

- `query`
  - 字符串，必填。
  - 空字符串时直接返回空结果。

出参约束：

- `templates`
  - 字符串数组，仅包含模板代码正文。
- `message`
  - 模板类型简述（例如：`并查集` / `前缀和`）。

失败策略：

- 子代理异常或未找到模板时，返回空结果：
  - `{"templates": [], "message": ""}`

内部执行边界（tool_executor 内部）：

- 只允许访问仓库根目录 `templates/`。
- 只允许只读工具：`shell_list_directory`、`shell_read_file`、`shell_search_text`。
- 主调侧不感知内部 shell 调用细节。
- 若 `templates/index/*.json` 可用，优先走索引路由（无需 LLM 探索）；未命中再回退 LLM + shell。

### 5.4 SerpAPI 搜索工具

- `serp_search`

约束：

- 入参对 agent 仅暴露：`query`、`top_k`。
- 真实密钥由环境变量注入（`SERPAPI_API_KEY` / `LMA_SERPAPI_API_KEY`）。
- 输出统一归一化为 `items[]`（`title/url/snippet/source/position/date`）。

### 5.5 LeetCode 工具

- `fetch_leetcode_problem`
- `prepare_submission`
- `submit_solution`
- `check_submission_status`
- `workspace_leetcode_run`
- `workspace_leetcode_submit`

约束：

- `submit_solution` 会触发真实提交。
- Web 和 CLI 层都应显式区分“准备提交”和“真实提交”。
- `workspace_leetcode_run` 依赖运行时上下文注入：
  - `run_root`
  - `problem_function_name`
  - `problem_tests`
- `workspace_leetcode_submit` 依赖运行时上下文注入：
  - `run_root`
  - `problem_slug`（可选，缺失时可由入参补）
  - `problem_function_name`
- `workspace_leetcode_submit` 默认会把在线提交结果落盘到：
  - `<run_root>/online_submission_agent.json`

## 6. 兼容规则

- 允许新增可选字段。
- 删除或重命名现有字段属于不兼容变更，需要升级到 `v3`。
