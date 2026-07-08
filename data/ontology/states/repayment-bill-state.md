# State: RepaymentBillState 还款账单状态

> id: `ont.state.repayment_bill_state`
> type: `State`
> subject: `ont.entity.repayment_bill`
> status: `confirmed`

## 定义

还款账单状态描述单个账单在某个时间点的应还、已还、逾期、剩余本金、费用、罚息、结清或核销状态。

当前已确认 `dp_fk_mart.fkfx_repay_detail` 提供账单明细和账单号 `frepay_id`，因此该节点作为 `RepaymentBill` 的配套状态节点。风控当前使用的 `dp_fk_mart.fkfx_order_backtrack_day` 仍归为 `OrderRepaymentSnapshot`。

## 预期属性组

| 属性组 | 说明 |
|---|---|
| `due_status` | `fbill_date`, `frepay_date`, `fcapital`, `fmon_fee`, `fhandle_fee`, `fmanage_fee`, `fpenalty` |
| `repayment_status` | `frepay_state`, `fsub_repay_state`, `faccount_date`, `fpayed_account_time`, 已还金额字段 |
| `overdue_status` | `frepay_overdue`, `fpayed_total_overdue`, `fpayed_overdue`, `foverdue_ratio` |
| `remaining_balance` | `frepay_capital`, `frepay_fee`, `frepay_handle_fee`, `frepay_manage_fee`, `frepay_penalty` |
| `clearance_status` | `frepay_state`, `fsub_repay_state`, `faccount_date` |

## 待确认决策引用

| Decision ID | 影响 | 优先级 |
|---|---|---|
| 账单明细来源已记录为 `dp_fk_mart.fkfx_repay_detail` / `frepay_id`，不作为 Decision 占坑 | 确认账单状态来源、粒度和账单号字段位置 | P0 |


