# Intro

本仓库当前按“同仓双项目 + 共享基础设施层”组织。

## 1. 先看什么

新接手开发时，建议按下面顺序阅读：

1. `Intro.md`
2. `README.md`
3. `docs/README.md`
4. `docs/SRC_MAP.md`
5. 对应项目目录下的 `README.md`

## 2. 仓库分层

### 2.1 业务项目

- `src/leetcode_multi_agent/`
  - 多 Agent 编排主项目。
  - 负责 solver / reviewer / test / score / note 的业务流。
- `src/mini_codex4lc/`
  - 单 Agent 项目。
  - 负责单 ReAct loop + Tool Executor（无状态机编排）。

### 2.2 共享基础设施层

- `src/activity_log/`
  - 通用日志与 SQLite 事件存储。
- `src/execution/`
  - 沙盒、代码执行、对拍、shell 工具。
- `src/leetcode_core/`
  - LeetCode 拉题、归一化、竞赛抓取、提交。
- `src/tool_executor/`
  - 工具注册、路由、执行编排。
- `src/leetcode_ma_webui/`
  - 统一门户 + `leetcode_multi_agent` Web。
- `src/mini_codex4lc_webui/`
  - `mini_codex4lc` 独立 Web。

### 2.3 仓库级资源

- `templates/`
  - 仓库内算法模板库。
  - 当前主要供 `template_retrieve` 子代理在受限只读权限下探索与返回模板代码。

## 3. 环境边界

### 3.1 `leetcode_multi_agent`

- 环境文件优先级：
  1. CLI `--env-file`
  2. `LMA_ENV_FILE`
  3. `.env.leetcode_multi_agent`
  4. `.env`
- 默认路径：
  - `data/leetcode_multi_agent/`
  - `outputs/`

### 3.2 `mini_codex4lc`

- 环境文件优先级：
  1. CLI `--env-file`
  2. `MC4LC_ENV_FILE`
  3. `.env.mini_codex4lc`
  4. `.env`
- 默认路径：
  - `data/mini_codex4lc/`
  - `outputs/mini_codex4lc/`

### 3.3 共享模型配置

- `LLM_*`：跨项目通用模型配置。
- 本地 Ollama 默认走 OpenAI 兼容接口。
- 不允许引入 stub 降级逻辑；失败就抛异常。

## 4. 目录导航规则

### 4.1 `src / docs / tests` 对应关系

新增 `src/<package>/` 时，必须同步检查：

- 是否需要新增 `docs/<package>/`
- 是否需要新增 `tests/<package>/`
- 是否需要更新 `docs/SRC_MAP.md`
- 是否需要更新根目录 `README.md` 或 `Intro.md`

### 4.2 dataclass 管理规则

- dataclass 统一放到对应项目的 `model/` 目录。
- 一类一文件。
- `__init__.py` 只做导出聚合，不写业务逻辑。

### 4.3 LeetCode 业务边界

- `src/leetcode_core/` 负责：
  - 拉题
  - 归一化
  - 竞赛抓取
  - 提交
- `src/leetcode_multi_agent/` 与 `src/mini_codex4lc/` 只负责调用，不内嵌 LeetCode 具体抓取实现。

### 4.4 执行与工具边界

- 所有代码执行、对拍、shell 工具统一放 `src/execution/`。
- 所有 Agent 工具调用统一走 `src/tool_executor/`。
- 不允许业务层直接散落 `subprocess` 调用替代既有工具。
- 仓库级 `templates/` 只允许通过模板探索工具只读访问，不要在业务层手写自由文件读取逻辑。

## 5. 文档规范

- 文档统一使用中文。
- 字段说明不要只列字段名，至少补一句“用途/含义/典型取值”。
- 协议文档优先写：输入、输出、错误语义、边界约束。
- 文档中的路径要与当前仓库真实结构一致。

## 6. 测试规范

- 只对本次修改范围做定向测试。
- 新增能力至少补一个单元测试。
- 涉及真实网站或真实脚本时，除单元测试外，补一次实际跑通记录到 `docs/RUN_REPORT.md`。
- 提交前需要保证本次修改相关测试通过。

## 7. Git 规范

- 提交风格：`feat(scope): ...`、`fix(scope): ...`、`docs(scope): ...`。
- 禁止再使用 `feat(v2)` 这种过宽 scope。
- 本仓库要求中粒度提交：
  - 功能代码
  - 文档/索引
  - 清理/整理
  尽量分开提交。

## 8. 清理规则

可以清理：

- `__pycache__/`
- `.pytest_cache/`
- `*.egg-info/`
- 本地 SQLite 日志库和练习库（需要清空时）

不要随意清理：

- 用户自改的 `.env*`
- 用户手动保留的输出产物
- 与当前任务无关的配置文件

## 9. 常用入口

### 9.1 多 Agent

```bash
leetcode-ma --env-file .env.leetcode_multi_agent run --problem examples/problems/two_sum.json --backend openai
```

### 9.2 单 Agent

```bash
leetcode-ma-mini --env-file .env.mini_codex4lc run --problem examples/problems/two_sum.json --backend openai
```

### 9.3 Web 门户

```bash
leetcode-ma-web --host 127.0.0.1 --port 17890
```

### 9.4 最近 10 场竞赛抓取

```bash
/home/amax01/miniconda3/envs/leetcode-ma/bin/python scripts/fetch_recent_contests.py --limit 10
```
