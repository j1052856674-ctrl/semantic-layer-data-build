# Features

> 版本: v2.0
> 最后更新: 2026-06-17

| 特征 | 定义 | 来源 |
|---|---|---|
| user_order_count_30d | 用户近 30 天下单数 | `ont.entity.order` |
| user_success_order_count_30d | 用户近 30 天成功订单数 | `ont.entity.order` + `rule.order_success` 分场景规则 |
| user_order_amount_30d | 用户近 30 天订单金额 | `ont.entity.order` |
| user_product_count_30d | 用户近 30 天不同产品数 | `ont.entity.order` + `ont.entity.product_offering` |
| user_has_suihuan_order_30d | 用户近 30 天是否有随借随还订单 | `ont.entity.order.product.is_suihuan` |
| user_current_remaining_principal | 用户当前剩余本金 | `ont.state.order_repayment_snapshot` 按 `fuid + f_p_date` 汇总 |
| user_current_overdue_principal | 用户当前逾期本金 | `ont.state.order_repayment_snapshot` 按 `fuid + f_p_date` 汇总 |
| user_current_max_overdue_days | 用户当前最大逾期天数 | `ont.state.order_repayment_snapshot` |
| user_current_overdue_order_count | 用户当前逾期订单数 | `ont.state.order_repayment_snapshot` + `rule.current_overdue` |
| user_recent_repay_amount_7d | 用户近 7 日还款金额 | `ont.state.order_repayment_snapshot.repayment_progress` |
| user_main_business_line_30d | 用户近 30 天主业务线 | `ont.entity.order` + `rule.classify_business_line` |
| user_main_product_30d | 用户近 30 天主产品 | `ont.entity.order` + `rule.classify_order_product` |
| user_cross_business_flag_30d | 用户近 30 天是否有跨业务线/场景行为 | `ont.entity.order` + 业务线/业务场景维度 |
