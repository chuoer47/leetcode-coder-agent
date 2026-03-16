# LeetCode 半自动提交协议（v1）

## 1. 目标

基于 `leetcode.cn` 提供“半自动提交”能力：

1. 自动读取运行产物并生成提交代码。
2. 人工确认后执行提交。
3. 轮询提交评测状态。

该流程参考 `vscode-leetcode` 的提交思路：Cookie 鉴权 + CSRF 头部。

## 2. 关键模块

- `src/leetcode_core/submit.py`（核心逻辑）
- `src/leetcode_multi_agent/leetcode_submit.py`（兼容调用层）
- `src/leetcode_ma_webui/services.py`（Web 服务层接入）

## 3. 输入产物约束

准备提交流程依赖：

- `<output_dir>/solution.py`
- `<output_dir>/run_summary.json`

其中 `run_summary.json` 需包含：

- `problem.slug`
- `problem.function_name`

## 4. 代码适配规则

函数：`build_leetcode_submission_code(code, function_name)`

规则：

1. 若代码中已存在 `class Solution` 且包含 `def <function_name>(self, ...)`，直接复用。
2. 否则要求存在同名顶层函数 `def <function_name>(...)`。
3. 自动追加包装类：

```python
class Solution:
    def <function_name>(self, ...):
        return <function_name>(...)
```

4. 若找不到目标函数，直接抛错，不降级。

## 5. 人工确认机制

- `prepare-submit` 返回 `confirm_token = sha256(slug + question_id + typed_code)`。
- `submit-leetcode` 必须同时满足：
  - `confirm=true`
  - `confirm_token` 校验通过
- 任一条件不满足则拒绝提交。

## 6. 鉴权字段

环境变量：

- `LMA_LEETCODE_COOKIE`（必填）
- `LMA_LEETCODE_CSRF_TOKEN`（可选）

若 `LMA_LEETCODE_CSRF_TOKEN` 为空，系统尝试从 Cookie 中提取：

- `csrftoken=<value>`

## 7. LeetCode 请求协议

提交：

- `POST https://leetcode.cn/problems/{slug}/submit/`
- body:

```json
{
  "lang": "python3",
  "question_id": "8",
  "typed_code": "..."
}
```

查状态：

- `GET https://leetcode.cn/submissions/detail/{submission_id}/check/`

公共请求头：

- `Cookie: <LMA_LEETCODE_COOKIE>`
- `X-CSRFToken: <token>`
- `Origin: https://leetcode.cn`
- `Referer: ...`

## 8. 失败语义

- 参数缺失：`ValueError`
- 产物不存在：`FileNotFoundError`
- LeetCode HTTP 错误：`RuntimeError`（包含状态码与响应体）
- JSON 解析失败：`RuntimeError`

所有异常会在 Web API 层转换为标准错误包络输出。
