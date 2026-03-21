# leetcode_benchmark 命令说明

## 1. `leetcode-ma-mini run-online`

作用：

- 运行单题 `mini_codex4lc`
- 自动提交 LeetCode
- 自动轮询评测结果
- 自动写入 `online_submission.json`

示例：

```bash
leetcode-ma-mini run-online \
  --env-file .env.mini_codex4lc \
  --problem data/test/maximum-points-activated-with-one-addition.json \
  --backend openai
```

输出核心信息：

- `slug`
  - 题目标识。
- `local`
  - 本地测试通过数，例如 `2/3`。
- `online`
  - 在线提交状态，成功时为 `AC`。
- `submission_id`
  - LeetCode 返回的提交 ID。
- `output`
  - 单题运行输出目录。

## 2. `leetcode-ma-bench probe-submit`

作用：

- 在大规模实验前先验证 Cookie 是否能真实提交。
- 默认建议用简单题做一次提交探针。

示例：

```bash
leetcode-ma-bench --env-file .env.mini_codex4lc probe-submit \
  --problem examples/problems/two_sum.json \
  --mode baseline
```

## 3. `leetcode-ma-bench run-baseline`

作用：

- 批量运行 direct baseline。
- 每题真实提交一次。
- 自动记录指标与逐题记录。

示例：

```bash
leetcode-ma-bench --env-file .env.mini_codex4lc run-baseline \
  --problems-dir data/test
```

## 4. `leetcode-ma-bench run-agent`

作用：

- 批量运行 `mini_codex4lc` agent。
- 每题真实提交一次。
- 自动记录指标与逐题记录。

示例：

```bash
leetcode-ma-bench --env-file .env.mini_codex4lc run-agent \
  --problems-dir data/test
```

## 5. `leetcode-ma-bench run-suite`

作用：

- 先做提交探针。
- 再跑 baseline 全量实验。
- 再跑 agent 全量实验。
- 最后生成一份对比报告。

示例：

```bash
leetcode-ma-bench --env-file .env.mini_codex4lc run-suite \
  --problems-dir data/test \
  --probe-problem examples/problems/two_sum.json
```

## 6. 提交节流规则

当前默认规则：

- 固定等待：`30s`
- 随机抖动：`0~30s`

也就是说，两次真实提交之间的最小目标间隔为：

- `30s + [0, 30s]`

注意：

- 这里控制的是“真实提交 POST 请求”之间的间隔。
- `prepare_submission` 不计入该节流窗口。
- 批量实验推荐只启动一个进程，避免多进程同时提交导致节流失效。

## 7. baseline 强化环境变量

当 direct baseline 使用本地 `Ollama` 重模型时，建议关注以下参数：

- `LC_BENCH_BASELINE_API_TIMEOUT_SECONDS`
  - baseline 单次 LLM 请求超时，默认 `1800`
- `LC_BENCH_BASELINE_MAX_OUTPUT_TOKENS`
  - baseline 普通文本态 token 上限，默认 `8192`
- `LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS`
  - baseline 代码态 token 上限，默认 `32768`

示例：

```bash
LC_BENCH_BASELINE_API_TIMEOUT_SECONDS=240 \
LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS=12288 \
leetcode-ma-bench --env-file .env.mini_codex4lc probe-submit \
  --problem data/test/maximum-points-activated-with-one-addition.json \
  --mode baseline \
  --model qwen3-coder-next:latest
```
