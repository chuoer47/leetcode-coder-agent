# Template Library 契约（v2）

本文档定义 `templates/` 的目录结构、索引协议与检索路径。

## 1. 目标

- 为 Agent 提供“全面算法竞赛模板库”。
- 保持模板可检索、可追溯、可测试。
- 支持两类来源：本地自研 + 外部高质量库镜像。

## 2. 目录结构

- `templates/core/`
  - 本地维护的高频模板。
- `templates/vendor/pyrival/`
  - PyRival 模板镜像（MIT）。
- `templates/vendor/atcoder/`
  - ac-library-python 模板镜像（CC0-1.0）。
- `templates/vendor/licenses/`
  - 外部来源许可证文本。
- `templates/knowledge/oi_wiki/`
  - OI Wiki 风格知识卡片。
- `templates/index/`
  - 机器可读索引与路由规则。
- `templates/tests/`
  - 模板库测试样例（如有）。

## 3. 索引文件

### 3.1 `template_index.json`

- `schema_version`: 固定 `v2`
- `templates[]`:
  - `template_id`
  - `rel_path`
  - `origin` (`custom/vendor_pyrival/vendor_atcoder`)
  - `license`
  - `source_repo`
  - `topics[]`
  - `tags[]`
  - `description`
  - `language`
  - `quality_tier`

### 3.2 `topic_map.json`

- `schema_version`: 固定 `v2`
- `topics[]`:
  - `topic_id`
  - `title`
  - `keywords[]`
  - `template_ids[]`

### 3.3 `routing_rules.json`

- `schema_version`: 固定 `v2`
- `rules[]`:
  - `topic_id`
  - `keywords[]`
  - `priority`

### 3.4 `phase_report.json`

- `schema_version`: 固定 `v2`
- `total_templates`
- `phase_status`
- `thresholds`

## 4. 检索路径（TemplateScout）

优先路径：

1. `templates/README.md`
2. `templates/index/routing_rules.json`
3. `templates/index/topic_map.json`
4. `templates/index/template_index.json`
5. 具体模板 `.py`

当索引路由命中时，`template_retrieve` 可直接返回模板代码；未命中再回退 LLM + shell 探索。

## 5. 生成脚本

- `scripts/template_library/build_competitive_library.py`

作用：

- 同步外部模板镜像。
- 生成索引文件与 OI Wiki 知识卡片。
- 重写 `templates/README.md` 统计与导航。
