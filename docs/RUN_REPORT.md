# Run Report

## Environment

- Date: 2026-03-10
- Python: 3.13.3
- Virtualenv: `.venv`
- Installed with: `pip install -e '.[dev]'`

## Test Validation

Command:

```bash
pytest -q
```

Result:

- `3 passed`

## Stub Backend End-to-End

Command:

```bash
leetcode-ma run-all --problems-dir examples/problems --backend stub
```

Result:

- `binary-search`: `4/4`
- `two-sum`: `4/4`
- `valid-parentheses`: `5/5`
- Total failed problems: `0`

Artifacts generated:

- `outputs/binary-search/20260310_223717_binary-search/`
- `outputs/two-sum/20260310_223717_two-sum/`
- `outputs/valid-parentheses/20260310_223717_valid-parentheses/`

## OpenAI-Compatible (Qwen) Validation

Preparation:

- Copied env file from `/home/amax01/lingchen/xjtu_rag/.env` to project `.env`.
- Variables detected and used:
  - `LLM_API_KEY`
  - `LLM_MODEL_ID`
  - `LLM_BASE_URL`

Command:

```bash
leetcode-ma run --problem examples/problems/valid_parentheses.json --backend openai
```

Observed model:

- `qwen3.5-plus`

Result (full OpenAI path):

- `valid-parentheses`: `5/5`
- Artifact:
  - `outputs/valid-parentheses/20260310_223951_valid-parentheses/`

Additional reliability check (OpenAI timeout fallback):

- Artifact:
  - `outputs/valid-parentheses/20260310_224507_valid-parentheses/`
- This run recorded timeout warnings and completed via automatic stub fallback.

## Reliability Enhancements Added During Validation

- Added API timeout control (`LMA_API_TIMEOUT_SECONDS`).
- Added API retry control (`LMA_API_MAX_RETRIES`).
- Added automatic stub fallback if OpenAI-compatible request fails or times out.
- Fallback warnings are persisted in `run_summary.json` for traceability.
