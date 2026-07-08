# 语义层 JOIN 关系重构方案（v4.0）

> 版本: v4.0
> 日期: 2026-07-06
> 状态: 设计稿（待评审）
> 前序版本: v1.0（已废弃）、v2.0（已反思）、v3.0（已完善）、v3.1（已优化）

---

## 变更记录

| 版本 | 日期 | 变更内容 |
|------|------|----------|
| v1.0 | 2026-07-06 | 初始方案：Table/Metric/Ontology 三层都定义 JOIN 关系 |
| v2.0 | 2026-07-06 | 重构方案：JOIN 关系收拢到 Ontology 一层，Metric 回归纯度量 |
| v3.0 | 2026-07-06 | 完善方案：解决 v2.0 的4个模糊地带 |
| v3.1 | 2026-07-06 | 优化方案：解决 Ontology 字段维护负担，引入按需声明 |
| **v4.0** | **2026-07-06** | **修正方案：解决语义散落、字段歧义、关系单向、context 黑洞四个问题** |

---

## 1. 核心设计原则

### 1.1 单一事实源（Single Source of Truth）

**关系只定义一次，在 Ontology 层。**

**语义只定义一次，在 Ontology 层。**

### 1.2 职责分离（Separation of Concerns）

| 层级 | 职责 | 不该做的事 |
|------|------|-----------|
| **Ontology** | 定义实体、实体间关系、字段语义 | 不定义物理类型 |
| **Table** | 定义物理表的元数据（名称、类型、分区） | 不定义语义、不定义关系 |
| **Metric** | 定义度量、聚合、过滤规则 | 不定义 JOIN |
| **Query** | 定义需要的指标和维度 | 不生成 SQL |
| **SQL Generator** | 根据实体关系图推导 JOIN 路径 | 不定义关系 |

### 1.3 按需声明（On-Demand Declaration）

**MVP 阶段不强制在 Ontology 中定义所有字段，采用按需声明 + 自动回退策略。**

- 若实体仅有一张 `primary_fact` 表，且字段能在该表中找到 → **直接使用该表字段**
- 若实体有多个来源表，且字段存在歧义时 → **必须显式指定来源，禁止静默选择**

---

## 2. 模型定义

### 2.1 Ontology 层（唯一语义源 + 唯一关系源）

```yaml
# ont.entity.order.yml
id: ont.entity.order
name: 订单实体
type: Entity

# 关键字段
key_fields:
  - forder_id

# 实体对应的物理表
tables:
  - id: table.ord.order_wide
    role: primary_fact
    description: "订单宽表"
  - id: table.eco.order_detail
    role: fact
    description: "电商订单详情表"
  - id: table.eco.order_scene
    role: dimension
    description: "订单场景表"

# 暴露字段（按需声明）
# 只定义需要跨表映射或需要设置语义类型的字段
exposed_fields:
  - name: forder_id
    semantic_type: 业务主键
    description: 订单唯一标识
    source_tables:
      - table.ord.order_wide
      - table.eco.order_detail
    primary_source: table.ord.order_wide

  - name: ftotal_amount
    semantic_type: 金额
    unit: 分
    description: 订单总金额
    source_tables:
      - table.ord.order_wide
      - table.eco.order_detail
    primary_source: table.ord.order_wide

  - name: fuid
    semantic_type: 外键引用
    description: 用户ID
    source_tables:
      - table.ord.order_wide
      - table.eco.order_detail
    primary_source: table.ord.order_wide

# 实体关系（唯一真相源）
relationships:
  - target: ont.entity.user
    relation_type: placed_by
    reverse_relation_type: "has_orders"    # 新增：反向关系名称
    is_bidirectional: true                  # 新增：标记可双向遍历
    paths:
      - id: path_order_user_detail
        from_table: table.ord.order_wide
        to_table: table.usr.user_detail
        conditions:
          - left_field: fuid
            right_field: fuid
            operator: "="
        priority: 1
        cost_hint:
          has_index: true
          selectivity: 0.8
    cardinality: N:1
    description: "订单由用户发起"

  - target: ont.entity.product_offering
    relation_type: uses_product
    reverse_relation_type: "used_by_orders"
    is_bidirectional: true
    paths:
      - id: path_order_product
        from_table: table.ord.order_wide
        to_table: table.eco.product_info
        conditions:
          - left_field: fproduct_id
            right_field: product_id
            operator: "="
        priority: 1
        cost_hint:
          has_index: true
          selectivity: 0.9
    cardinality: N:1
    description: "订单关联商品"
```

**设计要点**：

1. **`exposed_fields` 按需声明**：只定义需要跨表映射或需要设置语义类型的字段
2. **`source_tables` 可选**：如果不指定，自动从 `primary_fact` 表查找
3. **`reverse_relation_type`**：定义反向关系名称，支持双向遍历
4. **`is_bidirectional: true`**：标记关系可双向遍历
5. **`semantic_type` 只在 Ontology 中定义**：Table 层不再定义语义

### 2.2 Table 层（纯物理描述）

```yaml
# table.ord.order_wide.yml
id: table.ord.order_wide
name: 订单宽表
logical_name: 订单宽表
aliases:
  - 订单宽表
  - 订单明细

# 归属实体
entity: ont.entity.order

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

# 字段列表（纯物理信息，不含语义！）
fields:
  - name: forder_id
    type: string
    description: 订单ID
    # 注意：没有 semantic_type

  - name: fuid
    type: int
    description: 用户ID

  - name: fproduct_id
    type: string
    description: 商品ID

  - name: ftotal_amount
    type: bigint
    description: 订单总金额

  - name: forder_state
    type: int
    description: 订单状态

  - name: faccount_date
    type: date
    description: 成交日期

  - name: fis_test_order
    type: int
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
- ✅ **移除了 `semantic_type`**：所有语义只定义在 Ontology 层
- ✅ **纯物理信息**：只包含 `name`、`type`、`description`
- ✅ **新增了 `entity`**：表明这张表是哪个实体的物理实现

### 2.3 Metric 层（纯度量定义）

```yaml
# metric.成交总金额.yml
id: metric.成交总金额
name: 成交总金额
aliases:
  - 成交总金额
  - 成交额
description: 成功/成交订单金额汇总

# 归属实体
entity: ont.entity.order

# 事实表指定（可选）
fact_table: table.ord.order_wide

# 度量信息
measure:
  field: ftotal_amount
  aggregation: sum
  unit: 分
  data_type: bigint

# 业务过滤规则
rules:
  - rule.ord.order_trade_success
  - rule.ord.exclude_test_order

# 业务上下文
business_context: general_order
runtime_scope_source: data/governance/runtime-scope-contract.md

# 元数据
version: 1.0.0
status: active
created_at: '2026-07-03T00:00:00Z'
updated_at: '2026-07-03T00:00:00Z'
```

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
      "field": "age_group"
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

---

## 3. SQL 生成逻辑

### 3.1 字段解析策略（新增：歧义保护机制）

```python
def resolve_field(entity, field_name, source_table=None):
    """
    解析字段所属表
    
    策略：
    1. 如果显式指定了 source_table，直接使用
    2. 检查 Ontology 的 exposed_fields
    3. 自动回退：从 primary_fact 表查找
    4. 歧义保护：如果字段在多个表中存在，报错
    """
    # 1. 如果显式指定了 source_table，直接使用
    if source_table:
        return source_table
    
    # 2. 检查 Ontology 的 exposed_fields
    exposed = entity.get_exposed_field(field_name)
    if exposed and exposed.primary_source:
        return exposed.primary_source
    
    # 3. 收集所有包含该字段的表
    matching_tables = []
    for table in entity.get_tables():
        if table.has_field(field_name):
            matching_tables.append(table)
    
    # 4. 歧义保护：如果字段在多个表中存在，报错
    if len(matching_tables) > 1:
        table_names = [t.id for t in matching_tables]
        raise AmbiguousFieldError(
            f"字段 {field_name} 在实体 {entity.id} 的多张表中存在，"
            f"无法确定来源。请通过以下方式显式指定：\n"
            f"1. 在 Ontology 的 exposed_fields 中定义\n"
            f"2. 在 Query 中指定 source_table\n"
            f"匹配的表: {table_names}"
        )
    
    # 5. 如果只有一个表包含该字段，直接返回
    if len(matching_tables) == 1:
        return matching_tables[0].id
    
    # 6. 找不到字段，报错
    raise FieldNotFoundError(f"字段 {field_name} 在实体 {entity.id} 中未找到")
```

### 3.2 路径选择算法（新增：双向遍历支持）

```python
def select_join_path(from_entity, to_entity, fact_table, context):
    """
    选择最优的 JOIN 路径
    
    支持双向遍历：
    - 正向：from_entity → to_entity
    - 反向：to_entity → from_entity（如果 is_bidirectional: true）
    """
    # 1. 尝试正向查找
    paths = from_entity.get_relationships(to_entity)
    
    # 2. 如果正向找不到，尝试反向查找
    if not paths:
        reverse_paths = to_entity.get_relationships(from_entity)
        if reverse_paths and reverse_paths[0].is_bidirectional:
            # 反转 JOIN 条件
            paths = reverse_paths
            is_reversed = True
        else:
            raise NoJoinPathError(f"无法从 {from_entity} 到达 {to_entity}")
    else:
        is_reversed = False
    
    # 3. 过滤：匹配 fact_table
    candidates = [p for p in paths if p.from_table == fact_table]
    
    # 4. 排序：按 priority 升序
    candidates.sort(key=lambda p: p.priority)
    
    # 5. 校验：多条路径 priority 相同，报错
    if len(candidates) > 1 and candidates[0].priority == candidates[1].priority:
        raise AmbiguousJoinPathError(f"存在多条优先级相同的路径")
    
    return candidates[0], is_reversed
```

### 3.3 双向 JOIN 生成

**查询**：按用户年龄段计算成交金额

**推导**：
1. 指标：`metric.成交总金额` → `entity: ont.entity.order`
2. 维度：`age_group` → `entity: ont.entity.user`
3. 关系：`ont.entity.order` → `ont.entity.user`（通过 `placed_by`）
4. 由于查询是从 user 维度出发，需要反向遍历关系

**生成的 SQL**：

```sql
SELECT 
    u.age_group AS 年龄段,
    SUM(o.ftotal_amount) AS 成交总金额
FROM dp_fk_mart.fkfx_user_detail u             -- 维度表（从 user 实体出发）
LEFT JOIN dp_fk_mart.fkfx_order_detail o       -- 事实表（通过反向关系）
    ON u.fuid = o.fuid                          -- JOIN 条件（反转）
WHERE o.faccount_date = '2026-07-05'
  AND o.forder_state >= 360
  AND o.fis_test_order = 0
GROUP BY u.age_group
```

---

## 4. 已解决的 5 个关键问题

### 4.1 语义散落问题（v4.0 新增解决）

**问题**：Table 层定义了 `semantic_type`，导致语义散落在两个地方。

**解决方案**：
- **从 Table 层彻底移除 `semantic_type`**
- **所有语义只定义在 Ontology 的 `exposed_fields` 中**

```yaml
# Table 层（纯物理）
table.ord.order_wide:
  fields:
    - name: forder_id
      type: string
      # 没有 semantic_type

# Ontology 层（唯一语义源）
ont.entity.order:
  exposed_fields:
    - name: forder_id
      semantic_type: 业务主键
```

### 4.2 字段歧义问题（v4.0 新增解决）

**问题**：自动回退时，如果字段在多个表中存在，会静默选错。

**解决方案**：
- **歧义保护机制**：如果字段在多个表中存在，**必须报错**
- **强制显式指定**：通过 `exposed_fields` 或 `source_table` 指定来源

```python
# 歧义保护
def resolve_field(entity, field_name):
    matching_tables = find_tables_with_field(entity, field_name)
    if len(matching_tables) > 1:
        raise AmbiguousFieldError(f"字段 {field_name} 在多张表中存在，请显式指定")
```

### 4.3 关系单向问题（v4.0 新增解决）

**问题**：当前关系是单向的，无法支持“以维度看指标”。

**解决方案**：
- **增加 `is_bidirectional: true`** 标记
- **支持反向遍历**：从维度实体出发，反向 JOIN 事实实体
- **自动反转 JOIN 条件**

```yaml
ont.entity.order:
  relationships:
    - target: ont.entity.user
      relation_type: placed_by
      reverse_relation_type: "has_orders"
      is_bidirectional: true    # 支持双向遍历
```

### 4.4 多事实表 JOIN（已明确边界）

**问题**：当前方案只讨论了星型模型，未处理多事实表 JOIN（星系模型）。

**解决方案**：
- **MVP 明确不支持多事实表 JOIN**
- 只支持：单事实表 + 多维度表（星型模型）
- 未来扩展：通过共享维度实体连接多个事实表

### 4.5 required_context 黑洞问题（v4.0 新增解决）

**问题**：`required_context` 机制未定义，会导致推导不可预测。

**解决方案**：
- **MVP 阶段完全禁用 `required_context`**
- **只使用 `priority` 做唯一首选路径**
- **多路径需求留待后续解决**

```yaml
# v4.0: 移除 required_context，只使用 priority
ont.entity.order:
  relationships:
    - target: ont.entity.user
      paths:
        - id: path_order_user_detail
          priority: 1
          # 没有 required_context
```

---

## 5. 实施计划

### Phase 1: 模型修正（3 天）

**目标**：修正模型定义

**文件**：
- `src/models/table.py` — **移除 `semantic_type`**
- `src/models/ontology.py` — 添加 `exposed_fields`、`reverse_relation_type`、`is_bidirectional`
- `src/models/metric.py` — 保持现有定义

### Phase 2: 配置修正（3 天）

**目标**：修正现有配置

**文件**：
- `config/tables/*.yml` — **移除所有 `semantic_type`**
- `config/ontologies/*.yml` — 添加 `exposed_fields`（按需）、`reverse_relation_type`、`is_bidirectional`

### Phase 3: SQL 生成器升级（5 天）

**目标**：支持双向遍历和歧义保护

**文件**：
- `src/services/sql_builder.py` — 新增或重构

**功能**：
1. 支持反向关系遍历
2. 自动反转 JOIN 条件
3. 字段歧义保护（多表同名字段时报错）

### Phase 4: 测试验证（3 天）

**目标**：验证双向 JOIN 和歧义保护

**测试场景**：
1. 正向 JOIN（事实表 → 维度表）
2. 反向 JOIN（维度表 → 事实表）
3. 字段歧义保护（多表同名字段时报错）
4. 单事实表 + 多维度表

---

## 6. 风险评估

| 风险 | 等级 | 说明 | 缓解措施 |
|------|------|------|----------|
| 语义迁移 | 中 | 从 Table 移除 semantic_type 可能影响现有系统 | 双模式共存，逐步迁移 |
| 字段歧义 | 低 | 多表同名字段时会报错 | 通过 exposed_fields 显式指定 |
| 反向 JOIN | 低 | 反向遍历时 JOIN 条件反转可能出错 | 严格的单元测试覆盖 |
| 旧数据兼容 | 低 | 现有 Metric 格式需转换 | 自动转换脚本 |

---

## 7. 附录

### 7.1 术语表

| 术语 | 定义 |
|------|------|
| **Entity** | 业务实体 |
| **Table** | 物理表（纯物理信息，不含语义） |
| **Metric** | 指标（纯度量定义） |
| **Ontology** | 唯一语义源 + 唯一关系源 |
| **exposed_fields** | Ontology 中暴露的字段（语义 + 映射） |
| **semantic_type** | 语义类型（只在 Ontology 中定义） |
| **is_bidirectional** | 关系是否可双向遍历 |
| **reverse_relation_type** | 反向关系名称 |

### 7.2 关键变化对比

| 方面 | v3.1 | v4.0 |
|------|------|------|
| **semantic_type** | Table 和 Ontology 都有 | **只在 Ontology** |
| **字段歧义** | 自动回退，可能静默选错 | **多表同名字段时报错** |
| **关系方向** | 单向 | **支持双向遍历** |
| **required_context** | 存在但未定义 | **MVP 禁用** |

---

> 本方案基于 v3.1 的深入反思，核心变化是解决了语义散落、字段歧义、关系单向三个问题，确保模型语义清晰、查询结果可信。
