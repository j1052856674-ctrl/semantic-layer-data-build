# Rule to SQL Mapping

> 版本: v2.0
> 最后更新: 2026-06-17
> 状态: draft_pending_business_review

| Rule ID | SQL 表达式 | 来源 | 说明 |
|---|---|---|---|
| `rule.order_success` | 按场景选择 `rule.order_trade_success` / `rule.ecommerce_order_success` / `rule.order_credit_auth_success` | `decision.order.success_state` | 统一分发规则，不直接作为 SQL 条件使用 |
| `rule.order_trade_success` | `forder_state >= 360` | 用户复核 | 交易订单放款成功/成交成功；`350` 仅表示二审通过 |
| `rule.order_credit_auth_success` | `forder_type = 100 AND forder_state >= 350` | 用户复核 | 授信订单通过；后续单独授信表整理进来后应切换权威来源 |
| `rule.ecommerce_order_success` | `forder_state >= 350` | `data/_ai-routing.md`, 用户复核 | 电商订单成功兼容口径；`360` 表示收货/放款节点 |
| `rule.exclude_wechat_pay` | `fpay_way_desc <> '微信支付'` | `data/_ai-routing.md` | 历史电商分期分析口径 |
| `rule.exclude_test_order` | `fis_test_order = 0` | 用户提供字段清单 | 是否默认剔除；见 `decision.order.exclude_test_order` |
| `rule.bill_amount_unit_cent` | `/ 100` | `data/_ai-routing.md` | 账务快照金额字段单位为分 |
| `rule.current_overdue` | 待复核；候选 `fcurrent_overdue_day > 0` | 用户账单宽表 | 当前逾期判定；见 `decision.repayment.current_overdue_rule` |
| `rule.giftcard_purchase_success` | `fgift_order_state >= 350` | `data/_ai-routing.md` | 超市卡成功购买；见 `decision.giftcard.success_state` |
| `rule.giftcard_refund` | `frefund_flag = 1` | `data/_ai-routing.md` | 超市卡退款 |
| `rule.exclude_csj` | `fis_csj_flag = 0` | `data/_ai-routing.md` | 排除超市金，限定超市卡 |
| `rule.membership_fee_scope` | `fdata_type = '开通超级会员订单' AND (frefund_type IN (10,20) OR forder_state >= 360) AND fsku_id != 'SKU20231027180431001' AND fsale_type != '51363588' AND fproduct_id IN (1000,7000)` | 用户补充 SQL | 会员费计算范围候选口径；只保留超级会员/plus会员并过滤超市卡，见 `decision.membership.fee_scope` |

