# Semantic SQL Generation v4 - API 驱动架构设计方案（v3 - 完整审视版）

> **版本**: v3.0
> **日期**: 2026-07-03
> **状态**: 已审视（可行性 + 异常兜底 + 完整规范）

---

## 一、可行性分析

### 1.1 技术可行性

| 组件 | 技术选型 | 可行性 | 风险 |
|------|---------|--------|------|
| **API 框架** | FastAPI | ✅ 高 | 无 |
| **数据存储** | SQLite | ✅ 高 | 规模小（< 1000 条） |
| **配置格式** | YAML | ✅ 高 | 需严格 Schema 校验 |
| **聚合查询** | 内存计算 | ⚠️ 中 | 依赖图构建复杂 |
| **本地缓存** | SQLite / JSON | ✅ 高 | 需处理过期 |

**结论**：技术可行，但聚合查询接口需要重点测试。

### 1.2 业务可行性

| 维度 | 现状 | 目标 | 可行性 |
|------|------|------|--------|
| **表数量** | 24 张 | 50-100 张 | ✅ 可扩展 |
| **规则数量** | 11 条 | 30-50 条 | ✅ 可扩展 |
| **Ontology** | 19 个 | 50+ 个 | ✅ 可扩展 |
| **团队规模** | 小 | 中 | ✅ 适合 |

**结论**：业务可行，当前规模小，API 化后可快速扩展。

### 1.3 风险评估

| 风险 | 概率 | 影响 | 应对 |
|------|------|------|------|
| **聚合查询性能** | 中 | 高 | 预构建依赖图 + 缓存 |
| **Agent 重构成本** | 高 | 中 | 分阶段实施 |
| **API 稳定性** | 低 | 高 | 本地缓存兜底 |
| **数据一致性** | 中 | 高 | 版本控制 + 校验 |

---

## 二、异常处理与兜底机制

### 2.1 API 故障兜底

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
            # 读取本地 YAML 文件
            with open("data/config/rules.yml", "r", encoding="utf-8") as f:
                rules = yaml.safe_load(f)
            return {"rules": rules, "source": "local_fallback"}
        except FileNotFoundError:
            # 返回空上下文
            return {"rules": [], "source": "empty", "warning": "API 不可用且本地文件缺失"}
```

#### 场景 2：聚合查询超时

```python
@app.get("/api/v1/semantic-context")
def get_semantic_context(question: str, timeout: int = 5):
    """聚合查询接口，带超时控制"""
    try:
        # 设置超时
        result = _build_semantic_context(question, timeout=timeout)
        return result
    except TimeoutError:
        # 返回部分结果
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

### 2.2 配置版本冲突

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

### 2.3 本地缓存策略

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
                # 过期，删除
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

## 三、完整的文件格式规范

### 3.1 YAML 文件格式

#### 规则文件（rules.yml）

```yaml
# data/config/rules.yml
# 版本: v1.0
# 说明: 规则定义文件

version: "1.0"
last_updated: "2026-07-03T10:00:00Z"
updated_by: "fan"

rules:
  - id: "rule.order_trade_success"
    name: "交易订单成功/成交判定"
    sql: "forder_state >= 360"
    description: "交易订单成功/成交判定"
    tables:
      - "dp_fk_mart.fkfx_order_detail"
    fields:
      - "forder_state"
    status: "approved"
    version: "2.0"
    created_at: "2026-06-01T10:00:00Z"
    updated_at: "2026-07-03T10:00:00Z"
    updated_by: "fan"
    
  - id: "rule.exclude_test_order"
    name: "剔除测试单"
    sql: "fis_test_order = 0"
    description: "剔除测试单"
    tables:
      - "dp_fk_mart.fkfx_order_detail"
    fields:
      - "fis_test_order"
    status: "approved"
    version: "1.0"
    created_at: "2026-06-01T10:00:00Z"
    updated_at: "2026-06-01T10:00:00Z"
    updated_by: "fan"
```

#### Ontology 文件（ontologies.yml）

```yaml
# data/config/ontologies.yml
# 版本: v1.0
# 说明: Ontology 定义文件

version: "1.0"
last_updated: "2026-07-03T10:00:00Z"

ontologies:
  - id: "ont.entity.order"
    name: "订单"
    type: "entity"
    description: "订单实体"
    tables:
      - "dp_fk_mart.fkfx_order_detail"
    metrics:
      - "metric.成交总金额"
      - "metric.成交订单数"
    keywords:
      - "订单"
      - "成交"
      - "交易"
    status: "approved"
    
  - id: "ont.entity.user"
    name: "用户"
    type: "entity"
    description: "用户实体"
    tables:
      - "dp_fk_mart.fkfx_user_info"
    metrics: []
    keywords:
      - "用户"
    status: "approved"
```

#### 表配置（tables.yml）

```yaml
# data/config/tables.yml
# 版本: v1.0
# 说明: 表配置定义文件

version: "1.0"
last_updated: "2026-07-03T10:00:00Z"

tables:
  - name: "dp_fk_mart.fkfx_order_detail"
    description: "风控订单宽表"
    ontology: "ont.entity.order"
    fields:
      - name: "forder_id"
        type: "string"
        description: "订单 ID"
        nullable: false
      - name: "ftotal_amount"
        type: "int"
        description: "订单金额（分）"
        nullable: false
      - name: "faccount_date"
        type: "date"
        description: "成交日期"
        nullable: false
      - name: "forder_state"
        type: "int"
        description: "订单状态"
        nullable: false
      - name: "fis_test_order"
        type: "int"
        description: "是否测试单"
        nullable: false
    rules:
      - "rule.order_trade_success"
      - "rule.exclude_test_order"
    status: "approved"
```

### 3.2 YAML Schema 校验

```python
# scripts/schema.py
from pydantic import BaseModel, Field
from typing import List, Optional

class Rule(BaseModel):
    """规则模型"""
    id: str = Field(..., pattern=r"^rule\.[a-z_]+$", description="规则 ID")
    name: str = Field(..., min_length=1, max_length=100, description="规则名称")
    sql: str = Field(..., min_length=1, description="SQL 表达式")
    description: str = Field(..., min_length=1, description="规则描述")
    tables: List[str] = Field(..., description="关联的表")
    fields: List[str] = Field(..., description="关联的字段")
    status: str = Field(..., pattern=r"^(draft|approved|deprecated)$", description="状态")
    version: str = Field(..., pattern=r"^\d+\.\d+$", description="版本号")
    created_at: str = Field(..., description="创建时间")
    updated_at: str = Field(..., description="更新时间")
    updated_by: str = Field(..., description="更新者")

class Ontology(BaseModel):
    """Ontology 模型"""
    id: str = Field(..., pattern=r"^ont\.[a-z_]+$", description="Ontology ID")
    name: str = Field(..., min_length=1, max_length=50, description="名称")
    type: str = Field(..., pattern=r"^(entity|state|event)$", description="类型")
    description: str = Field(..., min_length=1, description="描述")
    tables: List[str] = Field(..., description="关联的表")
    metrics: List[str] = Field(default=[], description="支持的指标")
    keywords: List[str] = Field(..., description="关键词")
    status: str = Field(..., pattern=r"^(draft|approved|deprecated)$", description="状态")

class TableConfig(BaseModel):
    """表配置模型"""
    name: str = Field(..., min_length=1, description="表名")
    description: str = Field(..., min_length=1, description="表描述")
    ontology: str = Field(..., description="主 Ontology")
    fields: List[dict] = Field(..., description="字段列表")
    rules: List[str] = Field(default=[], description="关联的规则")
    status: str = Field(..., pattern=r"^(draft|approved|deprecated)$", description="状态")
```

---

## 四、完整的 API 规范

### 4.1 接口列表

| 方法 | 路径 | 描述 | Agent 调用 |
|------|------|------|-----------|
| **GET** | `/api/v1/semantic-context` | 聚合查询接口 | ContextBuilder, Gateway, SQLGenerator |
| **GET** | `/api/v1/config/ontologies` | 查询所有 Ontology | Report |
| **GET** | `/api/v1/config/ontologies/{id}` | 查询单个 Ontology | Report |
| **GET** | `/api/v1/config/tables` | 查询所有表 | - |
| **GET** | `/api/v1/config/tables/{name}` | 查询单个表 | - |
| **GET** | `/api/v1/config/rules` | 查询所有规则 | - |
| **GET** | `/api/v1/config/rules/{id}` | 查询单个规则 | Report |
| **POST** | `/api/v1/query/execute` | 执行 SQL | ExecutionSandbox |
| **GET** | `/api/v1/query/{run_id}` | 查询执行结果 | - |
| **POST** | `/api/v1/logs` | 记录日志 | 所有 Agent |
| **GET** | `/api/v1/logs/{run_id}` | 查询日志 | - |

### 4.2 请求/响应格式

#### 4.2.1 聚合查询接口

**请求**：
```http
GET /api/v1/semantic-context?question=昨天订单成交金额&timeout=5
```

**参数**：
| 参数 | 类型 | 必填 | 默认值 | 描述 |
|------|------|------|--------|------|
| question | string | 是 | - | 用户问题 |
| timeout | int | 否 | 5 | 超时时间（秒） |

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

**超时响应（200，部分结果）**：
```json
{
  "code": "PARTIAL",
  "data": {
    "question": "昨天订单成交金额",
    "ontology": null,
    "tables": [],
    "rules": [],
    "warning": "查询超时，返回部分结果"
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

#### 4.2.2 查询执行接口

**请求**：
```http
POST /api/v1/query/execute
Content-Type: application/json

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

### 4.3 错误码规范

| HTTP 状态码 | 业务码 | 说明 |
|-------------|--------|------|
| 200 | OK | 成功 |
| 200 | PARTIAL | 部分成功（超时返回） |
| 400 | BAD_REQUEST | 参数错误 |
| 400 | VALIDATION_ERROR | 校验失败 |
| 404 | NOT_FOUND | 资源不存在 |
| 408 | TIMEOUT | 请求超时 |
| 409 | VERSION_CONFLICT | 版本冲突 |
| 500 | INTERNAL_ERROR | 内部错误 |
| 503 | SERVICE_UNAVAILABLE | 服务不可用（已降级） |

---

## 五、配置模型设计（继承+覆盖）

### 5.1 设计原则

采用"继承+覆盖"模式：

1. **Ontology 定义默认规则**：一次定义，多处复用
2. **表只覆盖特殊规则**：大部分表为空
3. **规则独立管理**：不嵌套在表中

### 5.2 配置示例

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

### 5.3 查询时自动合并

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

### 5.4 用户补充建议整合

#### 建议 1：规则覆盖粒度

支持 `params` 覆盖（仅覆盖参数，不覆盖完整 SQL）：

```yaml
rule_overrides:
  - rule: "rule.order_success"
    params:
      threshold: 360  # 只覆盖参数
```

#### 建议 2：覆盖显式化与审计

生成"有效规则列表"，展示继承+覆盖的完整视图：

```yaml
# 自动生成
effective_rules:
  - rule: "rule.order_success"
    source: "inherited"  # 继承自 Ontology
    sql: "forder_state >= 350"
  - rule: "rule.exclude_test"
    source: "inherited"
    sql: "fis_test_order = 0"
  - rule: "rule.order_success"
    source: "overridden"  # 被表覆盖
    original_sql: "forder_state >= 350"
    overridden_sql: "forder_state >= 360"
```

#### 建议 3：Ontology 精简

只定义真正跨表通用的规则，不要试图把所有规则都塞进默认值。

#### 建议 4：平滑迁移

优先读取 `rule_overrides`，若不存在则回退读取旧 `rules`：

```python
def get_rules(table_name: str) -> list:
    table = get_table(table_name)
    
    # 1. 尝试新格式
    if table.rule_overrides:
        return resolve_rules(table)
    
    # 2. 回退旧格式
    if table.rules:
        return table.rules
    
    # 3. 返回空
    return []
```

---

## 六、总结

### 5.1 改进点

| 维度 | 原方案 | 改进后 |
|------|--------|--------|
| **可行性** | 未评估 | 详细评估技术、业务、风险 |
| **异常处理** | 简单 try-catch | 重试 + 降级 + 缓存 + 版本控制 |
| **API 规范** | 简单定义 | 完整请求/响应/错误码规范 |
| **文件格式** | 未标准化 | YAML Schema + 校验规则 |

### 5.2 关键设计

1. **聚合查询**：`GET /api/v1/semantic-context` 一次返回所有上下文
2. **异常兜底**：API 故障时回退到本地缓存/文件
3. **版本控制**：乐观锁防止配置冲突
4. **Schema 校验**：Pydantic 模型确保数据一致性

---

> **下一步**：确认方案后，进入 Phase 1 代码实现。
