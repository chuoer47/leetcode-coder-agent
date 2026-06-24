# 项目用于简历与面试的表达

本文档的目标不是重复代码说明，而是帮助你把 `multi_agent` 包装成一段能打动实习面试官的项目经历。

适用场景：

- 简历项目描述
- 面试中的 1 分钟项目介绍
- 面试中的 3-5 分钟深挖展开
- 回答“你做这个项目时遇到过什么问题、为什么这么设计”

## 1. 先把项目定位讲清楚

这个项目不适合只说成“做了一个 LeetCode 刷题系统”，因为这样会把工程价值讲弱。

更准确的定位是：

- 一个围绕“LLM Agent 解题闭环”搭建的工程化实验平台。
- 它同时覆盖了 Agent 编排、工具调用、代码执行沙盒、LeetCode 数据接入、自动提交、日志观测、模板检索和实验评测。
- 项目不是单点脚本，而是拆成多个独立 `src` 包的中型工程，强调模块解耦和协议稳定性。

## 2. 一句话版本

### 2.1 偏 AI Agent / LLM 工程岗位

我独立实现了一个面向 LeetCode 的 Agent 工程平台，支持多 Agent 协同解题、单 Agent ReAct 工具调用、代码沙盒执行、模板检索、自动提交与实验评测，重点解决了协议稳定性、工具路由和长链路可观测性问题。

### 2.2 偏后端 / 平台工程岗位

我搭建了一个 Python 工程化项目，把代码执行、LeetCode 接入、日志、工具路由和 Agent 业务拆成独立模块，通过配置驱动和统一协议把多条运行链路收敛到可维护的系统里。

### 2.3 偏基础设施 / AI Infra 岗位

我做了一个面向 LLM 编码代理的实验底座，核心工作包括 `nsjail` 沙盒执行、Tool Executor、OpenAI 兼容模型接入、运行级日志与 SQLite 事件存储，以及面向 LeetCode 的自动化 benchmark 流水线。

## 3. 技术栈怎么讲

建议不要只报“Python + Flask + SQLite + Ollama”，那样会显得很浅。更好的方式是按层次去讲。

| 层次 | 主要技术 | 在项目里的作用 |
| --- | --- | --- |
| 语言与运行时 | Python 3.13、Conda、setuptools | 统一 CLI、服务与脚本运行环境 |
| Web 与接口 | Streamlit | 提供 6 页面 Web 工作台（Dashboard/Run/LeetCode/Benchmark/Records/Config） |
| 数据模型 | Pydantic v2 BaseModel | LLM 响应验证、JSON Schema 自动生成、frozen 不可变模型 |
| 日志 | structlog、JSONL、SQLite 事件存储 | 结构化日志、运行级回放、事件聚合 |
| 模型接入 | OpenAI Python SDK、OpenAI 兼容 API、DashScope、Ollama | 接入云端/本地大模型，统一 `chat_json` 风格调用 |
| Agent 架构 | 多 Agent 协作、单 Agent ReAct loop、Prompt 模板化、协议解析、Schema 注入 | 实现 Solver/Reviewer/Test/Score/Note 链路，以及单 Agent 工具闭环 |
| 工具基础设施 | Tool Executor、配置驱动注册、路由/执行编排、`@tool_method` 装饰器 | 统一工具调用协议，避免业务层散落 if-else |
| 执行与安全 | `nsjail`、子进程执行、统一错误类型、workspace tools、unified diff | 执行用户代码、生成测试、对拍、文件级修复 |
| 数据与平台接入 | LeetCode GraphQL、contest API、归一化缓存、自动提交 | 从真实站点抓题、规范化题面、提交代码并轮询状态 |
| 存储与观测 | SQLite、JSONL、结构化事件日志、运行产物目录 | 记录实验过程、回放问题、沉淀 benchmark 数据 |
| 检索与知识 | 历史记忆检索、模板库、`template_retrieve` 子代理、SerpAPI | 为模型补充模板和外部信息来源 |
| 质量保障 | Pytest、conftest fixtures、parametrize、协议合约测试、真实题回归 | 保证协议、工具和主链路在迭代中不回退 |

## 4. 简历里可以直接写的版本

下面给你三套风格。你可以按投递方向选一套，也可以混合。

### 4.1 标准版

- 独立设计并实现一个面向 LeetCode 的 LLM Agent 工程平台，覆盖多 Agent 协同解题、单 Agent ReAct、工具调用、代码沙盒执行、自动提交与实验评测。
- 将项目拆分为 `activity_log / execution / core / tool_executor / multi_agent / react_agent / benchmark / webui` 等多个独立模块，通过 Pydantic v2 数据模型、structlog 结构化日志、配置驱动和统一协议降低耦合。
- 实现 `nsjail` 轻量沙盒、workspace 文件工具、`@tool_method` 装饰器、Schema 注入和 LeetCode 归一化缓存，支持从真实题面抓取到本地运行、在线提交、日志回放的一整条闭环。
- 针对多 Agent 协议开销大、上下文膨胀、模型输出不稳定等问题，逐步引入协议版本化、AOP 上下文压缩、Pydantic 模型验证、Schema 注入和单 Agent ReAct 工具链，提升系统稳定性与可维护性。

### 4.2 偏工程能力版

- 主导开发一个中型 Python 工程项目，将 Agent 编排、代码执行沙盒、LeetCode 接入、工具路由、日志与 benchmark 分层解耦，形成可复用的 AI 编码代理实验底座。
- 设计并实现 Tool Executor，统一管理工具注册、查找、路由和执行编排，替代早期分散的业务层直接调用与兼容分支逻辑。
- 设计 `workspace` 级工具协议，支持代码读写、`unified diff` 补丁、运行测试、对拍与提交 LeetCode，使 Agent 可以在受控环境下完成渐进式修复。
- 构建结构化日志与 SQLite 事件库，沉淀运行轨迹、提交结果和评测指标，便于排障、回归和实验对比。

### 4.3 偏 AI 系统版

- 从 0 到 1 搭建 LLM Agent 解题系统，支持 `Solver / Reviewer / Test / Score / Note` 多角色协作，以及面向 Codex 风格的单 Agent ReAct 闭环。
- 引入模板检索、历史记忆检索、自动对拍、在线提交反馈等能力，探索“模型思考 + 工具调用 + 执行反馈”在算法题场景下的工程实践。
- 通过协议版本化、失败样例摘要压缩、Prompt 配置化和运行器解耦，解决本地 Ollama 模型易超时、输出易截断、长上下文不稳定等问题。

## 5. 如果简历需要量化，应该量化什么

不要编造数据。建议只写你能从代码、日志或 benchmark 报告里拿到的真实指标。

适合量化的项目：

- 项目拆分出的独立 `src` 包数量
- 支持的 Agent 角色数量
- 支持的工具数量
- 归一化抓取的题目或竞赛数量
- benchmark 覆盖的题目数量
- 日志/事件落盘维度
- 端到端支持的链路数量，例如“抓题 -> 运行 -> 提交 -> 评测”

适合后续替换的写法：

- 支持 `[N]` 个独立模块、`[M]` 类工具、`[K]` 条核心运行链路
- 完成 `[X]` 道题 / `[Y]` 场竞赛的抓取归一化与缓存
- 在 `[Z]` 道题的对比实验中记录 baseline 与 agent 的统一指标

## 6. 面试里 1 分钟怎么讲

你可以这样说：

> 这是我自己持续演化的一个 LLM Agent 工程项目，最开始是多 Agent 协同刷 LeetCode，后来逐步把代码执行、LeetCode 接入、工具调用、日志和模板检索都做成了独立模块。项目里我重点解决了三个问题：第一是 Agent 协议和上下文很容易失控，所以我用 Pydantic 做数据模型验证、用 Schema 注入把模型定义自动传播到提示词；第二是模型需要和真实环境交互，所以我做了 `nsjail` 沙盒、workspace 工具和 LeetCode 提交闭环；第三是系统要能迭代，所以我把工具调用统一收敛到 Tool Executor，用 `@tool_method` 装饰器消除样板代码，并加了 structlog 结构化日志和 benchmark。后面我还做了一个单 Agent ReAct 版本，用来对比多 Agent 与单 Agent 的工程权衡。 

## 7. 面试里 3-5 分钟怎么展开

可以按这条主线展开：

1. 为什么做
- 不是单纯刷题，而是想把 Agent 工程里的核心问题都踩一遍：工具调用、执行环境、安全、协议稳定性、评测和演化。

2. 做成了什么
- 一套能跑真实题、能执行代码、能提交 LeetCode、能记录实验结果的系统。
- 同时保留了多 Agent 主线和单 Agent 实验线。

3. 最难的点
- 多 Agent 协议开销大，上下文很快爆炸。
- 本地模型容易超时、截断、格式不稳定。
- 执行环境如果不隔离，会把“模型写代码并执行”变成高风险操作。

4. 你的关键设计
- 把执行层、LeetCode 业务、工具路由、日志都拆成独立包。
- 用 Tool Executor 统一工具调用。
- 用 `nsjail + workspace tools + unified diff` 做受控修复闭环。
- 用 AOP 和失败样例 top-k 摘要控制上下文大小。

5. 你的思考
- 多 Agent 不一定天然强于单 Agent，很多时候真正决定效果的是协议、工具和反馈闭环。
- 所以我后面又做了单 Agent ReAct 版本，方便做对比实验和后续扩展。

## 8. 面试官可能追问什么

### 8.1 为什么不用 LangChain / AutoGen 之类框架

推荐回答：

- 我刻意没有一开始就绑定重框架，因为这个项目的重点是把协议、工具边界、执行安全和日志链路看清楚。
- 我最终做的是“自己控制协议和运行时”，这样在调试 Ollama、本地执行沙盒、LeetCode 提交这些问题时更可控。

### 8.2 为什么后来又做单 Agent

推荐回答：

- 多 Agent 在概念上很强，但工程上会带来协议开销、上下文重复和角色边界不清的问题。
- 所以我保留多 Agent 主线，同时做单 Agent ReAct 实验线，验证“工具和反馈闭环”是不是比“角色数量”更重要。

### 8.3 为什么要单独做 Tool Executor

推荐回答：

- 早期业务层直接调工具很快会堆出大量 if-else 和兼容逻辑。
- Tool Executor 的价值在于把注册、路由、执行编排、沙盒、权限和结果协议放在同一层，业务只关心“我想调用什么工具”。

### 8.4 为什么要做 `core`

推荐回答：

- LeetCode 抓题、归一化、提交本质上是平台接入逻辑，不应该写死在 Agent 编排里。
- 拆出来之后，CLI、Web、benchmark、multi-agent、single-agent 都可以复用同一套能力。

### 8.5 为什么要做日志和 benchmark

推荐回答：

- 这类项目如果没有日志和评测，很容易停留在“好像能跑”的阶段。
- 我希望它是可复盘、可对比、可回放的系统，而不是一次性 Demo。

## 9. 这段项目最值得强调的能力

你在面试里最应该强调的，不是“我调用了大模型”，而是下面这些工程能力：

- 你能把一个最初混杂的 Agent Demo 逐步拆成有边界的系统。
- 你能识别出协议、工具、执行安全、日志、评测这些真正决定系统质量的环节。
- 你不是只写 happy path，而是会针对超时、截断、上下文爆炸、失败样例、沙盒退化这些问题做系统性治理。
- 你能基于 `git` 历史讲清楚“为什么要改”和“为什么这样选型”。

## 10. 不建议在简历里怎么写

不建议写成：

- “调用 OpenAI / Ollama API 做题”
- “实现了一个 AI 刷题网站”
- “使用多智能体提升算法题通过率”

这些表述的问题是：

- 太泛，不能体现工程深度。
- 容易被追问后暴露没有讲清系统边界。
- “提升通过率”如果没有稳定实验数据支撑，会让表述显得虚。

## 11. 最后的建议

如果你准备把这个项目放到实习简历里，建议你主打的关键词是：

- `LLM Agent Engineering`
- `Tool Calling / ReAct Runtime`
- `Sandboxed Code Execution`
- `LeetCode Data Integration`
- `Protocol Design`
- `Observability and Benchmarking`

这几个词比“多智能体刷题”更能体现你的工程含量，也更容易引导面试官往你擅长的方向追问。
