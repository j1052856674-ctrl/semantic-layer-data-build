# 语义层 JOIN 引擎 v5.1 — 数据准确性优先的精细化实现

> 版本: v5.1（最终修订版）
> 日期: 2026-07-07
> 状态: 设计稿（终稿，待实施）
> 前序版本: v5.0（终稿）
> 核心原则: 数据准确性绝对优先，高级灵活性需显式确认

---

## 变更记录

| 版本 | 日期 | 变更内容 |
|------|------|----------|
| v1.0~v4.3 | 2026-07-06 | 参见 v4.3 变更记录 |
| v5.0 | 2026-07-07 | 终稿：解除4项MVP限制，实现完整语义能力 |
| **v5.1** | **2026-07-07** | **最终修订版：粒度膨胀防护精细化、UNION维度映射精确化、术语接口统一** |

---

## 1. 核心目标

1. **保护数据准确性**：在任何情况下，系统不静默生成因粒度膨胀导致聚合结果错误的 SQL。
2. **提供可控灵活性**：为高级用户和复杂场景提供有约束的、需显式确认的绕过手段。
3. **完善实现细节**：消除伪代码中遗留的少数二义性，确保开发阶段无理解偏差。

---

## 2. 粒度膨胀防护的精细化策略

### 2.1 默认行为：禁止 1:N 路径参与 JOIN

**严格规则**：在 直接关系路径、多表维度路径、传递性路径（BFS 发现）中，凡是路径包含 `cardinality: "1:N"` 的跳，一律不得被系统自动选用。

#### 实现位置

**位置 1：`select_best_path` / `select_best_transitive_path`**

```python
def select_best_path(paths, fact_table):
    """
    选择最优 JOIN 路径（v5.1：自动过滤含 1:N 的路径）
    """
    # v5.1 新增：过滤掉含 1:N 的路径
    safe_paths = [p for p in paths if p.cardinality in ("1:1", "N:1")]
    
    if not safe_paths:
        # 所有路径都是 1:N，报错
        raise UnsafeJoinPathError(
            f"实体 {paths[0].from_entity.id} 到 {paths[0].to_entity.id} "
            f"的所有路径均为 1:N（粒度膨胀风险），系统已自动阻止。\n"
            f"建议解决方案：\n"
            f"1. 使用 UNION 策略替代 JOIN\n"
            f"2. 定义宽表消除 1:N 关系\n"
            f"3. 如确需 JOIN，请在查询中设置 allow_grain_expansion: true（风险自担）"
        )
    
    # 继续原有的择优逻辑
    return select_best_by_cost(safe_paths)
```

**位置 2：`bfs_find_paths`**

```python
def bfs_find_paths(from_entity, to_entity, max_hops=3):
    """
    BFS 查找多跳路径（v5.1：扩展邻居时跳过 1:N 关系）
    """
    from collections import deque
    
    queue = deque([(from_entity, [])])
    visited = {from_entity.id}
    results = []
    
    while queue:
        current, path = queue.popleft()
        
        if current.id == to_entity.id and path:
            results.append(path)
            continue
        
        if len(path) >= max_hops:
            continue
        
        for rel in current.get_relationships():
            target = rel.target
            
            # v5.1 新增：跳过 cardinality == "1:N" 的关系
            if rel.cardinality == "1:N":
                log.info(f"跳过 1:N 关系: {current.id} -> {target.id}（粒度膨胀风险）")
                continue
            
            if target.id not in visited:
                visited.add(target.id)
                new_path = path + [JoinHop(from_entity=current, to_entity=target, relation=rel)]
                queue.append((target, new_path))
    
    return results
```

#### 用户感知

当因存在 1:N 而无法生成 JOIN 时，抛出明确错误：

```python
class UnsafeJoinPathError(Exception):
    """
    粒度膨胀风险：系统阻止了可能导致聚合结果错误的 JOIN。
    
    受阻关系：ont.entity.order -> ont.entity.item (路径: path_order_item)
    原因：该路径的 cardinality 为 1:N
    
    建议解决方案：
    1. 使用 UNION 策略替代 JOIN
    2. 在 Ontology 中定义宽表，消除 1:N 关系
    3. 如确需 JOIN，请在查询中设置 allow_grain_expansion: true（风险自担）
    
    警告：开启 allow_grain_expansion 可能导致 SUM、COUNT 等聚合值翻倍或重复计数。
    """
```

### 2.2 高级选项：allow_grain_expansion（用户显式承担风险）

#### 定义

在 Query 的维度、指标或全局查询级别，允许用户设置 `allow_grain_expansion: true`。

#### 行为

当该选项激活时：
- 系统不再丢弃包含 1:N 的路径，而是照常生成 JOIN
- 系统在日志和返回的 SQL 注释中，附带**高风险警告**，明确指出可能导致聚合值翻倍或重复计数的具体关系

#### 适用场景

仅用于：
- 非聚合的明细查询
- 用户确知自己只使用了不会膨胀的度量（如 `COUNT(DISTINCT primary_key)`）
- 用户愿意自我审核

#### 限制

此选项**不改变粒度**，不执行任何自动聚合改写；它只是解除安全围栏，风险完全转移给用户。

#### Query DSL 示例

```json
{
  "metrics": [
    {
      "id": "metric.成交总金额",
      "allow_grain_expansion": true
    }
  ],
  "dimensions": [
    {
      "entity": "ont.entity.item",
      "field": "item_name",
      "allow_grain_expansion": true
    }
  ],
  "global_options": {
    "allow_grain_expansion": true
  }
}
```

#### SQL 生成效果

```sql
/* 
  ⚠️ 高风险警告：此查询包含 1:N JOIN（ont.entity.order -> ont.entity.item）
  开启选项：allow_grain_expansion = true
  影响：SUM(ftotal_amount) 可能因粒度膨胀而翻倍
  建议：确认度量使用了 COUNT(DISTINCT ...) 或已做去重处理
*/
SELECT 
    i.item_name,
    SUM(o.ftotal_amount) AS gmv
FROM table.ord.order_wide o
LEFT JOIN table.ord.order_item i ON o.forder_id = i.forder_id
GROUP BY i.item_name;
```

### 2.3 远期建模增强：aggregation_hint（安全穿过 1:N）

#### 计划

在未来版本中，允许在 Ontology 的路径定义中增加 `aggregation_hint`，指导系统如何安全地跨过 1:N 关系。

#### 示例

```yaml
paths:
  - id: path_order_item
    from_table: table.ord.order_wide
    to_table: table.ord.order_item
    cardinality: 1:N
    aggregation_hint:
      strategy: first_value
      order_by: fcreate_time desc
```

#### 效果

SQL 生成器可据此生成 `ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...) = 1` 的子查询，从而确保每个父记录只关联一条子记录，消除膨胀。

```sql
WITH ranked_items AS (
    SELECT 
        forder_id,
        item_name,
        ROW_NUMBER() OVER (PARTITION BY forder_id ORDER BY fcreate_time DESC) AS rn
    FROM table.ord.order_item
)
SELECT 
    i.item_name,
    SUM(o.ftotal_amount) AS gmv
FROM table.ord.order_wide o
LEFT JOIN ranked_items i 
    ON o.forder_id = i.forder_id 
    AND i.rn = 1
GROUP BY i.item_name;
```

#### 实施优先级

**低**（v5.1 发布后可规划）。

---

## 3. UNION 策略的维度映射精确化

### 3.1 alias 映射机制实现细节

#### 问题

伪代码中 `subquery.get_dimension_field(dim.alias)` 需要更明确的反查逻辑。

#### 建议实现

**步骤 1：构建映射表**

```python
def build_alias_map(dimensions):
    """
    构建 alias -> {entity: field} 映射表
    
    Returns:
        { alias: { entity_id: field_name } }
    """
    alias_map = {}
    for dim in dimensions:
        if dim.get("alias"):
            alias_map.setdefault(dim.alias, {})[dim.entity] = dim.field
    return alias_map
```

**步骤 2：为每个指标生成子查询时，根据实体查找对应字段**

```python
def generate_union_subquery(metric, dimensions, alias_map):
    """
    为单个指标生成 UNION 子查询
    """
    select_fields = []
    
    # 添加指标字段
    select_fields.append(f"'{metric.id}' AS metric_name")
    select_fields.append(f"{metric.measure.aggregation}({metric.measure.field}) AS metric_value")
    
    # 添加维度字段（使用 alias）
    for alias, entity_field_map in alias_map.items():
        field = entity_field_map.get(metric.entity.id)
        if field:
            select_fields.append(f"{field} AS {alias}")
        else:
            # 若当前子查询的实体不包含该 alias 的任何字段，填充 NULL
            select_fields.append(f"CAST(NULL AS STRING) AS {alias}")
    
    return f"SELECT {', '.join(select_fields)} FROM {metric.fact_table} ..."
```

**步骤 3：类型兼容性校验**

```python
def validate_alias_compatibility(alias_map, dimensions):
    """
    校验同一 alias 在不同子查询中的字段类型是否兼容
    """
    for alias, entity_field_map in alias_map.items():
        types = set()
        for entity_id, field_name in entity_field_map.items():
            field_type = get_field_type(entity_id, field_name)
            types.add(field_type)
        
        if len(types) > 1:
            raise AliasTypeIncompatibleError(
                f"Alias '{alias}' 对应多个实体的字段类型不兼容：\n"
                f"{entity_field_map}\n"
                f"请确保同一 alias 的字段类型一致。"
            )
```

### 3.2 维度字段的 alias 作为可选但推荐项

在文档中强调：对于 UNION 策略，若维度字段未指定 alias，则系统将保持原始字段名，但不同子查询的同名维度字段可能语义不同，导致结果难以理解。**推荐在涉及多实体的 UNION 查询中，为维度字段指定统一别名。**

---

## 4. 术语与接口统一

### 4.1 统一使用 source_table

在整个代码和文档中，将维度字段的"用户期望来源表"统一为 `source_table`。

**弃用** `preferred_to_table` 等变体。

**更新 `select_join_path` 签名：**

```python
def select_join_path(from_entity, to_entity, fact_table, relation_type=None, user_source_table=None):
    """
    选择 JOIN 路径
    
    Args:
        from_entity: 起始实体
        to_entity: 目标实体
        fact_table: 事实表
        relation_type: 关系角色（可选）
        user_source_table: 用户期望的目标表（可选）
    
    Returns:
        JoinPath 或 None
    """
    # 获取所有候选路径
    paths = from_entity.get_relationships(to_entity)
    
    # 过滤：匹配 user_source_table
    if user_source_table:
        paths = [p for p in paths if p.to_table == user_source_table]
        if not paths:
            raise SourceTableNotFoundError(
                f"用户指定的 source_table '{user_source_table}' 不存在于 "
                f"实体 {from_entity.id} -> {to_entity.id} 的关系中。"
                f"可用 to_table: {[p.to_table for p in from_entity.get_relationships(to_entity)]}"
            )
    
    # ... 继续原有逻辑
```

### 4.2 Query DSL 一致性审核

确保 `source_table`、`relation_type`、`allow_transitive`、`allow_grain_expansion` 的命名和层级位置在整个 JSON 模型中统一、无歧义。

| 字段 | 层级 | 类型 | 说明 |
|------|------|------|------|
| `source_table` | dimension | 可选 | 用户期望的字段来源表 |
| `relation_type` | dimension / filter | 可选 | 关系角色选择 |
| `allow_transitive` | dimension / global | 可选 | 允许传递性 JOIN |
| `allow_grain_expansion` | dimension / metric / global | 可选 | 允许粒度膨胀（风险自担） |

---

## 5. 测试策略扩展

### 5.1 必测场景

| # | 场景 | 预期结果 |
|---|------|----------|
| 1 | 包含 1:N 关系的查询 | 系统拒绝，抛出 `UnsafeJoinPathError` |
| 2 | `allow_grain_expansion=true` 后，1:N 路径 | 可正常生成 JOIN，但日志含高风险警告 |
| 3 | UNION 策略中 alias 映射 | 多实体、不同日期字段正确对齐到同一别名列 |
| 4 | 传递性路径发现时，自动跳过 1:N | BFS 不进入 1:N 关系，除非膨胀许可开启 |
| 5 | 多路径去重 | `(entity_id, to_table)` 作为去重键生效 |
| 6 | 用户指定 `source_table` 但不匹配 | 报错 `SourceTableNotFoundError` |

### 5.2 边缘测试

| # | 场景 | 预期结果 |
|---|------|----------|
| 1 | `source_table` 与 `to_table` 不匹配 | 报错 |
| 2 | BFS 中 `max_hops` 边界 | 超过最大跳数时停止搜索 |
| 3 | BFS 循环检测 | 检测到循环时跳过，不进入死循环 |
| 4 | UNION 子查询中，某实体无对应 alias | 填充 `NULL`，类型兼容 |
| 5 | Alias 类型不兼容 | 报错 `AliasTypeIncompatibleError` |

---

## 6. 实施顺序建议

### Phase 2：多表维度与关系角色（集成 1:N 过滤 + source_table 统一）

1. **集成 1:N 过滤逻辑**：
   - `select_best_path`：过滤掉含 1:N 的路径
   - `select_best_transitive_path`：同上

2. **统一 source_table**：
   - 弃用 `preferred_to_table`
   - 更新 `select_join_path` 签名

### Phase 3：传递性 JOIN（内置 1:N 跳过）

1. **BFS 传递性 JOIN**：
   - 扩展邻居时，直接跳过 `cardinality == "1:N"` 的关系
   - 除非 `allow_grain_expansion=true`

### Phase 4：多实体指标查询（粒度校验 + alias 映射）

1. **JOIN 策略粒度校验**：
   - `validate_grain`：强制校验事实表 JOIN 的粒度
   - 1:N 关系自动拒绝

2. **UNION 策略 alias 映射**：
   - 实现 `build_alias_map`
   - 实现 `validate_alias_compatibility`
   - 实现 `generate_union_subquery`

3. **`allow_grain_expansion` 全局开关**：
   - 插入到 Query DSL 全局选项
   - 日志系统区分"安全自动选择"、"高风险用户选择"、"系统拒绝"

### 跨阶段要求

日志系统应能区分不同等级的路径决策事件：
- **INFO**: 安全自动选择的路径
- **WARNING**: 高风险用户选择（`allow_grain_expansion=true`）
- **ERROR**: 系统拒绝的路径（1:N 被阻止）

---

## 7. 附录

### 7.1 粒度膨胀防护决策流程

```
用户查询
    ↓
是否需要跨实体 JOIN？
    ↓
是 → 检查路径 cardinality
    ↓
存在 1:N？
    ↓
是 → allow_grain_expansion=true？
    ↓
    否 → 抛出 UnsafeJoinPathError，建议 UNION 策略
    是 → 生成 JOIN SQL，附带高风险警告
    ↓
否（1:1 或 N:1）→ 正常生成 JOIN SQL
```

### 7.2 关键变化对比（v5.0 vs v5.1）

| 方面 | v5.0 | v5.1 |
|------|------|------|
| **1:N 路径处理** | 文档提及需避免，但未明确系统行为 | **默认禁止，显式允许** |
| **粒度膨胀防护** | 依赖建模者自觉 | **系统强制校验，自动阻止** |
| **UNION alias 映射** | 伪代码有歧义 | **明确反查逻辑，填充 NULL** |
| **source_table** | 存在多种命名变体 | **统一命名，明确语义** |
| **日志分级** | 未提及 | **安全/高风险/拒绝三级** |

---

> 本方案基于 v5.0 终稿，核心变化是**数据准确性绝对优先**：系统默认阻止粒度膨胀，高级灵活性需显式确认，消除一切可能导致聚合结果错误的静默行为。
