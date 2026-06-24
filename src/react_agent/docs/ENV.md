# react_agent 环境配置边界

## 1. 命名空间

- 推荐使用 `RA_*`。
- 兼容读取旧变量：`MA_REACT_AGENT_*` 与 `LLM_*`。

## 2. 环境文件加载顺序

1. CLI `--env-file`
2. `RA_ENV_FILE`
3. 当前目录 `.env.react_agent`
4. 当前目录 `.env`

补充说明：

- 如果 `--env-file` 或 `RA_ENV_FILE` 指向的文件不存在，运行时会继续向下回退，而不是直接停在一个不存在的路径上。
- 这保证了像 `--env-file .env.react_agent` 这样的调用，在文件暂时不存在时仍可回退读取仓库根目录 `.env`。

## 3. 推荐模板

```bash
cp .env.react_agent.example .env.react_agent
```

## 4. 默认路径（未显式配置时）

- `RA_DATA_DIR=data/react_agent`
- `RA_DB_PATH=data/react_agent/practice.db`
- `RA_LOG_DIR=data/react_agent/logs`
- `RA_LOG_DB_PATH=data/react_agent/logs/events.db`
- `RA_OUTPUTS_DIR=outputs/react_agent`

## 5. 单 Loop 与对拍关键参数

- `RA_MAX_STEPS=24`
- `RA_MAX_TOOL_ERRORS=4`
- `RA_OBSERVATION_WINDOW=8`
- `RA_OBSERVATION_PREVIEW_CHARS=260`
- `RA_MAX_OUTPUT_TOKENS=8192`
- `RA_API_TIMEOUT_SECONDS=240`
- `RA_ENABLE_MEMORY_RETRIEVAL=1`
- `RA_MEMORY_TOP_K=3`
- `RA_ENABLE_DUEL=1`
- `RA_DUEL_TOP_K=5`
- `RA_DUEL_MAX_CASES=128`

说明：

- `RA_MAX_STEPS`：单题最多可决策的 ReAct 轮数。
- `RA_MAX_OUTPUT_TOKENS`：单次模型请求允许的最大输出 token 数。
- `RA_API_TIMEOUT_SECONDS`：单次模型请求的等待上限，适合本地 Ollama 大模型慢响应场景。

## 6. 工具白名单配置

- `RA_TOOL_ALLOWLIST_PROFILE`
  - 工具白名单 profile，默认 `default`。
- `RA_TOOL_ALLOWLIST_PATH`
  - 工具白名单配置文件路径，默认 `src/react_agent/tools/resources/tool_allowlist.v2.json`。

## 7. 沙盒降级策略

- `RA_SANDBOX_BACKEND`
  - `auto/process/nsjail`，默认 `auto`。
- `RA_SANDBOX_FAIL_ON_DEGRADE`
  - 默认 `0`。
  - 设置为 `1` 时，`auto` 且 `nsjail` 不可用会直接失败，不允许降级到 `process`。
