# 文档总览

文档目录按 `src` 下的真实项目拆分，避免“一个文档目录对应多个代码项目”的混乱。

## 1. 项目级文档

- `docs/activity_log/`
  - 对应 `src/activity_log/`
  - 结构化日志、JSONL、SQLite 事件库。
- `docs/execution/`
  - 对应 `src/execution/`
  - 沙盒、代码执行、对拍、shell 工具。
  - 也包含模板探索工具协议。
- `docs/leetcode_core/`
  - 对应 `src/leetcode_core/`
  - 拉题、归一化、竞赛抓取、提交。
- `docs/leetcode_multi_agent/`
  - 对应 `src/leetcode_multi_agent/`
  - 多 Agent 编排、协议、使用方式。
- `docs/leetcode_ma_webui/`
  - 对应 `src/leetcode_ma_webui/`
  - 门户页和 `leetcode_multi_agent` Web 接口。
- `docs/mini_codex4lc/`
  - 对应 `src/mini_codex4lc/`
  - 单 Agent ReAct loop 运行时。
- `docs/leetcode_benchmark/`
  - 对应 `src/leetcode_benchmark/`
  - baseline / agent 统一实验流水线、指标与报告。
- `docs/mini_codex4lc_webui/`
  - 对应 `src/mini_codex4lc_webui/`
  - 单 Agent Web 页面与接口。
- `docs/tool_executor/`
  - 对应 `src/tool_executor/`
  - 工具注册、路由、执行编排协议。

## 2. 仓库级辅助文档

- `Intro.md`
  - 给新开发者和其他 AI 的总入口。
- `docs/CAREER_PROJECT_GUIDE.md`
  - 面向简历与面试的项目表达。
  - 重点是“怎么讲项目”，不是代码接口说明。
- `docs/TECH_EVOLUTION_AND_CORE_IMPLEMENTATION.md`
  - 基于 `git` 历史梳理项目技术演化、问题与选型。
  - 同时详细介绍各模块核心实现。
- `docs/SRC_MAP.md`
  - `src -> docs -> tests` 导航表。
- `docs/DEVELOPMENT_LOG.md`
  - 按阶段记录做过什么改造。
  - 运行与改造过程记录（含关键命令与结论）。

## 3. 阅读建议

1. 先看 `Intro.md`
2. 再看 `docs/SRC_MAP.md`
3. 最后进入具体项目目录

## 4. 说明

- 旧的共享边界说明已并入 `Intro.md` 与各项目 README。
- 文档若引用的代码目录、命令或路径与仓库不一致，应优先修正文档，而不是保留历史表述。
