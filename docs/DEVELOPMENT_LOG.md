# 开发日志

## 2026-03-10（第一阶段）

### 阶段目标

- 搭建可运行的最小多智能体刷题闭环。
- 支持 `Solver -> Reviewer -> NoteWriter` 串行流程。
- 支持本地样例执行、结果落盘、SQLite 记录。

### 完成内容

- 初始化项目结构：`src / examples / tests / docs / outputs / data`。
- 实现核心模块：
  - 配置加载 `config.py`
  - LLM 适配 `llm.py`
  - 运行编排 `orchestrator.py`
  - 本地执行器 `tools/code_runner.py`
  - 存储层 `storage.py`
  - 命令行入口 `cli.py`
- 增加 3 道示例题：
  - `two_sum.json`
  - `valid_parentheses.json`
  - `binary_search.json`
- 增加测试：
  - `test_code_runner.py`
  - `test_orchestrator_stub.py`
- 完成首轮验证：`stub` 全题跑通，`openai` 兼容模式可运行。

### 第一阶段问题修复

- 修复 `two_sum` 样例中“多解导致误判”的问题。
- 增加 OpenAI 请求超时与重试参数。
- 增加 LLM 失败时自动回退到 `stub` 的稳定性策略。

## 2026-03-11（第二阶段）

### 阶段目标

- 完成并行多 Solver、投票选优、RAG 记忆检索、复盘评分体系。
- 将第一阶段文档和关键注释统一改为中文。

### 关键改造

1. 并行多 Solver
- 在配置中新增：
  - `LMA_SOLVER_PROFILES`
  - `LMA_MAX_SOLVER_WORKERS`
- 编排器并发执行多个 profile 候选解。
- 每个候选独立执行、独立评审、独立评分。

2. 投票选优
- 新增 `scoring.py`：
  - 投票总分 = 正确性40 + 复杂度20 + 风险20 + 简洁10 + 稳定10。
- 新增 Tie-Break：
  1. 通过用例数
  2. 效率分
  3. 代码长度

3. RAG 题型记忆检索
- `storage.py` 新增 `memories` 表。
- 运行前按关键词重叠检索 `top-k` 历史记忆。
- 运行后自动将模板、反思、触发信号写回记忆库。

4. 复盘评分体系
- 新增四维评分卡（0-100）：
  - 正确性
  - 效率
  - 稳健性
  - 可读性
- 新增 `scorecards` 表记录每个候选与赢家分数。
- CLI 新增 `score-trend` 查看趋势。

5. 中文化重写
- 重写中文文档：`README / ARCHITECTURE / USAGE / RUN_REPORT`。
- 将第二阶段新增注释与说明统一为中文。
- 后续阶段文档继续使用中文维护。

### 第二阶段验证结论

- 单元测试通过：`4 passed`。
- `stub` 模式：3 道样例题全部通过，且稳定选出 `solver-baseline`。
- `openai` 模式：链路可运行；超时时可自动回退并完成流程。
- 输出中已包含：候选对比、投票明细、评分卡、检索命中、趋势快照。
