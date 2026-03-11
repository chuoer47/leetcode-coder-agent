# 开发日志

## 2026-03-10（第一阶段）

### 阶段目标

- 搭建可运行的最小多智能体刷题闭环。
- 支持 `Solver -> Reviewer -> NoteWriter` 串行流程。
- 支持本地样例执行、结果落盘、SQLite 记录。

### 完成内容

- 初始化项目结构：`src / examples / tests / docs / outputs / data`。
- 实现核心模块：配置、LLM 适配、编排器、执行器、存储、CLI。
- 增加 3 道示例题与基础测试。
- 完成 `stub` 与 `openai` 兼容链路验证。

## 2026-03-11（第二阶段）

### 阶段目标

- 完成并行多 Solver、投票选优、RAG 记忆检索、复盘评分体系。
- 文档与注释统一中文化。

### 完成内容

- 新增多候选求解 + 投票机制。
- 新增记忆检索与入库。
- 新增评分趋势查询。
- 文档重写为中文。

## 2026-03-11（第二阶段改进）

### 改造目标（按优先级）

1. 先做 `TestAgent + Reviewer/TestAgent` 闭环。
2. 再做 `ScoreAgent`。
3. 最后补接口文档并冻结协议版本 `v1`。
4. 增加“串行 LLM 调用”开关并默认启用。

### 本次改造完成内容

1. 闭环测试
- 新增 `TestAgent`（`generated_test_agent.py`）。
- Reviewer 新增：
  - 测试请求生成 `build_test_request`
  - 扩展测试复审 `reassess_with_extended_tests`
- 编排器接入 `Reviewer -> TestAgent -> Reviewer` 轮次流程。
- 产物新增：
  - 候选目录 `test_rounds.json`
  - 生成脚本 `gen_tests.py`
  - 生成数据 `generated_tests.jsonl`

2. 评分 Agent
- 新增 `ScoreAgent`（`score_agent.py`）。
- 新增规则分与 Agent 分融合策略：
  - `fuse_scorecard`
  - 置信度阈值回退
- 评分输入包含题目约束、基础/扩展通过率、风险、性能等上下文。

3. 串行 LLM 调用
- 新增配置 `LMA_SERIAL_LLM_CALLS`，默认 `1`（串行）。
- 支持 CLI 临时开启并行：`--llm-parallel`。
- 编排器在串行模式下按 profile 顺序执行，避免并发 LLM 调用。

4. 协议文档与版本冻结
- 新增 `docs/interfaces/` 全套接口文档。
- 固定协议版本：`v1`。
- `run_summary.json` 增加 `schema_version` 与 `llm_call_mode`。

### 验证结论

- 测试：`python -m pytest -q` 通过。
- `stub` 端到端：`run-all` 通过。
- `openai` 兼容链路：可运行，超时时按回退策略完成。
