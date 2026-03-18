# leetcode_ma_webui 文档索引

本目录对应 `src/leetcode_ma_webui/`。

## 1. 当前职责

- 提供仓库统一 Web 门户页。
- 承载 `leetcode_multi_agent` 的 Web 页面和接口。
- 作为两个 Web 项目的导航入口。

## 2. 页面路径

- `/`
  - 门户页，可跳转两个项目。
- `/leetcode-multi-agent/`
  - `leetcode_multi_agent` Web 页面。
- `/mini-codex4lc/`
  - 跳转到 `mini_codex4lc` Web 页面（接口实现在 `mini_codex4lc_webui`）。

## 3. 文档内容

- `WEBUI.md`
  - 页面结构与交互说明。
- `webui_contract.md`
  - 门户和 `leetcode_multi_agent` Web 接口协议。

## 4. 测试对应

- `tests/webui/`
