# Shell Tools 协议（v2）

本文档描述 `src/execution/shell_tools/` 提供的预定义 shell 工具。

## 1. 目标

这些工具不是“任意 shell 执行器”，而是给 LLM 用的受控常用命令集合。

当前工具：

- `shell_list_directory`
- `shell_read_file`
- `shell_search_text`
- `shell_write_file`
- `shell_environment_info`

## 2. 实现分层

- `service.py`
  - 对外统一入口。
- `base.py`
  - 路径解析、权限校验、命令执行封装。
- `commands/*.py`
  - 单工具单文件实现，方便维护。

## 3. 安全边界

### 3.1 路径边界

- 所有路径都基于 `workspace_root` 校验。
- 即使传入绝对路径，也不能越出工作区。
- 越界会抛 `PermissionError`。

### 3.2 写权限边界

- 读工具默认允许执行。
- 写工具必须显式允许 `allow_mutation=True`。
- 在 `tool_executor` 中，写工具通常还要过审批配置。

### 3.3 沙盒边界

- 底层命令统一走执行层。
- 可复用 `process / nsjail / auto`。
- 每个工具都支持独立超时。

## 4. 工具输入输出说明

### 4.0 通用输出字段（所有 shell 工具）

- `backend`
  - 实际使用的执行后端（`process` / `nsjail`）。
- `sandbox_degraded`
  - 是否发生了 `auto -> process` 的降级执行。
- `degrade_reason`
  - 降级原因；未降级时为空字符串。
- `elapsed_ms`
  - 工具执行耗时（毫秒）。

### 4.1 `shell_list_directory`

输入字段：

- `path`
  - 要列出的目录路径。
  - 相对路径按 `workspace_root` 解析。
- `recursive`
  - 是否递归子目录。
- `include_hidden`
  - 是否包含隐藏文件。
- `max_entries`
  - 最多返回多少条目录项，防止一次读太多。
- `max_depth`
  - 递归时的最大层级。
- `timeout_seconds`
  - 本次命令的执行上限。

输出核心字段：

- `entries[]`
  - 目录项数组。
  - 每项通常包含名称、路径、类型等基础信息。
- `entries_count`
  - 实际返回的目录项数量。
- `truncated`
  - 是否因为 `max_entries` 被截断。
- `backend`
  - 见“4.0 通用输出字段”。
- `sandbox_degraded`
  - 见“4.0 通用输出字段”。
- `degrade_reason`
  - 见“4.0 通用输出字段”。
- `elapsed_ms`
  - 见“4.0 通用输出字段”。

### 4.2 `shell_read_file`

输入字段：

- `path`
  - 文件路径。
- `start_line`
  - 从哪一行开始读；便于分段阅读大文件。
- `end_line`
  - 读到哪一行结束。
- `max_chars`
  - 最多返回多少字符，避免一次读出超长文件。
- `timeout_seconds`
  - 本次命令超时。

输出核心字段：

- `content`
  - 读取到的文本内容。
- `line_start`
  - 返回内容对应的起始行号。
- `line_end`
  - 返回内容对应的结束行号。
- `total_lines`
  - 文件总行数，用于判断是否还有后续内容。
- `truncated`
  - 是否因为 `max_chars` 或行范围被截断。
- `backend`
  - 见“4.0 通用输出字段”。
- `sandbox_degraded`
  - 见“4.0 通用输出字段”。
- `degrade_reason`
  - 见“4.0 通用输出字段”。

### 4.3 `shell_write_file`

输入字段：

- `path`
  - 写入目标文件路径。
- `content`
  - 要写入的文本内容。
- `append`
  - `true` 表示追加；`false` 表示覆盖写入。
- `create_parents`
  - 父目录不存在时是否自动创建。
- `timeout_seconds`
  - 本次写文件操作超时。

输出核心字段：

- `bytes_written`
  - 成功写入的字节数。
- `append`
  - 本次是否采用追加模式。
- `backend`
  - 见“4.0 通用输出字段”。
- `sandbox_degraded`
  - 见“4.0 通用输出字段”。
- `degrade_reason`
  - 见“4.0 通用输出字段”。
- `elapsed_ms`
  - 见“4.0 通用输出字段”。

### 4.4 `shell_search_text`

输入字段：

- `query`
  - 搜索关键词。
- `path`
  - 搜索起点目录。
- `glob`
  - 文件过滤模式，例如 `*.py`。
- `max_matches`
  - 最多返回多少条匹配。
- `case_sensitive`
  - 是否大小写敏感。
- `timeout_seconds`
  - 本次搜索超时。

输出核心字段：

- `matches[]`
  - 匹配结果列表。
  - 每项包含 `path`、`line`、`preview`。
- `match_count`
  - 返回的匹配条数。
- `truncated`
  - 是否被 `max_matches` 截断。
- `backend`
  - 见“4.0 通用输出字段”。
- `sandbox_degraded`
  - 见“4.0 通用输出字段”。
- `degrade_reason`
  - 见“4.0 通用输出字段”。
- `elapsed_ms`
  - 见“4.0 通用输出字段”。

### 4.5 `shell_environment_info`

输入字段：

- `env_keys[]`
  - 想查看的环境变量白名单。
- `timeout_seconds`
  - 本次查询超时。

输出核心字段：

- `outputs.python_version`
  - 当前 Python 版本。
- `outputs.which_python`
  - 当前 Python 可执行路径。
- `outputs.uname`
  - 基础系统信息。
- `env`
  - 请求的环境变量结果。

## 5. 推荐使用方式

- 看目录结构：先用 `shell_list_directory`
- 看局部文件内容：用 `shell_read_file`
- 按关键词找模板或代码片段：用 `shell_search_text`
- 生成小文件或临时脚本：用 `shell_write_file`
- 询问当前环境：用 `shell_environment_info`

不建议把这些工具当成“任意命令执行器”去扩张使用范围。
