# 语义层统一 API 设计文档

> **版本**: v4.0
> **日期**: 2026-07-03
> **定位**: 动态配置 + 语义查询的统一 API 权威源
> **前置文档**: `docs/agent-driven-architecture-v3.2.md`

---

## 目录

1. [背景与目标](#一背景与目标)
2. [设计原则](#二设计原则)
3. [整体架构](#三整体架构)
4. [异常处理与兜底机制](#四异常处理与兜底机制)
5. [完整 API 规范](#五完整-api-规范)
6. [YAML 文件规范](#六yaml-文件规范)
7. [数据模型](#七数据模型)
8. [联动机制](#八联动机制)
9. [运行环境与依赖组件](#九运行环境与依赖组件)
10. [实施计划](#十实施计划)
11. [风险与应对](#十一风险与应对)

---

## 一、背景与目标

### 1.1 现状痛点

1. **配置分散**：规则、Ontology、表映射等配置分散在 Markdown/YAML 文件中，人工修改容易遗漏
2. **联动性不足**：修改一处（如规则），无法自动同步到关联的表归属卡、Ontology 定义等
3. **AI 无法直接操作**：AI 无法直接修改配置，只能通过人工中转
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
- **缓存失效策略**：
  - 写路径成功 → 发布缓存失效事件 → 异步重建 SQLite
  - 读路径命中缓存 → 返回缓存数据
  - 缓存重建失败 → 标记同步状态为 `FAILED`，读路径回退到 YAML 权威源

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
- **运行时交互规则详见 `_agent-runtime-flow.md`**，API 文档不重复描述

### 2.5 版本控制

- 所有配置变更纳入版本控制（Git）
- 支持变更历史追溯
- 支持一键回滚（基于 commit id 或版本号）

---

## 三、整体架构

### 3.1 架构概览

```
AI 层（Claude / 其他 Agent）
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
│ rules/       │ │ 缓存表    │ │ ontology   │
│ ontologies/  │ │ 审计表    │ │ embeddings │
│ tables/      │ │ 版本表    │ │            │
└──────────────┘ └───────────┘ └────────────┘
```

### 3.2 存储层读写路径详解

**写路径（变更流程）**：
API 请求 → 校验参数 → 写入 YAML → Git commit → 触发事件 → 生成 SQLite → 热加载

**读路径（查询流程）**：
API 请求 → 校验 Token → 查询 SQLite → 返回结果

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
| **API Gateway** | 统一入口，路由转发 | FastAPI |
| **Config Service** | 配置 CRUD，版本管理，批量操作，回滚 | Python + YAML |
| **Sync Service** | 联动同步，级联更新，两阶段提交 | Python + 依赖图 |
| **Validation Service** | 配置校验，意图验证 | Pydantic + LLM |
| **Storage** | 持久化存储 | YAML + SQLite + Git |

---

## 四、异常处理与兜底机制

### 4.1 API 故障兜底

#### 场景 1：API 服务不可用

```python
class SemanticSQLAPI:
    def get_semantic_context(self, question: str, max_retries: int = 3) -> dict:
        """获取语义上下文，带重试和降级"""

        # 1. 尝试从本地缓存获取
        cached = self._get_from_cache(question)
        if cached and not self._is_cache_expired(cached):
            return cached

        # 2. 调用 API（带重试）
        for attempt in range(max_retries):
            try:
                response = self._call_api(question, timeout=5)
                if response.status_code == 200:
                    # 更新缓存
                    self._update_cache(question, response.json())
                    return response.json()
            except requests.Timeout:
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                    continue
            except requests.RequestException:
                break

        # 3. 回退到本地文件
        return self._fallback_to_local(question)

    def _fallback_to_local(self, question: str) -> dict:
        """API 不可用时回退到本地文件"""
        try:
            with open("data/config/rules.yml", "r", encoding="utf-8") as f:
                rules = yaml.safe_load(f)
            return {"rules": rules, "source": "local_fallback"}
        except FileNotFoundError:
            return {"rules": [], "source": "empty", "warning": "API 不可用且本地文件缺失"}
```

#### 场景 2：聚合查询超时

```python
@app.get("/api/v1/semantic-context")
def get_semantic_context(question: str, timeout: int = 5):
    """聚合查询接口，带超时控制"""
    try:
        result = _build_semantic_context(question, timeout=timeout)
        return result
    except TimeoutError:
        return {
            "question": question,
            "ontology": None,
            "tables": [],
            "rules": [],
            "warning": "查询超时，返回部分结果",
            "source": "partial"
        }
```

#### 场景 3：数据不一致

```python
def validate_data_consistency():
    """校验数据一致性"""
    issues = []

    # 1. 校验 Ontology 引用
    for ontology in ontologies:
        for table_name in ontology.tables:
            if table_name not in tables:
                issues.append(f"Ontology {ontology.id} 引用了不存在的表 {table_name}")

    # 2. 校验规则引用
    for rule in rules:
        for table_name in rule.tables:
            if table_name not in tables:
                issues.append(f"规则 {rule.id} 引用了不存在的表 {table_name}")

    # 3. 校验表字段
    for table in tables:
        for field in table.fields:
            if not _field_exists_in_db(table.name, field):
                issues.append(f"表 {table.name} 的字段 {field} 在数据库中不存在")

    if issues:
        raise DataConsistencyError(issues)
```

### 4.2 配置版本冲突

```python
class ConfigVersionManager:
    """配置版本管理器"""

    def __init__(self, storage: Storage):
        self.storage = storage
        self.versions = {}

    def update_config(self, config_id: str, new_config: dict, expected_version: int) -> dict:
        """更新配置，带乐观锁"""
        # 1. 读取当前版本
        current = self.storage.get(config_id)

        # 2. 版本校验
        if current["version"] != expected_version:
            raise VersionConflictError(
                f"版本冲突：期望版本 {expected_version}，实际版本 {current['version']}"
            )

        # 3. 更新配置
        new_config["version"] = current["version"] + 1
        new_config["updated_at"] = datetime.now().isoformat()

        # 4. 保存
        self.storage.save(config_id, new_config)

        return new_config
```

### 4.3 本地缓存策略

```python
class LocalCache:
    """本地缓存，带过期时间"""

    def __init__(self, ttl: int = 3600):
        self.ttl = ttl
        self.cache = {}

    def get(self, key: str) -> dict:
        """获取缓存"""
        if key in self.cache:
            value, timestamp = self.cache[key]
            if datetime.now().timestamp() - timestamp < self.ttl:
                return value
            else:
                del self.cache[key]
        return None

    def set(self, key: str, value: dict):
        """设置缓存"""
        self.cache[key] = (value, datetime.now().timestamp())

    def invalidate(self, key: str = None):
        """使缓存失效"""
        if key:
            self.cache.pop(key, None)
        else:
            self.cache.clear()
```

---

## 五、AI 安全设计

> 本节定义 AI 调用 API 时的安全约束，作为后续 Skill 实现审批机制的配套安全层。

### 5.1 审计日志

所有 AI 操作（含 preview/dry-run）必须记录审计日志：

```python
class AIAuditLog:
    """AI 操作审计日志"""
    
    def log(self, record: dict):
        """
        记录 AI 操作
        
        Args:
            record: {
                "timestamp": "2024-07-03T14:23:01Z",
                "ai_identity": "claude-api-xxx",  # AI 身份标识
                "action": "preview_sync",         # 操作类型
                "target_id": "rule.order_trade_success",
                "input_hash": "sha256:abc123...",  # 输入内容哈希
                "output_hash": "sha256:def456...", # 输出内容哈希
                "approval_status": "pending",     # 审批状态
                "ip_address": "192.168.1.100",
                "user_agent": "Claude-API/1.0"
            }
        """
        pass
```

**审计日志保留策略**：
- 保留周期：90 天
- 存储位置：`{DATA_ROOT}/logs/ai-audit.log`
- 防篡改：写入后只读，定期归档到 Git

### 5.2 操作限速

AI 账户限制操作频率，防止资源耗尽：

| 操作类型 | 限速（每分钟） | 说明 |
|----------|---------------|------|
| `preview_sync` | 30 次 | 预览同步 |
| `dry_run` | 10 次 | 预演执行 |
| `query` | 60 次 | 聚合查询 |
| `validate` | 20 次 | 规则验证 |

**超出限速的响应**：
```json
{
  "code": "RATE_LIMITED",
  "message": "AI 操作频率超限，请稍后重试",
  "details": {
    "limit": 30,
    "window": "1 minute",
    "retry_after": 45
  }
}
```

### 5.3 SQL 沙箱

`POST /api/v1/query/execute` 接口必须限制为只读操作：

| 允许 | 禁止 |
|------|------|
| `SELECT` | `INSERT`, `UPDATE`, `DELETE` |
| `WITH` CTE | `DROP`, `CREATE`, `ALTER` |
| 聚合函数 | `GRANT`, `REVOKE` |

**实现方式**：
```python
import re

def validate_sql_sandbox(sql: str) -> bool:
    """
    验证 SQL 是否在沙箱允许范围内
    禁止任何数据修改语句
    """
    forbidden_patterns = [
        r'(?i)\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|GRANT|REVOKE)\b',
        r'(?i);\s*(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER)',
    ]
    
    for pattern in forbidden_patterns:
        if re.search(pattern, sql):
            raise SQLSandboxError(f"SQL 包含禁止的操作: {sql}")
    
    return True
```

### 5.4 异常检测

当 AI 操作触发以下模式时，自动触发告警：

| 异常模式 | 阈值 | 告警级别 |
|----------|------|---------|
| 短时间内大量失败 | 失败率 > 30% / 5分钟 | 警告 |
| 高频操作 | 超过限速阈值的 80% | 提示 |
| 敏感操作尝试 | 尝试执行 `DELETE`/`DROP` | 严重 |
| 非常规时间访问 | 非工作时间的批量操作 | 提示 |

**告警通道**：
- 日志：`{DATA_ROOT}/logs/alert.log`
- 后续 Skill 可接入邮件/企业微信/钉钉等通知渠道

---

## 六、完整 API 规范

### 5.1 错误码规范（统一版）

| HTTP 状态码 | 业务码 | 说明 |
|-------------|--------|------|
| 200 | OK | 成功 |
| 200 | DEGRADED | 服务降级，返回部分数据 |
| 400 | BAD_REQUEST | 参数格式错误、缺少必填字段 |
| 401 | UNAUTHORIZED | 未认证 |
| 403 | FORBIDDEN | 无权限 |
| 404 | NOT_FOUND | 资源不存在 |
| 408 | TIMEOUT | 请求超时 |
| 409 | CONFLICT | Git 冲突 / 版本冲突 |
| 422 | VALIDATION_ERROR | 校验失败（SQL 语法、映射、依赖等语义校验） |
| 500 | INTERNAL_ERROR | 内部错误 |
| 503 | SERVICE_UNAVAILABLE | 服务不可用（已降级） |

统一错误响应：
```json
{
  "code": "VALIDATION_ERROR",
  "message": "规则 SQL 语法校验失败",
  "details": { "sql": "...", "error": "..." },
  "request_id": "req_xxx"
}
```

### 5.2 接口列表

| 方法 | 路径 | 描述 | 调用方 |
|------|------|------|--------|
| **GET** | `/api/v1/semantic-context` | 聚合查询接口 | Gateway, SQLGenerator |
| **GET** | `/api/v1/config/ontologies` | 查询所有 Ontology | Report |
| **GET** | `/api/v1/config/ontologies/{id}` | 查询单个 Ontology | Report |
| **GET** | `/api/v1/config/tables` | 查询所有表 | - |
| **GET** | `/api/v1/config/tables/{name}` | 查询单个表 | - |
| **GET** | `/api/v1/config/rules` | 查询所有规则 | - |
| **GET** | `/api/v1/config/rules/{id}` | 查询单个规则 | Report |
| **POST** | `/api/v1/config/rules` | 创建规则 | AI / Admin |
| **PUT** | `/api/v1/config/rules/{id}` | 更新规则 | AI / Admin |
| **POST** | `/api/v1/config/rules/{id}/revise` | 基于 approved 规则创建修订版 | AI / Admin |
| **DELETE** | `/api/v1/config/rules/{id}` | 删除规则 | Admin |
| **POST** | `/api/v1/config/rules/batch` | 批量创建/更新规则 | Admin |
| **POST** | `/api/v1/config/rules/{id}/submit` | 提交审批 | AI |
| **POST** | `/api/v1/config/rules/{id}/approve` | 审批通过 | Admin |
| **POST** | `/api/v1/config/rules/{id}/reject` | 审批拒绝 | Admin |
| **POST** | `/api/v1/config/sync/preview` | 预览同步（AI 可调用） | AI |
| **POST** | `/api/v1/config/sync/dry-run` | 预演执行（AI 可调用） | AI |
| **POST** | `/api/v1/config/sync` | 全量同步（仅 admin） | Admin |
| **POST** | `/api/v1/config/rollback` | 基于版本号回滚 | Admin |
| **POST** | `/api/v1/query/execute` | 执行 SQL | ExecutionSandbox |
| **GET** | `/api/v1/query/{run_id}` | 查询执行结果 | - |
| **POST** | `/api/v1/validate/rules` | 预验证临时规则（干跑） | AI / Admin |
| **POST** | `/api/v1/validate/rules/{id}` | 验证已存储的规则 | AI / Admin |
| **POST** | `/api/v1/validate/intent` | 验证意图准确性 | AI |
| **GET** | `/api/v1/config/health` | 系统健康状态 | 监控 |

### 5.3 聚合查询接口

**请求**：
```http
GET /api/v1/semantic-context?question=昨天订单成交金额&timeout=5
```

**参数**：
| 参数 | 类型 | 必填 | 默认值 | 描述 | 约束 |
|------|------|------|--------|------|------|
| question | string | 是 | - | 用户问题 | 长度 ≤ 1024 字符 |
| timeout | int | 否 | 5 | 超时时间（秒） | 取值范围 1-30 |

> **参数校验说明**：
> - `question` 超过 1024 字符时返回 400 `BAD_REQUEST`
> - `timeout` 超过 30 秒时返回 400 `BAD_REQUEST`

**成功响应（200）**：
```json
{
  "code": "OK",
  "data": {
    "question": "昨天订单成交金额",
    "ontology": {
      "id": "ont.entity.order",
      "name": "订单",
      "confidence": 0.95
    },
    "tables": [
      {
        "name": "dp_fk_mart.fkfx_order_detail",
        "fields": [...],
        "metrics": [...]
      }
    ],
    "rules": [...]
  }
}
```

**超时响应（207，PARTIAL）**：
> 定义：至少一个关键字段（ontology / tables / rules）非空，但部分数据因超时而缺失。

```json
{
  "code": "PARTIAL",
  "data": {
    "question": "昨天订单成交金额",
    "ontology": {
      "id": "ont.entity.order",
      "name": "订单",
      "confidence": 0.95
    },
    "tables": [],
    "rules": [],
    "warning": "tables 和 rules 查询超时，仅返回 ontology"
  }
}
```

**降级响应（200，DEGRADED）**：
> 定义：所有核心数据（ontology、tables、rules）均缺失，本次查询不可用。下游应视为失败，触发本地缓存兜底或告警。

```json
{
  "code": "DEGRADED",
  "message": "聚合查询超时，核心数据全部缺失",
  "details": {
    "question": "昨天订单成交金额",
    "ontology": null,
    "tables": [],
    "rules": [],
    "fallback": "已回退到本地缓存"
  }
}
```

**错误响应（500）**：
```json
{
  "code": "INTERNAL_ERROR",
  "message": "构建语义上下文失败",
  "details": {
    "error": "Ontology 匹配超时",
    "fallback": "已回退到本地缓存"
  }
}
```

### 5.4 配置管理 API

#### 5.4.1 规则管理

**POST /api/v1/config/rules**
> 创建规则

**Request (Body)**:
```json
{
  "id": "rule.order_trade_success",
  "sql": "SELECT * FROM orders WHERE status = 'success'",
  "description": "订单成功规则",
  "metric_id": "metric.order_success_rate",
  "tables": ["dp_fk_mart.fkfx_order_detail"],
  "fields": ["forder_state", "fcreate_time"],
  "dimensions": ["time", "user"],
  "status": "draft"
}
```

> **字段说明**：`dimensions` 为可选字段，用于 grain 联动范围判定。若不提供，系统默认从 SQL 中自动解析。

**Response (200)**:
```json
{
  "id": "rule.order_trade_success",
  "sql": "SELECT * FROM orders WHERE status = 'success'",
  "description": "订单成功规则",
  "metric_id": "metric.order_success_rate",
  "tables": ["dp_fk_mart.fkfx_order_detail"],
  "fields": ["forder_state", "fcreate_time"],
  "status": "draft",
  "version": "1.0.0",
  "created_at": "2024-07-03T14:23:01Z",
  "updated_at": "2024-07-03T14:23:01Z",
  "updated_by": "zhangsan"
}
```

**Response (422)**:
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

**Request (Query)**:
```
GET /api/v1/config/rules?status=approved&page=1&page_size=20
```

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| status | string | 否 | 过滤状态（draft/pending_review/approved/rejected/deprecated） |
| page | int | 否 | 页码，默认 1 |
| page_size | int | 否 | 每页数量，默认 20，最大 100 |

**分页限制说明**：

| 限制项 | 值 | 说明 |
|--------|-----|------|
| **最大 page_size** | 100 | 超过 100 时返回 400 BAD_REQUEST |
| **最大返回总数** | 10,000 | 数据量 > 10,000 时建议改用游标分页（cursor） |
| **游标分页** | 可选 | 后续版本支持 `?cursor={token}` 实现深度翻页 |

> **AI 批量扫描建议**：AI 批量扫描配置时，若数据量 > 10,000，应使用过滤器（如按状态、时间范围）缩小范围，而非深度翻页。

**Response (200)**:
```json
{
  "items": [
    {
      "id": "rule.order_trade_success",
      "sql": "SELECT * FROM orders WHERE status = 'success'",
      "description": "订单成功规则",
      "status": "approved",
      "version": "1.0.0",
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

**Request (Path)**:
```
GET /api/v1/config/rules/rule.order_trade_success
```

**Response (200)**:
```json
{
  "id": "rule.order_trade_success",
  "sql": "SELECT * FROM orders WHERE status = 'success'",
  "description": "订单成功规则",
  "metric_id": "metric.order_success_rate",
  "tables": ["dp_fk_mart.fkfx_order_detail"],
  "fields": ["forder_state", "fcreate_time"],
  "status": "approved",
  "version": "1.0.0",
  "created_at": "2024-07-03T14:23:01Z",
  "updated_at": "2024-07-03T14:23:01Z",
  "updated_by": "zhangsan",
  "approved_by": "lisi"
}
```

---

**PUT /api/v1/config/rules/{id}**
> 更新规则（仅 draft 状态可编辑）

**Request (Body)**:
```json
{
  "sql": "SELECT * FROM orders WHERE status = 'success' AND amount > 0",
  "description": "更新：增加金额校验",
  "tables": ["dp_fk_mart.fkfx_order_detail"],
  "fields": ["forder_state", "fcreate_time", "famount"]
}
```

**Response (200)**:
```json
{
  "id": "rule.order_trade_success",
  "sql": "SELECT * FROM orders WHERE status = 'success' AND amount > 0",
  "description": "更新：增加金额校验",
  "status": "draft",
  "version": "1.1.0",
  "updated_at": "2024-07-03T15:00:00Z",
  "updated_by": "zhangsan"
}
```

**Response (409)**:
```json
{
  "code": "CONFLICT",
  "message": "规则状态为 approved，不可直接编辑。请先创建新版本。",
  "request_id": "req_ghi789"
}
```

---

**POST /api/v1/config/rules/{id}/revise**
> 基于 approved 规则创建修订版（approved → 生成新 draft）

**设计理由**：实际运营中，经常需要修正一个已 approved 规则的小错误（如字段名拼写）。如果必须先下线再新建，流程太重。`/revise` 端点允许在 approved 规则上发起修订，自动生成一个新 draft 版本（原版本保持 approved），新版本走审批流。

**Request (Body)**:
```json
{
  "sql": "SELECT * FROM orders WHERE status = 'success' AND amount > 0",
  "description": "修订：修正金额校验逻辑",
  "updated_by": "zhangsan"
}
```

**Response (200)**:
```json
{
  "id": "rule.order_trade_success",
  "parent_version": "v1.0",
  "new_version": "1.1.0-draft",
  "status": "draft",
  "sql": "SELECT * FROM orders WHERE status = 'success' AND amount > 0",
  "description": "修订：修正金额校验逻辑",
  "updated_at": "2024-07-03T15:00:00Z",
  "updated_by": "zhangsan",
  "note": "基于 approved 版本 v1.0 创建修订 draft，审批通过后 v1.1 将替换 v1.0"
}
```

**约束**：
- 仅 `approved` 状态的规则可调用 `/revise`
- 已存在 draft 修订版时，返回 409 CONFLICT，提示先提交或删除现有 draft
- 修订版审批通过后，原 approved 版本自动标记为 `deprecated`

---

**DELETE /api/v1/config/rules/{id}**
> 删除规则

**Response (200)**:
```json
{
  "message": "规则已删除",
  "id": "rule.order_trade_success"
}
```

---

**POST /api/v1/config/rules/batch**
> 批量创建/更新规则

**Request (Body)**:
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

**Response (200)**:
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

**atomic 参数说明**：

| 参数值 | 语义 | 失败时行为 | 联动触发 |
|--------|------|-----------|----------|
| `atomic=true` | 全部成功或全部失败 | 任意一项失败，全部回滚，无项生效 | 全部成功时触发一次联动 |
| `atomic=false` | 每项独立处理 | 成功项立即生效，失败项返回错误 | 成功项合并为一次联动事务 |

**Response (200, atomic=false 且部分失败)**:
```json
{
  "success": [
    { "id": "rule.a", "action": "create", "status": "success" }
  ],
  "failed": [
    { "id": "rule.b", "action": "update", "status": "failed", "error": "RULE_NOT_FOUND", "reason": "规则不存在" }
  ],
  "total": 2,
  "success_count": 1,
  "failed_count": 1
}
```

**关键说明**：
- `atomic=false` 时，成功的项会立即写入 YAML 并触发联动（合并为单次联动事务）
- 失败项不会触发联动，也不会影响已成功项的状态
- 批量操作的总联动次数最多为 1 次（无论 atomic=true/false）

---

#### 5.4.2 审批流程

**POST /api/v1/config/rules/{id}/submit**
> 提交审批（draft → pending_review）

**Response (200)**:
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

**Response (200)**:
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

**Response (200)**:
```json
{
  "id": "rule.order_trade_success",
  "status": "rejected",
  "rejected_at": "2024-07-03T14:40:00Z",
  "rejected_by": "lisi",
  "reason": "SQL 逻辑有误，请修正"
}
```

#### 5.4.3 Ontology 管理

**POST /api/v1/config/ontologies**
> 创建 Ontology

**Request (Body)**:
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

**Response (200)**:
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

#### 5.4.4 表管理

**POST /api/v1/config/tables**
> 创建表配置

**Request (Body)**:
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

**Response (200)**:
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

#### 5.4.5 版本回滚

**POST /api/v1/config/rollback**
> 基于版本号回滚

**Request (Body)**:
```json
{
  "target_version": "v3.2.1",
  "entity_ids": ["rule.order_trade_success"],
  "reason": "规则逻辑错误，回滚修复"
}
```

**Response (200)**:
```json
{
  "message": "回滚成功",
  "target_version": "v3.2.1",
  "entity_ids": ["rule.order_trade_success"],
  "rolled_back_at": "2024-07-03T16:00:00Z",
  "triggered_sync": true
}
```

**回滚后行为**：

| 原版本状态 | 回滚后行为 | 是否自动同步 |
|-----------|-----------|------------|
| **approved** | 恢复为 approved，自动触发全量同步 | ✅ 是 |
| **draft** | 恢复为 draft，不自动同步 | ❌ 否 |
| **rejected** | 恢复为 rejected，不自动同步 | ❌ 否 |
| **deprecated** | 恢复为 deprecated，不自动同步 | ❌ 否 |

---

**GET /api/v1/config/history/{entity_type}**
> 查询变更历史

**Request (Path + Query)**:
```
GET /api/v1/config/history/rule?entity_id=rule.order_trade_success&limit=10
```

**Response (200)**:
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

### 5.5 联动同步 API

**POST /api/v1/config/sync/preview**
> 预览同步（AI 可调用，仅输出差异，不生效）

**Request (Body)**:
```json
{
  "entity_ids": ["rule.order_trade_success"],
  "include_draft": true
}
```

**Response (200)**:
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

**Request (Body)**:
```json
{
  "include_draft": true
}
```

**Response (200)**:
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

**Request (Body)**:
```json
{
  "entity_ids": ["rule.order_trade_success"],
  "sync_type": "incremental"
}
```

**Response (200)**:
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

**GET /api/v1/config/dependencies/{id}**
> 查询依赖关系

**Request (Path)**:
```
GET /api/v1/config/dependencies/rule.order_trade_success
```

**Response (200)**:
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

### 5.6 查询执行 API

**POST /api/v1/query/execute**
> 执行 SQL

**Request (Body)**:
```json
{
  "sql": "SELECT SUM(ftotal_amount) / 100 FROM dp_fk_mart.fkfx_order_detail WHERE faccount_date = '2026-07-02'",
  "timeout": 30
}
```

**参数**：
| 参数 | 类型 | 必填 | 默认值 | 描述 |
|------|------|------|--------|------|
| sql | string | 是 | - | SQL 语句 |
| timeout | int | 否 | 30 | 超时时间（秒） |

**成功响应（200）**：
```json
{
  "code": "OK",
  "data": {
    "success": true,
    "sql": "SELECT SUM(ftotal_amount) / 100...",
    "result": [{"total_trade_amount": 12345678.90}],
    "columns": ["total_trade_amount"],
    "execution_time_ms": 500,
    "affected_rows": 1
  }
}
```

**错误响应（400）**：
```json
{
  "code": "VALIDATION_ERROR",
  "message": "SQL 语法错误",
  "details": {
    "error": "Syntax error at position 15",
    "sql": "SELECT SUM..."
  }
}
```

### 5.7 验证审查 API

**POST /api/v1/validate/rules/{id}**
> 验证已存储的规则（语法、映射、依赖）

**Response (200)**:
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

**POST /api/v1/validate/rules**
> 预验证临时规则内容（干跑验证，不保存）

**设计理由**：AI 或前端在创建/修改规则前，需要验证一个尚未保存的临时规则是否符合规范。`/{id}` 端点只能验证已持久化的规则，无法满足此需求。

**Request (Body)**:
```json
{
  "id": "rule.new_test_rule",
  "sql": "SELECT * FROM orders WHERE status = 'success'",
  "description": "测试规则",
  "metric_id": "metric.order_success_rate",
  "tables": ["dp_fk_mart.fkfx_order_detail"],
  "fields": ["forder_state", "fcreate_time"],
  "dimensions": ["time"]
}
```

**Response (200, 验证通过)**:
```json
{
  "validation_results": {
    "syntax": { "status": "pass", "message": "SQL 语法正确" },
    "mapping": { "status": "pass", "message": "所有字段映射正确" },
    "dependency": { "status": "pass", "message": "所有依赖存在" }
  },
  "overall_status": "pass",
  "suggestions": []
}
```

**Response (200, 验证失败)**:
```json
{
  "validation_results": {
    "syntax": { "status": "fail", "message": "SQL 语法错误" },
    "mapping": { "status": "fail", "message": "表 dp_fk_mart.fkfx_order_detail 不存在" },
    "dependency": { "status": "pass", "message": "所有依赖存在" }
  },
  "overall_status": "fail",
  "suggestions": [
    "检查表名拼写",
    "确认表是否已注册到 table_index"
  ]
}
```

**约束**：
- 仅验证规则内容的合法性，不会写入 YAML 或触发联动
- 可用于 AI 在正式提交前先验证规则，减少审批失败率

### 5.8 健康检查 API

**GET /api/v1/config/health**
> 查询系统健康状态

**Response (200)**:
```json
{
  "status": "healthy",
  "git_commit": "abc123def456",
  "git_last_commit_time": "2024-07-03T16:00:00Z",
  "sqlite_last_update_time": "2024-07-03T16:00:01Z",
  "sync_status": "synced",
  "pending_sync_count": 0,
  "version": "v4.0"
}
```

---

## 六、YAML 文件规范

### 6.1 文件结构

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

### 6.2 Rule YAML 规范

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

**字段约束**：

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

### 6.3 Ontology YAML 规范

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

**字段约束**：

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

### 6.4 TableConfig YAML 规范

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

**字段约束**：

| 字段 | 类型 | 必填 | 约束 |
|------|------|------|------|
| `name` | string | ✅ | 唯一，格式 `db.table` |
| `ontology` | string | ✅ | 关联的 Ontology ID |
| `fields` | List[Object] | ✅ | 至少一个 |
| `rules` | List[string] | ✅ | 规则 ID 列表 |
| `grain` | string | ✅ | 枚举：transaction/daily/user |
| `grain_description` | string | ❌ | 粒度说明 |
| `created_at` | datetime | ✅ | ISO 8601 格式 |
| `updated_at` | datetime | ✅ | ISO 8601 格式 |

### 6.5 Metric YAML 规范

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

**字段约束**：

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

## 七、数据模型

### 7.1 核心实体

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
├── status: string          # 状态（见下方状态机）
├── version: string         # 版本号
├── created_at: datetime    # 创建时间
├── updated_at: datetime    # 更新时间
├── updated_by: string      # 更新者
└── approved_by: string     # 审批者（新增）
```

**Rule 状态机**：

```
         ┌─────────────────────────────────────┐
         │                                     │
         ▼                                     │
       draft ──→ pending_review ──→ approved ──┘
         │            │                    │
         │            ▼                    ▼
         │        rejected ────────────────┘
         │            │
         │            ▼
         │        [修改后重新提交]
         │            │
         └────────────┘
```

| 状态 | 说明 | 允许的操作 |
|------|------|----------|
| `draft` | 草稿，可编辑 | 编辑、删除、提交审批 |
| `pending_review` | 待审批 | 审批通过、审批拒绝 |
| `approved` | 已审批，生效中 | 创建修订版（revise） |
| `rejected` | 已拒绝 | **修改后重新提交为 draft**、删除 |
| `deprecated` | 已废弃 | 查询（只读） |

#### 指标（Metric）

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

**grain 与联动范围的关系**：

| grain 类型 | 示例 | 联动影响 |
|-----------|------|----------|
| `transaction` | order_id | 更新表字段会影响所有关联该表的 Rule |
| `daily` | day | 更新表配置仅影响时间维度相关的 Rule |
| `user` | user_id | 更新表配置影响用户维度相关的 Rule |

**grain 与 dimensions 的映射规则**：

| grain 类型 | 对应的 dimensions 值 | 说明 |
|-----------|---------------------|------|
| `transaction` | `[]`（空，表示无条件） | 粒度为事务级，任何 Rule 变更都触发联动 |
| `daily` | `["time"]` | 粒度为日级，仅触发包含 time 维度的 Rule |
| `user` | `["user"]` | 粒度为用户级，仅触发包含 user 维度的 Rule |

**联动判定逻辑**：
```python
def should_trigger_rule(table_grain: str, rule_dimensions: List[str]) -> bool:
    """
    判定表变更时是否触发某 Rule 的联动
    """
    grain_to_dimensions = {
        "transaction": [],  # 无条件触发
        "daily": ["time"],
        "user": ["user"]
    }
    
    table_dims = set(grain_to_dimensions.get(table_grain, []))
    rule_dims = set(rule_dimensions)
    
    # transaction 粒度无条件触发
    if table_grain == "transaction":
        return True
    
    # 其他粒度：取交集，交集非空则触发
    return len(table_dims & rule_dims) > 0
```

### 7.2 依赖关系图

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

### 7.3 配置模型设计（继承+覆盖）

采用"继承+覆盖"模式：

1. **Ontology 定义默认规则**：一次定义，多处复用
2. **表只覆盖特殊规则**：大部分表为空
3. **规则独立管理**：不嵌套在表中

**配置示例**：
```yaml
# Ontology（定义默认规则）
ontologies:
  - id: "ont.entity.order"
    name: "订单"
    default_rules:
      - "rule.order_success"
      - "rule.exclude_test"

# 表（只覆盖特殊规则）
tables:
  - name: "dp_fk_mart.fkfx_order_detail"
    ontology: "ont.entity.order"
    fields: [...]
    rule_overrides:
      - rule: "rule.order_success"
        params:
          threshold: 360  # 覆盖默认阈值

# 规则（独立管理）
rules:
  - id: "rule.order_success"
    name: "成功订单"
    sql_template: "forder_state >= {threshold}"
    default_parameters:
      threshold: 350
```

**查询时自动合并**：
```python
class RuleResolver:
    def resolve(self, table_name: str) -> dict[str, Rule]:
        table = self.table_repo.get(table_name)
        ontology = self.ontology_repo.get(table.ontology)
        
        # 1. 获取默认规则
        defaults = {r.id: self.rule_repo.get(r) 
                   for r in ontology.default_rules}
        
        # 2. 获取覆盖规则
        overrides = {ov.rule: self.rule_repo.get(ov.rule).override(params=ov.params) 
                    for ov in table.rule_overrides}
        
        # 3. 合并（覆盖优先级高于默认）
        return {**defaults, **overrides}
```

---

## 八、联动机制

### 8.1 联动触发条件

当以下配置发生变更时，触发级联更新：

1. **规则变更**：更新 `rule-to-sql.yml` → 同步到关联的 `table-cards/*.md`
2. **Ontology 变更**：更新 `ontology/*.md` → 同步到关联的 `table-cards/*.md`
3. **表配置变更**：更新 `table-cards/*.md` → 同步到关联的 `ontology/*.md`

### 8.2 联动流程（两阶段提交）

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

### 8.3 事务与回滚

| 场景 | 处理方式 |
|------|----------|
| **暂存区校验失败** | 直接丢弃 `.staging/` 目录，不触碰目标文件 |
| **Git commit 失败** | 回滚暂存区，返回 409 CONFLICT |
| **热加载失败** | 标记同步状态为 `FAILED`，支持手动重试或回滚 |
| **联动中间步骤失败** | 整个事务回滚，确保不会出现半生效状态 |

### 8.3.1 暂存区并发控制

**风险**：多实例部署时，两个 API 请求同时触发联动，可能互相覆盖 `.staging/` 目录。

**解决方案**：暂存目录与操作 ID 绑定

```
.staging/
├── {operation_id_1}/          # 单次联动操作的独立暂存区
│   ├── rules/
│   ├── ontologies/
│   └── tables/
├── {operation_id_2}/
│   └── ...
└── .lock                       # 文件锁（跨平台，见下方实现）
```

**并发控制策略**：

| 部署模式 | 控制方式 | 说明 |
|----------|----------|------|
| **单实例（当前）** | 文件锁（`filelock`） | 进程级互斥，跨平台兼容（Windows/Linux/macOS） |
| **多实例（未来）** | 分布式锁（Redis） | 跨进程互斥，生产环境推荐（见下方参考实现） |

**当前实现（单实例，跨平台文件锁）**：

```python
from filelock import FileLock

def acquire_staging_lock(staging_path: str = ".staging/.lock"):
    """获取暂存区锁（跨平台兼容）"""
    lock = FileLock(staging_path)
    lock.acquire()
    return lock

def release_staging_lock(lock: FileLock):
    """释放暂存区锁"""
    lock.release()
```

> **为什么不用 `fcntl.flock`**：`fcntl` 模块在 Windows 上不存在。`filelock` 库在 Windows 上使用原生文件锁机制（`LockFileEx`），在 Linux/macOS 上使用 `fcntl.flock`，一套代码跨平台通用。
>
> **依赖**：`pip install filelock`

---

**多实例参考实现（Redis 分布式锁）**：

> ⚠️ **当前方案不使用 Redis**，以下为多实例部署时的参考实现。

```python
import redis

def acquire_staging_lock_redis(operation_id: str, timeout: int = 30) -> bool:
    """基于 Redis 的分布式锁（多实例场景参考）"""
    r = redis.Redis()
    lock_key = f"staging_lock:{operation_id}"
    return r.set(lock_key, operation_id, nx=True, ex=timeout)
```

**清理策略**：
- 成功提交后：自动删除 `{operation_id}` 目录
- 失败回滚后：保留 24 小时供排查，随后由定时任务清理
- 服务启动时：扫描并删除超过 1 小时的遗留暂存区

### 8.4 批量操作的联动合并策略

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

### 8.5 依赖图构建方式

- **自动解析**：系统启动时自动从 YAML 文件中解析 `tables`、`fields`、`metric_id`、`dimensions` 等字段构建依赖图
- **显式声明**：用户可在配置中显式声明 `depends_on` 字段，覆盖自动解析结果
- **缓存更新**：每次配置变更后增量更新依赖图，无需全量重建
- **dimensions 联动过滤**：联动时比较 TableConfig.grain 与 Rule.dimensions 的交集，交集为空则不触发该 Rule 的联动

---

## 九、运行环境与依赖组件

### 9.1 运行时依赖

| 组件 | 版本要求 | 用途 | 是否必须 | 本地安装难度 | 配置方式 |
|------|---------|------|----------|-------------|----------|
| Python | ≥3.10 | 运行时 | ✅ 必须 | 低（官网下载） | 系统依赖 |
| FastAPI | 0.100+ | API 框架 | ✅ 必须 | 低（pip 安装） | `requirements.txt` |
| SQLite | 3.35+ | 运行时缓存 | ✅ 必须 | 零（Python 内置） | `SQLITE_PATH` 环境变量 |
| Git | 2.30+ | 版本控制 | ✅ 必须 | 低（官网下载） | `GIT_REPO_PATH` 环境变量 |
| filelock | 3.0+ | 并发控制 | ✅ 必须 | 低（pip 安装） | `requirements.txt` |
| LLM 服务 | OpenAI 兼容接口 | 意图验证、语义解析 | ❌ 可选 | 低（OpenAI/Azure 云） | `LLM_API_BASE`, `LLM_API_KEY` |
| 物理数据库（查询目标） | MySQL 5.7+ / StarRocks | 查询执行 | ❌ 可选 | 中（Docker 一键启动） | `DB_CONNECTION_STRING` 环境变量 |

### 9.2 本地开发环境搭建指南

**最小化安装（单实例，无 Redis）**：

```bash
# 1. 安装 Python ≥3.10
# Windows: https://www.python.org/downloads/
# macOS: brew install python@3.10

# 2. 克隆仓库
git clone <repo-url>
cd semantic-layer-config-api

# 3. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 4. 安装依赖（核心依赖约 10 个包）
pip install -r requirements.txt
# 核心依赖：fastapi, uvicorn, pydantic, pyyaml, gitpython, aiosqlite, filelock

# 5. 启动服务（无 Redis）
uvicorn main:app --reload
```

**完整安装（多实例，含 Redis）**：

```bash
# 1. 启动 Redis（Docker）
docker run -d -p 6379:6379 --name redis redis:6-alpine

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 填入实际值

# 3. 启动服务
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 9.3 环境变量配置说明

系统通过环境变量进行配置管理，所有路径均可通过环境变量覆盖。

```bash
# === 核心路径配置 ===
# 数据根目录，所有 YAML 文件、SQLite 缓存、暂存区均基于此目录
DATA_ROOT=data/

# === 数据库配置 ===
# SQLite 运行时缓存（默认基于 DATA_ROOT）
SQLITE_PATH=data/cache/config_cache.db

# 物理数据库（查询目标，可选）
DB_CONNECTION_STRING=mysql+pymysql://user:pass@host:3306/dbname

# === Git 配置 ===
GIT_REPO_PATH=data/config-repo
GIT_AUTO_PUSH=true
GIT_USER_NAME=ConfigBot
GIT_USER_EMAIL=bot@example.com

# === LLM 配置（可选）===
LLM_API_BASE=https://api.openai.com/v1
LLM_API_KEY=sk-xxx
LLM_MODEL=gpt-4

# === Redis 配置（可选，多实例部署时参考）===
# REDIS_URL=redis://localhost:6379/0
```
```

### 9.4 文件路径与存储管理

系统所有文件路径基于 `DATA_ROOT`（默认 `data/`），支持通过环境变量覆盖。

| 路径 | 用途 | 默认位置 | 配置项 |
|------|------|----------|--------|
| `rules/` | 规则 YAML 权威源 | `{DATA_ROOT}/rules/` | `RULES_DIR` |
| `ontologies/` | Ontology YAML 权威源 | `{DATA_ROOT}/ontologies/` | `ONTOLOGIES_DIR` |
| `tables/` | 表配置 YAML 权威源 | `{DATA_ROOT}/tables/` | `TABLES_DIR` |
| `metrics/` | 指标配置 YAML 权威源 | `{DATA_ROOT}/metrics/` | `METRICS_DIR` |
| `cache/config_cache.db` | SQLite 运行时缓存 | `{DATA_ROOT}/cache/config_cache.db` | `SQLITE_PATH` |
| `staging/` | 联动暂存区 | `{DATA_ROOT}/staging/` | `STAGING_DIR` |
| `logs/access.log` | 接口访问日志 | `{DATA_ROOT}/logs/access.log` | `ACCESS_LOG_PATH` |
| `logs/app.log` | 应用运行日志 | `{DATA_ROOT}/logs/app.log` | `APP_LOG_PATH` |
| `logs/audit.log` | AI 审计日志 | `{DATA_ROOT}/logs/audit.log` | `AUDIT_LOG_PATH` |
| `logs/error.log` | 错误日志 | `{DATA_ROOT}/logs/error.log` | `ERROR_LOG_PATH` |
| `logs/alert.log` | 告警日志 | `{DATA_ROOT}/logs/alert.log` | `ALERT_LOG_PATH` |
| `embeddings/` | 向量索引文件 | `{DATA_ROOT}/embeddings/` | `EMBEDDINGS_DIR` |

**路径管理原则**：
1. **所有路径可配置**：通过环境变量覆盖，支持容器化部署
2. **相对路径优先**：默认使用相对路径，便于本地开发和迁移
3. **自动创建目录**：服务启动时自动检查并创建缺失目录

### 9.4 日志系统设计

> **设计目标**：每个接口调用均可追溯，日志存储独立清晰，不与其他数据冲突，方便快速定位问题。

#### 9.4.1 日志分类与存储位置

所有日志统一存储在 `{DATA_ROOT}/logs/` 目录下，按类型分文件存储：

```
{DATA_ROOT}/logs/
├── access/                          # 接口访问日志
│   ├── access-2026-07-03.log       # 按天轮转
│   └── access-2026-07-04.log
├── app/                             # 应用运行日志
│   ├── app-2026-07-03.log
│   └── app-2026-07-04.log
├── audit/                           # AI 审计日志
│   ├── audit-2026-07-03.log
│   └── audit-2026-07-04.log
├── error/                           # 错误日志
│   ├── error-2026-07-03.log
│   └── error-2026-07-04.log
└── alert/                           # 告警日志
    ├── alert-2026-07-03.log
    └── alert-2026-07-04.log
```

| 日志类型 | 文件名 | 说明 | 配置项 |
|----------|--------|------|--------|
| **access** | `access/access-YYYY-MM-DD.log` | 每个 HTTP 请求的调用记录 | `ACCESS_LOG_DIR` |
| **app** | `app/app-YYYY-MM-DD.log` | 应用运行日志（INFO 级别） | `APP_LOG_DIR` |
| **audit** | `audit/audit-YYYY-MM-DD.log` | AI 操作审计日志 | `AUDIT_LOG_DIR` |
| **error** | `error/error-YYYY-MM-DD.log` | 错误日志（ERROR 级别） | `ERROR_LOG_DIR` |
| **alert** | `alert/alert-YYYY-MM-DD.log` | 告警触发记录 | `ALERT_LOG_DIR` |

#### 9.4.2 日志格式（JSON）

所有日志采用 **JSON 格式**，包含 `trace_id` 便于链路追踪：

**接口访问日志（access）**：
```json
{
  "timestamp": "2026-07-03T14:23:01.123456Z",
  "trace_id": "req_abc123def456",
  "level": "INFO",
  "client_ip": "192.168.1.100",
  "method": "POST",
  "path": "/api/v1/config/rules",
  "status_code": 200,
  "duration_ms": 45.6,
  "user_agent": "Claude-API/1.0",
  "request_size": 256,
  "response_size": 512
}
```

**应用运行日志（app）**：
```json
{
  "timestamp": "2026-07-03T14:23:01.123456Z",
  "trace_id": "req_abc123def456",
  "level": "INFO",
  "logger": "config_service",
  "message": "规则 rule.order_trade_success 已保存到 YAML",
  "module": "src.services.config_service",
  "function": "save_rule",
  "line": 42
}
```

**错误日志（error）**：
```json
{
  "timestamp": "2026-07-03T14:23:01.123456Z",
  "trace_id": "req_abc123def456",
  "level": "ERROR",
  "logger": "sync_service",
  "message": "联动同步失败：表 ont.entity.order 不存在",
  "exception": "OntologyNotFoundError: ...",
  "stacktrace": "Traceback (most recent call last):...",
  "module": "src.services.sync_service",
  "function": "sync_ontology",
  "line": 88
}
```

**AI 审计日志（audit）**：
```json
{
  "timestamp": "2026-07-03T14:23:01.123456Z",
  "trace_id": "req_abc123def456",
  "ai_identity": "claude-api-xxx",
  "action": "preview_sync",
  "target_id": "rule.order_trade_success",
  "input_hash": "sha256:abc123...",
  "output_hash": "sha256:def456...",
  "approval_status": "pending",
  "ip_address": "192.168.1.100",
  "user_agent": "Claude-API/1.0"
}
```

#### 9.4.3 日志轮转策略

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| **轮转周期** | 每天 00:00 | 按天切割日志文件 |
| **保留天数** | 30 天 | 超过 30 天的日志自动删除 |
| **单文件上限** | 100 MB | 超过 100 MB 时提前轮转 |
| **压缩归档** | 是 | 轮转后的日志压缩为 `.gz` |

#### 9.4.4 trace_id 传递机制

- **生成**：每个 HTTP 请求进入时生成唯一的 `trace_id`（UUID 前 8 位 + 时间戳）
- **传递**：通过 `contextvars` 在异步上下文中传递
- **响应**：在 HTTP Response Header 中返回 `X-Trace-ID`
- **关联**：所有日志（access/app/audit/error）包含相同的 `trace_id`

```python
# 示例：trace_id 传递
import contextvars
from uuid import uuid4

trace_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("trace_id")

def get_trace_id() -> str:
    return trace_id_var.get()

def set_trace_id(trace_id: str = None):
    if trace_id is None:
        trace_id = f"req_{uuid4().hex[:8]}_{int(time.time())}"
    trace_id_var.set(trace_id)
    return trace_id
```

#### 9.4.5 日志配置示例（Python logging）

```python
import logging
import json
from datetime import datetime
from pathlib import Path
from src.config import DATA_ROOT

# 日志目录
LOG_DIR = DATA_ROOT / "logs"
ACCESS_LOG_DIR = LOG_DIR / "access"
APP_LOG_DIR = LOG_DIR / "app"
AUDIT_LOG_DIR = LOG_DIR / "audit"
ERROR_LOG_DIR = LOG_DIR / "error"
ALERT_LOG_DIR = LOG_DIR / "alert"

for d in [ACCESS_LOG_DIR, APP_LOG_DIR, AUDIT_LOG_DIR, ERROR_LOG_DIR, ALERT_LOG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

class JSONFormatter(logging.Formatter):
    """JSON 格式日志格式化器"""
    
    def format(self, record):
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        if hasattr(record, "trace_id"):
            log_data["trace_id"] = record.trace_id
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_data, ensure_ascii=False)

# 配置 logger
def setup_logging():
    """配置日志系统"""
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Access logger
    access_handler = logging.FileHandler(ACCESS_LOG_DIR / f"access-{today}.log")
    access_handler.setFormatter(JSONFormatter())
    access_logger = logging.getLogger("access")
    access_logger.addHandler(access_handler)
    access_logger.setLevel(logging.INFO)
    
    # App logger
    app_handler = logging.FileHandler(APP_LOG_DIR / f"app-{today}.log")
    app_handler.setFormatter(JSONFormatter())
    app_logger = logging.getLogger("app")
    app_logger.addHandler(app_handler)
    app_logger.setLevel(logging.INFO)
    
    # Error logger
    error_handler = logging.FileHandler(ERROR_LOG_DIR / f"error-{today}.log")
    error_handler.setFormatter(JSONFormatter())
    error_handler.setLevel(logging.ERROR)
    error_logger = logging.getLogger("error")
    error_logger.addHandler(error_handler)
    
    return access_logger, app_logger, error_logger
```

### 9.5 迁移友好性说明

| 场景 | 操作 | 难度 |
|------|------|------|
| **本地开发 → 新机器** | 复制 `DATA_ROOT` 目录 + 重新安装 Python 依赖 | 低 |
| **SQLite → MySQL/PostgreSQL** | 修改 `SQLITE_PATH` 为 `DB_CONNECTION_STRING` | 低（接口抽象层已隔离） |
| **单实例 → 多实例** | 启动 Redis，配置 `REDIS_URL` | 低 |
| **Git 本地 → Git 远程** | 修改 `GIT_REPO_PATH` 指向远程仓库，配置 SSH/Token | 中 |

**容器化部署（Docker Compose）**：

```yaml
# docker-compose.yml 示例
version: '3.8'
services:
  config-api:
    image: semantic-layer-config-api:latest
    ports:
      - "8000:8000"
    environment:
      - DATA_ROOT=/data
      - REDIS_URL=redis://redis:6379/0
    volumes:
      - ./data:/data  # 数据持久化
  redis:
    image: redis:6-alpine
    ports:
      - "6379:6379"
```

---

## 十、实施计划

### Phase 1：基础 API（Week 1）

1. 搭建 FastAPI 框架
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

## 十、监控与告警

### 10.1 监控指标

| 指标 | 类型 | 采集方式 | 说明 |
|------|------|---------|------|
| `api_requests_total` | Counter | 中间件自动采集 | API 请求总数 |
| `api_request_duration` | Histogram | 中间件自动采集 | API 请求延迟（P50/P95/P99） |
| `api_errors_total` | Counter | 中间件自动采集 | API 错误总数（按状态码分类） |
| `sync_duration` | Gauge | 联动完成后上报 | YAML → SQLite 同步耗时 |
| `sync_status` | Gauge | 定时检查 | 同步状态（0=synced, 1=syncing, 2=failed） |
| `git_commit_duration` | Histogram | Git 操作后上报 | Git commit 耗时 |
| `cache_hit_rate` | Gauge | 定时计算 | SQLite 缓存命中率 |
| `staging_files_count` | Gauge | 定时扫描 | 暂存区遗留文件数 |

### 10.2 告警规则

| 告警名称 | 触发条件 | 级别 | 通知方式 |
|----------|----------|------|---------|
| 同步延迟过高 | `sync_duration > 5s` 持续 2 分钟 | 警告 | 日志 + 后续 Skill 通知 |
| 同步失败 | `sync_status == 2` | 严重 | 日志 + 后续 Skill 通知 |
| Git commit 失败 | `git_commit_duration > 10s` 或 commit 失败 | 严重 | 日志 + 后续 Skill 通知 |
| 缓存命中率低 | `cache_hit_rate < 80%` 持续 5 分钟 | 提示 | 日志 |
| 暂存区遗留 | `staging_files_count > 0` 超过 1 小时 | 提示 | 日志 |
| AI 操作异常 | AI 失败率 > 30% / 5分钟 | 警告 | 日志 + 后续 Skill 通知 |

### 10.3 Health 接口增强

`GET /api/v1/config/health` 返回增强信息：

```json
{
  "status": "healthy",
  "git_commit": "abc123def456",
  "git_last_commit_time": "2024-07-03T16:00:00Z",
  "sqlite_last_update_time": "2024-07-03T16:00:01Z",
  "sync_status": "synced",
  "pending_sync_count": 0,
  "version": "4.0.0",
  "metrics": {
    "cache_hit_rate": 0.95,
    "sync_duration_ms": 120,
    "staging_files_count": 0
  }
}
```

---

## 十一、风险与应对

| 风险 | 影响 | 应对措施 |
|------|------|----------|
| **配置冲突** | 高 | 引入版本控制，冲突时返回 409，人工介入解决 |
| **联动错误** | 高 | 引入两阶段提交，失败时回滚暂存区，不污染目标文件 |
| **AI 误操作** | 中 | 权限控制 + 审批流程 + preview/dry-run 隔离 |
| **读到过期数据** | 中 | 读写分离 + 最终一致性策略 + /health 接口暴露同步状态 |
| **性能问题** | 中 | 引入 SQLite 缓存 + 异步处理 + 增量更新依赖图 |
| **聚合查询超时** | 中 | 超时返回 PARTIAL，本地缓存兜底 |

---

> **下一步**：确认方案后，进入详细设计阶段（接口定义 + 数据模型 + 代码框架）。

> **变更记录**：
> - v4.0: 合并 `semantic-sql-v4-api-design` 与 `dynamic-config-api-design`，统一错误码、YAML 格式、接口路径
