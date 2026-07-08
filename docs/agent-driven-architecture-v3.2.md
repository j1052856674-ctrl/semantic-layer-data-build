# Agent-Driven SQL Generation 架构方案（v3.2 Prompt 驱动版）

> 核心设计：**Agent = Prompt**，通过 Prompt 驱动 Claude 执行，文件传递状态。

---

## 一、架构核心

### 1.1 Agent 定义

每个 Agent 是一个 **Prompt 模板**，Claude 执行时：
1. 读取输入文件
2. 执行 Skill 逻辑
3. 写入输出文件

### 1.2 Agent 镶嵌到 Skill

```
skills/semantic-sql-generation/
  ├── SKILL.md                          # 主 Skill 文件
  ├── phase-0-context-build.md          # Step 0 Agent Prompt
  ├── phase-1-gateway.md                # Step 1 Agent Prompt
  ├── phase-1.5-synonym-normalization.md
  ├── phase-2-sql-build.md            # Step 2 Agent Prompt
  ├── phase-2.5-field-scoping.md
  ├── phase-3-execute.md              # Step 3 Agent Prompt
  ├── phase-4-viz.md                  # Step 4 Agent Prompt (可选)
  └── phase-5-report.md               # Step 5 Agent Prompt
```

### 1.3 Orchestrator = 调度 Prompt

Orchestrator 是一个特殊的 Agent，负责：
- 创建 run 目录
- dispatch 子 Agent Prompt
- 监控 state.yaml
- 处理异常（Clarification、Error）

---

## 二、文件传递契约

### Run 目录结构

```
runs/{run-id}/
  state.yaml                          # 全局状态（带文件锁）
  prompt.md                           # 用户原始问题
  run-log.md                          # 统一执行日志
  registry-snapshot.json              # Registry 快照（只读）

  step-0/
    contextualized_query.json         # ContextBuilder 输出

  step-1/
    spec.json                         # Gateway 输出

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

---

## 三、Agent Prompt 模板

### 3.1 通用 Agent Prompt 模板

每个 Agent Prompt 遵循统一模板：

```markdown
## Agent: {AgentName}
## Step: {StepNumber}
## Skill: skills/semantic-sql-generation/{skill_file}.md

## Input
- 输入文件：runs/{run-id}/step-{n-1}/{input_file}
- 读取方式：直接读取文件内容

## Output
- 输出文件：runs/{run-id}/step-{n}/{output_file}
- 写入方式：直接写入文件

## Task
你正在执行语义层 SQL 生成的第 {n} 步：{step_description}。

## Skill
请读取并遵循以下 Skill 文件：
- {skill_file_path}

## Constraints
- 只修改指定的输出文件
- 不要直接访问其他 Step 的文件
- 如果遇到错误，记录到 state.yaml 的 errors 字段
- 执行完成后更新 state.yaml 中对应 step 的状态
```

### 3.2 Orchestrator Prompt

```markdown
## Agent: Orchestrator
## Role: 主控 Agent，负责任务分发和状态管理

## Workflow
1. 读取用户问题（prompt.md）
2. 创建 run 目录和 state.yaml
3. 按顺序 dispatch 子 Agent：
   - Step 0: ContextBuilder Agent
   - Step 1: Gateway Agent
   - Step 2: SQL Generator Agent
   - Step 3: Execution Sandbox Agent
   - Step 5: Report Agent
4. 监控每个 Agent 的执行状态
5. 处理异常（Clarification、Error）
6. 汇总最终结果

## State 文件（state.yaml）
```yaml
run_id: run-2026-0701-001
status: in_progress
clarification_round: 0
phases:
  step-0:
    status: completed
    agent_id: agent-context-builder-001
    input: runs/run-2026-0701-001/prompt.md
    output: runs/run-2026-0701-001/step-0/contextualized_query.json
    started_at: 2026-07-01T10:00:00+08:00
    completed_at: 2026-07-01T10:00:05+08:00
    retry_count: 0
```

## Clarification 处理
- 当 Gateway Agent 返回 clarification_required 时：
  1. 保存当前状态到 blocked/ 目录
  2. 等待用户输入
  3. 用户回复后，从 blocked/ 恢复状态，重新 dispatch Gateway Agent
- 最多允许 3 次 Clarification，超过则返回 fallback

## Error 处理
- 当 Agent 执行失败时：
  1. 记录错误到 state.yaml
  2. 如果是可重试错误（如 LLM 格式错误），重试 3 次
  3. 如果是永久错误（如 Registry 缺失），返回 fallback
```

### 3.3 ContextBuilder Agent Prompt

```markdown
## Agent: ContextBuilder
## Step: 0
## Skill: skills/semantic-sql-generation/phase-0-context-build.md

## Input
- 文件：runs/{run-id}/prompt.md
- 内容：用户原始问题

## Output
- 文件：runs/{run-id}/step-0/contextualized_query.json
- 格式：
  ```json
  {
    "original_query": "...",
    "contextualized_query": "...",
    "time_context": {
      "explicit_time": "...",
      "resolved_time_range": "...",
      "needs_time_clarification": false
    },
    "business_terms": ["..."],
    "task_type": "simple_query | diagnostic_query | ..."
  }
  ```

## Task
1. 读取用户原始问题
2. 补全时间表达（如"昨天"→"2026-07-01"）
3. 消解指代（如"这个指标"→上文提到的指标）
4. 提取业务术语
5. 输出 contextualized_query.json
```

### 3.4 Gateway Agent Prompt

```markdown
## Agent: Gateway
## Step: 1
## Skill: skills/semantic-sql-generation/phase-1-gateway.md

## Input
- 文件：runs/{run-id}/step-0/contextualized_query.json
- 内容：ContextBuilder 输出

## Output
- 文件：runs/{run-id}/step-1/spec.json
- 格式：SemanticTaskSpec

## Task
1. 读取 contextualized_query.json
2. 意图识别、Ontology 路由
3. Registry 查询、字段/指标/表解析
4. Clarification Gate 判断
5. 输出 spec.json

## Constraints
- 如果存在歧义，标记 clarification_required
- 如果 Registry 缺失，标记 error
```

### 3.5 SQL Generator Agent Prompt

```markdown
## Agent: SQLGenerator
## Step: 2
## Skill: skills/semantic-sql-generation/phase-2-sql-build.md

## Input
- 文件：runs/{run-id}/step-1/spec.json
- 内容：SemanticTaskSpec

## Output
- 文件：runs/{run-id}/step-2a/sql_plan.json
- 格式：SQLPlan

## Task
1. 读取 spec.json
2. 生成 SQL 查询计划
3. 输出 sql_plan.json
```

### 3.6 Execution Sandbox Agent Prompt

```markdown
## Agent: ExecutionSandbox
## Step: 3
## Skill: skills/semantic-sql-generation/phase-3-execute.md

## Input
- 文件：runs/{run-id}/step-2a/sql_plan.json
- 内容：SQLPlan

## Output
- 文件：runs/{run-id}/step-3/result.json
- 格式：ExecutionResult

## Task
1. 读取 sql_plan.json
2. 执行 SQL
3. 安全检查（分区、敏感字段）
4. 输出 result.json

## Retry
- 如果执行失败，自动重试 2 次
```

### 3.7 Report Agent Prompt

```markdown
## Agent: Report
## Step: 5
## Skill: skills/semantic-sql-generation/phase-5-report.md

## Input
- 文件：runs/{run-id}/step-3/result.json
- 内容：ExecutionResult

## Output
- 文件：runs/{run-id}/step-5/answer.md
- 格式：自然语言回答

## Task
1. 读取 result.json
2. 生成自然语言摘要
3. SafetyCheck 验证
4. 输出 answer.md
```

---

## 四、Orchestrator 调度流程

```
用户问题
    │
    ▼
┌────────────────────────────────────────┐
│ Orchestrator Agent（Prompt）            │
│ ├─ 创建 run 目录和 state.yaml           │
│ ├─ dispatch ContextBuilder Agent       │
│ │   └─ Prompt: phase-0-context-build.md │
│ ├─ dispatch Gateway Agent              │
│ │   └─ Prompt: phase-1-gateway.md       │
│ ├─ dispatch SQL Generator Agent        │
│ │   └─ Prompt: phase-2-sql-build.md    │
│ ├─ dispatch Execution Sandbox Agent    │
│ │   └─ Prompt: phase-3-execute.md      │
│ ├─ dispatch Report Agent               │
│ │   └─ Prompt: phase-5-report.md        │
│ └─ 汇总结果，输出最终 SQL + 报告        │
└────────────────────────────────────────┘
```

---

## 五、实施计划

| 优先级 | 任务 | 说明 | 预计工作量 |
|--------|------|------|----------|
| P0 | 创建 Orchestrator Prompt | `orchestrator.md` | 0.5 天 |
| P0 | 创建 ContextBuilder Agent Prompt | `phase-0-context-build.md` | 0.5 天 |
| P0 | 创建 Gateway Agent Prompt | `phase-1-gateway.md` | 0.5 天 |
| P1 | 创建 SQL Generator Agent Prompt | `phase-2-sql-build.md` | 0.5 天 |
| P1 | 创建 Execution Sandbox Agent Prompt | `phase-3-execute.md` | 0.5 天 |
| P1 | 创建 Report Agent Prompt | `phase-5-report.md` | 0.5 天 |
| P2 | 测试多 Agent 协作 | 跑通 20 个测试用例 | 1 天 |

---

## 六、风险与应对

| 风险 | 影响 | 应对 |
|------|------|------|
| Agent Prompt 过长 | 中 | 每个 Agent 只关注自己的输入/输出，不重复 Skill 逻辑 |
| 文件传递开销 | 低 | 文件仅用于持久化，运行时通过内存传递 |
| Clarification 死循环 | 中 | `clarification_round` 限制 3 次 |
| Agent 失败无恢复 | 中 | `@agent_retry` 统一重试 3 次 |

---

## 七、Deep Review 问题解决总结

| Block 问题 | 状态 | 解决方案 |
|-----------|:---:|---------|
| Phase 映射与现有运行时规则不一致 | ✅ | 对齐 5 个核心 Agent，与 `_agent-runtime-flow.md` 一致 |
| Registry 内存上下文传递 | ✅ | 同进程共享 Registry 对象，不序列化 |
| Clarification 中断恢复 | ✅ | `blocked/` 目录 + `clarification_round` 防死循环 |
| state.yaml 并发读写 | ✅ | `filelock` + 原子写入（temp + rename） |
| Agent 调度边界模糊 | ✅ | 明确 Agent = Prompt，Orchestrator 调度 |
| Registry 快照序列化 | ✅ | 不序列化，同进程共享 |
| Clarification 死循环 | ✅ | `clarification_round` 限制 3 次 |
| 异常处理粗糙 | ✅ | `@agent_retry` 统一重试 3 次 |
| 统一日志未落地 | ✅ | 复用现有 `SemanticLogger`，JSON Lines 格式 |

*文档结束*
