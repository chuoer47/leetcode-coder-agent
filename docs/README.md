# 仓库级文档导航 🗂️

这里存放的是 **整个仓库层面** 的文档。

如果你要看某个具体项目，请优先去它自己的目录：

- `src/<project>/README.md`
- `src/<project>/docs/`

## 1. 这些文档属于“仓库级”

- [SRC_MAP.md](SRC_MAP.md)
  - `src / docs / tests` 对照表
  - 适合快速定位代码、文档、测试入口
- [CAREER_PROJECT_GUIDE.md](CAREER_PROJECT_GUIDE.md)
  - 项目怎么写进简历
  - 面试时怎么讲技术栈、架构、演进与取舍
- [TECH_EVOLUTION_AND_CORE_IMPLEMENTATION.md](TECH_EVOLUTION_AND_CORE_IMPLEMENTATION.md)
  - 按 `git` 历史梳理技术变迁
  - 介绍各模块的核心设计与问题演进
- [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md)
  - 开发过程记录
  - 注意：这是历史日志，部分条目可能记录的是旧阶段路径或已移除方案

## 2. 这些文档不再放在这里

以前根级 `docs/` 下面放了很多项目级文档，例如：

- `docs/leetcode_multi_agent/*`
- `docs/mini_codex4lc/*`
- `docs/execution/*`

现在这些内容已经迁移到对应代码目录旁：

- `src/leetcode_multi_agent/docs/`
- `src/mini_codex4lc/docs/`
- `src/execution/docs/`
- 其他项目同理

这样做的目的是让 **代码、README、详细架构文档、协议文档** 保持同位，便于 GitHub 浏览与后续维护。

## 3. 推荐阅读顺序

1. 先看根目录 [README.md](../README.md)
2. 再看 [SRC_MAP.md](SRC_MAP.md)
3. 最后进入你关注的项目目录阅读 `src/<project>/README.md`
