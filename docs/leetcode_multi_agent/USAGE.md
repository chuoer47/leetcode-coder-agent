# 使用说明

## 1. 安装

先使用你指定的 Miniconda base Python 创建环境：

```bash
eval "$(/home/amax01/miniconda3/bin/conda shell.bash hook)"
conda create -y -n leetcode-ma python=3.13 pip
conda activate leetcode-ma
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pip install -e '.[dev]'
```

环境治理说明：

- 已移除历史 `.venv/.venv_stage2`，统一使用 `leetcode-ma` conda 环境。
- 建议命令显式使用 `/home/amax01/miniconda3/envs/leetcode-ma/bin/python` 执行。

## 2. 环境配置

```bash
cp .env.leetcode_multi_agent.example .env.leetcode_multi_agent
```

环境文件加载优先级：

1. `--env-file <path>`
2. `LMA_ENV_FILE`
3. 当前目录 `.env.leetcode_multi_agent`
4. 当前目录 `.env`

### 2.0 `src` 目录定位

- `src/execution/`：执行与沙盒相关实现。
- `src/activity_log/`：通用日志项目（结构化日志 + SQLite 存储）。
- `src/leetcode_core/`：LeetCode 拉题/归一化/提交流程核心实现。
- `src/leetcode_multi_agent/`：核心 Agent 业务流程。
  - `src/leetcode_multi_agent/model/`：统一 dataclass 模型目录（一类一文件）。
  - `src/leetcode_multi_agent/prompts/`：提示词目录（`.md` 模板 + `config.json`）。
- `src/leetcode_ma_webui/`：Web API 与前端静态页面。

### 2.1 本地 Ollama（OpenAI 兼容）必填

- `LLM_API_KEY=ollama`
- `LLM_MODEL_ID=qwen3-coder-next:latest`（按你本地模型名调整）
- `LLM_BASE_URL=http://localhost:11434/v1`

### 2.2 串行/并行 LLM

- `LMA_SERIAL_LLM_CALLS=1`：串行（默认，推荐 Qwen 场景）
- `LMA_SERIAL_LLM_CALLS=0`：并行

也可命令行临时开启并行：`--llm-parallel`

### 2.3 Reviewer/TestAgent 闭环

- `LMA_MAX_TEST_ROUNDS`：最大闭环轮数
- `LMA_GENERATED_TEST_MAX_CASES`：每轮生成样例上限
- `LMA_GENERATED_TEST_SEED`：随机种子
- `LMA_GENERATED_TEST_TIMEOUT_SECONDS`：生成脚本超时
- `LMA_REASSESS_FAILED_TOP_K`：复审阶段仅注入前 K 个失败样例摘要
- `LMA_REASSESS_VALUE_PREVIEW_CHARS`：失败样例摘要中字段预览长度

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

### 2.6 日志配置

- `LMA_LOG_LEVEL`：日志级别（`DEBUG/INFO/WARNING/ERROR`）
- `LMA_LOG_FORMAT`：输出方式（`console/json/both`）
- `LMA_LOG_DIR`：进程日志目录（默认 `data/leetcode_multi_agent/logs`）
- `LMA_LOG_JSONL_PER_RUN`：是否写运行级 JSONL（默认 `1`）
- `LMA_LOG_SQLITE_ENABLED`：是否写 SQLite 事件日志（默认 `1`）
- `LMA_LOG_DB_PATH`：SQLite 事件日志库路径（默认 `data/leetcode_multi_agent/logs/events.db`）
- `LMA_LOG_PROMPT_MODE`：Prompt 记录模式（`off/hash/preview`）
- `LMA_LOG_CODE_MODE`：模型响应记录模式（`off/hash/preview`）
- `LMA_LOG_MAX_BYTES`：`app.log` 单文件滚动上限
- `LMA_LOG_BACKUP_COUNT`：滚动备份数量
- `LMA_LOG_PREVIEW_CHARS`：`preview` 模式截断长度

### 2.7 提示词配置

- 提示词配置文件：`src/leetcode_multi_agent/prompts/config.json`
- 默认 profile：`default`
- 可选环境变量：
  - `LMA_PROMPT_PROFILE`：切换提示词 profile
  - `LMA_PROMPT_CONFIG_PATH`：指定外部提示词配置文件

### 2.8 LeetCode 半自动提交配置（leetcode.cn）

- `LMA_LEETCODE_COOKIE`：浏览器复制的完整 Cookie 字符串（必填）
- `LMA_LEETCODE_CSRF_TOKEN`：可选，不填则自动从 Cookie 提取 `csrftoken`
- `LMA_LEETCODE_SUBMIT_TIMEOUT_SECONDS`：提交与查状态请求超时

### 2.9 执行沙盒配置（nsjail）

- `LMA_SANDBOX_BACKEND`：`auto/process/nsjail`
- `LMA_SANDBOX_NSJAIL_PATH`：nsjail 可执行路径
- `LMA_SANDBOX_MEMORY_MB`：内存上限（MB）
- `LMA_SANDBOX_MAX_CPUS`：CPU 核心数上限
- `LMA_SANDBOX_MAX_PROCESSES`：进程数上限
- `LMA_SANDBOX_MAX_OPEN_FILES`：打开文件数上限
- `LMA_SANDBOX_DISABLE_NETWORK`：是否禁网（`1/0`）
- `LMA_SANDBOX_ROOTLESS_COMPAT`：rootless 兼容模式（`1/0`，默认 `1`）
- `LMA_SANDBOX_UID` / `LMA_SANDBOX_GID`：沙盒内运行用户

当前环境已安装 `nsjail`（示例路径）：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/nsjail
```

推荐（当前机器）：

```bash
LMA_SANDBOX_BACKEND=nsjail
LMA_SANDBOX_NSJAIL_PATH=/home/amax01/miniconda3/envs/leetcode-ma/bin/nsjail
LMA_SANDBOX_DISABLE_NETWORK=1
LMA_SANDBOX_ROOTLESS_COMPAT=1
```

严格隔离模式（主机权限满足时）：

```bash
LMA_SANDBOX_BACKEND=nsjail
LMA_SANDBOX_ROOTLESS_COMPAT=0
```

说明：

- `rootless_compat=1` 会关闭 `newns/newnet/newuts` 相关隔离请求，优先保证 `nsjail` 可运行。
- `rootless_compat=0` 才会启用 `chroot` 与 `iface_no_lo` 等更强隔离策略。

## 3. 命令

### 3.1 单题运行

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend openai
```

使用专用环境文件：

```bash
leetcode-ma --env-file .env.leetcode_multi_agent run --problem examples/problems/two_sum.json --backend openai
```

### 3.2 批量运行

```bash
leetcode-ma run-all --problems-dir examples/problems --backend openai
```

### 3.3 覆盖 Solver profile

```bash
leetcode-ma run --problem examples/problems/binary_search.json --backend openai --profiles baseline,optimized,conservative
```

### 3.4 开启并行 LLM（可选）

```bash
leetcode-ma run-all --problems-dir examples/problems --backend openai --llm-parallel
```

### 3.5 控制测试闭环

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend openai --max-test-rounds 1
```

### 3.6 关闭 ScoreAgent

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend openai --disable-score-agent
```

### 3.7 查看记录与趋势

```bash
leetcode-ma list-runs --limit 20
leetcode-ma score-trend --limit 30
```

### 3.8 拉取并归一化 leetcode.cn 题目

```bash
leetcode-ma fetch-leetcode --url https://leetcode.cn/problems/string-to-integer-atoi/description/
```

强制刷新缓存：

```bash
leetcode-ma fetch-leetcode --url https://leetcode.cn/problems/string-to-integer-atoi/description/ --refresh
```

### 3.9 开启调试日志

```bash
leetcode-ma run --problem examples/problems/binary_search.json --backend openai --profiles baseline --max-test-rounds 0 --debug
```

调试时建议先保持串行：

```bash
LMA_SERIAL_LLM_CALLS=1
```

### 3.10 启动 Web 控制台

```bash
leetcode-ma-web --host 127.0.0.1 --port 17890
```

打开浏览器访问：

- `http://127.0.0.1:17890/`：门户页
- `http://127.0.0.1:17890/leetcode-multi-agent/`：多 Agent 页面
- `http://127.0.0.1:17890/mini-codex4lc/`：单 Agent 页面

可视化调用以下能力：

- `run`
- `run-leetcode`
- `run-all`
- `list-runs`
- `score-trend`
- `fetch-leetcode`

### 3.11 一次性抓取最近 10 场 regular contest

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python scripts/fetch_recent_contests.py --limit 10
```

输出：

- `data/leetcode_multi_agent/leetcode/contests/raw/<contest_slug>.json`
- `data/leetcode_multi_agent/leetcode/contests/recent_regular_contests_top10.json`
- `prepare-submit`
- `submit-leetcode`
- `submit-leetcode-auto`
- `submission-status`

### 3.11 Web 自动提交流程（无人工确认）

1. 在控制台先跑题，拿到 `output_dir`（也可直接在 Web 的 `run-leetcode` 里运行后自动回填）。
2. 在 Web 填写 `output_dir`，点击“准备提交代码”（可选，用于预览 `typed_code`）。
3. 点击“自动提交”，服务端会调用 `submit-leetcode-auto`，无需 `confirm_token/confirm`。
4. 若勾选“自动轮询提交状态”，会在同一请求内按配置轮询并返回最终状态。

说明：

- 若 Cookie/CSRF 无效，提交接口会返回错误并终止。

## 4. 输出工件说明

每次运行目录：`outputs/<slug>/<run_id>/`

关键文件：

- `run_summary.json`：流程摘要（含协议版本与调用模式）
- `logs/run.jsonl`：结构化运行事件日志（协议 `v1`）
- `test_rounds`：赢家扩展测试轮次
- `score_agent.json`：评分 Agent 输出
- `candidates/<solver_id>/test_rounds.json`：候选闭环明细

LeetCode 缓存目录：

- `data/leetcode_multi_agent/leetcode/raw/<slug>.raw.json`：原始 GraphQL 响应
- `data/leetcode_multi_agent/leetcode/normalized/<slug>.json`：归一化题目对象（可直接作为 `--problem` 输入）

## 5. 常见建议

1. 本项目不再提供 stub 降级；API 异常会直接抛错并终止运行。
2. 本地 Ollama 场景建议默认保持串行，避免并发冲突。
3. 若运行耗时上升，先降低 `LMA_GENERATED_TEST_MAX_CASES`。

## 6. 测试命令（目录重组后）

执行层回归：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/execution
```

协议合约回归：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/contracts
```

完整回归：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/contracts tests/activity_log tests/execution tests/leetcode_core tests/pipeline tests/webui
```
