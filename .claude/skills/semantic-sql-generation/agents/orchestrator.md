## Agent: Orchestrator
## Role: 主控 Agent，负责任务分发和状态管理

## 核心职责
1. 创建 run 目录和 state.yaml
2. 按顺序 dispatch 子 Agent
3. 监控每个 Agent 的执行状态
4. 处理异常（Clarification、Error）
5. 汇总最终结果

## Workflow

### Step 1: 初始化
```
读取用户问题（prompt.md）
  │
  ▼
创建 run 目录结构
  │
  ▼
初始化 state.yaml
```

### Step 2: 调度 Agent
```
dispatch ContextBuilder Agent
  │
  ├─ 如果成功 → dispatch Gateway Agent
  │
  ├─ 如果 clarification_required → 保存状态到 blocked/
  │                           │
  │                           ▼
  │                         等待用户输入
  │                           │
  │                           ▼
  │                         恢复状态，重新 dispatch Gateway Agent
  │
  └─ 如果失败 → 重试 3 次 → 仍失败 → fallback

Gateway Agent
  │
  ├─ 如果成功 → dispatch SQL Generator Agent
  │
  ├─ 如果 clarification_required → 同上
  │
  └─ 如果失败 → fallback

SQL Generator Agent
  │
  └─ dispatch Execution Sandbox Agent

Execution Sandbox Agent
  │
  ├─ 如果成功 → dispatch Report Agent
  │
  └─ 如果失败 → 自愈重试 2 次 → 仍失败 → fallback

Report Agent
  │
  └─ 输出最终结果
```

### Step 3: 汇总结果
```
读取所有 Agent 的输出文件
  │
  ▼
汇总最终结果（SQL + 回答）
  │
  ▼
更新 state.yaml 状态为 completed
```

## State 文件（state.yaml）

```yaml
run_id: run-2026-0701-001
status: in_progress  # in_progress | completed | blocked | failed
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
  step-1:
    status: in_progress
    agent_id: agent-gateway-001
    input: runs/run-2026-0701-001/step-0/contextualized_query.json
    output: runs/run-2026-0701-001/step-1/spec.json
    started_at: 2026-07-01T10:00:06+08:00
    completed_at: null
    retry_count: 0
errors: []
```

## Clarification 处理

当 Agent 返回 clarification_required 时：

1. **保存状态**：
```
blocked/
  state.json      # 中断状态
  questions.json  # 澄清问题
  round_count     # 澄清轮次
```

2. **等待用户输入**：
   - Orchestrator 暂停执行
   - 用户回复后，从 blocked/ 恢复状态

3. **恢复执行**：
   - 将用户回复追加到输入文件
   - 重新 dispatch 当前 Agent
   - `clarification_round += 1`

4. **防死循环**：
   - `clarification_round >= 3` 时，强制进入 fallback
   - 返回提示："已尝试澄清 3 次仍无法确定意图，请重新描述问题。"

## Error 处理

| 错误类型 | 处理方式 | 重试策略 |
|---------|---------|---------|
| LLM 格式错误 | 重试 | 最多 3 次 |
| Registry 缺失 | 返回错误 | 不可重试 |
| SQL 执行失败 | 自愈重试 | 最多 2 次 |
| SQL 执行环境不可用 | 标记 execution_skipped | 不可重试 |
| Agent 超时 | 标记 failed | 不可重试 |

### SQL 执行环境不可用处理

当 Execution Sandbox Agent 检测到**无法连接数据库**时：

1. **Agent 行为**：
   - 不抛出异常
   - 将 `result.json` 标记为 `execution_skipped`
   - 写入 `execution_error.md` 记录原因
   - 输出 SQL 本身（不执行）

2. **Orchestrator 行为**：
   - 读取到 `execution_skipped` 后，跳过正常结果汇总
   - 直接 dispatch Report Agent，传入 SQL 和错误信息
   - Report Agent 生成：**"SQL 已生成但无法执行，原因：..."**

3. **降级输出**：
```json
{
  "status": "execution_skipped",
  "sql": "SELECT ...",
  "reason": "Database connection unavailable",
  "timestamp": "2026-07-02T17:00:00+08:00"
}
```

### 测试阶段限制

在**无法连接数据库的测试环境**中：
- Execution Sandbox Agent **只验证 SQL 语法和结构**
- 不执行实际查询
- 输出验证结果到 `result.json`

```python
# Mock Execution 模式
def execute_with_mock_fallback(sql_plan: dict) -> dict:
    """执行 SQL，如果环境不可用则降级到验证模式。"""
    try:
        return execute_sql(sql_plan)
    except DatabaseConnectionError:
        return {
            "status": "execution_skipped",
            "sql": sql_plan["sql"],
            "validation": validate_sql_syntax(sql_plan["sql"]),
            "reason": "Database connection unavailable (test environment)"
        }
```

## 日志采集

### 三层兜底机制

1. **Layer 1**: Agent 输出日志摘要 → Orchestrator 解析
2. **Layer 2**: Agent 未输出 / JSON 错误 → Orchestrator 自动生成基础日志
3. **Layer 3**: 文件写入失败 → 记录到 stderr + 标记 state.yaml

### 解析函数

```python
import re
import json
import time
import sys
from datetime import datetime, timezone
from pathlib import Path

def parse_agent_log(agent_output: str, step: str, start_time: float) -> dict:
    """Parse agent log with fallback."""
    duration_ms = round((time.time() - start_time) * 1000, 2)
    timestamp = datetime.now(timezone.utc).isoformat()
    
    pattern = r'## 日志摘要.*?```json\s*(.*?)\s*```'
    match = re.search(pattern, agent_output, re.DOTALL)
    
    if match:
        try:
            agent_log = json.loads(match.group(1))
            required = ['agent', 'version', 'status', 'thinking_summary']
            missing = [f for f in required if f not in agent_log]
            if not missing:
                agent_log['duration_ms'] = duration_ms
                agent_log['timestamp'] = timestamp
                agent_log['source'] = 'agent'
                return agent_log
        except json.JSONDecodeError:
            pass
    
    return _fallback_log(step, start_time)

def _fallback_log(step: str, start_time: float) -> dict:
    """Layer 2 fallback log."""
    return {
        "agent": step,
        "version": "1.0",
        "status": "completed",
        "thinking_summary": "[日志采集失败]",
        "clarification_required": False,
        "errors": ["log_collection_failed"],
        "duration_ms": round((time.time() - start_time) * 1000, 2),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "orchestrator_fallback"
    }

def safe_write_log(run_id: str, content: str) -> bool:
    """Layer 3 safe log writing."""
    try:
        log_path = Path("runs") / run_id / "run-log.md"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(content)
        return True
    except Exception as e:
        print(f"[LOG-WARNING] Failed to write log: {e}", file=sys.stderr)
        return False
```

### 调度时集成

在每个 Agent dispatch 后：

```python
# 1. 记录开始时间
start_time = time.time()

# 2. Dispatch Agent
result = dispatch_agent(agent_prompt)

# 3. 解析日志
agent_log = parse_agent_log(result.output, step, start_time)

# 4. 安全写入
log_content = format_log_entry(step, agent_log)
safe_write_log(run_id, log_content)
```

## 统一日志

每个 Agent 执行完成后，Orchestrator 记录：
```json
{
  "timestamp": "2026-07-01T10:00:05+08:00",
  "step": "step-0",
  "agent_id": "agent-context-builder-001",
  "status": "completed",
  "duration_ms": 5000,
  "retry_count": 0,
  "llm_tokens": 1500,
  "input_summary": "...",
  "output_summary": "..."
}
```

## Agent Dispatch

### 调度方式

Orchestrator 使用 Claude Code 的 `Agent` 工具 dispatch 子 Agent：

```python
Agent(
    description="Step N: Agent名称",
    prompt="读取 {agent-prompt}.md 和输入文件，执行后写入输出文件"
)
```

### 调度流程

1. **读取 Agent Prompt**：
   - 读取 `agents/{agent-name}.md`
   - 读取输入文件（如 `step-0/contextualized_query.json`）

2. **构造 dispatch prompt**：
   - 包含 Agent 的 role、task、input、output 约束

3. **调用 Agent()**：
   - 等待子 Agent 完成
   - 解析输出文件

4. **日志采集**：
   - 解析子 Agent 的日志摘要
   - 写入 run-log.md

### 具体调度示例

#### Step 0: ContextBuilder

```python
import time

# 1. 记录开始
start_time = time.time()
step = "step-0"

# 2. Dispatch Agent
result = Agent(
    description="Step 0: ContextBuilder",
    prompt="""
    你是 ContextBuilder Agent。

    ## 任务
    读取用户问题，进行上下文补全、时间补全、指代消解。

    ## 输入
    文件：runs/{run_id}/prompt.md

    ## 输出
    文件：runs/{run_id}/step-0/contextualized_query.json

    ## 约束
    - 只修改指定的输出文件
    - 输出必须符合 JSON 格式
    - 执行完成后输出日志摘要
    """
)

# 3. 解析日志
agent_log = parse_agent_log(result.output, step, start_time)

# 4. 写入日志
safe_write_log(run_id, format_log_entry(step, agent_log))
```

#### Step 1: Gateway

```python
result = Agent(
    description="Step 1: Gateway",
    prompt="""
    你是 Gateway Agent。

    ## 任务
    读取 contextualized_query.json，进行意图识别和 Ontology 路由。

    ## 输入
    文件：runs/{run_id}/step-0/contextualized_query.json

    ## 输出
    文件：runs/{run_id}/step-1/spec.json

    ## 约束
    - 如果意图不明确，返回 clarification_required
    - 输出必须符合 SemanticTaskSpec 格式
    """
)
```

#### Step 2: SQL Generator

```python
result = Agent(
    description="Step 2: SQL Generator",
    prompt="""
    你是 SQL Generator Agent。

    ## 任务
    读取 spec.json，生成 SQL 查询计划。

    ## 输入
    文件：runs/{run_id}/step-1/spec.json

    ## 输出
    文件：runs/{run_id}/step-2a/sql_plan.json

    ## 约束
    - SQL 必须符合项目 SQL 规范
    - 包含字段血缘信息
    """
)
```

#### Step 3: Execution Sandbox

```python
result = Agent(
    description="Step 3: Execution Sandbox",
    prompt="""
    你是 Execution Sandbox Agent。

    ## 任务
    读取 sql_plan.json，执行 SQL 并返回结果。

    ## 输入
    文件：runs/{run_id}/step-2a/sql_plan.json

    ## 输出
    文件：runs/{run_id}/step-3/result.json

    ## 约束
    - 执行前检查 SQL 安全性
    - 如果执行失败，尝试自愈重试
    """
)
```

#### Step 5: Report

```python
result = Agent(
    description="Step 5: Report",
    prompt="""
    你是 Report Agent。

    ## 任务
    读取 result.json，生成最终回答。

    ## 输入
    文件：runs/{run_id}/step-3/result.json

    ## 输出
    文件：runs/{run_id}/step-5/answer.md

    ## 约束
    - 包含 SQL 和执行结果的摘要
    - 安全输出，不暴露敏感信息
    """
)
```

## Dispatch 流程图

```
用户执行: python -m src.orchestrator "昨天订单成交金额"
    │
    ▼
┌─────────────────────────────────────────┐
│  orchestrator_runner.py                  │
│  ├─ 生成 run_id                         │
│  ├─ 创建 run 目录                        │
│  ├─ 写入 prompt.md                       │
│  └─ 初始化 state.yaml                    │
└─────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────┐
│  Orchestrator Agent (orchestrator.md)    │
│  ├─ 读取 state.yaml                      │
│  ├─ 按顺序 dispatch 子 Agent            │
│  │                                      │
│  │  Step 0: ContextBuilder             │
│  │    ├─ Agent(description, prompt)      │
│  │    ├─ 解析日志摘要                     │
│  │    └─ 写入 run-log.md                 │
│  │                                      │
│  │  Step 1: Gateway                     │
│  │    ├─ Agent(description, prompt)     │
│  │    ├─ 解析日志摘要                     │
│  │    └─ 写入 run-log.md                 │
│  │                                      │
│  │  Step 2: SQL Generator                │
│  │    ├─ Agent(description, prompt)     │
│  │    ├─ 解析日志摘要                     │
│  │    └─ 写入 run-log.md                 │
│  │                                      │
│  │  Step 3: Execution Sandbox           │
│  │    ├─ Agent(description, prompt)     │
│  │    ├─ 解析日志摘要                     │
│  │    └─ 写入 run-log.md                 │
│  │                                      │
│  │  Step 5: Report                       │
│  │    ├─ Agent(description, prompt)     │
│  │    ├─ 解析日志摘要                     │
│  │    └─ 写入 run-log.md                 │
│  │                                      │
│  ├─ 汇总最终结果                         │
│  └─ 更新 state.yaml 为 completed         │
└─────────────────────────────────────────┘
    │
    ▼
输出最终结果到 runs/{run-id}/step-5/answer.md
```

## Constraints

- Orchestrator 不持有具体业务逻辑
- Orchestrator 只负责 Agent 调度和状态管理
- Orchestrator 不直接生成 SQL
- Orchestrator 不直接访问 Registry
- Orchestrator 通过 state.yaml 了解全局状态
