# Entity: RepaymentBill 还款账单

> id: `ont.entity.repayment_bill`
> type: `Entity`
> status: `confirmed`

## 定义

还款账单是订单成交或授信使用后形成的还款义务对象。`dp_fk_mart.fkfx_repay_detail` 已确认提供稳定账单号 `frepay_id`，因此账单可作为独立 Entity，被用户、订单、还款事件、逾期状态和结清状态长期追踪。

权威来源表为 `dp_fk_mart.fkfx_repay_detail`（风控账单宽表），逻辑证据文件为 `data/domains/user-credit/tables/风控账单宽表.md`，完整归属卡为 `data/mappings/table-cards/fkfx_repay_detail.md`。现有 `dp_fk_mart.fkfx_order_backtrack_day` 仍是订单还款状态日快照，不等于单个账单明细。

## 预期属性

| 属性组 | 字段/概念 | 说明 |
|---|---|---|
| `identity` | `frepay_id`, `forder_id`, `fuid`, `frelation_order_id` | 账单、订单、用户和关联订单标识 |
| `installment` | `frepay_index`, `frepay_type`, `fsub_order_type` | 账单序号、还款类型和衍生类型 |
| `due` | `fbill_date`, `frepay_date`, `fcapital`, `fmon_fee`, `fhandle_fee`, `fmanage_fee`, `fpenalty` | 出账、约定还款日和应还金额 |
| `paid` | `fpayed_capital`, `fpayed_fee`, `fpayed_handle_fee`, `fpayed_manage_fee`, `fpayed_penalty`, `faccount_date`, `fpayed_account_time` | 已还金额和还款时间 |
| `balance` | `frepay_capital`, `frepay_fee`, `frepay_handle_fee`, `frepay_manage_fee`, `frepay_penalty` | 待还本金、费用、罚息 |
| `overdue` | `frepay_overdue`, `fpayed_total_overdue`, `fpayed_overdue` | 当前、还款时和已还逾期天数 |
| `clearance` | `frepay_state`, `fsub_repay_state`, `faccount_date` | 还款状态、衍生状态和实际还款日 |

## 关系

| 关系 | 目标节点 | 说明 |
|---|---|---|
| `belongs_to` | `ont.entity.user` | 账单归属用户 |
| `generated_by` | `ont.entity.order` | 账单由订单生成 |
| `has_state` | `ont.state.repayment_bill_state` | 账单在某时点的状态 |
| `summarized_by` | `ont.state.order_repayment_snapshot` | 订单还款状态日快照可汇总一组账单状态 |

## 待确认决策引用

| Decision ID | 影响 | 优先级 |
|---|---|---|
| 账单明细来源已记录为 `dp_fk_mart.fkfx_repay_detail` / `frepay_id`，不作为 Decision 占坑 | 已确认来源表；保留引用用于追溯本节点升级依据 | P0 |


