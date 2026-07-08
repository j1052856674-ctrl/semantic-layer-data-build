# 语义层 JOIN 引擎 v5.2 实施规划

> 版本: v5.2
> 日期: 2026-07-08
> 状态: 计划开发
> 核心变更: 重新划分 Python 层与 LLM 层职责边界——Python 只做确定性逻辑，SQL 生成完全交给 LLM

---

## 1. 核心设计原则

### 1.1 职责边界划分

| 能力类型 | 归属 | 说明 |
|---------|------|------|
| **配置管理** | Python | YAML 读写、CRUD |
| **路径发现** | Python | BFS 图算法，确定性计算 |
| **元数据查询** | Python | 表结构、字段、规则查询 |
| **JOIN 条件校验** | Python | 1:N 粒度、字段存在性校验 |
| **SQL 生成** | **Claude Skill** | **LLM 在会话侧生成，Python 不介入** |
| **意图理解** | Claude Skill | 自然语言 → 结构化意图 |
| **WHERE 条件生成** | Claude Skill | 业务规则与查询条件融合 |

### 1.2 核心原则

> **Python 做"发现"和"查询"（确定性），Claude Skill 做"理解"和"生成"（创造性）。**

- Python 层暴露**结构化上下文**（JOIN 路径、表结构、规则片段），不拼接 SQL 字符串
- Claude Skill 在会话侧直接调用 Python API 获取上下文，由 LLM 生成 SQL
- 两者之间通过**标准化数据契约**交互

---

## 2. 项目现状盘点

### 2.1 当前技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| **Web 框架** | FastAPI | v4.0.0，RESTful API |
| **数据持久化** | YAML 文件 | ConfigService 读写 YAML |
| **数据验证** | Pydantic v2 | BaseModel 模型层 |
| **查询标准化** | 正则表达式 | query_normalizer.py |
| **SQL 执行** | MCP 会话侧 | `mcp__lexin-data-fetch__run_query` |
| **技能编排** | Claude Skill | `semantic-sql-generation-workflow` |

### 2.2 当前模型层（models）

| 模型 | 当前字段 | 状态 |
|------|----------|------|
| **Ontology** | id, name, type, tables, key_fields, states, metrics, fields | 缺少 relationships |
| **Table** | id, name, aliases, entity, physical_instances, fields, grain | 基本够用 |
| **Metric** | id, name, description, ontology_id, table_id, rule_ids, unit | 基本够用 |
| **Rule** | id, name, sql, description, tables, fields, metric_id, dimensions | 基本够用 |

### 2.3 当前 API 路由

```
/api/v1/config/rules      - 规则 CRUD
/api/v1/config/ontologies - Ontology CRUD
/api/v1/config/tables     - 表 CRUD
/api/v1/config/metrics    - 指标 CRUD
/api/v1/config/sync       - 同步
/api/v1/config/health     - 健康检查
/api/v1/query/search      - 跨实体搜索
/api/v1/feedback          - 反馈收集
```

### 2.4 当前 Skill

```
.claude/skills/semantic-sql-generation-workflow/
├── SKILL.md                  # 主技能文件
├── references/
│   ├── api-contracts.md      # API 契约
│   └── file-contracts.md     # 文件契约
└── workflow.md               # 工作流定义
```

**当前 Skill 限制**：明确不支持跨表 JOIN，命中时返回 `skipped_unsupported_join`。

---

## 3. Python 层设计（确定性基础设施）

### 3.1 新增模块

#### 3.1.1 RelationshipService（关系发现服务）

**文件**: `src/services/relationship_service.py`

**职责**：
- 根据 Ontology 定义的 `relationships`，BFS 查找两个实体之间的 JOIN 路径
- 提供关联实体查询（用于 Claude Skill 上下文构建）

**接口**:

```python
class RelationshipService:
    def find_join_path(
        self,
        from_entity: str,
        to_entity: str,
        max_hops: int = 3
    ) -> Optional[JoinPath]:
        """BFS 查找最短 JOIN 路径"""
        pass
    
    def get_related_entities(
        self,
        entity_id: str,
        depth: int = 1
    ) -> List[RelatedEntity]:
        """获取指定实体的关联实体列表"""
        pass
    
    def validate_join_conditions(
        self,
        join_path: JoinPath
    ) -> ValidationResult:
        """校验 JOIN 条件中的字段是否真实存在"""
        pass
```

#### 3.1.2 GrainValidator（粒度校验服务）

**文件**: `src/services/grain_validator.py`

**职责**：
- 校验 JOIN 路径是否存在 N:1 导致的粒度膨胀风险
- 根据 `allow_grain_expansion` 配置决定是否放行

```python
class GrainValidator:
    def check_grain_expansion(
        self,
        join_path: JoinPath,
        allow_expansion: bool = False,
        context: Optional[dict] = None  # 预留分级参数位，后续版本扩展
    ) -> GrainCheckResult:
        """检查 JOIN 路径是否会导致粒度膨胀
        
        v5.2: allow_expansion 为全局开关
        远期: context 可传入 {metric_id: "...", dimension_id: "...", allow: true/false}
              实现 metric级/dimension级分级控制
        """
        pass
```

### 3.2 扩展模块

#### 3.2.1 ConfigService（增强）

**文件**: `src/services/config_service.py`

**新增方法**:

```python
def get_ontology_relationships(self, ontology_id: str) -> List[Relationship]:
    """获取实体的关联关系"""
    pass

def get_related_ontologies(self, ontology_id: str) -> List[str]:
    """获取关联的实体 ID 列表"""
    pass
```

---

## 4. 数据模型变更

### 4.1 Ontology 模型（新增 relationships 字段）

**文件**: `src/models/ontology.py`

```python
class RelationshipCondition(BaseModel):
    left_field: str          # 左表字段（如 order.user_id）
    right_field: str         # 右表字段（如 user.id）
    operator: str = "="      # 比较运算符

class RelationshipPath(BaseModel):
    id: str                  # 路径唯一标识
    from_table: str          # 起始表 ID
    to_table: str            # 目标表 ID
    conditions: List[RelationshipCondition]
    join_type: str = "LEFT JOIN"
    cardinality: str         # 1:1, 1:N, N:1, N:M
    priority: int = 1        # 路径优先级（同一起止点多路径时）
    description: Optional[str] = None

class Relationship(BaseModel):
    target: str              # 目标实体 ID（如 ont.entity.user）
    relation_type: str       # 关系类型（如 placed_by, has_state）
    paths: List[RelationshipPath]

class Ontology(BaseModel):
    id: str
    name: str
    type: str
    tables: List[str]
    key_fields: List[str]
    states: Optional[List[dict]] = None
    metrics: Optional[List[str]] = None
    fields: Optional[List[dict]] = None
    relationships: Optional[List[Relationship]] = None  # 新增
```

### 4.2 共享数据结构（新增）

**文件**: `src/models/common.py`

```python
class JoinPath(BaseModel):
    hops: int
    edges: List[JoinEdge]

class JoinEdge(BaseModel):
    from_entity: str
    to_entity: str
    join_type: str
    conditions: List[JoinCondition]
    cardinality: str

class JoinCondition(BaseModel):
    left: str
    right: str
    operator: str = "="
```

### 4.3 YAML 配置格式（新增 relationships 字段）

**文件**: `config/ontologies/ont.entity.order.yml`

```yaml
id: ont.entity.order
name: 订单实体
type: Entity
tables:
  - table.ord.order_wide

# 实体关系（新增）
relationships:
  - target: ont.entity.user
    relation_type: placed_by
    paths:
      - id: path_order_user_detail
        from_table: table.ord.order_wide
        to_table: table.usr.user_detail
        join_type: LEFT JOIN
        conditions:
          - left_field: fuid
            right_field: fuid
            operator: "="
        cardinality: "N:1"
        priority: 1
        description: "订单通过 fuid 关联用户详情表"
```

---

## 5. API 设计

### 5.1 查询 JOIN 路径（核心新增）

```http
GET /api/v1/relationships/join-path?from={entity_id}&to={entity_id}&max_hops={n}&allow_grain_expansion={true|false}
```

**用途**：Claude Skill 在生成 SQL 前，调用此接口获取两个实体之间的 JOIN 路径。

**请求参数**:
| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| from | string | 是 | — | 起始实体 ID（如 ont.entity.order） |
| to | string | 是 | — | 目标实体 ID（如 ont.entity.user） |
| max_hops | int | 否 | 3 | 最大跳数 |
| allow_grain_expansion | bool | 否 | false | 是否允许 1:N 导致的粒度膨胀 |

**响应示例（安全路径）**:
```json
{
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

**响应示例（UnsafeJoinPathError）**:
```json
{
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

**响应示例（无路径可达）**:
```json
{
  "data": null,
  "error": {
    "type": "NoJoinPathFound",
    "message": "实体 ont.entity.order 与 ont.entity.product 之间不存在可用的 JOIN 路径。"
  }
}
```

### 5.2 获取实体关联关系

```http
GET /api/v1/ontologies/{ontology_id}/relationships
```

**用途**：
- 前端展示"实体关系图谱"
- Claude Skill 构建上下文时查询当前实体的直接关联

**响应示例**:
```json
{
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
          "conditions": [...]
        }
      ]
    }
  ]
}
```

---

## 6. Claude Skill 层设计（生成能力）

### 6.1 Skill 获取的上下文数据

Claude Skill 在执行过程中，通过调用 Python API 获取结构化上下文：

Claude Skill 接收 Python 层提供的结构化上下文，而非原始配置：

```yaml
task: "生成查询SQL"
user_query: "昨天的成交额是多少"
context:
  # === Python 层提供的元数据 ===
  metrics:
    - id: "metric.成交总金额"
      name: "成交总金额"
      definition: "SUM(order_amount)"
      table: "table.ord.order_wide"
      rules: ["rule.ord.order_trade_success"]
  
  tables:
    - id: "table.ord.order_wide"
      fields: [...]
      physical_name: "dwd_ord_order_detail_df"
  
  join_paths:  # Python 计算出的 JOIN 路径
    - hops: 1
      edges:
        - from_entity: "ont.entity.order"
          to_entity: "ont.entity.user"
          join_type: "LEFT JOIN"
          cardinality: "N:1"
          conditions:
            - left_field: "order.fuid"
              right_field: "user.fuid"
              operator: "="
  
  rules:
    - id: "rule.ord.order_trade_success"
      sql: "forder_status = 'success'"
  
  # === 用户查询解析结果 ===
  time_range: "2026-07-07"
  filters: [...]
```

### 6.2 Skill SQL 生成 Prompt 模板

Claude Skill 在生成 SQL 时，使用以下 Prompt 模板：

```
你是一位 SQL 专家。请根据以下信息生成 SQL：

## 目标指标
{metric.name}: {metric.definition}

## 主表
{table.id} ({table.physical_name})

## JOIN 路径（已由系统计算）
{join_paths_description}

## 业务规则（需应用）
{rules_description}

## 用户查询条件
时间范围: {time_range}
其他条件: {filters}

## 要求
1. 使用正确的字段名
2. 应用所有业务规则（WHERE 条件）
3. 确保 JOIN 条件正确
4. **如果存在 1:N JOIN（一对多），注意聚合方式，避免粒度膨胀**
5. **如果系统返回 `UnsafeJoinPathError`（所有路径均含 1:N），先向用户说明原因并确认是否使用 UNION 策略，用户确认后再使用 UNION 替代 JOIN**

## UNION 策略（当 JOIN 不可用时）
当 `/relationships/join-path` 返回 `UnsafeJoinPathError` 时：
1. **先向用户说明**："检测到 1:N 关联，JOIN 会导致聚合结果翻倍。建议使用 UNION 策略替代，是否继续？"
2. **用户确认后**，按以下规则生成 UNION SQL：
   - 为每个实体分别写子查询
   - 确保所有子查询 SELECT 列的**类型和别名一致**
   - **使用 `NULL` 填充不存在的字段**
   - **每个子查询增加 `source` 鉴别列**（如 `'order' AS source`）
   - 使用 `UNION ALL` 合并结果
   - 在最终外层查询中做聚合

示例：
```sql
SELECT 
  SUM(gmv) AS total_gmv 
FROM (
  -- 订单实体子查询
  SELECT 
    forder_id AS id,
    ftotal_amount AS gmv,
    'order' AS source
  FROM dwd_ord_order_detail_df
  WHERE forder_status = 'success'
  
  UNION ALL
  
  -- 退款实体子查询
  SELECT 
    frefund_id AS id,
    frefund_amount AS gmv,
    'refund' AS source
  FROM dwd_ord_refund_detail_df
  WHERE frefund_status = 'completed'
) t
```
```

### 6.3 Skill 输出格式

```json
{
  "sql": "SELECT SUM(order_amount) AS gmv FROM ...",
  "explanation": "查询昨天成交总金额...",
  "confidence": 0.95,
  "warnings": ["假设 time_field 是 create_time"]
}
```

---

## 7. Skill 调整

### 7.1 当前限制（v5.2 需解除）

当前 Skill 明确不支持跨表 JOIN。v5.2 需：
1. 移除"跨表 JOIN 暂不支持"限制
2. 增加 JOIN 路径说明模板
3. 增加调用 `/api/v1/relationships/join-path` API 的步骤

### 7.2 Skill 调整内容

**1. 移除跨表 JOIN 限制**

```markdown
## 已知限制 / 后续待办（v5.2 更新）

- ✅ **跨表 JOIN**：已支持。系统自动推导 JOIN 路径，支持多表 JOIN。
- Python 层提供 JOIN 路径（BFS 发现），Claude Skill 层负责 SQL 生成。
```

**2. 增加 JOIN 路径获取步骤**

当前 Step 2（SQL Builder）：
1. 获取表结构
2. 选择引擎
3. 生成 SQL

v5.2 需增加：
1. 获取表结构
2. **调用 `/api/v1/relationships/join-path` 获取 JOIN 路径**（新增）
   - 默认 `allow_grain_expansion=false`（v5.2 仅支持全局级，metric/dimension 级列入远期规划）
3. **处理响应**（新增）：
   - 安全路径 → 继续 JOIN 流程
   - `UnsafeJoinPathError` → **向用户确认是否使用 UNION 策略**，确认后进入 UNION 分支
   - 无路径可达 → 返回错误给用户
4. 选择引擎
5. **生成 SQL（包含 JOIN 子句或 UNION 子句）**（新增）

**UNION 策略触发条件**：
- `/relationships/join-path` 返回 `UnsafeJoinPathError`
- 用户查询涉及多实体，且所有路径均含 1:N

**UNION 策略执行步骤**：
1. 为每个实体分别写子查询（SELECT 列类型和别名一致，**NULL 填充不存在的字段**，**增加 source 鉴别列**）
2. 使用 `UNION ALL` 合并
3. 在外层查询中做聚合

---

## 8. UNION 策略设计

### 8.1 触发条件

当满足以下全部条件时，触发 UNION 策略：
1. 用户查询涉及**多实体**
2. `/relationships/join-path` 返回 `UnsafeJoinPathError`
3. 所有可用路径均包含 **1:N** 关联（导致粒度膨胀）

### 8.2 UNION SQL 生成规则

**规则 1：子查询列对齐**
- 每个实体的子查询 SELECT 列**类型和别名必须一致**
- 使用 `NULL` 填充不存在的字段

**规则 2：使用 UNION ALL**
- 必须使用 `UNION ALL`（而非 `UNION`），避免去重开销
- 如需去重，在外层查询中使用 `DISTINCT`

**规则 3：外层聚合**
- 在 `UNION ALL` 子查询外再包一层，做最终聚合

**示例**：
```sql
-- 查询订单和退款的成交总金额
SELECT 
  SUM(gmv) AS total_gmv 
FROM (
  -- 订单实体子查询
  SELECT 
    forder_id AS id,
    ftotal_amount AS gmv,
    'order' AS source
  FROM dwd_ord_order_detail_df
  WHERE forder_status = 'success'
  
  UNION ALL
  
  -- 退款实体子查询
  SELECT 
    frefund_id AS id,
    frefund_amount AS gmv,
    'refund' AS source
  FROM dwd_ord_refund_detail_df
  WHERE frefund_status = 'completed'
) t
```

### 8.3 与 JOIN 策略的对比

| 场景 | 推荐策略 | 原因 |
|------|----------|------|
| 实体间为 **N:1** 或 **1:1** | JOIN | 安全，不会粒度膨胀 |
| 实体间为 **1:N** | UNION | 避免聚合结果翻倍 |
| 用户明确承担风险 | JOIN（`allow_grain_expansion=true`） | 用户知情同意 |

### 8.4 Skill Prompt 中的 UNION 指令

当 `/relationships/join-path` 返回 `UnsafeJoinPathError` 时，Skill 应：
1. 向用户说明原因（"检测到 1:N 关联，JOIN 会导致聚合结果翻倍"）
2. 询问用户是否使用 UNION 策略（"建议使用 UNION 策略，是否继续？"）
3. 用户确认后，按 UNION 规则生成 SQL

---

## 9. 实施路线图

### Phase 1: 模型层与配置层（3 天）

**目标**: 完成 Ontology 模型 relationships 字段定义，YAML 配置格式更新

**任务**:
- `src/models/ontology.py` — 增加 `Relationship`, `RelationshipPath`, `RelationshipCondition`
- `src/models/common.py` — 增加 `JoinPath`, `JoinEdge`, `JoinCondition`
- `config/ontologies/*.yml` — 增加 `relationships` 定义（至少补全 `ont.entity.order`）

**验收标准**:
- [ ] Ontology 模型支持 relationships 定义
- [ ] 现有配置向后兼容（relationships 为可选字段）

### Phase 2: 服务层（5 天）

**目标**: 实现 RelationshipService 和 GrainValidator

**任务**:
- `src/services/relationship_service.py` — 新建，实现 BFS 路径发现
- `src/services/grain_validator.py` — 新建，实现粒度膨胀校验
- `src/services/config_service.py` — 增加 `get_ontology_relationships` 等方法

**验收标准**:
- [ ] BFS 路径发现（单跳、多跳）
- [ ] 同一起止点多路径优先级选择
- [ ] 1:N 粒度膨胀校验

### Phase 3: API 路由层（3 天）

**目标**: 新增 JOIN 路径查询 API

**任务**:
- `src/routers/relationships.py` — 新建，`/api/v1/relationships/join-path`
- `src/routers/ontologies.py` — 增加 `/{id}/relationships` 接口

**验收标准**:
- [ ] `/api/v1/relationships/join-path` 返回正确路径
- [ ] `/api/v1/ontologies/{id}/relationships` 返回关联关系

### Phase 4: Skill 升级（2 天）

**目标**: Claude Skill 调用 Python API 获取 JOIN 路径，生成 SQL

**任务**:
- 更新 `.claude/skills/semantic-sql-generation-workflow/SKILL.md`
- 更新 `references/api-contracts.md`
- 测试 Claude Skill 生成 SQL 的准确性

**验收标准**:
- [ ] Skill 不再返回 `skipped_unsupported_join`
- [ ] Skill 能正确调用 `/relationships/join-path` API
- [ ] 展示模板包含 JOIN 路径说明

### Phase 5: 验证与测试（2 天）

**目标**: 端到端验证

**任务**:
- 单元测试：RelationshipService BFS 算法
- 集成测试：从自然语言查询到 SQL 生成的完整流程
- 回归测试：确保现有单表查询不受影响

**验收标准**:
- [ ] 单元测试通过率 100%
- [ ] 集成测试覆盖多表 JOIN 场景
- [ ] 现有单表查询功能正常
- [ ] `UnsafeJoinPathError` 场景：API 正确返回错误，Skill 正确进入 UNION 分支
- [ ] `allow_grain_expansion=true` 场景：API 正确返回含 1:N 的路径
- [ ] UNION 策略 SQL 生成正确性：子查询列对齐、source 鉴别列、NULL 填充
- [ ] 多路径 priority 选择逻辑验证

---

## 10. 文件变更清单

### 10.1 新建文件

| 文件 | 说明 | 工作量 |
|------|------|------|
| `src/services/relationship_service.py` | 关系发现服务（BFS） | 2 天 |
| `src/services/grain_validator.py` | 粒度校验服务 | 1 天 |
| `src/routers/relationships.py` | JOIN 路径 API 路由 | 1 天 |

### 10.2 修改文件

| 文件 | 变更内容 | 工作量 |
|------|----------|--------|
| `src/models/ontology.py` | 增加 `relationships` 字段 | 0.5 天 |
| `src/models/common.py` | 增加 `JoinPath`, `JoinEdge` | 0.5 天 |
| `src/services/config_service.py` | 增加关系查询方法 | 0.5 天 |
| `src/routers/ontologies.py` | 增加 `/{id}/relationships` | 0.5 天 |
| `config/ontologies/*.yml` | 增加 `relationships` 定义 | 1 天 |
| `.claude/skills/semantic-sql-generation-workflow/SKILL.md` | 移除 JOIN 限制 | 1 天 |
| `.claude/skills/semantic-sql-generation-workflow/references/api-contracts.md` | 更新 API 文档 | 0.5 天 |

### 10.3 总计

| 类别 | 工作量 |
|------|--------|
| Phase 1（模型层） | 3 天 |
| Phase 2（服务层） | 5 天 |
| Phase 3（API 层） | 3 天 |
| Phase 4（Skill 层） | 2 天 |
| Phase 5（验证） | 2 天 |
| **总计** | **约 2.5 周** |

---

## 11. 风险评估

| 风险 | 等级 | 说明 | 缓解措施 |
|------|------|------|----------|
| **模型变更影响** | 高 | Ontology 增加 relationships 字段 | 保持向后兼容，新增字段可选 |
| **Skill SQL 生成准确性** | 中 | Skill 可能生成错误 JOIN 条件 | Python 层校验字段存在性，Skill 生成后二次校验 |
| **粒度膨胀风险** | **高** | 1:N JOIN 导致聚合结果翻倍 | 默认 `allow_grain_expansion=false`，返回 `UnsafeJoinPathError` |
| **UNION 策略复杂性** | 中 | UNION ALL 合并后需外层聚合，列对齐复杂 | Prompt 模板明确规则，提供示例 |
| **BFS 性能** | 低 | 实体关系图规模小，BFS 开销可忽略 | 限制 max_hops=3 |
| **Skill 兼容性** | 低 | 移除 JOIN 限制后需确保流程正常 | 测试覆盖所有场景 |

---

## 12. 关键决策点

### 决策 1：是否支持 N:M 关系？

**建议**：v5.2 暂不支持 N:M，仅支持 1:1、1:N、N:1。

**原因**：
- N:M 需要中间表，配置复杂度高
- 当前业务场景以 1:N 和 N:1 为主
- 后续版本再扩展

### 决策 2：多路径选择策略？

**建议**：同一起止点存在多条路径时，按 `priority` 字段选择，优先级高的优先。

**原因**：
- 简单明确
- 允许用户通过调整 priority 来影响路径选择

### 决策 3：Skill 生成 SQL 失败如何处理？

**建议**：
1. Skill 生成 SQL 后，执行 `EXPLAIN` 或语法检查
2. 如果失败，Skill 重试（最多 3 次）
3. 如果仍然失败，返回错误给用户

### 决策 4：`allow_grain_expansion` 分级策略

**v5.2 决策**：仅支持**全局级**（单一 bool 参数），v5.1 定义的 metric级/dimension级/global级 三级作用域中，metric级和dimension级列入远期规划。

**原因**：
- v5.2 首期目标聚焦核心 JOIN 能力，分级控制增加复杂度但首期需求不强
- GrainValidator 接口预留 `context` 参数位，后续扩展不需改签名
- API 参数 `allow_grain_expansion` 当前为 bool，后续可扩展为 JSON 结构体

**远期规划**：v5.3 或后续版本实现分级控制：
- metric级：单个指标是否允许膨胀（如明细查询允许，聚合查询不允许）
- dimension级：单个维度是否允许膨胀
- global级：全局开关（当前 v5.2 实现）

### 决策 5：v5.2 不包含的 v5.1 高级能力

以下 v5.1 定义的能力在 v5.2 中**不实现**，列入远期规划：

| 能力 | v5.1 定义 | v5.2 状态 | 规划版本 |
|------|-----------|-----------|----------|
| `source_table` / `user_source_table` | 用户指定期望的目标表 | 不实现 | v5.3 |
| `relation_type` 查询参数 | 按关系角色过滤路径 | 不实现 | v5.3 |
| `SourceTableNotFoundError` | 目标表不存在时的错误类型 | 不实现 | v5.3 |
| `AliasTypeIncompatibleError` | UNION 列类型不兼容时的错误 | 不实现 | v5.3 |
| metric级/dimension级 `allow_grain_expansion` | 分级粒度控制 | 仅全局级 | v5.3 |

---

## 13. 附录

### 13.1 接口契约（Python ↔ Skill）

#### Python → Skill（提供上下文）

| 数据 | 格式 | 说明 |
|------|------|------|
| `ontology` | 对象 | 实体定义（含 relationships） |
| `join_path` | 数组 | BFS 发现的 JOIN 路径 |
| `table_schema` | 对象 | 表结构和字段 |
| `rules` | 数组 | 规则 SQL 片段 |
| `metrics` | 数组 | 指标定义 |

#### Skill → Python（返回结果）

```json
{
  "sql": "SELECT ...",
  "explanation": "...",
  "confidence": 0.95,
  "warnings": [...]
}
```

### 13.2 时序图

```
用户: "查昨天成交额"
  │
  ▼
Claude Skill（意图理解）: 提取指标=成交总金额, 时间=昨天
  │
  ▼
Skill → Python API: /query/search（获取候选实体）
Skill → Python API: /relationships/join-path（获取 JOIN 路径）
  │
  ▼
Claude Skill（SQL 生成）: 接收上下文，生成 SQL
  │
  ▼
MCP 工具: mcp__lexin-data-fetch__run_query（执行 SQL）
  │
  ▼
用户: 收到 SQL + 解释
```

---

> 本规划基于 v5.2 方案，核心变更：SQL 生成在 Claude Skill 侧完成，Python 层只提供结构化的 JOIN 路径和元数据上下文。预计 2.5 周完成。
