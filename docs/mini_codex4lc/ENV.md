# mini_codex4lc 环境配置边界

## 1. 命名空间

- 推荐使用 `MC4LC_*`。
- 兼容读取旧变量：`LMA_MINI_CODEX4LC_*` 与 `LLM_*`。

## 2. 环境文件加载顺序

1. CLI `--env-file`
2. `MC4LC_ENV_FILE`
3. 当前目录 `.env.mini_codex4lc`
4. 当前目录 `.env`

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

## 5. 状态机与对拍关键参数

- `MC4LC_MAX_STEPS=16`
- `MC4LC_STATE_MAX_TURNS=3`
- `MC4LC_MAX_TOOL_ERRORS=4`
- `MC4LC_ENABLE_DUEL=1`
- `MC4LC_MAX_BASE_REPAIR_ROUNDS=2`
- `MC4LC_MAX_DUEL_REPAIR_ROUNDS=2`
- `MC4LC_DUEL_TOP_K=5`
- `MC4LC_DUEL_MAX_CASES=128`
