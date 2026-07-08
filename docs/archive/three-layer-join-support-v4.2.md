# 语义层 JOIN 关系重构方案（v4.2）

> 版本: v4.2
> 日期: 2026-07-06
> 状态: 设计稿（待评审）
> 前序版本: v1.0（已废弃）、v2.0（已反思）、v3.0（已完善）、v3.1（已优化）、v4.0（已修正）、v4.1（已修正）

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
| **v4.2** | **2026-07-06** | **修正方案：字段与JOIN目标一致性校验、传递性、cost_hint、循环检测作用域、引擎选择** |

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

### 3.1 字段解析策略（歧义保护 + 来源一致性校验）

```python
def resolve_field(entity, field_name, source_table=None, required_in_tables=None):
    """
    解析字段所属表，并校验来源一致性
    
    Args:
        entity: 实体（如 ont.entity.user）
        field_name: 字段名（如 age_group）
        source_table: 可选的显式指定表
        required_in_tables: 字段必须在哪些表中（用于JOIN目标一致性校验）
    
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


def validate_field_in_join_path(field_name, entity, join_tables):
    """
    校验维度字段是否在 JOIN 路径包含的表中
    
    Args:
        field_name: 字段名
        entity: 维度实体
        join_tables: JOIN 路径包含的表列表
    
    Raises:
        FieldNotInJoinPathError: 如果字段不在 JOIN 路径中
    """
    # 获取字段来源表
    field_source = resolve_field(entity, field_name)
    
    # 校验字段来源表是否在 JOIN 路径中
    if field_source not in [t.id for t in join_tables]:
        raise FieldNotInJoinPathError(
            f"字段 {field_name} 的来源表 {field_source} 不在当前 JOIN 路径中。"
            f"请扩展 Ontology 关系或调整字段来源。"
        )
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
        # 选择 cost_hint 更优的路径
        best = select_best_by_cost(candidates)
        return best
    
    return candidates[0]


def select_best_by_cost(paths):
    """
    根据 cost_hint 选择最优路径
    
    策略：
    1. 优先选择 has_index: true 的路径
    2. 选择 selectivity 更高的路径
    3. 记录日志，说明选择原因
    """
    # 优先选择有索引的路径
    indexed_paths = [p for p in paths if p.cost_hint.get("has_index", False)]
    if indexed_paths:
        # 选择 selectivity 最高的
        best = max(indexed_paths, key=lambda p: p.cost_hint.get("selectivity", 0))
        log.info(f"选择路径 {best.id}，原因：有索引且选择率最高（{best.cost_hint['selectivity']}）")
        return best
    
    # 如果没有索引，选择 selectivity 最高的
    best = max(paths, key=lambda p: p.cost_hint.get("selectivity", 0))
    log.info(f"选择路径 {best.id}，原因：选择率最高（{best.cost_hint['selectivity']}）")
    return best
```

### 3.3 循环检测（支持传递性关系）

```python
def build_join_tree(from_entity, dimensions, visited_entities=None):
    """
    构建 JOIN 树，检测循环依赖
    
    当前实现：轻量去重检查
    未来扩展：支持传递性 JOIN 时，增加递归遍历和路径剪枝
    """
    if visited_entities is None:
        visited_entities = set()
    
    # 1. 检查循环依赖（当前实现：去重检查）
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

### 3.4 引擎选择（MVP 阶段）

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
```

---

## 4. 已解决的问题

### 4.1 字段与JOIN目标一致性（v4.2 已解决）

**问题**：维度字段的来源表可能不在 JOIN 路径中，导致 SQL 错误。

**解决方案**：
- 增加 `validate_field_in_join_path` 校验
- 字段来源表必须在 JOIN 路径的 `to_table` 中

```python
# 校验维度字段是否在 JOIN 路径中
def validate_field_in_join_path(field_name, entity, join_tables):
    field_source = resolve_field(entity, field_name)
    if field_source not in [t.id for t in join_tables]:
        raise FieldNotInJoinPathError(
            f"字段 {field_name} 的来源表 {field_source} 不在当前 JOIN 路径中。"
        )
```

### 4.2 传递性关系（v4.2 已明确边界）

**问题**：是否支持通过中间实体传递的链式维度查询？

**解决方案**：
- **MVP 阶段：不支持传递性 JOIN**
- **后续扩展**：支持简单的 BFS，并保留"直接路径优先"策略

```yaml
# MVP 阶段：直接路径
ont.entity.order:
  relationships:
    - target: ont.entity.user        # 直接关联 user
      paths: [...]

# 未来扩展：传递性路径（通过 BFS）
# order → user → city → province
```

### 4.3 cost_hint 自动择优（v4.2 已新增）

**问题**：当多条路径同优先级时，直接报错。

**解决方案**：
- 引入 `cost_hint` 自动择优
- 优先选择有索引、选择率更高的路径

```python
# 根据 cost_hint 自动择优
def select_best_by_cost(paths):
    indexed_paths = [p for p in paths if p.cost_hint.get("has_index", False)]
    if indexed_paths:
        return max(indexed_paths, key=lambda p: p.cost_hint.get("selectivity", 0))
    return max(paths, key=lambda p: p.cost_hint.get("selectivity", 0))
```

### 4.4 循环检测作用域（v4.2 已明确）

**问题**：循环检测只是去重检查，需要为未来递归遍历预留扩展。

**解决方案**：
- 当前实现：轻量去重检查
- 未来扩展：支持传递性 JOIN 时，增加递归遍历和路径剪枝

```python
def build_join_tree(from_entity, dimensions, visited_entities=None):
    # 当前实现：轻量去重
    if from_entity.id in visited_entities:
        raise CircularJoinError("检测到循环依赖")
    
    # 未来扩展：支持传递性 JOIN
    # if supports_transitive_join:
    #     return build_transitive_join_tree(from_entity, dimensions)
```

### 4.5 多引擎实例选择（v4.2 已新增）

**问题**：Table 层的 `physical_instances` 有多个引擎，但 SQL 生成逻辑未提及如何选择。

**解决方案**：
- MVP 策略：使用 `primary` 实例的引擎
- 后续扩展：支持按引擎路由

```python
def select_physical_instance(table, engine=None):
    if engine:
        # 查找指定引擎的实例
        pass
    # 使用 primary 实例
    return [i for i in table.physical_instances if i.role == "primary"][0]
```

---

## 5. 实施计划

### Phase 1: 模型修正（2 天）

**目标**：修正模型定义

**文件**：
- `src/models/ontology.py` — 增加 `cost_hint`，移除 `is_bidirectional`、`reverse_relation_type`
- `src/models/table.py` — 保持现有定义
- `src/models/metric.py` — 保持现有定义

### Phase 2: SQL 生成器修正（3 天）

**目标**：修正路径选择算法，增加字段一致性校验

**文件**：
- `src/services/sql_builder.py` — 修正路径选择算法

**功能**：
1. 删除反向遍历逻辑
2. 修正路径过滤逻辑（`path.from_table == fact_table`）
3. 增加字段与 JOIN 目标一致性校验
4. 增加 cost_hint 自动择优
5. 增加循环依赖检测
6. 增加引擎选择逻辑

### Phase 3: 配置修正（2 天）

**目标**：删除配置中的双向关系字段

**文件**：
- `config/ontologies/*.yml` — 删除 `is_bidirectional`、`reverse_relation_type`

### Phase 4: 测试验证（3 天）

**目标**：验证路径选择和字段一致性

**测试场景**：
1. 正向 JOIN（指标实体 → 维度实体）
2. 多维度 JOIN（指标实体 → 多个维度实体）
3. 字段与 JOIN 目标一致性校验
4. cost_hint 自动择优
5. 循环依赖检测
6. 引擎选择

---

## 6. 风险评估

| 风险 | 等级 | 说明 | 缓解措施 |
|------|------|------|----------|
| 字段一致性 | 中 | 维度字段来源表可能不在 JOIN 路径中 | 增加校验逻辑，明确报错 |
| 传递性 JOIN | 低 | MVP 不支持，后续扩展 | 预留扩展接口 |
| cost_hint | 低 | 自动择优可能选错 | 记录日志，支持手动覆盖 |
| 引擎选择 | 低 | 多引擎场景复杂 | MVP 使用 primary 实例 |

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
| **engine** | 数据库引擎（如 Hive、StarRocks） |

### 7.2 关键变化对比

| 方面 | v4.1 | v4.2 |
|------|------|------|
| **字段一致性** | 无校验 | **增加校验** |
| **传递性 JOIN** | 未提及 | **明确不支持** |
| **cost_hint** | 未使用 | **自动择优** |
| **循环检测** | 轻量去重 | **明确作用域** |
| **引擎选择** | 未提及 | **MVP 使用 primary** |

---

> 本方案基于 v4.1 的深入反思，核心变化是增加了字段与 JOIN 目标一致性校验、cost_hint 自动择优、引擎选择等细节，确保模型可落地。
