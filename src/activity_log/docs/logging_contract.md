# activity_log 协议与存储契约

## 1. 核心对象

### EventLogger

- 统一事件写入入口：`event()`、`span()`。
- 可绑定公共字段：`bind(**fields)`。
- 可写入目标：
  - console/file（通过 structlog + `logging.Logger`）
  - per-run JSONL 文件（独立 stdlib logger）
  - SQLite（`SQLiteEventStore`）

### SQLiteEventStore

- 数据库：SQLite
- 表：`events`

字段定义：

- `id`：自增主键
- `schema_version`：协议版本
- `ts`：事件时间（ISO8601）
- `level`：日志级别
- `event`：事件名
- `run_id`：可选
- `slug`：可选
- `component`：可选
- `payload_json`：完整事件 JSON

索引：

- `idx_events_ts`
- `idx_events_event`
- `idx_events_run_id`
- `idx_events_component`

## 2. 配置项（由业务项目传入）

- `log_level`
- `log_format`
- `log_dir`
- `log_jsonl_per_run`
- `log_sqlite_enabled`
- `log_db_path`
- `log_max_bytes`
- `log_backup_count`

## 3. 典型事件

- `run.start / run.end`
- `llm.request / llm.response / llm.error`
- `execution.run_solution.start / end`
- `execution.run_test_generator.start / end`
- `core.fetch_normalize.start / end`
- `core.submit.start / end`
