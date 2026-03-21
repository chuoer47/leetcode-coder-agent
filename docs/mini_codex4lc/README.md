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
  - `template_retrieve`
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

## 4. 模板检索子代理（`template_retrieve`）

- `implement` 状态不再直接暴露模板 shell 工具给主代理。
- 主代理只调用 `template_retrieve(query)`。
- 子代理在 `tool_executor` 内部执行，且仅可调用只读工具：
  - `shell_list_directory`
  - `shell_search_text`
  - `shell_read_file`
- 子代理输出固定为：
  - `templates`: 模板代码字符串数组
  - `message`: 模板类型简述
- 若子代理报错或未找到模板：返回空结果 `{"templates":[],"message":""}`，主代理继续实现，不做兜底模板探索。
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
