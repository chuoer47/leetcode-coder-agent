# leetcode_core 接口契约

本文档描述 `src/leetcode_core/` 的对外接口。

## 1. `sync.py`

### 1.1 `extract_leetcode_slug(url_or_slug: str) -> str`

- 输入：`leetcode.cn` URL 或直接 slug。
- 输出：标准化后的 slug（小写）。
- 失败：
  - 空输入
  - 非 `leetcode.cn` 域名
  - 无法从 URL 提取 `/problems/<slug>/`

### 1.2 `fetch_leetcode_cn_question(...) -> dict`

- 行为：调用 `leetcode.cn/graphql/` 拉取题面原始结构。
- 常见失败：GraphQL 返回错误、题目不存在。
- 日志事件：
  - `leetcode_core.fetch_question.start`
  - `leetcode_core.fetch_question.end`

### 1.3 `normalize_leetcode_cn_question(question: dict) -> dict`

- 行为：把原始题面转换成项目统一题目 JSON。
- 关键输出：
  - `slug`
  - `title`
  - `description`
  - `function_name`
  - `signature`
  - `constraints[]`
  - `tests[]`
- 归一化细节：
  - 会把题面中的指数上标（如 `10<sup>9</sup>`、`10⁹`）统一转换成 `10^9`，避免误解析成 `109`。
- 失败：关键字段缺失或示例提取失败。

### 1.4 `fetch_normalize_and_cache(...) -> LeetCodeCacheResult`

- 行为：拉题 + 归一化 + 本地缓存。
- 缓存目录结构：
  - `raw/<slug>.raw.json`
  - `normalized/<slug>.json`
- `LeetCodeCacheResult` 字段：
  - `slug`：题目 slug
  - `title`：题目标题
  - `tests_count`：解析出的样例数
  - `raw_path`：原始缓存路径
  - `normalized_path`：归一化题目路径
  - `cache_hit`：是否命中缓存

## 2. `contest_sync.py`

### 2.1 `fetch_leetcode_cn_contest(...) -> ContestInfo`

- 行为：请求 `https://leetcode.cn/contest/api/info/<contest_slug>`。
- 输出：竞赛标题、开始时间、4 道题的 `title_slug` 等信息。
- 失败：竞赛不存在或返回结构异常。

### 2.2 `fetch_contest_info_and_cache(...) -> ContestCacheResult`

- 行为：抓取竞赛并写入本地缓存。
- 缓存目录结构：
  - `contests/raw/<contest_slug>.json`
- `ContestCacheResult` 字段：
  - `contest`：`ContestInfo`
  - `raw_path`：竞赛缓存文件路径
  - `cache_hit`：是否命中缓存

### 2.3 `find_latest_regular_contest_number(series_prefix: str) -> int`

- 行为：动态探测某个 regular contest 序列的最新编号。
- 当前使用的序列：
  - `weekly-contest`
  - `biweekly-contest`
- 说明：
  - 实现基于真实 `contest/api/info/<slug>` 探测，不依赖写死编号。
  - 不假设序列一定从 `1` 开始存在，例如 `weekly-contest-1` 在 leetcode.cn 上并不存在。

### 2.4 `fetch_recent_regular_contests(...) -> list[ContestCacheResult]`

- 行为：
  - 找到最新周赛编号
  - 找到最新双周赛编号
  - 拉取最近窗口内的 contest
  - 跳过 `question_refs=[]` 的未来占位场次
  - 按 `start_time` 倒序合并，截取最近 N 场
- 典型用途：为一次性抓题脚本准备最近 10 场竞赛元信息。

### 2.5 `build_recent_regular_contest_manifest(...) -> dict`

- 行为：
  - 基于 contest 列表
  - 调用外部传入的 `problem_fetcher`
  - 归一化每场竞赛中的题目
  - 生成聚合 manifest 并可落盘
- 设计要点：
  - `leetcode_core` 不直接依赖 `tool_executor`
  - 由调用方把题目抓取函数注入进来

## 3. `submit.py`

### 3.1 `prepare_submission_from_output(...) -> PreparedSubmission`

- 行为：从运行目录读取 `solution.py` 和 `run_summary.json`，构造待提交代码。
- 输出核心字段：
  - `slug`
  - `question_id`
  - `typed_code`
  - `submit_endpoint`
  - `status_endpoint_template`

### 3.2 `submit_leetcode_cn_solution(...) -> dict`

- 行为：向 LeetCode 提交代码。
- 说明：会触发真实提交，不是 dry-run。

### 3.3 `check_leetcode_cn_submission(...) -> dict`

- 行为：查询某次提交的状态。
- 常见字段：
  - `state`
  - `status_msg`
  - `status_runtime`
  - `status_memory`
  - `finished`

## 4. 外部脚本

当前仓库提供一次性脚本：

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python scripts/fetch_recent_contests.py --limit 10
```

用途：

- 抓取最近 10 场 regular contest
- 归一化 40 道题
- 输出聚合清单到本地缓存目录

常用参数：

- `--offset N`
  - 跳过最新 `N` 场，再抓取后续 `limit` 场。
  - 例如 `--offset 1 --limit 10` 表示抓取第 2-11 场。
- `--sync-test-dir data/test`
  - 把清单中的归一化结果同步到 `data/test`。
- `--strict-sync`
  - 要求清单与 `data/test` 的 slug 集合完全一致，不一致直接报错。
