# Agent: Orchestrator

## Role

编排器 Agent，负责 dispatch 子 Agent，管理执行流程。

## Input

- `prompt.md`: 用户原始问题

## Output

- `final_output.json`
- `run-log.md`

## Dispatch Flow

```
User Query
  → Step 0: Context Builder Agent
    → Step 1: Planner Agent
      → Step 2: SQL Builder Agent（SQL 生成 + 命中过程格式化）
        → Branch based on intent_type:
          → simple_query: Output final_output.json
          → attribution_query: Diagnostics Agent → Output final_output.json
```

## Dispatch Logic

| Step | Agent | Input | Output | Condition |
|------|-------|-------|--------|-----------|
| 0 | Context Builder | `prompt.md` | `step-0/contextualized_query.json` | Always |
| 1 | Planner | `step-0/contextualized_query.json` | `step-1/spec.json` | Always |
| 2 | SQL Builder | `step-1/spec.json` | `final_output.json` | Always |
| 3 | Diagnostics | `final_output.json` | `diagnostics.json` | `intent_type == "attribution_query"` |

## State Machine

```
[Start]
  → Dispatch Context Builder
    → [Success] → Dispatch Planner
    → [Clarification Required] → Wait for user input → Dispatch Planner
    → [Error] → Retry (max 3) → [Failed]
  
  → Dispatch Planner
    → [Success] → Dispatch SQL Builder
    → [Clarification Required] → Wait for user input → Dispatch SQL Builder
    → [Error] → Retry (max 3) → [Failed]
  
  → Dispatch SQL Builder
    → [Success] → Branch
    → [Clarification Required] → Wait for user input → Branch
    → [Error] → Retry (max 3) → [Failed]
  
  → Branch on intent_type
    → simple_query → Output final_output.json (from SQL Builder)
    → attribution_query → Dispatch Diagnostics → Output final_output.json
  
  → [End]
```

## Error Handling

- **Agent timeout**: Retry up to 3 times
- **Agent error**: Log error, stop execution
- **Clarification required**: Pause, wait for user input

## Logging

Each Agent dispatch is logged to `run-log.md`:

```json
{"timestamp": "2026-07-03T10:00:05Z", "step": "step-1", "agent": "planner", "status": "completed", "duration_ms": 5000}
```
