# 语义层三层 JOIN 关系支持方案

> 版本: v1.0
> 日期: 2026-07-06
> 状态: 设计稿（待评审）

---

## 1. 设计目标

支持语义层 SQL 生成中的多表 JOIN 查询，通过三层（Table → Metric → Ontology）关系定义，实现：

1. **物理层（Table）**：定义表之间的标准 JOIN 关系
2. **指标层（Metric）**：定义指标需要的 JOIN 表和条件
3. **语义层（Ontology）**：定义实体之间的业务关系

---

## 2. 三层关系设计

### 2.1 Table 层（物理层）

**作用**：定义表与表之间的物理 JOIN 关系

**新增字段**：
```yaml
# table.ord.order_wide.yml
id: table.ord.order_wide
name: 订单宽表
# ... 现有字段 ...

# 新增：表关系定义
relationships:
  - target_table: table.usr.user_detail    # 目标表
    relation_name: "placed_by"             # 关系名称（可选）
    join_type: LEFT                         # JOIN类型：INNER/LEFT/RIGHT/FULL
    join_conditions:                        # JOIN条件（支持多字段）
      - left_field: fuid
        right_field: fuid
        operator: "="
    cardinality: "1:1"                      #  Cardinality：1:1, 1:N, N:1
    description: "订单表通过fuid关联用户表"
    
  - target_table: table.eco.order_detail
    relation_name: "order_detail"
    join_type: LEFT
    join_conditions:
      - left_field: forder_id
        right_field: forder_id
        operator: "="
    cardinality: "1:1"
    description: "订单宽表关联订单详情表"
```

**模型定义**（`src/models/table.py`）：
```python
class TableRelationship(BaseModel):
    target_table: str              # 目标表ID
    relation_name: Optional[str] = None  # 关系名称
    join_type: str = "LEFT"        # JOIN类型
    join_conditions: List[dict] = Field(default_factory=list)  # JOIN条件
    cardinality: Optional[str] = None  # Cardinality
    description: Optional[str] = None   # 描述

class Table(BaseModel):
    # ... 现有字段 ...
    relationships: List[TableRelationship] = Field(default_factory=list)  # 新增
```

### 2.2 Metric 层（指标层）

**作用**：定义指标计算时需要 JOIN 的表和条件

**新增字段**：
```yaml
# metric.成交总金额.yml
id: metric.成交总金额
name: 成交总金额
# ... 现有字段 ...

# 新增：指标JOIN定义
join_tables:
  - table_id: table.usr.user_detail       # 需要JOIN的表
    join_type: LEFT                        # JOIN类型
    join_conditions:                       # JOIN条件
      - left_field: fuid
        right_field: fuid
        operator: "="
    required: true                         # 是否必须JOIN
    description: "关联用户表获取用户维度信息"
    
  - table_id: table.eco.order_scene
    join_type: LEFT
    join_conditions:
      - left_field: forder_id
        right_field: forder_id
        operator: "="
    required: false                        # 可选JOIN
    description: "关联场景表（可选）"
```

**模型定义**（`src/models/metric.py`）：
```python
class MetricJoin(BaseModel):
    table_id: str                  # JOIN目标表ID
    join_type: str = "LEFT"        # JOIN类型
    join_conditions: List[dict] = Field(default_factory=list)  # JOIN条件
    required: bool = True          # 是否必须JOIN
    description: Optional[str] = None   # 描述

class Metric(BaseModel):
    # ... 现有字段 ...
    join_tables: List[MetricJoin] = Field(default_factory=list)  # 新增
```

### 2.3 Ontology 层（语义层）

**作用**：定义实体之间的业务关系，不直接涉及物理表

**新增字段**：
```yaml
# ont.entity.order.yml
id: ont.entity.order
name: 订单实体
type: Entity
# ... 现有字段 ...

# 新增：实体关系定义
relationships:
  - target: ont.entity.user       # 目标实体
    relation_type: "placed_by"     # 关系类型
    join_keys:                      # 关联键
      - left_field: fuid
        right_field: fuid
        operator: "="
    cardinality: "N:1"             # Cardinality
    description: "订单由用户发起"
    
  - target: ont.entity.product_offering
    relation_type: "uses_product"
    join_keys:
      - left_field: fproduct_id
        right_field: product_id
        operator: "="
    cardinality: "N:1"
    description: "订单关联商品"
```

**模型定义**（`src/models/ontology.py`）：
```python
class OntologyRelationship(BaseModel):
    target: str                    # 目标实体ID
    relation_type: str             # 关系类型
    join_keys: List[dict] = Field(default_factory=list)  # 关联键
    cardinality: Optional[str] = None  # Cardinality
    description: Optional[str] = None   # 描述

class Ontology(BaseModel):
    # ... 现有字段 ...
    relationships: List[OntologyRelationship] = Field(default_factory=list)  # 新增
```

---

## 3. SQL 生成逻辑

### 3.1 单表查询（现有逻辑）

```sql
SELECT SUM(ftotal_amount) AS 成交额
FROM dp_fk_mart.fkfx_order_detail
WHERE faccount_date = '2026-07-05'
  AND forder_state >= 360
```

### 3.2 多表 JOIN 查询（新增逻辑）

**输入**：
- metric: `metric.成交总金额`
- table: `table.ord.order_wide`
- join_tables: 
  - `table.usr.user_detail`（通过 fuid）
  - `table.eco.order_scene`（通过 forder_id，可选）

**生成 SQL**：
```sql
SELECT 
    SUM(o.ftotal_amount) AS 成交额
FROM dp_fk_mart.fkfx_order_detail o
LEFT JOIN dp_fk_mart.fkfx_user_detail u ON o.fuid = u.fuid
LEFT JOIN lx_dwd.dwd_ord_eco_order_scene s ON o.forder_id = s.forder_id
WHERE o.faccount_date = '2026-07-05'
  AND o.forder_state >= 360
```

### 3.3 带维度聚合的 JOIN 查询

**输入**：
- metric: `metric.成交总金额`
- table: `table.ord.order_wide`
- join_tables: `table.usr.user_detail`
- group_by: `age_group`

**生成 SQL**：
```sql
SELECT 
    u.age_group,
    SUM(o.ftotal_amount) AS 成交额
FROM dp_fk_mart.fkfx_order_detail o
LEFT JOIN dp_fk_mart.fkfx_user_detail u ON o.fuid = u.fuid
WHERE o.faccount_date = '2026-07-05'
  AND o.forder_state >= 360
GROUP BY u.age_group
```

---

## 4. 三层关系的一致性保障

### 4.1 校验规则

| 层级 | 校验内容 | 校验时机 |
|------|----------|----------|
| Table | target_table 必须存在 | 保存时 |
| Table | join_conditions 中的字段必须存在于对应表中 | 保存时 |
| Metric | table_id 和 join_tables 不能重复 | 保存时 |
| Metric | join_tables 中的 table_id 必须存在 | 保存时 |
| Ontology | target 必须存在 | 保存时 |
| Ontology | join_keys 中的字段必须在对应实体的 key_fields 中 | 保存时 |

### 4.2 三层关系的一致性

**约束**：
1. **Metric JOIN 必须是 Table JOIN 的子集**
   - Metric 的 `join_tables` 中的表必须在主表的 `relationships` 中存在
   - 如果 Metric 需要 JOIN 一个表，但主表没有定义该关系，需要报错

2. **Ontology 关系映射到物理表**
   - Ontology 的 `relationships` 定义了实体关系
   - Table 的 `relationships` 是 Ontology 关系的物理实现
   - 如果 Ontology 定义了关系但 Table 没有实现，需要警告

---

## 5. 实施计划

### Phase 1: 模型扩展（1-2天）

**文件**：
- `src/models/table.py` — 添加 `TableRelationship`
- `src/models/metric.py` — 添加 `MetricJoin`
- `src/models/ontology.py` — 添加 `OntologyRelationship`

**校验**：
- `src/models/rule.py` — 添加 JOIN 条件校验
- `src/models/metric.py` — 添加 `join_tables` 校验

### Phase 2: 配置补全（2-3天）

**文件**：
- `config/tables/*.yml` — 补充 `relationships` 字段
- `config/metrics/*.yml` — 补充 `join_tables` 字段
- `config/ontologies/*.yml` — 补充 `relationships` 字段

**示例**：
```yaml
# table.ord.order_wide.yml
relationships:
  - target_table: table.usr.user_detail
    join_type: LEFT
    join_conditions:
      - left_field: fuid
        right_field: fuid
        operator: "="
```

### Phase 3: SQL 生成器升级（2-3天）

**文件**：
- `src/services/sql_builder.py`（新建或修改）

**逻辑**：
1. 解析 Metric 的 `table_id` 和 `join_tables`
2. 获取主表和 JOIN 表的物理实例
3. 生成 JOIN 条件
4. 应用 Rule 过滤条件
5. 生成完整 SQL

### Phase 4: API 升级（1-2天）

**新增端点**：
- `GET /api/v1/config/tables/{table_id}/relationships` — 获取表关系
- `GET /api/v1/config/metrics/{metric_id}/join-tables` — 获取指标JOIN定义

### Phase 5: 验证测试（1-2天）

**测试场景**：
1. 单表查询（无 JOIN）
2. 两表 JOIN（INNER/LEFT）
3. 多表 JOIN（3+ 表）
4. JOIN + GROUP BY
5. JOIN + 子查询

---

## 6. 风险评估

### 6.1 风险点

| 风险 | 等级 | 说明 |
|------|------|------|
| 配置补全工作量大 | 中 | 需要为所有表补充 relationships |
| 历史数据兼容性 | 低 | 新增字段不影响现有数据 |
| JOIN 性能问题 | 中 | 需要确保 JOIN 条件有索引支持 |
| 循环 JOIN 风险 | 低 | 需要校验循环依赖 |

### 6.2 缓解措施

1. **分阶段实施**：先支持最常见的 2-3 个 JOIN 场景
2. **自动化工具**：编写脚本自动生成 relationships（基于字段名推断）
3. **性能监控**：在 SQL 生成时添加性能提示

---

## 7. 示例：完整的 Metric + JOIN 配置

```yaml
# metric.成交总金额_按年龄段.yml
id: metric.成交总金额_按年龄段
name: 成交总金额（按年龄段）
description: 按用户年龄段汇总的成交金额
grain: order_id
table_id: table.ord.order_wide
value_field: ftotal_amount
unit: 分
ontology_id: ont.entity.order

# 关联规则
rule_ids:
  - rule.ord.order_trade_success
  - rule.ord.exclude_test_order

# 新增：JOIN表
join_tables:
  - table_id: table.usr.user_detail
    join_type: LEFT
    join_conditions:
      - left_field: fuid
        right_field: fuid
        operator: "="
    required: true
    description: "关联用户表获取年龄段信息"

# 分组维度（新增）
group_by:
  - field: age_group
    source_table: table.usr.user_detail
    description: "用户年龄段"
```

**生成的 SQL**：
```sql
SELECT 
    u.age_group AS 年龄段,
    SUM(o.ftotal_amount) AS 成交总金额
FROM dp_fk_mart.fkfx_order_detail o
LEFT JOIN dp_fk_mart.fkfx_user_detail u ON o.fuid = u.fuid
WHERE o.faccount_date = '2026-07-05'
  AND o.forder_state >= 360
  AND o.fis_test_order = 0
GROUP BY u.age_group
```

---

## 8. 下一步行动

### 需要您决策的问题

1. **实施范围**：是否所有表都需要补充 relationships？还是只支持最常用的 5-10 个 JOIN 场景？
2. **JOIN 类型**：是否支持所有 JOIN 类型（INNER/LEFT/RIGHT/FULL），还是只支持 LEFT JOIN？
3. **维度聚合**：是否支持在 Metric 级别定义 `group_by`？
4. **实施优先级**：先实施 Table 层、Metric 层还是 Ontology 层？

### 我的建议

1. **短期（1-2周）**：
   - 实施 Table 层 + Metric 层的 JOIN 支持
   - 补充最常用的 5-10 个 JOIN 关系
   - 支持 LEFT JOIN 和 INNER JOIN

2. **中期（1个月）**：
   - 补充所有表的 relationships
   - 实施 Ontology 层的关系定义
   - 添加 JOIN 性能监控

3. **长期（3个月）**：
   - 支持复杂的子查询和嵌套 JOIN
   - 支持动态的 JOIN 条件推导
   - 实现 JOIN 优化（基于 Cardinality）

---

> 本方案是活文档，随实施进展持续更新。
