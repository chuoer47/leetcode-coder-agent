# Web 前端使用说明

## 1. 设计目标

- 使用轻量架构：`Flask + 原生 HTML/CSS/JS`。
- 保持低耦合：Web 代码独立在 `src/leetcode_ma_webui/`，通过服务层调用 `leetcode_multi_agent` / `mini_codex4lc` / `leetcode_core` 能力。
- 使用单一 Web 项目承载两个页面：`leetcode_multi_agent` 与 `mini_codex4lc`。
- 覆盖现有能力：`run`、`run-leetcode`、`run-all`、`list-runs`、`score-trend`、`fetch-leetcode`。
- 新增 LeetCode 自动提交：`prepare-submit`（可选预览）、`submit-leetcode-auto`、`submission-status`。

## 2. 目录结构

```text
src/leetcode_ma_webui/
├── app.py                 # Web 启动入口
├── api.py                 # 主应用路由与错误响应
├── services.py            # leetcode_multi_agent 服务层
├── mini_codex4lc/
│   ├── api.py             # mini_codex4lc 子页面路由
│   └── services.py        # mini_codex4lc 服务层
└── static/
    ├── portal.html        # 统一导航页
    ├── index.html         # leetcode_multi_agent 页面
    ├── app.js             # leetcode_multi_agent 前端逻辑
    ├── styles.css         # 门户页 + leetcode_multi_agent 样式
    └── mini_codex4lc/
        ├── index.html     # mini_codex4lc 页面
        ├── app.js         # mini_codex4lc 前端逻辑
        └── styles.css     # mini_codex4lc 样式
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
- 门户页可分别跳转到：
  - `http://127.0.0.1:17890/leetcode-multi-agent/`
  - `http://127.0.0.1:17890/mini-codex4lc/`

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

- 单题运行：填写 `problem_path` 后发起 `POST /api/run`。
- 拉题并运行：填写题目 URL/slug 后发起 `POST /api/run-leetcode`。
- 批量运行：填写 `problems_dir` 后发起 `POST /api/run-all`。
- LeetCode 拉题：发起 `POST /api/fetch-leetcode`。
- LeetCode 自动提交：
  - `POST /api/prepare-submit`：读取 `output_dir` 并生成提交代码（不提交）。
  - `POST /api/submit-leetcode-auto`：自动准备并提交，可选轮询状态。
  - `POST /api/submit-leetcode`：直接按入参提交（无需 `confirm_token/confirm`）。
  - `GET /api/submission-status`：查询提交评测状态。
- 记录查询：
  - `GET /api/list-runs`
  - `GET /api/score-trend`
- 健康检查：`GET /api/health`。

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
