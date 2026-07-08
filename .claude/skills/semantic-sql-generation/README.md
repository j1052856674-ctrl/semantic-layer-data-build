# Semantic SQL Generation

> 语义层 SQL 生成（v3.2）
> Agent-Driven 架构，Prompt 驱动

## 快速开始

### 完整流程

```bash
python -m src.orchestrator "昨天订单成交金额"
```

### 分步执行

```bash
# Step 0: ContextBuilder
claude skill semantic-sql-generation/context-builder "昨天订单成交金额"

# Step 1: Gateway
claude skill semantic-sql-generation/gateway "runs/{run-id}/step-0/contextualized_query.json"

# Step 2: SQL Generator
claude skill semantic-sql-generation/sql-generator "runs/{run-id}/step-1/spec.json"

# Step 3: Execution Sandbox
claude skill semantic-sql-generation/execution-sandbox "runs/{run-id}/step-2a/sql_plan.json"

# Step 5: Report
claude skill semantic-sql-generation/report "runs/{run-id}/step-3/result.json"
```

## 目录结构

```
skills/semantic-sql-generation/
  ├── README.md                         # 本文件
  ├── SKILL.md                          # 主入口
  ├── orchestrator.md                   # Orchestrator Prompt
  ├── agents/                           # Agent Prompt 模板
  │   ├── _template.md                  # 通用 Agent 模板
  │   ├── context-builder.md            # Step 0
  │   ├── gateway.md                      # Step 1
  │   ├── sql-generator.md              # Step 2
  │   ├── execution-sandbox.md        # Step 3
  │   └── report.md                     # Step 5
  ├── phases/                           # 子 Skill（被 Agent 引用）
  │   ├── semantic-parse.md
  │   ├── synonym-normalization.md
  │   ├── routing-resolve.md
  │   ├── clarification-gate.md
  │   ├── field-scoping.md
  │   ├── retry-context.md
  │   ├── validate.md
  │   └── safe-output.md
  └── scripts/                          # Python 脚本（被 Agent 调用）
      └── ...
```

## 架构图

```
用户问题
    │
    ▼
┌────────────────────────────────────────┐
│ Orchestrator Agent（主控）              │
│ ├─ 创建 run 目录和 state.yaml           │
│ └─ dispatch 子 Agent                   │
└────────────────────────────────────────┘
    │
    ├─ dispatch ──> ┌─────────────────────────┐
    │                 │ Step 0: ContextBuilder   │
    │                 │ Agent                    │
    │                 │ ├─ 输入: prompt.md       │
    │                 │ └─ 输出: step-0/contextualized_query.json │
    │                 └─────────────────────────┘
    │
    ├─ dispatch ──> ┌─────────────────────────┐
    │                 │ Step 1: Gateway Agent    │
    │                 │ ├─ 输入: step-0/contextualized_query.json │
    │                 │ └─ 输出: step-1/spec.json │
    │                 └─────────────────────────┘
    │
    ├─ dispatch ──> ┌─────────────────────────┐
    │                 │ Step 2: SQL Generator    │
    │                 │ Agent                    │
    │                 │ ├─ 输入: step-1/spec.json │
    │                 │ └─ 输出: step-2a/sql_plan.json │
    │                 └─────────────────────────┘
    │
    ├─ dispatch ──> ┌─────────────────────────┐
    │                 │ Step 3: Execution        │
    │                 │ Sandbox Agent            │
    │                 │ ├─ 输入: step-2a/sql_plan.json │
    │                 │ └─ 输出: step-3/result.json │
    │                 └─────────────────────────┘
    │
    └─ dispatch ──> ┌─────────────────────────┐
                      │ Step 5: Report Agent     │
                      │ ├─ 输入: step-3/result.json │
                      │ └─ 输出: step-5/answer.md │
                      └─────────────────────────┘
```

## Agent 定义

每个 Agent 是一个 **Prompt**，镶嵌在 `agents/` 目录下：

| Step | Agent | 文件 | 职责 |
|------|-------|------|------|
| Step 0 | ContextBuilder | `agents/context-builder.md` | 上下文补全、时间补全、指代消解 |
| Step 1 | Gateway | `agents/gateway.md` | 意图识别、Ontology 路由、Clarification Gate |
| Step 2 | SQL Generator | `agents/sql-generator.md` | SQL 查询计划生成 |
| Step 3 | Execution Sandbox | `agents/execution-sandbox.md` | SQL 执行与自愈 |
| Step 5 | Report | `agents/report.md` | 安全输出、自然语言摘要 |

## 文件传递契约

```
runs/{run-id}/
  state.yaml                          # 全局状态（带文件锁）
  prompt.md                           # 用户原始问题
  run-log.md                          # 统一执行日志
  registry-snapshot.json              # Registry 快照（只读）

  step-0/
    contextualized_query.json         # ContextBuilder 输出

  step-1/
    spec.json                         # Gateway 输出（SemanticTaskSpec）

  step-2a/
    sql_plan.json                     # SQL Generator 输出

  step-3/
    result.json                       # Execution Sandbox 输出

  step-5/
    answer.md                         # Report Agent 输出

  blocked/                            # Clarification 中断保存
    state.json
    questions.json
    round_count.json                  # 澄清轮次计数
```

## 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| v3.0 | 2026-07-01 | LLM + py 混合架构 |
| v3.1 | 2026-07-01 | 新增 Phase 1.5/2.5/3.5/4.5/5，增强可靠性边界 |
| **v3.2** | **2026-07-02** | **Agent-Driven 架构，Prompt 驱动，上下文隔离** |
