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

此外，会话级工作流产物统一存放在 `logs/` 下，后端服务使用 `runtime/`：

```
logs/                                 # Skill 会话产物（后端不读）
  workflow_output/
    contextualized_query.json         # Step 0 输出
    spec.json                         # Step 1 输出
    sql_plan.json                     # Step 2 输出
    final_output.json                 # Step 3/3.5 输出（含 execution 字段）
  query_execution/
    exec_YYYY-MM-DD.jsonl             # SQL 执行日志（Step 3.5，按当天日期命名，append-only）

runtime/                              # 后端服务运行时数据
  feedback/
    active/{session_id}.json          # Step 4 反馈记录（FeedbackCollector 管理）
    archive/                          # 已归档反馈
    deleted/                          # 软删除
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
    "rules_applied": ["rule.gmv_calculation"],
    "physical_instance": {
      "engine": "hive",
      "database": "lx_dwd",
      "table": "dwd_ord_eco_order_detail_df",
      "role": "primary"
    }
  },
  "execution": {
    "status": "succeeded",
    "trigger": "manual",
    "engine_selected": "hive",
    "engine_actual": "presto",
    "row_count": 1,
    "columns": ["gmv"],
    "preview": [[123456.78]],
    "fallback_from": null,
    "retry_count": 0,
    "error": null,
    "duration_ms": 5230
  },
  "reasoning": "...",
  "feedback": {
    "requested": true,
    "session_id": "uuid",
    "prompt": "这个 SQL + 跑出来的数正确吗？如果不正确，请告诉我哪里错了（SQL 问题 / 跑数结果问题）。"
  },
  "diagnostics": null
}
```

### execution 字段结构（Step 3.5 写入）

```json
{
  "status": "pending",
  "trigger": "manual",
  "engine_selected": "starrocks",
  "engine_actual": null,
  "row_count": null,
  "columns": null,
  "preview": null,
  "fallback_from": null,
  "retry_count": 0,
  "error": null,
  "duration_ms": null
}
```

| 字段 | 说明 | 取值 |
|------|------|------|
| status | 执行状态 | `pending` / `succeeded` / `failed` / `skipped` / `skipped_unsupported_join`（`running` 仅异步预留，A 阶段不注入） |
| trigger | 触发方式（前期固定） | `manual` |
| engine_selected | 配置层选定引擎 | `starrocks` / `hive` |
| engine_actual | 实际跑通引擎（含回退）；`fallback_from` 非 null 时必须等于回退链路末端引擎 | `starrocks` / `presto` / `hive` / `null` |
| row_count | **结果集总行数**（引擎真实返回，非预览行数；`succeeded` 时不得为 null） | `{int}` / `null` |
| columns | 列名数组 | `["dt","gmv"]` / `null` |
| preview | **预览行数组**：`<=30` 行全量；`>30` 行前 20 行；`row_count=0` 用 `[]`；未执行为 `null` | `[[..]]` / `[]` / `null` |
| fallback_from | 降级**全路径**（含起点，多跳串如 `starrocks->presto->hive`）；无回退为 `null` | `"starrocks->presto->hive"` / `null` |
| retry_count | 降级重试次数（最多 2 次） | `{int}` |
| error | 失败原因 | `"OOM"` / `null` |
| duration_ms | 执行耗时 | `{int}` / `null` |

> **铁律**：`execution.status` 为 `failed`/`skipped`/`skipped_unsupported_join` 时，`reasoning` 及展示文案一律标"未取到数（{reason}）"，数值字段（row_count/preview 等）保持 `null`，禁止补值；`status=succeeded` 且 `row_count=0`（查无数据）须照实陈述"已执行，结果 0 行"，`preview` 用 `[]`。详见 SKILL.md「禁止捏造数据」。

> **字段一致性约束**：`fallback_from` 非 `null` 时，`engine_actual` 必须等于 `fallback_from` 回退链路的末端引擎（如 `fallback_from="starrocks->presto->hive"` 则 `engine_actual="hive"`）；`fallback_from=null` 时 `engine_actual` 为首次执行即成功的引擎，`retry_count=0`。该约束使回退轨迹不可随意填写。

## SQL 执行日志 Schema（Step 3.5）

`logs/query_execution/exec_YYYY-MM-DD.jsonl`，按当天日期命名（如 `exec_2026-07-07.jsonl`），**append-only**。每次执行（含 `skipped` / `skipped_unsupported_join` / `failed`）追加一行 JSON：

```json
{
  "ts": "2026-07-07T10:00:05Z",
  "session_id": "uuid-here",
  "sql": "SELECT SUM(gmv) FROM eco.order_detail WHERE dt = '2026-07-02'",
  "engine_selected": "hive",
  "engine_actual": "presto",
  "physical_table": "lx_dwd.dwd_ord_eco_order_detail_df",
  "status": "succeeded",
  "row_count": 1,
  "duration_ms": 5230,
  "retry_count": 0,
  "fallback_from": null,
  "error": null,
  "result_digest": "sha256:3a7bd0e9"
}
```

| 字段 | 说明 | 取值 |
|------|------|------|
| ts | 执行时间戳（ISO 8601） | `2026-07-07T10:00:05Z` |
| session_id | 会话 ID（与 final_output.feedback.session_id 一致） | `uuid` |
| sql | 实际执行的 SQL（回退重建后为重建版本） | `{string}` |
| engine_selected | 配置层选定引擎 | `starrocks` / `hive` |
| engine_actual | 实际跑通引擎 / 未跑通则为 null | `starrocks` / `presto` / `hive` / `null` |
| physical_table | 实际物理表名（database.table；回退到 presto/hive 时为 hive 实例表名） | `lx_dwd.dwd_ord_eco_order_detail_df` |
| status | 执行状态 | `succeeded` / `failed` / `skipped` / `skipped_unsupported_join` |
| row_count | **结果集总行数**（异步 pull_data 时=CSV 行数扣除表头） | `{int}` / `null` |
| duration_ms | 执行耗时 | `{int}` / `null` |
| retry_count | 降级重试次数 | `{int}` |
| fallback_from | 降级**全路径**（含起点，如 `starrocks->presto->hive`）；无回退为 `null` | `"starrocks->presto->hive"` / `null` |
| error | 失败原因 | `{string}` / `null` |
| result_digest | **固定算法**：对 `preview` 行数组做 JSON 序列化后取 sha256 前 16 位，前缀 `sha256:`；`row_count=0`（空结果）固定写 `sha256:e3b0c442`；未取到数写 `null`。**不可**用"行数指纹"等替代写法 | `sha256:3a7bd0e9` / `sha256:e3b0c442` / `null` |

**异步 `pull_data` 回填规则**（`>1 万行` 触发，前期手动）：`pull_data` 完成后，`execution.row_count` = CSV 数据行数（扣除表头一行），`execution.preview` = CSV 前 20 行数据（不含表头），`execution.columns` = CSV 表头拆分后的列名数组。同步 `run_query` 与异步 `pull_data` 的 `execution` 字段语义一致；`succeeded` 时 `row_count`/`preview` 不得为 `null`。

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
| Execute (Step 3.5) | `final_output.json`, `GET /api/v1/config/tables/{name}`（回退重建 SQL 时） | `final_output.json`(回填 execution), `logs/query_execution/exec_YYYY-MM-DD.jsonl`(追加) |
| Feedback (Step 4) | `final_output.json` | `runtime/feedback/active/{session_id}.json`(经 API) |
