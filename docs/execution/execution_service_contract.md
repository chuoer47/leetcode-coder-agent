# Execution Service 协议（v1）

## 1. 目标

定义 Orchestrator 与执行层的稳定调用边界，保证：

- 编排层只依赖接口，不感知 `nsjail/process` 细节。
- 执行相关代码独立在 `src/execution/` 包。
- 执行错误具备统一类型，减少字符串判断耦合。

## 2. 目录与职责

- `src/execution/service.py`：`ExecutionService` 协议与默认实现 `SandboxExecutionService`
- `src/execution/policy.py`：`AgentRuntimeSettings` 与 `SandboxPolicy`
- `src/execution/sandbox_runner.py`：底层进程/`nsjail` 执行
- `src/execution/code_runner.py`：题解代码评测执行
- `src/execution/test_script_runner.py`：测试生成脚本执行
- `src/execution/duel_case_generator.py`：对拍样例生成
- `src/execution/duel_runner.py`：对拍执行（candidate vs oracle）

## 3. 接口定义

`ExecutionService` 提供四个能力：

1. `run_solution(code, function_name, tests, timeout_seconds?) -> RunResult`
2. `run_test_generator(script_path, timeout_seconds?) -> TestScriptExecutionResult`
3. `generate_duel_cases(base_inputs, ...) -> DuelCaseGenerationResult`
4. `run_duel(candidate_code, oracle_code, function_name, cases, ...) -> DuelRunResult`

默认实现：`SandboxExecutionService`

- 依赖 `SandboxPolicy`
- 超时默认值取 `AgentRuntimeSettings`

## 4. 配置拆分

执行层只接收两类配置：

- `AgentRuntimeSettings`
  - `timeout_seconds`
  - `max_test_rounds`
  - `generated_test_max_cases`
  - `generated_test_seed`
  - `generated_test_timeout_seconds`
- `SandboxPolicy`
  - `backend`
  - `nsjail_path`
  - `memory_limit_mb`
  - `max_cpus`
  - `max_processes`
  - `max_open_files`
  - `disable_network`
  - `uid/gid`
  - `rootless_compat`

## 5. 统一错误类型

执行错误统一为三类：

- `sandbox_config`：配置或环境错误（例如 `nsjail` 不可用）
- `timeout`：超时
- `runtime`：运行期失败（非 JSON、脚本异常、执行返回码异常等）

落盘/结果体现：

- `RunResult.runtime_error_type`
- `TestScriptExecutionResult.error.error_type`
- `DuelRunResult.runtime_error_type`

## 6. 兼容策略

- `run_test_generator_script` 保留旧返回 `(tests, err)` 的兼容包装。
- 新代码优先使用 `execute_test_generator_script`（结构化错误）。

协议读取策略：

- 写入严格：系统输出与提示词统一写入 `schema_version=v1`。
- 读取宽松：读取响应时，若缺失 `schema_version` 按 `v1` 兼容；若显式给出不支持版本则报错。
