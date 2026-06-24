# multi_agent 架构说明

## 1. 角色定位

`multi_agent` 负责多 Agent 刷题主流程。

它回答的是：

- 题目如何被多个角色分工处理？
- 候选解如何被复审、复测、评分、选优？
- 运行数据如何沉淀为记忆、笔记和历史记录？

它不负责底层执行、站点抓取或工具路由，这些由独立项目提供。

## 2. 主要角色

### 2.1 Solver

- 负责从题目生成候选思路与代码。
- 可按 profile 生成多个风格不同的候选。

### 2.2 Reviewer

- 负责从正确性、复杂度、边界条件角度审查候选。
- 会提出复测方向与修复意见。

### 2.3 TestAgent

- 负责生成测试脚本或测试请求。
- 通过执行层产出更强的扩展测试。

### 2.4 ScoreAgent

- 结合题目上下文、测试结果、复杂度与实现质量做评分。
- 与规则评分一起融合，避免纯硬编码评分过于僵化。

### 2.5 NoteWriter

- 负责输出模板化总结、复盘和经验笔记。

## 3. 子包结构

```
src/multi_agent/
├── model/              # Pydantic v2 数据模型
│   ├── solution_draft.py       # SolutionDraft
│   ├── review_result.py        # ReviewResult
│   ├── score_card.py           # ScoreCard
│   ├── score_agent_result.py   # ScoreAgentResult
│   ├── test_generation_request.py  # TestGenerationRequest
│   ├── note_payload.py         # NotePayload（frozen）
│   ├── test_agent_generation_payload.py  # TestAgentGenerationPayload（frozen）
│   ├── schema.py               # generate_schema_text() — Pydantic → JSON Schema
│   ├── settings.py             # MultiAgentSettings
│   └── ...                     # 其他数据模型
├── agents/             # Agent 实现层
│   ├── base.py                 # Agent 基类
│   ├── solver.py               # SolverAgent
│   ├── reviewer.py             # ReviewerAgent
│   ├── score_agent.py          # ScoreAgent
│   ├── note_writer.py          # NoteWriterAgent
│   └── generated_test_agent.py # GeneratedTestAgent
├── protocols/          # 协议层
│   ├── solver.py               # Solver 协议解析
│   ├── reviewer.py             # Reviewer 协议解析
│   ├── score.py                # Score 协议解析
│   ├── test_agent.py           # TestAgent 协议解析
│   ├── note_writer.py          # NoteWriter 协议解析
│   ├── versioning.py           # schema_version 管理
│   └── errors.py               # 协议错误定义
├── llm/                # 模型接入层
│   └── backend.py              # OpenAI 兼容后端
├── scoring/            # 评分层
│   └── scorer.py               # 规则评分 + 融合 + 选优
├── io/                 # 持久化层
│   └── storage.py              # SQLiteStorage（run/scorecard/memory/notes）
├── aop/                # 面向切面编程
│   ├── decorators.py           # 装饰器
│   └── reassess_context.py     # reassess 上下文压缩
├── prompts/            # 提示词层
│   └── loader.py               # 模板加载器
├── orchestrator.py     # 编排层（主流程控制）
├── config.py           # 配置加载
└── errors.py           # 异常定义
```

## 4. 核心模块职责

### 4.1 model/ — 数据模型

- 使用 Pydantic v2 BaseModel。
- 所有模型带验证器（如 `SolutionDraft.code` 非空、`ScoreCard` 分数 0-100 clamp）。
- `schema.py` 提供 `generate_schema_text()` 函数，从 Pydantic 模型自动生成 JSON Schema 文本，支持递归展开 `$ref` 嵌套模型。
- 提示词模板通过 `{schema}` 占位符注入 Schema，模型字段变更自动同步。

### 4.2 agents/ — Agent 实现层

- 每个 Agent 保持单一职责，避免把所有逻辑挤进编排器。
- 使用 `@tool_method` 装饰器消除样板代码。

### 4.3 protocols/ — 协议层

- 使用 Pydantic `model_validate` 解析 Agent 输出。
- `strict-write / loose-read` 版本策略。
- 兼容 LLM 输出变体（如 `scorecard` / `scores` 两种 key，自动补全 `total`）。

### 4.4 scoring/ — 评分层

- 规则评分 + ScoreAgent 评分融合。
- 评分卡（ScoreCard）包含 correctness / efficiency / robustness / readability / total。

### 4.5 io/ — 持久化层

- SQLiteStorage：run、scorecard、memory、notes 等持久化。
- 方法：`record_run()` / `list_recent_runs()` / `record_scorecard()` / `list_score_trend()` / `add_memory()` / `retrieve_memories()`。

### 4.6 llm/ — 模型接入

- OpenAI 兼容后端，支持 DashScope / Ollama。

## 5. 主流程

标准运行过程：

1. 读取题目并初始化 `run_id`、日志、存储上下文。
2. 可选检索历史记忆。
3. 多个 Solver 生成候选。
4. 调用执行层跑基础样例。
5. Reviewer 审查候选，决定是否需要更强测试。
6. TestAgent 生成测试脚本或测试请求。
7. 执行层运行测试脚本、生成扩展测试并回灌结果。
8. Reviewer 复审。
9. ScoreAgent + 规则评分融合。
10. 选出最优候选并落盘。
11. NoteWriter 输出复盘与模板总结。

## 6. 数据协议设计

`multi_agent` 当前强调"协议显式化"：

- Pydantic 模型统一放在 `model/`，带验证器和 JSON Schema 生成。
- 协议错误统一放在 `errors/` 与 `protocols/errors.py`。
- 重要协议写入 `docs/interfaces/`。

这样做的目标是降低：

- Agent 之间的隐式耦合
- 字段漂移
- 上下游随意新增字段导致的不可维护性

## 7. 与其他项目的边界

- `execution`
  - 提供代码运行、测试脚本执行、对拍。
- `tool_executor`
  - 提供工具注册、路由与调用统一入口。
- `core`
  - 提供 LeetCode 拉题、归一化、提交。
- `activity_log`
  - 提供统一日志能力（structlog）。

依赖方向应始终保持：

- `multi_agent -> tool_executor`
- `tool_executor -> execution`
- `tool_executor -> core`
- `multi_agent -> activity_log`

不应反向依赖回多 Agent 编排层。

## 8. 设计重点

### 8.1 Reviewer / TestAgent 闭环

这是当前多 Agent 体系的关键增强点。

核心思想：

- Reviewer 不直接生成所有测试数据。
- Reviewer 负责提出"该测什么"。
- TestAgent 负责把需求转成脚本与样例。
- 执行层给出真实结果后，再交由 Reviewer 做复审。

### 8.2 评分融合

单靠硬编码评分不够鲁棒，因此系统同时保留：

- 规则评分
- ScoreAgent 评分
- 融合策略

### 8.3 上下文压缩

扩展测试和复审很容易把上下文撑爆，因此当前主流程只保留：

- 汇总统计
- top-k 失败样例摘要
- 必要错误类型与错误消息

而不是把完整执行结果原样塞回模型。

### 8.4 Schema 注入

- Pydantic 模型是单一真源。
- `generate_schema_text()` 自动生成 JSON Schema。
- 提示词模板通过 `{schema}` 占位符注入。
- LLM 看到完整字段结构，减少格式漂移。

## 9. 当前局限

- 多 Agent 协议开销大于单 Agent 系统。
- 角色越多，Prompt 和协议维护成本越高。
- 在一些题目上，多 Agent 未必天然优于单 ReAct Agent。

因此这个项目更适合作为"多 Agent 协作架构实验场"，而不是唯一的求解形态。

## 10. 相关文档

- [USAGE.md](USAGE.md)
- [ENV.md](ENV.md)
- [PROMPTS.md](PROMPTS.md)
- [interfaces/README.md](interfaces/README.md)
