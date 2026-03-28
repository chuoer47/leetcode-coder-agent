# leetcode_benchmark 架构说明

## 1. 角色定位

`leetcode_benchmark` 是仓库里的实验与评测层。

它不重新实现题目求解逻辑，而是消费：

- direct baseline 的运行结果
- `mini_codex4lc` 的运行结果

并在此基础上补齐提交、指标、报告和实验记录。

## 2. 核心模块

### 2.1 实验编排

- `suite.py`
- 负责：
  - 题目枚举
  - mode 分流（baseline / agent）
  - probe 提交检查
  - 单题与批量运行

### 2.2 baseline 执行

- `baseline_runner.py`
- 负责 one-shot 直出代码、本地评测和产物落盘。

### 2.3 在线提交层

- `submission.py`
- 负责：
  - 节流等待
  - 随机抖动
  - 轮询状态
  - LeetCode 在线结果标准化

### 2.4 指标抽取层

- `metrics.py`
- 从运行目录、日志与提交结果中提取统一指标。

### 2.5 报告层

- `report.py`
- 把逐题记录汇总成 Markdown 报告。

### 2.6 配置层

- `config.py`
- 统一管理实验参数、baseline 强化配置、提交流控配置。

## 3. 数据流

### 3.1 baseline 路径

1. 读取题目。
2. 调用 baseline 生成代码。
3. 跑本地样例。
4. 发起在线提交并轮询。
5. 抽取指标。
6. 写入记录与报告。

### 3.2 agent 路径

1. 调用 `mini_codex4lc` 完成单题运行。
2. 读取 agent 产物目录。
3. 如需要，补充在线提交结果。
4. 抽取统一指标。
5. 写入记录与报告。

## 4. 指标口径设计

当前指标分三层：

- 本地评测层
  - 是否通过、耗时、失败用例摘要。
- 在线评测层
  - 是否通过、运行时间、内存、状态消息。
- LLM / Agent 行为层
  - token 消耗、step 数、工具调用统计、风险指标。

这样可以把“模型本身能力”和“Agent 系统增益”拆开看。

## 5. 与其他项目的边界

- `mini_codex4lc`
  - 负责单题求解闭环。
- `leetcode_core`
  - 负责具体的 LeetCode 提交 HTTP 细节。
- `activity_log`
  - 负责实验事件记录。
- `leetcode_benchmark`
  - 只做实验编排、指标沉淀和报告输出。

## 6. 当前设计原则

- 指标定义要稳定，避免报告口径频繁变化。
- baseline 与 agent 尽量共享同一套在线评测流程。
- 报告生成和运行逻辑解耦，便于后续重算指标或重渲染报告。

## 7. 后续可扩展方向

- 增加更多按题型、难度、来源的切片分析。
- 支持多模型、多配置 profile 的实验矩阵。
- 支持把结果导出为 CSV / SQLite / Parquet 以做进一步统计分析。
