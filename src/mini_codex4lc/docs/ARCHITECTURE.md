# mini_codex4lc 架构说明

## 1. 角色定位

`mini_codex4lc` 是仓库中的单 Agent 求解系统。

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

## 3. 模块组成

### 3.1 运行编排层

- `runner.py`
- 负责：
  - 主循环
  - 停止条件
  - 运行目录初始化
  - 结果落盘

### 3.2 Agent 协议层

- `react_loop_agent.py`
- `protocol.py`
- 负责把模型响应解析为：
  - 工具调用
  - 最终答案
  - 协议错误

### 3.3 模型网关层

- `gateway.py`
- `backend.py`
- 负责 LLM 请求、响应和调试日志。

### 3.4 工具目录与运行辅助层

- `tool_catalog.py`
  - 工具 canonical 化与 allowlist 装载。
- `runtime_helpers.py`
  - 参数规范化、观测摘要压缩、working_state 更新。
- `runtime_io.py`
  - workspace 文件写入、运行产物落盘、runtime context 注入。
- `risk_tracker.py`
  - 风险指标计数与导出。

### 3.5 Prompt 层

- `prompts/loader.py`
- `prompts/config.json`
- `prompts/templates/*.md`
- 负责 Prompt 组件化拼装，便于后续做 profile 切换与 A/B 实验。

## 4. Workspace 设计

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

## 5. 与工具系统的关系

`mini_codex4lc` 不直接实现工具，而是完全依赖：

- `tool_executor`
  - 负责工具注册、路由、统一执行入口。
- `execution`
  - 负责工具背后的执行能力。

这种分层保证：

- Agent 项目可以专注在 ReAct 策略本身。
- 工具系统可以被其他项目复用。
- 后续增加 RAG、搜索、模板检索子 Agent 时不会把运行器写成大杂烩。

## 6. 风险控制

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

## 7. 当前设计重点

- 让工具成为主行动手段，而不是把所有代码塞进 JSON。
- 让工作区成为唯一真实文件来源。
- 让工具观测与最终答案都能回放。
- 让 Prompt 组件化，避免单一超长提示词越来越难维护。

## 8. 后续扩展方向

- 模板检索子 Agent
- 更强的上下文压缩
- 更多在线反馈摘要策略
- 更细粒度的工具 profile 与策略实验
