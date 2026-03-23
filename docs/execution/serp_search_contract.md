# SerpAPI 搜索工具协议（v1）

本文档描述 `src/execution/search_tools/serpapi_search.py` 的稳定输出格式。

## 1. 方法

- 方法名：`search_serpapi`
- 作用：调用 SerpAPI 搜索并返回标准化结果，支持本地缓存。

## 2. 输入参数

- `query`
  - 搜索关键词，必填，不能为空。
- `api_key`
  - SerpAPI Key，必填。
- `top_k`
  - 返回条数上限，默认 `5`，范围 `1..20`。
- `timeout_seconds`
  - 请求超时秒数，默认 `20`。
- `base_url`
  - SerpAPI 接口地址，默认 `https://serpapi.com/search.json`。
- `engine`
  - 搜索引擎，默认 `google`。
- `gl`
  - 地区参数（Google 参数），默认 `cn`。
- `hl`
  - 语言参数（Google 参数），默认 `zh-cn`。
- `cache_dir`
  - 缓存目录（可选）。
- `cache_ttl_seconds`
  - 缓存有效期（秒），默认 `1800`。
- `enable_cache`
  - 是否启用缓存，默认 `true`。

## 3. 输出字段

返回 JSON object，核心字段：

- `schema_version`
  - 固定 `v1`。
- `provider`
  - 固定 `serpapi`。
- `query`
  - 本次查询文本。
- `engine`
  - 实际引擎。
- `top_k`
  - 实际生效条数上限。
- `items[]`
  - 标准化结果列表，每项字段：
  - `title`：标题
  - `url`：链接
  - `snippet`：摘要
  - `source`：来源域名/来源名
  - `position`：搜索位次
  - `date`：日期字符串（可能为空）
- `total`
  - `items` 数量。
- `elapsed_ms`
  - 工具执行耗时（毫秒）。
- `from_cache`
  - 是否命中缓存。

## 4. 错误约定

- 参数错误：`ValueError`
- 鉴权失败（401/403）：`PermissionError`
- 限流（429）：`TimeoutError`
- 网络错误：`ConnectionError`
- 其他 HTTP/响应格式异常：`RuntimeError`

## 5. 安全边界

- 工具是只读能力，不修改业务代码。
- 仅访问 SerpAPI 与本地缓存目录。
