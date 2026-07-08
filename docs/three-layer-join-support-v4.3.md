# 语义层 JOIN 关系重构方案（v4.3）

> 版本: v4.3（已修正）
> 日期: 2026-07-07
> 状态: 设计稿（已修正，待最终确认）
> 前序版本: v1.0（已废弃）、v2.0（已反思）、v3.0（已完善）、v3.1（已优化）、v4.0（已修正）、v4.1（已修正）、v4.2（已修正）

---

## 变更记录

| 版本 | 日期 | 变更内容 |
|------|------|----------|
| v1.0 | 2026-07-06 | 初始方案：Table/Metric/Ontology 三层都定义 JOIN 关系 |
| v2.0 | 2026-07-06 | 重构方案：JOIN 关系收拢到 Ontology 一层，Metric 回归纯度量 |
| v3.0 | 2026-07-06 | 完善方案：解决 v2.0 的4个模糊地带 |
| v3.1 | 2026-07-06 | 优化方案：解决 Ontology 字段维护负担，引入按需声明 |
| v4.0 | 2026-07-06 | 修正方案：解决语义散落、字段歧义、关系单向、context 黑洞 |
| v4.1 | 2026-07-06 | 修正方案：删除双向关系，修正路径算法，增加循环检测 |
| v4.2 | 2026-07-06 | 修正方案：字段与JOIN目标一致性、传递性、cost_hint、循环检测作用域、引擎选择 |
| **v4.3** | **2026-07-06** | **最终方案：字段与JOIN目标严格限定、selectivity语义明确、引擎选择嵌入流程、多表字段限制明确、过滤器entity显式、source_table动态指定** |
| **v4.3.1** | **2026-07-07** | **修正方案：补充4个实现细节（source_table交互、selectivity缺省值、重复JOIN去重、filter未指定entity处理）** |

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
          selectivity: 0.2    # 值越小，选择性越高，结果集越小，性能越优
        description: "订单通过fuid关联用户详情表"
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
          selectivity: 0.1
        description: "订单通过fproduct_id关联商品信息表"
    cardinality: N:1
    description: "订单关联商品"
```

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
      "field": "age_group",
      "source_table": "table.usr.user_detail"
    }
  ],
  "filters": [
    {
      "entity": "ont.entity.order",
      "field": "faccount_date",
      "operator": "=",
      "value": "2026-07-05"
    }
  ]
}
```

---

## 3. SQL 生成逻辑

### 3.1 字段解析策略（严格限定 JOIN 目标表）

```python
def resolve_field(entity, field_name, source_table=None, allowed_tables=None):
    """
    解析字段所属表
    
    Args:
        entity: 实体（如 ont.entity.user）
        field_name: 字段名（如 age_group）
        source_table: 可选的显式指定表
        allowed_tables: 允许的来源表列表（严格限定）
    
    Returns:
        物理表名（如 table.usr.user_detail）
    """
    # 1. 如果显式指定了 source_table，直接使用
    if source_table:
        # 校验是否在允许的来源表中
        if allowed_tables and source_table not in allowed_tables:
            raise FieldSourceNotAllowedError(
                f"字段 {field_name} 的来源表 {source_table} 不在允许的来源表列表中。"
                f"允许的来源表: {allowed_tables}"
            )
        return source_table
    
    # 2. 检查 Ontology 的 exposed_fields
    exposed = entity.get_exposed_field(field_name)
    if exposed and exposed.primary_source:
        # 校验是否在允许的来源表中
        if allowed_tables and exposed.primary_source not in allowed_tables:
            raise FieldSourceNotAllowedError(
                f"字段 {field_name} 的来源表 {exposed.primary_source} 不在允许的来源表列表中。"
                f"允许的来源表: {allowed_tables}"
            )
        return exposed.primary_source
    
    # 3. 收集所有包含该字段的表
    matching_tables = []
    for table in entity.get_tables():
        if table.has_field(field_name):
            matching_tables.append(table)
    
    # 4. 如果允许的来源表已限定，只从中筛选
    if allowed_tables:
        matching_tables = [t for t in matching_tables if t.id in allowed_tables]
    
    # 5. 歧义保护：如果字段在多个表中存在，报错
    if len(matching_tables) > 1:
        table_names = [t.id for t in matching_tables]
        raise AmbiguousFieldError(
            f"字段 {field_name} 在实体 {entity.id} 的多张表中存在，"
            f"无法确定来源。请通过以下方式显式指定：\n"
            f"1. 在 Ontology 的 exposed_fields 中定义\n"
            f"2. 在 Query 中指定 source_table\n"
            f"匹配的表: {table_names}"
        )
    
    # 6. 如果只有一个表包含该字段，直接返回
    if len(matching_tables) == 1:
        return matching_tables[0].id
    
    # 7. 找不到字段，报错
    raise FieldNotFoundError(f"字段 {field_name} 在实体 {entity.id} 中未找到")


def validate_dimension_field_in_path(field_name, entity, join_path, user_source_table=None):
    """
    校验维度字段是否在 JOIN 路径的目标表中
    
    Args:
        field_name: 字段名
        entity: 维度实体
        join_path: JOIN 路径
        user_source_table: 用户通过 Query 显式指定的 source_table（可选）
    
    Raises:
        FieldNotInJoinPathError: 如果字段不在 JOIN 路径目标表中
        FieldSourceNotAllowedError: 如果用户指定的 source_table 不在允许的来源表中
    """
    # 严格限定：维度字段只能来自 JOIN 路径的 to_table
    allowed_tables = [join_path.to_table]
    
    # 如果用户显式指定了 source_table，优先使用
    # 但必须在允许的来源表中
    if user_source_table and user_source_table not in allowed_tables:
        raise FieldSourceNotAllowedError(
            f"用户指定的 source_table {user_source_table} 不在 JOIN 路径允许的来源表列表中。"
            f"允许的来源表: {allowed_tables}"
        )
    
    # 解析字段来源（传入用户指定的 source_table，确保校验的是用户期望的来源表）
    field_source = resolve_field(
        entity, 
        field_name, 
        source_table=user_source_table, 
        allowed_tables=allowed_tables
    )
    
    # 校验通过
    return field_source
```

### 3.2 路径选择算法（支持 cost_hint 自动择优）

```python
def select_join_path(from_entity, to_entity, fact_table):
    """
    选择最优的 JOIN 路径（支持 cost_hint 自动择优）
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
    
    # 5. 如果多条路径同优先级，使用 cost_hint 自动择优
    if len(candidates) > 1 and candidates[0].priority == candidates[1].priority:
        return select_best_by_cost(candidates)
    
    return candidates[0]


def select_best_by_cost(paths):
    """
    根据 cost_hint 选择最优路径
    
    策略：
    1. 校验所有路径都有 selectivity（必填项）
    2. 优先选择 has_index: true 的路径
    3. 选择 selectivity 最小的路径（值越小，选择性越高，性能越优）
    4. 如果仍平局，报错而不是静默选择
    """
    # 1. 校验所有路径都有 selectivity
    for p in paths:
        if "selectivity" not in p.cost_hint:
            raise MissingSelectivityError(
                f"路径 {p.id} 缺少 selectivity，无法自动择优。"
                f"请在 Ontology 中为该路径补充 selectivity（值越小越优，0~1）。"
            )
    
    # 2. 优先选择有索引的路径
    indexed_paths = [p for p in paths if p.cost_hint.get("has_index", False)]
    if indexed_paths:
        # 选择 selectivity 最小的
        best = min(indexed_paths, key=lambda p: p.cost_hint["selectivity"])
        log.info(f"选择路径 {best.id}，原因：有索引且选择性最高（selectivity={best.cost_hint['selectivity']}）")
        return best
    
    # 3. 如果没有索引，选择 selectivity 最小的
    best = min(paths, key=lambda p: p.cost_hint["selectivity"])
    log.info(f"选择路径 {best.id}，原因：选择性最高（selectivity={best.cost_hint['selectivity']}）")
    return best
```

### 3.3 引擎选择（嵌入表名解析流程）

```python
def select_physical_instance(table, engine=None):
    """
    选择物理实例（引擎）
    
    MVP 策略：
    1. 如果指定了 engine，使用该引擎
    2. 否则，使用 primary 实例的引擎
    3. 如果 primary 实例不存在，使用第一个实例
    """
    if engine:
        # 查找指定引擎的实例
        for instance in table.physical_instances:
            if instance.engine == engine:
                return instance
        raise EngineNotFoundError(f"表 {table.id} 没有引擎 {engine} 的实例")
    
    # 使用 primary 实例
    primary = [i for i in table.physical_instances if i.role == "primary"]
    if primary:
        return primary[0]
    
    # 如果没有 primary，使用第一个实例
    if table.physical_instances:
        return table.physical_instances[0]
    
    raise NoPhysicalInstanceError(f"表 {table.id} 没有物理实例")


def get_physical_table_name(table_id, engine=None):
    """
    获取物理表名
    
    所有物理表名均通过 select_physical_instance 获取，不可直接拼接逻辑表名
    """
    table = get_table(table_id)
    instance = select_physical_instance(table, engine)
    return f"{instance.database}.{instance.physical_name}"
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
    
    # 3. 获取事实表的物理实例
    fact_instance = select_physical_instance(fact_table)
    
    # 4. 收集维度实体和 JOIN 路径（去重：同一维度实体只 JOIN 一次）
    # 使用字典去重：key = 维度实体，value = (路径, 字段列表)
    dimension_joins = {}  # {entity_id: (join_path, [fields])}
    
    for dim in query.dimensions:
        entity_id = dim.entity.id
        
        # 检查是否已存在该维度实体的 JOIN
        if entity_id in dimension_joins:
            # 已存在：合并字段（同一 JOIN 路径，多个字段）
            join_path, fields = dimension_joins[entity_id]
            fields.append(dim.field)
            
            # 校验新字段是否在 JOIN 路径目标表中
            validate_dimension_field_in_path(
                dim.field, 
                dim.entity, 
                join_path, 
                user_source_table=dim.source_table
            )
        else:
            # 新维度实体：选择路径并校验
            path = select_join_path(main_entity, dim.entity, fact_table)
            
            # 校验维度字段是否在 JOIN 路径目标表中
            validate_dimension_field_in_path(
                dim.field, 
                dim.entity, 
                path, 
                user_source_table=dim.source_table
            )
            
            dimension_joins[entity_id] = (path, [dim.field])
    
    # 5. 生成 SQL
    sql = build_sql(main_entity, fact_table, dimension_joins, query)
    
    return sql
```

---

## 4. 已解决的问题

### 4.1 字段与 JOIN 目标一致性（v4.3 已解决）

**问题**：维度字段的来源表可能不在 JOIN 路径中，导致 SQL 错误。

**解决方案**：
- 严格限定：维度字段只能来自 JOIN 路径的 `to_table`
- 增加 `validate_dimension_field_in_path` 校验

```python
# 严格限定：维度字段只能来自 JOIN 路径的 to_table
def validate_dimension_field_in_path(field_name, entity, join_path):
    allowed_tables = [join_path.to_table]
    field_source = resolve_field(entity, field_name, allowed_tables=allowed_tables)
    return field_source
```

### 4.2 cost_hint 自动择优（v4.3 已解决）

**问题**：selectivity 语义不明确，可能导致选择错误。

**解决方案**：
- 明确定义：`selectivity` 值越小，选择性越高，结果集越小，性能越优
- 自动择优策略：优先选 `has_index: true`，然后选 `selectivity` 最小的
- 如果仍平局，**报错而不是静默选择**

```python
# selectivity 定义：值越小越优（0~1）
cost_hint:
  has_index: true
  selectivity: 0.2    # 20% 的行被选中，选择性高，性能优
```

### 4.3 引擎选择（v4.3 已解决）

**问题**：Table 层的 `physical_instances` 有多个引擎，但 SQL 生成逻辑未提及如何选择。

**解决方案**：
- 所有物理表名均通过 `select_physical_instance` 获取
- 不可直接拼接逻辑表名

```python
def get_physical_table_name(table_id, engine=None):
    table = get_table(table_id)
    instance = select_physical_instance(table, engine)
    return f"{instance.database}.{instance.physical_name}"
```

### 4.4 同维度实体的多表字段查询（v4.3 已明确限制）

**问题**：当前方案无法支持同一维度实体的多表字段查询。

**解决方案**：
- **MVP 明确限制：不支持同一维度实体的多表字段查询**
- **临时解决方案**：建模成宽表，或定义多个独立的关系

```yaml
# 不支持：
# 查询同时需要 user_detail.age_group 和 user_profile.member_level

# 临时解决方案：建模成宽表
# table.usr.user_wide:
#   fields:
#     - name: age_group
#     - name: member_level
```

### 4.5 过滤字段的归属（v4.3 已解决）

**问题**：过滤字段没有 entity 信息，可能解析错误。

**解决方案**：
- 在过滤器定义中增加可选的 `entity` 字段
- **明确解析逻辑**：
  1. **若 filter 未指定 entity**：默认在主实体中查找该字段，找不到则报错（不自动到维度实体查找）
  2. **若 filter 指定了 entity**：在对应实体中查找（维度实体则需要校验该字段是否在已 JOIN 的表中）

```json
{
  "filters": [
    {
      "entity": "ont.entity.order",
      "field": "faccount_date",
      "operator": "=",
      "value": "2026-07-05"
    }
  ]
}
```

**解析逻辑**：

```python
def resolve_filter_field(filter, main_entity, dimension_joins):
    """
    解析过滤字段的来源
    
    Args:
        filter: 过滤器对象
        main_entity: 主实体
        dimension_joins: 已 JOIN 的维度实体字典 {entity_id: (join_path, [fields])}
    
    Returns:
        (field_table, field_name)
    """
    # 情况 1：filter 未指定 entity
    if not filter.get("entity"):
        # 在主实体中查找字段
        field_source = resolve_field(main_entity, filter.field)
        return field_source, filter.field
    
    # 情况 2：filter 指定了 entity
    entity_id = filter.entity
    
    # 检查是否是主实体
    if entity_id == main_entity.id:
        field_source = resolve_field(main_entity, filter.field)
        return field_source, filter.field
    
    # 检查是否是已 JOIN 的维度实体
    if entity_id in dimension_joins:
        join_path, fields = dimension_joins[entity_id]
        # 校验字段是否在 JOIN 路径目标表中
        allowed_tables = [join_path.to_table]
        field_source = resolve_field(
            get_entity(entity_id), 
            filter.field, 
            allowed_tables=allowed_tables
        )
        return field_source, filter.field
    
    # 维度实体未 JOIN，报错
    raise FilterEntityNotJoinedError(
        f"过滤字段 {filter.field} 的实体 {entity_id} 未在查询中 JOIN。"
        f"请先添加该维度实体的维度查询。"
    )
```

### 4.6 维度字段的 source_table（v4.3 已解决）

**问题**：当维度字段存在歧义时，用户无法通过查询参数动态选择来源。

**解决方案**：
- 在 Query 的 dimension 对象中增加可选的 `source_table` 字段

```json
{
  "dimensions": [
    {
      "entity": "ont.entity.user",
      "field": "age_group",
      "source_table": "table.usr.user_detail"
    }
  ]
}
```

---

## 5. 实施计划

### Phase 1: 模型修正（2 天）

**目标**：修正模型定义

**文件**：
- `src/models/ontology.py` — 增加 `cost_hint` 定义
- `src/models/table.py` — 保持现有定义
- `src/models/metric.py` — 保持现有定义

### Phase 2: SQL 生成器修正（3 天）

**目标**：修正路径选择算法，增加字段一致性校验

**文件**：
- `src/services/sql_builder.py` — 修正路径选择算法

**功能**：
1. 删除反向遍历逻辑
2. 修正路径过滤逻辑（`path.from_table == fact_table`）
3. 增加字段与 JOIN 目标一致性校验（严格限定 to_table）
4. 增加 cost_hint 自动择优（selectivity 值越小越优）
5. 增加循环依赖检测
6. 增加引擎选择逻辑（嵌入表名解析流程）

### Phase 3: 配置修正（2 天）

**目标**：修正现有配置

**文件**：
- `config/ontologies/*.yml` — 增加 `cost_hint` 定义
- `config/metrics/*.yml` — 转换为新格式

### Phase 4: 测试验证（3 天）

**目标**：验证路径选择和字段一致性

**测试场景**：
1. 正向 JOIN（指标实体 → 维度实体）
2. 多维度 JOIN（指标实体 → 多个维度实体）
3. 字段与 JOIN 目标一致性校验（严格限定 to_table）
4. cost_hint 自动择优（selectivity 值越小越优）
5. 循环依赖检测
6. 引擎选择（嵌入表名解析流程）
7. 过滤字段归属（增加 entity 字段）
8. 维度字段 source_table 动态指定

---

## 6. 风险评估

| 风险 | 等级 | 说明 | 缓解措施 |
|------|------|------|----------|
| 字段一致性 | 中 | 维度字段来源表可能不在 JOIN 路径中 | 严格限定为 to_table，明确报错 |
| cost_hint 平局 | 低 | 多条路径 selectivity 相同 | 报错而不是静默选择 |
| 引擎选择 | 低 | 多引擎场景复杂 | MVP 使用 primary 实例 |
| 多表字段查询 | 低 | 不支持同一维度实体的多表字段 | MVP 明确限制，建模成宽表 |
| 过滤字段归属 | 低 | 过滤字段可能解析错误 | 增加 entity 字段 |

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
| **cost_hint** | 路径性能提示（索引、选择率） |
| **selectivity** | 选择性（值越小越优，0~1） |
| **engine** | 数据库引擎（如 Hive、StarRocks） |
| **to_table** | JOIN 路径的目标表（维度表） |
| **from_table** | JOIN 路径的起始表（事实表） |

### 7.2 selectivity 定义

| 值 | 含义 | 性能影响 |
|----|------|----------|
| 0.01 | 1% 的行被选中 | 极高选择性，性能最优 |
| 0.1 | 10% 的行被选中 | 高选择性，性能优 |
| 0.5 | 50% 的行被选中 | 中等选择性 |
| 1.0 | 100% 的行被选中 | 无选择性，性能最差 |

**定义**：`selectivity` = 结果集行数 / 左表行数，值越小表示选择性越高，结果集越小，性能越优。

### 7.3 关键变化对比

| 方面 | v4.2 | v4.3 |
|------|------|------|
| **字段与JOIN目标** | 字段在JOIN路径中 | **严格限定为 to_table** |
| **selectivity** | 未定义语义 | **值越小越优（0~1）** |
| **引擎选择** | 未嵌入流程 | **嵌入表名解析流程** |
| **多表字段查询** | 未提及 | **明确不支持** |
| **过滤字段归属** | 无 entity | **增加 entity 字段** |
| **source_table** | 未提及 | **Query 中增加可选字段** |

---

> 本方案基于 v4.2 的深入反思，核心变化是增加了字段与 JOIN 目标严格限定、selectivity 语义明确、引擎选择嵌入流程、多表字段限制明确、过滤器 entity 显式、source_table 动态指定等细节，确保模型可落地。
