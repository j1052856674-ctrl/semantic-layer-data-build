# 语义层 JOIN 关系重构方案（v3.1）

> 版本: v3.1
> 日期: 2026-07-06
> 状态: 设计稿（待评审）
> 前序版本: v1.0（已废弃）、v2.0（已反思）、v3.0（已完善）

---

## 变更记录

| 版本 | 日期 | 变更内容 |
|------|------|----------|
| v1.0 | 2026-07-06 | 初始方案：Table/Metric/Ontology 三层都定义 JOIN 关系 |
| v2.0 | 2026-07-06 | 重构方案：JOIN 关系收拢到 Ontology 一层，Metric 回归纯度量 |
| v3.0 | 2026-07-06 | 完善方案：解决 v2.0 的4个模糊地带，增加字段血缘、路径优先级、MVP 边界 |
| **v3.1** | **2026-07-06** | **优化方案：解决 Ontology 字段维护负担，引入按需声明 + 自动回退策略** |

---

## 1. 核心设计原则

### 1.1 单一事实源（Single Source of Truth）

**关系只定义一次，在 Ontology 层。**

### 1.2 按需声明（On-Demand Declaration）

**MVP 阶段不强制在 Ontology 中定义所有字段，采用按需声明 + 自动回退策略。**

- 若实体仅有一张 `primary_fact` 表，且字段能在该表中找到 → **直接使用该表字段**
- 若实体有多个来源表，且字段存在歧义时，才需要显式指定来源
- 这样，**90% 的常见场景（星型模型，一个实体一张主表）完全不需要 Ontology 字段定义**

### 1.3 职责分离（Separation of Concerns）

| 层级 | 职责 | 不该做的事 |
|------|------|-----------|
| **Ontology** | 定义实体及实体间关系 | 不定义所有字段，只定义需要跨表映射的字段 |
| **Table** | 定义物理表的元数据 | 不定义关系 |
| **Metric** | 定义度量、聚合、过滤规则 | 不定义 JOIN |
| **Query** | 定义需要的指标和维度 | 不生成 SQL |
| **SQL Generator** | 根据实体关系图推导 JOIN 路径 | 不定义关系 |

---

## 2. 模型定义

### 2.1 Ontology 层（唯一关系源）

```yaml
# ont.entity.order.yml
id: ont.entity.order
name: 订单实体
type: Entity

# 关键字段
key_fields:
  - forder_id

# 实体对应的物理表（新增：解决"实体多表"问题）
tables:
  - id: table.ord.order_wide
    role: primary_fact           # 主事实表（默认取数表）
    description: "订单宽表，包含订单核心字段"
  - id: table.eco.order_detail
    role: fact                   # 备选事实表
    description: "电商订单详情表"
  - id: table.eco.order_scene
    role: dimension              # 维度属性来源表
    description: "订单场景表"

# 暴露字段（新增：按需声明，非必填）
# 只定义需要跨表映射或需要设置语义类型的字段
# 若未定义，SQL 生成器自动从 primary_fact 表查找
exposed_fields:
  - name: ftotal_amount
    semantic_type: 金额
    unit: 分
    description: 订单总金额
    # source_tables 和 primary_source 可选
    # 如果不指定，自动从 primary_fact 表查找
    source_tables:
      - table.ord.order_wide
      - table.eco.order_detail
    primary_source: table.ord.order_wide
    
  - name: fuid
    semantic_type: 外键引用
    description: 用户ID
    # 未指定 source_tables，自动从 primary_fact 表查找

# 实体关系（唯一真相源）
relationships:
  - target: ont.entity.user
    relation_type: placed_by
    paths:
      - id: path_order_user_detail
        from_table: table.ord.order_wide
        to_table: table.usr.user_detail
        conditions:
          - left_field: fuid
            right_field: fuid
            operator: "="
        priority: 1
        required_context: []
        cost_hint:
          has_index: true
          selectivity: 0.8
    cardinality: N:1
    description: "订单由用户发起"
```

**设计要点**：

1. **`tables` 带 role**：区分 `primary_fact`（主事实表）、`fact`（备选事实表）、`dimension`（维度表）
2. **`exposed_fields` 按需声明**：只定义需要跨表映射或需要设置语义类型的字段，非必填
3. **`source_tables` 可选**：如果不指定，SQL 生成器自动从 `primary_fact` 表查找
4. **`paths` 带 `priority`**：解决"多路径冲突"问题，数字越小优先级越高

### 2.2 Table 层（纯物理描述）

```yaml
# table.ord.order_wide.yml
id: table.ord.order_wide
name: 订单宽表
logical_name: 订单宽表
aliases:
  - 订单宽表
  - 订单明细

# 归属实体（新增）
entity: ont.entity.order          # 指明这张表实现了哪个实体

# 物理实例
physical_instances:
  - physical_name: dp_fk_mart.fkfx_order_detail
    engine: hive
    database: dp_fk_mart
    partition_field: '**非分区表**'
    role: primary
  - physical_name: dp_fk_mart.fkfx_order_detail
    engine: starrocks
    database: dp_fk_mart
    role: secondary

# 字段列表（纯物理信息，不含关系！）
fields:
  - name: forder_id
    type: string
    semantic_type: 业务主键
    description: 订单ID
  - name: fuid
    type: int
    semantic_type: 外键引用
    description: 用户ID
  - name: fproduct_id
    type: string
    semantic_type: 外键引用
    description: 商品ID
  - name: ftotal_amount
    type: bigint
    semantic_type: 金额
    description: 订单总金额
  - name: forder_state
    type: int
    semantic_type: 枚举值
    description: 订单状态
  - name: faccount_date
    type: date
    semantic_type: 日期
    description: 成交日期
  - name: fis_test_order
    type: int
    semantic_type: 枚举值
    description: 是否测试订单

# 粒度
grain: forder_id
grain_description: "一行一个订单"

# 版本信息
version: 1.0.0
created_at: '2026-07-03T14:23:01Z'
updated_at: '2026-07-03T14:23:01Z'
```

**设计要点**：
- ✅ 移除了 `relationships` 字段
- ✅ 新增了 `entity` 字段，表明这张表是哪个实体的物理实现

### 2.3 Metric 层（纯度量定义）

```yaml
# metric.成交总金额.yml
id: metric.成交总金额
name: 成交总金额
aliases:
  - 成交总金额
  - 成交额
description: 成功/成交订单金额汇总

# 归属实体（取代 table_id）
entity: ont.entity.order            # 指标属于哪个实体

# 事实表指定（新增：解决"起始表选择"问题）
# 可选，如果不指定，默认使用实体的 primary_fact 表
fact_table: table.ord.order_wide

# 度量信息（新增：结构化定义）
measure:
  field: ftotal_amount              # 度量字段
  aggregation: sum                  # 聚合方式
  unit: 分                          # 单位
  data_type: bigint                # 数据类型

# 业务过滤规则
rules:
  - rule.ord.order_trade_success   # 交易成功判定
  - rule.ord.exclude_test_order    # 剔除测试单

# 业务上下文
business_context: general_order
runtime_scope_source: data/governance/runtime-scope-contract.md

# 元数据
version: 1.0.0
status: active
created_at: '2026-07-03T00:00:00Z'
updated_at: '2026-07-03T00:00:00Z'
```

**设计要点**：
1. **`entity` 取代 `table_id`**：指标归属实体，而非具体表
2. **`fact_table` 可选**：显式指定事实表（解决"起始表选择"问题）
3. **`measure` 结构化**：明确定义度量字段和聚合方式
4. **移除 `join_tables` 和 `group_by`**：JOIN 由查询时动态推导

### 2.4 查询请求（Query）

```json
{
  "metrics": [
    {
      "id": "metric.成交总金额"
    }
  ],
  "dimensions": [
    {
      "entity": "ont.entity.user",
      "field": "age_group",
      "alias": "年龄段",
      "source_table": "table.usr.user_detail"   // 可选：显式指定来源表
    }
  ],
  "filters": [
    {
      "field": "faccount_date",
      "operator": "=",
      "value": "2026-07-05"
    }
  ]
}
```

**设计要点**：
- `source_table` 可选：如果不指定，自动从实体的 `primary_dimension` 表查找
- 支持按需指定字段来源，避免歧义

---

## 3. SQL 生成逻辑

### 3.1 字段解析策略（新增：按需声明 + 自动回退）

```python
def resolve_field(entity, field_name, source_table=None):
    """
    解析字段所属表
    
    Args:
        entity: 实体（如 ont.entity.user）
        field_name: 字段名（如 age_group）
        source_table: 可选的显式指定表
    
    Returns:
        物理表名（如 table.usr.user_detail）
    """
    # 1. 如果显式指定了 source_table，直接使用
    if source_table:
        return source_table
    
    # 2. 检查 Ontology 的 exposed_fields
    exposed = entity.get_exposed_field(field_name)
    if exposed and exposed.primary_source:
        return exposed.primary_source
    
    # 3. 自动回退：从 primary_fact 表查找
    primary_table = entity.get_primary_fact_table()
    if primary_table and primary_table.has_field(field_name):
        return primary_table.id
    
    # 4. 自动回退：从 primary_dimension 表查找
    primary_dim = entity.get_primary_dimension_table()
    if primary_dim and primary_dim.has_field(field_name):
        return primary_dim.id
    
    # 5. 遍历所有表查找
    for table in entity.get_tables():
        if table.has_field(field_name):
            return table.id
    
    # 6. 找不到字段，报错
    raise FieldNotFoundError(f"字段 {field_name} 在实体 {entity.id} 中未找到")
```

### 3.2 维度字段解析（新增：主维度表优先）

```python
def resolve_dimension_field(entity, field_name):
    """
    解析维度字段所属表
    
    优先顺序：
    1. 检查 Ontology 的 exposed_fields
    2. 从 primary_dimension 表查找
    3. 从 dimension 表查找
    4. 报错
    """
    # 1. 检查 Ontology 的 exposed_fields
    exposed = entity.get_exposed_field(field_name)
    if exposed and exposed.primary_source:
        return exposed.primary_source
    
    # 2. 从 primary_dimension 表查找
    primary_dim = entity.get_primary_dimension_table()
    if primary_dim and primary_dim.has_field(field_name):
        return primary_dim.id
    
    # 3. 从 dimension 表查找
    for table in entity.get_dimension_tables():
        if table.has_field(field_name):
            return table.id
    
    # 4. 报错
    raise FieldNotFoundError(f"维度字段 {field_name} 在实体 {entity.id} 中未找到")
```

### 3.3 路径选择算法

```python
def select_join_path(from_entity, to_entity, fact_table, context):
    """
    选择最优的 JOIN 路径
    """
    # 1. 获取所有候选路径
    paths = from_entity.get_relationships(to_entity)
    
    # 2. 过滤：匹配 fact_table
    candidates = [p for p in paths if p.from_table == fact_table]
    
    # 3. 过滤：检查 required_context
    candidates = [p for p in candidates if p.meets_context(context)]
    
    # 4. 排序：按 priority 升序
    candidates.sort(key=lambda p: p.priority)
    
    # 5. 校验：多条路径 priority 相同，报错
    if len(candidates) > 1 and candidates[0].priority == candidates[1].priority:
        raise AmbiguousJoinPathError(f"存在多条优先级相同的路径", candidates[:2])
    
    return candidates[0]
```

---

## 4. 已解决的 5 个关键问题

### 4.1 实体多表问题（已解决）

**问题**：`ftotal_amount` 可能存在于 `order_wide` 和 `order_detail`，SQL 生成器无法确定从哪张表取数。

**解决方案**：
- Ontology 中 `exposed_fields` 按需声明，非必填
- 如果未定义，自动从 `primary_fact` 表查找
- Metric 可选 `fact_table` 显式指定

```yaml
ont.entity.order:
  exposed_fields:
    - name: ftotal_amount
      primary_source: table.ord.order_wide
      # 未定义时，自动从 primary_fact 表查找

metric.成交总金额:
  entity: ont.entity.order
  fact_table: table.ord.order_wide  # 可选
```

### 4.2 起始表选择逻辑（已解决）

**问题**：Metric 未显式指定表时，路径匹配无法执行。

**解决方案**：
- Metric 可选 `fact_table` 字段
- 未指定时，默认使用实体的 `primary_fact` 表

```yaml
metric.成交总金额:
  entity: ont.entity.order
  fact_table: table.ord.order_wide  # 可选
```

### 4.3 多路径冲突（已解决）

**问题**：当存在多条路径时，如何选择？

**解决方案**：
- 引入 `priority` 字段（数字越小优先级越高）
- MVP 阶段：强制每个实体对之间只有一条 `priority: 1` 的路径
- 如果多条路径 `priority` 相同，报错要求用户指定

```yaml
ont.entity.order:
  relationships:
    - target: ont.entity.user
      paths:
        - id: path_user_detail
          priority: 1                        # 首选路径
        - id: path_user_tags
          priority: 2                        # 备选路径
```

### 4.4 多事实表 JOIN（已明确边界）

**问题**：当前方案只讨论了星型模型，未处理多事实表 JOIN（星系模型）。

**解决方案**：
- **MVP 明确不支持多事实表 JOIN**
- 只支持：单事实表 + 多维度表（星型模型）
- 未来扩展：通过共享维度实体连接多个事实表

### 4.5 Ontology 字段维护负担（v3.1 新增解决）

**问题**：Ontology 中定义 `fields` 会导致维护负担，需要与 Table 保持同步。

**解决方案**：
- **`exposed_fields` 按需声明**：只定义需要跨表映射或需要设置语义类型的字段
- **自动回退策略**：未定义时，自动从 `primary_fact` 表查找
- **降低维护量**：90% 的常见场景不需要 Ontology 字段定义

```yaml
ont.entity.order:
  # 只定义需要特殊处理的字段
  exposed_fields:
    - name: ftotal_amount
      semantic_type: 金额
      primary_source: table.ord.order_wide
    # 其他字段自动从 primary_fact 表查找，无需定义
```

---

## 5. 维度字段的归属表解析（v3.1 新增）

### 5.1 主维度表（primary_dimension）

**问题**：`age_group` 实际存在哪张物理表？如果 user 实体有三张表，需要遍历所有表查找。

**解决方案**：
- 为每个实体指定一张主维度表（`primary_dimension`）
- 所有未明确来源的维度字段都从该表取
- 避免遍历所有表查找，路径唯一

```yaml
ont.entity.user:
  tables:
    - id: table.usr.user_detail
      role: primary_dimension    # 主维度属性表
    - id: table.usr.user_tags
      role: dimension
    - id: table.usr.user_region
      role: dimension
```

### 5.2 查询中的维度字段解析

```json
{
  "dimensions": [
    {
      "entity": "ont.entity.user",
      "field": "age_group",
      "source_table": "table.usr.user_detail"   // 可选：显式指定
    }
  ]
}
```

**解析逻辑**：
1. 如果指定了 `source_table`，直接使用
2. 如果未指定，从实体的 `primary_dimension` 表查找
3. 如果找不到，报错

---

## 6. 命名规范（v3.1 新增）

### 6.1 Ontology 中的字段命名

| 名称 | 说明 | 作用 |
|------|------|------|
| **`exposed_fields`** | 暴露字段 | 与物理字段做映射、提供业务语义 |
| **`semantic_type`** | 语义类型 | 业务语义类型（如金额、日期、枚举） |
| **`primary_source`** | 主来源表 | 该字段默认从哪张物理表取 |

**对比 Table 的 `fields`**：
- Table 的 `fields`：物理真实字段（如 `type: int`）
- Ontology 的 `exposed_fields`：业务暴露字段（如 `semantic_type: 金额`）

### 6.2 表角色（role）

| 角色 | 说明 | 用途 |
|------|------|------|
| **`primary_fact`** | 主事实表 | 默认取数表，Metric 未指定 fact_table 时使用 |
| **`fact`** | 备选事实表 | 其他事实表实现 |
| **`primary_dimension`** | 主维度表 | 默认维度属性来源表 |
| **`dimension`** | 维度表 | 其他维度属性来源表 |

---

## 7. 实施计划

### Phase 1: 核心模型重构（1 周）

**目标**：修改模型定义，支持新方案

**文件**：
- `src/models/ontology.py` — 添加 `tables`（带 role）、`exposed_fields`（按需声明）、`relationships`（带 priority）
- `src/models/table.py` — 添加 `entity` 字段
- `src/models/metric.py` — 添加 `entity`、`fact_table`、`measure`，移除 `table_id`、`join_tables`
- `src/models/rule.py` — 添加 `entity`、`applicable_tables`

### Phase 2: SQL 生成器升级（1 周）

**目标**：实现星型模型 JOIN 推导

**文件**：
- `src/services/sql_builder.py` — 新增或重构

**功能**：
1. 根据 Metric 的 `entity` 和 `fact_table` 确定主表
2. 根据 Query 的 `dimensions` 确定维度实体
3. 根据 `primary_dimension` 确定维度表
4. 在实体关系图中找最短路径
5. 生成 JOIN SQL

### Phase 3: 配置补全（3 天）

**目标**：为现有 Ontology 补充 `tables`、`exposed_fields`、`relationships`

**文件**：
- `config/ontologies/*.yml` — 补充新字段
- `config/metrics/*.yml` — 转换为新格式

**注意**：
- `exposed_fields` 按需声明，只定义需要跨表映射的字段
- 90% 的常见场景不需要定义 `exposed_fields`

### Phase 4: 数据迁移（3 天）

**目标**：将旧 Metric 转换为新格式

**工具**：
- `scripts/migrate_metrics.py` — 自动转换脚本

### Phase 5: 测试验证（3 天）

**目标**：验证 SQL 正确性

**测试场景**：
1. 单表查询（无 JOIN）
2. 单事实表 + 单维度表（LEFT JOIN）
3. 单事实表 + 多维度表（多表 JOIN）
4. 带过滤条件的 JOIN 查询
5. 带分组聚合的 JOIN 查询

---

## 8. 风险评估

| 风险 | 等级 | 说明 | 缓解措施 |
|------|------|------|----------|
| 模型变更范围大 | 中 | 涉及 Ontology/Table/Metric/Rule 四层模型 | 分阶段实施，先模型后配置 |
| 旧数据迁移复杂 | 中 | 现有 Metric 格式需转换 | 编写自动转换脚本，双模式共存 |
| 字段维护遗漏 | 低 | 物理表字段新增时，可能忘记同步 Ontology | `exposed_fields` 按需声明，非必填 |
| 路径推导性能 | 低 | 实体关系图查询可能有性能问题 | 缓存实体关系图，预计算最短路径 |
| 路径选择歧义 | 低 | 多条路径时可能选错 | 强制唯一 `priority: 1` 路径，否则报错 |

---

## 9. 附录

### 9.1 术语表

| 术语 | 定义 |
|------|------|
| **Entity** | 业务实体，如订单、用户、商品 |
| **Table** | 物理表，如 `table.ord.order_wide` |
| **Metric** | 指标，如 `metric.成交总金额` |
| **Rule** | 业务规则，如 `rule.ord.order_trade_success` |
| **Relationship** | 实体间关系，如订单 `placed_by` 用户 |
| **Path** | 实体关系的物理实现路径，包含 from_table、to_table、conditions |
| **Primary Fact Table** | 实体的主事实表，默认取数表 |
| **Primary Dimension Table** | 实体的主维度表，默认维度属性来源表 |
| **Exposed Fields** | Ontology 中暴露的字段，用于跨表映射和语义标注 |
| **Priority** | 路径优先级，数字越小优先级越高 |

### 9.2 参考文档

- `docs/three-layer-join-support-v3.md` — v3.0 方案
- `docs/three-layer-join-support-v2.md` — v2.0 方案
- `data/governance/domain-definitions.md` — Domain 定义
- `docs/standards/Ontology建模标准.md` — Ontology 建模标准

---

> 本方案基于 v3.0 的深入反思，核心变化是解决了 Ontology 字段维护负担问题，引入了按需声明 + 自动回退策略，以及主维度表（primary_dimension）机制。
