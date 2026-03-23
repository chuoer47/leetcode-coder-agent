# 最短路

## 概念
用于非负图最短路、多源最短路和带负边图。

## 触发信号
- `dijkstra`
- `bellman`
- `floyd`
- `shortest`
- `spfa`

## 前置知识
- 图建模

## 不适用场景
- 负环未判定

## 常见坑点
- 堆中旧状态判重

## 映射模板
- `core_graph_search_dijkstra_heap`
- `vendor_pyrival_graphs_bellman_ford`
- `vendor_pyrival_graphs_dijkstra`
- `vendor_pyrival_graphs_floyd_warshall`
