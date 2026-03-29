# LeetCode Agent Lab 🧠

一个围绕 **LeetCode 刷题、Agent 协作、工具调用、执行沙盒、在线提交与对比实验** 搭建的工程化仓库。

这个仓库现在按 **“同仓多项目 + 共享基础设施层”** 组织：

- 每个独立项目都在 `src/<project>/` 下维护自己的 `README.md`
- 每个独立项目都在 `src/<project>/docs/` 下维护详细设计与协议文档
- 根目录 `docs/` 只保留仓库级文档，不再承载某个具体项目的实现说明

## 💗 前言

刷完`Hello-agent`教程项目后，我直接被深深震撼到。这个教程全程从零手搓实现 agent，思路清晰且内容硬核，只可惜我自身能力和时间都有限，没办法复刻这种从零搭建的完整操作。项目仓库里有 codex 做了大量辅助，不少代码都是 Vibe coding 的成果。

我之所以想开发算法 agent，核心原因是不想只停留在 “调用 API、调参试模型” 的表层操作，而是希望从零搭建一套完整流程，比如工具模块、记忆模块（最终还是没能实现）、RAG / 知识库（后续也放弃了 RAG）、代码本地运行以及模型评测等。在后续实践中，我还尝试了不同的 agent 架构，做了 web 可视化应用，也开发了基于 bash 的工具。

这个项目前前后后拖了 20 天，但实际投入的有效时间远不到 20 天。大部分代码都是由 AI agent 辅助编写的，很多细节我只是大致过了一遍。毕竟这是我的第一个 agent 项目，我也不追求完美效果，能完整走完一套开发流程就已经很满足了。不过这个仓库，我个人还是特别推荐刚刷完同类教程的小伙伴参考✅。里面有我最后整理的文档（由 AI 辅助撰写，质量很不错），代码架构也是我自己构思的 —— 虽然亲手落地编写的代码不多，但我对框架设计和各类问题的思考都比较深入。

开发过程中也踩了不少坑、做了多次迭代：比如日志模块，一开始我完全没考虑到，直到调试时发现只靠断点排查效率极低，才后知后觉补上；工具模块最初构想得很简单，后来参考了市面上成熟的方案，逐步完善了沙盒代码执行、程序对拍和资源管理功能；就连 agent 本身也经历了多版迭代，最初我以为只要设定几个思考步骤，按工作流让它解题就行，结果效果极差，之后才理解行业内普遍用单 react agent ＋ 任务编排的原因。

此外，我还做了 baseline 与自己 agent 的对比实验。一开始选择算法方向，只是为了先跑通项目闭环，并没有明确具体的评测基准，都是在摸索过程中慢慢确定的。**不过说实话，这次 agent 搭建并不算成功**😫：最终题目通过率和 baseline 持平，但预算大幅超支，耗时也比预期久了很多。

但无论如何，这个项目都让我收获满满🌟。未来我会深入钻研相关框架，继续开发其他 agent 应用，重点往垂直领域深耕。毕竟目前大家在 agent 的广度探索上思路都大同小异，只有扎进垂类项目、扎实做开发，才能真正摸清 agent 的潜力与边界。

最后,说一句,其实项目本身还可以和微调进行联动,我用自己的刷题代码微调了一个**个性化代码大模型**,开源在了[hugging face](https://huggingface.co/chuoer/qwen2.5-coder-7b-personal-style-lora)



## ✨ 仓库里有什么

| 项目 | 作用 | 入口文档 |
| --- | --- | --- |
| `src/multi_agent/` | 多 Agent 主业务：Solver / Reviewer / TestAgent / ScoreAgent / NoteWriter | [README](src/multi_agent/README.md) |
| `src/react_agent/` | 单 ReAct Agent：工具调用、局部自修复、在线提交闭环 | [README](src/react_agent/README.md) |
| `src/core/` | LeetCode 拉题、归一化、竞赛抓取、提交 | [README](src/core/README.md) |
| `src/execution/` | 代码执行、沙盒、对拍、shell 工具、workspace 工具 | [README](src/execution/README.md) |
| `src/tool_executor/` | 工具注册、路由、执行编排、模板检索子代理接入 | [README](src/tool_executor/README.md) |
| `src/activity_log/` | 结构化日志、JSONL、SQLite 事件存储 | [README](src/activity_log/README.md) |
| `src/benchmark/` | baseline / agent 单题与批量实验、指标与报告 | [README](src/benchmark/README.md) |
| `src/webui/` | 统一 Web 工作台：运行、提交、baseline、benchmark | [README](src/webui/README.md) |

## 🧭 推荐阅读顺序

1. 先看本文件 `README.md`
2. 再看仓库级导航 [docs/README.md](docs/README.md)
3. 再看映射表 [docs/SRC_MAP.md](docs/SRC_MAP.md)
4. 然后进入你真正要修改的项目目录，阅读对应 `src/<project>/README.md`

## 🚀 快速开始

### 1. 创建 Conda 环境

```bash
eval "$(/home/amax01/miniconda3/bin/conda shell.bash hook)"
conda create -y -n leetcode-coder-agent python=3.13 pip
conda activate leetcode-coder-agent
python -m pip install -e '.[dev]'
```

说明：

- GitHub 仓库目录推荐命名为 `leetcode-coder-agent`
- 推荐使用同名 conda 环境 `leetcode-coder-agent`
- CLI 命令保持不变，仍然是 `multi-agent`、`react-agent`、`webui`、`benchmark`

### 2. 准备环境文件

```bash
cp .env.multi_agent.example .env.multi_agent
cp .env.react_agent.example .env.react_agent
```

如果使用本地 Ollama（OpenAI 兼容接口），常见配置是：

- `LLM_API_KEY=ollama`
- `LLM_BASE_URL=http://localhost:11434/v1`
- `LLM_MODEL_ID=qwen3-coder-next:latest`

### 3. 跑多 Agent 单题

```bash
multi-agent --env-file .env.multi_agent run --problem examples/problems/two_sum.json --backend openai
```

### 4. 跑单 ReAct Agent 单题

```bash
react-agent --env-file .env.react_agent run --problem examples/problems/two_sum.json --backend openai
```

### 5. 启动统一 Web 工作台

```bash
webui --host 127.0.0.1 --port 17890
```

### 6. 做单题 baseline / benchmark

- baseline-only：进入 Web 的“单题 Baseline”区域，或走 `POST /api/baseline`
- baseline vs agent：进入 Web 的“单题 Benchmark”区域，或走 `POST /api/benchmark`

## 🏗️ 当前设计原则

- **代码与文档同位**：项目说明写在项目目录里，不再放在根级 `docs/<project>/`
- **共享基础设施解耦**：`execution`、`tool_executor`、`activity_log`、`core` 都是独立层
- **失败显式暴露**：不保留 stub 降级路径，异常直接抛出并记录
- **Web 统一收口**：Web 层不再维护多套割裂页面，而是统一工作台 + 兼容旧入口
- **文档可导航**：每个项目 `README.md` 都必须回答“这是什么、怎么用、看哪些文档”

## 🏷️ 版本里程碑

仓库已经为关键改造节点补充了 Git tag，便于回看演进历史与版本边界：

- `release-v1.0.0`：第一版可运行的多 Agent 主链路
- `pre-webui-submit` / `post-webui-submit`：Web UI 与 LeetCode 提交能力接入前后
- `pre-execution-sandbox` / `post-execution-sandbox`：`execution` 抽离与 `nsjail` 沙盒化前后
- `pre-tool-executor-v2` / `post-tool-executor-v2`：Tool Executor v2 全链路切换前后
- `pre-react-agent-mvp` / `post-react-agent-mvp`：单 ReAct Agent MVP 引入前后
- `pre-single-react-loop` / `post-single-react-loop`：从状态机切换到单 ReAct loop 前后
- `pre-workspace-flow` / `post-workspace-flow`：workspace 文件工作流切换前后
- `pre-template-library` / `post-template-library`：模板库与检索体系建设前后
- `milestone-benchmark-v2-mvp`：v2 benchmark 实验链路的阶段性里程碑
- `pre-repo-rename` / `post-repo-rename`：仓库整体改名前后

查看方式：

```bash
git tag --list
git show post-repo-rename
```

## 📚 仓库级文档

这些文档描述的是整个仓库，而不是某一个具体项目：

- [docs/README.md](docs/README.md)：仓库级文档导航
- [docs/SRC_MAP.md](docs/SRC_MAP.md)：`src / docs / tests` 对应关系
- [docs/CAREER_PROJECT_GUIDE.md](docs/CAREER_PROJECT_GUIDE.md)：项目包装、简历表达、面试讲法
- [docs/TECH_EVOLUTION_AND_CORE_IMPLEMENTATION.md](docs/TECH_EVOLUTION_AND_CORE_IMPLEMENTATION.md)：技术演进与核心实现梳理
- [docs/DEVELOPMENT_LOG.md](docs/DEVELOPMENT_LOG.md)：开发历史记录

## 🧪 常用检查命令

```bash
python -m pytest -q tests/webui
python -m pytest -q tests/react_agent
python -m pytest -q tests/pipeline
```

## 📦 仓库资源

- `templates/`：算法模板库，供模板检索工具只读探索
- `examples/problems/`：本地示例题
- `data/`：数据资产与运行期数据，具体规则见 [data/README.md](data/README.md)
- `outputs/`：运行产物、解题代码、在线提交结果
