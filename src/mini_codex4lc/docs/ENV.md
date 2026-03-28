# mini_codex4lc 环境配置边界

## 1. 命名空间

- 推荐使用 `MC4LC_*`。
- 兼容读取旧变量：`LMA_MINI_CODEX4LC_*` 与 `LLM_*`。

## 2. 环境文件加载顺序

1. CLI `--env-file`
2. `MC4LC_ENV_FILE`
3. 当前目录 `.env.mini_codex4lc`
4. 当前目录 `.env`

补充说明：

- 如果 `--env-file` 或 `MC4LC_ENV_FILE` 指向的文件不存在，运行时会继续向下回退，而不是直接停在一个不存在的路径上。
- 这保证了像 `--env-file .env.mini_codex4lc` 这样的调用，在文件暂时不存在时仍可回退读取仓库根目录 `.env`。

## 3. 推荐模板

```bash
cp .env.mini_codex4lc.example .env.mini_codex4lc
```

## 4. 默认路径（未显式配置时）

- `MC4LC_DATA_DIR=data/mini_codex4lc`
- `MC4LC_DB_PATH=data/mini_codex4lc/practice.db`
- `MC4LC_LOG_DIR=data/mini_codex4lc/logs`
- `MC4LC_LOG_DB_PATH=data/mini_codex4lc/logs/events.db`
- `MC4LC_OUTPUTS_DIR=outputs/mini_codex4lc`

## 5. 单 Loop 与对拍关键参数

- `MC4LC_MAX_STEPS=24`
- `MC4LC_MAX_TOOL_ERRORS=4`
- `MC4LC_OBSERVATION_WINDOW=8`
- `MC4LC_OBSERVATION_PREVIEW_CHARS=260`
- `MC4LC_MAX_OUTPUT_TOKENS=8192`
- `MC4LC_API_TIMEOUT_SECONDS=240`
- `MC4LC_ENABLE_MEMORY_RETRIEVAL=1`
- `MC4LC_MEMORY_TOP_K=3`
- `MC4LC_ENABLE_DUEL=1`
- `MC4LC_DUEL_TOP_K=5`
- `MC4LC_DUEL_MAX_CASES=128`

说明：

- `MC4LC_MAX_STEPS`：单题最多可决策的 ReAct 轮数。
- `MC4LC_MAX_OUTPUT_TOKENS`：单次模型请求允许的最大输出 token 数。
- `MC4LC_API_TIMEOUT_SECONDS`：单次模型请求的等待上限，适合本地 Ollama 大模型慢响应场景。

## 6. 工具白名单配置

- `MC4LC_TOOL_ALLOWLIST_PROFILE`
  - 工具白名单 profile，默认 `default`。
- `MC4LC_TOOL_ALLOWLIST_PATH`
  - 工具白名单配置文件路径，默认 `src/mini_codex4lc/resources/tool_allowlist.v2.json`。

## 7. 沙盒降级策略

- `MC4LC_SANDBOX_BACKEND`
  - `auto/process/nsjail`，默认 `auto`。
- `MC4LC_SANDBOX_FAIL_ON_DEGRADE`
  - 默认 `0`。
  - 设置为 `1` 时，`auto` 且 `nsjail` 不可用会直接失败，不允许降级到 `process`。
