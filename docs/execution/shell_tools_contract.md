# Shell Tools 协议（v2）

## 1. 目标

`execution/shell_tools` 为 LLM 提供预定义的常用 shell 工具，统一接入沙盒与权限控制。

当前工具：

- `shell_list_directory`
- `shell_read_file`
- `shell_write_file`
- `shell_environment_info`

## 2. 架构分层

- `service.py`：工具分发与统一入口（`ShellToolService`）
- `base.py`：运行时上下文（路径校验、命令执行、权限检查）
- `commands/*.py`：单工具实现（1 个工具 1 个文件）

设计约束：

- 每个工具都必须通过 `ShellToolRuntime.run(...)` 执行，不直接 `subprocess`。
- 路径访问必须通过 `resolve_path`，禁止越出 `workspace_root`。
- 写工具必须调用 `ensure_mutation_allowed`。

## 3. 安全边界

### 3.1 路径隔离

- 所有相对路径基于 `workspace_root` 解析。
- 绝对路径同样会校验是否位于 `workspace_root` 内。
- 越界访问会抛 `PermissionError`。

### 3.2 权限控制

- 只读工具：默认 `allow_mutation=False`
- 写工具：`allow_mutation=True` 才允许执行
- 在 `tool_executor` 中，`shell_write_file` 默认 `approval_required=true`

### 3.3 沙盒执行

- 命令统一走 `execution.sandbox_runner.run_command`
- 支持后端：`process/nsjail/auto`
- 每个工具可通过 `timeout_seconds` 控制执行时限

## 4. 输入输出约定

### 4.1 `shell_list_directory`

输入：

- `path`
- `recursive`
- `include_hidden`
- `max_entries`
- `max_depth`
- `timeout_seconds`

输出核心字段：

- `entries[]`
- `entries_count`
- `truncated`
- `backend`
- `elapsed_ms`

### 4.2 `shell_read_file`

输入：

- `path`
- `start_line`
- `end_line`
- `max_chars`
- `timeout_seconds`

输出核心字段：

- `content`
- `line_start`
- `line_end`
- `total_lines`
- `truncated`
- `backend`

### 4.3 `shell_write_file`

输入：

- `path`
- `content`
- `append`
- `create_parents`
- `timeout_seconds`

输出核心字段：

- `bytes_written`
- `append`
- `backend`
- `elapsed_ms`

### 4.4 `shell_environment_info`

输入：

- `env_keys[]`
- `timeout_seconds`

输出核心字段：

- `outputs.python_version`
- `outputs.which_python`
- `outputs.uname`
- `env`
