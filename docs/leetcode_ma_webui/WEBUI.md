# Web 前端使用说明

## 1. 设计目标

- 使用轻量架构：`Flask + 原生 HTML/CSS/JS`。
- 保持低耦合：Web 代码独立在 `src/leetcode_ma_webui/`，通过服务层调用 `leetcode_multi_agent` / `mini_codex4lc` / `leetcode_core` 能力。
- 使用单一 Web 工作台承载全部核心能力，不再拆成 portal / multi / mini 三套前端页面。
- 统一复用 `static/styles.css` 与 `static/app.js`，前端交互只保留一套主链路。
- 覆盖现有能力：`run`、`run-leetcode`、`list-runs`、`score-trend`、`fetch-leetcode`、单题 `baseline`、单题 `benchmark`。
- 新增 LeetCode 自动提交：`prepare-submit`（可选预览）、`submit-leetcode-auto`、`submission-status`。

## 2. 目录结构

```text
src/leetcode_ma_webui/
├── app.py                 # Web 启动入口
├── api.py                 # 主应用路由与错误响应
├── benchmark_services.py  # 单题 benchmark 服务层
├── payload_utils.py       # Web payload 解析辅助
├── services.py            # leetcode_multi_agent 服务层
├── mini_codex4lc/
│   ├── api.py             # mini_codex4lc API 路由
│   └── services.py        # mini_codex4lc 服务层
└── static/
    ├── index.html         # 统一工作台页面
    ├── app.js             # 统一前端逻辑
    └── styles.css         # 统一样式
```

## 3. 启动方式

1. 安装依赖（在 Conda 环境 `leetcode-ma` 中）：

```bash
python -m pip install -e '.[dev]'
```

2. 启动 Web 服务：

```bash
leetcode-ma-web --host 127.0.0.1 --port 17890
```

3. 浏览器访问：

- `http://127.0.0.1:17890/`
- 兼容旧入口：
  - `http://127.0.0.1:17890/leetcode-multi-agent/`
  - `http://127.0.0.1:17890/mini-codex4lc/`
  - `http://127.0.0.1:17890/benchmark/`

上述旧入口都会回到统一工作台，只是默认落在不同区域。

LeetCode 提交配置（`.env`）：

- `LMA_LEETCODE_COOKIE`
- `LMA_LEETCODE_CSRF_TOKEN`（可选）
- `LMA_LEETCODE_SUBMIT_TIMEOUT_SECONDS`

建议使用 LMA 专用环境文件：

```bash
cp .env.leetcode_multi_agent.example .env.leetcode_multi_agent
LMA_ENV_FILE=.env.leetcode_multi_agent leetcode-ma-web --host 127.0.0.1 --port 17890
```

## 4. 提供的功能

- 统一题目运行：
  - 多 Agent：`POST /api/run`
  - 单 ReAct Agent：`POST /mini-codex4lc/api/run`
- 统一拉题即跑：
  - 多 Agent：`POST /api/run-leetcode`
  - 单 ReAct Agent：`POST /mini-codex4lc/api/run-leetcode`
- 统一 LeetCode 拉题：
  - 多 Agent：`POST /api/fetch-leetcode`
  - 单 ReAct Agent：`POST /mini-codex4lc/api/fetch-leetcode`
- LeetCode 自动提交：
  - 多 Agent：
    - `POST /api/prepare-submit`
    - `POST /api/submit-leetcode-auto`
  - 单 ReAct Agent：
    - `POST /mini-codex4lc/api/prepare-submit`
    - `POST /mini-codex4lc/api/submit-leetcode-auto`
  - `POST /api/submit-leetcode`：直接按入参提交（无需 `confirm_token/confirm`）。
  - `GET /api/submission-status`：查询提交评测状态。
- 单题 Benchmark：
  - `POST /api/benchmark`
  - 串行执行 baseline 与 agent，返回单题对比摘要与报告路径。
- 单题 Baseline：
  - `POST /api/baseline`
  - 只执行 baseline one-shot，返回本地测试、在线提交与产物路径。
- 记录查询：
  - `GET /api/list-runs`
  - `GET /api/score-trend`
- 健康检查：
  - `GET /api/health`
  - `GET /mini-codex4lc/api/health`

## 5. 验证命令

单元测试：

```bash
python -m pytest -q
```

手工 smoke：

```bash
curl -sS http://127.0.0.1:17890/api/health
curl -sS 'http://127.0.0.1:17890/api/list-runs?limit=3'
```

## 6. 调试建议

- 若调用耗时长，优先关闭并行（默认就是串行）。
- 需要详细日志时，在前端勾选 `DEBUG` 或命令行配置 `LMA_LOG_LEVEL=DEBUG`。
- LLM 超时会直接返回错误，不再走 stub 或降级路径。
