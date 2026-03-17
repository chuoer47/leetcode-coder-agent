# leetcode_core 文档

本目录对应 `src/leetcode_core/`，负责 LeetCode 业务核心逻辑。

## 模块范围

- `sync.py`：拉题、归一化、缓存落盘
- `submit.py`：半自动提交、状态查询
- `model/`：LeetCode 业务 dataclass 模型目录

## 设计原则

1. 与编排层解耦，不依赖 `leetcode_multi_agent`。
2. 提供稳定函数接口，CLI 与 WebUI 直接调用。
3. 错误即失败，不做 stub 降级。
4. 关键动作接入统一日志工具（`activity_log`）。

## 测试映射

- `tests/leetcode_core/test_sync.py`
- `tests/leetcode_core/test_submit.py`
