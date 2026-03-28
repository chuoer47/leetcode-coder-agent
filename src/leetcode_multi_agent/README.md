# leetcode_multi_agent 🤝

`leetcode_multi_agent` 是仓库里的多 Agent 主业务项目。

它把 LeetCode 单题求解拆成多个协作角色，例如：

- Solver
- Reviewer
- TestAgent
- ScoreAgent
- NoteWriter

并围绕这些角色组织样例运行、扩展测试、评分、记忆检索和结果落盘。

## 这个项目负责什么

- 多 Agent 编排主流程。
- 候选解生成与复审。
- Reviewer / TestAgent 闭环。
- 评分融合与结果选优。
- 记忆检索与笔记沉淀。
- 运行产物、数据库记录、结构化日志。

## 运行方式

单题：

```bash
leetcode-ma --env-file .env.leetcode_multi_agent run --problem examples/problems/two_sum.json --backend openai
```

批量：

```bash
leetcode-ma --env-file .env.leetcode_multi_agent run-all --problems-dir examples/problems --backend openai
```

拉取 LeetCode 题目：

```bash
leetcode-ma --env-file .env.leetcode_multi_agent fetch-leetcode --url https://leetcode.cn/problems/two-sum/description/
```

## 关键模块

- `orchestrator.py`
  - 主流程编排。
- `agents/`
  - 各 Agent 实现。
- `protocols/`
  - Agent 协议解析与版本管理。
- `scoring.py`
  - 规则评分与融合。
- `storage.py`
  - 业务数据库与持久化。
- `model/`
  - 统一业务模型。
- `prompts/`
  - 中文提示词与配置。
- `aop/`
  - 轻量拦截层。
- `errors/`
  - 自定义异常。

## 文档导航

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
  - 多 Agent 流程、模块边界与依赖方向。
- [docs/USAGE.md](docs/USAGE.md)
  - 环境、命令、运行方式。
- [docs/ENV.md](docs/ENV.md)
  - `LMA_*` 环境变量说明。
- [docs/PROMPTS.md](docs/PROMPTS.md)
  - 提示词组织与加载方式。
- [docs/interfaces/README.md](docs/interfaces/README.md)
  - 协议、评分、存储、日志等接口文档导航。

## 外部依赖边界

下面这些能力由其他项目提供，本项目只负责调用：

- LeetCode 拉题 / 竞赛 / 提交：[../leetcode_core/README.md](../leetcode_core/README.md)
- 执行与沙盒：[../execution/README.md](../execution/README.md)
- 工具注册与路由：[../tool_executor/README.md](../tool_executor/README.md)
- 通用日志：[../activity_log/README.md](../activity_log/README.md)

## 测试

- `tests/leetcode_multi_agent/`
- `tests/pipeline/`
- `tests/contracts/`

如果你要改的是“多 Agent 协作策略”，就在这里改；如果你改的是“执行能力、工具系统、LeetCode 站点适配”，应该去对应基础项目。
