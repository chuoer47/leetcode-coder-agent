# activity_log 架构说明

## 1. 角色定位

`activity_log` 是仓库级共享基础设施，目标是把“事件日志”从业务代码里抽离出来，形成统一、轻量、可复用的记录层。

它解决的是“如何记录”，而不是“记录什么业务逻辑”。

## 2. 核心分层

### 2.1 应用日志层

- `setup_application_logger`
- 负责控制台输出与滚动文件输出。
- 面向开发调试与进程观察。

### 2.2 结构化事件层

- `EventLogger`
- 负责生成统一事件包络：
  - `schema_version`
  - `ts`
  - `level`
  - `event`
  - 以及可选的 `run_id / slug / component`
- 提供：
  - `event(...)`
  - `bind(...)`
  - `span(...)`

### 2.3 落盘后端层

- `JsonlWriter`
  - 面向单次运行的顺序审计。
- `SQLiteEventStore`
  - 面向跨运行的查询和统计。

### 2.4 文本快照安全层

- `sanitize_text_snapshot`
- 解决 Prompt、模型输出、代码内容直接落盘可能过长或过敏感的问题。
- 当前模式：
  - `off`
  - `hash`
  - `preview`

## 3. 数据流

标准流程：

1. 上层项目初始化应用日志器。
2. 上层根据 `run_id / slug / component` 创建 `EventLogger`。
3. 运行过程中调用 `event(...)` 或 `span(...)`。
4. 事件同时流向：
   - 控制台/文件日志
   - JSONL 文件
   - SQLite 事件库
5. 后续分析工具按事件字段回放运行过程。

## 4. 设计取舍

### 4.1 为什么不用重量级日志系统

这个仓库的核心运行大多是本地 CLI、Web、实验脚本和小型服务，不需要引入 ELK、ClickHouse 或消息队列。

SQLite + JSONL 的组合已经足够覆盖：

- 开发调试
- 单运行回放
- 小规模统计
- benchmark 审计

### 4.2 为什么要有 `span`

很多链路都需要成对记录：

- LLM 调用
- 工具调用
- 提交轮询
- 沙盒运行

`span` 可以把耗时和异常处理统一起来，避免每个项目重复写样板代码。

## 5. 与其他项目的关系

- `leetcode_multi_agent`
  - 记录多 Agent 生命周期和协议事件。
- `mini_codex4lc`
  - 记录 ReAct 轨迹、工具调用、风险指标。
- `execution`
  - 记录沙盒与执行事件。
- `leetcode_core`
  - 记录拉题、归一化、提交、状态查询事件。
- `leetcode_benchmark`
  - 记录实验、报告、提交节流事件。
- `leetcode_ma_webui`
  - 记录接口请求与运行入口。

## 6. 扩展点

后续如果要扩展，优先沿这几个方向做：

- 新增事件字段，但保持 `schema_version` 兼容策略清晰。
- 增加更细粒度的查询接口，而不是让业务代码直接查 SQLite。
- 扩展新的落盘后端时，保持 `EventLogger` 这一层接口不变。

## 7. 风险边界

- `activity_log` 不负责业务语义校验。
- `activity_log` 不负责高吞吐日志聚合。
- `activity_log` 只保证本仓库内“轻量、稳定、可回放”的日志能力。
