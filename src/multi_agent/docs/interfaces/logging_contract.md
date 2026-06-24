# 日志协议（v1）

## 1. 目标

统一运行期日志字段，保证可按 `run_id` 回放问题链路。

## 2. 实现位置

- 日志基础设施：`src/activity_log/event_logger.py`（EventLogger 类）、`src/activity_log/setup.py`（structlog 配置与工厂函数）
- 事件存储：`src/activity_log/sqlite_store.py`（SQLiteEventStore）
- 编排层接入：`src/multi_agent/orchestrator.py`

## 3. 日志类型

1. 进程日志：`data/multi_agent/logs/app.log`（滚动文件）
2. 运行日志：`outputs/<slug>/<run_id>/logs/run.jsonl`（结构化 JSONL）
3. 事件数据库：`data/multi_agent/logs/events.db`（SQLite）

## 4. 运行日志通用字段

```json
{
  "schema_version": "v1",
  "ts": "2026-03-11T06:57:35.073352+00:00",
  "level": "INFO",
  "event": "run.start",
  "run_id": "20260311_145735_073181_binary-search",
  "slug": "binary-search",
  "backend": "openai",
  "model": "qwen3-coder-next:latest",
  "llm_call_mode": "serial"
}
```

字段说明：

- `schema_version`：固定 `v1`。
- `event`：事件名，按 `domain.action(.phase)` 命名。
- `level`：`DEBUG/INFO/WARNING/ERROR`。
- `run_id` / `slug`：运行唯一标识与题目标识。
- `backend` / `model`：本次运行的 LLM 后端与模型。
- `llm_call_mode`：`serial` 或 `parallel`。

## 5. 可选扩展字段

- `candidate_id`：候选标识（如 `solver-baseline`）。
- `solver_profile`：候选 profile。
- `agent`：`solver/reviewer/test_agent/score_agent/note_writer/runner/storage/llm`。
- `round`：扩展测试轮次（从 1 开始）。
- `status`：`start/ok/error/skipped`。
- `duration_ms`：耗时（毫秒）。
- `pass_count` / `total_tests`：测试统计。
- `error_type` / `error_msg`：错误类型与错误信息。
- `reason`：分支决策原因。

## 6. 核心事件集（v1）

- `run.start` / `run.end`
- `rag.retrieve.start` / `rag.retrieve.end` / `rag.retrieve.result`
- `candidates.start` / `candidates.end`
- `candidate.start` / `candidate.end`
- `agent.solve.start/end`
- `agent.review.start/end`
- `agent.reviewer.test_request.start/end`
- `agent.test_agent.generate.start/end`
- `agent.reviewer.reassess.start/end`
- `agent.score.start/end` / `agent.score.result`
- `agent.note_writer.start/end`
- `test.exec.base.start/end/result`
- `test.exec.extended.start/end`
- `test.exec.revised_base.start/end`
- `test.exec.revised_extended.start/end`
- `test.round.start/end`
- `llm.request` / `llm.request.fallback` / `llm.response` / `llm.error` / `llm.parse_error`
- `storage.trend_snapshot.start/end`
- `artifacts.write.start/end`
- `storage.persist.start/end`
- `execution.run_solution.start/end`
- `execution.run_test_generator.start/end`
- `core.fetch_normalize.start/end`
- `core.submit.start/end`
- `core.submission_status.start/end`

## 7. 脱敏约束

- API Key、完整密钥信息禁止写入日志。
- Prompt 与模型响应按配置记录：
  - `off`：仅记录长度
  - `hash`：记录长度与 `sha256`
  - `preview`：记录截断预览（默认长度由 `MA_LOG_PREVIEW_CHARS` 控制）

## 8. SQLite 存储说明

- 数据表：`events`
- 关键字段：`ts/level/event/run_id/slug/component/payload_json`
- 典型用途：按 `run_id` 回放、按 `event` 过滤、按 `component` 检索跨项目活动。

## 9. 兼容策略

1. `v1` 仅允许新增可选字段。
2. 不允许删除或重命名已存在字段与事件名。
3. 不兼容变更必须升级到 `v2`。
