# Sandbox Runner 协议（v1）

## 1. 目标

定义代码执行沙盒的统一行为，覆盖：

- 题解代码评测执行
- 测试脚本生成执行

当前实现目录：`src/execution/`

## 2. 执行后端

- `process`：直接子进程（仅开发调试）
- `nsjail`：轻量隔离执行（推荐）
- `auto`：有 `nsjail` 则用 `nsjail`，否则 `process`

## 3. 策略字段

- `sandbox_backend`
- `sandbox_nsjail_path`
- `sandbox_memory_limit_mb`
- `sandbox_max_cpus`
- `sandbox_max_processes`
- `sandbox_max_open_files`
- `sandbox_disable_network`
- `sandbox_rootless_compat`
- `sandbox_fail_on_degrade`
- `sandbox_uid`
- `sandbox_gid`

补充约定：

- `sandbox_nsjail_path` 支持三层解析顺序：
  - 显式路径（绝对/相对）
  - `PATH` 查找
  - 与当前 Python 解释器同目录查找（如 conda 环境内 `bin/nsjail`）

## 4. 执行输入

统一输入：

- `script_path`
- `args`
- `timeout_seconds`
- `cwd`

## 5. 执行输出

`SandboxExecResult`：

- `backend`
- `command`
- `returncode`
- `stdout`
- `stderr`
- `elapsed_ms`
- `timed_out`
- `sandbox_degraded`
  - `true` 表示策略为 `auto` 且 `nsjail` 不可用，本次已降级到 `process`。
- `degrade_reason`
  - 降级原因文本；未降级时为空字符串。

## 6. 失败语义

- 配置错误：抛 `SandboxConfigError`
- 降级阻断：当 `sandbox_backend=auto` 且 `sandbox_fail_on_degrade=1`，若 `nsjail` 不可用则抛 `SandboxConfigError`
- 超时：`timed_out=true` 且 `returncode=124`
- 子进程失败：`returncode!=0`，由调用方解释错误语义

## 7. 安全边界说明

`nsjail` 为轻量隔离方案，当前版本主要依赖资源限制与命名空间能力。
生产环境需确保：

- 主机安装并可用 `nsjail`
- `sandbox_backend=nsjail`
- 禁网策略开启

`sandbox_rootless_compat` 行为：

- `1`（默认）：兼容无特权宿主机，关闭 `newns/newnet/newuts` 相关 clone 操作；可运行性更好，但隔离强度降低。
- `0`：严格模式，启用 `chroot` 和 `iface_no_lo`；需要宿主机具备对应权限能力。
