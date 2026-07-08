---
name: ontology-modeling
description: >
  将一堆业务表、字段字典、SQL、已有语义层 MD 或数据域文档拆解成完整 Ontology 模型。
  当用户说“做 ontology 建模”“从表拆本体”“一堆表怎么建世界模型”“定义 Entity/Event/State/Rule”
  “重构语义层为 ontology”“生成 ontology/mapping/analytics/registry”时使用。
---

# Ontology Modeling Skill

把表级语义资料升级为可推理的 Ontology / Mapping / Analytics 分层模型。

## 核心原则

1. Ontology 不等于表结构。表只是证据。
2. Entity 要少而稳定，优先识别长期存在、可被 ID 追踪的业务主体。
3. 宽表通常不是 Entity，优先判断为 State、Event、Case、Observation 或多对象投影。
4. 指标、维度、特征不进 Ontology 核心层，放入 Analytical Layer。
5. 每个 ontology 节点必须能追溯到表、字段、SQL、业务确认或已有 MD。
6. 不确定的分类必须标记 `draft_from_existing_md` / `待确认`，不能伪装成 confirmed。
7. 原子语义层采用 Evidence-first：先保留原始证据，再识别稳定事实；核心表保持瘦，垂直属性进切面，维度先逻辑登记，状态/事件按生命周期升级。

## 启动读取顺序

在项目内先读：

1. `AGENTS.md`，若存在
2. `memory-hub/MEMORY.md`，若存在
3. `memory-hub/arch/architecture-map.md`，若存在
4. 已有语义资料：
   - `data/_schema.md`
   - `data/_ai-routing.md`
   - `data/ontology/README.md`
   - `data/mappings/README.md`
   - `data/analytics/README.md`
   - `data/domains/*/README.md`
   - `data/domains/*/tables/*.md`

如果用户只给原始表结构或 Excel，先做表级证据归纳，再进入本 Skill。

## 工作流

### Step 1: 建证据清单

列出所有输入表：

- 逻辑表名
- 物理表名
- 所属域
- 表角色
- 主键/外键
- 时间字段
- 状态字段
- 金额/数量字段
- 业务规则来源

不要一开始就命名 ontology 节点。

### Step 2: 识别中心主体

先找跨表通用 ID：

- 用户 ID
- 订单 ID
- 工单 ID
- 通话 ID
- 资产 ID
- 产品/SKU ID

判断哪些是稳定 Entity，哪些只是事件或状态的标识。

经验规则：

- 多数表都围绕同一个 ID 展开时，该 ID 对应对象通常是核心 Entity。
- 只有一次行为记录、强时间字段、状态流转字段的表，通常是 Event 或 Case。
- 以日期分区、保存当前属性/标签/等级/余额的表，通常是 State。

### Step 3: 按对象类型重分类

使用这个优先级：

1. Entity：长期存在、可识别主体
2. State：主体在某时点/期间的状态快照
3. Event：时间上发生的一次行为或生命周期节点
4. Case：有创建、处理、完结等生命周期的业务案件
5. Observation：对事件、文本、语音、图像的识别/打标结果
6. Rule：判定、过滤、换算、约束、生命周期规则

需要更多判定细节时读取 `references/modeling-card.md`。

### Step 3.5: 原子表边界判断

当从宽表规划原子层时，避免在“大宽表”和“过度雪花”之间摇摆：

- 稳定、通用、高频、所有主体天然具备的字段，才进入核心事实表。
- 只在部分业务场景成立的字段，优先作为主体切面表，例如 `atomic_order_*_attr`。
- 产品、商户、活动等维度，先作为 `logical_dim_*` 候选登记；没有权威主数据/业务字典时，不默认物理化。
- 单表来源稳定、粒度清楚、主键明确时，不默认物理拆表；优先通过 Mapping / Rule / Runtime Scope 治理语义边界。
- 推荐原子表字段名优先沿用数仓来源字段风格，例如 `fuid`、`forder_id`、`frepay_id`，标准语义放到 `semantic_property` 中表达。
- 会员状态、卡余额、冻结/解冻等，只有需要独立生命周期或时间轴查询时，才升级为 State/Event。
- 无效字段先分级标记为 `technical`、`low_value`、`deprecated`、`sensitive`、`pending_review` 等，不直接删除证据。

### Step 4: 建关系图

为节点建立关系词表。关系必须语义化，不要直接写 JOIN：

- `has_state`
- `places`
- `purchases`
- `opens_or_renews`
- `receives`
- `raises_or_related_to`
- `has_observation`
- `shares_order_model_with`
- `may_create`

JOIN 条件放到 Mapping / Registry，不放到 Ontology 边里。

### Step 5: 拆分输出层

按四层写文件：

```text
data/ontology/
  entities/
  states/
  events/
  cases/
  observations/
  rules/
data/mappings/
  table-to-ontology.md
  field-to-ontology.md
  rule-to-sql.md
data/analytics/
  metrics.md
  dimensions.md
  features.md
  derived-views.md
data/semantic-registry/
  *.jsonl
```

旧表级 MD 保留为证据层，不要删除。

### Step 6: 写映射

每张表至少映射到一个 ontology 节点。

每个重要字段至少写：

- 字段名
- 表名
- ontology 节点
- semantic_property
- business_meaning
- source

规则必须单独映射到 SQL 表达式。

### Step 7: 建分析层

把这些放到 `data/analytics/`：

- Metric
- Dimension
- Feature
- Cohort
- Time Window
- Derived View

禁止把它们塞进 ontology 核心层。

### Step 8: 编译 Registry

如果项目存在 `tools/build_semantic_registry.py`，运行：

```powershell
python tools/build_semantic_registry.py --root .
```

生成：

```text
data/semantic-registry/
  ontology_nodes.jsonl
  ontology_edges.jsonl
  table_index.jsonl
  field_index.jsonl
  metric_index.jsonl
  rule_index.jsonl
  routing_index.jsonl
  join_graph.jsonl
  validation_rules.jsonl
  manifest.json
```

生成后检查 `manifest.json` 的记录数是否符合预期。

## 输出要求

完成后汇报：

- 新增/更新的 ontology 节点
- 每个原表的新分类
- 新增/更新的 mapping 文件
- 新增/更新的 analytics 文件
- registry 是否已生成
- 待业务确认项

## 禁止事项

- 不要把表名直接当 Entity。
- 不要把指标当 Ontology 节点。
- 不要在没有证据时确认业务规则。
- 不要删除旧表级 MD。
- 不要把 JOIN 条件当 ontology 关系。
- 不要为了模型纯粹而把所有维度物理拆表。
- 不要把垂直业务的稀疏字段全部塞入核心事实表。
