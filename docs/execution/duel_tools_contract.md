# Duel 工具协议（v2）

本文档对应 `src/execution/duel_case_generator.py` 与 `src/execution/duel_runner.py`。

## 1. `generate_duel_cases`

用途：

- 基于基础输入样例自动扩展对拍输入集。
- 默认采用轻量变异策略 `mutate_v1`。

输入字段：

- `base_inputs: list[dict]` 或 `base_tests: list[{input, expected, ...}]`
- `max_cases: int`，默认 `200`
- `mutations_per_case: int`，默认 `2`
- `seed: int | null`
- `include_original: bool`，默认 `true`
- `deduplicate: bool`，默认 `true`
- `extra_inputs: list[dict]`，可选

输出字段：

- `cases: list[dict]`，对拍输入（仅 `input` 部分，不带 `expected`）
- `seed: int`，实际使用随机种子
- `source_count: int`，基础样例数量
- `generated_count: int`，输出样例数量
- `truncated: bool`，是否触发截断
- `strategy: "mutate_v1"`

## 2. `run_duel`

用途：

- 在沙盒中执行 `candidate` 与 `oracle`，按同一输入逐例对比结果。
- 支持输出不一致、异常不一致、运行时异常定位。

输入字段：

- `candidate_code: str`
- `oracle_code: str`
- `function_name: str`
- `oracle_function_name: str`（可选，默认同 `function_name`）
- `cases: list[dict]` 或 `list[{input: dict}]`
- `timeout_seconds: float`，默认 `8.0`
- `top_k: int`，默认 `5`

输出字段：

- `total/passed/failed/pass_ratio/elapsed_ms/all_passed`
- `mismatch_total`
- `mismatches[top_k]`，每条包含：
  - `index`
  - `input`
  - `error_type`（`output_mismatch/candidate_runtime_error/oracle_runtime_error/exception_mismatch/invalid_input`）
  - `message`
  - `candidate_output/oracle_output`
  - `candidate_error/oracle_error`
- `runtime_error/runtime_error_type`

## 3. 失败语义

- 沙盒缺失配置：`runtime_error_type = sandbox_config`
- 超时：`runtime_error_type = timeout`
- Harness 运行或代码编译错误：`runtime_error_type = runtime`

## 4. 设计边界

- `run_duel` 不落盘、不评分，只负责执行对比与结构化摘要。
- 评审上下文建议只使用 `mismatch_total + mismatches[top_k]`，避免全量样例膨胀。
