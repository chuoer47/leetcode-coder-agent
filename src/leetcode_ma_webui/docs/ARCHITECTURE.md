# leetcode_ma_webui 架构说明

## 1. 角色定位

`leetcode_ma_webui` 是仓库面向浏览器的统一入口。

它的职责是：

- 管理页面与导航
- 暴露 HTTP API
- 调用后端项目完成真实工作
- 把结果转成适合前端展示的结构

它不直接承担 Agent、执行或 LeetCode 站点逻辑。

## 2. 模块划分

### 2.1 启动层

- `app.py`
- 负责 Flask 应用创建与命令行启动。

### 2.2 通用 API 层

- `api.py`
- 负责：
  - 健康检查
  - 多 Agent 运行
  - LeetCode 拉题 / 准备提交 / 自动提交
  - baseline / benchmark 接口聚合

### 2.3 多 Agent 服务层

- `services.py`
- 负责把请求参数转成 `leetcode_multi_agent` 可消费的调用。

### 2.4 benchmark 服务层

- `benchmark_services.py`
- 负责 baseline 与单题 benchmark 相关请求。

### 2.5 mini_codex4lc 子模块

- `mini_codex4lc/api.py`
- `mini_codex4lc/services.py`
- 负责单 ReAct Agent 页面对应的 API 与服务编排。

### 2.6 前端静态资源层

- `static/index.html`
- `static/app.js`
- `static/styles.css`
- 负责导航首页、表单交互、结果展示与样式。

## 3. 请求流

典型流程如下：

1. 用户在页面发起操作。
2. 前端调用对应 API。
3. API 做参数校验与错误包络处理。
4. Service 调用后端项目：
   - `leetcode_multi_agent`
   - `mini_codex4lc`
   - `leetcode_core`
   - `tool_executor`
   - `leetcode_benchmark`
5. 返回结构化结果给前端。
6. 前端更新结果区域。

## 4. 设计边界

- Web 层不实现题解、对拍、提交 HTTP 细节。
- Web 层不重复实现工具逻辑。
- Web 层只做“输入组织、后端调用、结果展示”。

这样可以保证：

- CLI 与 Web 共用同一后端实现。
- 业务变更主要发生在后端项目，不需要频繁改 UI。
- 页面层保持轻量，方便后续继续迭代。

## 5. 依赖关系

- `leetcode_ma_webui -> leetcode_multi_agent`
- `leetcode_ma_webui -> mini_codex4lc`
- `leetcode_ma_webui -> leetcode_core`
- `leetcode_ma_webui -> leetcode_benchmark`
- `leetcode_ma_webui -> tool_executor`

`leetcode_ma_webui` 不应该反向被这些项目依赖。

## 6. 后续扩展方向

- 增加更清晰的运行历史与产物查看页。
- 增加单题 benchmark 图表展示。
- 增加提交记录、报告记录的 Web 浏览能力。
- 保持前端与后端 API 契约稳定，避免页面逻辑侵入核心业务层。
