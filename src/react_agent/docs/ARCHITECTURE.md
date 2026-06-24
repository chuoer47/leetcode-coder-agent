# react_agent 架构说明

## 1. 角色定位

`react_agent` 是仓库中的单 Agent 求解系统。

它采用单 ReAct loop，而不是多 Agent 分工或硬编码状态机。系统只控制预算与运行边界，不替模型预先编排完整步骤。

## 2. 主循环

标准循环如下：

1. 构造 system / user / 工具目录 / working_state 上下文。
2. 调用模型。
3. 模型输出两类内容之一：
   - 工具调用
   - 最终答案
4. 若是工具调用：
   - 交给 `tool_executor`
   - 执行工具
   - 记录观测结果
   - 回灌下一轮上下文
5. 若是最终答案：
   - 写入 `workspace/solution.py`
   - 跑本地测试
   - 可选在线运行 / 在线提交
   - 若失败则继续循环
   - 若成功则终止

## 3. 子包结构

```
src/react_agent/
├── model/              # Pydantic v2 数据模型
│   ├── action_decision.py      # ActionDecision（frozen, Literal type）
│   ├── single_agent_policy.py  # SingleAgentPolicy
│   ├── single_run_summary.py   # SingleRunSummary
│   ├── react_agent_settings.py # ReactAgentSettings
│   └── react_trace_entry.py    # ReactTraceEntry
├── llm/                # 模型接入层
│   ├── backend.py      # LLM 后端（OpenAI 兼容）
│   └── protocol.py     # 协议解析（Pydantic model_validate）
├── tools/              # 工具层
│   ├── gateway.py      # 工具网关
│   ├── tool_catalog.py # 工具目录与 allowlist
│   └── resources/      # 工具配置文件
├── loop/               # 运行循环层
│   ├── runner.py       # 运行器编排
│   ├── react_loop_agent.py  # ReAct 循环主逻辑
│   ├── risk_tracker.py # 风险指标追踪
│   └── runtime/        # 运行时子模块
│       ├── compact.py  # 上下文压缩
│       ├── normalize.py # 参数规范化
│       ├── state.py    # 运行状态管理
│       └── io.py       # workspace 文件 I/O
├── prompts/            # 提示词层
│   ├── loader.py       # 模板加载器
│   └── templates/      # Markdown 模板
├── config.py           # 配置加载
├── constants.py        # 常量
├── errors.py           # 异常定义
└── cli.py              # CLI 入口
```

## 4. 模块职责

### 4.1 model/ — 数据模型

- 使用 Pydantic v2 BaseModel。
- `ActionDecision`：frozen 模型，`action_type` 使用 Literal 类型约束。
- `SingleAgentPolicy`：运行策略，支持 `from_settings()` 工厂方法。
- `SingleRunSummary`：运行摘要，支持 `to_dict()` 序列化。

### 4.2 llm/ — 模型接入

- `backend.py`：OpenAI 兼容后端，支持 DashScope / Ollama。
- `protocol.py`：使用 Pydantic `model_validate` 解析 LLM 响应，替代手写 if-else。

### 4.3 tools/ — 工具层

- `gateway.py`：工具网关，封装 `tool_executor` 调用。
- `tool_catalog.py`：工具 canonical 化与 allowlist 装载。

### 4.4 loop/ — 运行循环

- `runner.py`：运行器编排，负责主循环、停止条件、运行目录初始化、结果落盘。
- `react_loop_agent.py`：ReAct 循环主逻辑。
- `risk_tracker.py`：风险指标计数与导出。
- `runtime/compact.py`：上下文压缩，防止 token 爆炸。
- `runtime/normalize.py`：参数规范化。
- `runtime/state.py`：运行状态管理。
- `runtime/io.py`：workspace 文件写入、运行产物落盘。

### 4.5 prompts/ — 提示词

- 组件化拼装，便于 profile 切换与 A/B 实验。
- 支持 `{schema}` 占位符注入 Pydantic 模型生成的 JSON Schema。

## 5. Workspace 设计

单次运行会在 `run_root` 下维护固定工作区，常见内容包括：

- `workspace/solution.py`
- `workspace/oracle.py`
- `workspace/gen_cases.py`
- `patches/step_XXXX.diff`
- `observations/step_XXXX.json`

这样做的目标是：

- 让工具调用与文件修改可审计
- 让模型逐步修改文件，而不是每轮都重发整段代码
- 让测试与提交直接基于固定工作区运行

## 6. 与工具系统的关系

`react_agent` 不直接实现工具，而是完全依赖：

- `tool_executor`
  - 负责工具注册、路由、统一执行入口。
- `execution`
  - 负责工具背后的执行能力。

这种分层保证：

- Agent 项目可以专注在 ReAct 策略本身。
- 工具系统可以被其他项目复用。
- 后续增加 RAG、搜索、模板检索子 Agent 时不会把运行器写成大杂烩。

## 7. 风险控制

当前系统会显式记录：

- 协议错误
- 工具越权
- 参数归一化错误
- 提交次数
- 沙盒降级事件

同时通过以下预算约束防止无限循环：

- `max_steps`
- `max_tool_errors`
- `observation_window`
- LLM 超时与输出 token 上限

## 8. 当前设计重点

- 让工具成为主行动手段，而不是把所有代码塞进 JSON。
- 让工作区成为唯一真实文件来源。
- 让工具观测与最终答案都能回放。
- 让 Prompt 组件化，避免单一超长提示词越来越难维护。
- 数据模型使用 Pydantic，协议解析用 `model_validate`，提示词用 Schema 注入。
