---
name: semantic-sql-generation
description: >
  语义层 SQL 生成主 Skill（v3.3）。
  将用户自然语言问题转换为 SQL 的完整流程。
  采用 Agent-Driven 架构，将流程拆分为多 Agent 协作。
  核心目标：上下文隔离 + 统一日志采集 + 反馈闭环。
---

# Semantic SQL Generation Skill（v3.3）

## 目录结构

```
skills/semantic-sql-generation/          # Skill（静态，只读）
  ├── README.md                         # 快速入门
  ├── SKILL.md                          # 本文件（入口）
  ├── orchestrator.md                   # Orchestrator Prompt
  ├── agents/                           # Agent Prompt 模板
  │   ├── _template.md                  # 通用 Agent 模板
  │   ├── context-builder.md            # Step 0
  │   ├── gateway.md                      # Step 1
  │   ├── sql-generator.md              # Step 2
  │   ├── execution-sandbox.md        # Step 3
  │   ├── feedback-collector.md         # Step 4
  │   └── report.md                     # Step 5
  ├── phases/                           # 子 Skill（被 Agent 引用）
  │   ├── semantic-parse.md           # Phase 1
  │   ├── synonym-normalization.md    # Phase 1.5
  │   ├── routing-resolve.md          # Phase 2
  │   ├── clarification-gate.md       # Phase 2.5
  │   ├── field-scoping.md            # Phase 3.5
  │   ├── feedback-collection.md      # Phase 4
  │   ├── validate.md                 # Phase 4
  │   ├── retry-context.md            # Phase 4.5
  │   └── safe-output.md              # Phase 5
  └── scripts/                          # Python 脚本（被 Agent 调用）
      ├── __init__.py
      ├── registry.py                   # Registry 查询（必须，项目自己实现）
      ├── engine.py                     # 路由解析（必须，项目自己实现）
      ├── sql_generator.py            # SQL 生成（必须，项目自己实现）
      ├── execution_sandbox.py        # SQL 执行（必须，项目自己实现）
      ├── synonym_normalizer.py       # 同义词归一化（可选）
      ├── clarification_gate.py       # 澄清门（可选）
      ├── retry_context.py            # 重试逻辑（可选）
      ├── safety_check.py             # SafetyCheck（可选）
      ├── logger.py                   # 日志（可选）
      ├── cleanup.py                  # 日志清理（可选）
      ├── run_id_generator.py         # run-id 生成（可选）
      ├── orchestrator_runner.py      # Orchestrator 入口
      └── archive/                    # 已归档的 v3.1 脚本

语义层数据搭建/                          # 项目根目录（运行时数据）
  ├── runs/                             # 运行时数据（可写，.gitignore）
  │   └── {run-id}/
  ├── tests/                            # 测试（可写，Git 追踪）
  │   └── test_*.py
  └── ...
```

**注意**：`runs/` 和 `tests/` 在项目根目录，不在 Skill 内部。路径通过环境变量配置：

## 整体架构（Agent-Driven）

```
用户问题（自然语言）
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
    ├─ dispatch ──> ┌─────────────────────────┐
    │                 │ Step 4: Feedback         │
    │                 │ Collector Agent          │
    │                 │ ├─ 输入: step-3/result.json │
    │                 │ └─ 输出: step-4/feedback.json │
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

| Step | Agent | 文件 | 职责 | 输入 | 输出 |
|------|-------|------|------|------|------|
| Step 0 | ContextBuilder | `agents/context-builder.md` | 上下文补全、时间补全、指代消解 | `prompt.md` | `step-0/contextualized_query.json` |
| Step 1 | Gateway | `agents/gateway.md` | 意图识别、Ontology 路由、Clarification Gate | `step-0/contextualized_query.json` | `step-1/spec.json` |
| Step 2 | SQL Generator | `agents/sql-generator.md` | SQL 查询计划生成 | `step-1/spec.json` | `step-2a/sql_plan.json` |
| Step 3 | Execution Sandbox | `agents/execution-sandbox.md` | SQL 执行与自愈 | `step-2a/sql_plan.json` | `step-3/result.json` |
| Step 4 | Feedback Collector | `agents/feedback-collector.md` | 收集用户反馈、记录修正建议 | `step-3/result.json` | `step-4/feedback.json` |
| Step 5 | Report | `agents/report.md` | 安全输出、自然语言摘要 | `step-3/result.json` | `step-5/answer.md` |

## Orchestrator

Orchestrator 是主控 Agent，负责任务分发和状态管理：

- **文件**: `orchestrator.md`
- **通用模板**: `agents/_template.md`
- **职责**:
  - 创建 run 目录和 state.yaml
  - 按顺序 dispatch 子 Agent
  - 监控每个 Agent 的执行状态
  - 处理异常（Clarification、Error）
  - 汇总最终结果
  - 收集用户反馈（Phase 4），记录修正建议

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

  step-4/
    feedback.json                     # Feedback Collector 输出

  step-5/
    answer.md                         # Report Agent 输出

  blocked/                            # Clarification 中断保存
    state.json
    questions.json
    round_count.json                  # 澄清轮次计数
```

## 子 Skill 调用顺序

| 阶段 | 负责方 | 文件 | 说明 |
|------|--------|------|------|
| Step 0 | **Claude Agent** | `agents/context-builder.md` | ContextBuilder：上下文补全 |
| Step 1 | **Claude Agent** | `agents/gateway.md` | Gateway：意图识别、Ontology 路由 |
| Step 2 | **Claude Agent** | `agents/sql-generator.md` | SQL Generator：SQL 查询计划 |
| Step 3 | **Claude Agent** | `agents/execution-sandbox.md` | Execution Sandbox：SQL 执行与自愈 |
| Step 4 | **Claude Agent** | `agents/feedback-collector.md` | Feedback Collector：收集用户反馈 |
| Step 5 | **Claude Agent** | `agents/report.md` | Report：安全输出、自然语言摘要 |

## 初始化说明

> **重要**：本 Skill 提供 Agent Prompt 和文件契约，Python 脚本由**每个项目自己实现**。
> Skill 只声明脚本接口（输入、输出、职责），具体实现由项目决定。

### 必须实现的脚本

| 脚本 | 职责 | 接口 | 说明 |
|------|------|------|------|
| `scripts/registry.py` | Registry 查询 | `Registry.query_ontology(keywords)` | 必须，项目需实现 Registry 初始化 |
| `scripts/engine.py` | 路由解析 | `resolve(question, registry)` | 必须，项目需实现路由逻辑 |
| `scripts/sql_generator.py` | SQL 生成 | `generate_sql(spec)` | 必须，项目需实现 SQL 生成 |
| `scripts/execution_sandbox.py` | SQL 执行 | `execute(sql_plan)` | 必须，项目需实现 SQL 执行 |

### 可选脚本

| 脚本 | 职责 | 接口 | 说明 |
|------|------|------|------|
| `scripts/synonym_normalizer.py` | 同义词归一化 | `normalize(text)` | 可选，项目按需实现 |
| `scripts/clarification_gate.py` | 澄清门 | `evaluate(spec)` | 可选，项目按需实现 |
| `scripts/retry_context.py` | 重试逻辑 | `retry(sql, error)` | 可选，项目按需实现 |
| `scripts/safety_check.py` | SafetyCheck | `check(output, ground_truth)` | 可选，项目按需实现 |
| `scripts/logger.py` | 日志 | `get_logger(phase, run_id)` | 可选，项目按需实现 |

### 脚本接口示例

```python
# scripts/registry.py
class Registry:
    def __init__(self, registry_dir: str):
        \"\"\"初始化 Registry，加载索引文件。\"\"\"
        pass

    def query_ontology(self, keywords: list[str]) -> list[dict]:
        \"\"\"根据关键词查询 Ontology 节点。\"\"\"
        pass

    def query_metrics(self, keywords: list[str]) -> list[dict]:
        \"\"\"根据关键词查询指标。\"\"\"
        pass

    def query_tables(self, ontology_nodes: list[str]) -> list[dict]:
        \"\"\"根据 Ontology 节点查询表。\"\"\"
        pass

    def query_fields(self, table: str) -> list[dict]:
        \"\"\"根据表名查询字段。\"\"\"
        pass
```

```python
# scripts/engine.py
class ResolutionEngine:
    def __init__(self, registry: Registry):
        self.registry = registry

    def resolve(self, question: str) -> dict:
        \"\"\"将自然语言问题解析为 SemanticTaskSpec。\"\"\"
        pass
```

```python
# scripts/sql_generator.py
def generate_sql(spec: dict) -> dict:
    \"\"\"根据 SemanticTaskSpec 生成 SQLPlan。\"\"\"
    pass
```

```python
# scripts/execution_sandbox.py
def execute(sql_plan: dict) -> dict:
    \"\"\"执行 SQL，返回 ExecutionResult。\"\"\"
    pass
```

### 初始化检查清单

项目接入本 Skill 时，需完成以下初始化：

- [ ] 实现 `scripts/registry.py`，加载项目自己的 Registry 数据
- [ ] 实现 `scripts/engine.py`，完成路由解析逻辑
- [ ] 实现 `scripts/sql_generator.py`，完成 SQL 生成逻辑
- [ ] 实现 `scripts/execution_sandbox.py`，完成 SQL 执行逻辑
- [ ] （可选）实现 `scripts/synonym_normalizer.py`，加载项目同义词库
- [ ] （可选）实现 `scripts/clarification_gate.py`，配置澄清规则
- [ ] （可选）实现 `scripts/retry_context.py`，配置重试策略
- [ ] （可选）实现 `scripts/safety_check.py`，配置安全检查规则
- [ ] （可选）实现 `scripts/logger.py`，配置日志格式和存储
  - 必须支持 `get_logger(phase, run_id)` 接口
  - run_id 传入时，日志写入 `runs/{run-id}/logs/scripts/`

## 使用方式

### 完整流程（Agent-Driven）

```bash
# 入口：启动 Orchestrator，内部自动 dispatch 子 Agent
python -m src.orchestrator "昨天订单成交金额"

# 详细日志
python -m src.orchestrator "昨天订单成交金额" --verbose
```

### 分步调试（手动 dispatch）

```bash
# Step 0: ContextBuilder
claude skill semantic-sql-generation/context-builder "runs/{run-id}/prompt.md"

# Step 1: Gateway
claude skill semantic-sql-generation/gateway "runs/{run-id}/step-0/contextualized_query.json"

# Step 2: SQL Generator
claude skill semantic-sql-generation/sql-generator "runs/{run-id}/step-1/spec.json"

# Step 3: Execution Sandbox
claude skill semantic-sql-generation/execution-sandbox "runs/{run-id}/step-2a/sql_plan.json"

# Step 4: Feedback Collector
claude skill semantic-sql-generation/feedback-collector "runs/{run-id}/step-3/result.json"

# Step 5: Report
claude skill semantic-sql-generation/report "runs/{run-id}/step-3/result.json"
```

### 详细日志

```bash
python -m src.orchestrator "昨天订单成交金额" --verbose
```

## 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| v3.0 | 2026-07-01 | LLM + py 混合架构 |
| v3.1 | 2026-07-01 | 新增 Phase 1.5/2.5/3.5/4.5/5，增强可靠性边界 |
| **v3.2** | **2026-07-02** | **Agent-Driven 架构，Prompt 驱动，上下文隔离** |
| **v3.3** | **2026-07-06** | **新增 Phase 4: Feedback Collection，final_output.json 增加 feedback 字段** |
