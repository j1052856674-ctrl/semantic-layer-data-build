---
name: ontology-v2-object-grain
description: Ontology v2 主键对象、语义切面与表归属卡建模决策
metadata:
  type: decision
  created: 2026-06-17
  bridge: true
---

# Ontology v2 主键对象建模决策

## 背景

项目中的表多数不是原始流水，而是加工后的主键宽表、日快照表和分析明细表。v1 曾按表名将订单宽表归为 Event、账单回溯表归为 CreditBillState，但业务复核发现：订单有稳定 `order_id`，还款回溯表是用户 + 订单 + 日期粒度的风控观察快照。

## 决策

采用“加工后主键对象 + 语义切面 + 表归属卡”的 Ontology v2 建模标准：

- 有稳定主键且长期追踪的对象优先建 Entity，例如 `ont.entity.order`。
- 同一主体下的一组字段先作为属性组/语义切面，例如 `Order.lifecycle`、`Order.repayment_plan`、`Order.risk_snapshot`。
- 有独立粒度、观察日期或状态口径的加工表建 State/Snapshot，例如 `ont.state.order_repayment_snapshot`。
- 只有存在独立 ID、独立明细表、独立生命周期时，才升级为独立 Entity/Event/Case。
- 每张表先填表到 Ontology 归属卡，再把确认结论沉淀到 `data/ontology/`、`data/mappings/`、`data/analytics/`。

## 关键修正

- `Order` 从旧 `ont.event.ecommerce_order` 修正为 `ont.entity.order`。
- `forder_state` 归入 `ont.state.order_state`，订单生命周期时间字段归入 `Order.lifecycle`。
- `dp_fk_mart.fkfx_order_backtrack_day` 修正为 `ont.state.order_repayment_snapshot`，旧 `ont.state.credit_bill` 保留为兼容入口。
- `RepaymentBill` 已由 `dp_fk_mart.fkfx_repay_detail` 确认，主键/账单号为 `frepay_id`。

## 产出

- `Ontology建模标准.md`
- `表到Ontology归属卡模板.md`
- `data/ontology/_table-ontology-template.md`
- `data/mappings/table-cards/fkfx_order_detail.md`
- `data/mappings/table-cards/fkfx_order_backtrack_day.md`

## 后续

- 业务复核 `forder_state` 状态码与成功订单口径。
- 业务复核 `forder_type + fsale_type` 到产品分类规则。
- 已找到账单明细表 `dp_fk_mart.fkfx_repay_detail` 并确认 `RepaymentBill`。

