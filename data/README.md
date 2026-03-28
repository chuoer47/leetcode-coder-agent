# data 目录说明

`data/` 用来存放两类内容：

- 可纳入版本管理的小体量数据资产
- 运行过程中产生的大体量缓存、日志、报告和实验产物

当前仓库采用的规则是：

## 1. 允许纳入版本管理的内容

- `data/test/*.json`
  - 作为公开 benchmark 题集与固定实验输入
  - 体量小、可复现、适合随仓库分发

## 2. 默认忽略的内容

以下目录和文件默认不进入 Git：

- `data/analysis/`
  - 实验分析结果、在线提交结果、运行摘要、报告副本
- `data/leetcode/`
  - 拉题缓存与原始网页归一化产物
- `data/multi_agent/`
  - `multi_agent` 运行期数据库、日志、缓存
- `data/react_agent/`
  - `react_agent` 运行期数据库、日志、缓存
- `data/activity_log/`
  - 共享日志基础设施的兜底日志目录
- 其它 `data/*`
  - 统一视为运行期目录，默认忽略

## 3. 历史目录处理

旧版本本地环境中可能出现过以下历史目录，例如：

- `data/leetcode_multi_agent/`
- `data/mini_codex4lc/`
- `data/leetcode_benchmark/`
- `data/logs/`

这些目录应迁移到新目录后再删除，不纳入版本管理。

## 4. 后续新增数据的建议

如果后续需要新增“应该跟仓库走”的数据，请优先放到以下位置之一：

- `data/test/`
  - 固定 benchmark 输入
- `examples/`
  - 教学示例、最小可运行样例

如果是运行过程中自动生成的数据，请继续放在 `data/` 下对应项目目录中，但不要加入 Git。
