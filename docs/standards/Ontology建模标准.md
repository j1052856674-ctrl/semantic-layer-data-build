# Ontology 建模标准

> 版本: v1.0
> 适用项目: 语义层数据搭建
> 最后更新: 2026-06-17

## 1. 目标

本标准用于统一项目内 Ontology 建模口径，避免把表结构、指标口径、字段字典和业务本体混在一起。

本项目当前输入多为加工后的主键宽表、快照表和明细表，因此建模时不按表名直接判断 Entity/Event/State，而是先判断表粒度和主键对象，再拆字段语义切面。

一句话原则：

```text
先识别业务主体，再识别围绕主体发生的事件、状态、案件、观测和规则；表只是这些语义对象在某个加工口径下的证据容器。
```

## 2. 分层边界

| 层 | 职责 | 位置 |
|---|---|---|
| Evidence / Physical | 原始表、加工表、字段、分区、数据类型、业务说明 | `data/domains/*/tables/*.md` |
| Ontology | 业务对象、状态、事件、案件、观测、规则 | `data/ontology/` |
| Mapping | 表/字段/SQL 规则到 Ontology 的映射 | `data/mappings/` |
| Analytics | 指标、维度、特征、衍生视图 | `data/analytics/` |
| Registry | AI 可检索索引 | `data/semantic-registry/` |

禁止混淆：

- 不把表名直接当 Entity。
- 不把指标、维度、特征塞进 Ontology 核心层。
- 不把字段组合规则写死成实体树。
- 不让 AI 盲读全量 MD，而是通过 Registry 和 Mapping 定位。

## 3. Ontology 基本结构

Ontology 由三部分组成：

```text
节点 Node
关系 Relation
属性 Attribute / Attribute Group
```

示例：

```text
Node: User
Node: Order
Node: OrderRepaymentSnapshot
Node: RepaymentBill
Node: ProductOffering

Relation:
User --places_or_owns--> Order
Order --has_state--> OrderState
Order --has_repayment_snapshot--> OrderRepaymentSnapshot
Order --may_generate--> RepaymentBill
Order --uses_product--> ProductOffering
```

节点下面可以有属性组：

```text
Order
├─ core
├─ classification
├─ lifecycle
├─ state
├─ amount
├─ product
├─ merchant
├─ payment
├─ repayment_plan
├─ risk_snapshot
└─ environment
```

属性组只是字段组织方式，不一定是独立 Ontology 节点。

## 4. 节点类型

| 类型 | 中文 | 定义 | 例子 |
|---|---|---|---|
| Entity | 实体 / 业务对象 | 有稳定 ID，可被长期追踪和反复引用的对象 | User、Order、RepaymentBill、ProductOffering、Merchant |
| State / Snapshot | 状态 / 快照 | 某个对象在某个时间点、观察日或加工口径下的状态 | OrderState、OrderRepaymentSnapshot、UserProfileSnapshot |
| Event | 事件 | 真实发生的一次动作、流水或状态变化 | CollectionCallEvent、RepaymentEvent、OrderStateChangedEvent |
| Case | 案件 / 工单 | 围绕问题或请求创建，有处理和关闭过程 | ComplaintCase、CollectionCase |
| Observation | 观测 / 识别结果 | 模型、规则或人工对事件/文本/行为的识别结果 | CallInsightObservation、RiskDecisionObservation |
| Rule | 规则 | 分类、过滤、状态判定、单位换算、口径约束 | order_success、current_overdue、classify_order_product |

## 5. Entity 与分析粒度的区别

Entity 是业务世界里稳定存在的对象；分析粒度是分析时一行代表什么。

它们经常重合，但不是一回事：

```text
Ontology Entity: Order
Analytics grain: order_id

Ontology State: OrderRepaymentSnapshot
Analytics grain: order_id + snapshot_date
```

判断 Entity 时看：

- 是否有稳定业务 ID。
- 是否长期存在并被反复引用。
- 是否能和其他对象建立关系。
- 是否有独立生命周期或管理规则。

## 6. 属性组与独立节点的判断

很多业务概念先作为属性组，不要一上来建节点。

例如订单表中的生命周期字段：

```text
fcreate_time
f1st_approve_time
f2nd_approve_time
fclose_time
faccount_date
```

这些字段先归为：

```text
Order.lifecycle
```

而不是单独建 `OrderLifecycle` 节点。

判断是否升级为独立节点，用下面规则：

| 问题 | 如果答案是“是” | 处理 |
|---|---|---|
| 是否有独立粒度？ | 如 `order_id + date`、`bill_id`、`ticket_id`、`call_id` | 考虑独立节点 |
| 是否有稳定 ID？ | 如 `bill_id`、`pay_order_id`、`ticket_id` | 倾向 Entity / Case / Event |
| 是否有独立生命周期？ | 创建、流转、结束、结清、核销 | 倾向独立节点 |
| 是否被多个业务问题反复引用？ | 下游经常直接问它 | 倾向独立节点 |
| 是否只是同一主体下的一组字段？ | 金额、时间、分类、环境字段 | 先做属性组 |

口诀：

```text
有独立粒度，才考虑独立节点。
有稳定 ID，更像 Entity 或 Case。
有发生时间的一次动作，更像 Event。
有观察日期的一组状态，更像 State/Snapshot。
只是同一主体下的一组字段，先做属性组。
```

## 7. 本项目核心建模口径

### 7.1 Order

订单有稳定 `order_id`，因此建为：

```text
ont.entity.order
```

订单表中的：

```text
forder_state
fpay_state
faccept_state
```

归为：

```text
ont.state.order_state
```

订单表中的：

```text
fcreate_time
f1st_approve_time
f2nd_approve_time
fclose_time
faccount_date
```

归为：

```text
Order.lifecycle
```

只有出现订单状态流水表时，才新增：

```text
OrderStateChangedEvent
```

### 7.2 OrderRepaymentSnapshot

`dp_fk_mart.fkfx_order_backtrack_day` 的粒度是：

```text
fuid + forder_id + f_p_date
```

它是：

```text
ont.state.order_repayment_snapshot
```

不是单个账单 Entity。

它解释某个观察日下某笔订单的还款、逾期、剩余本金、费用和结清状态。

### 7.3 RepaymentBill

如果找到带 `bill_id` 的账单明细表，则建为：

```text
ont.entity.repayment_bill
```

当前先保持：

```text
draft_pending_source_table
```

### 7.4 RepaymentPlan

订单表中的还款计划字段，如：

```text
frepay_type
fmax_fq_num
fnext_repay_day
ftotal_capital
ftotal_mon_fee
```

先归为：

```text
Order.repayment_plan
```

只有存在独立计划表、期次明细或 `plan_id` 时，才升级为独立对象。

## 8. 表到 Ontology 的标准流程

每张表进入 Ontology 前必须回答：

1. 一行代表什么？
2. 主键/准主键是什么？
3. 是否有稳定业务 ID？
4. 是否有快照日期或事件时间？
5. 主 Ontology 节点是什么？
6. 还关联哪些节点？
7. 字段分别描述哪个节点或属性组？
8. 哪些逻辑属于规则？
9. 哪些内容应该进入 Analytics？
10. AI 问什么问题时应该路由到这张表？

对应模板见根目录：`表到Ontology归属卡模板.md`。

## 9. 状态标记

| 状态 | 含义 |
|---|---|
| `draft_pending_business_review` | 已建模，待业务复核 |
| `confirmed` | 已业务确认 |
| `confirmed_from_existing_table` | 从现有表和业务说明确认 |
| `draft_pending_source_table` | 业务上存在，但待找到权威来源表 |
| `superseded_by_*` | 旧口径兼容入口，已被新节点替代 |

