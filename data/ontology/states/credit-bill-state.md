# State: CreditBillState 账单状态（兼容入口）

> id: `ont.state.credit_bill`
> type: `State`
> status: `superseded_by_order_repayment_snapshot`

## 说明

本文件保留为 v1 兼容入口。v2 建模中，`dp_fk_mart.fkfx_order_backtrack_day` 不再作为单个账单状态建模，而是归为：

```text
ont.state.order_repayment_snapshot
```

原因：该表是用户 + 订单 + 日期粒度的风控加工快照，用于观察订单维度还款、逾期、剩余本金、费用和结清状态，不是带 `bill_id` 的单账单明细表。

单账单明细已由 `dp_fk_mart.fkfx_repay_detail` 确认，账单号字段为 `frepay_id`。单账单语义使用：

```text
ont.entity.repayment_bill
ont.state.repayment_bill_state
```

订单还款状态日快照权威定义见：`data/ontology/states/order-repayment-snapshot.md`；单账单权威定义见：`data/ontology/entities/repayment-bill.md` 与 `data/ontology/states/repayment-bill-state.md`。

