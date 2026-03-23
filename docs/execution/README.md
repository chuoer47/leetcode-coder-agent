# Execution 文档索引

本目录对应 `src/execution/`，记录统一执行层的接口和安全边界。

## 1. 目录内容

- `execution_service_contract.md`
  - `SandboxExecutionService` 的稳定调用面。
  - 哪些能力属于执行层，哪些不属于。
- `runner_contract.md`
  - 代码执行、测试脚本执行的输入输出结构。
- `sandbox_contract.md`
  - `process / nsjail / auto` 三类后端的行为差异。
- `duel_tools_contract.md`
  - `generate_duel_cases`
  - `generate_duel_dataset`
  - `run_duel`
- `shell_tools_contract.md`
  - 目录/文件/环境信息等 shell 工具协议。
  - 其中也包含模板库只读探索场景的约束说明。
- `workspace_tools_contract.md`
  - run_root/workspace 级别的文件读写、unified diff、测试与对拍工具协议。
  - 支持 `patches/` 与 `observations/` 审计落盘。
- `serp_search_contract.md`
  - SerpAPI 搜索工具协议。
  - 标准化输出、缓存与错误分类说明。

## 2. 关键代码

- `src/execution/service.py`
- `src/execution/policy.py`
- `src/execution/sandbox_runner.py`
- `src/execution/code_runner.py`
- `src/execution/test_script_runner.py`
- `src/execution/duel_case_generator.py`
- `src/execution/duel_dataset_builder.py`
- `src/execution/duel_runner.py`
- `src/execution/shell_tools/`
- `src/execution/search_tools/`
- `src/execution/workspace_tools/`
- `src/execution/model/`

## 3. 推荐阅读顺序

1. `execution_service_contract.md`
2. `sandbox_contract.md`
3. `runner_contract.md`
4. `duel_tools_contract.md`
5. `shell_tools_contract.md`
6. `workspace_tools_contract.md`
