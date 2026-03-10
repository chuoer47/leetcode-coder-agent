# leetcode-multi-agent

A runnable multi-agent LeetCode practice project for learning agent engineering.

## What It Does

- Uses three agents in one pipeline:
  - `SolverAgent`: proposes algorithm and Python code.
  - `ReviewerAgent`: critiques and optionally revises code.
  - `NoteWriterAgent`: writes template notes and reflection.
- Executes generated code against local test cases.
- Stores run results to SQLite and writes artifacts to `outputs/`.
- Supports:
  - `stub` backend: deterministic, no API dependency.
  - `openai` backend: OpenAI-compatible APIs (including Qwen compatible endpoint).
  - automatic fallback: if `openai` call fails, pipeline falls back to `stub` agent outputs and still completes.

## Quick Start

1. Create env file.

```bash
cp .env.example .env
```

2. Install package.

```bash
python -m pip install -e .
```

3. Run one sample problem.

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend stub
```

4. Run all samples.

```bash
leetcode-ma run-all --problems-dir examples/problems --backend stub
```

## OpenAI-Compatible (Qwen) Mode

If you already have a `.env` file with:

- `LLM_API_KEY`
- `LLM_MODEL_ID`
- `LLM_BASE_URL`

then run:

```bash
leetcode-ma run --problem examples/problems/valid_parentheses.json --backend openai
```

## Artifacts

For each run:

- `solution.py`
- `solver.json`
- `review.json`
- `run_summary.json`
- `note.md`

Stored in:

- `outputs/<problem_slug>/<run_id>/`

## Documentation

- `docs/ARCHITECTURE.md`
- `docs/USAGE.md`
- `docs/DEVELOPMENT_LOG.md`
- `docs/RUN_REPORT.md`
