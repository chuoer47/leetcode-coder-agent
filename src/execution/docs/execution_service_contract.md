# Execution Service 协议（v2）

本文档描述 `src/execution/service.py` 对外暴露的稳定接口。

## 1. 设计目标

执行层只负责三件事情：

- 在受控环境中运行代码或脚本。
- 对运行结果做统一结构化封装。
- 以稳定错误语义向上层返回失败原因。

执行层不负责：

- 业务编排
- Agent 提示词
- 评分
- Web 协议

## 2. 主要实现

- 接口：`ExecutionService`
- 默认实现：`SandboxExecutionService`
- 数据模型：`src/execution/model/`（Pydantic v2 BaseModel）

## 3. 当前能力

### 3.1 `run_solution(...) -> RunResult`

用途：执行候选题解，对 `tests` 中的所有样例逐个运行。

关键输入：

- `code`：待执行的 Python 代码。
- `function_name`：要调用的函数名。
- `tests`：归一化测试样例列表。
- `timeout_seconds`：单次执行超时，未传时走默认配置。

关键输出：

- `passed_count / total_count`：通过数和总样例数。
- `runtime_error_type`：若整次运行失败，给出统一错误类型。
- `results[]`：逐样例执行结果。

### 3.2 `run_test_generator(...) -> TestScriptExecutionResult`

用途：执行测试生成脚本，让脚本输出附加测试样例。

关键输入：

- `script_path`：测试脚本路径。
- `timeout_seconds`：脚本运行上限。

关键输出：

- `tests[]`：脚本成功生成的测试样例。
- `error`：脚本失败时的结构化错误，不抛散乱字符串。

### 3.3 `generate_duel_cases(...) -> DuelCaseGenerationResult`

用途：从基础样例做轻量变异，得到一批对拍输入。

适用场景：

- 已有一些基础输入。
- 只需要快速扩展相近样例。

### 3.4 `generate_duel_dataset(...) -> DuelCaseGenerationResult`

用途：在 `generate_duel_cases` 的基础上，进一步构造：

- `small_range` 小范围可暴力校验样例
- `extreme` 极端样例
- `manual_extra` 人工补充样例
- 本地落盘产物 `duel_dataset.json`

适用场景：

- `react_agent` 的 `duel_generate` 状态
- 对拍前需要更完整的小样本数据集

### 3.5 `run_duel(...) -> DuelRunResult`

用途：让 `candidate_code` 与 `oracle_code` 在同一批输入上逐例对比。

关键输出：

- `total / passed / failed / pass_ratio / elapsed_ms`
- `mismatch_total`
- `mismatches[top_k]`
  - 只保留前 `top_k` 个失败摘要，避免上下文膨胀。

## 4. 配置输入

执行层只依赖两类配置对象：

### 4.1 `AgentRuntimeSettings`

描述运行策略。

常见字段：

- `timeout_seconds`：题解运行默认超时。
- `generated_test_timeout_seconds`：测试脚本超时。
- `generated_test_max_cases`：生成样例上限。
- `generated_test_seed`：随机种子。

### 4.2 `SandboxPolicy`

描述隔离后端。

常见字段：

- `backend`：`auto / process / nsjail`
- `nsjail_path`：`nsjail` 路径
- `memory_limit_mb`：内存上限
- `max_cpus`：CPU 上限
- `max_processes`：进程数上限
- `max_open_files`：打开文件数上限
- `disable_network`：是否禁网
- `rootless_compat`：是否 rootless 兼容
- `fail_on_degrade`：`backend=auto` 时，若无法使用 `nsjail` 是否禁止降级到 `process`

## 5. 统一错误语义

执行层对外当前标准错误类型：

- `sandbox_config`
  - 沙盒配置错误，例如 `nsjail` 不存在。
- `timeout`
  - 运行超时。
- `runtime`
  - 脚本异常、编译异常、非预期返回值等。
- `validation`
  - 参数、输入结构或协议校验失败。
- `io`
  - 文件读写、路径访问等 I/O 错误。
- `network`
  - 网络依赖失败（外部请求不可达等）。
- `auth`
  - 鉴权失败。
- `rate_limit`
  - 限流触发。

这些错误会进入：

- `RunResult.runtime_error_type`
- `TestScriptExecutionResult.error.error_type`
- `DuelRunResult.runtime_error_type`

## 6. 边界约束

- 评测结果如何打分，不属于执行层。
- 对拍失败如何驱动修复，不属于执行层。
- `run_duel` 可以落盘输入数据集，但不会替业务层做评审总结。
