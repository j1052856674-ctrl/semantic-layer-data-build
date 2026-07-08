# 语义层 JOIN 关系重构方案（v2.0）

> 版本: v2.0
> 日期: 2026-07-06
> 状态: 设计稿（待评审）
> 基于 v1.0 的反思与重构

---

## 1. 核心问题回顾

v1.0 方案存在以下致命缺陷：

| 问题 | 影响 | 根因 |
|------|------|------|
| **关系三处冗余** | 维护地狱，一处变更需改三处 | Table/Metric/Ontology 都定义 JOIN 条件 |
| **Metric 职责混杂** | 指标爆炸，每个维度组合需新指标 | Metric 里写了 join_tables 和 group_by |
| **Table 层越权** | 物理层与语义层耦合 | Table 定义了业务关系而非纯物理信息 |
| **不可扩展** | 10表×20维度×100指标 = 上千条关系 | 关系条目数随指标数线性增长 |

**根本原因**：没有区分"关系定义"与"关系使用"，没有建立"语义层是物理层的抽象"这一原则。

---

## 2. 新方案核心原则

### 2.1 单一事实源（Single Source of Truth）

**关系只定义一次，在 Ontology 层。**

业务关系（如"订单属于用户"）是稳定的、本质的。物理表（如 `table.ord.order_wide`）只是这种关系的**实现方式之一**。因此：

- ✅ Ontology 定义：**订单** `placed_by` **用户**
- ❌ Table 不定义：订单表 `fuid` 关联用户表 `fuid`
- ❌ Metric 不定义：此指标需要 JOIN 用户表

### 2.2 职责分离（Separation of Concerns）

| 层级 | 职责 | 不该做的事 |
|------|------|-----------|
| **Ontology** | 定义实体及实体间关系 | 不定义物理字段 |
| **Table** | 定义物理表的元数据 | 不定义关系 |
| **Metric** | 定义度量、聚合、过滤规则 | 不定义 JOIN |
| **Query** | 定义需要的指标和维度 | 不生成 SQL |
| **SQL Generator** | 根据实体关系图推导 JOIN 路径 | 不定义关系 |

### 2.3 动态推导（Dynamic Resolution）

**JOIN 不是指标的属性，而是查询的上下文。**

- 同一指标 `metric.成交总金额`，在不同查询中可以 JOIN 不同维度表
- "按年龄段查询成交额" → JOIN `table.usr.user_detail`
- "按地域查询成交额" → JOIN `table.usr.user_region`
- Metric 本身不知道、也不关心会被 JOIN 到哪些表

---

## 3. 新方案架构

### 3.1 Ontology 层（唯一关系源）

```yaml
# ont.entity.order.yml
id: ont.entity.order
name: 订单实体
type: Entity

# 关键字段
key_fields:
  - forder_id

# 实体关系（唯一真相源）
relationships:
  - target: ont.entity.user
    relation_type: placed_by
    join_paths:                       # 从订单实体到用户实体的所有物理路径
      - from_table: table.ord.order_wide
        to_table: table.usr.user_detail
        conditions:
          - left_field: fuid
            right_field: fuid
        is_primary: true              # 首选路径
      - from_table: table.eco.order_detail
        to_table: table.usr.user_basic_tags
        conditions:
          - left_field: fuid
            right_field: uid
        is_primary: false
    cardinality: N:1
    description: "订单由用户发起"
    
  - target: ont.entity.product_offering
    relation_type: uses_product
    join_paths:
      - from_table: table.ord.order_wide
        to_table: table.eco.product_info
        conditions:
          - left_field: fproduct_id
            right_field: product_id
        is_primary: true
    cardinality: N:1
    description: "订单关联商品"
```

**设计要点**：

1. **join_paths 是列表**：同一实体关系可以有多个物理实现路径（如订单表和用户表可能有多个关联路径）
2. **is_primary 标记首选路径**：SQL 生成器优先使用 `is_primary: true` 的路径
3. **关系在实体间定义，而非表间**：`ont.entity.order` → `ont.entity.user`，而非 `table.ord.order_wide` → `table.usr.user_detail`

### 3.2 Table 层（纯物理描述）

```yaml
# table.ord.order_wide.yml
id: table.ord.order_wide
name: 订单宽表
logical_name: 订单宽表
aliases:
  - 订单宽表
  - 订单明细

# 物理实例
physical_instances:
  - physical_name: dp_fk_mart.fkfx_order_detail
    engine: hive
    database: dp_fk_mart
    role: primary
  - physical_name: dp_fk_mart.fkfx_order_detail
    engine: starrocks
    database: dp_fk_mart
    role: secondary

# 字段列表（不含关系信息！）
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

# 粒度
grain: forder_id
grain_description: "一行一个订单"

# 归属实体（新增）
entity: ont.entity.order          # ← 指明这张表实现了哪个实体
```

**变化点**：
- ✅ 移除了 `relationships` 字段
- ✅ 新增了 `entity: ont.entity.order`，表明这张表是订单实体的一种物理实现

### 3.3 Metric 层（纯度量定义）

```yaml
# metric.成交总金额.yml
id: metric.成交总金额
name: 成交总金额
aliases:
  - 成交总金额
  - 成交额
description: 成功/成交订单金额汇总

# 归属实体（新增）
entity: ont.entity.order            # ← 归属实体（取代 table_id）

# 度量信息
measure:
  field: ftotal_amount              # 度量字段
  aggregation: sum                  # 聚合方式
  unit: 分                          # 单位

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
```

**变化点**：
- ✅ 移除了 `table_id`（改为 `entity`，更抽象）
- ✅ 移除了 `join_tables`（JOIN 由查询时动态推导）
- ✅ 新增了 `measure` 结构，明确定义度量字段和聚合方式
- ✅ `rules` 取代 `rule_ids`，更语义化

### 3.4 查询请求（Query）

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
    },
    {
      "entity": "ont.entity.user", 
      "field": "city",
      "alias": "城市"
    }
  ],
  "filters": [
    {
      "field": "faccount_date",
      "operator": "=",
      "value": "2026-07-05"
    }
  ],
  "context": {
    "time_range": "yesterday",
    "exclude_test_order": true
  }
}
```

**设计要点**：
- `metrics`: 指定需要计算的指标
- `dimensions`: 指定分组维度（通过实体+字段定位）
- `filters`: 指定过滤条件
- SQL 生成器自动推导 JOIN 路径

---

## 4. SQL 生成逻辑

### 4.1 输入

```json
{
  "metrics": ["metric.成交总金额"],
  "dimensions": [
    {"entity": "ont.entity.user", "field": "age_group"}
  ],
  "filters": [
    {"field": "faccount_date", "operator": "=", "value": "2026-07-05"}
  ]
}
```

### 4.2 推导步骤

**Step 1: 确定主实体**
- `metric.成交总金额` → `entity: ont.entity.order`
- 主实体 = `ont.entity.order`

**Step 2: 确定所有涉及的实体**
- 主实体：`ont.entity.order`
- 维度实体：`ont.entity.user`（来自 dimensions）
- 涉及实体集合：`{ont.entity.order, ont.entity.user}`

**Step 3: 在实体关系图中找路径**

查询 `ont.entity.order` 的 relationships：
```yaml
relationships:
  - target: ont.entity.user
    join_paths:
      - from_table: table.ord.order_wide
        to_table: table.usr.user_detail
        conditions:
          - left_field: fuid
            right_field: fuid
        is_primary: true
```

找到路径：`ont.entity.order` → `ont.entity.user`

**Step 4: 确定物理表**

- `ont.entity.order` → `table.ord.order_wide`（主表，因为 metric 属于 order 实体）
- `ont.entity.user` → `table.usr.user_detail`（JOIN 表）

**Step 5: 生成 SQL**

```sql
SELECT 
    u.age_group AS 年龄段,
    SUM(o.ftotal_amount) AS 成交总金额
FROM dp_fk_mart.fkfx_order_detail o           -- 主表（order 实体）
LEFT JOIN dp_fk_mart.fkfx_user_detail u       -- 维度表（user 实体）
    ON o.fuid = u.fuid                          -- JOIN 条件
WHERE o.faccount_date = '2026-07-05'            -- 时间过滤
  AND o.forder_state >= 360                      -- rule: order_trade_success
  AND o.fis_test_order = 0                       -- rule: exclude_test_order
GROUP BY u.age_group                             -- 维度分组
```

### 4.3 多维度 JOIN 示例

**查询**：成交额按年龄段和城市分布

**涉及实体**：
- `ont.entity.order`（主实体）
- `ont.entity.user`（年龄维度）
- `ont.entity.region`（城市维度，假设存在）

**实体关系图**：
```
order ──placed_by──► user ──lives_in──► region
```

**生成的 SQL**：
```sql
SELECT 
    u.age_group AS 年龄段,
    r.city AS 城市,
    SUM(o.ftotal_amount) AS 成交总金额
FROM dp_fk_mart.fkfx_order_detail o
LEFT JOIN dp_fk_mart.fkfx_user_detail u ON o.fuid = u.fuid
LEFT JOIN dp_fk_mart.fkfx_user_region r ON u.fuid = r.fuid
WHERE o.faccount_date = '2026-07-05'
  AND o.forder_state >= 360
  AND o.fis_test_order = 0
GROUP BY u.age_group, r.city
```

---

## 5. 优势分析

### 5.1 对比 v1.0

| 维度 | v1.0（旧） | v2.0（新） |
|------|-----------|-----------|
| 关系定义位置 | Table + Metric + Ontology（3处） | 仅 Ontology（1处） |
| 关系维护量 | 指标数 × 维度数 | 实体数 × 实体数 |
| Metric 职责 | 度量 + JOIN + 分组 | 仅度量 |
| JOIN 方式 | 预定义 | 动态推导 |
| 新增维度成本 | 高（需修改 Metric） | 低（查询时指定即可） |
| 可扩展性 | 差 | 好 |

### 5.2 具体优势

**1. 关系维护量大幅降低**

假设：10 个实体，平均每个实体关联 3 个其他实体

- v1.0：每个 Metric 定义 JOIN → 100 个 Metric × 平均 2 个 JOIN = **200 条关系**
- v2.0：仅在 Ontology 定义 → 10 个实体 × 3 个关系 = **30 条关系**
- **降低 85%**

**2. Metric 回归纯粹**

```yaml
# v2.0 Metric 定义
metric.成交总金额:
  entity: order
  measure: ftotal_amount
  aggregation: sum
  rules: [order_trade_success, exclude_test_order]
  
# 无需关心：用什么表、JOIN 谁、按什么分组
```

**3. 查询灵活性**

同一指标可以灵活搭配不同维度，无需定义新指标：

```json
// 查询 1：按年龄段
{"metrics": ["metric.成交总金额"], "dimensions": [{"entity": "user", "field": "age_group"}]}

// 查询 2：按地域
{"metrics": ["metric.成交总金额"], "dimensions": [{"entity": "user", "field": "city"}]}

// 查询 3：按时间
{"metrics": ["metric.成交总金额"], "dimensions": [{"entity": "order", "field": "faccount_date"}]}

// 无需创建：metric.成交总金额_按年龄段、metric.成交总金额_按地域...
```

**4. 变更影响范围小**

当字段改名时（如 `fuid` → `user_id`）：
- v1.0：需修改 Table + Metric + Ontology（3 处）
- v2.0：只需修改 Ontology 中的 join_paths（1 处）

---

## 6. 可能的问题与风险

### 6.1 实体关系图过于简单

**问题**：如果实体关系是简单的星型模型（一个事实表关联多个维度表），v2.0 很合适。但如果存在复杂的网状关系（如订单关联用户、用户关联会员、会员关联等级...），如何确定最优 JOIN 路径？

**解决方案**：
- 引入图算法（如 Dijkstra 最短路径）
- 为每条关系定义权重（cost），优先选择 cost 最低的路径
- 支持手动指定路径（当存在多条等价路径时）

### 6.2 多路径选择歧义

**问题**：`ont.entity.order` 到 `ont.entity.user` 有两条路径：
- 路径 A：`table.ord.order_wide` → `table.usr.user_detail`（通过 `fuid`）
- 路径 B：`table.eco.order_detail` → `table.usr.user_basic_tags`（通过 `uid`）

当 Metric 属于 `ont.entity.order` 时，应该选哪条路径？

**解决方案**：
- 优先选择 `is_primary: true` 的路径
- 如果 Metric 指定了 `preferred_table: table.ord.order_wide`，则优先使用该表相关的路径
- 如果仍无法确定，报错并要求用户指定

### 6.3 性能不可控

**问题**：动态推导 JOIN 可能导致性能问题（如选择了不合适的表、缺少索引等）。

**解决方案**：
- 为每条 join_path 添加 `cost_hint`（如索引情况、数据量等）
- SQL 生成后添加 EXPLAIN 验证步骤
- 建立慢查询监控，自动标记问题 JOIN

### 6.4 回退兼容性

**问题**：现有系统有大量基于 `table_id` 的 Metric，如何兼容？

**解决方案**：
- 过渡期支持双模式：
  - 旧 Metric（有 `table_id` 无 `entity`）：继续使用 `table_id`，不自动推导 JOIN
  - 新 Metric（有 `entity` 无 `table_id`）：使用实体关系推导
- 逐步迁移旧 Metric 到新格式

---

## 7. 实施建议

### 7.1 优先级

| 阶段 | 任务 | 优先级 | 工期 |
|------|------|--------|------|
| **Phase 1** | Ontology 模型扩展（添加 relationships 和 join_paths） | 高 | 2-3天 |
| **Phase 2** | Table 模型调整（添加 entity 字段，移除 relationships） | 高 | 1-2天 |
| **Phase 3** | Metric 模型重构（添加 measure/entity，移除 table_id/join_tables） | 高 | 2-3天 |
| **Phase 4** | SQL 生成器升级（支持实体关系图推导） | 高 | 3-5天 |
| **Phase 5** | 数据迁移（旧 Metric 格式 → 新 Metric 格式） | 中 | 2-3天 |
| **Phase 6** | 测试验证（单维度、多维度、复杂路径等） | 高 | 2-3天 |

### 7.2 最小可行版本（MVP）

**Phase 1 的最小范围**：
1. 只支持简单的星型模型 JOIN（一个事实表 + N 个维度表）
2. 只支持 LEFT JOIN
3. 不支持多事实表 JOIN
4. 不支持递归 JOIN（如订单 → 用户 → 上级 → 上上级）

### 7.3 与现有系统的兼容性

**过渡期策略**：
- 保留现有 `table_id` 字段，但标记为 deprecated
- 新增 `entity` 字段，优先使用
- 如果 Metric 同时有 `table_id` 和 `entity`，优先使用 `entity`
- 逐步将旧 Metric 迁移到新格式

---

## 8. 下一步行动

### 需要决策的问题

1. **实体范围**：是否所有表都需要映射到实体？还是只有核心事实表/维度表需要？
2. **JOIN 类型**：MVP 阶段是否只支持 LEFT JOIN？
3. **路径选择**：当存在多条路径时，优先选择 `is_primary` 的路径，还是让用户指定？
4. **性能监控**：是否需要在 SQL 生成后自动执行 EXPLAIN？
5. **过渡策略**：旧 Metric 的 `table_id` 如何处理？（保留双模式 / 强制迁移 / 自动转换）

### 我的建议

1. **先实施 MVP**：支持简单的星型模型 LEFT JOIN，验证方案可行性
2. **保留双模式**：新旧 Metric 格式共存，降低迁移风险
3. **逐步迁移**：每次只迁移一批 Metric，验证后再继续
4. **建立测试集**：准备 10-20 个典型查询场景，确保重构后 SQL 正确性

---

> 本方案基于 v1.0 的深刻反思，核心变化是将 JOIN 关系从三层冗余收拢到 Ontology 一层，让 Metric 回归纯度量定义。
