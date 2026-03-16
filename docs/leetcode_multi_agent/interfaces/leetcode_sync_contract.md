# LeetCode 拉题与归一化协议（v1）

## 1. 命令入口

```bash
leetcode-ma fetch-leetcode --url <leetcode.cn_url_or_slug>
```

实现位置：

- 核心逻辑：`src/leetcode_core/sync.py`
- 兼容调用层：`src/leetcode_multi_agent/leetcode_sync.py`

参数：

- `--url`：leetcode.cn 题目链接或 slug。
- `--refresh`：忽略缓存，强制重新拉取。
- `--timeout`：网络超时秒数（默认 30）。
- `--cache-dir`：缓存根目录（默认 `data/leetcode`）。
- `--output`：归一化题目输出路径（可选）。

## 2. 缓存落盘

1. 原始响应：`data/leetcode/raw/<slug>.raw.json`
2. 归一化题目：`data/leetcode/normalized/<slug>.json`

## 3. 归一化对象（可直接作为 `--problem` 输入）

```json
{
  "schema_version": "v1",
  "source": "leetcode_cn",
  "source_url": "https://leetcode.cn/problems/string-to-integer-atoi/description/",
  "source_question_id": "8",
  "frontend_id": "8",
  "slug": "string-to-integer-atoi",
  "title": "字符串转换整数 (atoi)",
  "description": "...",
  "function_name": "myAtoi",
  "signature": "def myAtoi(s: str) -> int:",
  "constraints": ["..."],
  "tests": [
    {"input": {"s": "42"}, "expected": 42, "unordered": false}
  ],
  "metadata": {
    "difficulty": "Medium",
    "is_paid_only": false,
    "topic_tags": ["字符串"],
    "hints": [],
    "sample_test_case": "\"42\""
  },
  "fetched_at": "2026-03-11T15:16:07.370838+00:00"
}
```

## 4. 归一化规则

1. 仅支持 `leetcode.cn` 域名。
2. 优先使用 `translatedContent`、`translatedTitle`。
3. `function_name` 优先取 `metaData.name`，缺失时从 Python 代码片段提取。
4. `signature` 优先从 Python 片段提取（去除 `self`），失败时根据 `metaData` 构造。
5. `tests` 从“示例/Example”中的输入输出提取，解析失败则报错并终止。
6. 本协议不包含 stub 降级；拉题、解析、落盘任一步失败即抛错。
