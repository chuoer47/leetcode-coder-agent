# 存储结构（SQLite）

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
