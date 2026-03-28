# mini_codex4lc ⚙️

`mini_codex4lc` 是仓库里的单 ReAct Agent 项目。

它的定位不是“多角色分工”，而是让一个 Agent 在预算内反复执行下面的循环：

- 理解题目
- 决定是否调用工具
- 写代码 / 改代码
- 运行测试 / 对拍 / 在线提交
- 根据反馈继续行动

## 当前特性

- 单 ReAct loop
- Tool Executor 统一工具调用
- Prompt 组件化，可做 profile 切换与 A/B 实验
- 支持 workspace 工具、模板检索、LeetCode 运行与提交闭环
- 输出完整运行轨迹、风险指标和运行总结

## 如何运行

本地运行：

```bash
leetcode-ma-mini --env-file .env.mini_codex4lc run --problem examples/problems/two_sum.json --backend openai
```

要求在线提交通过才结束：

```bash
leetcode-ma-mini --env-file .env.mini_codex4lc run-online --problem examples/problems/two_sum.json --backend openai
```

调试模式：

```bash
leetcode-ma-mini --env-file .env.mini_codex4lc run --problem examples/problems/two_sum.json --backend openai --debug
```

## 输出产物

输出目录：`outputs/mini_codex4lc/<slug>/<run_id>/`

常见文件：

- `solution.py`
- `react_trace.jsonl`
- `react_trace.json`
- `run_summary.json`
- `online_submission_agent.json`
- `workspace/`
- `patches/`
- `observations/`

## 文档导航

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
  - 单 ReAct Agent 的主循环、模块边界与工作区设计。
- [docs/runtime_contract.md](docs/runtime_contract.md)
  - 运行时行为契约。
- [docs/prompt_contract.md](docs/prompt_contract.md)
  - Prompt 组件化与注入规则。
- [docs/ENV.md](docs/ENV.md)
  - 环境变量说明。
- [docs/regression_matrix.md](docs/regression_matrix.md)
  - 回归测试矩阵。
- [../tool_executor/README.md](../tool_executor/README.md)
  - 工具系统入口。

## 关键模块

- `runner.py`
- `react_loop_agent.py`
- `gateway.py`
- `backend.py`
- `tool_catalog.py`
- `runtime_helpers.py`
- `runtime_io.py`
- `risk_tracker.py`
- `prompts/`
- `model/`

## 测试

- `tests/mini_codex4lc/`

如果你要改的是“单 Agent 如何思考和调用工具”，主要就在这个项目；如果你改的是具体工具实现，应去 `execution` 或 `tool_executor`。
