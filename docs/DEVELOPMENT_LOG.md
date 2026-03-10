# Development Log

## 2026-03-10

### Stage 1 - Project Bootstrap

- Created project structure for:
  - source modules
  - sample problems
  - tests
  - docs
  - outputs/data directories
- Added package metadata (`pyproject.toml`) and env template.
- Defined documentation skeleton:
  - architecture
  - usage
  - development log

### Stage 2 - Implementation Plan

- Implement core workflow with 3 agents:
  - `SolverAgent`
  - `ReviewerAgent`
  - `NoteWriterAgent`
- Implement runtime components:
  - OpenAI-compatible backend
  - deterministic stub backend
  - subprocess-based code runner
  - SQLite persistence
  - CLI entrypoint
- Add sample algorithm problems and run end-to-end validation.

### Stage 3 - Core Implementation

- Added package + runtime files:
  - `src/leetcode_multi_agent/config.py`
  - `src/leetcode_multi_agent/models.py`
  - `src/leetcode_multi_agent/llm.py`
  - `src/leetcode_multi_agent/prompts.py`
  - `src/leetcode_multi_agent/orchestrator.py`
  - `src/leetcode_multi_agent/storage.py`
  - `src/leetcode_multi_agent/cli.py`
- Added agents:
  - `src/leetcode_multi_agent/agents/solver.py`
  - `src/leetcode_multi_agent/agents/reviewer.py`
  - `src/leetcode_multi_agent/agents/note_writer.py`
- Added tool layer:
  - `src/leetcode_multi_agent/tools/code_runner.py`

### Stage 4 - Samples + Tests

- Added 3 sample LeetCode-style problems:
  - `examples/problems/two_sum.json`
  - `examples/problems/valid_parentheses.json`
  - `examples/problems/binary_search.json`
- Added tests:
  - `tests/test_code_runner.py`
  - `tests/test_orchestrator_stub.py`

### Stage 5 - Debugging Notes

- Initial failure:
  - `two_sum` sample had multiple valid answers in one case, causing false negative.
  - Fixed by replacing that case with a unique-solution input.
- Improved compatibility:
  - Added API timeout and retry controls in config and backend:
    - `LMA_API_TIMEOUT_SECONDS`
    - `LMA_API_MAX_RETRIES`
- Added resilience:
  - When `openai` backend errors or times out, orchestrator now falls back to stub agents and still completes run.
  - Fallback reasons are persisted to `run_summary.json` warnings.
- Minor cleanup:
  - switched SQLite timestamps to timezone-aware UTC format.

### Stage 6 - Validation Commands

- Environment setup:
  - `python3 -m venv .venv`
  - `pip install -e '.[dev]'`
- Tests:
  - `pytest -q` -> `3 passed`
- Stub end-to-end:
  - `leetcode-ma run-all --problems-dir examples/problems --backend stub`
  - Result: `3/3` problems fully passed.
- OpenAI-compatible (Qwen) validation:
  - `.env` copied from `/home/amax01/lingchen/xjtu_rag/.env`
  - `leetcode-ma run --problem examples/problems/valid_parentheses.json --backend openai`
  - Result: passed (`5/5`) with model `qwen3.5-plus`.
  - Extra resilience run confirmed timeout fallback behavior and warning persistence.
