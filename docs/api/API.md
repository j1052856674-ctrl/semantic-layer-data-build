# 语义层统一配置 API 接口文档

> 版本: v4.1.0
> 最后更新: 2026-07-03
> 基础地址: `http://localhost:8000`

---

## 目录

- [一、通用说明](#一通用说明)
- [二、Health 健康检查](#二health-健康检查)
- [三、Rules 规则管理](#三rules-规则管理)
- [四、Ontologies 本体管理](#四ontologies-本体管理)
- [五、Tables 表管理](#五tables-表管理)
- [六、Metrics 指标管理](#六metrics-指标管理)
- [七、Sync 同步](#七sync-同步)
- [八、Query 查询](#八query-查询)
- [附录 A：真实测试报告](#附录-a真实测试报告)

---

## 一、通用说明

### 命名规则（重要）

| 实体 | ID 格式 | 示例 | 正则 |
|------|---------|------|------|
| Rule | `rule.{字母数字下划线}` | `rule.test_001` | `^rule\.[a-zA-Z0-9_]+$` |
| Ontology | `ont.{纯字母}.{字母数字下划线}` | `ont.entity.order` | `^ont\.[a-zA-Z]+\.[a-zA-Z0-9_]+$` |
| Table | `{字母数字下划线}.{字母数字下划线}` | `eco.order_detail` | `^[a-zA-Z0-9_]+\.[a-zA-Z0-9_]+$` |
| Metric | `metric.{字母数字下划线}` | `metric.test_001` | `^metric\.[a-zA-Z0-9_]+$` |

⚠️ **注意**：ID 必须严格匹配正则，否则返回 422。

### 通用响应格式

```json
{
  "code": "OK",
  "message": null,
  "data": { ... }
}
```

### 分页参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| page | int | 1 | 页码 |
| page_size | int | 20 | 每页条数（1-100）|

---

## 二、Health 健康检查

### GET /api/v1/config/health

检查服务健康状态。

**请求**：无

**响应**：
```json
{
  "code": "OK",
  "data": {
    "status": "healthy",
    "version": "4.1.0",
    "sqlite_last_update_time": null,
    "sync_status": "synced",
    "pending_sync_count": 0,
    "metrics": {
      "entity_counts": {
        "rules": 4,
        "ontologies": 1,
        "tables": 26,
        "metrics": 0
      }
    }
  }
}
```

---

## 三、Rules 规则管理

### 1. 创建规则

**POST** `/api/v1/config/rules`

**请求体**：
```json
{
  "id": "rule.test_001",
  "name": "测试规则",
  "sql": "SELECT * FROM test",
  "description": "测试规则描述",
  "tables": ["table.eco.order_detail"],
  "fields": ["forder_id"],
  "status": "draft"
}
```

**响应**：
```json
{
  "code": "OK",
  "data": {
    "id": "rule.test_001",
    "name": "测试规则",
    "sql": "SELECT * FROM test",
    "description": "测试规则描述",
    "tables": ["table.eco.order_detail"],
    "fields": ["forder_id"],
    "status": "draft",
    "version": "1.0.0",
    "created_at": "2026-07-03T14:23:01Z",
    "updated_at": "2026-07-03T14:23:01Z",
    "updated_by": "system",
    "approved_by": null
  }
}
```

### 2. 列出规则

**GET** `/api/v1/config/rules`

**查询参数**：
- `status` (可选): 按状态过滤（draft/approved/rejected/deprecated）
- `page`: 页码，默认 1
- `page_size`: 每页条数，默认 20

**响应**：
```json
{
  "code": "OK",
  "data": {
    "items": [
      {
        "id": "rule.eco.exclude_test_order",
        "name": "剔除测试单",
        "sql": "fis_test_order = 0",
        "description": "指标口径中是否剔除测试单",
        "tables": ["table.eco.order_detail"],
        "fields": ["fis_test_order"],
        "status": "draft",
        "version": "1.0.0",
        "created_at": "2026-07-03T14:23:01Z",
        "updated_at": "2026-07-03T14:23:01Z",
        "updated_by": "system"
      },
      {
        "id": "rule.eco.order_trade_success",
        "name": "交易订单成功/成交判定",
        "sql": "forder_state >= 360",
        "description": "交易订单中 350 表示二审通过，>=360 才是放款成功/交易成功",
        "tables": ["table.eco.order_detail"],
        "fields": ["forder_state"],
        "status": "draft",
        "version": "1.0.0",
        "created_at": "2026-07-03T14:23:01Z",
        "updated_at": "2026-07-03T14:23:01Z",
        "updated_by": "system"
      }
    ],
    "total": 4,
    "page": 1,
    "page_size": 20
  }
}
```

### 3. 获取规则

**GET** `/api/v1/config/rules/{rule_id}`

**响应**：同上（单个 Rule）

### 4. 更新规则

**PUT** `/api/v1/config/rules/{rule_id}`

**请求体**（部分更新）：
```json
{
  "description": "已更新"
}
```

⚠️ **限制**：只有 `status == "draft"` 的规则才能编辑。

### 5. 删除规则

**DELETE** `/api/v1/config/rules/{rule_id}`

**响应**：
```json
{
  "code": "OK",
  "data": {
    "message": "规则已删除",
    "id": "rule.test_001"
  }
}
```

---

## 四、Ontologies 本体管理

### 1. 创建 Ontology

**POST** `/api/v1/config/ontologies`

**请求体**：
```json
{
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
```

### 2. 列出 Ontologies

**GET** `/api/v1/config/ontologies`

**响应**：
```json
{
  "code": "OK",
  "data": {
    "items": [
      {
        "id": "ont.entity.order",
        "name": "订单实体",
        "type": "Entity",
        "tables": [
          "table.eco.order_detail",
          "table.eco.order_scene",
          "table.eco.giftcard_order"
        ],
        "key_fields": ["forder_id"],
        "states": [
          {"id": 20, "name": "订单关闭"},
          {"id": 350, "name": "审核通过"},
          {"id": 355, "name": "发货"},
          {"id": 360, "name": "订单完成"},
          {"id": 400, "name": "等待还款"},
          {"id": 410, "name": "逾期"},
          {"id": 430, "name": "还款成功"}
        ],
        "metrics": [
          "metric.eco.order_success_rate",
          "metric.eco.order_cancel_rate"
        ],
        "fields": [
          {"name": "forder_id", "type": "string", "description": "订单ID"},
          {"name": "fuid", "type": "int", "description": "用户uid"},
          {"name": "forder_state", "type": "int", "description": "订单状态"},
          {"name": "forder_type", "type": "int", "description": "订单类型"},
          {"name": "forder_amount", "type": "float", "description": "订单金额（元）"}
        ],
        "status": "active",
        "version": "1.0.0"
      }
    ],
    "total": 1,
    "page": 1,
    "page_size": 20
  }
}
```

### 3. 获取 Ontology

**GET** `/api/v1/config/ontologies/{ontology_id}`

**响应**：同上（单个 Ontology）

### 4. 更新 Ontology

**PUT** `/api/v1/config/ontologies/{ontology_id}`

### 5. 删除 Ontology

**DELETE** `/api/v1/config/ontologies/{ontology_id}`

---

## 五、Tables 表管理

### 1. 创建 Table

**POST** `/api/v1/config/tables`

**请求体**：
```json
{
  "id": "eco.order_detail",
  "logical_name": "电商订单整合宽表",
  "aliases": [],
  "physical_instances": [
    {
      "physical_name": "lx_dwd.dwd_ord_eco_order_detail_df",
      "engine": "hive",
      "database": "lx_dwd",
      "partition_field": "无分区/待确认",
      "role": "primary"
    }
  ],
  "fields": [
    {
      "name": "forder_id",
      "type": "string",
      "semantic_type": "外键引用",
      "pii_level": "L0 普通",
      "description": "订单ID"
    }
  ]
}
```

### 2. 列出 Tables

**GET** `/api/v1/config/tables`

**响应**：
```json
{
  "code": "OK",
  "data": {
    "items": [
      {
        "id": "table.bli.bill_backtrack",
        "logical_name": "账单回溯表",
        "aliases": [],
        "physical_instances": [
          {
            "physical_name": "dp_fk_mart.fkfx_order_backtrack_day",
            "engine": "hive",
            "database": "dp_fk_mart",
            "partition_field": "f_p_date",
            "role": "primary"
          }
        ],
        "fields": [ ... ]
      }
    ],
    "total": 26,
    "page": 1,
    "page_size": 20
  }
}
```

### 3. 获取 Table

**GET** `/api/v1/config/tables/{table_name}`

**响应**：
```json
{
  "code": "OK",
  "data": {
    "id": "table.eco.order_detail",
    "logical_name": "电商订单整合宽表",
    "aliases": [],
    "physical_instances": [
      {
        "physical_name": "lx_dwd.dwd_ord_eco_order_detail_df",
        "engine": "hive",
        "database": "lx_dwd",
        "partition_field": "无分区/待确认",
        "role": "primary"
      },
      {
        "physical_name": "lx_dwd.dwd_ord_eco_order_detail_df",
        "engine": "starrocks",
        "database": "lx_dwd",
        "partition_field": "无分区/待确认",
        "role": "secondary"
      }
    ],
    "fields": [
      {"name": "forder_id", "type": "string", "semantic_type": "外键引用", "pii_level": "L0 普通", "description": "订单ID"},
      {"name": "forder_state", "type": "int", "semantic_type": "离散枚举", "pii_level": "L0 普通", "description": "订单状态"}
    ],
    "version": "1.0.0",
    "created_at": "2026-07-03T00:00:00Z",
    "updated_at": "2026-07-03T00:00:00Z",
    "updated_by": "system"
  }
}
```

### 4. 更新 Table

**PUT** `/api/v1/config/tables/{table_id}`

### 5. 删除 Table

**DELETE** `/api/v1/config/tables/{table_id}`

---

## 六、Metrics 指标管理

### 1. 创建 Metric

**POST** `/api/v1/config/metrics`

**请求体**：
```json
{
  "id": "metric.order_count",
  "name": "订单数量",
  "description": "统计订单总数",
  "ontology_id": "ont.entity.order",
  "rule_ids": ["rule.count_orders"],
  "unit": "个"
}
```

### 2. 列出 Metrics

**GET** `/api/v1/config/metrics`

**响应**：
```json
{
  "code": "OK",
  "data": {
    "items": [],
    "total": 0,
    "page": 1,
    "page_size": 20
  }
}
```

### 3. 获取 Metric

**GET** `/api/v1/config/metrics/{metric_id}`

### 4. 更新 Metric

**PUT** `/api/v1/config/metrics/{metric_id}`

### 5. 删除 Metric

**DELETE** `/api/v1/config/metrics/{metric_id}`

---

## 七、Sync 同步

### 1. 同步预览

**POST** `/api/v1/config/sync/preview`

**请求体**：
```json
["rule.eco.order_trade_success", "ont.entity.order"]
```

**响应**：
```json
{
  "code": "OK",
  "data": {
    "diff_report": {
      "added": [],
      "modified": [
        "rule.eco.order_trade_success",
        "ont.entity.order"
      ],
      "deleted": []
    },
    "affected_entities": [
      {"type": "rule", "id": "rule.eco.order_trade_success"},
      {"type": "ontology", "id": "ont.entity.order"}
    ]
  }
}
```

### 2. 同步 Dry Run

**POST** `/api/v1/config/sync/dry-run`

**响应**：
```json
{
  "code": "OK",
  "data": {
    "simulation_result": {
      "success": true,
      "affected_files": 0,
      "affected_entities": []
    }
  }
}
```

---

## 八、Query 查询

### 搜索实体

**GET** `/api/v1/query/search`

**查询参数**：
- `q` (可选): 搜索关键词
- `entity_type` (可选): 实体类型（rule/ontology/table/metric）
- `page`: 页码
- `page_size`: 每页条数

**示例**：
```
GET /api/v1/query/search?q=order&entity_type=ontology
```

**响应**：
```json
{
  "code": "OK",
  "data": {
    "items": [
      {
        "type": "ontology",
        "id": "ont.entity.order",
        "data": {
          "id": "ont.entity.order",
          "name": "订单实体",
          "type": "Entity"
        }
      }
    ],
    "total": 1,
    "page": 1,
    "page_size": 20
  }
}
```

---

## 附录 A：真实测试报告

> **测试时间**: 2026-07-03 19:07:29
> **基础 URL**: http://127.0.0.1:8000
> **测试方式**: 读取现有 YAML 数据

### 摘要

| 指标 | 数值 |
|------|------|
| 总用例 | 16 |
| PASS | 16 |
| FAIL | 0 |
| 通过率 | 100.0% |

### 详细结果

| # | 方法 | 路径 | 说明 | 期望 | 实际 | 结果 |
|---|------|------|------|------|------|------|
| 1 | `GET` | `/api/v1/config/health` | 健康检查 | 200 | 200 | PASS |
| 2 | `GET` | `/api/v1/config/rules` | 列出规则 | 200 | 200 | PASS |
| 3 | `GET` | `/api/v1/config/rules/rule.eco.order_trade_success` | 获取规则 | 200 | 200 | PASS |
| 4 | `GET` | `/api/v1/config/rules/nonexistent` | 规则404 | 404 | 404 | PASS |
| 5 | `GET` | `/api/v1/config/tables` | 列出表 | 200 | 200 | PASS |
| 6 | `GET` | `/api/v1/config/tables/table.eco.order_detail` | 获取表 | 200 | 200 | PASS |
| 7 | `GET` | `/api/v1/config/tables/nonexistent` | 表404 | 404 | 404 | PASS |
| 8 | `GET` | `/api/v1/config/ontologies` | 列出本体 | 200 | 200 | PASS |
| 9 | `GET` | `/api/v1/config/ontologies/ont.entity.order` | 获取本体 | 200 | 200 | PASS |
| 10 | `GET` | `/api/v1/config/ontologies/nonexistent` | 本体404 | 404 | 404 | PASS |
| 11 | `GET` | `/api/v1/config/metrics` | 列出指标 | 200 | 200 | PASS |
| 12 | `GET` | `/api/v1/config/metrics/nonexistent` | 指标404 | 404 | 404 | PASS |
| 13 | `POST` | `/api/v1/config/sync/preview` | 同步预览 | 200 | 200 | PASS |
| 14 | `POST` | `/api/v1/config/sync/dry-run` | 同步DryRun | 200 | 200 | PASS |
| 15 | `GET` | `/api/v1/query/search?q=order` | 搜索 | 200 | 200 | PASS |
| 16 | `GET` | `/api/v1/query/search` | 搜索空 | 200 | 200 | PASS |

---

## 附录 B：文件结构

```
config/
├── rules/          ← YAML 规则文件
├── ontologies/     ← YAML Ontology 文件
├── tables/         ← YAML 表文件
└── metrics/        ← YAML 指标文件
```
