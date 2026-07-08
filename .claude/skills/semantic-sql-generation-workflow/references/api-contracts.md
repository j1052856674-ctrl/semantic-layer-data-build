# API Contracts

## Base URL

```
http://localhost:8000
```

## Authentication

None required for local development.

## Endpoints

### Health Check

```
GET /api/v1/config/health
```

**Response**:
```json
{
  "code": "OK",
  "data": {
    "status": "healthy",
    "version": "4.1.0"
  }
}
```

### Search Entities

```
GET /api/v1/query/search?q={keywords}&entity_type={type}&page={page}&page_size={page_size}
```

**Parameters**:
- `q`: Search keywords
- `entity_type`: Optional filter (rule/ontology/table/metric)
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20)

**Response**:
```json
{
  "code": "OK",
  "data": {
    "items": [
      {
        "type": "ontology",
        "id": "ont.entity.order",
        "data": {...}
      }
    ],
    "total": 1,
    "page": 1,
    "page_size": 20
  }
}
```

### Get Ontology

```
GET /api/v1/config/ontologies/{ontology_id}
```

**Response**:
```json
{
  "code": "OK",
  "data": {
    "id": "ont.entity.order",
    "name": "订单实体",
    "type": "Entity",
    "tables": ["table.eco.order_detail"],
    "key_fields": ["forder_id"],
    "states": [
      {"id": 20, "name": "订单关闭"},
      {"id": 350, "name": "审核通过"}
    ],
    "metrics": ["metric.eco.order_success_rate"],
    "fields": [
      {"name": "forder_id", "type": "string", "description": "订单ID"}
    ]
  }
}
```

### Get Table

```
GET /api/v1/config/tables/{table_name}
```

**Response**:
```json
{
  "code": "OK",
  "data": {
    "id": "table.eco.order_detail",
    "logical_name": "电商订单整合宽表",
    "physical_instances": [
      {
        "physical_name": "lx_dwd.dwd_ord_eco_order_detail_df",
        "engine": "hive",
        "database": "lx_dwd",
        "partition_field": "f_p_date",
        "role": "primary"
      }
    ],
    "fields": [
      {
        "name": "forder_id",
        "type": "string",
        "semantic_type": "外键引用",
        "description": "订单ID"
      }
    ]
  }
}
```

> `physical_instances.engine` 标注该实例的引擎（`starrocks` / `hive`）。注意：配置无单独 `presto` 实例——presto 经 HCatalog 读 hive 那份 HDFS，物理表名复用 hive 实例的 `physical_name`。SR 回退到 presto/hive 时，仅当该表 SR 表名 ≠ hive 表名（2 张表）才需重建 SQL：取该表 **hive 实例**的 `physical_name` 替换 SQL 中的 SR 表名（详 SKILL.md Step 3.5「引擎决策」）。

### Get Rule

```
GET /api/v1/config/rules/{rule_id}
```

**Response**:
```json
{
  "code": "OK",
  "data": {
    "id": "rule.eco.order_trade_success",
    "name": "交易订单成功/成交判定",
    "sql": "forder_state >= 360",
    "description": "交易订单中 350 表示二审通过，>=360 才是放款成功/交易成功",
    "tables": ["table.eco.order_detail"],
    "fields": ["forder_state"]
  }
}
```

## 执行 SQL 取数（MCP，非后端 API）

**背景事实**：后端（FastAPI，localhost:8000）**没有、也不计划具备** SQL 执行能力（无数仓客户端依赖；requirements 仅 fastapi/uvicorn/pydantic/pyyaml/aiosqlite/httpx）。后端只提供配置/搜索类 API（`/query/search`、`/config/tables`、`/config/rules` 等）。

**结论**：取数执行**只能会话侧**通过 MCP 服务 `lexin-data-fetch` 完成，**不是 curl、不是后端 API**。

| 场景 | 工具 | 签名 | 说明 |
|------|------|------|------|
| 同步取数（默认，前期主力） | `mcp__lexin-data-fetch__run_query` | `run_query(sql, engine?=None, limit?=0)` | 内存返回；`<=30 行`全量、`>30 行`前 20 行 + 总行数 |
| 异步取数（`>1 万行`，前期手动触发） | `mcp__lexin-data-fetch__pull_data` | `pull_data(sql, output_file, engine?=None, limit?=0)` | 后台拉 CSV，返回 `job_id` |
| 异步进度查询 | `mcp__lexin-data-fetch__check_pull_status` | `check_pull_status(job_id)` | 轮询直到完成 |

**engine 参数（必须显式传，不依赖 MCP 自动路由）**：

| engine | 含义 | 何时使用 |
|--------|------|----------|
| `starrocks` | 走 StarRocks（OLAP 镜像） | 选定实例为 starrocks |
| `presto` | 读 hive 那份 HDFS（HCatalog），无单独 presto 实例 | 选定实例为 hive 时默认；SR 回退路径中间档 |
| `hive` | 走 Hive 引擎 | 选定 hive 且 presto 失败/OOM；SR 回退路径末档 |

**显式传 engine 的原因（且 `engine` 参数禁止留空）**：26 张表中有 9 张 SR/hive 物理名相同（SR 是 hive 表的 OLAP 镜像，同源数据），留空会触发 MCP 自动路由路由错引擎，故 `engine` 必须显式传值。另有 2 张物理名不同（`table.eco.giftcard_order`、`table.usr.user_basic_tags`），SR 回退到 presto/hive 时**必须重建 SQL**：因 presto/hive 共用 hive 实例 `physical_name`，取该表 **hive 实例**的 `physical_name` 替换 SQL 中的 SR 表名后再执行（不要取 engine=presto 实例，不存在）。

**调用约束**：
- 查询/配置类（`/query/search`、`/config/tables`、`/config/rules`）→ 用 Bash `curl`（保留现有规范）。
- 执行 SQL 取数 → 用 MCP 工具（`run_query` 同步 / `pull_data` 异步）。
- 切勿用 curl 调后端做执行——后端无此能力。

## Error Handling

### Get Join Path

```
GET /api/v1/relationships/join-path?from={entity_id}&to={entity_id}&max_hops={n}&allow_grain_expansion={bool}
```

**Parameters**:
- `from`: 起始实体 ID（如 `ont.entity.order`）（必填）
- `to`: 目标实体 ID（如 `ont.entity.user`）（必填）
- `max_hops`: 最大跳数（默认: 3，可选）
- `allow_grain_expansion`: 是否允许 1:N 导致的粒度膨胀（默认: `false`，可选）

**Response (安全路径)**:
```json
{
  "code": "OK",
  "data": {
    "hops": 1,
    "edges": [
      {
        "from_entity": "ont.entity.order",
        "to_entity": "ont.entity.user",
        "join_type": "LEFT JOIN",
        "conditions": [
          {"left": "order.fuid", "right": "user.fuid", "operator": "="}
        ],
        "cardinality": "N:1"
      }
    ]
  }
}
```

**Response (UnsafeJoinPathError)**:
```json
{
  "code": "ERROR",
  "error": {
    "type": "UnsafeJoinPathError",
    "message": "所有可用路径均包含 1:N 关联，会导致粒度膨胀。",
    "paths": [
      {
        "from_entity": "ont.entity.order",
        "to_entity": "ont.entity.user",
        "cardinality": "1:N",
        "risk": "粒度膨胀：聚合结果可能翻倍"
      }
    ],
    "suggestion": "可使用 UNION 策略替代 JOIN，或设置 allow_grain_expansion=true 显式承担风险。"
  }
}
```

**Response (NoJoinPathFound)**:
```json
{
  "code": "ERROR",
  "error": {
    "type": "NoJoinPathFound",
    "message": "实体 ont.entity.order 与 ont.entity.product 之间不存在可用的 JOIN 路径。"
  }
}
```

**Skill 处理规则**:
- 安全路径 → 继续 JOIN 流程，按 edges 生成 JOIN 子句
- `UnsafeJoinPathError` → 向用户确认是否使用 UNION 策略替代 JOIN
- `NoJoinPathFound` → 返回错误给用户

### Get Ontology Relationships

```
GET /api/v1/ontologies/{ontology_id}/relationships
```

**Parameters**:
- `ontology_id`: Ontology ID（如 `ont.entity.order`）

**Response**:
```json
{
  "code": "OK",
  "data": [
    {
      "target_entity": "ont.entity.user",
      "relation_type": "placed_by",
      "cardinality": "N:1",
      "paths": [
        {
          "id": "path_order_user_detail",
          "from_table": "table.ord.order_wide",
          "to_table": "table.usr.user_detail",
          "join_type": "LEFT JOIN",
          "conditions": [
            {"left_field": "fuid", "right_field": "fuid", "operator": "="}
          ]
        }
      ]
    }
  ]
}
```

**用途**: 前端展示"实体关系图谱"；Claude Skill 构建上下文时查询当前实体的直接关联。

| Status Code | Meaning | Action |
|-------------|---------|--------|
| 200 | Success | Proceed |
| 404 | Not Found | Report to user, stop |
| 422 | Validation Error | Report to user, stop |
| 5xx | Server Error | Retry once, then fallback |

### MCP 执行错误处理（Step 3.5）

| 错误类型 | 处理 | execution.status |
|----------|------|------------------|
| 语法错误 / 权限错误 | **不重试**，报错让用户改 SQL | `failed` |
| 超时 / OOM / 引擎不可达 | 降级重试，最多 2 次，不死循环；路径记入 `fallback_from` | `failed`（重试用尽）或继续降级至成功 `succeeded` |
| 多表 JOIN（`>=2` 张源表，且无安全 JOIN 路径） | 不执行，反馈"无法获取跨表关联路径" | `skipped` |
| 用户未回「跑」 | 不执行 | `skipped` |

## Fallback Strategy

```
API Request
  → Success (200) → Proceed
  → Timeout/5xx → Retry once
    → Success → Proceed
    → Fail → Use local YAML cache
      → YAML exists → Proceed
      → YAML missing → Report error, stop
```

### 执行引擎回退（Step 3.5，独立于 API fallback）

```
选定 starrocks 实例:
  run_query(engine="starrocks")
    → 成功 → engine_actual=starrocks
    → 失败(超时/OOM/不可达) → run_query(engine="presto")  [2 张物理名不同表需重建 SQL]
      → 成功 → engine_actual=presto, fallback_from="starrocks->presto"
      → 失败 → run_query(engine="hive")  [2 张物理名不同表需重建 SQL]
        → 成功 → engine_actual=hive, fallback_from="starrocks->presto->hive"
        → 失败(2 次重试用尽) → status=failed

选定 hive 实例:
  run_query(engine="presto")
    → 成功 → engine_actual=presto
    → 失败(OOM/不支持方言) → run_query(engine="hive")
      → 成功 → engine_actual=hive, fallback_from="presto->hive"
      → 失败 → status=failed

语法/权限错误: 直接 failed，不进回退
```
