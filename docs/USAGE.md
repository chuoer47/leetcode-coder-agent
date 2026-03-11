# 使用说明

## 1. 安装

先使用你指定的 Miniconda base Python 创建环境：

```bash
eval "$(/home/amax01/miniconda3/bin/conda shell.bash hook)"
conda create -y -n leetcode-ma python=3.13 pip
conda activate leetcode-ma
python -m pip install -e '.[dev]'
```

## 2. 环境配置

```bash
cp .env.example .env
```

### 2.1 OpenAI 兼容必填

- `LLM_API_KEY`
- `LLM_MODEL_ID`
- `LLM_BASE_URL`

### 2.2 串行/并行 LLM

- `LMA_SERIAL_LLM_CALLS=1`：串行（默认，推荐 Qwen 场景）
- `LMA_SERIAL_LLM_CALLS=0`：并行

也可命令行临时开启并行：`--llm-parallel`

### 2.3 Reviewer/TestAgent 闭环

- `LMA_MAX_TEST_ROUNDS`：最大闭环轮数
- `LMA_GENERATED_TEST_MAX_CASES`：每轮生成样例上限
- `LMA_GENERATED_TEST_SEED`：随机种子
- `LMA_GENERATED_TEST_TIMEOUT_SECONDS`：生成脚本超时

### 2.4 ScoreAgent

- `LMA_ENABLE_SCORE_AGENT`：是否启用评分 Agent
- `LMA_SCORE_FUSION_ALPHA`：规则分融合权重
- `LMA_SCORE_CONFIDENCE_THRESHOLD`：低置信度回退阈值

### 2.5 其他

- `LMA_SOLVER_PROFILES`
- `LMA_MAX_SOLVER_WORKERS`
- `LMA_ENABLE_RAG`
- `LMA_RAG_TOP_K`
- `LMA_TREND_WINDOW`
- `LMA_TIMEOUT_SECONDS`
- `LMA_API_TIMEOUT_SECONDS`
- `LMA_API_MAX_RETRIES`

## 3. 命令

### 3.1 单题运行

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend stub
```

### 3.2 批量运行

```bash
leetcode-ma run-all --problems-dir examples/problems --backend stub
```

### 3.3 覆盖 Solver profile

```bash
leetcode-ma run --problem examples/problems/binary_search.json --backend stub --profiles baseline,optimized,conservative
```

### 3.4 开启并行 LLM（可选）

```bash
leetcode-ma run-all --problems-dir examples/problems --backend openai --llm-parallel
```

### 3.5 控制测试闭环

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend stub --max-test-rounds 1
```

### 3.6 关闭 ScoreAgent

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend stub --disable-score-agent
```

### 3.7 查看记录与趋势

```bash
leetcode-ma list-runs --limit 20
leetcode-ma score-trend --limit 30
```

## 4. 输出工件说明

每次运行目录：`outputs/<slug>/<run_id>/`

关键文件：

- `run_summary.json`：流程摘要（含协议版本与调用模式）
- `test_rounds`：赢家扩展测试轮次
- `score_agent.json`：评分 Agent 输出
- `candidates/<solver_id>/test_rounds.json`：候选闭环明细

## 5. 常见建议

1. 先用 `stub` 跑稳流程，再切换 `openai`。
2. Qwen 场景默认保持串行，避免并发冲突。
3. 若运行耗时上升，先降低 `LMA_GENERATED_TEST_MAX_CASES`。
