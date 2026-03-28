# 开发日志

说明：

- 历史记录中若出现 `data/leetcode/...`、`docs/shared/`、旧兼容层文件名或旧接口文档路径，属于当时阶段性结构。
- 当前有效目录结构以根目录 `README.md`、`docs/SRC_MAP.md` 和各 `src/<project>/README.md` 为准。

## 2026-03-24（v2：mini_codex4lc runner 解耦收敛）

### 本次目标

- 继续拆分 `runner.py`，将工具目录、状态更新、IO、风险指标抽离为独立模块。
- 保持行为不变，优先保证主链路可回归。

### 本次完成

1. `runner.py` 角色收敛
- `runner.py` 保留主循环编排与结束判定，不再承载大段工具处理细节。
- 行数从早期 1k+ 继续下降到当前约 600+ 量级。

2. 新增模块并接入
- 新增 `src/mini_codex4lc/tool_catalog.py`
  - 负责工具名规范化（legacy -> workspace）与 allowlist 解析。
- 新增 `src/mini_codex4lc/runtime_helpers.py`
  - 负责参数归一化、working_state 回写、观测摘要。
- 新增 `src/mini_codex4lc/runtime_io.py`
  - 负责产物落盘、workspace 读取、runtime context 注入。
- 新增 `src/mini_codex4lc/risk_tracker.py`
  - 负责风险计数与导出。

3. 风险计数统一
- `runner.py` 从手写 `dict` 计数切换为 `RiskTracker`，避免散落的 key 字符串逻辑。

4. 文档同步
- 更新：
  - `docs/SRC_MAP.md`
  - `docs/mini_codex4lc/README.md`
  - `docs/mini_codex4lc/runtime_contract.md`

### 验证结果

- 命令：
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/mini_codex4lc tests/mini_codex4lc_webui/test_services.py tests/execution/test_sandbox_runner.py`
- 结果：
  - `41 passed in 0.86s`

## 2026-03-23（v2：execution 修复清单收敛）

## 2026-03-24（v2：mini_codex4lc 风险治理与主链路收敛）

### 本次目标

- 打通 `mini_codex4lc` 的沙盒“禁止降级”配置。
- 清理关键路径吞异常。
- 统一 `run` / `run-online` 主链路。
- 清理状态机遗留死配置字段。
- 工具白名单外置化。
- 增加风险指标落盘。
- Prompt 上下文先做“去重复”压缩（仅移除 user prompt 重复工具目录）。
- 同步文档与回归矩阵。

### 本次完成

1. 沙盒禁止降级配置
- `MiniCodexSettings` 新增 `sandbox_fail_on_degrade`。
- `MC4LC_SANDBOX_FAIL_ON_DEGRADE` / `LMA_SANDBOX_FAIL_ON_DEGRADE` 已接入解析。

2. 吞异常清理
- `runner.py` 中 workspace 读写与 runtime context 注入异常改为 warning 事件日志，不再静默吞掉。

3. 主链路统一
- `leetcode-ma-mini run-online` 改为直接走 `MiniCodexRunner.run_problem(..., require_online_accept=True)`。
- 不再走 benchmark runner 的旁路。

4. 死配置清理
- 移除 `state_max_turns/max_base_repair_rounds/max_duel_repair_rounds` 在 `mini_codex4lc` 的设置与策略字段。

5. 工具白名单外置化
- 新增 `src/mini_codex4lc/resources/tool_allowlist.v2.json`。
- 新增 `mini_codex4lc_tool_allowlist_profile/path` 配置并在 runner 启动时加载。

6. 风险指标落盘
- `SingleRunSummary` 新增：
  - `online_attempted/online_accepted/online_status_msg/online_submission_id`
  - `risk_metrics`
- 当前风险指标：
  - `protocol_errors/tool_not_allowed/tool_normalize_errors/submission_attempts/sandbox_degrade_events`

7. Prompt 去重复压缩
- `user_prompt` 不再重复注入 `available_tools`。
- 工具目录仅通过 `system prompt` 的 Runtime Tool Catalog 注入。

8. 文档与回归矩阵
- 更新：
  - `docs/mini_codex4lc/README.md`
  - `docs/mini_codex4lc/runtime_contract.md`
  - `docs/mini_codex4lc/ENV.md`
  - `docs/mini_codex4lc/prompt_contract.md`
- 新增：
  - `docs/mini_codex4lc/regression_matrix.md`

### 本次目标

- 修复执行层中已识别的策略语义与可观测性问题。
- 补齐降级行为、工具输出和测试脚本解析的回归测试。
- 同步执行层协议文档，确保后续接入方可直接对齐。

### 本次完成

1. 沙盒降级策略可控化
- 新增配置：`LMA_SANDBOX_FAIL_ON_DEGRADE`（默认 `0`）。
- `backend=auto` 且 `nsjail` 不可用时：
  - `fail_on_degrade=1`：直接抛错阻断。
  - 否则降级到 `process` 并透传降级标记。

2. 结果可观测性增强
- `SandboxExecResult` 新增：
  - `sandbox_degraded`
  - `degrade_reason`
- `shell_list_directory/read_file/search_text/write_file` 输出统一补齐这两个字段。

3. 执行与解析稳健性
- `search_text`：
  - `rg` 可用时优先使用 `rg --json` 结构化解析；
  - 不可用时回退 `grep`。
- `test_script_runner`：
  - 增加 JSON 提取容错（整体 JSON、最后一行 JSON、fenced block）。
  - 非 JSON 错误信息附带 stdout/stderr 预览。

4. 错误语义扩展与日志改进
- `ExecutionErrorType` 扩展为：
  - `sandbox_config/timeout/runtime/validation/io/network/auth/rate_limit`
- workspace 工具中 `chmod` 失败从静默吞异常改为 `warning` 日志。

5. 文档同步
- 更新：
  - `docs/execution/sandbox_contract.md`
  - `docs/execution/shell_tools_contract.md`
  - `docs/execution/runner_contract.md`
  - `docs/execution/execution_service_contract.md`
  - `docs/leetcode_multi_agent/ENV.md`

### 验证结果

- 命令：
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/execution/test_sandbox_runner.py tests/execution/test_shell_tools.py tests/execution/test_test_script_runner.py tests/execution/workspace_tools/test_workspace_tools_service.py tests/tool_executor`
- 结果：
  - `58 passed in 1.44s`

## 2026-03-23（v2：竞赛级模板库四阶段落地）

### 目标

- 将 `templates/` 从“高频模板集合”扩展为“全面算法竞赛模板库”。
- 引入 OI Wiki 知识体系卡片，并生成机器可读路由索引。
- 保持 `template_retrieve` 可直接利用索引命中，未命中再回退到 LLM 探索。

### 阶段完成情况

1. 阶段1（骨架与规范）
- 新增构建脚本：`scripts/template_library/build_competitive_library.py`
- 统一模板目录骨架：`core / vendor / knowledge / index / tests`
- 生成阶段报告：`templates/index/phase_report.json`

2. 阶段2（模板扩充）
- 同步 PyRival 模板镜像到：`templates/vendor/pyrival/`
- 同步 ac-library-python 模板镜像到：`templates/vendor/atcoder/`
- 保留并整合本地模板到：`templates/core/`
- 当前模板总量：`151`（满足阶段阈值）

3. 阶段3（OI Wiki 体系）
- 生成 OI Wiki 风格知识卡片：`templates/knowledge/oi_wiki/*.md`
- 生成路由与映射索引：
  - `templates/index/template_index.json`
  - `templates/index/topic_map.json`
  - `templates/index/routing_rules.json`

4. 阶段4（检索接入与质量）
- `src/tool_executor/template_scout.py`
  - 增加索引直取路径：query 命中 routing rules 时直接返回模板代码。
  - 保留原 LLM + shell 探索回退路径。
- 新增测试：
  - `tests/templates/test_template_library.py`
  - `tests/tool_executor/test_template_scout.py` 补充索引命中用例

### 验证

- 命令：
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python scripts/template_library/build_competitive_library.py`
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest tests/templates/test_template_library.py tests/tool_executor/test_template_scout.py tests/tool_executor/test_loader.py tests/tool_executor/test_builtin_adapters.py tests/tool_executor/test_service.py tests/mini_codex4lc/test_prompts_loader.py tests/mini_codex4lc/test_runner.py`

## 2026-03-23（v2：仓库清理，移除过时提示词链路）

### 本次目标

- 清理仓库中的无关运行缓存文件。
- 移除 `mini_codex4lc` 过时的单文件提示词兼容链路，统一为组件化提示词体系。

### 本次完成

1. 过时提示词链路移除
- 删除：
  - `src/mini_codex4lc/prompts/templates/react_loop_system.md`
- 更新：
  - `src/mini_codex4lc/prompts/config.json`
    - 移除 `legacy_single_prompt` profile。
  - `src/mini_codex4lc/prompts/__init__.py`
    - 删除 legacy 分支逻辑，统一走组件化 prompt 拼装。
  - `src/mini_codex4lc/prompts/loader.py`
    - 清理未再使用的 profile map 导出函数。

2. 测试与文档同步
- 更新：
  - `tests/mini_codex4lc/test_prompts_loader.py`
    - 删除 legacy 兼容用例，改为组件化配置断言。
  - `docs/mini_codex4lc/prompt_contract.md`
  - `docs/mini_codex4lc/README.md`

3. 非跟踪运行缓存清理（工作区）
- 清空 `__pycache__`、`.pytest_cache` 等运行缓存目录（不影响 git 跟踪文件）。

### 验证结果

- 命令：
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest tests/mini_codex4lc/test_prompts_loader.py tests/mini_codex4lc/test_runner.py tests/tool_executor/test_loader.py tests/tool_executor/test_builtin_adapters.py tests/tool_executor/test_service.py`
- 结果：
  - `35 passed in 1.02s`

## 2026-03-23（v2：prompt-tool 解耦 + LeetCode run/submit 工具闭环）

### 本次目标

- 完成 `mini_codex4lc` 的提示词-工具解耦，保留 A/B 实验空间。
- 新增并接入 `workspace_leetcode_run`、`workspace_leetcode_submit` 两个工具。
- 让单 Agent 循环可以拿到在线提交结果并继续决策。

### 本次完成

1. Prompt 组件化与兼容
- `src/mini_codex4lc/prompts/config.json`
  - 新增 `default`、`ab_compact_v1`、`legacy_single_prompt` 三个 profile。
- `src/mini_codex4lc/prompts/loader.py`
  - 新增 `load_prompt_optional`、`load_prompt_profile_map`。
- `src/mini_codex4lc/prompts/__init__.py`
  - 新增 `build_react_loop_system_prompt` 组件化拼装。
  - 运行时自动注入 Runtime Tool Catalog。
- `src/mini_codex4lc/react_loop_agent.py`
  - 切换到新的 system prompt 构建函数。

2. Tool Executor 新工具
- `src/tool_executor/adapters.py`
  - 新增 `workspace_leetcode_run`（本地运行）。
  - 新增 `workspace_leetcode_submit`（在线提交 + 轮询 + 诊断摘要 + 落盘）。
- `src/tool_executor/config/tools.v2.json`
  - 注册两个新工具。
- `src/tool_executor/service.py`
  - 新增两个工具的 service wrapper。

3. Runner 接入与工作态回灌
- `src/mini_codex4lc/runner.py`
  - 主 Agent 白名单加入新工具。
  - 参数归一化、结果摘要、状态更新加入新工具处理逻辑。
  - `working_state` 新增 `online_submission_summary`。
  - `run_summary.json` 新增 `online_submission_path`。
  - 运行时上下文注入新增 `problem_slug`。

4. 测试补齐
- 更新：
  - `tests/mini_codex4lc/test_prompts_loader.py`
  - `tests/mini_codex4lc/test_runner.py`
  - `tests/tool_executor/test_loader.py`
  - `tests/tool_executor/test_builtin_adapters.py`
  - `tests/tool_executor/test_service.py`
- 新增覆盖：
  - Prompt 组件化拼装与 legacy 兼容。
  - `workspace_leetcode_run` / `workspace_leetcode_submit` 适配器。
  - runner 在线提交状态回灌。

### 验证结果

- 命令：
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest tests/mini_codex4lc/test_prompts_loader.py tests/mini_codex4lc/test_runner.py tests/tool_executor/test_loader.py tests/tool_executor/test_builtin_adapters.py tests/tool_executor/test_service.py`
- 结果：
  - `36 passed in 0.90s`

## 2026-03-22（v2：mini_codex4lc 切换为单 ReAct loop）

### 本次目标

- 将 `mini_codex4lc` 从“硬编码状态机 + 状态内 ReAct”改为“单 ReAct loop”。
- 运行时不再编排状态迁移，仅做：
  - 上下文构建
  - 工具路由与执行（Tool Executor）
  - 观测回灌
  - 预算控制
  - 最薄完成性判断（`final_answer` 需通过本地样例）
- 清理旧状态机相关代码与提示词文件，更新文档与 Web 文案。

### 本次完成

1. 代码结构改造
- 移除：
  - `src/mini_codex4lc/state_machine.py`
  - `src/mini_codex4lc/react_agent.py`
  - `src/mini_codex4lc/model/state_name.py`
  - `src/mini_codex4lc/prompts/templates/state_*.md`
- 新增：
  - `src/mini_codex4lc/react_loop_agent.py`
  - `src/mini_codex4lc/prompts/templates/react_loop_system.md`
- `src/mini_codex4lc/runner.py`
  - 重写为单 loop：模型输出 `tool_call/final_answer`，工具执行结果写入 `react_trace` 并回灌。
  - `final_answer` 增加本地样例校验，不通过则继续循环修复。

2. 协议与提示词
- `src/mini_codex4lc/protocol.py`
  - `action_type` 收敛为 `tool_call/final_answer`。
  - 保留转义代码解码与 `tool_name/final_code` 轻量推断。
- `src/mini_codex4lc/prompts/config.json`
  - profile 收敛为单键 `react_loop_system`。

3. 产物与兼容
- `mini_codex4lc` 输出不再写 `state_machine.json`（历史版本遗留产物）。
- `leetcode_benchmark` 的异常回退输出同步去除 `state_machine.json`。

4. 测试与回归
- 定向测试：
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/mini_codex4lc`
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/leetcode_benchmark`
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/mini_codex4lc_webui`

5. 真实题目运行 + 自动提交（Ollama）
- 命令：
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m mini_codex4lc.cli run-online --problem examples/problems/two_sum.json --backend openai --model qwen3-coder-next:latest --debug`
- 结果（一次观测）：
  - `local=4/4`
  - `online=AC`
  - `submission_id` 在控制台输出与 `online_submission.json` 中可追溯
  - 输出目录：`outputs/mini_codex4lc/two-sum/<run_id>/`

## 2026-03-22（v2：implement 切换 template_retrieve 子代理）

### 本次目标

- 按新设计将 `mini_codex4lc` 的 `implement` 状态改为仅调用 `template_retrieve`。
- 子代理内部负责模板检索与只读工具调用，主代理不再直接访问模板 shell 工具。
- 保持失败兜底行为：检索失败返回空，不阻塞主流程。

### 本次完成

1. Tool Executor 新增模板检索子代理
- 新增：`src/tool_executor/template_scout.py`
- 作用：
  - 输入仅 `query`
  - 内部仅允许 `shell_list_directory / shell_search_text / shell_read_file`
  - 输出固定 `{"templates": [...], "message": "..."}`
  - 异常或未命中返回空 `{"templates":[],"message":""}`
- 兼容增强：
  - 子代理允许把 `action_type` 写成工具名（如 `shell_read_file`），运行时会自动归一为 `tool_call`。

2. 工具注册与适配
- `src/tool_executor/config/tools.v2.json` 新增 `template_retrieve`。
- `src/tool_executor/adapters.py` 新增 `template_retrieve(...)` 适配函数。

3. mini_codex4lc 切换
- `src/mini_codex4lc/state_machine.py`
  - `implement.allowed_tools` 改为仅 `template_retrieve`。
- `src/mini_codex4lc/runner.py`
  - 删除 implement 状态下对模板 shell 工具的参数归一化与工作态摘要逻辑。
  - 新增 `template_retrieve` 参数归一化、结果摘要与 working_state 注入。
  - 主流程不再要求 README 先读守卫。
- `src/mini_codex4lc/prompts/templates/state_implement_system.md`
  - 改为模板子代理调用协议与示例。

4. 测试补齐
- 新增：`tests/tool_executor/test_template_scout.py`
- 更新：
  - `tests/tool_executor/test_builtin_adapters.py`
  - `tests/tool_executor/test_loader.py`
  - `tests/mini_codex4lc/test_runner.py`

5. 运行时健壮性修复（LLM JSON 截断）
- `src/mini_codex4lc/react_agent.py`
  - 将 `Failed to parse model JSON output` 映射为 `ProtocolParseError`。
  - 让运行时按协议错误重试，而不是直接终止整次 run。
- `tests/mini_codex4lc/test_runner.py`
  - 新增 “LLM JSON 解析失败后继续运行” 回归测试。

### 验证结果

1. 定向测试
- 命令：
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/tool_executor/test_template_scout.py tests/tool_executor/test_builtin_adapters.py tests/tool_executor/test_loader.py tests/mini_codex4lc/test_runner.py`
- 结果：
  - `28 passed in 0.64s`

2. 完整例题运行（Ollama）
- 命令：
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m mini_codex4lc.cli run --problem data/leetcode_multi_agent/leetcode/normalized/maximum-points-activated-with-one-addition.json --backend openai --model qwen3-coder-next:latest --debug`
- 结果：
  - 流程可完整结束，不再因 JSON 截断直接崩溃。
  - 一次回归结果：`pass=0/3`，`steps=16`，`stop=fallback_candidate_code`（模型策略质量问题，不是流程异常）。

3. 稳定样例回归（Ollama）
- 命令：
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m mini_codex4lc.cli run --problem examples/problems/two_sum.json --backend openai --model qwen3-coder-next:latest --debug`
- 结果：
  - `pass=4/4`
  - `steps=9`
  - `tool_calls=3`
  - `tool_errors=0`
  - `stop=final_answer`

## 2026-03-19（v2：模板库扩充 + implement 受限 shell 探索）

### 本次目标

- 完整梳理用户提供的 `常见模板/` 目录，重建更适合 LeetCode 的本地模板库。
- 把 `mini_codex4lc` 的 `implement` 状态从旧模板工具链切到受限 `shell_*`。
- 强化“先读 `README.md`，再搜索/浏览，再读模板文件”的探索路径。
- 修复真实运行中暴露的“implement 达到轮次上限后被强制迁移”的问题。

### 本次完成

1. 模板库扩充
- 重新整理仓库根目录 `templates/`
- 当前分类：
  - `arrays/`
  - `binary_search/`
  - `data_structures/`
  - `dynamic_programming/`
  - `graph_search/`
  - `math/`
  - `strings/`
  - `trees/`
- 从用户 `常见模板/` 中提炼出高频、通用、适合 LLM 复用的骨架，并补充：
  - 二维前缀和
  - 树状数组
  - 线段树
  - 数位 DP
  - LIS
  - Dijkstra
  - 拓扑排序
  - 快速幂 / 矩阵快速幂
  - 质数筛
  - 异或线性基
  - LCA 倍增
- 根目录 `templates/README.md` 现在只保留模板库导航信息，便于模型快速建立全局视图。

2. execution / tool_executor 改造
- `src/execution/shell_tools/commands/` 新增：
  - `search_text.py`
- `ShellToolService` 新增：
  - `shell_search_text`
- `tool_executor` 同步完成：
  - `tools.v2.json` 注册
  - `adapters.py` 适配
  - `service.py` 封装

3. mini_codex4lc 行为切换
- `implement` 状态白名单改为：
  - `shell_read_file`
  - `shell_list_directory`
  - `shell_search_text`
- 运行时限制：
  - `workspace_root` 固定到仓库根目录 `templates/`
  - 模型路径使用相对 `templates/` 的相对路径
  - 第一次模板动作必须是读取 `README.md`
- working_state 新增模板探索状态：
  - `root_readme_read`
  - 最近一次搜索 / 读文件摘要

4. 状态机健壮性修复
- 新增“最小产物守卫”：
  - `implement` 没有 `candidate_code` 时，到达 `state_max_turns` 不再强制迁移
  - `base_test` 没有当前版本测试结果时，也不会被轮次上限强行推走
- 真实收益：
  - `README -> 搜索 -> 读模板` 这类三步探索不会再把 `implement` 提前推到 `base_test`

### 验证结果

1. 定向测试
- 命令：
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/execution/test_shell_tools.py tests/tool_executor/test_loader.py tests/tool_executor/test_service.py tests/tool_executor/test_builtin_adapters.py tests/mini_codex4lc/test_runner.py tests/mini_codex4lc/test_prompts_loader.py`
- 结果：
  - `36 passed in 0.86s`

2. 实题运行
- 命令：
  - `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m mini_codex4lc.cli run --problem data/leetcode_multi_agent/leetcode/normalized/maximum-points-activated-with-one-addition.json --backend openai --debug`
- 最新结果：
  - `run_id=20260319_220743_261702_maximum-points-activated-with-one-addition`
  - `pass=3/3`
  - `steps=14`
  - `tool_calls=7`
  - `tool_errors=0`
  - `stop=final_answer`
- 模板探索轨迹确认：
  - 第 1 个 `implement` 工具调用：`shell_read_file(path='README.md')`
  - 第 2 个 `implement` 工具调用：`shell_search_text(query='class UnionFind')`
  - 第 3 个 `implement` 工具调用：`shell_read_file(path='data_structures/union_find.py')`
  - 第 6 步出现 `state_forced_retry`，说明“轮次上限但最小产物未完成时留在原状态”已生效

## 2026-03-19（v2：本地模板库 + implement 状态模板探索）

### 本次目标

- 在仓库内整理一套高质量算法模板，供 Agent 后续复用。
- 给 `mini_codex4lc` 的 `implement` 状态增加“只读模板探索”能力。
- 保证模型只能读模板库，不能借 shell 工具越权读取项目其他文件。

### 本次完成

1. 模板库整理
- 新增仓库级目录：`templates/`
- 当前分类：
  - `arrays/`
  - `binary_search/`
  - `graph_search/`
  - `data_structures/`
  - `dynamic_programming/`
  - `strings/`
- 每个模板文件统一采用：
  - 适用场景
  - 复杂度
  - 注意事项
  - 最小可复用代码骨架

2. execution 模板探索能力
- 采用 `src/execution/shell_tools/` 提供模板探索能力。
- 暴露只读工具：
  - `shell_list_directory`
  - `shell_search_text`
  - `shell_read_file`
- 安全边界：
  - 固定只读仓库根目录 `templates/`
  - 路径越界直接拒绝
  - 不提供写能力

3. Tool Executor 接入
- `src/tool_executor/config/tools.v2.json` 接入受限 `shell_*` 工具。
- `src/tool_executor/adapters.py` 增加 shell 工具适配。
- `src/tool_executor/service.py` 增加 shell 工具轻量封装。

4. mini_codex4lc 接入
- `implement` 状态工具白名单更新为：
  - `shell_list_directory`
  - `shell_search_text`
  - `shell_read_file`
- 运行时增强：
  - 模板搜索和读文件结果会进入 trace/working_state
  - 后续轮次可基于模板摘要继续推理
- 提示词增强：
  - 明确要求实现阶段按“列目录 -> 搜关键词 -> 读模板”渐进探索
  - 竞赛题 / 结构不清晰时优先调用模板工具至少一次

### 验证结果

1. 定向测试
- `tests/execution/test_shell_tools.py`
- `tests/tool_executor/test_loader.py`
- `tests/tool_executor/test_service.py`
- `tests/tool_executor/test_builtin_adapters.py`
- `tests/mini_codex4lc/test_runner.py`
- `tests/mini_codex4lc/test_prompts_loader.py`
- 结果：`30 passed`

2. 实题运行
- 题目：
  - `data/leetcode_multi_agent/leetcode/normalized/maximum-points-activated-with-one-addition.json`
- 命令：
  - `python -m mini_codex4lc.cli run --problem data/leetcode_multi_agent/leetcode/normalized/maximum-points-activated-with-one-addition.json --backend openai --debug`
- 关键现象：
  - `implement` 状态真实调用了 `shell_search_text`
  - 随后继续调用了 `shell_read_file`
- 说明模板探索链路已经从“可用”变成“会被模型实际使用”

## 2026-03-19（v2：竞赛抓取脚本收尾 + 文档边界清理）

### 本次目标

- 为 `leetcode_core` 补齐最近 10 场 regular contest 的真实抓取与归一化脚本。
- 修复真实执行中暴露的 contest 编号探测与空场次筛选问题。
- 收尾仓库级文档边界，清理已废弃共享文档引用。

### 本次完成

1. `leetcode_core` 竞赛抓取能力落地
- 新增 `src/leetcode_core/contest_sync.py`
- 新增 dataclass：
  - `src/leetcode_core/model/contest_question_ref.py`
  - `src/leetcode_core/model/contest_info.py`
  - `src/leetcode_core/model/contest_cache_result.py`
- 对外导出更新到：
  - `src/leetcode_core/__init__.py`
  - `src/leetcode_core/model/__init__.py`

2. 一次性竞赛抓取脚本
- 新增 `scripts/fetch_recent_contests.py`
- 能力：
  - 动态探测最近周赛 / 双周赛编号
  - 抓取最近 10 场 regular contest
  - 注入现有拉题归一化能力
  - 产出本地 manifest

3. 真实问题修复
- 修复 `find_latest_regular_contest_number(...)`
  - 不再假设 `weekly-contest-1` 存在。
  - 改为先探测任意存在 seed，再向上二分。
- 修复 `fetch_recent_regular_contests(...)`
  - 跳过 `question_refs=[]` 的未来占位场次。
  - 保证“最近 10 场”能得到真实 `40` 道题，而不是被空 contest 占位。

4. 文档边界清理
- 删除旧共享文档目录：`docs/shared/`
- 删除已废弃接口文档：
  - `docs/leetcode_multi_agent/interfaces/leetcode_sync_contract.md`
  - `docs/leetcode_multi_agent/interfaces/leetcode_submit_contract.md`
- 重写 / 收尾：
  - `Intro.md`
  - `docs/README.md`
  - `docs/SRC_MAP.md`
  - `docs/execution/*`
  - `docs/leetcode_core/*`
  - `docs/leetcode_multi_agent/*`
  - `docs/leetcode_ma_webui/*`
  - `docs/mini_codex4lc/*`
  - `docs/mini_codex4lc_webui/*`
  - `docs/tool_executor/*`

### 验证结果

1. 定向测试
- `tests/leetcode_core/test_sync.py`
- `tests/leetcode_core/test_submit.py`
- `tests/leetcode_core/test_contest_sync.py`
- `tests/execution/test_duel_dataset_builder.py`
- `tests/tool_executor/test_service.py`
- `tests/tool_executor/test_builtin_adapters.py`
- `tests/tool_executor/test_loader.py`
- `tests/webui/test_api.py`
- `tests/webui/test_services_tool_executor.py`
- `tests/mini_codex4lc_webui/test_services.py`
- 结果：`50 passed`

2. 真实脚本
- `scripts/fetch_recent_contests.py --limit 10`
- 结果：
  - `contest_count=10`
  - `unique_problem_count=40`
  - `errors=0`
  - 输出：`data/leetcode_multi_agent/leetcode/contests/recent_regular_contests_top10.json`

## 2026-03-18（v2：mini_codex4lc 稳定性修复与实题回归）

### 改造目标

- 按“受控状态机 + 状态内 ReAct”要求补齐鲁棒性，降低本地 Ollama 调用超时与协议抖动导致的中断。
- 完成 `largest-submatrix-with-rearrangements` 实题回归，并针对暴露问题修复。

### 本次完成

1. 执行层兼容（类型注解）
- `execution.code_runner` / `execution.duel_runner` 的 harness 预置 `typing` 常用符号（`List/Optional/...`）。
- 修复候选代码未显式 `from typing import List` 时的 `NameError`。

2. 状态机运行时守卫
- `implement`：`state_done` 必须提供 `candidate_code`。
- `base_test`：必须先对“当前代码版本”执行 `run_solution_tests` 才允许迁移。
- 增加 `candidate_revision` 与 `base_run_candidate_revision`，防止旧测试结果驱动迁移。
- 最终无代码时不再抛异常中断，改为 `fallback_placeholder_code` 产出占位实现。

3. 协议容错增强
- `protocol.parse_action_response` 支持动作推断：
  - 状态名动作（如 `implement`）归一为 `state_done`
  - 缺失 `action_type` 时按 `tool_name/final_code/状态字段` 推断

4. Ollama 本地 qwen3 调优
- `OpenAICompatibleBackend` 对 `localhost:11434 + qwen3*` 默认注入：
  - `extra_body={"think": false}`
  - `max_tokens=1200`
- 目标：降低长思维链和超长输出引发的 API 超时概率。

5. 测试补充
- 新增：`tests/leetcode_multi_agent/test_llm.py`（验证 `think=false` 与 `max_tokens` 注入）
- 新增：
  - `tests/execution/test_code_runner.py`（typing 注解兼容）
  - `tests/execution/test_duel_runner.py`（typing 注解兼容）
  - `tests/mini_codex4lc/test_runner.py`（协议容错/状态守卫/占位兜底）
  - `tests/mini_codex4lc/test_protocol.py`（动作推断）

6. 实题回归结论
- 题目：`data/leetcode_multi_agent/leetcode/normalized/largest-submatrix-with-rearrangements.json`
- 修复后可稳定完成 run，不再因协议异常或无代码直接崩溃。
- 在 `qwen3:1.7b` 下结果仍有波动（可见 `3/4` 与 `0/4`），主要瓶颈是模型解题能力与输出稳定性，而非流程中断。

## 2026-03-18（v2：同仓双项目边界重构第一轮）

### 改造目标

- 在不拆仓前提下，切开 `leetcode_multi_agent` 与 `mini_codex4lc` 的环境依赖与文档边界。
- 保留共享基础设施层（`tool_executor/execution/activity_log/leetcode_core`）统一维护。

### 本次完成

1. mini 配置解耦
- 新增 `src/mini_codex4lc/config.py` 与 `MiniCodexSettings`。
- `mini_codex4lc` 不再依赖 `leetcode_multi_agent.config.load_settings`。
- 新增 `MC4LC_*` 命名空间与环境文件加载优先级：
  - `--env-file`
  - `MC4LC_ENV_FILE`
  - `.env.mini_codex4lc`
  - `.env`
- 兼容读取旧变量：`LMA_MINI_CODEX4LC_*` 与 `LLM_*`。

2. LMA 环境文件边界
- `leetcode_multi_agent.config.load_settings` 新增 `env_file` 参数。
- 新增 LMA 环境文件加载优先级：
  - `--env-file`
  - `LMA_ENV_FILE`
  - `.env.leetcode_multi_agent`
  - `.env`
- `leetcode-ma` CLI 增加全局参数 `--env-file`。

3. 默认路径隔离
- `leetcode_multi_agent` 默认路径切到 `data/leetcode_multi_agent/*`。
- `mini_codex4lc` 默认路径使用 `data/mini_codex4lc/*` + `outputs/mini_codex4lc/*`。

4. 文档边界重构
- 新增 `docs/shared/`：
  - `README.md`
  - `environment_boundary.md`
- 新增项目级环境文档：
  - `docs/leetcode_multi_agent/ENV.md`
  - `docs/mini_codex4lc/ENV.md`
- 更新 `README.md`、`docs/README.md`、`docs/SRC_MAP.md`、`docs/leetcode_multi_agent/USAGE.md` 等索引与使用说明。

5. 环境模板拆分
- 新增 `.env.leetcode_multi_agent.example`
- 新增 `.env.mini_codex4lc.example`

## 2026-03-18（v2：mini_codex4lc debug 回溯 + 代码转义修复）

### 改造目标

- `mini_codex4lc` 在 debug 模式下可回溯模型输入/输出。
- 修复 `solution.py` 偶发出现字面量转义（如 `\\n`）的问题。

### 本次完成

1. debug 回溯能力
- `leetcode-ma-mini --debug` 下自动启用：
  - `log_level=DEBUG`
  - `log_prompt_mode=preview`
  - `log_code_mode=preview`
  - `log_preview_chars>=8000`
- LLM 事件增加 `debug_tag`：
  - planner: `mini_codex4lc.debug.planner`
  - react: `mini_codex4lc.debug.react`
  - llm logger bind: `mini_codex4lc.debug.llm`

2. 代码转义修复
- 在 `mini_codex4lc/protocol.py` 新增代码文本归一化：
  - 二次字符串包裹解包
  - 单行 `\\n/\\r\\n` 双重转义还原
- 作用于 `candidate_code` 与 `final_code`，落盘 `solution.py` 前统一生效。

3. 测试补充
- `tests/mini_codex4lc/test_protocol.py`：
  - 新增 escaped code 解析测试
- `tests/mini_codex4lc/test_runner.py`：
  - 新增 `solution.py` 转义修复回归测试
  - 新增 debug tag 元数据测试
- `tests/mini_codex4lc/test_cli.py`：
  - 新增 debug 覆盖项测试

## 2026-03-17（v2：LeetCode 自动运行/提交 + Shell Tools 扩展）

### 阶段目标

- 新增 LeetCode 拉题后直接运行能力（`run-leetcode`）。
- 新增自动提交能力（无需人工确认）。
- 在 `src/execution/` 下增加独立 shell 工具项目包，并接入 Tool Executor。

### 本次完成内容

1. LeetCode 自动化链路
- CLI 新增：
  - `run-leetcode`
  - `submit-leetcode-auto`
- Web API 新增：
  - `POST /api/run-leetcode`
  - `POST /api/submit-leetcode-auto`
- `submit_solution` 取消人工确认门禁，改为直接提交。

2. `execution` shell 工具包
- 新增 `src/execution/shell_tools/`：
  - `service.py`：统一入口
  - `base.py`：路径越界校验、写权限校验、统一命令执行
  - `commands/`：单工具单文件实现
- 当前工具：
  - `shell_list_directory`
  - `shell_read_file`
  - `shell_write_file`
  - `shell_environment_info`
- 新增 `run_command`/`build_exec_command`，复用 `process/nsjail` 沙盒策略。

3. Tool Executor 接入
- `tools.v2.json` 新增 4 个 shell 工具配置。
- 适配层新增 shell 工具适配函数。
- 保留 `shell_write_file` 审批门禁（`approval_required=true`）。

4. 前端交互调整
- 新增 `run-leetcode` 表单。
- 提交流程改为“自动提交”按钮，不再弹窗人工确认。
- 自动提交支持轮询间隔与最大轮询次数配置。

5. 文档与协议
- 新增 `docs/execution/shell_tools_contract.md`。
- 更新 `docs/tool_executor/*`、`docs/leetcode_ma_webui/*`、`docs/leetcode_multi_agent/USAGE.md`。
- Web UI 协议版本更新为 `v2`。

6. 测试
- 新增：`tests/execution/test_shell_tools.py`
- 更新：
  - `tests/execution/test_sandbox_runner.py`
  - `tests/tool_executor/test_builtin_adapters.py`
  - `tests/tool_executor/test_service.py`
  - `tests/pipeline/test_cli_tool_executor.py`
  - `tests/webui/test_services_tool_executor.py`
  - `tests/webui/test_api.py`

## 2026-03-17（v2：mini_codex4lc 单 Agent MVP）

### 阶段目标

- 落地独立单 Agent 运行时：`Planner + ReAct + Tool Executor`。
- 模块独立为 `src/mini_codex4lc/`，避免与现有多 Agent 主流程杂糅。
- 保留后续扩容接口（RAG、更多工具、自动回归基准）。

### 本次完成内容

1. 核心运行时
- 新增 `MiniCodexRunner`，完整实现：
  - `load_problem`
  - 可选记忆检索
  - Planner 规划
  - ReAct 工具循环
  - 最终代码评测
  - 产物落盘
- 工具调用统一走 `ToolExecutionService`（通过 `ToolGateway` 封装）。

2. 协议与提示词
- 新增 `protocol.py`，解析 Planner/ReAct JSON 协议。
- 新增提示词目录：
  - `prompts/config.json`
  - `templates/planner_system.md`
  - `templates/react_system.md`
- 支持环境变量切换 prompt profile 与配置文件。

3. 命令与配置
- 新增 CLI 入口：`leetcode-ma-mini`。
- `Settings/load_settings` 新增 `mini_codex4lc` 专属配置项（步数、工具错误阈值、观察窗口、记忆开关等）。
- `pyproject.toml` 增加脚本与 prompts package-data。

4. 测试
- 新增 `tests/mini_codex4lc/`：
  - `test_protocol.py`
  - `test_prompts_loader.py`
  - `test_runner.py`
  - `test_cli.py`
- 结果：`9 passed`（仅运行本次改动相关测试）。

5. 文档
- 新增 `docs/mini_codex4lc/`：
  - `README.md`
  - `runtime_contract.md`
  - `prompt_contract.md`
- 更新文档索引：`docs/README.md`、`docs/SRC_MAP.md`。

## 2026-03-10（第一阶段）

### 阶段目标

- 搭建可运行的最小多智能体刷题闭环。
- 支持 `Solver -> Reviewer -> NoteWriter` 串行流程。
- 支持本地样例执行、结果落盘、SQLite 记录。

### 完成内容

- 初始化项目结构：`src / examples / tests / docs / outputs / data`。
- 实现核心模块：配置、LLM 适配、编排器、执行器、存储、CLI。
- 增加 3 道示例题与基础测试。
- 完成 OpenAI 兼容链路验证。

## 2026-03-11（第二阶段）

### 阶段目标

- 完成并行多 Solver、投票选优、RAG 记忆检索、复盘评分体系。
- 文档与注释统一中文化。

### 完成内容

- 新增多候选求解 + 投票机制。
- 新增记忆检索与入库。
- 新增评分趋势查询。
- 文档重写为中文。

## 2026-03-11（第二阶段改进）

### 改造目标（按优先级）

1. 先做 `TestAgent + Reviewer/TestAgent` 闭环。
2. 再做 `ScoreAgent`。
3. 最后补接口文档并冻结协议版本 `v1`。
4. 增加“串行 LLM 调用”开关并默认启用。

### 本次改造完成内容

1. 闭环测试
- 新增 `TestAgent`（`generated_test_agent.py`）。
- Reviewer 新增：
  - 测试请求生成 `build_test_request`
  - 扩展测试复审 `reassess_with_extended_tests`
- 编排器接入 `Reviewer -> TestAgent -> Reviewer` 轮次流程。
- 产物新增：
  - 候选目录 `test_rounds.json`
  - 生成脚本 `gen_tests.py`
  - 生成数据 `generated_tests.jsonl`

2. 评分 Agent
- 新增 `ScoreAgent`（`score_agent.py`）。
- 新增规则分与 Agent 分融合策略：
  - `fuse_scorecard`
  - 置信度阈值回退
- 评分输入包含题目约束、基础/扩展通过率、风险、性能等上下文。

3. 串行 LLM 调用
- 新增配置 `LMA_SERIAL_LLM_CALLS`，默认 `1`（串行）。
- 支持 CLI 临时开启并行：`--llm-parallel`。
- 编排器在串行模式下按 profile 顺序执行，避免并发 LLM 调用。

4. 协议文档与版本冻结
- 新增 `docs/leetcode_multi_agent/interfaces/` 全套接口文档。
- 固定协议版本：`v1`。
- `run_summary.json` 增加 `schema_version` 与 `llm_call_mode`。

### 验证结论

- 测试：`python -m pytest -q` 通过。
- OpenAI 兼容链路：可运行。

## 2026-03-11（第二阶段日志增强）

### 改造目标

- 建立统一日志工具，支持快速定位 OpenAI/Qwen 调用与闭环阶段问题。
- 将日志协议纳入 `v1` 接口体系。

### 本次改造完成内容

1. 日志工具与配置
- 新增模块：`src/leetcode_multi_agent/logging_utils.py`。
- 支持控制台日志 + 滚动文件 `data/logs/app.log`。
- 支持运行级 JSONL：`outputs/<slug>/<run_id>/logs/run.jsonl`。
- 新增配置：`LMA_LOG_LEVEL / LMA_LOG_FORMAT / LMA_LOG_*`。

2. 主流程埋点
- 编排器新增关键事件：
  - `run.start/end`
  - `candidate.start/end`
  - `agent.*.start/end`
  - `test.exec.*`
- 日志事件包含 `run_id`、`candidate_id`、`round`、`duration_ms` 等上下文。

3. LLM 链路埋点
- OpenAI 兼容后端新增：
  - `llm.request`
  - `llm.request.fallback`
  - `llm.response`
  - `llm.error`
  - `llm.parse_error`
- 支持 Prompt/响应的 `off/hash/preview` 记录模式。

4. CLI 调试能力
- `run` / `run-all` 新增 `--debug`，可直接提升到 `DEBUG` 级日志。

5. 文档与测试
- 新增接口文档：`docs/leetcode_multi_agent/interfaces/logging_contract.md`。
- `README`、`USAGE`、`ARCHITECTURE` 已补日志说明。
- 测试新增日志工件断言（`run.jsonl` 存在且含 `run.start/run.end`）。

## 2026-03-11（大版本改造：Ollama 本地化 + 移除降级实现）

### 改造目标

1. API 调用统一切换到本地 Ollama（OpenAI 兼容）。
2. 删除所有 stub 功能与降级分支，LLM 异常直接抛出。

### 本次改造内容

1. 基础配置
- 默认配置切换为：
  - `LLM_BASE_URL=http://localhost:11434/v1`
  - `LLM_API_KEY=ollama`
  - `LLM_MODEL_ID=qwen3-coder-next:latest`
- CLI backend 仅保留 `openai`（OpenAI 兼容接口）。

2. 代码清理
- 删除 `StubBackend`。
- 删除各 Agent 内 `_xxx_stub` 分支与方法。
- 删除 orchestrator 所有回退逻辑（含候选失败降级继续跑）。
- 保留异常日志并向上抛出，run 直接失败。

3. 测试改造
- 通过 `FakeBackend` 注入替代网络依赖，保证单测可稳定运行。
- 保留日志工件断言与 RAG 回归断言。

## 2026-03-11（任务修复：超时重试放大 + LeetCode 拉题归一化）

### 任务背景

1. 用户命令 `leetcode-ma run --problem examples/problems/two_sum.json --backend openai` 出现超时链路放大：
   - `llm.request.fallback` 在超时场景被触发
   - 单次超时后又发起第二次请求，导致总耗时放大
2. 需要新增 `leetcode.cn` 拉题、归一化、本地缓存能力。

### 修复与新增内容

1. 超时放大修复（`src/leetcode_multi_agent/llm.py`）
- 调整 fallback 逻辑：仅在 `BadRequestError/UnprocessableEntityError`（通常为 `response_format` 不支持）时，才降级重试无 `response_format` 请求。
- `APITimeoutError`/网络错误不再触发二次请求，避免一次失败被放大为双倍等待。

2. LeetCode 拉题与归一化
- 新增模块：`src/leetcode_multi_agent/leetcode_sync.py`。
- 新增 CLI 子命令：`fetch-leetcode`。
- 支持：
  - `leetcode.cn` URL/slug 解析
  - GraphQL 拉题
  - 题面 HTML 清洗
  - `function_name/signature/constraints/tests` 归一化
  - 原始响应与归一化对象缓存落盘
- 缓存目录：
  - `data/leetcode/raw/<slug>.raw.json`
  - `data/leetcode/normalized/<slug>.json`

3. 文档与接口
- 新增接口文档：`docs/leetcode_multi_agent/interfaces/leetcode_sync_contract.md`
- `README` / `USAGE` 补充 `fetch-leetcode` 命令与缓存说明

### 验证结果

1. 单元测试
- `python -m pytest -q` -> `7 passed`

2. 用户命令复现与修复回归
- 原命令已复现：
  - 修复前：超时场景出现 `llm.request.fallback` + `llm.error`
  - 修复后：不再出现超时触发的 `llm.request.fallback`（仅保留一次失败链路）

3. `atoi` 完整流程测试
- 拉题归一化：
  - `leetcode-ma fetch-leetcode --url https://leetcode.cn/problems/string-to-integer-atoi/description/ --refresh`
  - 输出：`tests=5`，落盘 `raw + normalized`
- 运行验证：
  - `python -m leetcode_multi_agent.cli run --problem data/leetcode/normalized/string-to-integer-atoi.json --backend openai --profiles baseline --max-test-rounds 0 --debug`
  - 结果：`pass=5/5`

## 2026-03-14（Web 前端接入）

### 阶段目标

- 提供一套可启动、可调用现有能力的轻量 Web 前端。
- 保持前端与核心业务低耦合，避免过多杂糅。
- 补齐前端测试与接口文档。

### 完成内容

1. 独立 WebUI 包
- 新增 `src/leetcode_ma_webui/`：
  - `app.py`：启动入口（命令 `leetcode-ma-web`）
  - `api.py`：Flask API 路由
  - `services.py`：对接 orchestrator 与 leetcode_sync
  - `static/`：页面与静态资源

2. 轻量前端页面
- 使用原生 `HTML/CSS/JS`，支持：
  - 单题运行（`run`）
  - 批量运行（`run-all`）
  - 拉题归一化（`fetch-leetcode`）
  - 记录查询（`list-runs` / `score-trend`）
- 输出区统一展示请求/响应与错误信息。

3. API 协议
- 新增 `docs/leetcode_ma_webui/webui_contract.md`。
- 统一响应包络：
  - 成功：`ok=true, data=...`
  - 失败：`ok=false, error={type,message}`

4. 测试与验证
- 新增 `tests/webui/test_api.py`，覆盖：
  - 页面和静态资源访问
  - health/run/run-all/list-runs/score-trend/fetch-leetcode 路由
  - 错误分支（400）
- 全量测试通过：`14 passed`
- 启动 smoke 通过：`leetcode-ma-web --host 127.0.0.1 --port 17891`，接口可访问。

## 2026-03-16（LeetCode 半自动提交 + 前端改版）

### 阶段目标

- 参考 `vscode-leetcode` 的提交流程，补齐 `leetcode.cn` 半自动提交能力。
- 提交前必须人工确认，不允许静默自动提交。
- 同步改造 Web 前端交互与视觉样式。

### 本次改造完成内容

1. 提交模块
- 新增 `src/leetcode_multi_agent/leetcode_submit.py`：
  - `prepare_submission_from_output`：从 `output_dir` 读取运行产物并生成提交代码
  - `build_leetcode_submission_code`：自动封装 `class Solution` 方法
  - `submit_leetcode_cn_solution`：调用提交接口
  - `check_leetcode_cn_submission`：查询评测状态
- 新增 `confirm_token` 校验，防止误提交。

2. Web API 扩展
- 新增接口：
  - `POST /api/prepare-submit`
  - `POST /api/submit-leetcode`
  - `GET /api/submission-status`
- 服务层新增 Cookie/CSRF 校验，缺失时直接报错，不做降级。

3. 前端改版
- 重新设计页面结构与样式：
  - 左侧工作流操作区（run/run-all/fetch/query）
  - 右侧半自动提交区（准备/确认/查状态）
  - 底部统一控制台输出
- 运行成功后自动回填 `output_dir` 到提交表单。

4. 配置与协议
- 新增环境变量：
  - `LMA_LEETCODE_COOKIE`
  - `LMA_LEETCODE_CSRF_TOKEN`
  - `LMA_LEETCODE_SUBMIT_TIMEOUT_SECONDS`
- 新增接口文档：
  - `docs/leetcode_multi_agent/interfaces/leetcode_submit_contract.md`
- 更新 `webui_contract.md`，纳入提交接口协议。

### 本轮说明

- 按需求，本轮未执行联调测试（当前 Ollama 服务暂停，待恢复后统一回归）。

## 2026-03-16（执行沙盒三阶段改造：nsjail）

### 阶段 1：沙盒基座

完成内容：

- 新增 `sandbox_runner.py`，支持 `auto/process/nsjail` 后端。
- 新增沙盒策略配置项（内存/CPU/进程/文件数/禁网/UID/GID）。
- 新增沙盒基础测试 `tests/execution/test_sandbox_runner.py`。

验证：

- `pytest tests/execution/test_sandbox_runner.py` -> `6 passed`

### 阶段 2：执行链路接入

完成内容：

- `code_runner` 改为通过沙盒执行 `harness.py`，并用 `payload.json` 传参（避免大 stdin）。
- `test_script_runner` 改为通过沙盒执行测试生成脚本。
- `orchestrator` 与 `TestAgent` 传递 `settings` 到沙盒执行层。
- 新增测试 `tests/execution/test_test_script_runner.py`。

验证（仅沙盒相关）：

- `pytest tests/execution/test_sandbox_runner.py tests/execution/test_code_runner.py tests/execution/test_test_script_runner.py`
- 结果：`11 passed`

### 阶段 3：文档与协议

完成内容：

- 新增协议文档：`docs/execution/sandbox_contract.md`
- 更新：
  - `README.md`
  - `docs/leetcode_multi_agent/USAGE.md`
  - `docs/leetcode_multi_agent/ARCHITECTURE.md`
  - `docs/leetcode_multi_agent/interfaces/README.md`
  - `docs/leetcode_multi_agent/interfaces/versioning.md`
  - `docs/execution/runner_contract.md`

验证策略：

- 按当前约束（大模型 API 不可用），本轮只执行沙盒相关测试，不执行 Agent 端到端联调。

## 2026-03-16（Conda 环境统一 + nsjail 安装落地）

### 需求背景

- 统一使用 `/home/amax01/miniconda3/envs/leetcode-ma/bin/python`。
- 删除旧虚拟环境。
- 在当前机器安装 `nsjail` 并完成沙盒测试。

### 完成内容

1. 环境治理
- 删除仓库内历史虚拟环境目录：`.venv`、`.venv_stage2`。
- 统一文档与命令示例到 `leetcode-ma` conda 环境。

2. nsjail 安装
- 在 conda 环境安装构建依赖并编译 `nsjail`。
- 安装结果：`/home/amax01/miniconda3/envs/leetcode-ma/bin/nsjail`。

3. 代码改造
- `sandbox_runner` 新增 `sandbox_rootless_compat` 配置（默认开启）。
- 增加 `nsjail` 可执行文件解析逻辑：
  - 用户指定路径
  - `PATH`
  - Python 同目录（兼容 conda `bin/nsjail`）
- rootless 兼容模式下禁用高权限 namespace 参数，避免当前宿主机权限不足导致执行失败。
- 新增 `tests/execution/test_nsjail_runtime.py`，覆盖真实 `nsjail` 运行链路。

### 测试验证

执行命令：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/execution/test_sandbox_runner.py \
  tests/execution/test_code_runner.py \
  tests/execution/test_test_script_runner.py \
  tests/execution/test_nsjail_runtime.py
```

结果：

- `15 passed`
- 1 条 pytest collection warning（`TestCase` dataclass 收集告警，不影响功能）

## 2026-03-16（执行层解耦 + 目录重组）

### 目标

- 落地三项解耦改造：
  - `ExecutionService` 接口注入
  - 执行配置拆分（`AgentRuntimeSettings + SandboxPolicy`）
  - 统一执行错误类型
- 执行代码迁移到独立包 `src/execution/`。
- 测试目录按层级重组。

### 完成内容

1. 执行包独立
- 新增独立目录：`src/execution/`
  - `service.py`：`ExecutionService` + `SandboxExecutionService`
  - `policy.py`：`AgentRuntimeSettings`、`SandboxPolicy`
  - `errors.py`：`ExecutionError` 类型定义
  - `sandbox_runner.py`、`code_runner.py`、`test_script_runner.py`
- 删除旧包：`src/leetcode_multi_agent/tools/`（执行相关实现迁移完毕）。

2. 编排层改造
- `MultiAgentOrchestrator` 新增 `execution_service` 依赖注入。
- Orchestrator 不再直接调用底层执行函数，统一改为 `self.execution_service.run_*`。
- `TestAgent` 不再接收 `sandbox_settings`，改为调用注入的执行服务。

3. 错误语义统一
- `RunResult` 新增字段：`runtime_error_type`。
- 测试脚本执行新增结构化结果：`TestScriptExecutionResult`，包含 `ExecutionError`。
- 错误类型统一：
  - `sandbox_config`
  - `timeout`
  - `runtime`

4. 测试目录重组
- 新增目录：
  - `tests/execution/`
  - `tests/pipeline/`
  - `tests/integration/`
- 对应迁移原测试文件，并修正导入路径。

### 验证

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/execution tests/pipeline tests/integration tests/webui
```

结果：

- `32 passed, 1 warning`

## 2026-03-16（文档按 `src` 项目重构）

### 目标

- 文档结构与当前代码结构对齐。
- 以 `src/execution`、`src/leetcode_multi_agent`、`src/leetcode_ma_webui` 为主轴组织说明。

### 完成内容

1. 架构文档重写
- `docs/leetcode_multi_agent/ARCHITECTURE.md` 由“功能层”改为“按 `src` 项目”说明。
- 增加依赖方向与测试目录映射，明确跨包边界。

2. 新增源码映射文档
- 新增 `docs/SRC_MAP.md`，提供 `src` 目录到协议文档的快速索引。

3. 入口文档调整
- `README.md` 增加 `src` 项目结构章节。
- `docs/leetcode_multi_agent/USAGE.md` 增加 `src` 目录定位章节。
- `docs/leetcode_multi_agent/interfaces/README.md` 按 `src` 项目分组接口文档。

## 2026-03-16（数据协议耦合治理：六项改造）

### 1. 协议层单一真源

- 新增 `src/leetcode_multi_agent/protocols/`：
  - `solver.py`
  - `reviewer.py`
  - `score.py`
  - `test_agent.py`
  - `note_writer.py`
  - `versioning.py`
- 各 Agent 移除内置 `_normalize_*`，统一调用协议层解析函数。

### 2. `schema_version` 显式化

- 更新所有 Agent 系统提示词，强制输出 `schema_version=v1`。
- 更新 pipeline 假后端返回，覆盖 `schema_version` 字段。
- 更新协议文档，补齐 Solver / NoteWriter 输出示例。

### 3. 编排层强类型上下文

- 新增 `ScoreAgentContext`。
- Orchestrator -> ScoreAgent 改为强类型对象传递，不再传裸 `dict`。

### 4. 严格写入 / 宽松读取

- 新增 `with_schema_version`，写入统一强制 `schema_version=v1`。
- `coerce_schema_version` 读取时：
  - 缺失版本按 `v1` 兼容；
  - 显式不支持版本报错。

### 5. 协议错误统一类型

- 新增错误类型：
  - `ProtocolValidationError`
  - `ProtocolVersionError`
  - `ProtocolSemanticError`
- 协议解析异常从泛化 `ValueError` 收敛为语义化错误。

### 6. 合约测试体系

- 新增目录：`tests/contracts/`
- 新增：`tests/contracts/test_protocol_contracts.py`
  - golden 样例
  - 反例校验
  - 版本兼容策略
  - Prompt 写入 `schema_version` 约束

### 验证

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/contracts tests/execution tests/pipeline tests/integration tests/webui
```

结果：

- `43 passed, 4 warnings`

## 2026-03-16（结构重构：LeetCode Core 抽离 + 模型统一）

### TODO1：LeetCode 业务逻辑抽离

改造目标：

- 将 LeetCode 拉题、归一化、提交逻辑从 `leetcode_multi_agent` 抽离到独立包。
- `leetcode_multi_agent` 仅保留调用与兼容层，便于后续独立演进。

完成内容：

1. 新增 `src/leetcode_core/`
- `sync.py`：`leetcode.cn` 拉题、归一化、缓存落盘。
- `submit.py`：提交代码构造、人工确认 token、提交与状态查询。
- `__init__.py`：统一导出核心接口。

2. 调用层改造
- `src/leetcode_multi_agent/leetcode_sync.py` 与 `leetcode_submit.py` 改为兼容转发层。
- CLI 与 WebUI 服务层改为直接依赖 `leetcode_core`。

3. 测试与文档
- `tests/integration/test_leetcode_sync.py` 切换为验证 `leetcode_core.sync`。
- 更新 `SRC_MAP / ARCHITECTURE / LeetCode 接口协议文档` 的模块路径说明。

### TODO2：dataclass 统一管理（`model/` 一类一文件）

改造目标：

- 将 `leetcode_multi_agent` 包内分散的 dataclass 统一归档到 `src/leetcode_multi_agent/model/`。
- 一类一文件，保持清晰可扩展的数据协议边界。

完成内容：

1. 新增模型目录与拆分
- 新增 `src/leetcode_multi_agent/model/`，并拆分原 `models.py`（16 个类）为单文件模型。
- 新增统一导出 `model/__init__.py`。

2. 迁移散落 dataclass
- `Settings` -> `model/settings.py`
- `ProblemRunSummary` -> `model/problem_run_summary.py`
- `RunRecord` -> `model/run_record.py`
- 协议层 `NotePayload` / `TestAgentGenerationPayload` -> `model/`。

3. 兼容与清理
- 保留 `src/leetcode_multi_agent/models.py` 作为兼容导出层。
- `llm.OpenAICompatibleBackend`、`logging_utils.EventLogger` 改为普通类，移除非模型层 dataclass。
- 全部业务模块导入统一切换为 `leetcode_multi_agent.model`。

### 验证

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/contracts tests/execution tests/pipeline tests/integration tests/webui
```

结果：

- `43 passed, 4 warnings`

## 2026-03-16（架构重构：去兼容层 + 日志独立项目 + 目录补齐 + 提示词配置化）

### TODO1：删除 LeetCode 兼容层

改造目标：

- 删除 `src/leetcode_multi_agent/leetcode_sync.py` 与 `src/leetcode_multi_agent/leetcode_submit.py`。
- 业务层直接引用 `src/leetcode_core/`。

完成内容：

1. 删除兼容层文件（不再保留转发代码）。
2. 保持 CLI / WebUI 对 `leetcode_core` 的直接调用。
3. 文档中移除“兼容调用层”描述。

### TODO2：日志工具独立为 `src` 项目并加入轻量数据库

改造目标：

- 将日志基础设施从 `leetcode_multi_agent` 中解耦。
- 形成可复用日志项目，支持 SQLite 事件存储。

完成内容：

1. 新增独立日志项目：`src/activity_log/`
- `logger.py`：`EventLogger`、`JsonlWriter`、`SQLiteEventStore`
- 支持 console/file、JSONL、SQLite 三种落盘通道。

2. 配置扩展
- 新增：`LMA_LOG_SQLITE_ENABLED`
- 新增：`LMA_LOG_DB_PATH`

3. 跨项目接入
- `leetcode_multi_agent`：Orchestrator/LLM 使用 `activity_log`。
- `execution`：`SandboxExecutionService` 增加执行活动日志（start/end）。
- `leetcode_core`：拉题与提交关键动作支持 `event_logger`，CLI/WebUI 已接入。

### TODO3：补齐 docs/tests 对应目录并迁移

改造目标：

- 对 `src` 中缺少对应文档和测试目录的项目补齐结构。

完成内容：

1. 新增文档目录
- `docs/leetcode_core/`
- `docs/activity_log/`

2. 新增测试目录
- `tests/leetcode_core/`
- `tests/activity_log/`

3. 测试迁移与新增
- `tests/integration/test_leetcode_sync.py` -> `tests/leetcode_core/test_sync.py`
- 新增 `tests/leetcode_core/test_submit.py`
- 新增 `tests/activity_log/test_logger.py`

### TODO4：提示词改为 `prompts/*.md + config.json`

改造目标：

- 移除单文件硬编码提示词，改为可配置模板。

完成内容：

1. 删除：`src/leetcode_multi_agent/prompts.py`
2. 新增目录：`src/leetcode_multi_agent/prompts/`
- `config.json`：profile 配置
- `templates/*.md`：各 Agent 系统提示词
- `loader.py`：读取与校验
- `__init__.py`：构建 user prompt + 对外导出

3. Agent 调用改造
- Solver/Reviewer/Test/Score/Note 在调用时动态 `load_prompt(...)`。

4. 配置扩展
- 新增：`LMA_PROMPT_PROFILE`
- 新增：`LMA_PROMPT_CONFIG_PATH`

### 验证

回归命令（目录映射后）：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/contracts tests/activity_log tests/execution tests/leetcode_core tests/pipeline tests/webui
```

结果：

- `50 passed, 5 warnings`

## 2026-03-16（模型兼容层清理：移除 `models.py`）

改造目标：

- 删除 `src/leetcode_multi_agent/models.py` 兼容导出层。
- 统一要求业务与测试直接从 `leetcode_multi_agent.model` 导入数据模型。

完成内容：

1. 删除兼容模块
- 删除 `src/leetcode_multi_agent/models.py`，不再保留旧导入入口。

2. 清理兼容性测试
- 删除 `tests/contracts/test_models_compat.py`（该测试仅验证旧兼容入口）。

3. 现状约束
- 当前项目内模型导入路径统一为 `leetcode_multi_agent.model`。

### 验证

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/contracts tests/pipeline tests/webui
```

结果：

- `26 passed, 3 warnings`

## 2026-03-17（Reviewer Reassess 压缩 + AOP 拦截 + dataclass 归档）

### TODO1：Reassess 不再传 `ext_run.results` 全量

改造目标：

- `Reviewer.reassess` 输入不再携带扩展测试全量 `results`。
- 改为传递扩展测试统计 + top-k 失败样例摘要。
- 失败样例摘要必须包含 `error_type` 与 `message`。

完成内容：

1. 新增失败样例摘要模型
- `src/leetcode_multi_agent/model/reassess_failed_case_summary.py`
- `src/leetcode_multi_agent/model/reassess_run_summary.py`

2. `reassess` payload 压缩
- `ext_run` 从全量结构压缩为：
  - `total/passed_count/failed_count/pass_ratio/elapsed_ms`
  - `runtime_error_type/runtime_error`
  - `failed_samples_total/failed_samples_included`
  - `failed_samples[top_k]`（含 `error_type/message/input_summary/expected_summary/actual_summary`）

### TODO2：建立轻量 AOP 拦截层（不改主编排逻辑）

改造目标：

- 通过装饰器实现 payload 拦截，不改 `orchestrator` 流程结构。

完成内容：

1. 新增 AOP 模块
- `src/leetcode_multi_agent/aop/decorators.py`
- `src/leetcode_multi_agent/aop/reassess_context.py`
- `src/leetcode_multi_agent/aop/__init__.py`

2. 接入方式
- `build_reviewer_reassess_prompt(...)` 调用 `_build_reviewer_reassess_payload(...)`
- 由装饰器 `@with_payload_interceptors(compact_reviewer_reassess_payload)` 自动拦截压缩
- 主业务调用链不变（`orchestrator -> reviewer -> prompts`）

### TODO3：`src` 下 dataclass 统一 model 包管理

改造目标：

- 除 `leetcode_multi_agent/model` 外，`execution`、`leetcode_core` 的 dataclass 也统一归档到各自 `model/`。

完成内容：

1. `execution` 归档
- 新增 `src/execution/model/`：
  - `agent_runtime_settings.py`
  - `sandbox_policy.py`
  - `execution_error.py`
  - `sandbox_exec_result.py`
  - `test_script_execution_result.py`
- `policy.py/errors.py/sandbox_runner.py/test_script_runner.py` 改为引用 model。

2. `leetcode_core` 归档
- 新增 `src/leetcode_core/model/`：
  - `leetcode_cache_result.py`
  - `prepared_submission.py`
- `sync.py/submit.py` 改为引用 model。

3. 防回归测试
- 新增 `tests/contracts/test_dataclass_layout.py`，约束 `@dataclass` 仅允许出现在：
  - `src/leetcode_multi_agent/model/`
  - `src/execution/model/`
  - `src/leetcode_core/model/`

### TODO4：大样例保留执行，不直接进入评审上下文

改造目标：

- 大样例继续用于执行评测。
- 评审上下文只注入摘要，避免 token/上下文爆炸。

完成内容：

1. 执行路径保持不变（扩展样例仍完整执行）。
2. `reassess` 阶段注入摘要：
- 对大输入仅传 `bytes + preview(truncated)`，不传全量数组。
- 失败样例含 `error_type/message`，保留问题定位能力。

### 补充稳健性修复

1. `parse_review_response` 对空/非法 `risk_level` 增加回退推断（依据 `risk_score`）。
- 避免 LLM 在个别字段缺失时直接中断整轮运行。

2. `ScoreAgent` 上下文压缩（防止评分阶段超时）。
- `orchestrator._build_score_payload` 不再注入 `test_rounds` 全量明细。
- 改为每轮摘要：
  - `generated_tests_count`
  - `run_result` 统计 + 失败样例 top-k 摘要
  - `review_after` 结构化结论
- 新增测试：`tests/pipeline/test_score_payload_compaction.py`

### 配置扩展

`.env` 新增可调参数：

- `LMA_REASSESS_FAILED_TOP_K`（默认 5）
- `LMA_REASSESS_VALUE_PREVIEW_CHARS`（默认 220）

### 验证

1. 回归测试：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q \
  tests/contracts tests/execution tests/leetcode_core tests/pipeline tests/webui tests/activity_log
```

结果：

- `54 passed, 8 warnings`

2. 题目复现测试（`largest-submatrix-with-rearrangements`）：
- 旧版问题：`reassess` prompt 体积可达 `11348315` 字符并触发超时。
- 新版验证 1（run_id=`20260317_125749_794233_largest-submatrix-with-rearrangements`）：
  - `reassess` prompt 体积降至 `8710` 字符。
  - 关闭 ScoreAgent 后，整条链路可跑通。
- 新版验证 2（run_id=`20260317_130659_403132_largest-submatrix-with-rearrangements`）：
  - `reassess` prompt 体积：`8696`
  - `score` prompt 体积：`6853`（旧版曾达到 `114025399`）
  - 默认开启 ScoreAgent 也可完整运行结束。

## 2026-03-17（v2 启动：Tool Executor 独立项目）

### 阶段目标

- 以 `v1.0.0` 作为第一阶段完成里程碑。
- 新增独立 `src/tool_executor/` 项目，面向 Agent 提供统一工具调用层。
- 采用配置驱动注册，并接入现有工具能力。

### 完成内容

1. 版本里程碑
- 新增 Git Tag：`v1.0.0`

2. Tool Executor 核心能力（v2）
- 新增 `model/registry/router/executor/loader`：
  - 配置注册（`tools.v2.json`）
  - 调用路由（支持 `name` / `builtin:name` / `builtin.name`）
  - 执行编排（审批、沙箱选择、重试、降级）
- 新增 `ToolExecutionService` 作为对外调用入口。

3. 现有工具接入
- 新增 `src/tool_executor/adapters.py`，接入：
  - 题目加载与执行：`load_problem`、`run_solution_tests`、`run_test_generator`
  - 数据检索：`retrieve_memories`、`list_runs`、`score_trend`
  - LeetCode 能力：`fetch_leetcode_problem`、`prepare_submission`、`submit_solution`、`check_submission_status`
- `submit_solution` 在配置层设置 `approval_required=true`。

4. 文档与协议
- 新增 `docs/tool_executor/README.md`
- 新增 `docs/tool_executor/tool_executor_contract.md`
- 版本策略更新为：`v1` 冻结、后续新增协议按 `v2`。

### 测试

- `tests/tool_executor/`：`20 passed`
- 按中粒度提交：核心框架、工具接入、文档三阶段分别提交

## 2026-03-17（v2 持续：全链路统一走 Tool Executor）

### 目标

- 将现有工具调用链路统一收敛到 `ToolExecutionService`。
- 覆盖编排层、CLI、WebUI 三个入口，避免直连分散实现。

### 完成内容

1. `ToolExecutionService` 增强
- 新增类型化封装方法：
  - `load_problem`
  - `run_solution`
  - `run_test_generator`
  - `retrieve_memories`
  - `list_runs`
  - `score_trend`
  - `fetch_leetcode_problem`
  - `prepare_submission`
  - `submit_solution`
  - `check_submission_status`
- 新增 `invoke_or_raise` 与错误类型映射，统一异常抛出语义。
- 增加 `set_event_logger`，支持执行日志透传到工具适配层。

2. 编排层切换
- `orchestrator` 统一接入 `ToolExecutionService`：
  - 题目加载改为 `tool_service.load_problem`
  - 执行链路默认改为 `tool_service.run_solution` / `run_test_generator`
  - 记忆检索改为 `tool_service.retrieve_memories`
  - 趋势快照改为 `tool_service.score_trend`

3. WebUI 切换
- `services.py` 中如下能力改为 `ToolExecutionService`：
  - `list_runs`
  - `score_trend`
  - `fetch_leetcode`
  - `prepare_submit`
  - `submit_leetcode`
  - `submission_status`
- `submit_solution` 通过 `ToolRuntimeContext(approved_tools={"submit_solution"})` 显式审批放行。

4. CLI 切换
- `list-runs`、`score-trend`、`fetch-leetcode` 改为 `ToolExecutionService` 调用。

5. 适配器补强
- `tool_executor.adapters` 在执行类工具调用时支持事件日志注入。

### 测试

- `tests/tool_executor + tests/pipeline + tests/webui`：`40 passed`
- 新增测试：
  - `tests/webui/test_services_tool_executor.py`
  - `tests/pipeline/test_cli_tool_executor.py`

## 2026-03-17（v2 增强：TestAgent 失败容错）

### 问题

- 扩展测试脚本生成失败（如超大样例 + 暴力生成策略）会直接抛错，导致整题流程中断。

### 改造

1. 编排器容错
- 在 `orchestrator._run_test_loop` 对 `test_agent.generate_tests` 增加异常兜底。
- 失败时不再抛出终止，而是：
  - 记录 warning（写入候选 `warnings`）
  - 构造降级轮次结果：
    - `bundle.test_plan.enabled=false`
    - `bundle.test_plan.reason=test_generation_failed`
    - `run_result.runtime_error_type=test_generation_failed`
  - 结束扩展测试闭环，但继续后续评分、产物落盘、复盘。

2. 候选结果可观测性
- `candidate.end` 事件中的 `warnings` 改为真实 warning 数量。
- `run_summary.json` 与候选 `test_rounds.json` 可见降级信息。

3. 回归测试
- 新增 `tests/pipeline/test_orchestrator_test_generation_fault_tolerance.py`。
- 覆盖“测试生成失败但流程继续完成”的路径。

## 2026-03-18（v2 增强：Duel 工具接入 execution + tool_executor）

### 目标

- 新增默认对拍能力，且实现必须落在 `src/execution/`。
- 通过 `tool_executor` 配置化注册，使 Agent 可统一调用。

### 完成内容

1. `execution` 新增 Duel 模块
- `src/execution/duel_case_generator.py`
  - 提供 `generate_duel_cases`，基于基础输入做轻量变异扩展。
- `src/execution/duel_runner.py`
  - 提供 `run_duel`，沙盒执行 candidate/oracle 对比。
  - 返回 `total/passed/failed/pass_ratio/elapsed_ms + mismatch_total + mismatches[top_k]`。
- `src/execution/model/` 新增：
  - `duel_case_generation_result.py`
  - `duel_mismatch.py`
  - `duel_run_result.py`
- `SandboxExecutionService` 增加：
  - `generate_duel_cases(...)`
  - `run_duel(...)`

2. `tool_executor` 接入
- `src/tool_executor/adapters.py` 新增：
  - `generate_duel_cases`
  - `run_duel`
- `src/tool_executor/config/tools.v2.json` 注册：
  - `generate_duel_cases`
  - `run_duel`
- `ToolExecutionService` 新增同名 wrapper。

3. 文档更新
- 新增 `docs/execution/duel_tools_contract.md`
- 更新：
  - `docs/execution/README.md`
  - `docs/execution/runner_contract.md`
  - `docs/execution/execution_service_contract.md`
  - `docs/tool_executor/README.md`
  - `docs/tool_executor/tool_executor_contract.md`
  - `docs/SRC_MAP.md`

### 测试

- 运行：
  - `tests/execution/test_duel_case_generator.py`
  - `tests/execution/test_duel_runner.py`
  - `tests/tool_executor/test_builtin_adapters.py`
  - `tests/tool_executor/test_service.py`
  - `tests/tool_executor/test_loader.py`
- 结果：`22 passed`

## 2026-03-18（v2 改造：mini_codex4lc 切换为 6 状态机 + 默认对拍）

### 目标

- 将 `mini_codex4lc` 从 `Planner + ReAct` 改为硬编码状态机。
- 状态内继续使用 ReAct，但状态迁移由运行时控制。
- 默认启用对拍（`generate_duel_cases` + `run_duel`）。
- 删除旧 `planner` 相关无用代码与模板。

### 状态机设计

固定六态：

1. `analyze`
2. `implement`
3. `base_test`
4. `duel_generate`
5. `duel_validate`
6. `finalize`

核心原则：

- 模型只负责“状态内动作”。
- 迁移逻辑硬编码，避免模型失控跳转。
- 在关键状态增加自动补齐与强制迁移（轮次上限）以提升健壮性。

### 代码改造

1. 新增/重构核心模块
- 新增 `src/mini_codex4lc/state_machine.py`
- 重写 `src/mini_codex4lc/runner.py`
- 重写 `src/mini_codex4lc/react_agent.py`
- 重写 `src/mini_codex4lc/protocol.py`
- 更新 `src/mini_codex4lc/prompts/__init__.py`
- 新增提示词 `src/mini_codex4lc/prompts/templates/state_react_system.md`

2. 参数与策略扩展
- `SingleAgentPolicy` 新增：
  - `enable_duel`
  - `state_max_turns`
  - `max_base_repair_rounds`
  - `max_duel_repair_rounds`
  - `duel_top_k`
  - `duel_max_cases`
- `MiniCodexSettings` / `config.py` 新增对应 `MC4LC_*` 与 `LMA_MINI_CODEX4LC_*` 兼容读取。

3. 删除无用文件（planner 体系）
- 删除 `src/mini_codex4lc/planner_agent.py`
- 删除 `src/mini_codex4lc/model/plan_result.py`
- 删除 `src/mini_codex4lc/model/plan_step.py`
- 删除 `src/mini_codex4lc/prompts/templates/planner_system.md`
- 删除 `src/mini_codex4lc/prompts/templates/react_system.md`

4. 产物结构调整
- 新增 `state_machine.json`
- 移除 `plan.json`

### 测试与验证

1. 回归测试
- `tests/mini_codex4lc`
- `tests/tool_executor`
- `tests/execution/test_duel_case_generator.py`
- `tests/execution/test_duel_runner.py`
- 结果：`48 passed`

2. 指定题目实跑（真实 Ollama，无 stub）
- 命令：
  - `python -m mini_codex4lc.cli run --problem data/leetcode_multi_agent/leetcode/normalized/largest-submatrix-with-rearrangements.json --backend openai`
- 结果 A（可完成）：运行结束并落盘，`pass=0/4`（模型候选代码错误）
- 结果 B（再次重跑）：出现 `APITimeoutError`（Ollama 响应超时）

## 2026-03-19（v2：baseline/agent 实验层 + 自动提交管线）

### 本次目标

- 给 `mini_codex4lc` 增加单题 `run-online` 自动提交命令。
- 搭建独立 `leetcode_benchmark` 项目，用于 baseline / agent 统一实验。
- 统一记录本地评测、在线提交、LLM 开销与 agent 过程指标。

### 本次完成

1. 新增实验项目 `src/leetcode_benchmark/`
- 统一管理：
  - baseline one-shot 运行
  - 自动提交流水线
  - 提交节流与轮询
  - 逐题实验记录
  - 对比报告输出

2. 新增 `leetcode-ma-mini run-online`
- 先运行 `mini_codex4lc`
- 再自动提交 LeetCode
- 再轮询最终状态
- 结果写入对应输出目录下的 `online_submission.json`

3. 新增独立实验 CLI：`leetcode-ma-bench`
- `probe-submit`
- `run-baseline`
- `run-agent`
- `run-suite`

4. 指标体系落地
- 共用指标：
  - 本地通过率
  - 在线 AC
  - 提交状态
  - LLM 调用次数
  - LLM 耗时
  - token 统计（若后端提供）
- agent 专属：
  - steps
  - tool_calls
  - tool_errors
  - repair 轮数
  - duel 规模
  - 模板探索次数

5. 提交节流规则
- 默认两次真实提交之间：
  - 固定 `30s`
  - 随机抖动 `0~30s`

### 测试

- `tests/mini_codex4lc`
- `tests/activity_log/test_logger.py`
- `tests/leetcode_benchmark`
- 结果：`32 passed`

## 2026-03-19（v2：LeetCode 提交函数名映射修复）

### 背景

- `baseline probe-submit` 本地样例可通过，但线上提交返回 `Runtime Error`。
- 复盘后确认：本地题目文件里的 `function_name` 可能是蛇形命名，而 LeetCode 实际判题入口使用官网方法名（如 `twoSum`）。

### 本次完成

1. 修复 `leetcode_core.submit`
- 提交前先抓取 LeetCode 官方题目元数据。
- 优先使用官方方法名作为提交入口。
- 兼容本地函数名别名，自动补 `Solution` 包装。

2. 增强兼容场景
- 顶层函数名与官方方法名不一致时，自动桥接。
- `class Solution` 中旧方法名与官方方法名不一致时，自动补别名方法。

3. 补充回归测试
- 顶层函数别名封装。
- `Solution` 方法别名封装。
- `prepare_submission_from_output` 优先使用官方方法名。

### 测试

- `tests/leetcode_core/test_submit.py`
- `tests/leetcode_benchmark/test_submission.py`
- 结果：`9 passed`

## 2026-03-20（v2：benchmark baseline 提示词增强）

### 背景

- 原始 baseline 提示词过于简短，更像“直接把题目丢给模型”。
- 为了和 agent 做更公平的对比，baseline 也需要明确任务边界、输出规范和复杂度要求，但仍保持 one-shot 单轮生成。

### 本次完成

1. 重写 baseline system prompt
- 明确这是 `one-shot baseline` 实验。
- 强化“只输出代码、禁止解释、禁止占位实现、禁止外部依赖、必须保留顶层函数”等规范。
- 补充“根据约束选择复杂度，避免明显暴力解”的要求。

2. 重写 baseline user prompt
- 增加任务说明，明确目标是“生成可直接提交的 Python 代码文件”。
- 补充难度、标签、更多题面样例、隐藏测试提醒。
- 明确导入要求和边界条件要求。

3. 增加 prompt 合同测试
- 校验 system prompt 是否包含任务说明与输出规范。
- 校验 user prompt 是否包含难度、标签、样例与输出要求。

### 测试

- `tests/leetcode_benchmark/test_baseline_runner.py`
- `tests/leetcode_benchmark/test_submission.py`
- `tests/leetcode_benchmark/test_report.py`
- 结果：`6 passed`

## 2026-03-20（v2：benchmark 回退链路签名修复）

### 背景

- 当 baseline 没有生成有效代码时，会回退到 placeholder 实现。
- 旧实现中，placeholder 使用 `*args, **kwargs`，而提交包装器没有完整保留变长参数，可能在线上额外触发 `TypeError`，掩盖真实失败原因。

### 本次完成

1. 修复 `leetcode_core.submit` 的包装器参数保留逻辑
- 顶层函数封装为 `Solution` 方法时，保留位置参数、`*args`、关键字专用参数、`**kwargs`。
- `Solution` 方法别名桥接时，同样保留完整调用参数。

2. 修复 baseline placeholder 签名
- 若题目已有标准 `signature`，placeholder 优先复用该签名。
- 这样本地评测和线上提交会暴露真实的占位错误，而不是包装器签名错误。

3. 补充回归测试
- 提交包装器保留变长参数。
- baseline placeholder 保留题目签名。

### 测试

- `tests/leetcode_core/test_submit.py`
- `tests/leetcode_benchmark/test_baseline_runner.py`
- `tests/leetcode_benchmark/test_submission.py`
- `tests/leetcode_benchmark/test_report.py`
- 结果：`15 passed`

## 2026-03-20（v2：baseline 直出代码输出额度修复）

### 背景

- `baseline_direct` 虽然本质上也是代码生成，但之前没有走代码态输出额度。
- 在本地 `qwen3:1.7b + Ollama` 下，模型多次出现“只返回半截代码，随后触发 placeholder 回退”的现象。

### 本次完成

1. 调整 LLM 输出额度路由
- 将 `baseline_direct` 也纳入代码生成状态。
- 对本地 `qwen3` 模型，baseline 直出代码时使用更高的 `max_tokens` 上限，而不是普通文本上限。

2. 补充回归测试
- 新增 `baseline_direct` 状态下的输出额度测试。

### 测试

- `tests/leetcode_multi_agent/test_llm.py`
- `tests/leetcode_benchmark`
- `tests/leetcode_core/test_submit.py`
- 结果：`19 passed`

## 2026-03-20（v2：仓库文件整理与忽略规则补充）

### 背景

- benchmark 运行后会在 `data/leetcode_benchmark/` 下产生报告、日志和数据库文件。
- 这些文件属于本地运行产物，不应持续出现在工作区未跟踪列表中。
- 同时，本地环境文件也需要与 `.example` 模板区分开，避免误提交。

### 本次完成

1. 补充 `.gitignore`
- 忽略 `data/leetcode_benchmark/`
- 忽略 `.env.*` 本地环境文件，同时保留 `.env.example` 与 `*.example`
- 忽略 SQLite 伴生文件：`*.db-shm`、`*.db-wal`、`*.db-journal`

2. 当前效果
- 清理后，运行产物不再以未跟踪文件形式持续污染工作区。
- 后续开发默认遵守：
  - 题目样本、文档、源码是否入库要显式判断
  - 日志、报告、数据库、临时环境文件默认不入库

## 2026-03-21（v2：benchmark baseline 超时与代码输出额度增强）

### 背景

- `qwen3-coder-next:latest` 在简单题上可以正常返回，但在较重题目上 direct baseline 容易出现：
  - 请求超时后无正文返回
  - 代码输出额度不足导致正文被截断
- 这会让 baseline 的失败混入基础设施因素，而不是纯粹的模型能力因素。

### 本次完成

1. 为 `leetcode_benchmark` 增加 baseline 专用强化配置
- `LC_BENCH_BASELINE_API_TIMEOUT_SECONDS`
- `LC_BENCH_BASELINE_MAX_OUTPUT_TOKENS`
- `LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS`

2. baseline backend 独立覆盖
- direct baseline 使用独立的更长 API 超时。
- direct baseline 使用更高的普通输出额度与代码输出额度。
- 这些覆盖只作用于 benchmark baseline，不改变 agent 默认参数。

3. 文档补充
- 更新 `docs/leetcode_benchmark/README.md`
- 更新 `docs/leetcode_benchmark/CLI.md`

### 测试

- `tests/leetcode_benchmark`
- `tests/leetcode_multi_agent/test_llm.py`
- `tests/leetcode_core/test_submit.py`
- 结果：`21 passed`

### 运行验证

1. 重题单题 baseline
- `maximum-points-activated-with-one-addition`
- 结果从“API Timeout + placeholder”改善为“正常返回代码并真实提交，最终 Wrong Answer”

2. 重题单题 agent
- 同题可完整跑完状态机、执行与提交
- 最终得到真实判题结果 `Time Limit Exceeded`

3. 小规模 benchmark
- 2 题 smoke suite 可完整结束并生成对比报告

## 2026-03-21（v2：baseline 截断题目重跑验证）

### 背景

- 在全量 benchmark 中，direct baseline 对部分题目出现“输出被截断”的现象。
- 为保证对比实验严谨性，需要：
  - 清理这些题目的旧 baseline 输出目录
  - 以更高的 token 上限与更长的 API timeout 重跑 baseline

### 本次执行

1. 清理旧 baseline 输出
- 将以下 7 题的旧目录从 `outputs/leetcode_benchmark/baseline/<slug>/` 移出，归档到：
  - `/tmp/leetcode_ma_archive_truncated_baseline_20260321_181342/`
- 题目列表：
  - `count-fancy-numbers-in-a-range`
  - `count-subarrays-with-k-distinct-integers`
  - `final-element-after-subarray-deletions`
  - `longest-arithmetic-sequence-after-changing-at-most-one-element`
  - `maximum-points-activated-with-one-addition`
  - `minimum-bitwise-or-from-grid`
  - `minimum-operations-to-sort-a-string`

2. baseline 强化配置拉满 + 一次性脚本重跑
- 使用脚本：
  - `scripts/rerun_truncated_baseline.py`
- 本次重跑强制覆盖 baseline 配置：
  - `LC_BENCH_BASELINE_API_TIMEOUT_SECONDS=1800`
  - `LC_BENCH_BASELINE_MAX_OUTPUT_TOKENS=8192`
  - `LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS=32768`
- 实验 ID：
  - `baseline_rerun_truncated_20260321_224124`

### 结果

- 7/7 题均成功获得 baseline 代码输出（`used_placeholder=false`），`solution.py` 可通过 AST 解析，未再出现“半截代码导致语法不完整”的截断问题。
- 在线提交结果（Accepted 计数仅用于 sanity check，不作为模型能力结论）：
  - `Accepted`: 3
  - `Wrong Answer`: 3
  - `Time Limit Exceeded`: 1
- 报告目录：
  - `data/leetcode_benchmark/reports/baseline_rerun_truncated_20260321_224124/`
  - 额外索引：`baseline_rerun_note.json`

## 2026-03-23（v2：workspace 工具流收敛 + 单题真实提交验证）

### 本次目标

- 将 `mini_codex4lc` 的 ReAct 运行链路完全切换到 `workspace_*` 工具族。
- 引入 run 级 workspace 审计约束（`observations/` 与 `patches/`）。
- 跑通真实题目 `count-commas-in-range`，完成本地+线上提交验证。

### 代码与协议改造

1. `mini_codex4lc` runner 对齐 workspace 工具
- 允许工具切换到：`workspace_write_* / workspace_read_* / workspace_apply_unified_diff / workspace_run_solution_tests / workspace_generate_duel_dataset / workspace_run_duel`。
- 增加 legacy 工具名映射（`run_solution_tests/generate_duel_dataset/run_duel` -> `workspace_*`），兼容历史模型输出。
- `final_answer` 支持不带 `final_code`：若 `workspace/solution.py` 已存在，则直接 final-check。
- 修复 `final_answer_rejected` 分支变量引用错误（`final_check` 未定义）。

2. 工具目录去重修复
- 修复了 `available_tools` 在 legacy 映射后出现重复项的问题。
- 规则：按 canonical tool name 去重，优先保留非 legacy 映射的 workspace 条目。

3. Prompt 与测试
- 重写 `react_loop_system.md`，明确 workspace-first 流程与 unified diff 约束。
- 更新 `tests/mini_codex4lc/test_runner.py`、`tests/mini_codex4lc/test_protocol.py`。
- 新增去重回归测试：保证 `workspace_run_solution_tests / workspace_generate_duel_dataset / workspace_run_duel` 在 prompt 中仅出现一次。

### 文档更新

- `docs/execution/workspace_tools_contract.md`（新增）
- `docs/execution/README.md`
- `docs/mini_codex4lc/runtime_contract.md`
- `docs/mini_codex4lc/prompt_contract.md`

### 测试结果

- `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/mini_codex4lc`
  - `21 passed`
- `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/tool_executor tests/execution/workspace_tools`
  - `38 passed`

### 真实运行与提交（Ollama）

1. 运行命令

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m mini_codex4lc.cli run-online \
  --problem data/test/count-commas-in-range.json \
  --env-file .env.mini_codex4lc \
  --backend openai \
  --model qwen3-coder-next:latest \
  --debug
```

2. 结果
- run_id: `20260323_011847_061007_count-commas-in-range`
- 本地样例：`2/2`
- 在线提交：`Accepted`
- submission_id: `710744445`
- 输出目录：
  - `outputs/mini_codex4lc/count-commas-in-range/20260323_011847_061007_count-commas-in-range`

3. 产物
- 该目录已新增复盘：`RETROSPECTIVE.md`

## 2026-03-23（v2：修复 LeetCode 约束上标解析 + 2-11 场重爬）

### 问题

- 题面约束存在 HTML 上标（如 `10<sup>9</sup>`）时，旧逻辑在去标签后会变成 `109`。
- 该问题会污染 `constraints` 与 `description`，影响后续解题和评测。

### 修复

1. `src/leetcode_core/sync.py`
- 在 `_html_to_text` 里新增上标归一化：
  - `10<sup>9</sup>` -> `10^9`
  - 异常 HTML（如 `10<sup>5<sup>`）兜底转为 `10^5`
  - Unicode 上标（如 `10⁶`）转为 `10^6`

2. `tests/leetcode_core/test_sync.py`
- 新增回归测试 `test_normalize_question_constraints_supports_superscript_html`。

3. `scripts/fetch_recent_contests.py`
- 新增 `--offset`，支持抓取第 `offset+1` 到 `offset+limit` 场。
- 新增 `--sync-test-dir` / `--strict-sync`，支持同步到 `data/test` 并校验 slug 一一对应。

### 执行结果

1. 先执行最近 1-10 场抓取时发现轮换
- 新增 4 题、移出 4 题，和旧 `data/test` 不一致。

2. 按要求重爬第 2-11 场并严格同步

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python scripts/fetch_recent_contests.py \
  --env-file .env.mini_codex4lc \
  --offset 1 \
  --limit 10 \
  --refresh \
  --sync-test-dir data/test \
  --strict-sync
```

- 结果：`rank_range=2-11`，`contests=10`，`unique_problems=40`，`errors=0`
- 同步结果：`copied_from_manifest=40/40 missing=0 extras=0`
- manifest 输出：`data/leetcode_multi_agent/leetcode/contests/recent_regular_contests_rank2_to_11.json`

3. 核验
- `data/test/check-digitorial-permutation.json` 约束已修正为：`1 <= n <= 10^9`
- 扫描 `data/test` 后未发现该类 `109` 误解析残留。

### 测试

- `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/leetcode_core/test_sync.py`
- `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/leetcode_core/test_sync.py tests/leetcode_core/test_contest_sync.py`
- 全部通过。

## 2026-03-23（v2：模板库目录收敛 + 中文化注释）

### 目标

- 按约束将 `templates` 根目录收敛为仅 `README.md` 与 `core/`。
- 将模板导航 README 与模板头注释统一为中文。
- 保证模板检索工具 `template_scout` 继续可用。

### 变更

1. 模板目录重构
- 删除旧结构：`templates/index`、`templates/knowledge`、`templates/vendor` 与旧 `templates/core/*` 分类。
- 新建并归并到 `templates/core/` 下 16 类目录，所有模板统一放在该层级。

2. 中文导航 README
- 重写 `templates/README.md`：
  - 仅保留“阅读 -> 进入分类 -> 读取模板”的导航信息。
  - 列出 16 类目录及当前模板数量。

3. 模板头注释中文化
- 批量统一 `templates/core/**/*.py` 文件头注释格式为：
  - `[模板元信息 v1]`
  - `模板ID`
  - `模板名`
  - `所属类别`
  - `来源`
  - `来源相对路径`
  - `语言`

4. 测试改造
- `tests/templates/test_template_library.py` 改为校验新结构：
  - 根目录仅 `README.md` + `core/`
  - `core/` 下存在且仅存在 16 类目录
  - 每类至少 1 个模板
  - 模板头注释符合中文元信息规范
  - 所有模板可编译
- `tests/tool_executor/test_template_scout.py` 同步验证新结构下检索正常。

### 测试

- `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/templates/test_template_library.py`
  - `5 passed`
- `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/tool_executor/test_template_scout.py`
  - `3 passed`

## 2026-03-23（v2：模板元信息精简 + 分类导航文件）

### 变更目标

- 模板头注释按新规范精简：
  - 删除 `模板ID`、`来源`、`来源相对路径`
  - `模板名` 改为语义化名称（去来源前缀），例如：`geometry_vectors`
  - 新增 `说明` 字段（简要用途）
- 在 `templates/core` 的 16 个分类目录下新增导航 `README.md`，便于 Agent 快速检索。

### 实施内容

1. 模板头注释统一重写（138 个 `.py`）
- 新头注释统一为：
  - `[模板元信息 v1]`
  - `模板名`
  - `所属类别`
  - `说明`
  - `语言`

2. 分类导航文件
- 为 16 个分类目录新增 `README.md`，包含：
  - 分类说明
  - 查找建议
  - 模板清单（文件名 + 模板名 + 说明）

3. 模板检索子代理优化
- `template_scout` 检索优先路径改为：
  - `README.md -> core/<type-folder>/README.md -> 具体模板文件`

4. 测试更新
- `tests/templates/test_template_library.py`
  - 头注释校验切换到新字段
  - 新增“每个分类目录必须有导航 README.md”测试

### 测试

- `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/templates/test_template_library.py`
  - `6 passed`
- `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/tool_executor/test_template_scout.py`
  - `3 passed`

## 2026-03-23（v2：模板文件名去来源前缀）

### 变更目标

- 按规范将模板文件名也改为语义化命名，去掉来源前缀。
- 示例：`pyrival__pyrival_geometry_vectors.py` -> `geometry_vectors.py`。

### 实施内容

1. 文件名批量重命名（138 个）
- 在每个分类目录下，将模板文件名统一改为“语义名 `.py`”。
- 命名规则与 `模板名` 字段保持一致（去掉 `custom/pyrival/atcoder/generated` 来源前缀）。

2. 分类导航 README 刷新
- 16 个分类目录的 `README.md` 全部重新生成。
- 模板清单中的文件名已更新为新命名。

3. 测试路径同步
- 更新 `tests/tool_executor/test_template_scout.py` 中的示例模板路径断言为新文件名。

### 测试

- `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/templates/test_template_library.py`
  - `6 passed`
- `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/tool_executor/test_template_scout.py`
  - `3 passed`

## 2026-03-23（v2：新增 SerpAPI 搜索工具与 Ollama 调用探测）

### 目标

- 在 `src/execution` 新增 SerpAPI 搜索能力，作为可复用工具。
- 通过 `tool_executor` 配置驱动注册 `serp_search`（先不接入 `mini_codex4lc` 主流程）。
- 编写脚本使用 `ollama + qwen3:1.7b` 验证模型是否会调用搜索工具，并分析输出规范性。

### 实施内容

1. 执行层新增搜索工具
- 新增目录：`src/execution/search_tools/`
- 新增实现：`src/execution/search_tools/serpapi_search.py`
  - 调用 SerpAPI（`https://serpapi.com/search.json`）
  - 返回标准化字段：`title/url/snippet/source/position/date`
  - 支持本地缓存（TTL）
  - 错误分类：参数、鉴权、限流、网络、响应格式异常
- 新增导出：`src/execution/__init__.py`

2. 配置与模型参数
- `src/leetcode_multi_agent/model/settings.py` 新增 SerpAPI 配置字段：
  - `serpapi_api_key`
  - `serpapi_base_url`
  - `serpapi_engine`
  - `serpapi_gl`
  - `serpapi_hl`
  - `serpapi_timeout_seconds`
  - `serpapi_max_results`
  - `serpapi_cache_ttl_seconds`
  - `serpapi_enable_cache`
- `src/leetcode_multi_agent/config.py` 新增对应环境变量解析：
  - `SERPAPI_API_KEY` / `LMA_SERPAPI_API_KEY`
  - 以及 `LMA_SERPAPI_*` 相关配置项

3. Tool Executor 接入
- `src/tool_executor/adapters.py` 新增 `serp_search` 适配器：
  - 仅对上层暴露 `query/top_k`；其余参数走配置
  - 复用 `execution.search_tools.search_serpapi`
- `src/tool_executor/config/tools.v2.json` 注册新工具 `serp_search`
- `src/tool_executor/service.py` 新增 `serp_search(...)` wrapper

4. 文档
- 新增：`docs/execution/serp_search_contract.md`
- 更新：
  - `docs/execution/README.md`
  - `docs/tool_executor/tool_executor_contract.md`

5. 探测脚本
- 新增：`scripts/serpapi_tool_probe.py`
  - 默认模型：`qwen3:1.7b`
  - 使用 OpenAI-compatible tools 调用 `serp_search`
  - 自动生成报告：
    - `probe_report.json`
    - `messages.json`

### 测试

- `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/execution/test_serpapi_search.py`
  - `3 passed`
- `/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/tool_executor/test_loader.py tests/tool_executor/test_builtin_adapters.py tests/tool_executor/test_service.py`
  - `26 passed`

### 实测（Ollama + qwen3:1.7b）

执行命令：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python scripts/serpapi_tool_probe.py \
  --env-file .env \
  --model qwen3:1.7b \
  --query "LeetCode 双指针模板" \
  --top-k 5
```

结果：

- 工具调用成功：`called_tool=true`
- 工具调用次数：`1`
- 输出规范校验：`validation_passed=true`
- 报告目录：`outputs/serpapi_probe/20260323_220703`
