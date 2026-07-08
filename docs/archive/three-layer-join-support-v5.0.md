# 语义层 JOIN 关系重构方案（v5.0 — 最终方案）

> 版本: v5.0（最终方案）
> 日期: 2026-07-07
> 状态: 设计稿（终稿，待实施）
> 前序版本: v4.3（MVP，已修正）
> 升级目标: 解除 v4.3 的 4 项 MVP 限制，实现完整语义能力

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
| v4.3 | 2026-07-06 | 最终方案：字段与JOIN目标严格限定、selectivity语义明确、引擎选择嵌入流程、多表字段限制明确、过滤器entity显式、source_table动态指定 |
| **v5.0** | **2026-07-07** | **最终方案：解除4项MVP限制，实现完整语义能力** |

---

## 1. v4.3 MVP 限制回顾与解除

### 1.1 四项 MVP 限制

| # | MVP 限制 | 说明 | 影响 |
|---|----------|------|------|
| 1 | **同一维度实体仅允许 JOIN 一张表** | 无法同时取 `user_detail.age_group` 和 `user_profile.member_level` | 限制了维度分析的灵活性 |
| 2 | **不支持传递性关系** | 仅支持 A→B 直接关系，不支持 A→B→C 链式关联 | 需要为每对实体手动定义关系，建模成本高 |
| 3 | **单实体指标查询** | 由第一个指标确定主实体，不支持 `SUM(订单金额) + COUNT(用户数)` 这种跨实体指标 | 无法支持多事实表联合分析 |
| 4 | **关系角色未显式区分** | 同一实体对存在多个关系时无法选择（如订单→用户：下单人 vs 退款人） | 语义歧义，可能导致错误结果 |

### 1.2 解除策略

**核心原则**: v4.3 的架构基础（分层、单向关系、按需声明、错误显式化）非常扎实，不需要推翻，只需在之上做**语义增强**。

---

## 2. 最终方案核心扩展设计

### 2.1 同维度实体多表字段支持（解除限制 #1）

#### 问题

一个维度实体可能由多张物理表共同描述（如用户基础信息表 + 用户扩展属性表），查询时可能需要不同表中的字段，但 v4.3 只能 JOIN 一张表。

#### 设计

**在 Ontology 中为同一个 target 实体定义多条关系，每条关系的 `to_table` 不同。**

```yaml
# ont.entity.order.yml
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
          selectivity: 0.2
        description: "订单通过fuid关联用户详情表"
      
      - id: path_order_user_profile
        from_table: table.ord.order_wide
        to_table: table.usr.user_profile
        conditions:
          - left_field: fuid
            right_field: fuid
            operator: "="
        priority: 1
        cost_hint:
          has_index: true
          selectivity: 0.2
        description: "订单通过fuid关联用户扩展属性表"
```

**查询时，系统按字段需求自动决定需要 JOIN 哪些表（或由用户通过 `source_table` 显式指定）。**

```json
{
  "dimensions": [
    {
      "entity": "ont.entity.user",
      "field": "age_group",
      "source_table": "table.usr.user_detail"
    },
    {
      "entity": "ont.entity.user",
      "field": "member_level",
      "source_table": "table.usr.user_profile"
    }
  ]
}
```

**SQL 生成效果：**

```sql
SELECT 
    ud.age_group,
    up.member_level,
    SUM(o.ftotal_amount) AS gmv
FROM table.ord.order_wide o
LEFT JOIN table.usr.user_detail ud ON o.fuid = ud.fuid
LEFT JOIN table.usr.user_profile up ON o.fuid = up.fuid
GROUP BY ud.age_group, up.member_level;
```

#### 实现要点

```python
def generate_sql(query):
    """
    生成 SQL（支持同维度实体多表 JOIN）
    """
    # ... 确定主实体和事实表 ...
    
    # 收集维度实体和 JOIN 路径（按实体 + 目标表去重）
    dimension_joins = {}  # {(entity_id, to_table): (join_path, [fields])}
    
    for dim in query.dimensions:
        entity_id = dim.entity.id
        
        # 选择路径（传入 source_table 偏好）
        path = select_join_path(
            main_entity, 
            dim.entity, 
            fact_table,
            preferred_to_table=dim.source_table
        )
        
        # 按 (entity_id, to_table) 去重
        key = (entity_id, path.to_table)
        if key in dimension_joins:
            dimension_joins[key].fields.append(dim.field)
        else:
            dimension_joins[key] = JoinPlan(path=path, fields=[dim.field])
    
    # 生成 SQL
    sql = build_sql(main_entity, fact_table, dimension_joins.values(), query)
    return sql
```

#### 关键约束

- **避免笛卡尔积**: 两条 JOIN 必须在相同粒度上（如都用 `uid` 关联），通过条件约束保证
- **字段来源校验**: 每个字段的来源表必须在对应的 JOIN 路径目标表中
- **性能考虑**: 多表 JOIN 会增加查询复杂度，需通过 `cost_hint` 优化

---

### 2.2 传递性 JOIN（解除限制 #2）

#### 问题

用户想查询"订单 → 用户 → 城市 → 省份"，不希望在每个实体上都手动定义到省份的直接路径。

#### 设计

**系统提供路径发现引擎：当在指标实体到目标维度实体之间没有直接关系时，通过 BFS 算法在关系图中寻找最短路径。**

```python
def find_join_path(from_entity, to_entity, fact_table, allow_transitive=False):
    """
    查找 JOIN 路径（支持传递性）
    
    Args:
        from_entity: 起始实体
        to_entity: 目标实体
        fact_table: 事实表
        allow_transitive: 是否允许传递性 JOIN（默认 False）
    
    Returns:
        JoinPath 或 None
    """
    # 1. 先查找直接关系
    direct_paths = from_entity.get_relationships(to_entity)
    if direct_paths:
        return select_best_path(direct_paths, fact_table)
    
    # 2. 如果允许传递性，使用 BFS 查找多跳路径
    if allow_transitive:
        paths = bfs_find_paths(from_entity, to_entity)
        if paths:
            # 选择最优路径（综合考虑跳数、选择性、索引）
            return select_best_transitive_path(paths)
    
    # 3. 未找到路径，报错
    raise NoJoinPathError(
        f"实体 {from_entity.id} 到 {to_entity.id} 不存在关系路径，"
        f"请在 Ontology 中定义关系，或开启 allow_transitive 选项。"
    )


def bfs_find_paths(from_entity, to_entity, max_hops=3):
    """
    BFS 查找多跳路径
    
    Args:
        from_entity: 起始实体
        to_entity: 目标实体
        max_hops: 最大跳数（默认 3，防止路径爆炸）
    
    Returns:
        路径列表，每条路径由多个 JoinHop 组成
    """
    from collections import deque
    
    queue = deque([(from_entity, [])])
    visited = {from_entity.id}
    results = []
    
    while queue:
        current, path = queue.popleft()
        
        # 检查是否到达目标
        if current.id == to_entity.id and path:
            results.append(path)
            continue
        
        # 超过最大跳数
        if len(path) >= max_hops:
            continue
        
        # 扩展邻居
        for rel in current.get_relationships():
            target = rel.target
            if target.id not in visited:
                visited.add(target.id)
                new_path = path + [JoinHop(
                    from_entity=current,
                    to_entity=target,
                    relation=rel
                )]
                queue.append((target, new_path))
    
    return results
```

#### 查询 DSL 扩展

```json
{
  "dimensions": [
    {
      "entity": "ont.entity.province",
      "field": "province_name",
      "allow_transitive": true
    }
  ]
}
```

#### 传递性路径成本计算

```python
def calculate_transitive_cost(path):
    """
    计算传递性路径的综合成本
    
    策略：
    1. 跳数越少越好
    2. 每跳的 selectivity 越小越好
    3. 有索引的路径优先
    """
    total_cost = 0
    for hop in path:
        # 跳数惩罚
        total_cost += 1000
        
        # 选择性成本
        selectivity = hop.relation.cost_hint.get("selectivity", 1.0)
        total_cost += selectivity * 100
        
        # 索引奖励
        if hop.relation.cost_hint.get("has_index", False):
            total_cost -= 50
    
    return total_cost
```

#### 安全控制

- **默认关闭**: 传递性 JOIN 默认不启用，需显式声明 `allow_transitive: true`
- **跳数限制**: 最大跳数默认 3，防止路径爆炸
- **循环检测**: BFS 中已包含循环检测
- **性能预警**: 多跳 JOIN 性能可能较差，需在日志中给出预警

---

### 2.3 多实体指标查询（解除限制 #3）

#### 问题

查询同时包含"成交总金额"（实体：订单）和"下单用户数"（实体：用户），v4.3 会因主实体冲突失败。

#### 设计

**引入多事实表查询的两种策略，由查询或配置决定。**

#### 策略 1：事实表 JOIN（Fact Table JOIN）

**适用场景**: 指标实体之间存在直接关系（如订单和用户通过 `placed_by` 关联），关系路径为 N:1 或 1:1。

**原理**: 将多个事实表按关系 JOIN 起来，然后做聚合。

```sql
-- 查询：成交总金额（订单实体） + 下单用户数（用户实体）
-- 策略：事实表 JOIN

SELECT 
    SUM(o.ftotal_amount) AS gmv,
    COUNT(DISTINCT u.fuid) AS user_count
FROM table.ord.order_wide o
LEFT JOIN table.usr.user_detail u ON o.fuid = u.fuid
WHERE o.faccount_date = '2026-07-05';
```

**实现:**

```python
def generate_multi_entity_sql(query):
    """
    生成多实体指标 SQL（策略 1：事实表 JOIN）
    """
    # 1. 提取所有指标的实体
    metric_entities = [m.entity for m in query.metrics]
    
    # 2. 选择主实体（第一个指标的主实体）
    main_entity = metric_entities[0]
    main_fact_table = query.metrics[0].fact_table or main_entity.get_primary_fact_table()
    
    # 3. 为其他指标查找 JOIN 路径
    additional_joins = []
    for metric in query.metrics[1:]:
        if metric.entity != main_entity:
            # 查找从主实体到指标实体的关系
            path = find_join_path(main_entity, metric.entity, main_fact_table)
            additional_joins.append(path)
    
    # 4. 生成 SQL（包含多个事实表 JOIN）
    sql = build_multi_entity_sql(main_entity, main_fact_table, additional_joins, query)
    return sql
```

#### 策略 2：UNION ALL + 虚拟维度（Multi-Metric UNION）

**适用场景**: 指标实体间无直接关联，或需要横向对比不同指标。

**原理**: 将不同指标分别生成子查询，通过统一的维度（如时间）对齐后 UNION 在一起，外层再聚合。

```sql
-- 查询：成交总金额（订单实体） + 注册用户数（用户实体）
-- 策略：UNION ALL + 虚拟维度

WITH metric_subqueries AS (
    -- 子查询 1：成交总金额
    SELECT 
        'gmv' AS metric_name,
        SUM(ftotal_amount) AS metric_value,
        faccount_date AS dim_date
    FROM table.ord.order_wide
    WHERE faccount_date = '2026-07-05'
    GROUP BY faccount_date
    
    UNION ALL
    
    -- 子查询 2：注册用户数
    SELECT 
        'register_users' AS metric_name,
        COUNT(DISTINCT fuid) AS metric_value,
        fregister_date AS dim_date
    FROM table.usr.user_detail
    WHERE fregister_date = '2026-07-05'
    GROUP BY fregister_date
)
SELECT * FROM metric_subqueries;
```

**实现:**

```python
def generate_union_sql(query):
    """
    生成多实体指标 SQL（策略 2：UNION ALL）
    """
    subqueries = []
    
    for metric in query.metrics:
        # 为每个指标生成独立子查询
        subquery = generate_single_metric_sql(metric, query.filters)
        subqueries.append(subquery)
    
    # UNION ALL 合并
    sql = build_union_sql(subqueries, query.dimensions)
    return sql
```

#### 查询 DSL 扩展

```json
{
  "metrics": [
    {
      "id": "metric.成交总金额",
      "entity": "ont.entity.order"
    },
    {
      "id": "metric.下单用户数",
      "entity": "ont.entity.user"
    }
  ],
  "dimensions": [
    {
      "entity": "ont.entity.order",
      "field": "faccount_date"
    }
  ],
  "strategy": "auto"
}
```

#### 策略自动选择逻辑

```python
def select_query_strategy(metrics):
    """
    自动选择查询策略
    
    Returns:
        "join" | "union" | "error"
    """
    if len(metrics) == 1:
        return "join"  # 单指标，直接用事实表 JOIN
    
    # 检查指标实体之间是否有关系
    main_entity = metrics[0].entity
    for metric in metrics[1:]:
        if metric.entity == main_entity:
            continue
        
        # 检查是否有直接关系
        if not has_direct_relationship(main_entity, metric.entity):
            # 检查是否有传递性关系
            if not has_transitive_relationship(main_entity, metric.entity):
                return "union"  # 无关系，用 UNION
    
    return "join"  # 有关系，用 JOIN
```

#### 关键约束

- **事实表 JOIN 的粒度**: 要求关系路径为 N:1 或 1:1，避免粒度膨胀
- **UNION 的维度对齐**: 要求所有子查询有统一的维度字段
- **性能考虑**: UNION 查询性能通常比 JOIN 差，需通过 `cost_hint` 优化

---

### 2.4 关系角色显式选择（解除限制 #4）

#### 问题

同一个实体对存在多种关系（如订单→用户：`placed_by` 下单人、`refunded_by` 退款人），查询用户姓名时需要明确是哪个角色。

#### 设计

**在 Query 的 dimension 和 filter 中，增加可选的 `relation_type` 字段。**

```json
{
  "dimensions": [
    {
      "entity": "ont.entity.user",
      "field": "user_name",
      "relation_type": "placed_by"
    }
  ]
}
```

#### Ontology 定义

```yaml
# ont.entity.order.yml
relationships:
  - target: ont.entity.user
    relation_type: placed_by
    paths:
      - id: path_order_placed_by_user
        from_table: table.ord.order_wide
        to_table: table.usr.user_detail
        conditions:
          - left_field: fuid
            right_field: fuid
            operator: "="
        priority: 1
        cost_hint:
      description: "订单下单人"
  
  - target: ont.entity.user
    relation_type: refunded_by
    paths:
      - id: path_order_refunded_by_user
        from_table: table.ord.order_wide
        to_table: table.usr.user_detail
        conditions:
          - left_field: frefund_uid
            right_field: fuid
            operator: "="
        priority: 1
        cost_hint:
      description: "订单退款人"
```

#### 路径选择逻辑

```python
def select_join_path(from_entity, to_entity, fact_table, relation_type=None):
    """
    选择 JOIN 路径（支持关系角色选择）
    
    Args:
        from_entity: 起始实体
        to_entity: 目标实体
        fact_table: 事实表
        relation_type: 关系角色（可选）
    
    Returns:
        JoinPath 或 None
    """
    # 1. 获取所有关系
    relationships = from_entity.get_relationships(to_entity)
    
    if not relationships:
        raise NoJoinPathError(...)
    
    # 2. 如果指定了 relation_type，过滤匹配的关系
    if relation_type:
        relationships = [r for r in relationships if r.relation_type == relation_type]
        if not relationships:
            raise RelationTypeNotFoundError(
                f"实体 {from_entity.id} 到 {to_entity.id} 不存在 relation_type='{relation_type}' 的关系。"
                f"可用 relation_type: {[r.relation_type for r in from_entity.get_relationships(to_entity)]}"
            )
    
    # 3. 如果未指定 relation_type，且存在多个关系，报错
    if not relation_type and len(relationships) > 1:
        raise AmbiguousRelationError(
            f"实体 {from_entity.id} 到 {to_entity.id} 存在多个关系，"
            f"请显式指定 relation_type。"
            f"可用 relation_type: {[r.relation_type for r in relationships]}"
        )
    
    # 4. 选择最优路径
    return select_best_path(relationships, fact_table)
```

#### 关键约束

- **显式优先**: 如果用户指定了 `relation_type`，直接使用
- **歧义保护**: 如果存在多个关系且未指定 `relation_type`，报错而不是静默选择
- **向后兼容**: 单关系场景下，`relation_type` 可选

---

## 3. 扩展设计对现有架构的兼容性

### 3.1 分层模型不变

| 层级 | v4.3 职责 | v5.0 变化 |
|------|----------|-----------|
| **Ontology** | 定义实体、关系、字段语义 | 增加多路径、传递性、关系角色支持 |
| **Table** | 定义物理表的元数据 | 无变化 |
| **Metric** | 定义度量、聚合、过滤规则 | 无变化 |
| **Query** | 定义需要的指标和维度 | 增加 `allow_transitive`、`relation_type`、`strategy` |
| **SQL Generator** | 根据实体关系图推导 JOIN 路径 | 增加多路径合并、传递性发现、多事实表查询 |

### 3.2 核心算法增强

| 算法 | v4.3 | v5.0 |
|------|------|------|
| **select_join_path** | 单路径选择 | 支持按字段多路径合并、按 relation_type 过滤、传递性发现 |
| **resolve_field** | 单表字段解析 | 支持多表按需选择 |
| **generate_sql** | 单事实表查询 | 支持多事实表 JOIN 和 UNION |

### 3.3 错误处理原则不变

- **继续显式报错**，但在传递性路径发现失败、多事实表无法自动决定策略时给出明确指引
- **向后兼容**: 原直接关系定义完全有效，新增能力通过可选字段启用

### 3.4 兼容性验证点（实施前必须确认）

#### Ontology 层验证

多路径定义本质上是对 `relationships` 数组的扩展，**现有的实体关系模型无需重构**。

```yaml
# 验证点：多路径定义兼容现有模型
relationships:
  - target: ont.entity.user
    relation_type: placed_by
    paths:
      - id: path_order_user_detail      # 路径 1
        from_table: table.ord.order_wide
        to_table: table.usr.user_detail
      - id: path_order_user_profile      # 路径 2（新增）
        from_table: table.ord.order_wide
        to_table: table.usr.user_profile
```

**验证结论**: ✅ 现有模型完全兼容，只需在原有 `paths` 数组中增加新路径。

#### SQL 生成器验证

`generate_sql` 的核心流程保持不变，只是处理逻辑从"单一路径"变为"集合路径"。

```python
# 验证点：核心流程不变
def generate_sql(query):
    # 1. 确定主实体（不变）
    # 2. 确定事实表（不变）
    # 3. 获取物理实例（不变）
    # 4. 收集维度 JOIN 路径（增强：从单路径变为多路径）
    # 5. 生成 SQL（不变）
    pass
```

**验证结论**: ✅ 接口无需改变，算法层面增强。

#### Query DSL 验证

新增的 `allow_transitive`、`relation_type`、`strategy`、`source_table` 都是**可选字段**。

```json
{
  "dimensions": [
    {
      "entity": "ont.entity.user",
      "field": "age_group"
      // allow_transitive、relation_type、source_table 均为可选
    }
  ],
  "metrics": [
    {
      "id": "metric.成交总金额"
      // strategy 为可选
    }
  ]
}
```

**验证结论**: ✅ 现有查询请求 100% 向后兼容。

---

## 4. 关键约束与校验规则（实施时必须实现）

### 4.1 事实表 JOIN 的粒度膨胀强制校验

**问题**: 多实体指标查询时，如果事实表之间的关系为 1:N，会导致粒度膨胀（行数变多，聚合结果错误）。

**解决方案**: 在 SQL 生成前自动校验，禁止 1:N 关系的事实表 JOIN。

```python
def validate_grain(main_entity, metric, path):
    """
    校验跨实体 JOIN 不会导致粒度膨胀
    
    规则：
    - 1:1 和 N:1 关系允许（事实表的粒度不会变细）
    - 1:N 关系禁止（事实表的行会被复制）
    
    Args:
        main_entity: 主实体
        metric: 指标
        path: JOIN 路径
    
    Raises:
        GrainExpansionError: 如果关系会导致粒度膨胀
    """
    # 获取关系 cardinality
    cardinality = path.cardinality
    
    # 校验规则
    if cardinality == "1:N":
        raise GrainExpansionError(
            f"指标 '{metric.id}' 的实体 '{metric.entity.id}' 与主实体 '{main_entity.id}' "
            f"的关系为 1:N，这会导致粒度膨胀。\n"
            f"事实表 {path.from_table} 的行会被复制，聚合结果（如 SUM、COUNT）将不准确。\n"
            f"建议：\n"
            f"1. 检查关系定义，确认 cardinality 是否正确\n"
            f"2. 使用 UNION 策略替代 JOIN 策略\n"
            f"3. 如果确实需要 1:N JOIN，请在查询中显式指定 strategy: 'union'"
        )
    
    log.info(f"粒度校验通过：{main_entity.id} -> {metric.entity.id} 为 {cardinality}，允许 JOIN")
```

**调用时机**: 在 `generate_multi_entity_sql` 的"选择策略"步骤后，如果选择了 `join` 策略，立即进行粒度校验。

```python
def generate_multi_entity_sql(query):
    # 1. 选择策略
    strategy = select_query_strategy(query.metrics)
    
    if strategy == "join":
        # 2. 粒度校验（强制）
        for metric in query.metrics[1:]:
            path = find_join_path(main_entity, metric.entity, main_fact_table)
            validate_grain(main_entity, metric, path)
        
        # 3. 生成事实表 JOIN SQL
        return generate_fact_table_join_sql(query)
    
    elif strategy == "union":
        # 4. 生成 UNION SQL
        return generate_union_sql(query)
```

### 4.2 UNION 策略的维度映射机制

**问题**: UNION 子查询的维度字段可能来自不同实体、不同表，需要建立映射才能正确对齐。

**解决方案**: 在 Query DSL 中支持显式指定维度别名（`alias`），在 UNION 时统一对齐。

#### Query DSL 扩展

```json
{
  "metrics": [
    {
      "id": "metric.成交总金额",
      "entity": "ont.entity.order"
    },
    {
      "id": "metric.注册用户数",
      "entity": "ont.entity.user"
    }
  ],
  "dimensions": [
    {
      "entity": "ont.entity.order",
      "field": "faccount_date",
      "alias": "dim_date"          // 别名，用于 UNION 对齐
    },
    {
      "entity": "ont.entity.user",
      "field": "fregister_date",
      "alias": "dim_date"          // 同一别名，实现对齐
    }
  ],
  "strategy": "union"
}
```

#### SQL 生成效果

```sql
WITH metric_subqueries AS (
    -- 子查询 1：成交总金额
    SELECT 
        'gmv' AS metric_name,
        SUM(ftotal_amount) AS metric_value,
        faccount_date AS dim_date       -- 映射到别名 dim_date
    FROM table.ord.order_wide
    WHERE faccount_date = '2026-07-05'
    GROUP BY faccount_date
    
    UNION ALL
    
    -- 子查询 2：注册用户数
    SELECT 
        'register_users' AS metric_name,
        COUNT(DISTINCT fuid) AS metric_value,
        fregister_date AS dim_date      -- 映射到别名 dim_date
    FROM table.usr.user_detail
    WHERE fregister_date = '2026-07-05'
    GROUP BY fregister_date
)
SELECT 
    metric_name,
    metric_value,
    dim_date
FROM metric_subqueries
ORDER BY dim_date, metric_name;
```

#### 实现逻辑

```python
def build_union_sql(subqueries, dimensions):
    """
    构建 UNION SQL
    
    Args:
        subqueries: 子查询列表
        dimensions: 维度列表（含 alias）
    
    Returns:
        SQL 字符串
    """
    # 1. 提取需要映射的维度（有 alias 的）
    alias_dimensions = [d for d in dimensions if d.get("alias")]
    
    # 2. 为每个子查询生成 SELECT 语句（包含别名映射）
    union_parts = []
    for subquery in subqueries:
        # 生成子查询的 SELECT 字段
        select_fields = []
        
        # 添加指标字段
        select_fields.append(f"'{subquery.metric_name}' AS metric_name")
        select_fields.append(f"{subquery.aggregation} AS metric_value")
        
        # 添加维度字段（使用别名）
        for dim in alias_dimensions:
            # 找到该子查询中对应的维度字段
            field_name = subquery.get_dimension_field(dim.alias)
            select_fields.append(f"{field_name} AS {dim.alias}")
        
        # 构建子查询
        union_parts.append(f"SELECT {', '.join(select_fields)} FROM {subquery.table} ...")
    
    # 3. 用 UNION ALL 合并
    sql = "\nUNION ALL\n".join(union_parts)
    
    return sql
```

#### 关键约束

- **别名唯一性**: 同一查询中，同一个 `alias` 不能对应多个不同的字段（除非它们来自不同的子查询）
- **类型兼容性**: 不同子查询中同一别名的字段类型必须兼容（如都是 DATE 类型）
- **显式优于隐式**: 如果维度未指定 `alias`，则不会在 UNION 中自动对齐，保持原有字段名

---

## 4. 实施路线建议

### Phase 1: 基础能力巩固（当前 v4.3）

**目标**: 完成单实体指标、直接关系、严格校验的实现

**文件**:
- `src/models/ontology.py` — 增加 `cost_hint` 定义
- `src/services/sql_builder.py` — 实现基础 JOIN 生成

### Phase 2: 多表维度与关系角色（解除限制 #1、#4）

**目标**: 扩展维度 JOIN 支持同一实体多路径，引入 `relation_type` 选择

**文件**:
- `src/services/sql_builder.py` — 增加多路径合并逻辑
- `src/models/ontology.py` — 增加 `relation_type` 定义

**功能**:
1. 支持同一维度实体多表 JOIN
2. 支持 `relation_type` 显式选择
3. 增加 `source_table` 动态指定

### Phase 3: 传递性 JOIN（解除限制 #2）

**目标**: 实现 BFS 路径发现与多跳成本评估

**文件**:
- `src/services/path_finder.py` — 新增 BFS 路径发现引擎
- `src/services/sql_builder.py` — 集成传递性 JOIN

**功能**:
1. BFS 路径发现
2. 多跳成本计算
3. `allow_transitive` 开关控制

### Phase 4: 多实体指标查询（解除限制 #3）

**目标**: 实现事实表 JOIN 策略，再实现 UNION 策略

**文件**:
- `src/services/query_planner.py` — 新增查询策略选择器
- `src/services/sql_builder.py` — 实现多事实表查询

**功能**:
1. 自动选择查询策略（JOIN vs UNION）
2. 事实表 JOIN 查询
3. UNION ALL 查询

---

## 5. 风险评估

| 风险 | 等级 | 说明 | 缓解措施 |
|------|------|------|----------|
| **多表维度笛卡尔积** | 中 | 同一实体多表 JOIN 可能产生笛卡尔积 | 要求 JOIN 条件在相同粒度上，增加校验 |
| **传递性路径性能** | 中 | 多跳 JOIN 性能可能较差 | 限制最大跳数，增加性能预警 |
| **多实体指标粒度** | 高 | 事实表 JOIN 可能导致粒度膨胀 | 要求关系路径为 N:1 或 1:1，增加校验 |
| **关系角色歧义** | 低 | 同一实体对多个关系时未指定角色 | 报错而不是静默选择 |
| **UNION 性能** | 中 | UNION 查询性能通常比 JOIN 差 | 优先选择 JOIN 策略，UNION 作为兜底 |

---

## 6. 附录

### 6.1 术语表

| 术语 | 定义 |
|------|------|
| **Transitive JOIN** | 传递性 JOIN，通过多跳关系实现实体间间接关联 |
| **Relation Type** | 关系角色，用于区分同一实体对之间的多种关系 |
| **Multi-Entity Metrics** | 多实体指标查询，同时查询多个实体的指标 |
| **Fact Table JOIN** | 事实表 JOIN 策略，将多个事实表按关系 JOIN 起来 |
| **UNION Strategy** | UNION ALL 策略，将多个子查询通过 UNION 合并 |
| **BFS** | 广度优先搜索，用于发现传递性路径 |
| **Hop** | 关系图中的跳数，一跳表示一次直接关系 |

### 6.2 关键变化对比（v4.3 vs v5.0）

| 方面 | v4.3（MVP） | v5.0（最终方案） |
|------|------------|----------------|
| **同维度实体多表** | ❌ 不支持 | ✅ 支持多路径 JOIN |
| **传递性 JOIN** | ❌ 不支持 | ✅ BFS 路径发现 |
| **多实体指标** | ❌ 不支持 | ✅ JOIN + UNION 策略 |
| **关系角色** | ❌ 不支持 | ✅ `relation_type` 显式选择 |
| **字段与 JOIN 目标** | ✅ 严格限定 | ✅ 保持不变 |
| **selectivity** | ✅ 语义明确 | ✅ 保持不变 |
| **引擎选择** | ✅ 嵌入流程 | ✅ 保持不变 |

---

> 本方案基于 v4.3 的坚实基础，在保持架构稳定性的前提下，系统性地解除了 4 项 MVP 限制，实现了语义层的完整能力。
