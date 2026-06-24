# Web 前端使用说明

## 1. 设计目标

- 使用 Streamlit 构建声明式 Web UI。
- 保持低耦合：Web 代码独立在 `src/webui/`，通过服务层调用 `multi_agent` / `react_agent` / `core` 能力。
- 使用单一 Web 工作台承载全部核心能力。
- 覆盖现有能力：题目运行、LeetCode 拉题/提交、Benchmark 对比、运行记录、配置查看。

## 2. 目录结构

```text
src/webui/
├── streamlit_app.py           # Streamlit 入口（主页 + 侧边栏导航）
├── pages/                     # 6 个 Streamlit 页面
│   ├── 1_🏠_Dashboard.py      # 健康检查与概览
│   ├── 2_▶️_Run.py            # 运行题目解题
│   ├── 3_🌐_LeetCode.py       # 拉题与在线提交
│   ├── 4_📊_Benchmark.py      # Baseline vs Agent 对比
│   ├── 5_📈_Records.py        # 运行历史与分数趋势
│   └── 6_⚙️_Config.py         # 配置查看（脱敏）
├── components/                # 可复用 UI 组件
│   ├── forms.py               # 表单组件
│   ├── results.py             # 结果展示组件
│   └── console.py             # 输出控制台组件
├── react_agent_api/           # 旧 Flask API 蓝图（保留兼容）
├── api.py                     # 旧 Flask 应用（保留兼容）
├── app.py                     # 旧 Flask 启动入口（保留兼容）
├── services.py                # 旧 Flask 服务层（保留兼容）
├── benchmark_services.py      # benchmark 服务
└── payload_utils.py           # 参数工具函数
```

## 3. 启动方式

```bash
streamlit run src/webui/streamlit_app.py --server.port 17890
```

浏览器访问：`http://127.0.0.1:17890/`

注意：需要使用 conda 环境运行（系统 Python 缺少 structlog 等依赖）。

LeetCode 提交配置（`.env`）：

- `MA_LEETCODE_COOKIE`
- `MA_LEETCODE_CSRF_TOKEN`（可选）
- `MA_LEETCODE_SUBMIT_TIMEOUT_SECONDS`

## 4. 页面功能

### 4.1 Dashboard（首页）

- 检查 Multi-Agent 和 React-Agent 配置状态
- 显示最近运行记录（`SQLiteStorage.list_recent_runs()`）
- 快速导航入口

### 4.2 Run（运行）

- 选择运行时：react-agent / multi-agent
- 配置题目路径、模型、Backend
- 高级参数：
  - Multi-Agent：`profiles` / `max_test_rounds` / `rag_top_k`
  - React-Agent：`max_steps` / `max_tool_errors`
- 运行结果展示：通过率、步数、工具调用、停止原因
- 代码查看器和 JSON 详情

### 4.3 LeetCode

- **拉题**：输入 URL 或 Slug，获取题目信息
- **提交**：
  - 准备提交代码（预览 `typed_code`）
  - 自动提交（`workspace_leetcode_submit`）
  - 轮询提交状态

### 4.4 Benchmark

- 运行 Baseline（one-shot 模式）
- 运行对比测试（Baseline vs Agent）
- 对比表格展示

### 4.5 Records

- 运行历史列表（`SQLiteStorage.list_recent_runs()`）
- 分数趋势图表（`SQLiteStorage.list_score_trend()`）

### 4.6 Config

- 查看 Multi-Agent 和 React-Agent 配置
- 敏感信息脱敏显示（API Key 只显示前 4 位 + 后 4 位）

## 5. 验证命令

单元测试：

```bash
python -m pytest -q
```

手工 smoke：

```bash
curl -sS http://127.0.0.1:17890/_stcore/health
```

## 6. 调试建议

- 若调用耗时长，优先关闭并行（默认就是串行）。
- 需要详细日志时，在页面勾选 `DEBUG` 或命令行配置 `MA_LOG_LEVEL=DEBUG`。
- LLM 超时会直接返回错误，不再走 stub 或降级路径。

## 7. 旧 Flask API

旧 Flask API 保留在 `src/webui/api.py` 和 `src/webui/react_agent_api/` 中，供兼容使用。
Streamlit 页面直接调用 Python 后端，不经过这些 HTTP API。
详见 [webui_contract.md](webui_contract.md)。
