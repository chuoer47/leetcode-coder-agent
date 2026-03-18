# 环境边界规范（同仓双项目）

## 1. 目标

- `leetcode_multi_agent` 与 `mini_codex4lc` 在同一仓库内独立运行。
- 环境变量、环境文件、默认数据目录分离。
- 共享基础设施层不绑定业务侧命名空间。

## 2. 命名空间划分

- `LMA_*`：`leetcode_multi_agent` 与 `leetcode_ma_webui`
- `MC4LC_*`：`mini_codex4lc`
- `LLM_*`：跨项目兼容字段（模型地址、模型名、鉴权）

## 3. 环境文件优先级

### 3.1 leetcode_multi_agent

1. CLI `--env-file`
2. `LMA_ENV_FILE`
3. `.env.leetcode_multi_agent`
4. `.env`

### 3.2 mini_codex4lc

1. CLI `--env-file`
2. `MC4LC_ENV_FILE`
3. `.env.mini_codex4lc`
4. `.env`

## 4. 默认路径隔离

- `leetcode_multi_agent`：
  - `LMA_DATA_DIR=data/leetcode_multi_agent`
  - `LMA_DB_PATH=data/leetcode_multi_agent/practice.db`
  - `LMA_LOG_DIR=data/leetcode_multi_agent/logs`
- `mini_codex4lc`：
  - `MC4LC_DATA_DIR=data/mini_codex4lc`
  - `MC4LC_DB_PATH=data/mini_codex4lc/practice.db`
  - `MC4LC_LOG_DIR=data/mini_codex4lc/logs`
  - `MC4LC_OUTPUTS_DIR=outputs/mini_codex4lc`

## 5. 兼容策略

- mini 项目保留旧变量兼容读取：
  - `LMA_MINI_CODEX4LC_*`
  - `LLM_*`
- 兼容策略仅用于迁移期，新增配置统一使用 `MC4LC_*`。
