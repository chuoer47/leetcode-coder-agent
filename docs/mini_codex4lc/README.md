# mini_codex4lc（v2）

`mini_codex4lc` 是独立的单 Agent 项目，当前采用“硬编码状态机 + 状态内 ReAct + Tool Executor”。

## 1. 固定六态

1. `analyze`
2. `implement`
3. `base_test`
4. `duel_generate`
5. `duel_validate`
6. `finalize`

说明：

- 状态图由运行时硬编码。
- 模型只能在当前状态内做动作决策。
- 默认开启对拍。

## 2. 当前工具白名单

- `analyze`
  - `retrieve_memories`
- `implement`
  - `shell_read_file`
  - `shell_list_directory`
  - `shell_search_text`
- `base_test`
  - `run_solution_tests`
- `duel_generate`
  - `generate_duel_dataset`
- `duel_validate`
  - `run_duel`

## 3. 输出产物

输出目录：`outputs/mini_codex4lc/<slug>/<run_id>/`

主要文件：

- `solution.py`
- `state_machine.json`
- `react_trace.jsonl`
- `react_trace.json`
- `run_summary.json`
- `logs/run.jsonl`
- `duel/duel_dataset.json`

## 4. 本地模板探索

- 仓库根目录提供 `templates/` 模板库。
- `implement` 状态通过受限 `shell_*` 做只读探索，运行时把 `workspace_root` 锁到 `templates/`。
- 标准顺序：
  - 先读根目录 `README.md`
  - 再搜索关键词或查看分类目录
  - 最后读 1~2 个最相关模板文件
- 所有路径都相对于 `templates/` 根目录，不写 `templates/` 前缀。
- 当状态轮次上限到达但还没有产出 `candidate_code` 时，运行时不会强制跳出 `implement`，而是留在当前状态继续。

## 5. Debug 能力

`--debug` 会同时做两件事：

- 把日志级别切到 `DEBUG`
- 打印并落盘模型输入/输出预览，便于回溯

## 6. 在线提交命令

- 新增 `run-online`
  - 先跑完整单题流程。
  - 再自动提交 LeetCode。
  - 再轮询状态并写入 `online_submission.json`。

示例：

```bash
leetcode-ma-mini run-online \
  --env-file .env.mini_codex4lc \
  --problem data/test/maximum-points-activated-with-one-addition.json \
  --backend openai
```

## 7. 相关文档

- 运行契约：`docs/mini_codex4lc/runtime_contract.md`
- Prompt 契约：`docs/mini_codex4lc/prompt_contract.md`
- 环境变量：`docs/mini_codex4lc/ENV.md`
- Web 页面：`docs/mini_codex4lc_webui/`
- 实验与报告：`docs/leetcode_benchmark/`
