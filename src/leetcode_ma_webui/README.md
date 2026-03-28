# leetcode_ma_webui 🌐

`leetcode_ma_webui` 是仓库的统一 Web 工作台项目。

它把原先分散的页面入口合并成一个前端门户，让你可以在浏览器里使用：

- `leetcode_multi_agent`
- `mini_codex4lc`
- baseline 单题运行
- 单题 benchmark
- LeetCode 拉题、运行、提交

## 页面入口

- `/`
  - 导航首页。
- `/leetcode-multi-agent/`
  - 多 Agent 页面。
- `/mini-codex4lc/`
  - 单 ReAct Agent 页面。

## 这个项目负责什么

- 提供统一的 Flask Web 服务入口。
- 组织页面导航与前端静态资源。
- 把表单请求转成后端服务调用。
- 展示运行结果、提交结果和 benchmark 结果。

## 如何启动

```bash
leetcode-ma-web --host 127.0.0.1 --port 17890
```

默认也保留兼容入口：

```bash
leetcode-ma-mini-web --host 127.0.0.1 --port 17890
```

## 文档导航

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
  - Web 项目模块划分、依赖边界、请求流。
- [docs/WEBUI.md](docs/WEBUI.md)
  - 页面结构与使用说明。
- [docs/webui_contract.md](docs/webui_contract.md)
  - 通用 Web API 与多 Agent API 协议。
- [docs/mini_codex4lc_contract.md](docs/mini_codex4lc_contract.md)
  - 单 ReAct Agent 相关 API 协议。

## 关键代码

- [app.py](app.py)
- [api.py](api.py)
- [services.py](services.py)
- [benchmark_services.py](benchmark_services.py)
- [mini_codex4lc/api.py](mini_codex4lc/api.py)
- [mini_codex4lc/services.py](mini_codex4lc/services.py)
- [static/index.html](static/index.html)
- [static/app.js](static/app.js)
- [static/styles.css](static/styles.css)

## 测试

- `tests/webui/`

这个项目尽量不承载核心业务逻辑，真正的运行、提交、执行和实验逻辑都应留在后端项目中。
