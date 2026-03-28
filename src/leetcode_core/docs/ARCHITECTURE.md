# leetcode_core 架构说明

## 1. 角色定位

`leetcode_core` 专门负责和 LeetCode 站点打交道。

它的目标是把站点相关逻辑集中管理，包括：

- 页面/接口拉取
- 题目字段归一化
- 缓存落盘
- 提交与状态查询

这样上层项目只需要关心“要不要拉题、要不要提交”，不需要再重复实现站点适配。

## 2. 模块分层

### 2.1 题目同步层

- `sync.py`
- 负责：
  - 解析 URL 或 slug
  - 请求 LeetCode 数据
  - 构建归一化字段
  - 写入本地缓存

### 2.2 竞赛同步层

- `contest_sync.py`
- 负责：
  - 抓取 contest 列表
  - 过滤目标竞赛
  - 批量同步题目
  - 维护竞赛缓存与题目映射

### 2.3 提交层

- `submit.py`
- 负责：
  - 从运行产物准备可提交代码
  - 发起真实提交
  - 查询在线状态
  - 标准化返回结果

### 2.4 数据模型层

- `model/`
- 负责统一描述：
  - 归一化题目
  - 提交准备结果
  - 竞赛信息
  - 缓存结果

## 3. 归一化链路

标准流程：

1. 上层传入 `leetcode.cn` URL 或 slug。
2. `sync.py` 请求站点数据。
3. 解析原始题目内容与 metadata。
4. 转成仓库统一字段，例如：
   - `slug`
   - `title`
   - `difficulty`
   - `description`
   - `examples`
   - `constraints`
   - `starter_code`
   - `function_name`
5. 将结果缓存到本地 JSON。

## 4. 为什么需要单独的归一化层

LeetCode 站点原始字段并不稳定，而且题目正文中经常出现格式问题，例如：

- HTML 标签
- 数学上标
- 代码块
- 示例与约束混排

把这些处理集中在 `leetcode_core`，可以避免上层 Agent 因原始脏数据直接受影响。

## 5. 提交流程

1. 读取运行目录中的 `solution.py` 或等价产物。
2. 根据题目元信息构造 `typed_code`。
3. 调用站点提交接口。
4. 获取 `submission_id`。
5. 轮询状态接口。
6. 返回标准化的在线评测结果。

## 6. 与其他项目的关系

- `leetcode_multi_agent`
  - 通过工具层调用拉题与提交能力。
- `mini_codex4lc`
  - 通过 workspace 工具调用本地运行和在线提交闭环。
- `leetcode_ma_webui`
  - 暴露人类可操作的拉题、运行、提交接口。
- `leetcode_benchmark`
  - 复用提交链路做实验记录。

## 7. 扩展原则

- 新的站点适配逻辑应优先进入 `leetcode_core`。
- 上层项目只消费归一化结果，不直接解析站点响应。
- 所有稳定输出字段都应在契约文档中说明，避免不同项目对字段做二次定义。
