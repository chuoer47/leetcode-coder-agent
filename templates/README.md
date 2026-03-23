# 算法竞赛模板库（全面版）

本目录用于支撑 Agent 的本地模板检索，覆盖竞赛常见算法与数据结构。

## 统计
- 模板总数：`151`
- 本地自研模板：`31`
- PyRival 同步模板：`103`
- ac-library-python 同步模板：`17`

## 目录导航
- `core/`：手工维护的高频模板（优先阅读）
- `vendor/pyrival/`：PyRival 全量模板镜像
- `vendor/atcoder/`：ac-library-python 模板镜像
- `knowledge/oi_wiki/`：OI Wiki 风格知识卡片
- `index/template_index.json`：模板索引
- `index/topic_map.json`：主题到模板映射
- `index/routing_rules.json`：关键词路由规则
- `tests/`：模板语法与索引一致性测试样例

## 检索建议（给 Agent）
1. 先读取本文件，确认目录结构与统计。
2. 读取 `index/routing_rules.json` 定位主题。
3. 读取 `index/topic_map.json` 获取候选模板 ID。
4. 在 `index/template_index.json` 查 `rel_path`，最后再读取具体 `.py`。

## OI Wiki 主题覆盖
- `array_prefix_sum` / 前缀和与差分: `12`
- `binary_search` / 二分与答案二分: `8`
- `dp_digit_interval` / 数位与区间 DP: `10`
- `dp_linear_knapsack` / 线性 DP 与背包: `17`
- `dp_optimization` / DP 优化: `4`
- `fenwick_segment_tree` / 树状数组与线段树: `15`
- `geometry` / 计算几何: `11`
- `graph_connectivity` / 连通分量与割点桥: `4`
- `graph_matching_flow` / 匹配与网络流: `7`
- `graph_shortest_path` / 最短路: `4`
- `graph_traversal` / 图遍历与拓扑: `9`
- `math_linear_algebra` / 线性代数: `8`
- `math_number_theory` / 数论基础: `17`
- `math_polynomial` / 多项式与变换: `7`
- `misc_engineering` / 竞赛工程工具: `39`
- `ordered_structure` / 有序数据结构: `9`
- `search_heuristic` / 搜索与启发式: `9`
- `string_automaton` / 字符串自动机: `3`
- `string_basic` / 字符串基础算法: `13`
- `tree_dp` / 树形 DP: `15`
- `tree_lca_hld` / 树上查询（LCA/HLD）: `13`
- `union_find` / 并查集: `7`

## 许可证说明
- `vendor/pyrival/`：来源 PyRival（MIT）。
- `vendor/atcoder/`：来源 ac-library-python（CC0-1.0）。
- 许可证文本见 `vendor/licenses/`。
