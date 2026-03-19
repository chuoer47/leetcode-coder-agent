# 本地算法模板库

这个目录提供给 `mini_codex4lc` 在 `implement` 状态做只读模板探索。

设计目标：
- 模板数量控制在常用高频模式，避免噪声太多。
- 每个模板文件都先写“适用场景 / 复杂度 / 注意事项”，再给最小可复用代码。
- 推荐渐进式探索：
  1. 先读本文件或分类 `README.md`
  2. 再用关键词搜索目标模板
  3. 最后只读 1~2 个最相关模板文件

目录索引：
- `arrays/`
  - 前缀和、滑动窗口
- `binary_search/`
  - 边界二分、答案二分
- `graph_search/`
  - 网格 BFS、双向 BFS
- `data_structures/`
  - 并查集、单调栈
- `dynamic_programming/`
  - 记忆化 DFS、线性 DP
- `strings/`
  - KMP、Z 函数、字符串哈希、AC 自动机

使用建议：
- 题目像“区间和 / 连续子数组”时优先查 `prefix_sum_1d.py` 或 `sliding_window.py`
- 题目存在单调判定时优先查 `binary_search_on_answer.py`
- 题目涉及连通块合并时优先查 `union_find.py`
- 题目是字符串匹配时优先查 `kmp_prefix_function.py` / `z_function.py`
- 题目需要暴力正确性参考时，可把模板思路改写成更慢但更稳的 `oracle_code`
