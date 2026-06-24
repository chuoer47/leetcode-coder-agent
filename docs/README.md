# 仓库级文档导航 🗂️

这里存放的是 **整个仓库层面** 的文档。

如果你要看某个具体项目，请优先去它自己的目录：

- `src/<project>/README.md`
- `src/<project>/docs/`

## 1. 这些文档属于"仓库级"

- [SRC_MAP.md](SRC_MAP.md)
  - `src / docs / tests` 对照表
  - 适合快速定位代码、文档、测试入口
- [CAREER_PROJECT_GUIDE.md](CAREER_PROJECT_GUIDE.md)
  - 项目怎么写进简历
  - 面试时怎么讲技术栈、架构、演进与取舍
- [TECH_EVOLUTION_AND_CORE_IMPLEMENTATION.md](TECH_EVOLUTION_AND_CORE_IMPLEMENTATION.md)
  - 按 `git` 历史梳理技术变迁
  - 介绍各模块的核心设计与问题演进

## 2. 推荐阅读顺序

1. 先看根目录 [README.md](../README.md)
2. 再看 [SRC_MAP.md](SRC_MAP.md)
3. 最后进入你关注的项目目录阅读 `src/<project>/README.md`

## 3. 当前技术栈概览

| 层次 | 技术选型 |
|------|---------|
| 语言 | Python 3.13、Conda 环境 |
| 数据模型 | Pydantic v2 BaseModel |
| 日志 | structlog + JSONL + SQLite |
| Web UI | Streamlit |
| 模型接入 | OpenAI 兼容 API（DashScope / Ollama） |
| Agent 架构 | 多 Agent 协作 + 单 Agent ReAct loop |
| 执行安全 | nsjail / process 后端 + degrade 策略 |
| 测试 | Pytest + conftest fixtures + parametrize |
