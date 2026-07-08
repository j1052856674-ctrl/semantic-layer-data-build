# 表到 Ontology 归属卡模板

> 版本: v1.0
> 用途: 每张表进入 Ontology 前统一填写，保证表粒度、主对象、字段切面、规则和分析候选的判断过程一致。

## 使用说明

每张表都按这个结构整理。不是每个部分都必须填满，没有的写“不适用”，不确定的写“待确认”。

核心目标是回答：

```text
这张表的一行代表什么？
它的主 Ontology 节点是什么？
字段分别描述谁？
哪些逻辑是规则？
哪些内容应该进入 Analytics？
AI 问什么问题时应该路由到这张表？
```

## 1. 表基本信息

| 项 | 内容 |
|---|---|
| 物理表名 |  |
| 逻辑表名 |  |
| 所属域 |  |
| 表角色 | P0 核心表 / P1 辅助表 / 维表 / 快照表 / 明细表 |
| 更新周期 |  |
| 分区字段 |  |
| 数据来源 | 原始表 / 加工宽表 / 聚合表 / 回溯快照 / 人工维护 |
| 证据文件 |  |

## 2. 表粒度

| 项 | 内容 |
|---|---|
| 一行代表什么 |  |
| 主键/准主键 |  |
| 是否有稳定业务 ID | 是 / 否 / 待确认 |
| 时间粒度 | 实时 / 日 / 月 / 事件时间 / 无 |
| 快照日期字段 |  |
| 事件时间字段 |  |
| 是否历史拉链/日快照 | 是 / 否 |
| 是否聚合表 | 是 / 否 |
| 聚合维度 |  |

## 3. 主 Ontology 归属

| 项 | 内容 |
|---|---|
| 主 Ontology 节点 |  |
| 主类型 | Entity / State / Snapshot / Event / Case / Observation / Rule Evidence / Analytical View |
| 判断理由 |  |
| 状态 | draft_pending_business_review / confirmed / draft_pending_source_table |
| 是否替代旧节点 | 否 / 是，替代： |

## 4. 关联 Ontology 节点

| 关系 | 目标节点 | 字段依据 | 说明 |
|---|---|---|---|
|  |  |  |  |

常用关系示例：

| 关系 | 含义 |
|---|---|
| `placed_by` | 订单由用户发起 |
| `has_state` | 对象拥有状态 |
| `has_snapshot` | 对象拥有快照 |
| `has_repayment_snapshot` | 订单拥有还款状态日快照 |
| `may_generate` | 订单可能生成账单 |
| `uses_product` | 订单使用产品 |
| `related_to` | 工单/快照/事件关联对象 |
| `summarizes` | 快照汇总底层明细 |

## 5. 字段语义切面

| 切面 | 字段 | Ontology 属性路径 | 字段角色 | 说明 |
|---|---|---|---|---|
| identity |  |  | 主键/外键/业务 ID |  |
| lifecycle |  |  | 时间节点 |  |
| state |  |  | 状态码/状态描述 |  |
| amount |  |  | 金额/数值 |  |
| classification |  |  | 类型/分类 |  |
| product |  |  | 产品/商品/SKU |  |
| user_snapshot |  |  | 用户快照 |  |
| risk_snapshot |  |  | 风控快照 |  |
| repayment_plan |  |  | 还款计划 |  |
| repayment_progress |  |  | 还款进度 |  |
| overdue_status |  |  | 逾期状态 |  |
| remaining_balance |  |  | 剩余本金/费用 |  |
| payment |  |  | 支付/首付 |  |
| merchant |  |  | 商户 |  |
| business |  |  | 业务线/业务层级 |  |
| channel |  |  | 渠道/来源 |  |
| environment |  |  | 设备/IP/App |  |
| technical_metadata |  |  | ETL/分区/废弃字段 |  |

## 6. 规则与派生逻辑

| Rule ID | 规则名称 | 字段依据 | 规则表达式/说明 | 用途 | 状态 |
|---|---|---|---|---|---|
|  |  |  |  |  | draft / confirmed |

常见规则类型：

| 类型 | 示例 |
|---|---|
| 状态判定 | 成功订单、当前逾期、结清 |
| 过滤规则 | 剔除测试单、剔除微信支付 |
| 分类规则 | 产品分类、业务线分类、业务场景分类 |
| 单位换算 | 金额分转元 |
| 时间规则 | T0/T+1、近 7 天、近 30 天 |

## 7. Analytics 候选项

| 类型 | 名称 | 字段依据 | 说明 |
|---|---|---|---|
| Dimension |  |  |  |
| Metric |  |  |  |
| Feature |  |  |  |
| Derived View |  |  |  |

注意：这里是候选项，不是权威定义。权威分析定义应沉淀到：

```text
data/analytics/dimensions.md
data/analytics/metrics.md
data/analytics/features.md
data/analytics/derived-views.md
```

## 8. AI Routing 提示

| 场景/关键词 | 应使用本表吗 | 路由说明 |
|---|---|---|
|  | 是 / 否 / 条件命中 |  |

示例：

| 场景/关键词 | 应使用本表吗 | 路由说明 |
|---|---|---|
| 订单、订单状态、交易类型 | 是 | 订单主对象表 |
| 逾期、剩余本金、还款、结清 | 条件命中 | 如果本表是还款快照表则命中 |
| 单个 bill_id | 否 / 待确认 | 需要账单明细表 |

## 9. 待确认问题

| 问题 | 影响 | 优先级 |
|---|---|---|
|  |  | P0/P1/P2 |

## 10. 填写示例：订单宽表

```text
物理表名: dp_fk_mart.fkfx_order_detail
一行代表: 一笔订单
主键: order_id
主 Ontology 节点: ont.entity.order
主类型: Entity
判断理由: 订单有稳定 order_id，可长期追踪并关联用户、产品、支付、还款计划、风控快照。
字段切面: core, classification, lifecycle, state, amount, product, merchant, payment, repayment_plan, risk_snapshot, business, environment
```

## 11. 填写示例：订单还款状态日快照

```text
物理表名: dp_fk_mart.fkfx_order_backtrack_day
一行代表: 某个观察日期下一笔订单的还款/逾期状态
准主键: fuid + forder_id + f_p_date
主 Ontology 节点: ont.state.order_repayment_snapshot
主类型: State / Snapshot
判断理由: 风控日常看用户+订单+日期粒度的账务状态，不是单个 bill_id 账单明细。
字段切面: identity, loan_amount, repayment_creation, repayment_progress, overdue_status, remaining_balance, installment_progress, due_schedule, clearance_status
```

