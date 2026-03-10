# 架构说明

## 目标

项目目标是构建一个可运行、可复盘、可扩展的 LeetCode 多智能体刷题系统，满足以下闭环：

1. 同一题并行产生多个候选解。
2. 本地执行样例，验证正确性。
3. 审查候选代码并评估风险。
4. 基于投票规则选出最优方案。
5. 生成模板笔记并写入记忆库。
6. 记录评分数据用于趋势分析。

## 总体组件

### 1. 编排器（Orchestrator）

文件：`src/leetcode_multi_agent/orchestrator.py`

职责：

- 读取题目 JSON。
- 执行 RAG 检索，获取历史题型记忆。
- 并行运行多个 Solver profile。
- 触发 Reviewer 对候选解交叉审查。
- 执行投票选优与 Tie-Break。
- 生成最终笔记并写入产物目录。
- 将运行记录、评分卡、记忆条目写入 SQLite。

### 2. Agent 层

目录：`src/leetcode_multi_agent/agents/`

- `solver.py`
  - 输入：题目 + Solver 画像 + 检索记忆。
  - 输出：算法思路、复杂度、代码。
- `reviewer.py`
  - 输入：候选草稿 + 运行结果。
  - 输出：接受/修订、风险等级、风险分、问题列表。
- `note_writer.py`
  - 输入：最终代码 + 审查结果 + 运行结果。
  - 输出：模板卡片、复盘、错误模式、触发信号（Markdown + JSON）。

### 3. 执行器（Runner）

文件：`src/leetcode_multi_agent/tools/code_runner.py`

职责：

- 在子进程中执行候选代码。
- 按样例输入调用目标函数。
- 统一返回结构化通过/失败结果。
- 控制超时，避免阻塞主流程。

### 4. 评分与投票层

文件：`src/leetcode_multi_agent/scoring.py`

职责：

- 复盘评分卡（0-100）：
  - 正确性
  - 效率
  - 稳健性
  - 可读性
- 投票评分（用于选优）：
  - 正确性 40%
  - 复杂度 20%
  - Reviewer 风险 20%
  - 代码简洁度 10%
  - 稳定性 10%
- Tie-Break：
  1. 通过用例数
  2. 效率分
  3. 代码长度

### 5. 存储层（SQLite）

文件：`src/leetcode_multi_agent/storage.py`

核心表：

- `runs`：每次运行摘要。
- `notes`：笔记文件索引。
- `scorecards`：候选与获胜方案评分。
- `memories`：题型记忆库（用于 RAG）。

## 第二阶段数据流

1. `Problem JSON` 进入编排器。
2. 从 `memories` 检索 `top-k` 历史模板（RAG）。
3. 并行执行多 Solver，得到多个候选解。
4. 每个候选解执行本地样例并由 Reviewer 审查。
5. 对每个候选计算 `ScoreCard + VoteResult`。
6. 投票选出赢家并写入最终产物。
7. 生成笔记并把模板沉淀到 `memories`。
8. 将本次评分写入 `scorecards`，供趋势分析。

## 设计原则

- 优先保证流程稳定：外部 LLM 失败时自动回退 stub。
- 结果可解释：所有评分项与投票项都持久化。
- 可复现：同一输入可回放候选结果与选优过程。
- 可演进：通过配置扩展 Solver profile、RAG 策略与评分规则。
