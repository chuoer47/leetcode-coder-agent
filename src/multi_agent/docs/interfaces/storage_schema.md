# 存储结构（SQLite）

存储实现在 `src/multi_agent/io/storage.py` 的 `SQLiteStorage` 类中。

## runs

- `run_id`：运行唯一标识
- `slug` / `title`
- `backend` / `model`
- `solver_passed` / `final_passed`
- `solver_pass_count` / `final_pass_count`
- `total_tests`
- `output_dir`
- `created_at`

## notes

- `run_id`
- `slug`
- `markdown_path`
- `created_at`

## scorecards

- `run_id`
- `slug`
- `solver_id`
- `is_winner`
- `correctness` / `efficiency` / `robustness` / `readability` / `total`
- `vote_total`
- `pass_count` / `total_tests`
- `created_at`

## memories

- `slug` / `title`
- `keywords`（JSON）
- `template_card`
- `reflection`
- `mistake_patterns`（JSON）
- `trigger_signals`（JSON）
- `code_snippet`
- `created_at`

常用查询方法（`SQLiteStorage` 类）：

- `record_run()` — 写入运行记录
- `list_recent_runs(limit)` — 查询最近运行
- `record_scorecard()` — 写入评分卡
- `list_score_trend(limit)` — 查询胜者评分趋势
- `add_memory()` — 写入记忆
- `retrieve_memories(query_text, top_k)` — 检索记忆（关键词匹配）
