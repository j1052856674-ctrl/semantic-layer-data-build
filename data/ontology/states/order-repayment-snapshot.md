# State: OrderRepaymentSnapshot 订单还款状态日快照

> id: `ont.state.order_repayment_snapshot`
> type: `State`
> subject: `ont.entity.order`
> related_entity: `ont.entity.user`
> status: `confirmed_from_existing_table`

## 定义

订单还款状态日快照用于描述某个观察日期下，一笔订单在还款、逾期、剩余本金、费用、账期进度和结清方面的状态。

该节点来自风控加工宽表 `dp_fk_mart.fkfx_order_backtrack_day`。它不是单个账单明细对象，而是用户 + 订单 + 日期粒度的风控观察快照。

## 表粒度

| 项 | 内容 |
|---|---|
| 物理表 | `dp_fk_mart.fkfx_order_backtrack_day` |
| 逻辑表 | 用户账单宽表 |
| 推荐粒度 | `fuid + forder_id + f_p_date` |
| 快照日期 | `f_p_date` |
| 业务用途 | 风控日常观察订单维度还款、逾期、剩余本金和结清状态 |

## 关键属性组

| 属性组 | 字段示例 | 说明 |
|---|---|---|
| `identity` | `fuid`, `forder_id`, `f_p_date`, `fdate` | 用户、订单、观察日期 |
| `loan_amount` | `fcapital`, `forder_capital` | 账单表/订单表贷款金额 |
| `repayment_creation` | `fis_create_repay`, `fcreate_repay_capital`, `frepay_create_time` | 账单生成及生成当月还款情况 |
| `repayment_progress` | `fcurrent_month_repay`, `fcurrent_month_repay_total`, `fday_payed_capital`, `fday_payed_total` | 当月/当日还款进度 |
| `overdue_status` | `fcurrent_overdue_day`, `fcurrent_first_overdue_day`, `fcurrent_repay_overdue_day`, `fcurrent_overdue_index` | 当前逾期天数、逾期账期 |
| `history_overdue` | `fhistory_first_overdue_day`, `fhistory_overdue_index`, `fhistory_two_overdue_day` | 历史逾期表现 |
| `remaining_balance` | `fcurrent_left_fcapital`, `fcurrent_left_handle_fee`, `fcurrent_left_fee`, `fcurrent_left_manage_fee`, `fcurrent_left_penalty` | 当前剩余本金、费用、罚息 |
| `installment_progress` | `fpayed_index`, `fcurrent_left_index` | 已还账期、剩余未还账期 |
| `due_schedule` | `fmax_repay_date`, `ffirst_repay_date`, `ftwo_repay_date`, `fthree_repay_date`, `ffour_repay_date` | 订单各期应还日期 |
| `clearance_status` | `fclear_date`, `fbefore_clear_flag` | 结清和提前结清状态 |
| `pricing` | `fannual_rate` | 合同定价/优惠后年化利率 |
| `technical_metadata` | `fetl_time` | ETL 时间 |

## 关系

| 关系 | 目标节点 | 字段依据 | 说明 |
|---|---|---|---|
| `observes` | `ont.entity.order` | `forder_id` | 快照观察某笔订单 |
| `related_to` | `ont.entity.user` | `fuid` | 快照关联用户 |
| `summarizes` | `ont.entity.repayment_bill` | 待确认 | 快照可能汇总底层账单状态 |

## 规则

| 规则 | 说明 |
|---|---|
| `rule.bill_amount_unit_cent` | 本表金额字段单位为分，展示时除以 100 |
| `rule.current_overdue` | 当前逾期通常由 `fcurrent_overdue_day > 0` 或逾期本金字段判定，待业务复核 |
| `rule.cleared_order` | 结清由 `fclear_date` 或剩余本金/费用字段综合判定，待业务复核 |

