# multi_agent 环境配置边界

## 1. 命名空间

- 仅使用 `MA_*` 作为业务配置命名空间。
- LLM 地址与鉴权兼容读取 `LLM_*`（`LLM_API_KEY/LLM_MODEL_ID/LLM_BASE_URL`）。

## 2. 环境文件加载顺序

1. CLI `--env-file`
2. `MA_ENV_FILE`
3. 当前目录 `.env.multi_agent`
4. 当前目录 `.env`

## 3. 推荐模板

```bash
cp .env.multi_agent.example .env.multi_agent
```

## 4. 默认路径（未显式配置时）

- `MA_DATA_DIR=data/multi_agent`
- `MA_DB_PATH=data/multi_agent/practice.db`
- `MA_LOG_DIR=data/multi_agent/logs`
- `MA_LOG_DB_PATH=data/multi_agent/logs/events.db`
- `MA_OUTPUTS_DIR=outputs`

## 5. 沙盒相关配置（执行层）

- `MA_SANDBOX_BACKEND`
  - `auto / nsjail / process`，默认 `auto`。
- `MA_SANDBOX_NSJAIL_PATH`
  - `nsjail` 路径，默认 `nsjail`（支持 PATH 查找）。
- `MA_SANDBOX_FAIL_ON_DEGRADE`
  - 默认 `0`。
  - 当 `1` 且 `MA_SANDBOX_BACKEND=auto` 时，如果未找到 `nsjail`，会直接报错，不允许降级到 `process`。
