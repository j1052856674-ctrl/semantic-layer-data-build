# Metrics

> 版本: v2.0
> 最后更新: 2026-06-17

| 指标 | 定义 | 依赖 Ontology | 规则 |
|---|---|---|---|
| 订单数 | 订单去重数量 | `ont.entity.order` | 按物理表实际订单 ID 字段去重（`forder_id` / `order_id`） |
| 成功订单数 | 满足成功/成交口径的订单数量 | `ont.entity.order`, `ont.state.order_state` | `rule.order_success` 分发；交易订单用 `rule.order_trade_success`，电商用 `rule.ecommerce_order_success`，授信用 `rule.order_credit_auth_success` |
| 成交总金额 | 成功/成交订单金额汇总 | `ont.entity.order` | 场景成功规则 + 金额字段单位确认 |
| 首付金额 | 订单首付金额汇总 | `ont.entity.order` | 来源 `payment.firstpay_amount` |
| 优惠金额 | 订单优惠金额汇总 | `ont.entity.order` | 来源 `amount.discount_amount` / `amount.flash_discount_amount` |
| 当前剩余本金合计 | 观察日订单剩余本金汇总 | `ont.state.order_repayment_snapshot` | `sum(fcurrent_left_fcapital)` + `rule.bill_amount_unit_cent` |
| 当前费用合计 | 观察日剩余手续费、服务费、管理费、罚息汇总 | `ont.state.order_repayment_snapshot` | `sum(fcurrent_left_handle_fee + fcurrent_left_fee + fcurrent_left_manage_fee + fcurrent_left_penalty)` + `rule.bill_amount_unit_cent` |
| 当前逾期本金合计 | 观察日当前逾期本金汇总 | `ont.state.order_repayment_snapshot` | `sum(fcurrent_overdue_captial)` + `rule.bill_amount_unit_cent` |
| 最大逾期天数 | 用户或订单集合中的最大当前逾期天数 | `ont.state.order_repayment_snapshot` | `max(fcurrent_overdue_day)` |
| 当前逾期订单数 | 观察日处于当前逾期状态的订单数量 | `ont.state.order_repayment_snapshot` | `rule.current_overdue` |
| 超市卡购买次数 | 成功超市卡购买订单数 | `ont.entity.order` | `rule.giftcard_purchase_success` |
| 超市卡退款金额 | 超市卡退款金额汇总 | `ont.entity.order` | `rule.giftcard_refund` |
| 会员费 | 会员费金额汇总，范围限定为开通超级会员订单中的超级会员/plus会员并过滤超市卡 | `ont.entity.order`, `ont.state.membership`, `ont.entity.product_offering` | `rule.membership_fee_scope` + `会员金额/退费单位待有 SQL 注释或字段字典时再确认` |

