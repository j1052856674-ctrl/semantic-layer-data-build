---
name: run-centric-logging
metadata:
  type: project
  created: 2026-07-02
  updated: 2026-07-02
  bridge: false
---

# Run-Centric 统一日志采集

## 背景

Agent-Driven 架构（v3.2）中，日志采集存在分散问题：
- Script 层日志按日期归档，不知道属于哪个 run
- Agent 层没有统一约束，格式不统一
- Orchestrator 层只有 `run-log.md` 概念，没有实现

## 方案

**以 Run 为维度聚合日志**，Agent 只输出主观信息，Orchestrator 补充客观指标，三层兜底保证日志不丢失。

## 核心设计

### 1. Run 目录结构

```
runs/{run-id}/
  state.yaml           # 全局状态
  prompt.md            # 用户原始问题
  run-log.md           # 统一执行日志（汇总）
  step-{n}/
    output.json
    agent-log.json     # Agent 日志摘要
  logs/
    scripts/           # Script 日志
```

### 2. 日志分层

| 层级 | 来源 | 内容 |
|------|------|------|
| Agent 层 | Agent | thinking_summary, status, clarification_required |
| Orchestrator 层 | Orchestrator | duration_ms, timestamp, token |
| Script 层 | Python | 结构化日志（JSON Lines） |

### 3. 三层兜底

```
Layer 1: Agent 输出日志摘要 → Orchestrator 解析
    ↓ 失败
Layer 2: Orchestrator 自动生成基础日志
    ↓ 失败
Layer 3: 记录到 stderr + 标记 state.yaml
```

### 4. 防幻觉

- Agent 只输出主观信息（thinking_summary、status）
- 客观指标（duration_ms、timestamp）由 Orchestrator 采集
- 避免 Agent 编造 token 数、耗时等数据

## 关键文件

- `scripts/logger.py` — 支持 run_id 参数
- `scripts/run_id_generator.py` — run-id 生成（含冲突检测）
- `scripts/cleanup.py` — 日志清理（支持 retain 标记）
- `agents/_template.md` — Agent 日志摘要约束模板
- `agents/orchestrator.md` — 三层兜底机制

## 测试

- `tests/test_run_centric_logging.py` — 5 项测试全部通过

## 相关

- [[architecture-map]]
- [[project-status]]
