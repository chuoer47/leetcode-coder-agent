# webui 架构说明

## 1. 角色定位

`webui` 是仓库面向浏览器的统一入口。

它的职责是：

- 管理页面与导航
- 调用后端项目完成真实工作
- 把结果转成适合前端展示的结构

它不直接承担 Agent、执行或 LeetCode 站点逻辑。

## 2. 技术选型

- **Streamlit**：声明式 Web UI 框架
- 替代了早期的 Flask + 原生 HTML/CSS/JS 方案
- 内置数据展示组件（dataframe / metric / chart / code / json）
- 页面自动热重载

## 3. 子包结构

```
src/webui/
├── streamlit_app.py    # Streamlit 入口（主页 + 侧边栏导航）
├── pages/              # 6 个 Streamlit 页面
│   ├── 1_🏠_Dashboard.py       # 健康检查与概览
│   ├── 2_▶️_Run.py             # 运行题目解题
│   ├── 3_🌐_LeetCode.py        # 拉题与在线提交
│   ├── 4_📊_Benchmark.py       # Baseline vs Agent 对比
│   ├── 5_📈_Records.py         # 运行历史与分数趋势
│   └── 6_⚙️_Config.py          # 配置查看（脱敏）
├── components/         # 可复用 UI 组件
│   ├── forms.py                # 表单组件（runtime_selector / run_config_form 等）
│   ├── results.py              # 结果展示组件（run_summary_card / scorecard_table 等）
│   └── console.py              # 输出控制台组件
├── react_agent_api/    # 旧 Flask API 蓝图（保留兼容）
│   ├── api.py                  # Flask Blueprint
│   └── services.py             # react_agent 服务编排
├── api.py              # 旧 Flask 应用（保留兼容）
├── app.py              # 旧 Flask 启动入口（保留兼容）
├── services.py         # 旧 Flask 服务层（保留兼容）
├── benchmark_services.py  # benchmark 服务
├── payload_utils.py    # 参数工具函数
└── __init__.py
```

## 4. 页面功能

### 4.1 Dashboard

- 检查 Multi-Agent 和 React-Agent 配置状态
- 显示最近运行记录
- 快速导航入口

### 4.2 Run

- 选择运行时（react-agent / multi-agent）
- 配置题目路径、模型、Backend
- 高级参数（max_steps / profiles / max_test_rounds 等）
- 运行结果展示（通过率、步数、工具调用、停止原因）
- 代码查看器和 JSON 详情

### 4.3 LeetCode

- 拉题：输入 URL 或 Slug，获取题目信息
- 提交：准备提交代码、自动提交、轮询状态

### 4.4 Benchmark

- 运行 Baseline
- 运行对比测试（Baseline vs Agent）
- 对比表格展示

### 4.5 Records

- 运行历史列表
- 分数趋势图表

### 4.6 Config

- 查看 Multi-Agent 和 React-Agent 配置
- 敏感信息脱敏显示

## 5. 设计边界

- Web 层不实现题解、对拍、提交 HTTP 细节。
- Web 层不重复实现工具逻辑。
- Web 层只做"输入组织、后端调用、结果展示"。

这样可以保证：

- CLI 与 Web 共用同一后端实现。
- 业务变更主要发生在后端项目，不需要频繁改 UI。
- 页面层保持轻量，方便后续继续迭代。

## 6. 依赖关系

- `webui -> multi_agent`
- `webui -> react_agent`
- `webui -> core`
- `webui -> benchmark`
- `webui -> tool_executor`

`webui` 不应该反向被这些项目依赖。

## 7. 启动方式

```bash
streamlit run src/webui/streamlit_app.py --server.port 17890
```

注意：需要使用 conda 环境运行（系统 Python 缺少 structlog 等依赖）。

## 8. 后续扩展方向

- 增加运行产物在线浏览能力。
- 增加单题 benchmark 图表展示。
- 增加提交记录、报告记录的 Web 浏览能力。
- 保持前端与后端 API 契约稳定，避免页面逻辑侵入核心业务层。
