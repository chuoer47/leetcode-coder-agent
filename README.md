# leetcode-multi-agent

一个可运行的 LeetCode 多智能体刷题工程，面向 Agent 协作、测试闭环、评分体系和记忆检索实践。

建议先读 [Intro.md](/home/amax01/lingchen/leetcode_multi_agent/Intro.md) 再进入具体项目文档。

## 当前能力

- 多角色协作：
  - `SolverAgent`：生成算法思路与代码。
  - `ReviewerAgent`：代码审查、风险评估、发起测试请求。
  - `TestAgent`：生成测试脚本并自动产出扩展测试数据。
  - `ScoreAgent`：基于题目约束与执行上下文做评分。
  - `NoteWriterAgent`：产出模板卡片和复盘笔记。
- `Reviewer -> TestAgent -> Reviewer` 闭环：
  - 审查发现风险后自动补测。
  - 扩展测试结果再进入复审决策。
- 评分体系：
  - 规则评分 + 评分 Agent 融合（可配置 alpha 和置信度阈值）。
- RAG 记忆库：
  - 运行前检索历史模板。
  - 运行后自动入库新记忆。
- LeetCode 自动运行与自动提交：
  - 支持 `run-leetcode`：拉题归一化后直接运行。
  - 支持 `submit-leetcode-auto`：从输出目录自动准备并提交，无需人工确认。
  - 支持 `prepare -> submit -> status` 手动拆分链路。
- 代码执行沙盒：
  - 支持 `nsjail` 轻量隔离（推荐）。
  - 支持 `auto/process/nsjail` 三种执行后端配置。
  - 执行模块独立为 `src/execution/` 包，通过 `ExecutionService` 与主流程解耦。
  - 执行配置拆分为 `AgentRuntimeSettings + SandboxPolicy`。
  - 统一错误类型：`sandbox_config / timeout / runtime`。
  - 评测代码与测试脚本统一走沙盒执行入口。
  - 新增 `shell_tools` 工具包（目录/文件/环境），支持沙盒与权限控制。
- 稳定性：
  - 使用 OpenAI 兼容接口接入本地 Ollama（Qwen 可用）。
  - 不包含 stub 降级路径，LLM 调用异常会直接抛出。
  - 支持 `串行/并行` LLM 调用开关，默认串行。
- 单 Agent MVP：
  - 新增 `mini_codex4lc`（`单 ReAct loop + Tool Executor`）。
  - 用于验证类 Codex 的单 Agent 工具调用闭环。
  - 主 Agent 通过 `template_retrieve` 子代理获取模板代码，不再直接 shell 探索模板库。

## `src` 项目结构

- `src/activity_log/`：通用日志项目（结构化事件、JSONL、SQLite 事件存储）。
- `src/execution/`：独立执行与沙盒包（代码评测、脚本执行、`nsjail/process`、统一错误语义）。
- `src/leetcode_core/`：LeetCode 业务核心（拉题、归一化、半自动提交）。
- `src/leetcode_multi_agent/`：核心业务包（多 Agent 编排、评分、RAG、存储、CLI）。
- `src/leetcode_ma_webui/`：Web UI 包（Flask API + 原生前端页面）。
- `src/mini_codex4lc/`：单 Agent MVP 包（单 ReAct loop/工具路由）。
- `src/mini_codex4lc_webui/`：单 Agent Web UI 包。
- `templates/`：仓库级算法模板库，供 `template_retrieve` 子代理在受限只读权限下探索与返回模板代码。

依赖方向：

- `leetcode_ma_webui -> leetcode_multi_agent`
- `leetcode_ma_webui -> leetcode_core`
- `leetcode_multi_agent -> leetcode_core`
- `leetcode_multi_agent -> execution`
- `leetcode_multi_agent -> activity_log`
- `execution -> activity_log`
- `leetcode_core -> activity_log`

## 快速开始

1. 复制环境配置（按项目分开）。

```bash
cp .env.leetcode_multi_agent.example .env.leetcode_multi_agent
cp .env.mini_codex4lc.example .env.mini_codex4lc
```

2. 创建并激活 Conda 环境（base Python 路径：`/home/amax01/miniconda3/bin/python`）。

```bash
eval "$(/home/amax01/miniconda3/bin/conda shell.bash hook)"
conda create -y -n leetcode-ma python=3.13 pip
conda activate leetcode-ma
```

3. 使用指定解释器安装项目（推荐显式路径，避免误用旧虚拟环境）。

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pip install -e '.[dev]'
```

4. 确认运行解释器。

```bash
which python
python -V
```

5. 使用本地 Ollama 跑单题。

```bash
leetcode-ma --env-file .env.leetcode_multi_agent run --problem examples/problems/two_sum.json --backend openai
```

6. 批量跑样例题。

```bash
leetcode-ma run-all --problems-dir examples/problems --backend openai
```

7. 直接拉取 LeetCode 并运行。

```bash
leetcode-ma run-leetcode --url https://leetcode.cn/problems/two-sum/description/ --backend openai
```

8. 自动提交到 LeetCode（无需人工确认）。

```bash
leetcode-ma submit-leetcode-auto --output-dir outputs/two-sum/<run_id> --wait
```

9. 运行单 Agent MVP。

```bash
leetcode-ma-mini --env-file .env.mini_codex4lc run --problem examples/problems/two_sum.json --backend openai
```

10. 启动 Web 控制台。

```bash
leetcode-ma-web --host 127.0.0.1 --port 17890
```

11. 抓取最近 10 场 regular contest 并归一化 40 道题。

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python scripts/fetch_recent_contests.py --limit 10
```

## 本地 Ollama 配置

`leetcode_multi_agent` 使用 `.env.leetcode_multi_agent`，`mini_codex4lc` 使用 `.env.mini_codex4lc`。

确保环境文件中配置：

- `LLM_API_KEY=ollama`
- `LLM_MODEL_ID=qwen3-coder-next:latest`（按你本地模型名调整）
- `LLM_BASE_URL=http://localhost:11434/v1`

等价 Python 调用方式：

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
)
```

执行：

```bash
leetcode-ma run --problem examples/problems/valid_parentheses.json --backend openai --profiles baseline
```

## 串行/并行 LLM 调用

- 默认串行：`LMA_SERIAL_LLM_CALLS=1`
- 若模型支持并行，可显式开启：

```bash
leetcode-ma run-all --problems-dir examples/problems --backend openai --llm-parallel
```

## 沙盒执行配置（nsjail）

先确认 `nsjail` 安装在当前 conda 环境（本项目实测路径）：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/nsjail --help | head -n 3
```

`.env.leetcode_multi_agent` 建议配置：

- `LMA_SANDBOX_BACKEND=nsjail`
- `LMA_SANDBOX_NSJAIL_PATH=/home/amax01/miniconda3/envs/leetcode-ma/bin/nsjail`
- `LMA_SANDBOX_MEMORY_MB=256`
- `LMA_SANDBOX_MAX_CPUS=1`
- `LMA_SANDBOX_MAX_PROCESSES=64`
- `LMA_SANDBOX_MAX_OPEN_FILES=64`
- `LMA_SANDBOX_DISABLE_NETWORK=1`
- `LMA_SANDBOX_ROOTLESS_COMPAT=1`

说明：

- `auto`：检测到 `nsjail` 则启用，否则退化为 `process`（仅开发调试）。
- `nsjail`：强制使用 `nsjail`，未安装会直接报错。
- `process`：直接子进程执行，不建议生产使用。
- `LMA_SANDBOX_ROOTLESS_COMPAT=1`（默认）：适配无特权主机，关闭需要额外权限的 namespace 操作以保证可运行。
- `LMA_SANDBOX_ROOTLESS_COMPAT=0`：严格模式，开启更强隔离（含 `chroot` / 网络隔离），要求宿主机权限与内核能力满足。

## 常用命令

- 单题：

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend openai --profiles baseline,optimized,conservative
```

- 最近运行记录：

```bash
leetcode-ma list-runs --limit 20
```

- 评分趋势：

```bash
leetcode-ma score-trend --limit 30
```

- 拉取并归一化 leetcode.cn 题目：

```bash
leetcode-ma fetch-leetcode --url https://leetcode.cn/problems/string-to-integer-atoi/description/
```

- 拉取并直接运行 leetcode.cn 题目：

```bash
leetcode-ma run-leetcode --url https://leetcode.cn/problems/string-to-integer-atoi/description/ --backend openai
```

- 自动提交（从输出目录）：

```bash
leetcode-ma submit-leetcode-auto --output-dir outputs/string-to-integer-atoi/<run_id> --wait
```

- 启动 Web 前端：

```bash
leetcode-ma-web --host 127.0.0.1 --port 17890
```

## 日志与调试

- 默认日志级别：`INFO`，可改为 `DEBUG`。
- 控制台日志 + 滚动文件：`data/leetcode_multi_agent/logs/app.log`。
- 每次运行结构化日志：`outputs/<slug>/<run_id>/logs/run.jsonl`。

调试建议命令：

```bash
leetcode-ma run --problem examples/problems/binary_search.json --backend openai --profiles baseline --max-test-rounds 0 --debug
```

## 输出产物

每次运行目录：`outputs/<slug>/<run_id>/`

包含：

- `solution.py`（最终胜出代码）
- `run_summary.json`（主流程摘要，协议版本 `v1`）
- `scorecard.json` / `vote.json`
- `score_rule.json` / `vote_rule.json`
- `score_agent.json`
- `logs/run.jsonl`（结构化事件日志）
- `note.md` / `note.json`
- `candidates/<solver_id>/...`（每个候选及测试轮次明细）

LeetCode 缓存目录：

- `data/leetcode_multi_agent/leetcode/raw/<slug>.raw.json`
- `data/leetcode_multi_agent/leetcode/normalized/<slug>.json`
- `data/leetcode_multi_agent/leetcode/contests/raw/<contest_slug>.json`
- `data/leetcode_multi_agent/leetcode/contests/recent_regular_contests_top10.json`

## Web 前端

- 技术栈：`Flask + 原生 HTML/CSS/JS`
- 代码目录：
  - `src/leetcode_ma_webui/`
  - `src/mini_codex4lc_webui/`
- 页面入口：
  - `/`：门户页
  - `/leetcode-multi-agent/`
  - `/mini-codex4lc/`
- API 入口：
  - `POST /api/run`
  - `POST /api/run-leetcode`
  - `POST /api/run-all`
  - `GET /api/list-runs`
  - `GET /api/score-trend`
  - `POST /api/fetch-leetcode`
  - `POST /api/prepare-submit`
  - `POST /api/submit-leetcode`
  - `POST /api/submit-leetcode-auto`
  - `GET /api/submission-status`
  - `GET /mini-codex4lc/api/health`
  - `POST /mini-codex4lc/api/run`
  - `POST /mini-codex4lc/api/fetch-leetcode`
  - `POST /mini-codex4lc/api/run-leetcode`
  - `POST /mini-codex4lc/api/prepare-submit`
  - `POST /mini-codex4lc/api/submit-leetcode-auto`
  - `GET /mini-codex4lc/api/submission-status`

LeetCode 提交需要在 `.env` 配置：

- `LMA_LEETCODE_COOKIE`
- `LMA_LEETCODE_CSRF_TOKEN`（可选，不填时自动从 cookie 提取）
- `LMA_LEETCODE_SUBMIT_TIMEOUT_SECONDS`

## 文档

- `Intro.md`
- `docs/README.md`
- `docs/leetcode_multi_agent/ARCHITECTURE.md`
- `docs/SRC_MAP.md`
- `docs/leetcode_multi_agent/USAGE.md`
- `docs/execution/`（执行与沙盒相关文档）
- `docs/leetcode_core/`（LeetCode 核心文档）
- `docs/leetcode_ma_webui/`（WebUI 文档）
- `docs/mini_codex4lc_webui/`（单 Agent WebUI 文档）
- `docs/leetcode_multi_agent/`（核心业务与接口文档）
- `docs/DEVELOPMENT_LOG.md`
- `docs/RUN_REPORT.md`

## 测试目录结构

- `tests/execution/`：执行层与沙盒相关测试
- `tests/contracts/`：协议合约测试（schema、字段、兼容性）
- `tests/activity_log/`：通用日志项目测试
- `tests/leetcode_core/`：LeetCode 核心能力测试
- `tests/pipeline/`：编排主流程测试
- `tests/webui/`：Web API 与静态资源测试
