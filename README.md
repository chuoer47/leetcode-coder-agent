# LeetCode Agent Lab 🧠

一个围绕 **LeetCode 刷题、Agent 协作、工具调用、执行沙盒、在线提交与对比实验** 搭建的工程化仓库。

这个仓库现在按 **“同仓多项目 + 共享基础设施层”** 组织：

- 每个独立项目都在 `src/<project>/` 下维护自己的 `README.md`
- 每个独立项目都在 `src/<project>/docs/` 下维护详细设计与协议文档
- 根目录 `docs/` 只保留仓库级文档，不再承载某个具体项目的实现说明

## ✨ 仓库里有什么

| 项目 | 作用 | 入口文档 |
| --- | --- | --- |
| `src/leetcode_multi_agent/` | 多 Agent 主业务：Solver / Reviewer / TestAgent / ScoreAgent / NoteWriter | [README](src/leetcode_multi_agent/README.md) |
| `src/mini_codex4lc/` | 单 ReAct Agent：工具调用、局部自修复、在线提交闭环 | [README](src/mini_codex4lc/README.md) |
| `src/leetcode_core/` | LeetCode 拉题、归一化、竞赛抓取、提交 | [README](src/leetcode_core/README.md) |
| `src/execution/` | 代码执行、沙盒、对拍、shell 工具、workspace 工具 | [README](src/execution/README.md) |
| `src/tool_executor/` | 工具注册、路由、执行编排、模板检索子代理接入 | [README](src/tool_executor/README.md) |
| `src/activity_log/` | 结构化日志、JSONL、SQLite 事件存储 | [README](src/activity_log/README.md) |
| `src/leetcode_benchmark/` | baseline / agent 单题与批量实验、指标与报告 | [README](src/leetcode_benchmark/README.md) |
| `src/leetcode_ma_webui/` | 统一 Web 工作台：运行、提交、baseline、benchmark | [README](src/leetcode_ma_webui/README.md) |

## 🧭 推荐阅读顺序

1. 先看本文件 `README.md`
2. 再看仓库级导航 [docs/README.md](docs/README.md)
3. 再看映射表 [docs/SRC_MAP.md](docs/SRC_MAP.md)
4. 然后进入你真正要修改的项目目录，阅读对应 `src/<project>/README.md`

## 🚀 快速开始

### 1. 创建 Conda 环境

```bash
eval "$(/home/amax01/miniconda3/bin/conda shell.bash hook)"
conda create -y -n leetcode-ma python=3.13 pip
conda activate leetcode-ma
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pip install -e '.[dev]'
```

### 2. 准备环境文件

```bash
cp .env.leetcode_multi_agent.example .env.leetcode_multi_agent
cp .env.mini_codex4lc.example .env.mini_codex4lc
```

如果使用本地 Ollama（OpenAI 兼容接口），常见配置是：

- `LLM_API_KEY=ollama`
- `LLM_BASE_URL=http://localhost:11434/v1`
- `LLM_MODEL_ID=qwen3-coder-next:latest`

### 3. 跑多 Agent 单题

```bash
leetcode-ma --env-file .env.leetcode_multi_agent run --problem examples/problems/two_sum.json --backend openai
```

### 4. 跑单 ReAct Agent 单题

```bash
leetcode-ma-mini --env-file .env.mini_codex4lc run --problem examples/problems/two_sum.json --backend openai
```

### 5. 启动统一 Web 工作台

```bash
leetcode-ma-web --host 127.0.0.1 --port 17890
```

### 6. 做单题 baseline / benchmark

- baseline-only：进入 Web 的“单题 Baseline”区域，或走 `POST /api/baseline`
- baseline vs agent：进入 Web 的“单题 Benchmark”区域，或走 `POST /api/benchmark`

## 🏗️ 当前设计原则

- **代码与文档同位**：项目说明写在项目目录里，不再放在根级 `docs/<project>/`
- **共享基础设施解耦**：`execution`、`tool_executor`、`activity_log`、`leetcode_core` 都是独立层
- **失败显式暴露**：不保留 stub 降级路径，异常直接抛出并记录
- **Web 统一收口**：Web 层不再维护多套割裂页面，而是统一工作台 + 兼容旧入口
- **文档可导航**：每个项目 `README.md` 都必须回答“这是什么、怎么用、看哪些文档”

## 📚 仓库级文档

这些文档描述的是整个仓库，而不是某一个具体项目：

- [docs/README.md](docs/README.md)：仓库级文档导航
- [docs/SRC_MAP.md](docs/SRC_MAP.md)：`src / docs / tests` 对应关系
- [docs/CAREER_PROJECT_GUIDE.md](docs/CAREER_PROJECT_GUIDE.md)：项目包装、简历表达、面试讲法
- [docs/TECH_EVOLUTION_AND_CORE_IMPLEMENTATION.md](docs/TECH_EVOLUTION_AND_CORE_IMPLEMENTATION.md)：技术演进与核心实现梳理
- [docs/DEVELOPMENT_LOG.md](docs/DEVELOPMENT_LOG.md)：开发历史记录

## 🧪 常用检查命令

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/webui
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/mini_codex4lc
/home/amax01/miniconda3/envs/leetcode-ma/bin/python -m pytest -q tests/pipeline
```

## 📦 仓库资源

- `templates/`：算法模板库，供模板检索工具只读探索
- `examples/problems/`：本地示例题
- `data/`：缓存、日志、实验记录
- `outputs/`：运行产物、解题代码、在线提交结果
