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

## Error Handling

| Status Code | Meaning | Action |
|-------------|---------|--------|
| 200 | Success | Proceed |
| 404 | Not Found | Report to user, stop |
| 422 | Validation Error | Report to user, stop |
| 5xx | Server Error | Retry once, then fallback |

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
