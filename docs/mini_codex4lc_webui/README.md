# mini_codex4lc_webui 文档索引

本目录对应 `src/mini_codex4lc_webui/`。

## 1. 职责

- 提供 `mini_codex4lc` 的独立前端页面。
- 提供单题运行、LeetCode 拉题、LeetCode 运行、自动提交相关接口。
- 与 `leetcode_ma_webui` 保持最小依赖，只通过门户页做导航衔接。

## 2. 文档内容

- `webui_contract.md`
  - API 路由、请求字段、响应字段、错误语义。

## 3. 相关代码

- `src/mini_codex4lc_webui/app.py`
- `src/mini_codex4lc_webui/api.py`
- `src/mini_codex4lc_webui/services.py`
- `src/mini_codex4lc_webui/static/`

## 4. 测试对应

- `tests/mini_codex4lc_webui/`
