# Duel 工具协议（v2）

本文档覆盖 `src/execution/duel_case_generator.py`、`src/execution/duel_dataset_builder.py`、`src/execution/duel_runner.py`。

## 1. `generate_duel_cases`

用途：从已有基础输入快速生成一批“相邻变种输入”。

### 1.1 输入字段

- `base_inputs` / `base_tests`
  - 基础输入来源。
  - 若传 `base_tests`，只会读取其中的 `input` 部分。
- `max_cases`
  - 最多生成多少条输入。
- `mutations_per_case`
  - 每个基础输入最多做几次变异。
- `seed`
  - 随机种子；不传则内部自动生成。
- `include_original`
  - 是否把原始输入也放入结果集。
- `deduplicate`
  - 是否按结构去重。
- `extra_inputs`
  - 额外手工输入，会和主输入一起参与去重。

### 1.2 输出字段

- `cases[]`
  - 对拍输入列表。
  - 每个元素只包含函数输入，不含 `expected`。
- `seed`
  - 实际使用的种子，方便复现。
- `source_count`
  - 基础输入数量。
- `generated_count`
  - 最终输出数量。
- `truncated`
  - 是否因为 `max_cases` 被截断。
- `strategy`
  - 当前默认 `mutate_v1`。

## 2. `generate_duel_dataset`

用途：生成“可直接落盘并复用”的对拍数据集。

相比 `generate_duel_cases`，它额外会做两件事：

- 构造小范围样例，方便暴力程序对拍。
- 构造极端样例，覆盖边界输入。

### 2.1 输入字段

在 `generate_duel_cases` 的基础上新增：

- `max_small_cases`
  - 小范围样例上限。
  - 这些样例主要用于暴力程序可承受的枚举范围。
- `max_extreme_cases`
  - 极端样例上限。
  - 用于压边界值、特殊结构值、退化结构等。
- `output_path`
  - 本地落盘路径。
  - 通常写到 `outputs/.../duel/duel_dataset.json`。

### 2.2 输出字段

除 `generate_duel_cases` 字段外，还会补充：

- `categories`
  - 每类样例数量统计。
  - 常见类别：`base / mutation / small_range / manual_extra / extreme`
- `artifact_path`
  - 数据集文件实际写入位置。
- `artifact_format`
  - 当前固定为 `json`。

### 2.3 设计约束

- 大样例可以保留给真实执行使用。
- 但评审上下文不应该注入全量大样例，只传失败摘要。
- 小范围样例的目标是让暴力解可跑，不是追求数量越大越好。

## 3. `run_duel`

用途：让候选解与对拍基准解在同一批输入上执行，并比较输出或异常。

### 3.1 输入字段

- `candidate_code`
  - 待验证代码。
- `oracle_code`
  - 基准代码，通常是暴力或已知正确解。
- `function_name`
  - 候选代码中的函数名。
- `oracle_function_name`
  - 基准代码中的函数名；默认与 `function_name` 相同。
- `cases`
  - 输入列表。
- `timeout_seconds`
  - 单次对拍执行超时。
- `top_k`
  - 最多返回多少条失败摘要。

### 3.2 输出核心字段

- `total`
  - 总对拍样例数。
- `passed`
  - 完全一致的样例数。
- `failed`
  - 失败样例数。
- `pass_ratio`
  - 通过率。
- `elapsed_ms`
  - 整批对拍耗时。
- `all_passed`
  - 是否全部通过。
- `mismatch_total`
  - 失败总数。
- `mismatches[]`
  - 失败摘要列表。

### 3.3 `mismatches[]` 字段说明

- `index`
  - 第几个输入失败，便于定位。
- `input`
  - 失败样例的输入内容。
- `error_type`
  - 失败类型。
  - 常见值：
    - `output_mismatch`
    - `candidate_runtime_error`
    - `oracle_runtime_error`
    - `exception_mismatch`
    - `invalid_input`
- `message`
  - 对失败原因的简短说明。
- `candidate_output` / `oracle_output`
  - 两边输出值。
- `candidate_error` / `oracle_error`
  - 两边异常信息。

## 4. 失败语义

- `sandbox_config`
  - 沙盒未配置好，运行前就失败。
- `timeout`
  - 单次执行超时。
- `runtime`
  - harness 或用户代码运行异常。

## 5. 推荐上层使用方式

- `duel_generate` 阶段：调用 `generate_duel_dataset`。
- `duel_validate` 阶段：调用 `run_duel`。
- 评审阶段：只消费
  - `total / passed / failed / pass_ratio / elapsed_ms`
  - `mismatches[top_k]`
  不要把完整数据集直接送进 LLM 上下文。
