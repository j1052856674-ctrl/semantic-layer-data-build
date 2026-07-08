# 动态配置与 API 驱动架构设计方案

> **版本**: v3.0
> **日期**: 2026-07-03
> **目标**: 实现全自动、全联动、AI 可执行的配置管理架构

---

## 一、背景与目标

### 1.1 现状痛点

当前架构存在以下问题：

1. **人工修改成本高**：规则、Ontology、表映射等配置分散在 Markdown/YAML 文件中，人工修改容易遗漏
2. **联动性不足**：修改一处（如规则），无法自动同步到关联的表归属卡、Ontology 定义等
3. **AI 无法直接操作**：AI（Claude）无法直接修改配置，只能通过人工中转
4. **缺乏统一入口**：配置变更没有 API 化，无法自动化管理

### 1.2 设计目标

1. **全 API 化**：所有配置变更通过 API 完成，AI 可直接调用
2. **全联动**：修改一处，自动同步到所有关联位置
3. **AI 可执行**：AI 可通过 API 直接读取、修改、验证配置
4. **版本可控**：所有变更可追溯、可回滚

---

## 二、设计原则

### 2.1 API 优先

- 所有配置操作（增删改查）通过 API 完成
- AI 可通过 API 直接操作，无需人工介入
- 配置变更自动记录审计日志

### 2.2 单一事实源与读写分离

- **权威源**：Git 仓库中的 YAML 文件是配置的唯一持久化事实源
- **写路径**：API → YAML → 自动生成 SQLite → 热加载生效
- **读路径**：API 查询全部走 SQLite（运行时缓存），保证高性能
- **最终一致性**：YAML 变更后通过事件机制异步生成 SQLite，正常情况下 < 1s 同步完成；极端情况下通过 `GET /api/v1/config/health` 暴露同步状态

### 2.3 联动一致性

- 采用"单一事实源"模式
- 修改一处，触发级联更新
- 关联文件自动同步，无需人工手动修改多处
- **两阶段提交**：联动操作先在暂存区（staging）生成全部变更文件，校验通过后再原子替换目标文件，避免中间状态污染

### 2.4 AI 可执行

- AI 通过 MCP 或 REST API 调用系统
- AI 的操作（建议）进入"待审批"队列
- 审批通过后自动生效
- AI 仅允许触发"预览同步"和"预演执行"，全量生效需人工审批

### 2.5 版本控制

- 所有配置变更纳入版本控制（Git）
- 支持变更历史追溯
- 支持一键回滚（基于 commit id 或版本号）

---

## 三、整体架构

### 3.1 架构概览

```
AI 层（Claude）
    │
    │ 通过 MCP / REST API 调用
    │
    ▼
┌─────────────────────────────────────────┐
│              API 网关层                  │
│  ┌───────────────────────────────────┐ │
│  │ FastAPI 应用                      │ │
│  │  - 配置管理 API                   │ │
│  │  - 查询执行 API                   │ │
│  │  - 联动同步 API                   │ │
│  │  - 验证审查 API                   │ │
│  └───────────────────────────────────┘ │
└──────────────────┬──────────────────────┘
                   │
        ┌──────────┼──────────┐
        │          │          │
┌───────▼──────┐ ┌──▼─────┐ ┌─▼──────────┐
│  配置管理     │ │ 联动    │ │ 验证审查   │
│  Service     │ │ Service │ │ Service   │
│              │ │         │ │           │
│ - 规则 CRUD  │ │ - 级联  │ │ - 语法校验│
│ - Ontology   │ │   更新  │ │ - 映射校验│
│ - 表管理     │ │ - 依赖  │ │ - 意图校验│
│ - 批量操作   │ │   图    │ │ - 审批流  │
│ - 回滚       │ │ - 事务  │ │           │
└───────┬──────┘ └────┬────┘ └─────┬─────┘
        │             │            │
        └─────────────┴────────────┘
                      │
        ┌─────────────┼──────────────────┐
        │             │                  │
┌───────▼─────┐ ┌───▼────────┐ ┌───▼────────┐
│ Git 仓库     │ │ SQLite    │ │ 向量索引    │
│ (权威源)     │ │ (运行时)  │ │ (检索)      │
│              │ │           │ │            │
│ rules.yml    │ │ 缓存表    │ │ ontology   │
│ ontologies   │ │ 审计表    │ │ embeddings │
│ tables.yml   │ │ 版本表    │ │            │
└──────────────┘ └───────────┘ └────────────┘
```

### 3.2 存储层读写路径详解

```
写路径（变更流程）：
API 请求 → 校验参数 → 写入 YAML → Git commit → 触发事件 → 生成 SQLite → 热加载

读路径（查询流程）：
API 请求 → 校验 Token → 查询 SQLite → 返回结果
```

| 维度 | 写路径 | 读路径 |
|------|--------|--------|
| **目标** | YAML（Git 仓库） | SQLite（运行时缓存） |
| **触发方式** | API 请求 | API 请求 |
| **一致性** | 强一致（commit 后可见） | 最终一致（< 1s） |
| **冲突处理** | Git 冲突检测，人工介入 | 无冲突 |
| **回滚能力** | Git 历史 + /rollback API | 随 YAML 回滚自动重建 |

### 3.3 Git 集成方式

- **写文件后自动 commit**：API 写入 YAML 文件后，自动执行 `git commit`（配置化开关，开发环境可关闭）
- **自动 push**：commit 后可选自动 `git push`（推荐生产环境启用）
- **冲突检测**：提交前 `git pull --rebase`，若发生冲突则返回 `409 Conflict` 并附带冲突详情，由人工介入解决
- **变更记录**：每个 commit message 格式为 `[config-api] {action} {entity} {id} by {user/AI}`

### 3.4 核心组件

| 组件 | 职责 | 技术选型 |
|------|------|----------|
| **API Gateway** | 统一入口，路由转发，认证鉴权 | FastAPI + OAuth2 |
| **Config Service** | 配置 CRUD，版本管理，批量操作，回滚 | Python + YAML |
| **Sync Service** | 联动同步，级联更新，两阶段提交 | Python + 依赖图 |
| **Validation Service** | 配置校验，意图验证，审批流 | Pydantic + LLM |
| **Storage** | 持久化存储 | YAML + SQLite + Git |

---

## 四、API 接口设计

> **设计原则**：API 是原子操作，不涉及"审批"或"同意"等流程性概念。审批/同意是 AI Skill 工作流层面的逻辑，API 只负责执行具体的配置变更。

### 4.1 错误码规范

| HTTP 状态码 | 业务码 | 说明 |
|-------------|--------|------|
| 200 | OK | 成功 |
| 400 | BAD_REQUEST | 参数错误 |
| 401 | UNAUTHORIZED | 未认证 |
| 403 | FORBIDDEN | 无权限 |
| 404 | NOT_FOUND | 资源不存在 |
| 409 | CONFLICT | Git 冲突 / 版本冲突 |
| 422 | VALIDATION_ERROR | 校验失败 |
| 500 | INTERNAL_ERROR | 内部错误 |

统一错误响应：
```json
{
  "code": "VALIDATION_ERROR",
  "message": "规则 SQL 语法校验失败",
  "details": { "sql": "...", "error": "..." },
  "request_id": "req_xxx"
}
```

### 4.2 配置管理 API

#### 4.2.1 规则管理

**POST /api/v1/config/rules**
> 创建规则

**Request (Body):**
```json
{
  "id": "rule.order_trade_success",
  "sql": "SELECT * FROM orders WHERE status = 'success'",
  "description": "订单成功规则",
  "metric_id": "metric.order_success_rate",
  "tables": ["dp_fk_mart.fkfx_order_detail"],
  "fields": ["forder_state", "fcreate_time"],
  "status": "draft"
}
```

**Response (200):**
```json
{
  "id": "rule.order_trade_success",
  "sql": "SELECT * FROM orders WHERE status = 'success'",
  "description": "订单成功规则",
  "metric_id": "metric.order_success_rate",
  "tables": ["dp_fk_mart.fkfx_order_detail"],
  "fields": ["forder_state", "fcreate_time"],
  "status": "draft",
  "version": "v1.0",
  "created_at": "2024-07-03T14:23:01Z",
  "updated_at": "2024-07-03T14:23:01Z",
  "updated_by": "zhangsan"
}
```

**Response (422):**
```json
{
  "code": "VALIDATION_ERROR",
  "message": "规则 SQL 语法校验失败",
  "details": {
    "sql": "SELECT * FROM orders WHERE status = 'success'",
    "error": "表 dp_fk_mart.fkfx_order_detail 不存在"
  },
  "request_id": "req_abc123"
}
```

---

**GET /api/v1/config/rules**
> 查询所有规则

**Request (Query):**
```
GET /api/v1/config/rules?status=approved&page=1&page_size=20
```

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| status | string | 否 | 过滤状态（draft/pending_review/approved/rejected/deprecated） |
| page | int | 否 | 页码，默认 1 |
| page_size | int | 否 | 每页数量，默认 20 |

**Response (200):**
```json
{
  "items": [
    {
      "id": "rule.order_trade_success",
      "sql": "SELECT * FROM orders WHERE status = 'success'",
      "description": "订单成功规则",
      "status": "approved",
      "version": "v1.0",
      "created_at": "2024-07-03T14:23:01Z",
      "updated_at": "2024-07-03T14:23:01Z"
    }
  ],
  "total": 100,
  "page": 1,
  "page_size": 20
}
```

---

**GET /api/v1/config/rules/{id}**
> 查询单个规则

**Request (Path):**
```
GET /api/v1/config/rules/rule.order_trade_success
```

**Response (200):**
```json
{
  "id": "rule.order_trade_success",
  "sql": "SELECT * FROM orders WHERE status = 'success'",
  "description": "订单成功规则",
  "metric_id": "metric.order_success_rate",
  "tables": ["dp_fk_mart.fkfx_order_detail"],
  "fields": ["forder_state", "fcreate_time"],
  "status": "approved",
  "version": "v1.0",
  "created_at": "2024-07-03T14:23:01Z",
  "updated_at": "2024-07-03T14:23:01Z",
  "updated_by": "zhangsan",
  "approved_by": "lisi"
}
```

**Response (404):**
```json
{
  "code": "NOT_FOUND",
  "message": "规则不存在: rule.order_trade_success",
  "request_id": "req_def456"
}
```

---

**PUT /api/v1/config/rules/{id}**
> 更新规则（仅 draft 状态可编辑）

**Request (Body):**
```json
{
  "sql": "SELECT * FROM orders WHERE status = 'success' AND amount > 0",
  "description": "更新：增加金额校验",
  "tables": ["dp_fk_mart.fkfx_order_detail"],
  "fields": ["forder_state", "fcreate_time", "famount"]
}
```

**Response (200):**
```json
{
  "id": "rule.order_trade_success",
  "sql": "SELECT * FROM orders WHERE status = 'success' AND amount > 0",
  "description": "更新：增加金额校验",
  "status": "draft",
  "version": "v1.1",
  "updated_at": "2024-07-03T15:00:00Z",
  "updated_by": "zhangsan"
}
```

**Response (409):**
```json
{
  "code": "CONFLICT",
  "message": "规则状态为 approved，不可直接编辑。请先创建新版本。",
  "request_id": "req_ghi789"
}
```

---

**DELETE /api/v1/config/rules/{id}**
> 删除规则

**Request (Path):**
```
DELETE /api/v1/config/rules/rule.order_trade_success
```

**Response (200):**
```json
{
  "message": "规则已删除",
  "id": "rule.order_trade_success"
}
```

---

**POST /api/v1/config/rules/batch**
> 批量创建/更新规则

**Request (Body):**
```json
{
  "items": [
    {
      "action": "create",
      "data": {
        "id": "rule.a",
        "sql": "SELECT ...",
        "description": "规则 A",
        "status": "draft"
      }
    },
    {
      "action": "update",
      "id": "rule.b",
      "data": {
        "sql": "SELECT ...",
        "description": "更新规则 B"
      }
    }
  ],
  "atomic": true
}
```

**Response (200):**
```json
{
  "success": [
    { "id": "rule.a", "action": "create", "status": "success" },
    { "id": "rule.b", "action": "update", "status": "success" }
  ],
  "failed": [],
  "total": 2,
  "success_count": 2,
  "failed_count": 0
}
```

**Response (422, atomic=true 时部分失败):**
```json
{
  "code": "BATCH_PARTIAL_FAILURE",
  "message": "批量操作失败，全部回滚",
  "details": {
    "failed_item": {
      "index": 1,
      "id": "rule.b",
      "error": "规则不存在"
    }
  },
  "request_id": "req_jkl012"
}
```

#### 4.2.2 审批流程

**POST /api/v1/config/rules/{id}/submit**
> 提交审批（draft → pending_review）

**Request (Path + Body):**
```
POST /api/v1/config/rules/rule.order_trade_success/submit
```
```json
{
  "submitter": "zhangsan",
  "comment": "请审批此规则"
}
```

**Response (200):**
```json
{
  "id": "rule.order_trade_success",
  "status": "pending_review",
  "submitted_at": "2024-07-03T14:30:00Z",
  "submitter": "zhangsan"
}
```

---

**POST /api/v1/config/rules/{id}/approve**
> 审批通过（pending_review → approved）

**Request (Path + Body):**
```
POST /api/v1/config/rules/rule.order_trade_success/approve
```
```json
{
  "approver": "lisi",
  "comment": "审批通过"
}
```

**Response (200):**
```json
{
  "id": "rule.order_trade_success",
  "status": "approved",
  "approved_at": "2024-07-03T14:35:00Z",
  "approved_by": "lisi"
}
```

---

**POST /api/v1/config/rules/{id}/reject**
> 审批拒绝（pending_review → rejected）

**Request (Path + Body):**
```
POST /api/v1/config/rules/rule.order_trade_success/reject
```
```json
{
  "rejecter": "lisi",
  "reason": "SQL 逻辑有误，请修正"
}
```

**Response (200):**
```json
{
  "id": "rule.order_trade_success",
  "status": "rejected",
  "rejected_at": "2024-07-03T14:40:00Z",
  "rejected_by": "lisi",
  "reason": "SQL 逻辑有误，请修正"
}
```

#### 4.2.3 审批撤回 API

**POST /api/v1/config/rules/{id}/cancel-review**
> 撤回审批（pending_review → draft）

**Request (Path):**
```
POST /api/v1/config/rules/rule.order_trade_success/cancel-review
```

**Response (200):**
```json
{
  "id": "rule.order_trade_success",
  "status": "draft",
  "cancelled_at": "2024-07-03T14:45:00Z"
}
```

**Response (409):**
```json
{
  "code": "CONFLICT",
  "message": "规则状态不是 pending_review，无法撤回"
}
```

#### 4.2.4 Ontology 管理

**POST /api/v1/config/ontologies**
> 创建 Ontology

**Request (Body):**
```json
{
  "id": "ont.entity.order",
  "name": "订单实体",
  "type": "Entity",
  "tables": ["dp_fk_mart.fkfx_order_detail"],
  "metrics": ["metric.order_success_rate"],
  "fields": [
    { "name": "forder_id", "type": "string", "description": "订单 ID" },
    { "name": "fcreate_time", "type": "datetime", "description": "创建时间" }
  ]
}
```

**Response (200):**
```json
{
  "id": "ont.entity.order",
  "name": "订单实体",
  "type": "Entity",
  "tables": ["dp_fk_mart.fkfx_order_detail"],
  "metrics": ["metric.order_success_rate"],
  "fields": [
    { "name": "forder_id", "type": "string", "description": "订单 ID" },
    { "name": "fcreate_time", "type": "datetime", "description": "创建时间" }
  ],
  "status": "active",
  "created_at": "2024-07-03T14:23:01Z"
}
```

---

**GET /api/v1/config/ontologies**
> 查询所有 Ontology

**Request (Query):**
```
GET /api/v1/config/ontologies?type=Entity&page=1&page_size=20
```

**Response (200):**
```json
{
  "items": [
    {
      "id": "ont.entity.order",
      "name": "订单实体",
      "type": "Entity",
      "tables": ["dp_fk_mart.fkfx_order_detail"],
      "metrics": ["metric.order_success_rate"],
      "status": "active",
      "created_at": "2024-07-03T14:23:01Z"
    }
  ],
  "total": 10,
  "page": 1,
  "page_size": 20
}
```

---

**PUT /api/v1/config/ontologies/{id}**
> 更新 Ontology

**Request (Body):**
```json
{
  "name": "订单实体（更新）",
  "metrics": ["metric.order_success_rate", "metric.order_cancel_rate"]
}
```

**Response (200):**
```json
{
  "id": "ont.entity.order",
  "name": "订单实体（更新）",
  "type": "Entity",
  "tables": ["dp_fk_mart.fkfx_order_detail"],
  "metrics": ["metric.order_success_rate", "metric.order_cancel_rate"],
  "status": "active",
  "updated_at": "2024-07-03T15:00:00Z"
}
```

#### 4.2.4 表管理

**POST /api/v1/config/tables**
> 创建表配置

**Request (Body):**
```json
{
  "name": "dp_fk_mart.fkfx_order_detail",
  "ontology": "ont.entity.order",
  "fields": [
    { "name": "forder_id", "type": "string", "description": "订单 ID" },
    { "name": "fcreate_time", "type": "datetime", "description": "创建时间" }
  ],
  "rules": ["rule.order_trade_success"],
  "grain": "order_id",
  "grain_description": "订单粒度"
}
```

**Response (200):**
```json
{
  "name": "dp_fk_mart.fkfx_order_detail",
  "ontology": "ont.entity.order",
  "fields": [
    { "name": "forder_id", "type": "string", "description": "订单 ID" },
    { "name": "fcreate_time", "type": "datetime", "description": "创建时间" }
  ],
  "rules": ["rule.order_trade_success"],
  "grain": "order_id",
  "grain_description": "订单粒度",
  "created_at": "2024-07-03T14:23:01Z"
}
```

---

**GET /api/v1/config/tables**
> 查询所有表

**Response (200):**
```json
{
  "items": [
    {
      "name": "dp_fk_mart.fkfx_order_detail",
      "ontology": "ont.entity.order",
      "fields": [
        { "name": "forder_id", "type": "string", "description": "订单 ID" }
      ],
      "rules": ["rule.order_trade_success"],
      "grain": "order_id",
      "created_at": "2024-07-03T14:23:01Z"
    }
  ],
  "total": 50,
  "page": 1,
  "page_size": 20
}
```

---

**PUT /api/v1/config/tables/{name}**
> 更新表配置

**Request (Body):**
```json
{
  "fields": [
    { "name": "forder_id", "type": "string", "description": "订单 ID" },
    { "name": "fcreate_time", "type": "datetime", "description": "创建时间" },
    { "name": "famount", "type": "decimal", "description": "订单金额" }
  ]
}
```

**Response (200):**
```json
{
  "name": "dp_fk_mart.fkfx_order_detail",
  "ontology": "ont.entity.order",
  "fields": [
    { "name": "forder_id", "type": "string", "description": "订单 ID" },
    { "name": "fcreate_time", "type": "datetime", "description": "创建时间" },
    { "name": "famount", "type": "decimal", "description": "订单金额" }
  ],
  "updated_at": "2024-07-03T15:00:00Z"
}
```

#### 4.2.5 版本回滚

**POST /api/v1/config/rollback**
> 基于版本号回滚

**Request (Body):**
```json
{
  "target_version": "v3.2.1",
  "entity_ids": ["rule.order_trade_success"],
  "reason": "规则逻辑错误，回滚修复"
}
```

**Response (200):**
```json
{
  "message": "回滚成功",
  "target_version": "v3.2.1",
  "entity_ids": ["rule.order_trade_success"],
  "rolled_back_at": "2024-07-03T16:00:00Z",
  "triggered_sync": true,
  "operation_id": "op_abc123"
}
```

**回滚后行为：**

| 原版本状态 | 回滚后行为 | 是否自动同步 |
|-----------|-----------|------------|
| **approved** | 恢复为 approved，自动触发全量同步 | ✅ 是 |
| **draft** | 恢复为 draft，不自动同步 | ❌ 否 |
| **rejected** | 恢复为 rejected，不自动同步 | ❌ 否 |
| **deprecated** | 恢复为 deprecated，不自动同步 | ❌ 否 |

---

**POST /api/v1/config/rollback/{commit_id}**
> 基于 commit ID 回滚

**Request (Path + Body):**
```
POST /api/v1/config/rollback/abc123def456
```
```json
{
  "entity_ids": ["rule.order_trade_success"],
  "reason": "回滚到指定 commit"
}
```

**Response (200):**
```json
{
  "message": "回滚成功",
  "commit_id": "abc123def456",
  "entity_ids": ["rule.order_trade_success"],
  "rolled_back_at": "2024-07-03T16:00:00Z"
}
```

---

**GET /api/v1/config/history/{entity_type}**
> 查询变更历史

**Request (Path + Query):**
```
GET /api/v1/config/history/rule?entity_id=rule.order_trade_success&limit=10
```

**Response (200):**
```json
{
  "items": [
    {
      "version": "v3.2.1",
      "commit_id": "abc123",
      "action": "update",
      "entity_id": "rule.order_trade_success",
      "author": "zhangsan",
      "message": "更新规则 SQL",
      "timestamp": "2024-07-03T14:23:01Z"
    }
  ],
  "total": 50
}
```

### 4.3 联动同步 API

**POST /api/v1/config/sync/preview**
> 预览同步（AI 可调用，仅输出差异，不生效）

**Request (Body):**
```json
{
  "entity_ids": ["rule.order_trade_success"],
  "include_draft": true
}
```

**Response (200):**
```json
{
  "diff_report": {
    "added": [],
    "modified": [
      {
        "file": "data/mappings/table-cards/fkfx_order_detail.md",
        "before": "...",
        "after": "..."
      }
    ],
    "deleted": []
  },
  "affected_entities": [
    { "type": "rule", "id": "rule.order_trade_success" },
    { "type": "table", "id": "dp_fk_mart.fkfx_order_detail" }
  ]
}
```

---

**POST /api/v1/config/sync/dry-run**
> 预演执行（AI 可调用，模拟全量同步结果）

**Request (Body):**
```json
{
  "include_draft": true
}
```

**Response (200):**
```json
{
  "simulation_result": {
    "success": true,
    "affected_files": 10,
    "affected_entities": [
      { "type": "rule", "id": "rule.order_trade_success" },
      { "type": "ontology", "id": "ont.entity.order" }
    ]
  }
}
```

---

**POST /api/v1/config/sync**
> 全量同步（仅 admin/operator，仅同步 approved 配置）

**Request (Body):**
```json
{
  "entity_ids": ["rule.order_trade_success"],
  "sync_type": "incremental"
}
```

**Response (200):**
```json
{
  "message": "同步成功",
  "synced_entities": [
    { "type": "rule", "id": "rule.order_trade_success" }
  ],
  "synced_at": "2024-07-03T16:00:00Z"
}
```

---

**POST /api/v1/config/sync/rules/{id}**
> 同步单个规则及其关联（仅 approved 可同步）

**Request (Path):**
```
POST /api/v1/config/sync/rules/rule.order_trade_success
```

**Response (200):**
```json
{
  "message": "同步成功",
  "rule_id": "rule.order_trade_success",
  "affected_files": [
    "data/mappings/table-cards/fkfx_order_detail.md",
    "data/ontology/entities/order.md"
  ],
  "synced_at": "2024-07-03T16:00:00Z"
}
```

---

**GET /api/v1/config/dependencies/{id}**
> 查询依赖关系

**Request (Path):**
```
GET /api/v1/config/dependencies/rule.order_trade_success
```

**Response (200):**
```json
{
  "entity_id": "rule.order_trade_success",
  "dependencies": {
    "tables": ["dp_fk_mart.fkfx_order_detail"],
    "ontologies": ["ont.entity.order"],
    "fields": ["forder_state", "fcreate_time"],
    "metrics": ["metric.order_success_rate"]
  }
}
```

### 4.4 查询执行 API

**POST /api/v1/query**
> 执行自然语言查询

**Request (Body):**
```json
{
  "query": "查询本月订单成功率",
  "context": {
    "user_id": "user_001",
    "session_id": "sess_xxx"
  }
}
```

**Response (200):**
```json
{
  "run_id": "run_abc123",
  "status": "success",
  "sql": "SELECT COUNT(*) / SUM(total) FROM ...",
  "result": [
    { "month": "2024-07", "order_success_rate": "95.2%" }
  ],
  "matched_rules": ["rule.order_trade_success"],
  "execution_time_ms": 150
}
```

---

**GET /api/v1/query/{run_id}**
> 查询执行结果

**Request (Path):**
```
GET /api/v1/query/run_abc123
```

**Response (200):**
```json
{
  "run_id": "run_abc123",
  "status": "success",
  "sql": "SELECT COUNT(*) / SUM(total) FROM ...",
  "result": [
    { "month": "2024-07", "order_success_rate": "95.2%" }
  ],
  "execution_time_ms": 150
}
```

### 4.5 验证审查 API

**POST /api/v1/validate/rules/{id}**
> 验证规则（语法、映射、依赖）

**Request (Path):**
```
POST /api/v1/validate/rules/rule.order_trade_success
```

**Response (200):**
```json
{
  "rule_id": "rule.order_trade_success",
  "validation_results": {
    "syntax": { "status": "pass", "message": "SQL 语法正确" },
    "mapping": { "status": "pass", "message": "所有字段映射正确" },
    "dependency": { "status": "pass", "message": "所有依赖存在" }
  },
  "overall_status": "pass"
}
```

---

**POST /api/v1/validate/intent**
> 验证意图准确性

**Request (Body):**
```json
{
  "query": "查询本月订单成功率",
  "expected_rule_ids": ["rule.order_trade_success"],
  "context": {
    "user_id": "user_001",
    "session_id": "sess_xxx"
  }
}
```

**Response (200):**
```json
{
  "match_score": 0.92,
  "matched_rules": [
    { "rule_id": "rule.order_trade_success", "relevance": 0.95 }
  ],
  "differences": [
    { "field": "时间范围", "expected": "本月", "实际": "上月" }
  ],
  "suggested_queries": ["查询本月订单成功率"]
}
```

---

**GET /api/v1/validate/report**
> 获取验证报告

**Request (Query):**
```
GET /api/v1/validate/report?start_date=2024-07-01&end_date=2024-07-03
```

**Response (200):**
```json
{
  "report_id": "rep_abc123",
  "start_date": "2024-07-01",
  "end_date": "2024-07-03",
  "summary": {
    "total_validations": 100,
    "passed": 95,
    "failed": 5,
    "pass_rate": "95%"
  },
  "details": [
    { "rule_id": "rule.a", "status": "pass" },
    { "rule_id": "rule.b", "status": "fail", "reason": "SQL 语法错误" }
  ]
}
```

### 4.6 治理报告 API

**GET /api/v1/governance/intent**
> 意图准确性趋势

**Request (Query):**
```
GET /api/v1/governance/intent?start_date=2024-07-01&end_date=2024-07-03
```

**Response (200):**
```json
{
  "trend": [
    { "date": "2024-07-01", "accuracy": "92%" },
    { "date": "2024-07-02", "accuracy": "95%" },
    { "date": "2024-07-03", "accuracy": "93%" }
  ],
  "average_accuracy": "93.3%"
}
```

---

**GET /api/v1/governance/ontology**
> Ontology 映射质量

**Response (200):**
```json
{
  "ontology_id": "ont.entity.order",
  "mapping_quality": {
    "completeness": "95%",
    "consistency": "98%",
    "accuracy": "96%"
  },
  "issues": [
    { "field": "forder_id", "issue": "缺少描述" }
  ]
}
```

---

**GET /api/v1/governance/patterns**
> 查询模式分析

**Response (200):**
```json
{
  "patterns": [
    { "pattern": "SELECT * FROM orders", "frequency": 100, "avg_execution_time_ms": 200 },
    { "pattern": "SELECT COUNT(*) FROM users", "frequency": 50, "avg_execution_time_ms": 100 }
  ]
}
```

### 4.7 健康检查 API

**GET /api/v1/config/health**
> 查询系统健康状态

**Response (200):**
```json
{
  "status": "healthy",
  "git_commit": "abc123def456",
  "git_last_commit_time": "2024-07-03T16:00:00Z",
  "sqlite_last_update_time": "2024-07-03T16:00:01Z",
  "sync_status": "synced",
  "pending_sync_count": 0,
  "version": "v3.0"
}
```

**字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `status` | string | 系统状态：healthy/degraded/unhealthy |
| `git_commit` | string | 最新 Git commit ID |
| `git_last_commit_time` | datetime | 最新 Git commit 时间 |
| `sqlite_last_update_time` | datetime | SQLite 最后更新时间 |
| `sync_status` | string | 同步状态：synced/syncing/failed |
| `pending_sync_count` | int | 待同步配置数量 |
| `version` | string | 系统版本 |

**sync_status 状态机：**

| 状态 | 触发条件 |
|------|----------|
| `synced` | SQLite 最后更新时间 ≥ Git 最后 commit 时间 |
| `syncing` | SQLite 正在重建中（事件触发后、完成前） |
| `failed` | SQLite 重建失败，或 SQLite 更新时间落后 Git 超过阈值（如 30s） |

---

## 五、YAML 文件规范

### 5.1 文件结构

```
data/
├── rules/                          # 规则配置（权威源）
│   ├── rule.order_trade_success.yml
│   ├── rule.exclude_test_order.yml
│   └── ...
├── ontologies/                     # Ontology 配置（权威源）
│   ├── ont.entity.order.yml
│   ├── ont.entity.user.yml
│   └── ...
├── tables/                           # 表配置（权威源）
│   ├── dp_fk_mart.fkfx_order_detail.yml
│   └── ...
├── metrics/                          # 指标配置（权威源）
│   ├── metric.order_success_rate.yml
│   └── ...
└── _schema/                          # 文件结构规范
    ├── rule.schema.yml
    ├── ontology.schema.yml
    ├── table.schema.yml
    └── metric.schema.yml
```

### 5.2 Rule YAML 规范

**文件命名**：`{rule_id}.yml`，如 `rule.order_trade_success.yml`

**文件内容**：
```yaml
# rule.order_trade_success.yml
id: rule.order_trade_success          # 规则 ID（必填，唯一）
sql: |                                # SQL 表达式（必填）
  SELECT 
    COUNT(CASE WHEN status = 'success' THEN 1 END) * 1.0 / COUNT(*) 
  FROM dp_fk_mart.fkfx_order_detail 
  WHERE dt = '{dt}'
description: "计算订单成功率"           # 规则描述（必填）
metric_id: metric.order_success_rate  # 关联的指标 ID（可选）
tables:                               # 关联的物理表（必填）
  - dp_fk_mart.fkfx_order_detail
fields:                               # 关联的字段（必填）
  - forder_state
  - fcreate_time
dimensions:                           # 关联维度（可选，用于 grain 联动范围判定）
  - time
  - user
status: approved                      # 状态（必填）
version: "v1.0"                       # 版本号（必填）
created_at: "2024-07-03T14:23:01Z"    # 创建时间（必填）
updated_at: "2024-07-03T14:23:01Z"    # 更新时间（必填）
updated_by: "zhangsan"                # 更新者（必填）
approved_by: "lisi"                   # 审批者（可选）
```

**字段约束：**

| 字段 | 类型 | 必填 | 约束 |
|------|------|------|------|
| `id` | string | ✅ | 唯一，格式 `rule.{name}` |
| `sql` | string | ✅ | 不能为空 |
| `description` | string | ✅ | 不能为空 |
| `metric_id` | string | ❌ | 格式 `metric.{name}` |
| `tables` | List[string] | ✅ | 至少一个 |
| `fields` | List[string] | ✅ | 至少一个 |
| `dimensions` | List[string] | ❌ | 枚举：time/user/product，用于 grain 联动范围判定 |
| `status` | string | ✅ | 枚举：draft/pending_review/approved/rejected/deprecated |
| `version` | string | ✅ | 语义化版本，如 `v1.0` |
| `created_at` | datetime | ✅ | ISO 8601 格式 |
| `updated_at` | datetime | ✅ | ISO 8601 格式 |
| `updated_by` | string | ✅ | 用户名 |
| `approved_by` | string | ❌ | 用户名 |

### 5.3 Ontology YAML 规范

**文件命名**：`{ontology_id}.yml`，如 `ont.entity.order.yml`

**文件内容**：
```yaml
# ont.entity.order.yml
id: ont.entity.order                  # Ontology ID（必填，唯一）
name: "订单实体"                       # 名称（必填）
type: Entity                          # 类型（必填）
tables:                               # 关联的物理表（必填）
  - dp_fk_mart.fkfx_order_detail
metrics:                              # 支持的指标（必填）
  - metric.order_success_rate
  - metric.order_cancel_rate
fields:                               # 字段映射（必填）
  - name: forder_id
    type: string
    description: "订单 ID"
  - name: fcreate_time
    type: datetime
    description: "创建时间"
status: active                        # 状态（必填）
created_at: "2024-07-03T14:23:01Z"    # 创建时间（必填）
updated_at: "2024-07-03T14:23:01Z"    # 更新时间（必填）
```

**字段约束：**

| 字段 | 类型 | 必填 | 约束 |
|------|------|------|------|
| `id` | string | ✅ | 唯一，格式 `ont.{type}.{name}` |
| `name` | string | ✅ | 不能为空 |
| `type` | string | ✅ | 枚举：Entity/State/Event |
| `tables` | List[string] | ✅ | 至少一个 |
| `metrics` | List[string] | ✅ | 至少一个 |
| `fields` | List[Object] | ✅ | 至少一个 |
| `status` | string | ✅ | 枚举：active/deprecated |
| `created_at` | datetime | ✅ | ISO 8601 格式 |
| `updated_at` | datetime | ✅ | ISO 8601 格式 |

### 5.4 TableConfig YAML 规范

**文件命名**：`{table_name}.yml`，如 `dp_fk_mart.fkfx_order_detail.yml`

**文件内容**：
```yaml
# dp_fk_mart.fkfx_order_detail.yml
name: dp_fk_mart.fkfx_order_detail    # 物理表名（必填，唯一）
ontology: ont.entity.order            # 主 Ontology（必填）
fields:                               # 字段列表（必填）
  - name: forder_id
    type: string
    description: "订单 ID"
  - name: fcreate_time
    type: datetime
    description: "创建时间"
  - name: famount
    type: decimal
    description: "订单金额"
rules:                                # 关联的规则（必填）
  - rule.order_trade_success
grain: order_id                       # 表粒度（必填）
grain_description: "订单粒度"          # 粒度说明（可选）
created_at: "2024-07-03T14:23:01Z"    # 创建时间（必填）
updated_at: "2024-07-03T14:23:01Z"    # 更新时间（必填）
```

**字段约束：**

| 字段 | 类型 | 必填 | 约束 |
|------|------|------|------|
| `name` | string | ✅ | 唯一，格式 `db.table` |
| `ontology` | string | ✅ | 关联的 Ontology ID |
| `fields` | List[Object] | ✅ | 至少一个 |
| `rules` | List[string] | ✅ | 规则 ID 列表 |
| `grain` | string | ✅ | 枚举：transaction/daily/user |
| `grain_description` | string | ❌ | 粒度说明，如"订单粒度" |
| `grain_key` | string | ❌ | 粒度实例值，如 `order_id` |
| `grain_description` | string | ❌ | 粒度说明 |
| `created_at` | datetime | ✅ | ISO 8601 格式 |
| `updated_at` | datetime | ✅ | ISO 8601 格式 |

### 5.5 Metric YAML 规范

**文件命名**：`{metric_id}.yml`，如 `metric.order_success_rate.yml`

**文件内容**：
```yaml
# metric.order_success_rate.yml
id: metric.order_success_rate         # 指标 ID（必填，唯一）
name: "订单成功率"                    # 指标名称（必填）
description: "计算订单成功的比例"     # 指标描述（必填）
ontology_id: ont.entity.order         # 归属的 Ontology（必填）
rule_ids:                             # 关联的规则（必填）
  - rule.order_trade_success
unit: "%"                             # 单位（可选）
created_at: "2024-07-03T14:23:01Z"   # 创建时间（必填）
updated_at: "2024-07-03T14:23:01Z"   # 更新时间（必填）
```

**字段约束：**

| 字段 | 类型 | 必填 | 约束 |
|------|------|------|------|
| `id` | string | ✅ | 唯一，格式 `metric.{name}` |
| `name` | string | ✅ | 不能为空 |
| `description` | string | ✅ | 不能为空 |
| `ontology_id` | string | ✅ | 关联的 Ontology ID |
| `rule_ids` | List[string] | ✅ | 至少一个 |
| `unit` | string | ❌ | 单位，如 `%`、`元` |
| `created_at` | datetime | ✅ | ISO 8601 格式 |
| `updated_at` | datetime | ✅ | ISO 8601 格式 |

---

## 六、数据模型

### 6.1 核心实体

#### 规则（Rule）

```
Rule
├── id: string              # 规则 ID（如 rule.order_trade_success）
├── sql: string             # SQL 表达式
├── description: string     # 规则描述
├── metric_id: string       # 关联的指标 ID（新增，桥接 Ontology）
├── tables: List[string]    # 关联的物理表
├── fields: List[string]    # 关联的字段
├── dimensions: List[string] # 关联维度（如 ["time", "user"]）
├── status: string          # 状态（draft/pending_review/approved/rejected/deprecated）
├── version: string         # 版本号
├── created_at: datetime    # 创建时间
├── updated_at: datetime    # 更新时间
├── updated_by: string      # 更新者
└── approved_by: string     # 审批者（新增）
```

#### 指标（Metric）—— 新增实体

```
Metric
├── id: string              # 指标 ID（如 metric.order_success_rate）
├── name: string            # 指标名称（如"订单成功率"）
├── description: string     # 指标描述
├── ontology_id: string     # 归属的 Ontology ID
├── rule_ids: List[string]  # 关联的规则 ID 列表
└── unit: string            # 单位（如"%"）
```

#### Ontology

```
Ontology
├── id: string              # Ontology ID（如 ont.entity.order）
├── name: string            # 名称
├── type: string            # 类型（Entity/State/Event）
├── tables: List[string]    # 关联的物理表
├── metrics: List[string]   # 支持的指标 ID 列表
├── fields: List[Field]     # 字段映射
└── status: string          # 状态
```

#### 表配置（TableConfig）

```
TableConfig
├── name: string            # 物理表名
├── ontology: string        # 主 Ontology
├── fields: List[Field]     # 字段列表
├── rules: List[string]     # 关联的规则 ID
├── grain: string           # 表粒度（如 order_id, day, user_id）
└── grain_description       # 粒度说明，描述粒度如何影响联动范围
```

**grain 与联动范围的关系：**

| grain 类型 | 示例 | 联动影响 |
|-----------|------|----------|
| `transaction` | order_id | 更新表字段会影响所有关联该表的 Rule |
| `daily` | day | 更新表配置仅影响时间维度相关的 Rule |
| `user` | user_id | 更新表配置影响用户维度相关的 Rule |

### 6.2 依赖关系图

```
Metric ←── Rule ──→ TableConfig
  │          │         │
  │          │         ▼
  │          │    Ontology
  │          │         │
  └──────────┴─────────┘
```

- **Rule 依赖 Metric**：规则绑定到具体指标
- **Rule 依赖 TableConfig**：规则关联到具体表
- **TableConfig 依赖 Ontology**：表归属到 Ontology
- **Ontology 包含 Metric**：Ontology 通过 Metric 间接引用 Rule

### 6.3 依赖追踪

```python
# 依赖关系示例
dependencies = {
    "rule.order_trade_success": {
        "metric": "metric.order_success_rate",
        "tables": ["dp_fk_mart.fkfx_order_detail"],
        "ontologies": ["ont.entity.order"],
        "fields": ["forder_state"]
    },
    "metric.order_success_rate": {
        "rules": ["rule.order_trade_success"],
        "ontologies": ["ont.entity.order"]
    },
    "ont.entity.order": {
        "tables": ["dp_fk_mart.fkfx_order_detail"],
        "metrics": ["metric.order_success_rate"],
        "rules": ["rule.order_trade_success", "rule.exclude_test_order"]
    }
}
```

---

## 七、联动机制

### 7.1 联动触发条件

当以下配置发生变更时，触发级联更新：

1. **规则变更**：更新 `rule-to-sql.yml` → 同步到关联的 `table-cards/*.md`
2. **Ontology 变更**：更新 `ontology/*.md` → 同步到关联的 `table-cards/*.md`
3. **表配置变更**：更新 `table-cards/*.md` → 同步到关联的 `ontology/*.md`

### 7.2 联动流程（两阶段提交）

```
用户/AI 修改 Rule
    │
    ▼
阶段 1：生成暂存区变更
    │
    ├─→ 解析变更影响范围（依赖图）
    ├─→ 在 .staging/ 目录生成所有待变更文件
    ├─→ 执行完整性校验（语法、引用、冲突）
    │
    ▼
阶段 2：原子生效
    │
    ├─→ 校验全部通过？
    │       ├── 是 → 原子替换目标文件
    │       └── 否 → 回滚暂存区，返回错误
    │
    ▼
Git commit（原子操作）
    │
    ▼
触发 reload（热加载）
    │
    ▼
配置生效
```

### 7.3 事务与回滚

| 场景 | 处理方式 |
|------|----------|
| **暂存区校验失败** | 直接丢弃 `.staging/` 目录，不触碰目标文件 |
| **Git commit 失败** | 回滚暂存区，返回 409 CONFLICT |
| **热加载失败** | 标记同步状态为 `FAILED`，支持手动重试或回滚 |
| **联动中间步骤失败** | 整个事务回滚，确保不会出现半生效状态 |

### 7.4 批量操作的联动合并策略

**问题**：批量更新 100 条 Rule 时，是否触发 100 次联动？

**解决方案**：批量操作成功后，合并为一次联动事务

```
批量创建/更新 100 条 Rule
    │
    ▼
阶段 1：批量写入 YAML（100 个文件）
    │
    ▼
阶段 2：合并依赖图（一次性计算所有变更的影响范围）
    │
    ▼
阶段 3：生成暂存区变更（合并所有关联文件的变更）
    │
    ▼
阶段 4：执行单次两阶段提交
    │
    ▼
单次 Git commit
    │
    ▼
单次热加载
```

**关键约束**：
- 批量操作原子性：`atomic=true` 时，100 条 Rule 全部成功才触发联动
- 批量操作非原子性：`atomic=false` 时，成功的 Rule 合并为一次联动事务
- 联动范围：合并计算所有成功 Rule 的依赖图并集，避免重复计算

### 7.5 依赖图构建方式

- **自动解析**：系统启动时自动从 YAML 文件中解析 `tables`、`fields`、`metric_id`、`dimensions` 等字段构建依赖图
- **显式声明**：用户可在配置中显式声明 `depends_on` 字段，覆盖自动解析结果
- **缓存更新**：每次配置变更后增量更新依赖图，无需全量重建
- **dimensions 联动过滤**：联动时比较 TableConfig.grain 与 Rule.dimensions 的交集，交集为空则不触发该 Rule 的联动

---

## 八、AI 执行流程

### 8.1 AI 操作模式

AI 可以通过以下方式操作：

1. **读取配置**：查询当前规则、Ontology、表配置
2. **提交建议**：提交变更建议（进入待审批队列）
3. **触发预览同步**：触发预览同步（查看差异，不生效）
4. **执行查询**：执行自然语言查询

### 8.2 AI 执行示例

```
AI（Claude）
    │
    │ 1. 读取当前配置
    │ GET /api/v1/config/rules
    ▼
获取规则列表
    │
    │ 2. 发现规则缺失
    │ POST /api/v1/config/rules
    ▼
创建新规则（状态：draft）
    │
    │ 3. 预览联动效果
    │ POST /api/v1/config/sync/preview
    ▼
查看差异报告
    │
    │ 4. 验证配置
    │ POST /api/v1/validate/rules/{id}
    ▼
验证通过
    │
    │ 5. 提交审批
    │ POST /api/v1/config/rules/{id}/submit
    ▼
进入待审批队列（状态：pending_review）
    │
    │ 6. 人工审批通过
    │ POST /api/v1/config/rules/{id}/approve
    ▼
规则生效（状态：approved），自动触发同步
```

### 8.3 AI 权限控制

| 操作 | AI 权限 | 说明 |
|------|---------|------|
| 读取配置 | ✅ 允许 | AI 可查询所有配置 |
| 创建规则 | ⚠️ 需审批 | AI 创建后进入 draft 状态 |
| 修改规则 | ⚠️ 需审批 | AI 修改后进入 draft 状态 |
| 删除规则 | ❌ 禁止 | 仅 admin 可删除 |
| 预览同步 | ✅ 允许 | AI 可调用 preview/dry-run |
| 全量同步 | ❌ 禁止 | 仅 admin/operator 可执行 |
| 执行查询 | ✅ 允许 | AI 可直接执行查询 |
| 提交审批 | ✅ 允许 | AI 可提交自己的 draft 进入审批 |

---

## 九、深度校验与改进

### 9.1 可行性深度分析

#### 9.1.1 存储层技术可行性

**写路径可行性评估：**

| 环节 | 可行性 | 风险点 | 缓解措施 |
|------|--------|--------|----------|
| API → YAML 写入 | ✅ 高 | 文件系统并发写入冲突 | 使用文件锁（flock）或操作队列串行化 |
| YAML → Git commit | ⚠️ 中 | 并发 commit 冲突、Git 远程不可用 | 引入操作队列，失败时返回 409 并允许重试 |
| 触发事件 → SQLite | ✅ 高 | 事件丢失（服务重启） | 启动时全量扫描 YAML → SQLite 补偿 |
| SQLite → 热加载 | ✅ 高 | 加载过程中读请求读到旧数据 | 双缓冲切换：先生成新 SQLite → 原子 rename → 通知加载 |

**关键问题：Git 作为写后端的可行性**

Git 并非为高频写入设计。假设 AI 批量操作每秒产生 10 次配置变更：
- Git commit 会产生 10 个 commit，仓库迅速膨胀
- `git pull --rebase` 在并发场景下冲突概率高

**改进措施：**
1. **批量化 Git commit**：设置 commit 窗口（如 5 秒内合并为一个 commit），而非每次 API 调用都 commit
2. **本地 Git + 远程镜像**：本地 Git 仓库作为权威源，远程作为镜像。本地 commit 立即返回成功，异步 push 到远程
3. **压缩策略**：定期 `git gc` 压缩仓库，或设置自动归档脚本

#### 9.1.2 两阶段提交的可行性

文件系统的"原子替换"在不同操作系统上的行为：

| 操作系统 | rename 原子性 | 跨卷原子性 | 风险 |
|----------|--------------|-----------|------|
| Linux | ✅ 是 | ❌ 否 | 跨文件系统 rename 非原子 |
| macOS | ✅ 是 | ❌ 否 | 同上 |
| Windows | ⚠️ 部分 | ❌ 否 | 目标文件被占用时 rename 失败 |

**改进措施：**
1. 确保 `.staging/` 和目标文件在同一文件系统（同卷）
2. Windows 环境下，热加载前需确保目标文件未被占用（通过文件句柄管理）
3. 引入"写时复制"模式：新文件写入临时名 → 原子 rename 替换旧文件

### 9.2 联动规则完善性分析

#### 9.2.1 联动方向的完整性

当前方案只定义了单向联动（A → B），缺少以下场景：

| 缺失场景 | 影响 | 建议 |
|----------|------|------|
| 外部修改（人工编辑 YAML）触发联动 | 人工绕开 API 修改文件时，联动不会触发 | 文件系统监听（inotify/watchdog）触发联动 |
| 删除操作的联动 | 删除 Rule 时，关联的 table-cards 是否清理？ | 定义"安全删除"和"级联删除"两种模式（详见下方） |
| 批量操作的联动范围 | 批量更新 100 条 Rule 时，是否触发 100 次联动？ | 批量操作合并为一次联动事务 |

**删除模式定义：**

| 删除模式 | 行为 | 适用场景 | API |
|----------|------|----------|-----|
| **安全删除（safe）** | 若存在其他实体引用，返回 409 + 引用者列表，拒绝删除 | 默认模式，防止误删 | `DELETE /api/v1/config/rules/{id}?mode=safe` |
| **级联删除（cascade）** | 删除目标并自动清理所有引用关系（从其他实体的关联列表中移除该 ID） | 需 admin 权限 + 二次确认 | `DELETE /api/v1/config/rules/{id}?mode=cascade` |

**补充规则：**

```
联动方向矩阵：
                    触发变更
              Rule    Ontology    Table
           ┌───────┬─────────┬────────┐
联动目标   │       │         │        │
Rule       │   -   │   间接   │   间接  │
Ontology   │   ✅   │    -    │   ✅    │
Table      │   ✅   │   ✅    │    -    │
```

- **Rule → Ontology/Table**：直接联动（已有）
- **Ontology → Table**：直接联动（已有）
- **Table → Ontology**：直接联动（已有）
- **Ontology → Rule**：间接联动（通过 Metric 实体桥接）
- **Table → Rule**：间接联动（通过依赖图反向追踪）

#### 9.2.2 依赖图的增量更新机制

**问题**：方案说"每次配置变更后增量更新依赖图"，但没有定义增量更新的具体逻辑。

**改进：依赖图增量更新算法**

```python
def update_dependency_graph(change):
    """
    增量更新依赖图
    """
    entity_id = change.entity_id
    old_deps = dependency_graph.get(entity_id, {})
    new_deps = parse_dependencies(change.data)
    
    # 1. 找出被移除的依赖
    removed = set(old_deps).difference(set(new_deps))
    for dep in removed:
        dependency_graph[dep].remove(entity_id)
    
    # 2. 找出新增的依赖
    added = set(new_deps).difference(set(old_deps))
    for dep in added:
        dependency_graph[dep].add(entity_id)
    
    # 3. 更新实体自身的依赖
    dependency_graph[entity_id] = new_deps
    
    # 4. 检测循环依赖
    if has_cycle(dependency_graph):
        raise CircularDependencyError(f"变更导致循环依赖: {entity_id}")
```

#### 9.2.3 grain 联动范围的精确化

**问题**：`daily` grain 的联动影响描述为"仅影响时间维度相关的 Rule"，但如何判定 Rule 是否"时间维度相关"？

**改进：grain 影响判定规则**

| grain | 判定依据 | 联动范围 |
|-------|----------|----------|
| `transaction` | 无条件 | 所有关联该表的 Rule |
| `daily` | Rule 的 SQL 中包含时间字段（如 `dt`、`created_at`） | 仅影响包含时间字段的 Rule |
| `user` | Rule 的 SQL 中包含用户维度字段（如 `user_id`） | 仅影响包含用户维度字段的 Rule |

**技术实现**：
- 在 Rule 元数据中增加 `dimensions` 字段（如 `["time", "user"]`）
- 联动时比较 TableConfig.grain 与 Rule.dimensions 的交集
- 交集为空则不触发该 Rule 的联动

### 9.3 异常与兜底设计

#### 9.3.1 并发控制

**问题**：多个 API 请求同时修改同一 Rule，会导致后覆盖前。

**解决方案：串行化配置写操作队列**

```
┌─────────────────────────────────────────┐
│         配置写操作队列（单线程）           │
│                                         │
│  API 请求 A  ──→  入队  ──→  执行写入   │
│  API 请求 B  ──→  入队  ──→  等待       │
│  API 请求 C  ──→  入队  ──→  等待       │
│                                         │
└─────────────────────────────────────────┘
```

**关键约束：**

| 维度 | 策略 | 预期 TPS |
|------|------|----------|
| **写操作** | 串行化队列，单线程执行 | 10-20 TPS |
| **读操作** | 并发执行，无限制 | 1000+ TPS |
| **Git commit** | 批量化，5 秒窗口合并 | 1-2 commits/秒 |
| **SQLite 生成** | 异步执行，不影响写操作 | 无限制 |

**并发场景处理：**

| 场景 | 处理方式 |
|------|----------|
| 双用户同时编辑同一 draft | 串行化队列保证顺序执行，后保存者收到 409，需合并后重试 |
| 用户编辑时 Rule 被审批通过 | 编辑请求返回 409，提示"规则状态已变更" |
| 批量操作部分失败 | 原子模式下全部回滚，非原子模式返回成功/失败明细 |

#### 9.3.2 补偿与兜底机制

| 异常场景 | 根因 | 兜底措施 |
|----------|------|----------|
| **SQLite 与 YAML 不一致** | 事件丢失或服务重启 | 启动时扫描 YAML 最后修改时间 > SQLite 更新时间，则强制重建 SQLite |
| **Git commit 成功但 push 失败** | 网络中断 | 异步重试队列，最多重试 3 次；失败后标记"待同步"状态 |
| **暂存区残留** | 进程崩溃导致 .staging/ 未清理 | 启动时扫描并清理超过 1 小时的暂存区 |
| **审批流程中断** | 审批者离职或长期不处理 | 设置审批超时（如 7 天），超时自动拒绝或转派 |
| **回滚后关联缺失** | 回滚到旧版本，引用的 Ontology/Table 已不存在 | 回滚前校验关联完整性，缺失时返回错误并提示 |
| **AI 批量操作部分失败** | 原子模式下全部失败，但已消耗资源 | 记录失败日志，支持从失败点重试 |

#### 9.3.3 审批流程的边界情况

**审批通知机制：**

```
AI submit → 写入消息队列（如 Redis Stream）
    │
    ▼
通知服务消费消息
    │
    ├──→ 邮件通知审批者
    ├──→ 企业微信/钉钉通知
    └──→ 系统内消息（前端轮询获取）
```

**审批超时处理：**

| 超时策略 | 处理方式 | 适用场景 |
|----------|----------|----------|
| **自动拒绝** | 超时后状态变为 rejected，AI 可重新提交 | 一般审批 |
| **自动通过** | 超时后状态变为 approved（需配置） | 低风险变更、紧急发布 |
| **转派** | 超时后转给上级审批者 | 关键变更 |

#### 9.3.4 权限安全兜底

**Token 安全：**

| 维度 | 策略 |
|------|------|
| **有效期** | Token 有效期 24 小时，AI Token 有效期 1 小时（因高频调用） |
| **刷新** | 支持 `POST /api/v1/auth/refresh` 刷新 Token |
| **吊销** | Admin 可随时吊销特定 Token（写入黑名单） |
| **审计** | 所有 AI 操作记录完整审计日志，保留 180 天 |

---

## 十、实施计划

### Phase 1：基础 API（Week 1）

1. 搭建 FastAPI 框架 + OAuth2 认证
2. 实现配置管理 API（规则/Ontology/表的 CRUD）
3. 实现 YAML 文件持久化 + Git 自动 commit
4. 实现基础校验 + 错误码规范

### Phase 2：联动同步（Week 2）

1. 实现依赖图构建（自动解析 + 显式声明）
2. 实现两阶段提交联动机制
3. 实现级联更新 + 暂存区
4. 实现变更审计日志

### Phase 3：AI 集成与审批流（Week 3）

1. 实现 MCP 接口
2. 实现 AI 操作权限控制
3. 实现审批流程（submit → approve/reject）
4. 实现 AI 执行日志

### Phase 4：治理平台（Week 4）

1. 实现意图验证 API（含输入输出 Schema）
2. 实现 Ontology 验证 API
3. 实现查询模式分析
4. 实现版本回滚 API

---

## 十一、未来扩展（Phase 5+）

| 扩展项 | 说明 | 当前处理 |
|--------|------|----------|
| **宽表生成建议** | 基于查询模式分析，自动推荐物化视图/宽表 | 暂不实现，仅在治理报告 API 预留占位 |
| **Metric 实体扩展** | 指标中心化管理，支持复合指标 | v2 基础数据模型已预留 |
| **多环境发布** | dev → staging → prod 的流水线发布 | 通过 Git branch 策略实现 |

---

## 十二、风险与应对

| 风险 | 影响 | 应对措施 |
|------|------|----------|
| **配置冲突** | 高 | 引入版本控制，冲突时返回 409，人工介入解决 |
| **联动错误** | 高 | 引入两阶段提交，失败时回滚暂存区，不污染目标文件 |
| **AI 误操作** | 中 | 权限控制 + 审批流程 + preview/dry-run 隔离 |
| **读到过期数据** | 中 | 读写分离 + 最终一致性策略 + /health 接口暴露同步状态 |
| **性能问题** | 中 | 引入 SQLite 缓存 + 异步处理 + 增量更新依赖图 |

---

## 十三、总结

本方案通过**API 化 + 联动同步 + AI 可执行**，解决了当前架构的痛点：

1. **全 API 化**：AI 可直接操作，无需人工介入
2. **全联动**：修改一处，自动同步到所有关联位置（两阶段提交保证原子性）
3. **版本可控**：所有变更可追溯、可回滚（基于 Git + /rollback API）
4. **渐进实施**：分 Phase 实施，降低风险

---

> **下一步**：确认方案后，进入详细设计阶段（接口定义 + 数据模型 + 代码框架）。
