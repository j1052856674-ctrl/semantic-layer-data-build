---
name: semantic-sql-generation-agent
description: Use when converting natural language queries to SQL in Claude Code sessions, supporting complex analysis and multi-step reasoning with Agent dispatch.
---

# Semantic SQL Generation Agent

## Overview

This Skill converts natural language queries into SQL using Agent-driven architecture with:
1. Context Builder for conversation history integration
2. Planner for intent recognition and Ontology routing
3. SQL Builder with verified table structures
4. Diagnostics for attribution analysis (SQL fragments only)
5. Hit Process Formatter for output generation

**Core principle**: When in doubt, ask. Agent dispatch only when intent is clear.

## When to Use

- Complex queries requiring multi-step reasoning
- Attribution analysis (e.g., "why did GMV drop")
- Queries with potential ambiguities that need clarification

## When NOT to Use

- Simple standardized queries (use Workflow scheme for lower latency)

## API Health Check

**Purpose**: 在 Agent 执行前快速检测 API 可用性

**Process**:
1. Call `GET /api/v1/config/health`
2. If status_code == 200 and data.status == "healthy": proceed with API
3. If failed: attempt to start API service, retry once
4. If still failed: fallback to local YAML cache with warning

## Agent Dispatch Flow

```
User Query
  → Context Builder Agent
    → Planner Agent
      → SQL Builder Agent
        → [simple_query] → Hit Process Formatter Agent
        → [attribution_query] → Diagnostics Agent → Hit Process Formatter Agent
```

### Context Builder Agent

**Input**: `prompt.md` + conversation history
**Output**: `step-0/contextualized_query.json`
**Rules**:
- Extract antecedents from prior conversation
- Resolve time references (calculate actual dates)
- **STOP if context insufficient**, ask user for clarification

### Planner Agent

**Input**: `step-0/contextualized_query.json`
**Output**: `step-1/spec.json`
**Rules**:
- Call `GET /api/v1/query/search` for candidate entities
- **STOP if multiple matches**, ask user to specify
- **STOP if no matches**, ask user to rephrase
- Set `intent_type`: `simple_query` or `attribution_query`
- **Optimization**: 并行查询
  - 同时发起：
    - `GET /api/v1/query/search?q={keywords}&entity_type=metric`
    - `GET /api/v1/query/search?q={keywords}&entity_type=table`
    - `GET /api/v1/config/rules/{rule_id}`
  - 等待所有结果返回后再做路由决策

### SQL Builder Agent

**Input**: `step-1/spec.json`
**Output**: `step-2/sql_plan.json`
**Rules**:
- Call `GET /api/v1/config/tables/{name}` for table structure
- Strip `table.` prefix from API-returned IDs
- Select `role: "primary"` physical instance
- **STOP if multiple engines unspecified**, ask user
- Apply Rule SQL fragments from `GET /api/v1/config/rules/{id}`
- **Optimization**: 并行查询
  - 同时发起：
    - `GET /api/v1/config/tables/{name}`
    - `GET /api/v1/config/rules/{id}`
  - 等待所有结果返回后再生成 SQL

### Diagnostics Agent

**Input**: `step-2/sql_plan.json`
**Output**: `step-2b/diagnostics.json`
**Rules**:
- Select breakdown dimension (time/region/category)
- Generate attribution SQL fragments only
- **Do not execute SQL or calculate values**
- Output format:
```json
{
  "attribution_type": "dimension_breakdown",
  "dimension": "region",
  "base_sql": "SELECT SUM(gmv)...",
  "attribution_sql": "SELECT region, SUM(gmv)... GROUP BY region"
}
```

### Hit Process Formatter Agent

**Input**: `step-2/sql_plan.json` + optional `step-2b/diagnostics.json`
**Output**: `step-3/hit_process.json` + `final_output.json`

## Clarification Gate

**Trigger conditions** (STOP and ask):

| Condition | Agent | Action |
|-----------|-------|--------|
| Ambiguous intent | Planner | Ask user to clarify intent |
| Multiple metrics | Planner | Ask user to specify which metric |
| Unresolved pronouns | Context Builder | Ask user to clarify reference |
| Missing time range | Context Builder | Ask user for time range |
| Multiple engines | SQL Builder | Ask user to choose engine |
| API timeout (after retry) | Any | Log warning, use YAML fallback |
| API unavailable (after retry) | Any | Log warning, use YAML fallback |

## Output Format

```json
{
  "sql": "SELECT ...",
  "hit_process": {
    "intent": "...",
    "tables": ["..."],
    "metrics": ["..."],
    "filters": [...]
  },
  "reasoning": "...",
  "diagnostics": {
    "attribution_type": "...",
    "dimension": "...",
    "attribution_sql": "..."
  }
}
```

Note: `diagnostics` is `null` for `simple_query`, populated for `attribution_query`.
