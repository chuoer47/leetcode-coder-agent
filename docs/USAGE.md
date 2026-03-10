# Usage

## Install

```bash
python -m pip install -e .
```

## Environment

Copy from template:

```bash
cp .env.example .env
```

Required for `openai` backend:

- `LLM_API_KEY`
- `LLM_MODEL_ID`
- `LLM_BASE_URL`

Optional safety setting:

- `LMA_API_TIMEOUT_SECONDS` (default `60`)
- `LMA_API_MAX_RETRIES` (default `1`)

## Commands

Run one problem:

```bash
leetcode-ma run --problem examples/problems/two_sum.json --backend stub
```

Run all problems in directory:

```bash
leetcode-ma run-all --problems-dir examples/problems --backend stub
```

Show recent runs:

```bash
leetcode-ma list-runs --limit 20
```

## Notes

- Use `--backend stub` first for deterministic local verification.
- Switch to `--backend openai` after confirming `.env` is valid.
