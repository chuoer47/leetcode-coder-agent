# 项目技术演化与核心实现

本文档从两个角度介绍项目：

- 角度一：基于 `git` 历史梳理技术演化、遇到的问题与选型原因。
- 角度二：按模块拆开，讲清每一部分的核心实现与工程价值。

本文档对应的是整个仓库，而不仅是 `src/multi_agent/` 单一包。

## 1. 先看当前项目全貌

当前仓库按“业务项目 + 共享基础设施层”组织，核心模块如下：

| 模块 | 当前职责 | 子包结构 | 为什么单独存在 |
| --- | --- | --- | --- |
| `activity_log` | structlog 结构化日志、运行级 JSONL、SQLite 事件存储 | — | 日志是跨项目基础设施，不应该散落在业务里 |
| `execution` | 沙盒执行、代码评测、测试脚本执行、对拍、workspace 工具、shell 工具 | `model/` `sandbox/` `runners/` `shell_tools/` `workspace_tools/` `search_tools/` | 执行安全和业务流程要解耦，方便单测和替换 |
| `core` | 拉题、归一化、竞赛抓取、提交 | — | 站点接入逻辑与 Agent 编排分离 |
| `tool_executor` | 工具注册、路由、执行编排、`@tool_method` 装饰器 | `model/` | 统一 Agent 工具调用面，避免 if-else 蔓延 |
| `multi_agent` | 多 Agent 主业务、Pydantic 模型、Schema 注入 | `model/` `agents/` `protocols/` `llm/` `scoring/` `io/` `aop/` `prompts/` | 保留多角色协作主线 |
| `react_agent` | 单 Agent ReAct loop、Pydantic 模型 | `model/` `llm/` `tools/` `loop/` `loop/runtime/` `prompts/` | 用于验证 Codex 风格的工具闭环 |
| `benchmark` | baseline / agent 实验与报告 | — | 统一沉淀指标，不让实验逻辑污染主业务 |
| `webui` | Streamlit Web 工作台（6 页面） | `components/` `pages/` `react_agent_api/` | 保持 Web 层尽量薄，只做接口编排与展示 |
| `templates` | 模板库与导航 | — | 作为模型检索的稳定知识底座 |

项目最终形态不是单一 Agent 程序，而是一套围绕“Agent + Tool + Execution + Evaluation”搭建的实验平台。

## 2. 技术演化主线

下面的演化不是按所有提交逐条罗列，而是提炼出真正重要的阶段。

### 2.1 阶段一：把执行层从业务里拆出来

代表提交：

- `3c714bb refactor(execution): extract standalone execution package and inject service`
- `a0052d2 test(layout): reorganize tests by layer and cover execution error types`
- `363291d docs(execution): document standalone package, contracts and test layout`

当时的问题：

- 代码执行、测试脚本执行、错误类型、沙盒策略都和业务流程耦合在一起。
- 一旦想调整执行策略，就会同时影响 orchestrator、agent 和测试。
- 后续想接 `nsjail`、shell 工具、workspace 工具时会越来越难维护。

最后的选型：

- 新建独立 `src/execution/` 包。
- 对上层只暴露 `ExecutionService` 级别的稳定接口。
- 用独立 `model/` 管理执行域 dataclass。

为什么这样选：

- 代码执行属于高风险能力，应该被当成基础设施，而不是业务细节。
- 独立之后，`execution` 可以被 `multi_agent`、`react_agent`、`tool_executor` 共同复用。

保留下来的价值：

- 后续 `nsjail`、对拍、workspace tools、shell tools 都有了稳定落点。

### 2.2 阶段二：协议收紧，先把“说清楚”解决掉

代表提交：

- `323566f feat(protocols): require explicit schema_version in all agent outputs`
- `6bd52b5 feat(protocols): enforce strict-write loose-read schema version strategy`
- `2d85996 feat(protocols): unify protocol parse errors by validation/version/semantic`
- `b58927a refactor(protocols): centralize agent response parsing into protocols layer`

当时的问题：

- Agent 输出容易不稳定，尤其本地 Ollama 模型会出现格式漂移。
- 业务代码里夹杂大量“顺手解析”的逻辑，不同角色的解析标准也不一致。
- 一旦协议变了，排查成本很高。

最后的选型：

- 强制所有 Agent 输出显式带 `schema_version`。
- 实施 `strict-write / loose-read` 的版本策略。
- 把解析统一收敛到 `protocols/` 层。

为什么这样选：

- 先把协议层做成单一真源，后面的 Prompt、工具、日志、回归测试才有稳定基础。
- 对 AI 系统来说，协议稳定性往往比“多加一个角色”更重要。

### 2.3 阶段三：把平台接入、日志、模型、提示词这些公共能力抽出来

代表提交：

- `a040336 refactor(core): extract leetcode business logic to standalone package`
- `fe0d3cc refactor(logging): extract reusable activity_log package with sqlite event store`
- `3f4afcd refactor(model): centralize dataclass classes under model package`
- `5246cc8 refactor(errors): centralize custom exceptions under errors package`
- `fcc3dfc feat(prompts): migrate prompts to markdown templates with profile loader`

当时的问题：

- LeetCode 抓题和提交流程写在业务里，不利于 CLI / Web / benchmark 复用。
- 日志能力散落，运行链路很难统一排查。
- dataclass、error、prompt 配置都比较分散，后期扩展成本高。

最后的选型：

- 提取 `core` 做 LeetCode 业务核心层。
- 提取 `activity_log` 做统一日志基础设施。
- 把 dataclass/error/prompt 组织方式都做规范化。

为什么这样选：

- 这是典型的“先抽公共层，再谈业务复杂度”。
- 如果这些基础层不先稳住，后面引入 benchmark、Web、单 Agent 路线时会重复建设。

### 2.4 阶段四：完成多 Agent v1，并暴露出它的工程问题

代表提交：

- `2b34c36 feat(reassess): compact ext_run context via AOP with failed-case summaries`
- `f63869e fix(score): compact score-agent context to avoid oversized prompts`
- `d91c7c3 docs(score): update scoring context contract and run verification notes`
- `v1.0.0`

当时的问题：

- 多 Agent 确实跑通了，但上下文开始快速膨胀。
- Reviewer 和 ScoreAgent 常常拿到过长的执行结果，导致 token 浪费甚至超时。
- “全量传递运行结果”在工程上不可持续。

最后的选型：

- 引入 AOP 拦截层，在 reassess 阶段压缩 `ext_run`。
- 只保留统计指标 + top-k 失败样例摘要 + 错误类型。
- 给 score agent 单独设计更紧凑的上下文。

为什么这样选：

- 这一步非常关键，它说明项目已经从“功能能跑”进入“上下文预算管理”的阶段。
- 也是后面转向单 Agent ReAct 的重要前置经验。

### 2.5 阶段五：进入 v2，把工具调用做成统一基础设施

代表提交：

- `124e2f5 feat(tool-executor): add v2 core registry router executor loader with tests`
- `9b18ca6 feat(tool-executor): register builtin tool adapters via v2 config`
- `0b3c8fa refactor(tool-executor): route orchestrator, cli and webui tool calls through tool executor`

当时的问题：

- 各入口（CLI、Web、orchestrator）直接调用能力模块，工具注册方式不统一。
- 存在 stub、兼容层、工具名历史别名、业务层直连等问题。
- 如果未来还要加 shell、workspace、SerpAPI 等工具，不统一会越来越乱。

最后的选型：

- 抽出 `tool_executor`。
- 用 `tools.v2.json` 做配置驱动注册。
- 明确 `registry / router / executor / loader / adapters / service` 六层职责。

为什么这样选：

- Tool Executor 是这个项目从 Demo 走向平台化的分水岭。
- 之后无论是多 Agent 还是单 Agent，都统一走同一套工具基础设施。

### 2.6 阶段六：探索单 Agent 路线，并经历多次架构迭代

代表提交：

- `286c15e feat(react-agent): add single-agent runtime with planner-react loop`
- `5979af1 feat(react-agent): migrate to six-state runtime with default duel flow`
- `9c265ba refactor(react-agent): switch to single ReAct loop and drop state machine`
- `5f4ae39 refactor(react-agent): switch react loop to workspace tool workflow`

当时的问题：

- 多 Agent 协议开销太大，不一定真的带来能力提升。
- Planner + ReAct、六状态机等方案都跑通过，但都暴露出新的问题：
  - 状态迁移难维护
  - Prompt 难统一
  - 状态边界和工具边界容易打架
  - 真实问题往往不在“状态数不够”，而在“工具和反馈回路不稳”

最后的选型：

- 保留 `react_agent`，但从状态机回退到单 ReAct loop。
- 让运行时只负责：
  - 组装上下文
  - 调模型
  - 执行工具
  - 回灌观测
  - 做预算与完成判定

为什么这样选：

- 因为这个项目后面更需要的是“可演化的运行时”，而不是更复杂的状态编排。
- 单 ReAct loop 更接近 Codex 风格，也更适合和 Tool Executor、workspace tools 组合。

### 2.7 阶段七：把文件级修复与安全执行做完整

代表提交：

- `bc48e96 feat(execution): add run-scoped workspace tools (file IO, patch apply, file-based test/duel)`
- `c7fdc75 feat(tool-executor): add workspace tools with hidden run-root context and diff patching`
- `a3c3c81 fix(react-agent): deduplicate available tools after legacy mapping`

当时的问题：

- 纯 JSON 返回代码在复杂场景下很脆弱，尤其代码较长或要多轮修改时。
- Agent 需要像真实编码代理一样读写文件、打补丁、执行测试。
- 但又不能把工作目录完全暴露给模型。

最后的选型：

- 引入 `workspace_*` 工具族。
- 隐藏 `run_root`，让模型只看到抽象工具，不直接传文件路径。
- 支持 `workspace_apply_unified_diff`，并把补丁与观测落盘审计。

为什么这样选：

- 这是让 Agent 从“返回一段代码”升级到“在受控工作区里持续修复”的关键一步。
- 也是后面做 LeetCode 运行/提交闭环的必要基础。

### 2.8 阶段八：数据、模板、benchmark 和搜索能力补齐

代表提交：

- `86701ce feat(leetcode-core): add recent contest fetch and normalization script`
- `2b3fdec fix(leetcode-core): preserve superscript constraints and support contest offset sync`
- `efbaf9c feat(benchmark): add baseline and online submission experiment pipeline`
- `256ad94 feat(template-library): add builder script and template contracts`
- `f95cf16 feat(tool-executor): add serpapi search tool and ollama probe script`

当时的问题：

- 没有系统化实验，就很难判断 Agent 到底有没有变强。
- 本地模板库如果太弱，模型只能裸写代码；如果暴露过多，又会浪费上下文。
- LeetCode 抓题还出现过 `10<sup>9</sup>` 被误解析成 `109` 的问题。

最后的选型：

- 构建 `benchmark` 统一做 baseline / agent 实验、自动提交与报告。
- 建设模板库，并通过 `template_retrieve` 子代理做受限只读检索。
- 修复题面归一化细节，补竞赛抓取脚本。
- 接入 SerpAPI，保留外部搜索能力。

为什么这样选：

- 一个 AI 工程项目如果不能做实验、不能积累知识、不能接入真实站点，就很难形成持续迭代的闭环。

### 2.9 阶段九：稳定性治理与运行器解耦

代表提交：

- `b4630c6 fix(execution): enforce sandbox degrade policy and expose metadata`
- `62f84f1 fix(execution): harden shell search and test script parsing`
- `9a8dc23 fix(react-agent): expose sandbox fail-on-degrade setting`
- `3e4a5eb refactor(react-agent): unify runtime pipeline and externalize tool allowlist`
- `871bc70 refactor(react-agent): extract runner runtime modules`
- `de4664b docs(react-agent): document runner decoupling modules`

当时的问题：

- 随着功能变多，最容易坏的不是功能本身，而是”边界条件”：
  - 沙盒退化行为不透明
  - shell 工具解析不稳
  - 吞异常会掩盖真正问题
  - `runner.py` 逐渐膨胀

最后的选型：

- 明确 `fail_on_degrade` 策略。
- 把日志警告、allowlist、risk metrics、runtime helpers、runtime io 都做独立化。
- 降低 `runner.py` 体积，让它重新回到”只负责编排”的位置。

为什么这样选：

- 说明项目已经进入稳定性和可维护性阶段，而不是单纯堆功能。

### 2.10 阶段十：数据模型现代化与全模块子包重组

代表提交：

- Pydantic v2 BaseModel 迁移（8 个模型：SolutionDraft, ReviewResult, ScoreCard 等）
- `generate_schema_text()` Schema 注入（Pydantic 模型 → JSON Schema → 提示词模板）
- `@tool_method` 装饰器（service.py 735→472 行）
- structlog 替换自研日志
- Streamlit 替换 Flask + 原生 HTML/CSS/JS
- react_agent / multi_agent / execution 子包重组
- 73 个新测试 + conftest fixtures

当时的问题：

- dataclass 没有验证能力，LLM 输出格式错误时只能靠手写 if-else 检测。
- 提示词中 JSON Schema 硬编码，模型字段变更时需要同时改代码和提示词。
- service.py 样板代码膨胀（每个工具方法都是 invoke_or_raise + 参数组装）。
- 自研日志系统维护成本高，不如用成熟方案。
- Flask + 原生 HTML/CSS/JS 开发效率低，UI 功能有限。

最后的选型：

- Pydantic v2 BaseModel：自带验证、JSON Schema 生成、frozen 模式。
- Schema 注入：模型字段变更自动传播到提示词。
- `@tool_method` 装饰器：自动参数提取、invoke、deserialize。
- structlog：成熟的结构化日志库，支持上下文绑定。
- Streamlit：声明式 UI，内置数据展示组件。
- 按功能分组的子包结构（llm/ tools/ loop/ model/ 等）。

为什么这样选：

- 这是从”能跑”到”可维护、可演化”的关键一步。
- 数据模型成为单一真源，协议、提示词、验证都从同一处派生。
- 子包结构让每个模块的职责边界更清晰，降低认知负担。

## 3. 各部分核心实现

下面按模块拆解。

### 3.1 `activity_log`：为什么不用普通日志

核心实现：

- 基于 `structlog` 提供结构化日志。
- 提供统一 `EventLogger` 接口，支持 `bind()` / `event()` / `span()` 上下文绑定。
- 同时支持：
  - 控制台日志（structlog 彩色格式化）
  - 滚动文件日志
  - 每次运行的 `run.jsonl`
  - SQLite 事件库存储

核心文件：

- `src/activity_log/event_logger.py` — EventLogger 类
- `src/activity_log/setup.py` — structlog 配置、工厂函数
- `src/activity_log/sqlite_store.py` — SQLiteEventStore
- `src/activity_log/utils.py` — 常量与辅助函数

设计价值：

- 对 Agent 系统来说，普通文本日志不够，因为你不仅要知道”报错了”，还要知道：
  - 是哪个 run
  - 哪个 slug
  - 哪个 agent
  - 哪次工具调用
  - 发生时上下文是什么
- structlog 提供结构化键值对，比手写格式化更可靠。
- JSONL 适合逐条回放。
- SQLite 适合查趋势、聚合分析和实验回溯。

为什么选 structlog：

- 成熟的 Python 结构化日志库，支持上下文绑定、处理器链、异步安全。
- 替代了早期自研的 JsonlWriter + console formatter，减少维护成本。

为什么选 SQLite：

- 轻量、无服务依赖、适合本地实验。
- 对这个项目来说，比引入完整日志平台更合适。

### 3.2 `execution`：项目里最关键的基础设施之一

`execution` 的本质是“受控执行环境”。

它负责什么：

- 执行候选解法
- 执行测试生成脚本
- 执行对拍
- 提供 run-scoped workspace 文件工具
- 提供 shell 工具
- 管理 `process / nsjail / auto` 三种后端

核心文件：

- `service.py` — 统一调用面
- `model/` — 执行域数据模型（Pydantic）
- `sandbox/` — 沙盒策略与运行器
- `runners/` — code_runner、test_script_runner、duel_runner
- `workspace_tools/` — 文件级工作区工具
- `shell_tools/` — shell 命令工具
- `search_tools/` — SerpAPI 搜索
- `duel_case_generator.py` / `duel_dataset_builder.py` — 对拍

为什么选 `nsjail`：

- 比 Docker 轻量。
- 更适合频繁、本地、短生命周期的代码执行。
- 能满足“隔离 + 快速启动 + 可脚本化”的需求。

为什么保留 `process` 后端：

- 本地开发、调试、无 `nsjail` 环境下仍要可跑。
- 但项目后期又增加了 `fail_on_degrade`，避免悄悄退化到不安全模式。

这里踩过的典型问题：

- 执行层一开始和业务强耦合，后续扩展困难。
- 测试脚本输出不是稳定 JSON，需要补多种解析容错。
- shell 工具返回格式不统一，会给上层 Agent 带来噪声。

最终保留下来的关键设计：

- `ExecutionService` 作为统一调用面。
- 统一错误类型，如 `timeout / runtime / sandbox_config / io / auth / rate_limit`。
- workspace 工具隐藏真实路径，只暴露稳定动作。
- `patches/` 和 `observations/` 审计落盘。

### 3.3 `core`：把站点接入逻辑从业务中剥离出来

`core` 负责的不是 Agent，而是“怎么和 leetcode.cn 正确打交道”。

核心能力：

- 单题拉取
- 题面归一化
- 原始/归一化缓存落盘
- 最近竞赛抓取
- 自动提交与状态查询

核心文件：

- `sync.py`
- `contest_sync.py`
- `submit.py`

这个模块很有代表性的一个问题是：

- 题面中的 `10<sup>9</sup>` 如果处理不好，会被误读为 `109`。

这说明：

- 平台接入层看似“只是爬数据”，但实际上会直接影响后面的解题质量和实验可信度。

为什么要单独拆：

- 因为 CLI、Web、multi-agent、mini-agent、benchmark 都会用到它。
- 如果不拆，每个入口都可能重写一套抓题/提交逻辑。

### 3.4 `tool_executor`：项目从“会跑”到“可维护”的核心转折点

`tool_executor` 解决的不是“有没有工具”，而是“工具要不要成为一等公民”。

核心实现分层：

- `registry.py`
  - 管注册和查找
- `router.py`
  - 管工具名解析和路由
- `executor.py`
  - 管执行编排、重试、沙盒选择等
- `loader.py`
  - 从 `tools.v2.json` 读配置
- `adapters.py`
  - 把现有模块适配成标准工具
- `service.py`
  - 给业务层的简化封装
  - `@tool_method` 装饰器消除样板代码（service.py 从 735 行降到 472 行）
- `model/`
  - Pydantic 数据模型（ToolCallRequest, ToolDefinition 等）

为什么选配置驱动：

- 因为工具数量会持续增加。
- 如果靠业务代码里一个个注册，最终会重新堆成分散的条件分支。

为什么适配器层很重要：

- 项目里很多能力最初并不是按“工具”设计的。
- adapter 让已有能力不必重写，也能被纳入统一协议。

后续收益：

- Web、CLI、multi-agent、mini-agent 都能走一套工具调用链路。
- 模板检索、LeetCode run/submit、shell、workspace 都有了统一入口。

### 3.5 `multi_agent`：主业务编排层

这是项目最初的主线，也是你对外最容易讲的部分。

核心角色：

- `SolverAgent`
- `ReviewerAgent`
- `TestAgent`
- `ScoreAgent`
- `NoteWriterAgent`

核心实现：

- `orchestrator.py`
  - 控制主流程
- `agents/`
  - 各角色职责拆分（base / solver / reviewer / score_agent / note_writer / generated_test_agent）
- `model/`
  - Pydantic v2 数据模型（SolutionDraft, ReviewResult, ScoreCard 等）
- `scoring/`
  - 规则评分 + Agent 评分融合
- `io/storage.py`
  - run、scorecard、memory、notes 等 SQLite 持久化
- `protocols/`
  - 角色输出解析、版本管理、schema 注入
- `llm/backend.py`
  - OpenAI 兼容后端
- `aop/`
  - 对 reassess 等阶段做非侵入式上下文拦截压缩
- `prompts/`
  - 提示词模板与加载器

这个模块最能体现的工程点：

- 你不是简单“让多个模型互相说话”。
- 而是认真处理了角色边界、协议解析、失败重试、测试闭环、评分与记录。

典型闭环：

1. Solver 出候选
2. Reviewer 审查
3. Reviewer 发测试请求
4. TestAgent 生成测试脚本
5. 执行扩展测试
6. Reviewer 再复审
7. ScoreAgent 综合评分
8. NoteWriter 写模板卡片和复盘

后来暴露出的问题：

- 角色越多，上下文和协议开销越大。
- 模型不稳定时，多角色链路会把问题放大。

这也是为什么后面要并行推进单 Agent 路线。

### 3.6 `react_agent`：验证 Codex 风格单 Agent 的实验线

这个模块是项目里最值得讲“思考变化”的地方。

它经历过三种形态：

1. `planner + react`
2. 六状态机
3. 单 ReAct loop

最终保留第三种，不是因为它最“高级”，而是因为它最适合当前工程目标。

当前核心逻辑：

- 构建 prompt
- 列出允许工具
- 模型输出 `tool_call` 或 `final_answer`
- Tool Executor 执行工具
- 回灌观察结果
- 本地校验或在线提交
- 预算耗尽或完成后结束

核心文件：

- `loop/react_loop_agent.py` — ReAct 循环主逻辑
- `loop/runner.py` — 运行器编排
- `loop/risk_tracker.py` — 风险指标追踪
- `loop/runtime/` — 运行时子模块（compact / normalize / state / io）
- `llm/backend.py` — LLM 后端
- `llm/protocol.py` — 协议解析（Pydantic model_validate）
- `tools/gateway.py` — 工具网关
- `tools/tool_catalog.py` — 工具目录
- `model/` — Pydantic 数据模型（ActionDecision, SingleRunSummary 等）
- `prompts/` — 提示词模板与加载器

后来又做的治理：

- Prompt 组件化，便于做 profile 切换和 A/B 实验
- allowlist 外置化
- 子包按功能分组：`llm/` / `tools/` / `loop/` / `model/` / `prompts/`
- `runner.py` 解耦为 `loop/runtime/` 下的 4 个子模块

为什么这个模块有价值：

- 它不是取代多 Agent，而是让你能够回答一个更深的问题：
  - 在真实工程里，能力提升究竟来自“更多角色”，还是来自“更好的工具和反馈闭环”？

### 3.7 `benchmark`：让项目从“感觉好像行”变成“可对比”

这个模块的职责很清楚：

- 做 baseline
- 做 agent 实验
- 自动提交 LeetCode
- 节流等待与轮询
- 统一提取指标
- 生成报告

核心文件：

- `baseline_runner.py`
- `submission.py`
- `metrics.py`
- `report.py`
- `suite.py`

为什么单独做：

- benchmark 不应该污染 `react_agent` 的求解逻辑。
- 它更像“实验控制台”，而不是“解题系统的一部分”。

这个模块也非常适合面试时讲：

- 你不仅写系统，还关心怎么科学对比 baseline 和 agent。
- 你知道 prompt、超时、输出 token 上限这些变量会影响实验公平性。

### 3.8 Web UI：为什么保持很薄

项目里现在保留一个统一 Web 项目：

- `webui`

基于 Streamlit 构建，承载 6 个页面：

- `Dashboard` — 健康检查与概览
- `Run` — 运行题目解题（ReactAgent / MultiAgent）
- `LeetCode` — 拉题与在线提交
- `Benchmark` — Baseline vs Agent 对比测试
- `Records` — 运行历史与分数趋势
- `Config` — 配置查看（脱敏）

子包结构：

- `components/` — 可复用 UI 组件（forms / results / console）
- `pages/` — 6 个 Streamlit 页面
- `react_agent_api/` — 旧 Flask API 蓝图（保留兼容）

共同原则：

- Web 层不写业务真逻辑。
- 只做参数接收、调用服务、展示结果。

为什么用 Streamlit 替代 Flask + 原生 HTML/CSS/JS：

- Streamlit 提供声明式 UI，代码量大幅减少。
- 内置数据展示组件（dataframe / metric / chart），适合实验平台。
- 页面自动热重载，开发效率高。

### 3.9 `templates` 与 `template_retrieve`

模板库不是简单放一堆代码片段。

项目后来做了几次迭代：

- 扩充模板库
- 用中文元信息重写
- 统一归入 `templates/core`
- 每个类别增加导航
- 去掉来源前缀，强化“见名知意”

检索上又做了额外设计：

- 主 Agent 不直接拿 shell 工具探索模板库。
- 主 Agent 只调用 `template_retrieve`。
- 由子代理在受限只读权限下探索模板，再把结果以结构化格式返回。

为什么这样做：

- 既保留模板库信息量，又避免主上下文被大量目录和文件噪声污染。

## 4. 这个项目真正解决过哪些问题

下面这些问题是你在面试里最值得讲的。

| 问题 | 现象 | 最终方案 | 为什么这样选 |
| --- | --- | --- | --- |
| 多 Agent 协议开销大 | 上下文重复、角色边界模糊、排障困难 | 保留多 Agent 主线，同时新增单 Agent ReAct 实验线 | 不盲信“多角色=更强”，而是保留实验对照 |
| 上下文膨胀 | 扩展测试结果全量传递导致 token 浪费 | AOP 压缩，只传统计 + top-k 失败样例 | 先保留最有诊断价值的信息 |
| stub 和兼容逻辑过多 | if-else 泛滥，链路混乱 | 删除 stub，失败直接抛异常 | 项目进入真实运行阶段后，宁可显式失败也不要隐式降级 |
| 工具接入分散 | CLI/Web/业务层各自调用工具 | 引入 Tool Executor | 把工具变成统一基础设施 |
| 代码执行有风险 | 模型生成代码需要运行 | 使用 `nsjail` + process 后备 + degrade 策略 | 兼顾安全性、可用性和开发调试 |
| 题面归一化细节出错 | `10^9` 被误写成 `109` | 修正上标归一化逻辑并重抓数据 | 平台数据错误会污染全部下游结果 |
| 状态机越来越复杂 | 提示词、转移、工具边界互相牵扯 | 回到单 ReAct loop | 用更小的运行时核心换更高的可维护性 |
| `runner.py` 膨胀 | 单文件过大，难以演化 | 再拆成 tool/runtime/io/risk 子模块 | 让运行器重新回到编排职责 |

## 5. 为什么这些选型对找实习有价值

面试官真正会在意的，不是你有没有把“多 Agent”这个词写在简历里，而是你有没有体现下面这些能力：

- 你能从一堆混杂逻辑里识别出基础设施层和业务层。
- 你能处理 AI 系统里最棘手的几类问题：协议不稳、执行不安全、上下文膨胀、实验不可信。
- 你能通过 `git` 演化讲清楚：某个设计不是“想到了就做”，而是被真实问题逼出来的。
- 你有能力做“结构收敛”，而不是只会堆功能。

## 6. 如果面试官问“你最大的收获是什么”

一个很好的回答方式是：

> 我最大的收获不是“我做了多 Agent”，而是我逐渐意识到，Agent 系统真正难的部分在协议、工具、执行环境和可观测性。很多时候，能力瓶颈不在模型本身，而在我们是不是给了它稳定的工具边界和反馈闭环。这个项目的演化过程，本质上就是不断把这些基础设施补齐。 

这句话能把你的项目从“会调模型”提升到“理解 AI 系统工程”的层次。
