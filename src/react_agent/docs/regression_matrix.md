# react_agent 回归矩阵（v2）

本文档用于约束本轮风险治理改造后的最小回归集合。

## 1. 运行链路

- 用例：`run` 基础闭环可结束
  - 覆盖：`tool_call -> final_answer -> local check`
  - 测试：`tests/react_agent/test_runner.py::test_runner_happy_path_writes_artifacts`

- 用例：`run-online` 走同一运行器主链路
  - 覆盖：CLI 在线命令进入 `ReactAgentRunner.run_problem(..., require_online_accept=True)`
  - 测试：`tests/react_agent/test_cli.py::test_cli_run_online`

## 2. 完成判定与容错

- 用例：`final_answer` 首次失败后继续修复
  - 覆盖：`final_answer_rejected` 后继续循环
  - 测试：`tests/react_agent/test_runner.py::test_runner_can_continue_after_final_answer_rejected`

- 用例：`run-online` 必须在线通过才结束
  - 覆盖：`require_online_accept=True` 时本地通过但在线未通过仍拒绝结束
  - 测试：`tests/react_agent/test_runner.py::test_runner_requires_online_accept_when_enabled`

## 3. 配置边界

- 用例：`sandbox_fail_on_degrade` 配置解析
  - 覆盖：`RA_SANDBOX_FAIL_ON_DEGRADE` -> settings 字段
  - 测试：`tests/react_agent/test_config.py::test_load_settings_prefers_react_namespace`

- 用例：工具白名单 profile/path 解析
  - 覆盖：`MA_REACT_AGENT_TOOL_ALLOWLIST_PROFILE/PATH` 兼容读取
  - 测试：`tests/react_agent/test_config.py::test_load_settings_supports_shared_workspace_fallbacks`

## 4. 工具路由安全性

- 用例：白名单外工具被拒绝
  - 覆盖：外置 allowlist 生效，模型请求未放行工具时报错并计数
  - 测试：`tests/react_agent/test_runner.py::test_runner_respects_external_tool_allowlist`

- 用例：工具目录去重 + prompt 去重复
  - 覆盖：system tool catalog 按 canonical name 去重；user prompt 不重复携带目录
  - 测试：`tests/react_agent/test_runner.py::test_runner_deduplicates_available_tools_by_canonical_name`

## 5. 风险指标落盘

- 用例：在线提交风险指标写入 summary
  - 覆盖：`submission_attempts`、`online_submission_id`、`online_accepted`
  - 测试：`tests/react_agent/test_runner.py::test_runner_can_record_online_submission_summary`

## 6. 建议执行命令

```bash
python -m pytest -q \
  tests/react_agent \
  tests/execution/test_sandbox_runner.py
```

注：`tests/webui/test_react_agent_services.py` 已迁移到 `tests/react_agent/` 下。
