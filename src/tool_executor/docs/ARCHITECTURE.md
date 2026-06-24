# tool_executor 架构说明

## 1. 角色定位

`tool_executor` 负责把仓库中的各种工具能力组织成统一体系。

它解决的核心问题是：

- 工具从哪里注册？
- 调用时如何查找？
- 如何区分不同类别的工具？
- 如何把执行结果标准化返回给 Agent？

## 2. 子包结构

```
src/tool_executor/
├── model/              # Pydantic v2 数据模型
│   ├── tool_call_request.py    # ToolCallRequest
│   ├── tool_call_result.py     # ToolCallResult
│   ├── tool_definition.py      # ToolDefinition
│   ├── tool_error.py           # ToolError
│   ├── tool_route_decision.py  # ToolRouteDecision
│   └── tool_runtime_context.py # ToolRuntimeContext
├── registry.py         # 工具注册与查找
├── router.py           # 工具名解析与路由
├── executor.py         # 执行编排
├── loader.py           # 配置加载（tools.v2.json）
├── adapters.py         # 适配器层
├── service.py          # 业务层服务入口 + @tool_method 装饰器
├── template_scout.py   # 模板检索子流程
├── constants.py        # 常量
└── errors.py           # 异常定义
```

## 3. 三层结构

### 3.1 ToolRegistry

- 负责注册与查找。
- 工具定义主要来自：`config/tools.v2.json`。
- 统一描述：
  - 工具名
  - 参数模式
  - 是否需要运行上下文
  - 工具类别

### 3.2 ToolRouter

- 负责把工具名解析为具体执行目标。
- 典型路由目标：
  - `execution` 适配器
  - `core` 适配器
  - `multi_agent` 存储/记忆适配器
  - 特殊工具（如模板检索）

### 3.3 执行编排层

- 负责统一调用工具。
- 统一生成 `ToolCallResult`（Pydantic 模型）。
- 对系统操作类工具做策略控制与错误包装。

## 4. 关键模块

### 4.1 配置加载

- `loader.py`
- 从 JSON 加载工具定义并构建注册表。

### 4.2 服务入口

- `service.py`
- 面向业务层提供轻量服务接口。
- `react_agent` 与 `multi_agent` 主要通过这层发起工具调用。
- `@tool_method` 装饰器消除样板代码：自动参数提取、invoke、deserialize。
- service.py 从 735 行降到 472 行。

### 4.3 适配器层

- `adapters.py`
- 把现有项目中的真实能力适配成统一工具接口。

### 4.4 模板检索子流程

- `template_scout.py`
- 负责在模板库中做只读探索，并把相关模板代码打包返回主 Agent。

### 4.5 数据模型

- `model/`
- 使用 Pydantic v2 BaseModel。
- 所有工具相关数据结构（请求、结果、定义、错误、路由决策、运行时上下文）统一定义在此。

## 5. 典型调用链

1. Agent 给出工具名和参数。
2. `ToolExecutionService` 接收请求。
3. `ToolRegistry` 校验工具是否存在。
4. `ToolRouter` 决定目标适配器或特殊处理链路。
5. 执行编排层调用真实工具。
6. 返回统一的 `ToolCallResult`。
7. 上层把结果写入轨迹并继续推理。

## 6. 与 execution 的分工

两者边界非常重要：

- `tool_executor`
  - 管理“工具系统”。
- `execution`
  - 提供“真实执行能力”。

也就是说：

- `tool_executor` 解决“调用哪个工具、怎么路由、怎么统一协议”。
- `execution` 解决“工具背后到底怎么执行”。

## 7. 设计原则

- 工具名稳定，避免一处改名引发全链路漂移。
- 工具协议显式，避免业务层自己猜字段。
- 工具定义配置化，便于新增工具或做 profile 裁剪。
- 风险更高的工具必须显式区分，并保留运行上下文与审计信息。

## 8. 当前扩展点

- 新增工具类别。
- 新增更细粒度的工具白名单与 profile。
- 为模板检索、搜索、RAG 等能力增加子流程工具。
- 为 Web 或 benchmark 暴露更稳定的调用面。
