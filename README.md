# leetcode-multi-agent

一个可运行的 LeetCode 多智能体刷题项目，面向 Agent 工程学习与实验。

## 项目能力

- 多智能体分工：
  - `SolverAgent`：生成算法思路与代码。
  - `ReviewerAgent`：审查候选解、给出风险评分并可修复代码。
  - `NoteWriterAgent`：沉淀模板卡片与复盘笔记。
- 第二阶段核心能力：
  - 并行多 Solver（同题多候选并发求解）。
  - 投票选优（通过率/复杂度/风险/简洁度/稳定性加权）。
  - 题型记忆检索（RAG，关键词召回历史模板）。
  - 复盘评分体系（正确性、效率、稳健性、可读性 0-100）。
- 工程能力：
  - 本地沙箱执行代码并跑样例。
  - SQLite 记录运行、评分与记忆库。
  - 输出完整产物到 `outputs/`，便于回放与对比。

## 快速开始

1. 复制环境配置。

```bash
cp .env.example .env
```

2. 安装项目。

```bash
python3 -m pip install -e .
```

3. 先用离线 `stub` 跑单题。

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend stub
```

4. 跑全部样例题。

```bash
leetcode-ma run-all --problems-dir examples/problems --backend stub
```

## 使用 Qwen（OpenAI 兼容）

确保 `.env` 中有：

- `LLM_API_KEY`
- `LLM_MODEL_ID`
- `LLM_BASE_URL`

然后执行：

```bash
leetcode-ma run --problem examples/problems/valid_parentheses.json --backend openai
```

## 第二阶段常用命令

- 指定并行 Solver 画像：

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend stub --profiles baseline,optimized,conservative
```

- 查看最近运行：

```bash
leetcode-ma list-runs --limit 20
```

- 查看复盘评分趋势：

```bash
leetcode-ma score-trend --limit 30
```

## 产物结构

每次运行会写入：

- `solution.py`（最终胜出代码）
- `solver.json`
- `review.json`
- `scorecard.json`
- `vote.json`
- `run_summary.json`
- `note.md` / `note.json`
- `candidates/<solver_id>/...`（每个候选解的完整记录）

目录位置：

- `outputs/<problem_slug>/<run_id>/`

## 文档

- `docs/ARCHITECTURE.md`：架构说明（中文）
- `docs/USAGE.md`：使用说明（中文）
- `docs/DEVELOPMENT_LOG.md`：开发日志（中文）
- `docs/RUN_REPORT.md`：运行报告（中文）
