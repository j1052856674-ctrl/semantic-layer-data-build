# 语义层 JOIN 关系重构方案（v3.0）

> 版本: v3.0
> 日期: 2026-07-06
> 状态: 设计稿（待评审）
> 前序版本: v1.0（已废弃）、v2.0（已反思）

---

## 变更记录

| 版本 | 日期 | 变更内容 |
|------|------|----------|
| v1.0 | 2026-07-06 | 初始方案：Table/Metric/Ontology 三层都定义 JOIN 关系 |
| v2.0 | 2026-07-06 | 重构方案：JOIN 关系收拢到 Ontology 一层，Metric 回归纯度量 |
| **v3.0** | **2026-07-06** | **完善方案：解决 v2.0 的4个模糊地带，增加字段血缘、路径优先级、MVP 边界等** |

---

## 1. 核心设计原则

### 1.1 单一事实源（Single Source of Truth）

**关系只定义一次，在 Ontology 层。**

业务关系（如"订单属于用户"）是稳定的、本质的。物理表只是这种关系的**实现方式之一**。

### 1.2 职责分离（Separation of Concerns）

| 层级 | 职责 | 不该做的事 |
|------|------|-----------|
| **Ontology** | 定义实体及实体间关系 | 不定义物理字段的具体类型 |
| **Table** | 定义物理表的元数据 | 不定义关系 |
| **Metric** | 定义度量、聚合、过滤规则 | 不定义 JOIN |
| **Query** | 定义需要的指标和维度 | 不生成 SQL |
| **SQL Generator** | 根据实体关系图推导 JOIN 路径 | 不定义关系 |

### 1.3 动态推导（Dynamic Resolution）

**JOIN 不是指标的属性，而是查询的上下文。**

同一指标 `metric.成交总金额`，在不同查询中可以 JOIN 不同维度表，无需定义新指标。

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

# 实体字段（新增：解决"字段血缘"问题）
fields:
  - name: forder_id
    semantic_type: 业务主键
    description: 订单唯一标识
    source_tables:               # 该字段存在于哪些表
      - table.ord.order_wide
      - table.eco.order_detail
    primary_source: table.ord.order_wide  # 默认从哪张表取
    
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
    paths:                       # 从订单实体到用户实体的所有物理路径（新增：支持多路径）
      - id: path_order_user_detail
        from_table: table.ord.order_wide
        to_table: table.usr.user_detail
        conditions:
          - left_field: fuid
            right_field: fuid
            operator: "="
        priority: 1               # 路径优先级（新增：解决"多路径冲突"问题）
        required_context: []      # 无特殊上下文要求
        cost_hint:                # 性能提示（新增）
          has_index: true
          selectivity: 0.8
        
      - id: path_order_user_tags
        from_table: table.eco.order_detail
        to_table: table.usr.user_basic_tags
        conditions:
          - left_field: fuid
            right_field: uid
            operator: "="
        priority: 2
        required_context:
          - dimension: "user.tags"
        cost_hint:
          has_index: false
          selectivity: 0.5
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
        required_context: []
        cost_hint:
          has_index: true
          selectivity: 0.9
    cardinality: N:1
    description: "订单关联商品"
```

**设计要点**：

1. **`tables` 带 role**：区分 `primary_fact`（主事实表）、`fact`（备选事实表）、`dimension`（维度表）
2. **`fields` 带 `source_tables`**：解决"字段在哪张表"问题
3. **`paths` 带 `priority`**：解决"多路径冲突"问题，数字越小优先级越高
4. **`required_context`**：标记路径生效的前提条件
5. **`cost_hint`**：提供性能提示，辅助 SQL 生成器选择最优路径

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

**变化点**：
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
3. **`measure` 结构化**：明确定义度量字段、聚合方式、单位
4. **移除 `join_tables` 和 `group_by`**：JOIN 由查询时动态推导

### 2.4 Rule 层（增加实体归属）

```yaml
# rule.ord.order_trade_success.yml
id: rule.ord.order_trade_success
name: 交易订单成功/成交判定

# 归属实体（新增）
entity: ont.entity.order            # 该规则适用于哪个实体

# SQL 条件
sql: forder_state >= 360
description: 交易订单中 350 表示二审通过，>=360 才是放款成功/交易成功

# 适用的表（可选，用于校验）
applicable_tables:
  - table.ord.order_wide
  - table.eco.order_detail

# 涉及的字段
fields:
  - forder_state

# 元数据
status: draft
version: 1.0.0
created_at: '2026-07-03T14:23:01Z'
updated_at: '2026-07-03T14:23:01Z'
updated_by: system
```

**设计要点**：
- 新增 `entity` 字段，明确规则适用的实体
- 新增 `applicable_tables`，用于校验规则是否适用于特定表

---

## 3. SQL 生成逻辑

### 3.1 输入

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
      "alias": "年龄段"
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

### 3.2 推导步骤

**Step 1: 确定主实体**

```
metric.成交总金额 → entity: ont.entity.order
```

**Step 2: 确定事实表**

```
metric.成交总金额.fact_table = table.ord.order_wide
（如果未指定，使用 ont.entity.order 的 primary_fact 表）
```

**Step 3: 确定所有涉及的实体**

```
主实体：ont.entity.order
维度实体：ont.entity.user（来自 dimensions）
涉及实体集合：{ont.entity.order, ont.entity.user}
```

**Step 4: 在实体关系图中找路径**

```
查询 ont.entity.order 的 relationships：
  - target: ont.entity.user
    paths:
      - id: path_order_user_detail
        from_table: table.ord.order_wide    ← 匹配 fact_table
        to_table: table.usr.user_detail
        conditions: [{left: fuid, right: fuid}]
        priority: 1                          ← 选择优先级最高的路径
```

**Step 5: 生成 SQL**

```sql
SELECT 
    u.age_group AS 年龄段,
    SUM(o.ftotal_amount) AS 成交总金额
FROM dp_fk_mart.fkfx_order_detail o           -- 主事实表
LEFT JOIN dp_fk_mart.fkfx_user_detail u       -- 维度表（通过实体关系推导）
    ON o.fuid = u.fuid                          -- JOIN 条件（来自 Ontology 关系）
WHERE o.faccount_date = '2026-07-05'            -- 时间过滤
  AND o.forder_state >= 360                      -- rule: order_trade_success
  AND o.fis_test_order = 0                       -- rule: exclude_test_order
GROUP BY u.age_group                             -- 维度分组
```

### 3.3 路径选择算法

```python
def select_join_path(from_entity, to_entity, fact_table, context):
    """
    选择最优的 JOIN 路径
    
    Args:
        from_entity: 起始实体（如 ont.entity.order）
        to_entity: 目标实体（如 ont.entity.user）
        fact_table: 起始事实表（如 table.ord.order_wide）
        context: 查询上下文（如维度列表）
    
    Returns:
        最优路径（包含 from_table, to_table, conditions）
    """
    # 1. 获取所有候选路径
    paths = from_entity.get_relationships(to_entity)
    
    # 2. 过滤：只保留 from_table 匹配 fact_table 的路径
    candidates = [p for p in paths if p.from_table == fact_table]
    
    # 3. 过滤：检查 required_context
    candidates = [p for p in candidates if p.meets_context(context)]
    
    # 4. 排序：按 priority 升序
    candidates.sort(key=lambda p: p.priority)
    
    # 5. 选择：返回 priority 最小的路径
    if not candidates:
        raise NoJoinPathError(f"无法从 {from_entity} 到达 {to_entity}")
    
    best = candidates[0]
    
    # 6. 校验：如果有多个路径 priority 相同，报错
    if len(candidates) > 1 and candidates[0].priority == candidates[1].priority:
        raise AmbiguousJoinPathError(f"存在多条优先级相同的路径", candidates[:2])
    
    return best
```

---

## 4. 已解决的 4 个模糊地带

### 4.1 实体多表问题（已解决）

**问题**：`ftotal_amount` 可能存在于 `order_wide` 和 `order_detail`，SQL 生成器无法确定从哪张表取数。

**解决方案**：
- 在 Ontology 实体中定义 `fields.source_tables` 和 `primary_source`
- 在 Metric 中可选指定 `fact_table`
- 默认从 `primary_source` 取数

```yaml
ont.entity.order:
  fields:
    - name: ftotal_amount
      source_tables:
        - table.ord.order_wide
        - table.eco.order_detail
      primary_source: table.ord.order_wide  # 默认从此表取数

metric.成交总金额:
  entity: ont.entity.order
  fact_table: table.ord.order_wide          # 可选：显式指定事实表
  measure:
    field: ftotal_amount
```

### 4.2 起始表选择逻辑（已解决）

**问题**：Metric 未显式指定表时，路径匹配无法执行。

**解决方案**：
- Metric 可选 `fact_table` 字段
- 未指定时，默认使用实体的 `primary_fact` 表
- SQL 生成器在推导路径前，先确定起始事实表

```yaml
metric.成交总金额:
  entity: ont.entity.order
  fact_table: table.ord.order_wide          # 显式指定
  # 或
  # 不指定 fact_table，默认使用 ont.entity.order 的 primary_fact 表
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
          from_table: table.ord.order_wide
          to_table: table.usr.user_detail
          priority: 1                        # 首选路径
        - id: path_user_tags
          from_table: table.eco.order_detail
          to_table: table.usr.user_basic_tags
          priority: 2                        # 备选路径
```

### 4.4 多事实表 JOIN（已明确边界）

**问题**：当前方案只讨论了星型模型，未处理多事实表 JOIN（星系模型）。

**解决方案**：
- **MVP 明确不支持多事实表 JOIN**
- 只支持：单事实表 + 多维度表（星型模型）
- 未来扩展：通过共享维度实体连接多个事实表

```yaml
# MVP 限制
supported:
  - 单事实表 + 多维度表（星型模型）
  - LEFT JOIN / INNER JOIN

not_supported:
  - 多事实表 JOIN（星系模型）
  - 递归 JOIN（实体自身关联自身）
  - 多对多关系（需中间表）
```

---

## 5. 自我审视：其他问题与改进

### 5.1 字段血缘追踪

**问题**：`ftotal_amount` 在 `order_wide` 和 `order_detail` 中可能含义不同。

**解决方案**：
- 在 Ontology 实体中统一定义字段语义
- 在 Table 中保持物理信息纯粹

```yaml
ont.entity.order:
  fields:
    - name: ftotal_amount
      semantic_type: 金额
      unit: 分
      description: 订单总金额（含优惠前）
      source_tables:
        - table.ord.order_wide
        - table.eco.order_detail
      primary_source: table.ord.order_wide
```

### 5.2 性能考虑

**问题**：动态推导 JOIN 可能导致性能问题。

**解决方案**：
- 在 `join_paths` 中增加 `cost_hint`
- SQL 生成后自动执行 EXPLAIN
- 建立慢查询监控

```yaml
join_paths:
  - from_table: table.ord.order_wide
    to_table: table.usr.user_detail
    conditions: [{left: fuid, right: fuid}]
    cost_hint:
      has_index: true
      selectivity: 0.8
      avg_rows: 1000000
```

### 5.3 向后兼容

**问题**：现有大量基于 `table_id` 的 Metric。

**解决方案**：
- 过渡期支持双模式：
  - 旧 Metric（有 `table_id` 无 `entity`）：继续使用 `table_id`，不自动推导 JOIN
  - 新 Metric（有 `entity` 无 `table_id`）：使用实体关系推导
- 编写自动转换脚本

---

## 6. 实施计划

### Phase 1: 核心模型重构（1 周）

**目标**：修改模型定义，支持新方案

**文件**：
- `src/models/ontology.py` — 添加 `tables`（带 role）、`fields`（带 source_tables）、`relationships`（带 priority）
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
3. 在实体关系图中找最短路径
4. 生成 JOIN SQL

### Phase 3: 配置补全（3 天）

**目标**：为现有 Ontology 补充 `tables`、`fields`、`relationships`

**文件**：
- `config/ontologies/*.yml` — 补充新字段
- `config/metrics/*.yml` — 转换为新格式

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

## 7. 风险评估

| 风险 | 等级 | 说明 | 缓解措施 |
|------|------|------|----------|
| 模型变更范围大 | 中 | 涉及 Ontology/Table/Metric/Rule 四层模型 | 分阶段实施，先模型后配置 |
| 旧数据迁移复杂 | 中 | 现有 Metric 格式需转换 | 编写自动转换脚本，双模式共存 |
| 路径推导性能 | 低 | 实体关系图查询可能有性能问题 | 缓存实体关系图，预计算最短路径 |
| 路径选择歧义 | 低 | 多条路径时可能选错 | 强制唯一 `priority: 1` 路径，否则报错 |
| 字段血缘不准确 | 低 | `source_tables` 可能遗漏 | 自动扫描表字段，人工校验 |

---

## 8. 附录

### 8.1 术语表

| 术语 | 定义 |
|------|------|
| **Entity** | 业务实体，如订单、用户、商品 |
| **Table** | 物理表，如 `table.ord.order_wide` |
| **Metric** | 指标，如 `metric.成交总金额` |
| **Rule** | 业务规则，如 `rule.ord.order_trade_success` |
| **Relationship** | 实体间关系，如订单 `placed_by` 用户 |
| **Path** | 实体关系的物理实现路径，包含 from_table、to_table、conditions |
| **Primary Fact Table** | 实体的主事实表，默认取数表 |
| **Dimension Table** | 维度属性来源表 |
| **Priority** | 路径优先级，数字越小优先级越高 |

### 8.2 参考文档

- `docs/three-layer-join-support-v2.md` — v2.0 方案
- `data/governance/domain-definitions.md` — Domain 定义
- `docs/standards/Ontology建模标准.md` — Ontology 建模标准

---

> 本方案基于 v2.0 的深刻反思，核心变化是解决了 4 个模糊地带，明确了 MVP 边界，增加了字段血缘和路径优先级机制。
