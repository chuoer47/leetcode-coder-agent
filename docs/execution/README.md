# Execution 文档索引

本目录对应 `src/execution/` 独立执行包，记录执行层协议、配置与隔离策略。

## 目录内容

- `execution_service_contract.md`
  - `ExecutionService` 接口边界
  - `SandboxExecutionService` 默认实现
  - 执行层与编排层解耦约束
- `sandbox_contract.md`
  - `process/nsjail/auto` 后端行为
  - 沙盒策略字段与安全边界
  - rootless 兼容模式说明
- `runner_contract.md`
  - 代码评测与测试脚本执行输入输出
  - `runtime_error_type` 与失败语义
- `duel_tools_contract.md`
  - 对拍样例生成与对拍执行工具协议
  - `top_k` 失败摘要结构与错误类型
- `shell_tools_contract.md`
  - 预定义 shell 工具能力
  - 路径/权限/沙盒约束
  - 单工具单文件维护规范

## 推荐阅读顺序

1. `execution_service_contract.md`
2. `sandbox_contract.md`
3. `runner_contract.md`
4. `duel_tools_contract.md`
5. `shell_tools_contract.md`

## 相关代码

- `src/execution/service.py`
- `src/execution/policy.py`
- `src/execution/errors.py`
- `src/execution/sandbox_runner.py`
- `src/execution/code_runner.py`
- `src/execution/test_script_runner.py`
- `src/execution/duel_case_generator.py`
- `src/execution/duel_runner.py`
- `src/execution/shell_tools/`
- `src/execution/model/`
