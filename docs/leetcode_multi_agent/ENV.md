# leetcode_multi_agent 环境配置边界

## 1. 命名空间

- 仅使用 `LMA_*` 作为业务配置命名空间。
- LLM 地址与鉴权兼容读取 `LLM_*`（`LLM_API_KEY/LLM_MODEL_ID/LLM_BASE_URL`）。

## 2. 环境文件加载顺序

1. CLI `--env-file`
2. `LMA_ENV_FILE`
3. 当前目录 `.env.leetcode_multi_agent`
4. 当前目录 `.env`

## 3. 推荐模板

```bash
cp .env.leetcode_multi_agent.example .env.leetcode_multi_agent
```

## 4. 默认路径（未显式配置时）

- `LMA_DATA_DIR=data/leetcode_multi_agent`
- `LMA_DB_PATH=data/leetcode_multi_agent/practice.db`
- `LMA_LOG_DIR=data/leetcode_multi_agent/logs`
- `LMA_LOG_DB_PATH=data/leetcode_multi_agent/logs/events.db`
- `LMA_OUTPUTS_DIR=outputs`

## 5. 沙盒相关配置（执行层）

- `LMA_SANDBOX_BACKEND`
  - `auto / nsjail / process`，默认 `auto`。
- `LMA_SANDBOX_NSJAIL_PATH`
  - `nsjail` 路径，默认 `nsjail`（支持 PATH 查找）。
- `LMA_SANDBOX_FAIL_ON_DEGRADE`
  - 默认 `0`。
  - 当 `1` 且 `LMA_SANDBOX_BACKEND=auto` 时，如果未找到 `nsjail`，会直接报错，不允许降级到 `process`。
