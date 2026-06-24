# execution 架构说明

## 1. 角色定位

`execution` 负责回答一个问题：

“在受控环境中，如何安全而稳定地运行代码、脚本和系统级工具？”

它本身不做业务编排，不决定什么时候运行，也不关心 Agent 策略；它只提供执行能力和执行结果。

## 2. 子包结构

```
src/execution/
├── model/              # Pydantic v2 数据模型
│   ├── agent_runtime_settings.py
│   ├── duel_case_generation_result.py
│   ├── duel_mismatch.py
│   ├── duel_run_result.py
│   ├── execution_error.py
│   ├── sandbox_exec_result.py
│   ├── sandbox_policy.py
│   └── test_script_execution_result.py
├── sandbox/            # 沙盒策略与运行器
│   ├── policy.py               # 沙盒策略解释
│   └── runner.py               # process / nsjail 统一封装
├── runners/            # 任务运行层
│   ├── code_runner.py          # 候选题解执行
│   ├── test_script_runner.py   # 测试脚本执行
│   └── duel_runner.py          # 对拍执行
├── shell_tools/        # Shell 工具
│   ├── base.py                 # 路径约束基础
│   ├── service.py              # Shell 工具服务
│   └── commands/               # 具体命令实现
├── workspace_tools/    # Workspace 工具
│   ├── service.py              # Workspace 工具服务
│   ├── layout.py               # 目录布局
│   ├── audit.py                # 审计落盘
│   └── errors.py               # 工具错误
├── search_tools/       # 搜索工具
│   └── serpapi_search.py       # SerpAPI 搜索
├── service.py          # 统一服务入口（ExecutionService）
├── errors.py           # 异常定义
├── duel_case_generator.py  # 对拍样例生成
└── duel_dataset_builder.py # 对拍数据集构建
```

## 3. 分层结构

### 3.1 策略层

- `policy.py`
- 负责解释运行策略：
  - 使用哪种沙盒后端
  - 是否允许降级
  - 资源限制如何设置

### 3.2 沙盒运行层

- `sandbox_runner.py`
- 统一封装 `process` 与 `nsjail` 两类执行后端。
- 输出标准化的 `SandboxExecResult`。

### 3.3 任务运行层

- `code_runner.py`
  - 执行 `solution.py` 这类候选题解。
- `test_script_runner.py`
  - 执行测试生成脚本。
- `duel_runner.py`
  - 在相同数据集下比较候选解与 oracle。
- `duel_case_generator.py`
  - 生成基础对拍样例。
- `duel_dataset_builder.py`
  - 组合小规模数据与极端数据，形成可落盘的数据集。

### 3.4 工具暴露层

- `shell_tools/`
  - 提供目录读取、文件读取、文本搜索、环境查询等工具。
- `workspace_tools/`
  - 面向单次运行的 workspace，封装写文件、补丁、测试、LeetCode 运行与提交等能力。
- `search_tools/`
  - 提供外部搜索能力，目前为 SerpAPI。

### 3.5 服务编排层

- `service.py`
- 将上述能力组合成统一的 `ExecutionService` / `SandboxExecutionService`。

## 4. 典型调用链

### 3.1 题解样例运行

1. 上层提交代码、函数名、测试集合。
2. `service.py` 选择 `run_python_solution`。
3. `code_runner.py` 构造执行上下文。
4. `sandbox_runner.py` 在 `process` 或 `nsjail` 中运行。
5. 返回 `RunResult` 给上层。

### 3.2 测试脚本执行

1. 上层传入测试脚本路径。
2. `test_script_runner.py` 受控执行脚本。
3. 提取测试数据或错误信息。
4. 返回 `TestScriptExecutionResult`。

### 3.3 对拍

1. 先用 `duel_case_generator.py` / `duel_dataset_builder.py` 生成数据。
2. 再用 `duel_runner.py` 在同一组数据上运行候选解与 oracle。
3. 输出 mismatch 摘要与统计指标。

## 5. 安全边界

`execution` 的职责不是绝对安全，而是在当前仓库上下文中尽量做到：

- 明确资源限制。
- 明确后端选择。
- 明确失败语义。
- 明确工具审计落盘。

关键约束：

- 需要系统操作的能力优先走沙盒。
- 需要长期可回放的动作在 workspace 工具中做审计落盘。
- 遇到超时、运行错误、补丁失败时返回结构化错误，而不是吞掉。

## 6. 与其他项目的关系

- `tool_executor`
  - 负责“工具注册、路由、执行编排”。
  - `execution` 负责“工具背后的真实执行能力”。
- `react_agent`
  - 通过工具层调用 `workspace_*`、`shell_*`、`search_*` 工具。
- `multi_agent`
  - 通过执行服务跑样例、测试脚本、对拍。
- `activity_log`
  - 负责记录执行事件。

## 7. 扩展原则

扩展执行层时，优先遵循以下边界：

- 新增“运行能力”时，放在 `execution`。
- 新增“工具路由策略”时，放在 `tool_executor`。
- 新增“何时调用工具”的智能策略时，放在 Agent 项目。

## 8. 当前风险点

- `nsjail` 在不同主机权限下表现会不同，因此需要 rootless 兼容策略。
- shell 工具与 workspace 工具天然有更高风险，必须保持白名单、路径约束和审计落盘。
- 搜索工具会引入外部依赖和网络不确定性，应保持超时、缓存和错误分类清晰。
