# 日志协议（v1）

## 1. 目标

统一运行期日志字段，保证可按 `run_id` 回放问题链路。

## 2. 日志类型

1. 进程日志：`data/logs/app.log`（滚动文件）
2. 运行日志：`outputs/<slug>/<run_id>/logs/run.jsonl`（结构化 JSONL）

## 3. 运行日志通用字段

```json
{
  "schema_version": "v1",
  "ts": "2026-03-11T06:57:35.073352+00:00",
  "level": "INFO",
  "event": "run.start",
  "run_id": "20260311_145735_073181_binary-search",
  "slug": "binary-search",
  "backend": "openai",
  "model": "qwen3.5-plus",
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

## 4. 可选扩展字段

- `candidate_id`：候选标识（如 `solver-baseline`）。
- `solver_profile`：候选 profile。
- `agent`：`solver/reviewer/test_agent/score_agent/note_writer/runner/storage/llm`。
- `round`：扩展测试轮次（从 1 开始）。
- `status`：`start/ok/error/skipped`。
- `duration_ms`：耗时（毫秒）。
- `pass_count` / `total_tests`：测试统计。
- `error_type` / `error_msg`：错误类型与错误信息。
- `reason`：回退或分支决策原因。

## 5. 核心事件集（v1）

- `run.start` / `run.end`
- `rag.retrieve.start` / `rag.retrieve.end` / `rag.retrieve.result`
- `candidates.start` / `candidates.end`
- `candidate.start` / `candidate.end` / `candidate.error`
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
- `fallback.stub.used`
- `llm.request` / `llm.request.fallback` / `llm.response` / `llm.error` / `llm.parse_error`
- `storage.trend_snapshot.start/end`
- `artifacts.write.start/end`
- `storage.persist.start/end`

## 6. 脱敏约束

- API Key、完整密钥信息禁止写入日志。
- Prompt 与模型响应按配置记录：
  - `off`：仅记录长度
  - `hash`：记录长度与 `sha256`
  - `preview`：记录截断预览（默认长度由 `LMA_LOG_PREVIEW_CHARS` 控制）

## 7. 兼容策略

1. `v1` 仅允许新增可选字段。
2. 不允许删除或重命名已存在字段与事件名。
3. 不兼容变更必须升级到 `v2`。
