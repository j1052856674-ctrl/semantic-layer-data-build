# State Machine

## States

| State | Description |
|-------|-------------|
| `idle` | Waiting for user input |
| `running` | Executing workflow |
| `clarification_required` | Waiting for user clarification |
| `completed` | Execution finished successfully |
| `failed` | Execution failed |

## Transitions

```
[Start]
  → [Dispatch Context Builder]
    → [Context Builder Success]
      → [Dispatch Planner]
        → [Planner Success]
          → [Dispatch SQL Builder]
            → [SQL Builder Success]
              → [intent_type == "simple_query"]
                → [Dispatch Hit Process Formatter]
                  → [Hit Process Formatter Success]
                    → [End: Completed]
              → [intent_type == "attribution_query"]
                → [Dispatch Diagnostics]
                  → [Diagnostics Success]
                    → [Dispatch Hit Process Formatter]
                      → [Hit Process Formatter Success]
                        → [End: Completed]
            → [SQL Builder Clarification Required]
              → [Wait for User Input]
                → [Dispatch SQL Builder]
        → [Planner Clarification Required]
          → [Wait for User Input]
            → [Dispatch Planner]
    → [Context Builder Clarification Required]
      → [Wait for User Input]
        → [Dispatch Context Builder]
```

## Error Transitions

```
[Any Agent Error]
  → [Retry (up to 3 times)]
    → [Success] → Continue
    → [Failed] → [End: Failed]
```

## State Persistence

State is persisted to `state.yaml`:

```yaml
run_id: run-2026-0703-001
current_step: step-3
status: running
intent_type: simple_query
error_count: 0
```
