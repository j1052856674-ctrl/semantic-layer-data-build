# 语义层 JOIN 关系重构方案（v4.1）

> 版本: v4.1
> 日期: 2026-07-06
> 状态: 设计稿（待评审）
> 前序版本: v1.0（已废弃）、v2.0（已反思）、v3.0（已完善）、v3.1（已优化）、v4.0（已修正）

---

## 变更记录

| 版本 | 日期 | 变更内容 |
|------|------|----------|
| v1.0 | 2026-07-06 | 初始方案：Table/Metric/Ontology 三层都定义 JOIN 关系 |
| v2.0 | 2026-07-06 | 重构方案：JOIN 关系收拢到 Ontology 一层，Metric 回归纯度量 |
| v3.0 | 2026-07-06 | 完善方案：解决 v2.0 的4个模糊地带 |
| v3.1 | 2026-07-06 | 优化方案：解决 Ontology 字段维护负担，引入按需声明 |
| v4.0 | 2026-07-06 | 修正方案：解决语义散落、字段歧义、关系单向、context 黑洞 |
| **v4.1** | **2026-07-06** | **修正方案：删除双向关系，修正路径算法，增加循环检测** |

---

## 1. 核心设计原则

### 1.1 单一事实源（Single Source of Truth）

**关系只定义一次，在 Ontology 层。**

**语义只定义一次，在 Ontology 层。**

### 1.2 指标驱动（Metric-Driven）

**SQL 生成始终以指标实体的主表为起点。**

- 主实体由查询中的第一个指标确定（如 `metric.成交总金额` → `ont.entity.order`）
- 维度实体都是从主实体出发去关联的
- 不需要反向遍历，正向关系即可满足所有需求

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
exposed_fields:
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

# 实体关系（单向，以指标实体为起点）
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
        cost_hint:
          has_index: true
          selectivity: 0.8
    cardinality: N:1
    description: "订单由用户发起"

  - target: ont.entity.product_offering
    relation_type: uses_product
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

1. **关系单向定义**：从指标实体（order）指向维度实体（user），不定义反向
2. **SQL 生成时从主实体出发**：`FROM order LEFT JOIN user`，无需反向
3. **exposed_fields 按需声明**：只定义需要跨表映射或需要设置语义类型的字段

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

### 3.1 字段解析策略（歧义保护机制）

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

### 3.2 路径选择算法（单向，以指标实体为起点）

```python
def select_join_path(from_entity, to_entity, fact_table):
    """
    选择最优的 JOIN 路径（单向，从指标实体出发）
    
    Args:
        from_entity: 指标实体（如 ont.entity.order）
        to_entity: 维度实体（如 ont.entity.user）
        fact_table: 事实表（如 table.ord.order_wide）
    
    Returns:
        最优路径
    """
    # 1. 从指标实体的关系中找到目标实体
    paths = from_entity.get_relationships(to_entity)
    
    if not paths:
        raise NoJoinPathError(
            f"实体 {from_entity.id} 到 {to_entity.id} 不存在关系路径，"
            f"请在 Ontology 中定义关系。"
        )
    
    # 2. 过滤：匹配 fact_table
    candidates = [p for p in paths if p.from_table == fact_table]
    
    # 3. 如果未找到匹配的路径，报错
    if not candidates:
        raise MissingPathError(
            f"实体 {from_entity.id} 到 {to_entity.id} 的关系中，"
            f"不存在 from_table 为 {fact_table} 的路径。"
            f"请在 Ontology 中补充路径定义。"
        )
    
    # 4. 排序：按 priority 升序
    candidates.sort(key=lambda p: p.priority)
    
    # 5. 校验：多条路径 priority 相同，报错
    if len(candidates) > 1 and candidates[0].priority == candidates[1].priority:
        raise AmbiguousJoinPathError(
            f"实体 {from_entity.id} 到 {to_entity.id} 的关系中，"
            f"存在多条优先级相同的路径，请明确指定。"
        )
    
    return candidates[0]
```

### 3.3 循环检测（新增）

```python
def build_join_tree(from_entity, dimensions, visited_entities=None):
    """
    构建 JOIN 树，检测循环依赖
    
    Args:
        from_entity: 主实体（指标实体）
        dimensions: 维度实体列表
        visited_entities: 已访问的实体集合（用于检测循环）
    
    Returns:
        JOIN 树
    """
    if visited_entities is None:
        visited_entities = set()
    
    # 1. 检查循环依赖
    if from_entity.id in visited_entities:
        raise CircularJoinError(
            f"检测到循环依赖：实体 {from_entity.id} 被重复 JOIN。"
            f"请检查 Ontology 关系定义。"
        )
    
    visited_entities.add(from_entity.id)
    
    # 2. 递归构建 JOIN 树
    join_tree = []
    for dim in dimensions:
        # 从主实体出发，找到维度实体的路径
        path = select_join_path(from_entity, dim.entity, fact_table)
        join_tree.append(path)
    
    return join_tree
```

### 3.4 完整 SQL 生成流程

```python
def generate_sql(query):
    """
    生成 SQL（指标驱动，单向遍历）
    """
    # 1. 确定主实体（由第一个指标确定）
    main_metric = query.metrics[0]
    main_entity = main_metric.entity
    
    # 2. 确定事实表
    fact_table = main_metric.fact_table or main_entity.get_primary_fact_table()
    
    # 3. 收集维度实体
    dim_entities = [d.entity for d in query.dimensions]
    
    # 4. 检测循环依赖
    visited = set()
    join_paths = []
    
    for dim_entity in dim_entities:
        # 检查循环
        if dim_entity.id in visited:
            raise CircularJoinError(f"检测到循环依赖：{dim_entity.id}")
        
        # 选择路径
        path = select_join_path(main_entity, dim_entity, fact_table)
        join_paths.append(path)
        
        visited.add(dim_entity.id)
    
    # 5. 生成 SQL
    sql = build_sql(main_entity, fact_table, join_paths, query)
    
    return sql
```

---

## 4. 已解决的问题

### 4.1 双向关系问题（v4.1 已删除）

**问题**：v4.0 引入了 `is_bidirectional` 和反向遍历逻辑，但指标驱动的 SQL 生成中完全不需要。

**解决方案**：
- **删除 `is_bidirectional` 和 `reverse_relation_type`**
- **SQL 生成始终以指标实体的主表为起点**
- **维度实体都是从主实体出发去关联的**

```yaml
# v4.1: 单向关系
ont.entity.order:
  relationships:
    - target: ont.entity.user
      relation_type: placed_by
      # 没有 is_bidirectional
      # 没有 reverse_relation_type
```

### 4.2 路径过滤逻辑问题（v4.1 已修正）

**问题**：v4.0 反向遍历时，`fact_table` 和 `from_table` 不匹配，导致路径被过滤。

**解决方案**：
- **删除反向遍历逻辑**
- **只保留正向匹配**：`path.from_table == fact_table`
- **指标实体始终是路径的起点**

```python
# v4.1: 只保留正向匹配
candidates = [p for p in paths if p.from_table == fact_table]
```

### 4.3 循环 JOIN 检测（v4.1 已新增）

**问题**：实体关系图存在环时，多维度查询会陷入无限循环。

**解决方案**：
- **增加已访问实体集合**
- **检测到循环时立即报错**

```python
visited = set()
for dim_entity in dim_entities:
    if dim_entity.id in visited:
        raise CircularJoinError(f"检测到循环依赖：{dim_entity.id}")
    visited.add(dim_entity.id)
```

### 4.4 缺失路径报错（v4.1 已新增）

**问题**：当指标不指定 `fact_table` 时，若针对主表的路径缺失，系统静默失败。

**解决方案**：
- **明确报错**：提示建模人员补充路径定义

```python
if not candidates:
    raise MissingPathError(
        f"实体 {from_entity.id} 到 {to_entity.id} 的关系中，"
        f"不存在 from_table 为 {fact_table} 的路径。"
        f"请在 Ontology 中补充路径定义。"
    )
```

---

## 5. 实施计划

### Phase 1: 模型修正（2 天）

**目标**：删除双向关系，修正路径算法

**文件**：
- `src/models/ontology.py` — **删除 `is_bidirectional`、`reverse_relation_type`**
- `src/models/table.py` — 保持现有定义
- `src/models/metric.py` — 保持现有定义

### Phase 2: SQL 生成器修正（3 天）

**目标**：修正路径选择算法，增加循环检测

**文件**：
- `src/services/sql_builder.py` — 修正路径选择算法

**功能**：
1. 删除反向遍历逻辑
2. 修正路径过滤逻辑（`path.from_table == fact_table`）
3. 增加循环依赖检测
4. 增加缺失路径明确报错

### Phase 3: 配置修正（2 天）

**目标**：删除配置中的双向关系字段

**文件**：
- `config/ontologies/*.yml` — **删除 `is_bidirectional`、`reverse_relation_type`**

### Phase 4: 测试验证（3 天）

**目标**：验证路径选择和循环检测

**测试场景**：
1. 正向 JOIN（指标实体 → 维度实体）
2. 多维度 JOIN（指标实体 → 多个维度实体）
3. 循环依赖检测（实体关系图存在环时报错）
4. 缺失路径检测（路径不存在时报错）

---

## 6. 风险评估

| 风险 | 等级 | 说明 | 缓解措施 |
|------|------|------|----------|
| 模型变更 | 低 | 删除双向关系字段 | 配置文件中同步删除 |
| 路径过滤 | 低 | 修正路径过滤逻辑 | 单元测试覆盖 |
| 循环检测 | 低 | 增加循环依赖检测 | 单元测试覆盖 |
| 旧数据兼容 | 低 | 现有配置需同步修正 | 自动转换脚本 |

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
| **primary_fact** | 主事实表 |
| **dimension** | 维度表 |
| **fact_table** | 事实表（Metric 中指定） |

### 7.2 关键变化对比

| 方面 | v4.0 | v4.1 |
|------|------|------|
| **双向关系** | 支持 `is_bidirectional` | **删除双向关系，只保留单向** |
| **路径过滤** | 正向 + 反向 | **只保留正向** |
| **循环检测** | 无 | **增加循环依赖检测** |
| **缺失路径** | 静默失败 | **明确报错** |

---

> 本方案基于 v4.0 的深入反思，核心变化是删除了双向关系机制，回归单向关系定义，确保模型简洁、正确、可落地。
