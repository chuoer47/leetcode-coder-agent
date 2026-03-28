# execution 🧪

`execution` 是仓库里的统一执行层，负责把“代码运行、沙盒隔离、测试脚本执行、对拍、shell 工具、workspace 工具、搜索工具”收敛成一套可复用能力。

它是 `mini_codex4lc`、`leetcode_multi_agent`、`tool_executor` 和 Web 层的底层基础设施之一。

## 这个项目负责什么

- 在 `process / nsjail / auto` 后端下执行代码。
- 运行题解样例测试。
- 运行测试生成脚本。
- 生成对拍数据、执行对拍。
- 提供 shell 工具与 run 级 workspace 工具。
- 对需要系统操作的能力提供统一的安全边界和审计点。

## 核心模块

- `service.py`
  - 对外统一执行服务。
- `sandbox_runner.py`
  - 负责底层进程与 `nsjail` 调度。
- `code_runner.py`
  - 负责 Python 题解执行。
- `test_script_runner.py`
  - 负责测试脚本运行。
- `duel_case_generator.py`
  - 负责基础对拍样例生成。
- `duel_dataset_builder.py`
  - 负责组合小样例、极端样例并落盘。
- `duel_runner.py`
  - 负责候选解与暴力解对拍。
- `shell_tools/`
  - 预定义 shell 工具集合。
- `workspace_tools/`
  - 面向单次运行 `run_root/workspace/` 的读写、补丁、运行、提交工具。
- `search_tools/`
  - 当前包含 SerpAPI 搜索工具。
- `model/`
  - 执行域 dataclass 模型。

## 如何使用

大多数情况下，这个项目不会被人手工直接调用，而是由以下链路间接使用：

- `tool_executor` 通过适配器调用执行能力。
- `mini_codex4lc` 通过工具执行层使用 workspace 工具。
- `leetcode_multi_agent` 通过执行服务进行样例运行、测试脚本执行、对拍。
- Web 层通过服务封装暴露运行接口。

## 文档导航

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
  - 执行层整体分层、依赖方向与安全边界。
- [docs/execution_service_contract.md](docs/execution_service_contract.md)
  - 核心执行服务接口。
- [docs/sandbox_contract.md](docs/sandbox_contract.md)
  - `process / nsjail / auto` 行为约束。
- [docs/runner_contract.md](docs/runner_contract.md)
  - 代码运行与测试脚本运行结果模型。
- [docs/duel_tools_contract.md](docs/duel_tools_contract.md)
  - 对拍工具协议。
- [docs/shell_tools_contract.md](docs/shell_tools_contract.md)
  - shell 工具协议。
- [docs/workspace_tools_contract.md](docs/workspace_tools_contract.md)
  - workspace 工具协议。
- [docs/serp_search_contract.md](docs/serp_search_contract.md)
  - 搜索工具协议。

## 测试

- `tests/execution/`
- `tests/execution/workspace_tools/`

如果要改执行层，建议先确认“这是执行能力本身，还是工具编排策略”。前者放在 `execution`，后者应留在 `tool_executor` 或业务层。
