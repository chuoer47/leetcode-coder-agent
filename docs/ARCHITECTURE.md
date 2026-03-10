# Architecture

## Goal

Build a minimal but complete multi-agent workflow for algorithm practice:

1. Solve a coding problem.
2. Execute and evaluate code locally.
3. Review and improve the solution.
4. Generate reusable template notes and reflection.
5. Persist outcomes for later analysis.

## Components

### 1) Orchestrator

`src/leetcode_multi_agent/orchestrator.py`

Responsibilities:

- Load problem spec (`.json`).
- Coordinate `Solver -> Runner -> Reviewer -> Runner -> NoteWriter`.
- Decide final code version.
- Save artifacts to disk.
- Record metadata to SQLite.

### 2) Agents

`src/leetcode_multi_agent/agents/`

- `solver.py`
  - Produces approach, complexity, and Python function code.
- `reviewer.py`
  - Inspects test outcomes and flags risks/bugs.
  - Can output revised code.
- `note_writer.py`
  - Generates template card and reflection notes.

### 3) LLM Layer

`src/leetcode_multi_agent/llm.py`

- `OpenAICompatibleBackend`
  - Uses OpenAI Python SDK chat completion.
  - Supports custom `base_url` for Qwen compatible endpoint.
- `StubBackend`
  - Deterministic offline mode for reliable local testing.

### 4) Code Runner

`src/leetcode_multi_agent/tools/code_runner.py`

- Runs generated Python code in a subprocess harness.
- Calls the required function with JSON test inputs.
- Applies timeout control.
- Returns structured pass/fail details per test case.

### 5) Storage

`src/leetcode_multi_agent/storage.py`

SQLite tables:

- `runs`: run-level metrics and artifact directory.
- `notes`: per-run note summary.

## Data Flow

1. Problem JSON -> Solver output (`SolutionDraft`).
2. Draft code -> Runner (`RunResult`).
3. Draft + run report -> Reviewer (`ReviewResult`).
4. Optional revised code -> Runner (`RunResult`).
5. Final context -> NoteWriter (markdown note).
6. Persist files + DB record.

## Design Choices

- Keep schema simple to favor learning and extensibility.
- Keep test runner independent from orchestration logic.
- Keep backend abstraction thin to swap model providers.
- Preserve full run artifacts for debugging and retrospective learning.
