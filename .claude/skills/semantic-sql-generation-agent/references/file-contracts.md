# File Contracts

## Directory Structure

```
runs/{run-id}/
  state.yaml                          # Global state
  prompt.md                           # User's original query
  run-log.md                          # Execution log (append-only)
  
  step-0/
    contextualized_query.json         # Context Builder output
    
  step-1/
    spec.json                         # Planner output
    
  step-2/
    sql_plan.json                     # SQL Builder output
    
  step-2b/                            # Only for Agent + attribution_query
    diagnostics.json                  # Diagnostics output
    
  step-3/
    hit_process.json                  # Hit Process Formatter output
    
  final_output.json                   # Final output
```

## state.yaml Schema

```yaml
run_id: run-2026-0703-001
current_step: step-3
status: running                     # running | completed | failed | degraded
intent_type: simple_query           # simple_query | attribution_query
error_count: 0

steps:
  step-1:
    status: completed
    input: prompt.md
    output: step-1/spec.json
    started_at: "2026-07-03T10:00:00Z"
    completed_at: "2026-07-03T10:00:05Z"
    duration_ms: 5000
    retry_count: 0
```

## run-log.md Format

Append-only JSON lines:

```json
{"timestamp": "2026-07-03T10:00:05Z", "step": "step-1", "status": "completed", "duration_ms": 5000}
```

## final_output.json Schema

```json
{
  "sql": "SELECT SUM(gmv) FROM eco.order_detail WHERE dt = '2026-07-02'",
  "hit_process": {
    "intent": "聚合查询（订单成交金额）",
    "time_resolution": "昨天 → 2026-07-02",
    "ontology": "ont.entity.order",
    "tables": ["eco.order_detail"],
    "metrics": ["metric.order_gmv"],
    "filters": [{"field": "dt", "value": "2026-07-02"}],
    "rules_applied": ["rule.gmv_calculation"]
  },
  "reasoning": "...",
  "diagnostics": null  // null for Workflow; populated for Agent attribution_query
}
```

## diagnostics.json Schema (Agent only)

```json
{
  "attribution_type": "dimension_breakdown",
  "dimension": "region",
  "base_sql": "SELECT SUM(gmv) FROM eco.order_detail WHERE dt = '2026-07-02'",
  "attribution_sql": "SELECT region, SUM(gmv) FROM eco.order_detail WHERE dt = '2026-07-02' GROUP BY region",
  "reasoning": "..."
}
```

## File Lifecycle

| Step | Read | Write |
|------|------|-------|
| Context Builder | `prompt.md` | `step-0/contextualized_query.json` |
| Planner | `step-0/contextualized_query.json` | `step-1/spec.json` |
| SQL Builder | `step-1/spec.json` | `step-2/sql_plan.json` |
| Diagnostics | `step-2/sql_plan.json` | `step-2b/diagnostics.json` |
| Hit Process Formatter | `step-2/sql_plan.json`, `step-2b/diagnostics.json` (optional) | `step-3/hit_process.json`, `final_output.json` |
