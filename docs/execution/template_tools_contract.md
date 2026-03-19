# 模板工具协议（v2）

本文档描述 `src/execution/template_tools/` 提供的只读模板探索工具。

## 1. 目标

这些工具服务于 `mini_codex4lc` 的 `implement` 状态，让模型可以像人一样：

1. 先看模板库目录
2. 再按关键词搜索
3. 最后只读具体模板文件

它们不是通用文件工具，而是对仓库根目录 `templates/` 的受限只读访问。

## 2. 安全边界

- 只读：
  - 不提供任何写入能力。
- 路径边界：
  - 只能访问模板库根目录及其子路径。
  - 路径越界会抛 `PermissionError`。
- 执行方式：
  - 目录列举 / 文件读取 / 文本搜索底层仍走受控 shell 运行逻辑。

## 3. 工具列表

### 3.1 `template_list_directory`

用途：

- 查看模板库根目录或分类目录结构。
- 通常先读 `README.md` 再决定下一步。

输入字段：

- `path`
  - 相对模板库根目录的子路径，默认 `"."`。
- `recursive`
  - 是否递归列目录。
- `include_hidden`
  - 是否包含隐藏文件，默认建议 `false`。
- `max_entries`
  - 最多返回多少条目录项。
- `max_depth`
  - 递归时的最大层级。
- `timeout_seconds`
  - 命令超时。

输出核心字段：

- `path`
  - 实际列举的目录。
- `entries[]`
  - 目录项文本列表。
- `entries_count`
  - 返回条数。
- `truncated`
  - 是否被截断。
- `template_root`
  - 模板库根目录绝对路径。

### 3.2 `template_search_text`

用途：

- 按关键词搜索模板代码和说明文本。
- 比如：`并查集`、`前缀和`、`二分答案`、`KMP`。

输入字段：

- `query`
  - 搜索关键词，必填。
- `path`
  - 搜索起始目录，默认 `"."`。
- `glob`
  - 文件过滤模式，默认 `"*.py"`。
- `max_matches`
  - 最多返回多少条匹配。
- `case_sensitive`
  - 是否大小写敏感。
- `timeout_seconds`
  - 搜索超时。

输出核心字段：

- `query`
  - 本次搜索词。
- `matches[]`
  - 匹配结果数组。
  - 每项包含：
    - `path`：相对模板库根目录的文件路径
    - `line`：命中的行号
    - `preview`：命中的单行预览
- `match_count`
  - 返回的匹配数量。
- `truncated`
  - 是否因为 `max_matches` 截断。

### 3.3 `template_read_file`

用途：

- 阅读具体模板文件内容。
- 推荐只读 1~2 个最相关文件，不要整库通读。

输入字段：

- `path`
  - 相对模板库根目录的文件路径，必填。
- `start_line`
  - 起始行号，默认 `1`。
- `end_line`
  - 结束行号，`0` 表示读到末尾。
- `max_chars`
  - 最多返回多少字符。
- `timeout_seconds`
  - 读取超时。

输出核心字段：

- `path`
  - 读取的文件路径。
- `content`
  - 实际读取到的内容。
- `line_start`
  - 起始行号。
- `line_end`
  - 结束行号。
- `total_lines`
  - 文件总行数。
- `truncated`
  - 是否被截断。

## 4. 推荐使用顺序

推荐链路：

1. `template_list_directory(path='.')`
2. `template_search_text(query='并查集')`
3. `template_read_file(path='data_structures/union_find.py')`

不建议：

- 一开始就递归扫完整个模板库
- 连续读取大量无关模板文件
- 把模板工具当成普通项目文件浏览器
