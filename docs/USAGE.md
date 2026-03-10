# 使用说明

## 1. 安装

```bash
python3 -m pip install -e .
```

## 2. 环境变量

先复制模板：

```bash
cp .env.example .env
```

### OpenAI 兼容模式必填

- `LLM_API_KEY`
- `LLM_MODEL_ID`
- `LLM_BASE_URL`

### 推荐配置（第二阶段）

- `LMA_SOLVER_PROFILES`：并行 Solver 画像，逗号分隔。
- `LMA_MAX_SOLVER_WORKERS`：并发 worker 数。
- `LMA_ENABLE_RAG`：是否启用记忆检索（`1/0`）。
- `LMA_RAG_TOP_K`：每题检索记忆数量。
- `LMA_TREND_WINDOW`：趋势快照窗口大小。

### 稳定性配置

- `LMA_TIMEOUT_SECONDS`：代码执行超时。
- `LMA_API_TIMEOUT_SECONDS`：LLM 请求超时。
- `LMA_API_MAX_RETRIES`：LLM 重试次数。

## 3. 命令

### 3.1 单题运行

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend stub
```

### 3.2 批量运行

```bash
leetcode-ma run-all --problems-dir examples/problems --backend stub
```

### 3.3 临时覆盖 Solver 画像

```bash
leetcode-ma run --problem examples/problems/binary_search.json --backend stub --profiles baseline,optimized,conservative
```

### 3.4 查看运行记录

```bash
leetcode-ma list-runs --limit 20
```

### 3.5 查看评分趋势

```bash
leetcode-ma score-trend --limit 30
```

## 4. 产物说明

每次运行目录：`outputs/<slug>/<run_id>/`

关键文件：

- `solution.py`：最终胜出代码
- `run_summary.json`：完整过程摘要（含检索命中、候选对比、赢家）
- `scorecard.json`：复盘评分卡
- `vote.json`：投票分项
- `note.md`：复盘笔记
- `candidates/<solver_id>/`：每个候选解明细

## 5. 推荐运行顺序

1. 先用 `--backend stub` 确认流程稳定。
2. 再切换 `--backend openai` 验证真实模型。
3. 观察 `score-trend`，持续调参（profiles、top-k、超时）。
