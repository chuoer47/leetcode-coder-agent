# leetcode_multi_agent 架构说明

## 1. 角色定位

`leetcode_multi_agent` 负责多 Agent 刷题主流程。

它回答的是：

- 题目如何被多个角色分工处理？
- 候选解如何被复审、复测、评分、选优？
- 运行数据如何沉淀为记忆、笔记和历史记录？

它不负责底层执行、站点抓取或工具路由，这些由独立项目提供。

## 2. 主要角色

### 2.1 Solver

- 负责从题目生成候选思路与代码。
- 可按 profile 生成多个风格不同的候选。

### 2.2 Reviewer

- 负责从正确性、复杂度、边界条件角度审查候选。
- 会提出复测方向与修复意见。

### 2.3 TestAgent

- 负责生成测试脚本或测试请求。
- 通过执行层产出更强的扩展测试。

### 2.4 ScoreAgent

- 结合题目上下文、测试结果、复杂度与实现质量做评分。
- 与规则评分一起融合，避免纯硬编码评分过于僵化。

### 2.5 NoteWriter

- 负责输出模板化总结、复盘和经验笔记。

## 3. 核心模块

### 3.1 编排层

- `orchestrator.py`
- 负责组织整条运行主链：
  - 读取题目
  - 初始化上下文
  - 调用 Solver
  - 执行样例
  - 触发 Reviewer / TestAgent 闭环
  - 评分与选优
  - 落盘与记忆沉淀

### 3.2 Agent 实现层

- `agents/`
- 每个 Agent 保持单一职责，避免把所有逻辑挤进编排器。

### 3.3 协议层

- `protocols/`
- 负责：
  - 解析 Agent 输出
  - 做协议校验
  - 管理版本兼容策略

### 3.4 业务支撑层

- `scoring.py`
- `storage.py`
- `prompts/`
- `model/`
- `aop/`
- `errors/`

这些模块共同支撑多 Agent 主链路，但不直接承担外部系统交互。

## 4. 主流程

标准运行过程：

1. 读取题目并初始化 `run_id`、日志、存储上下文。
2. 可选检索历史记忆。
3. 多个 Solver 生成候选。
4. 调用执行层跑基础样例。
5. Reviewer 审查候选，决定是否需要更强测试。
6. TestAgent 生成测试脚本或测试请求。
7. 执行层运行测试脚本、生成扩展测试并回灌结果。
8. Reviewer 复审。
9. ScoreAgent + 规则评分融合。
10. 选出最优候选并落盘。
11. NoteWriter 输出复盘与模板总结。

## 5. 数据协议设计

`leetcode_multi_agent` 当前强调“协议显式化”：

- dataclass 统一放在 `model/`
- 协议错误统一放在 `errors/` 与 `protocols/errors.py`
- 重要协议写入 `docs/interfaces/`

这样做的目标是降低：

- Agent 之间的隐式耦合
- 字段漂移
- 上下游随意新增字段导致的不可维护性

## 6. 与其他项目的边界

- `execution`
  - 提供代码运行、测试脚本执行、对拍。
- `tool_executor`
  - 提供工具注册、路由与调用统一入口。
- `leetcode_core`
  - 提供 LeetCode 拉题、归一化、提交。
- `activity_log`
  - 提供统一日志能力。

依赖方向应始终保持：

- `leetcode_multi_agent -> tool_executor`
- `tool_executor -> execution`
- `tool_executor -> leetcode_core`
- `leetcode_multi_agent -> activity_log`

不应反向依赖回多 Agent 编排层。

## 7. 设计重点

### 7.1 Reviewer / TestAgent 闭环

这是当前多 Agent 体系的关键增强点。

核心思想：

- Reviewer 不直接生成所有测试数据。
- Reviewer 负责提出“该测什么”。
- TestAgent 负责把需求转成脚本与样例。
- 执行层给出真实结果后，再交由 Reviewer 做复审。

### 7.2 评分融合

单靠硬编码评分不够鲁棒，因此系统同时保留：

- 规则评分
- ScoreAgent 评分
- 融合策略

### 7.3 上下文压缩

扩展测试和复审很容易把上下文撑爆，因此当前主流程只保留：

- 汇总统计
- top-k 失败样例摘要
- 必要错误类型与错误消息

而不是把完整执行结果原样塞回模型。

## 8. 当前局限

- 多 Agent 协议开销大于单 Agent 系统。
- 角色越多，Prompt 和协议维护成本越高。
- 在一些题目上，多 Agent 未必天然优于单 ReAct Agent。

因此这个项目更适合作为“多 Agent 协作架构实验场”，而不是唯一的求解形态。

## 9. 相关文档

- [USAGE.md](USAGE.md)
- [ENV.md](ENV.md)
- [PROMPTS.md](PROMPTS.md)
- [interfaces/README.md](interfaces/README.md)
