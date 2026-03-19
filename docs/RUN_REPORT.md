# 运行报告

说明：

- 历史记录中若出现 `data/leetcode/...`、旧接口名或旧目录结构，属于历史运行上下文。
- 当前仓库真实结构以 `Intro.md`、`README.md`、`docs/SRC_MAP.md` 为准。

## 0) 2026-03-19（v2）受限 shell 模板探索 + README 首读回归

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/execution/test_shell_tools.py \
  tests/tool_executor/test_loader.py \
  tests/tool_executor/test_service.py \
  tests/tool_executor/test_builtin_adapters.py \
  tests/mini_codex4lc/test_runner.py \
  tests/mini_codex4lc/test_prompts_loader.py
```

结果：

- `36 passed in 0.86s`

实题运行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m mini_codex4lc.cli run \
  --problem data/leetcode_multi_agent/leetcode/normalized/maximum-points-activated-with-one-addition.json \
  --backend openai \
  --debug
```

结果：

- `run_id=20260319_220743_261702_maximum-points-activated-with-one-addition`
- `pass=3/3`
- `steps=14`
- `tool_calls=7`
- `tool_errors=0`
- `stop=final_answer`
- 输出目录：
  - `outputs/mini_codex4lc/maximum-points-activated-with-one-addition/20260319_220743_261702_maximum-points-activated-with-one-addition`

模板探索验证：

- `implement` 状态工具序列：
  - `shell_read_file`
  - `shell_search_text`
  - `shell_read_file`
- 关键证据：
  - 第一个 `implement` 工具调用读取的是 `README.md`
  - 第二个 `implement` 工具调用按关键词搜索 `class UnionFind`
  - 第三个 `implement` 工具调用读取 `data_structures/union_find.py`
- 运行时状态守卫生效：
  - `react_trace.jsonl` 中出现 `state_forced_retry`
  - 说明达到 `state_max_turns` 但尚未产出 `candidate_code` 时，没有被错误强迁移

结论：

- `mini_codex4lc` 已从旧的 `template_*` 探索链路切换为受限 `shell_*`。
- 当前提示词与运行时约束能够稳定触发“先读 README，再搜索，再精读模板”的行为。
- 模板探索、基础测试、对拍与最终收敛链路在真实题目上已跑通。

## 0) 2026-03-19（v2）模板探索工具 + mini implement 状态实跑

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/execution/test_template_tools.py \
  tests/execution/test_shell_tools.py \
  tests/tool_executor/test_loader.py \
  tests/tool_executor/test_service.py \
  tests/tool_executor/test_builtin_adapters.py \
  tests/mini_codex4lc/test_runner.py \
  tests/mini_codex4lc/test_prompts_loader.py
```

结果：

- `38 passed in 1.01s`

实题运行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m mini_codex4lc.cli run \
  --problem data/leetcode_multi_agent/leetcode/normalized/maximum-points-activated-with-one-addition.json \
  --backend openai \
  --debug
```

结果：

- `run_id=20260319_205000_152053_maximum-points-activated-with-one-addition`
- `pass=3/3`
- `steps=12`
- `tool_calls=6`
- `tool_errors=0`
- 输出目录：
  - `outputs/mini_codex4lc/maximum-points-activated-with-one-addition/20260319_205000_152053_maximum-points-activated-with-one-addition`

模板探索验证：

- `implement` 状态真实调用了：
  - `template_search_text`
  - `template_read_file`
- 后续继续完成：
  - `run_solution_tests`
  - `generate_duel_dataset`
  - `run_duel`

结论：

- 模板探索工具不仅已接入，而且在真实 Ollama 运行中被模型主动使用。
- 本轮无需继续强化提示词，当前提示词已经能触发模板搜索与模板阅读。

## 验证环境

- 日期：2026-03-19
- Python：3.13.2
- Conda 环境：`leetcode-ma`（base：`/home/amax01/miniconda3/bin/python`）
- 安装命令：`python -m pip install -e '.[dev]'`

## 0) 2026-03-19（v2）竞赛抓取 + contest_sync 修复回归

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/leetcode_core/test_sync.py \
  tests/leetcode_core/test_submit.py \
  tests/leetcode_core/test_contest_sync.py \
  tests/execution/test_duel_dataset_builder.py \
  tests/tool_executor/test_service.py \
  tests/tool_executor/test_builtin_adapters.py \
  tests/tool_executor/test_loader.py \
  tests/webui/test_api.py \
  tests/webui/test_services_tool_executor.py \
  tests/mini_codex4lc_webui/test_services.py
```

结果：

- `50 passed in 1.06s`

竞赛脚本执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python scripts/fetch_recent_contests.py --limit 10
```

结果：

- 首次运行暴露问题：
  - `find_latest_regular_contest_number(...)` 默认从 `1` 建立下界，`weekly-contest-1` 实际不存在，导致“未找到竞赛序列”。
  - 最新两场 regular contest 为占位场次，`questions=0`，会把“最近 10 场”挤占成只有 32 道题。
- 已修复：
  - 改为“先探测任意存在的 seed，再二分到最新编号”。
  - 在 `fetch_recent_regular_contests(...)` 中跳过 `question_refs=[]` 的空题目场次。
- 修复后真实结果：
  - `contest_count=10`
  - `unique_problem_count=40`
  - `errors=0`
  - manifest：`data/leetcode_multi_agent/leetcode/contests/recent_regular_contests_top10.json`

产物校验：

- `data/leetcode_multi_agent/leetcode/normalized/` 下新增并确认存在 `40` 个归一化题目文件。
- manifest 中全部 `normalized_path` 均存在。

## 0) 2026-03-18（v2）mini_codex4lc 稳定性修复回归

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/mini_codex4lc \
  tests/tool_executor \
  tests/execution/test_duel_case_generator.py \
  tests/execution/test_duel_runner.py \
  tests/execution/test_code_runner.py \
  tests/leetcode_multi_agent/test_llm.py
```

结果：

- `63 passed in 1.36s`

覆盖点：

- 状态机受控迁移 + 状态守卫（`implement/base_test`）
- 协议动作推断容错
- typing 注解执行兼容（`List/Optional/...`）
- Ollama qwen3 的 `think=false` 与 `max_tokens` 注入

实题运行（命令）：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m mini_codex4lc.cli run \
  --problem data/leetcode_multi_agent/leetcode/normalized/largest-submatrix-with-rearrangements.json \
  --backend openai
```

代表性结果：

- `run_id=20260318_204430_357998_largest-submatrix-with-rearrangements`：`pass=1/4`，`stop=final_answer`
- `run_id=20260318_204105_335599_largest-submatrix-with-rearrangements`：`pass=0/4`，`stop=fallback_placeholder_code`

结论：

- 流程稳定性已修复（无 `List` 编译崩溃、无“无代码直接异常退出”）。
- `qwen3:1.7b` 在该题上的解题质量与协议稳定性仍有波动，属于模型能力侧瓶颈。

## 0) 2026-03-18（同仓双项目边界重构）定向回归

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/execution/test_sandbox_runner.py \
  tests/execution/test_shell_tools.py \
  tests/tool_executor/test_builtin_adapters.py \
  tests/tool_executor/test_service.py \
  tests/tool_executor/test_loader.py \
  tests/pipeline/test_cli_tool_executor.py \
  tests/webui/test_services_tool_executor.py \
  tests/webui/test_api.py \
  tests/mini_codex4lc/test_config.py \
  tests/mini_codex4lc/test_protocol.py \
  tests/mini_codex4lc/test_runner.py \
  tests/mini_codex4lc/test_cli.py
```

结果：

- `61 passed in 1.11s`

覆盖点：

- `MC4LC_*` 配置加载与兼容回退
- `--env-file` 在 `leetcode-ma` / `leetcode-ma-mini` 的接入
- mini 输出代码归一化、debug 回溯标签
- Tool Executor + Execution + Web API 关键链路无回归

## 0) 2026-03-17（v2）定向回归：自动运行/自动提交 + shell tools

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/execution/test_sandbox_runner.py \
  tests/execution/test_shell_tools.py \
  tests/tool_executor/test_builtin_adapters.py \
  tests/tool_executor/test_service.py \
  tests/tool_executor/test_loader.py \
  tests/pipeline/test_cli_tool_executor.py \
  tests/webui/test_services_tool_executor.py \
  tests/webui/test_api.py
```

结果：

- `46 passed in 1.06s`

结论：

- `run-leetcode`、`submit-leetcode-auto` 的 CLI/Web 接口链路通过。
- shell 工具（目录/读文件/写文件/环境查询）通过路径与权限约束测试。
- Web 健康接口协议版本为 `v2`，提交路径无需人工确认字段。

## 1) 单元测试

执行：

```bash
python -m pytest -q
```

结果：

- `7 passed`

## 2) OpenAI 兼容链路（本地 Ollama Qwen）

执行：

```bash
LLM_BASE_URL=http://localhost:11434/v1 \
LLM_API_KEY=ollama \
LLM_MODEL_ID=qwen3-coder-next:latest \
python -m leetcode_multi_agent.cli run \
  --problem examples/problems/binary_search.json \
  --backend openai \
  --profiles baseline \
  --max-test-rounds 0 \
  --debug
```

结果：

- `binary-search`: `4/4`
- winner=`solver-baseline`
- 输出目录：`outputs/binary-search/20260311_223618_834737_binary-search/`

说明：

- 本版本不提供 stub 降级；API 超时或解析失败会直接抛异常。
- 运行日志写入 `logs/run.jsonl`。

## 3) ScoreAgent 融合评分

验证点：

- `score_rule.json`：规则分
- `score_agent.json`：评分 Agent 输出
- `scorecard.json`：融合后的最终分

示例目录：

- `outputs/two-sum/20260311_124101_442443_two-sum/`

## 4) 协议版本与串行调用模式

验证点：

- `run_summary.json` 包含：
  - `schema_version: v1`
  - `llm_call_mode: serial`

## 5) 日志链路验证

执行：

```bash
python -m leetcode_multi_agent.cli run \
  --problem examples/problems/binary_search.json \
  --backend openai \
  --profiles baseline \
  --max-test-rounds 1 \
  --debug
```

验证点：

- 控制台可见阶段事件：`run.start -> candidate.start -> agent.* -> run.end`。
- 输出目录存在：`logs/run.jsonl`。
- `run.jsonl` 至少包含：
  - `run.start`
  - `run.end`
  - `llm.request`
  - `llm.response`

## 6) 用户命令超时问题复盘（two-sum）

用户命令：

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend openai
```

复现结果（修复前）：

- 出现 `llm.request.fallback`（由 `APITimeoutError` 触发）
- 随后再次请求并超时，形成超时链路放大

修复内容：

- 调整 `llm.py` 中 fallback 策略：
  - 仅在 `BadRequestError/UnprocessableEntityError` 时回退到无 `response_format` 请求
  - 超时/网络错误不再触发二次请求

回归结果（修复后）：

- 同命令执行中不再出现“超时触发 fallback”的日志模式。
- 若模型本身生成慢导致超时，将直接抛出单次失败，不再放大等待时间。
- 人工压测（`LMA_API_TIMEOUT_SECONDS=1`）时，仅出现 `llm.error(APITimeoutError)`，未出现 `llm.request.fallback`。

## 7) LeetCode 拉题 + 归一化 + 缓存（atoi）

执行：

```bash
leetcode-ma fetch-leetcode --url https://leetcode.cn/problems/string-to-integer-atoi/description/ --refresh
```

结果：

- `slug=string-to-integer-atoi`
- `tests=5`
- `cache=miss`
- 原始缓存：`data/leetcode_multi_agent/leetcode/raw/string-to-integer-atoi.raw.json`
- 归一化缓存：`data/leetcode_multi_agent/leetcode/normalized/string-to-integer-atoi.json`

二次验证缓存命中：

```bash
leetcode-ma fetch-leetcode --url https://leetcode.cn/problems/string-to-integer-atoi/description/
```

结果：

- `cache=hit`

运行验证（使用归一化题目）：

```bash
python -m leetcode_multi_agent.cli run \
  --problem data/leetcode_multi_agent/leetcode/normalized/string-to-integer-atoi.json \
  --backend openai \
  --profiles baseline \
  --max-test-rounds 0 \
  --debug
```

结果：

- `string-to-integer-atoi`: `5/5`
- winner=`solver-baseline`
- 输出目录：`outputs/string-to-integer-atoi/20260311_231630_065289_string-to-integer-atoi/`

## 8) Web 前端（Flask + 原生页面）

日期：2026-03-14

安装：

```bash
python -m pip install -e '.[dev]'
```

测试：

```bash
python -m pytest -q
```

结果：

- `14 passed`

启动与访问验证：

```bash
leetcode-ma-web --host 127.0.0.1 --port 17891
curl -sS http://127.0.0.1:17891/api/health
curl -sS 'http://127.0.0.1:17891/api/list-runs?limit=3'
```

关键结果：

- `GET /api/health` 返回：`{\"ok\":true,\"data\":{\"status\":\"up\",\"schema_version\":\"v1\"}}`
- 页面入口 `GET /` 正常返回 `index.html`。
- `GET /api/list-runs` 可读到历史运行记录。

## 9) LeetCode 半自动提交（待服务恢复后回归）

日期：2026-03-16

本次改造完成：

- 新增 `prepare-submit -> submit-leetcode -> submission-status` 三个接口。
- 新增提交代码自动封装与 `confirm_token` 人工确认门禁。
- 新增 Cookie/CSRF 配置项。
- Web 前端完成新版交互与提交面板。

说明：

- 按当前任务约束，未执行运行/联调测试（Ollama 服务暂停）。
- 待服务恢复后再执行完整回归并补充本节实际结果。

## 10) 执行沙盒（nsjail）三阶段改造

日期：2026-03-16

本轮测试范围（按任务约束）：

- 仅执行沙盒相关测试，不执行 Agent 端到端联调。

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/execution/test_sandbox_runner.py \
  tests/execution/test_code_runner.py \
  tests/execution/test_test_script_runner.py \
  tests/execution/test_nsjail_runtime.py
```

结果：

- `15 passed`

说明：

- 当前环境已安装 `nsjail`：`/home/amax01/miniconda3/envs/leetcode-ma/bin/nsjail`。
- 默认启用 `LMA_SANDBOX_ROOTLESS_COMPAT=1`，在无特权宿主机可稳定运行。
- 若要更强隔离，可设 `LMA_SANDBOX_ROOTLESS_COMPAT=0`（需宿主机权限满足）。

## 11) 环境统一（Conda）

日期：2026-03-16

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -V
/home/amax01/miniconda3/envs/leetcode-ma/bin/nsjail --help | head -n 3
```

结果：

- Python：`3.13.12`
- `nsjail` 可正常输出帮助信息。

补充：

- 已清理仓库内旧虚拟环境目录（`.venv`、`.venv_stage2`），统一使用 conda 环境执行。

## 12) 执行层解耦重构（ExecutionService + 独立执行包）

日期：2026-03-16

改造目标：

- 执行模块迁移为独立包：`src/execution/`
- Orchestrator 通过 `ExecutionService` 调用执行层
- 配置拆分：`AgentRuntimeSettings + SandboxPolicy`
- 统一执行错误类型：`sandbox_config / timeout / runtime`
- 测试目录重组为分层结构

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/execution tests/pipeline tests/integration tests/webui
```

结果：

- `32 passed, 1 warning`

## 13) mini_codex4lc 单 Agent MVP（v2）

日期：2026-03-17

本轮测试范围（按“仅测试修改相关代码”执行）：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/mini_codex4lc
```

结果：

- `9 passed`

覆盖点：

- Planner/ReAct 协议解析
- Prompt 配置加载
- Runner 主流程与产物落盘
- CLI 入口调用与输出

说明：

- Warning 为 pytest 对 dataclass `TestCase` 的收集提示，不影响功能。

## 13) 文档重构（按 `src` 项目）

日期：2026-03-16

改动：

- 重写 `docs/leetcode_multi_agent/ARCHITECTURE.md`，按 `src/execution`、`src/leetcode_multi_agent`、`src/leetcode_ma_webui` 组织。
- 新增 `docs/SRC_MAP.md`，提供源码目录与文档协议映射。
- 更新 `README.md`、`docs/leetcode_multi_agent/USAGE.md`、`docs/leetcode_multi_agent/interfaces/README.md` 的目录导航。

## 14) 数据协议耦合治理（六项）

日期：2026-03-16

改造项：

1. 协议层单一真源（`src/leetcode_multi_agent/protocols/`）
2. 所有 Agent 输出显式 `schema_version`
3. Orchestrator -> ScoreAgent 改为强类型 `ScoreAgentContext`
4. 严格写入 / 宽松读取版本策略
5. 协议错误类型统一（validation/version/semantic）
6. 新增 `tests/contracts/` 合约测试

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/contracts tests/execution tests/pipeline tests/integration tests/webui
```

结果：

- `43 passed, 4 warnings`

## 15) 大版本重构（TODO1~TODO4）

日期：2026-03-16

改造范围：

1. 删除 LeetCode 兼容层（直接依赖 `leetcode_core`）
2. 日志工具独立项目化（`src/activity_log`）+ SQLite 事件库
3. 补齐 `docs/tests` 的项目对应目录（`leetcode_core`、`activity_log`）
4. 提示词改为 `prompts/*.md + config.json` 配置化管理

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/contracts tests/activity_log tests/execution tests/leetcode_core tests/pipeline tests/webui
```

结果：

- `50 passed, 5 warnings`

说明：

- Warning 为 pytest 对 dataclass 命名（`Test*`）的收集提示，不影响功能。
- 日志数据库默认路径：`data/logs/events.db`。

## 16) Tool Executor（v2）

日期：2026-03-17

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest tests/tool_executor -q
```

结果：

- `20 passed`

覆盖点：

- `registry/router/executor/loader` 核心能力
- `tools.v2.json` 默认配置加载
- 现有工具适配器（执行、存储、LeetCode 接口）
- `ToolExecutionService` 默认调用链路

## 17) 全链路切换到 Tool Executor（v2）

日期：2026-03-17

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/tool_executor tests/pipeline tests/webui
```

结果：

- `40 passed, 4 warnings`

覆盖点：

- 编排层：`orchestrator` 默认执行链路走 `ToolExecutionService`
- CLI：`list-runs` / `score-trend` / `fetch-leetcode` 走 `ToolExecutionService`
- WebUI：查询、拉题、提交流程走 `ToolExecutionService`
- 工具执行层：类型化封装、错误映射、日志透传

## 18) TestAgent 失败容错（v2）

日期：2026-03-17

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/pipeline
```

结果：

- `7 passed, 4 warnings`

覆盖点：

- 新增 `tests/pipeline/test_orchestrator_test_generation_fault_tolerance.py`
- 验证 TestAgent 测试生成失败时：
  - 不中断整题流程
  - 仍可完成评分、落盘与总结
  - `test_rounds` 中包含 `runtime_error_type=test_generation_failed`

## 19) Duel 工具（execution + tool_executor）

日期：2026-03-18

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/execution/test_duel_case_generator.py \
  tests/execution/test_duel_runner.py \
  tests/tool_executor/test_builtin_adapters.py \
  tests/tool_executor/test_service.py \
  tests/tool_executor/test_loader.py
```

结果：

- `22 passed`

覆盖点：

- `src/execution/duel_case_generator.py`：对拍样例生成
- `src/execution/duel_runner.py`：candidate/oracle 对拍执行
- `src/tool_executor/config/tools.v2.json`：新工具注册
- `ToolExecutionService`：`generate_duel_cases/run_duel` wrapper

## 20) mini_codex4lc 状态机改造回归（v2）

日期：2026-03-18

执行：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/mini_codex4lc \
  tests/tool_executor \
  tests/execution/test_duel_case_generator.py \
  tests/execution/test_duel_runner.py
```

结果：

- `48 passed`

覆盖点：

- `mini_codex4lc` 从 Planner 模式切换到 6 状态机
- 状态内 ReAct 协议（`tool_call/state_done/final_answer`）
- 默认对拍流程（`generate_duel_cases/run_duel`）
- 旧 planner 代码删除后的回归验证

### 指定题目实跑（真实 Ollama）

命令：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m mini_codex4lc.cli run \
  --problem data/leetcode_multi_agent/leetcode/normalized/largest-submatrix-with-rearrangements.json \
  --backend openai
```

结果：

1. 第一次运行完成，输出目录：
   - `outputs/mini_codex4lc/largest-submatrix-with-rearrangements/20260318_193608_286088_largest-submatrix-with-rearrangements`
   - 结果：`pass=0/4`，`stop=max_steps_reached`
2. 第二次运行触发模型超时：
   - `APITimeoutError: Request timed out.`
