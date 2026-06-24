# 提示词配置说明

## 1. 目录结构

- `src/multi_agent/prompts/config.json`：提示词配置入口。
- `src/multi_agent/prompts/templates/*.md`：系统提示词模板。
- `src/multi_agent/prompts/loader.py`：配置解析与模板读取。

## 2. 配置格式

`config.json` 结构：

```json
{
  "schema_version": "v1",
  "default_profile": "default",
  "profiles": {
    "default": {
      "solver_system": "templates/solver_system.md",
      "reviewer_system": "templates/reviewer_system.md"
    }
  }
}
```

约束：

1. `profiles` 必须为对象。
2. 每个提示词键必须映射到 `.md` 文件路径。
3. 支持多个 profile，便于不同策略切换。

## 3. 切换方式

优先级：

1. `MA_PROMPT_CONFIG_PATH`（指定配置文件）
2. `MA_PROMPT_PROFILE`（指定 profile）
3. 使用默认配置与 `default_profile`

## 4. 使用方式

Agent 模块通过 `from multi_agent.prompts import ...` 获取系统提示词，不再依赖单文件硬编码字符串。

## 5. Schema 注入

提示词模板支持 `{schema}` 占位符：

- 运行时调用 `generate_schema_text()` 从 Pydantic 模型生成 JSON Schema 文本。
- 替换模板中的 `{schema}` 占位符。
- LLM 看到完整字段结构（包括嵌套模型的递归展开），减少格式漂移。
- 模型字段变更时，提示词自动同步，无需手动更新模板中的字段列表。

## 6. 维护建议

1. 每次修改提示词建议同步记录到 `docs/DEVELOPMENT_LOG.md`。
2. 新增 profile 时同时补充回归测试。
3. 提示词模板优先使用 Markdown，避免长字符串拼接。
