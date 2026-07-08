# Derived Views

> 版本: v2.0
> 最后更新: 2026-06-17

| 视图 | 粒度 | 语义范围 | 包含内容 |
|---|---|---|---|
| `dsv_order_core` | `order_id` | `Order` | 订单核心属性、类型、状态、生命周期时间、金额、用户关系 |
| `dsv_order_lifecycle` | `order_id` | `Order + OrderState` | 下单、一审、二审、360 状态、成交、关单等生命周期节点 |
| `dsv_order_product_business_classified` | `order_id` | `Order + ProductOffering + BusinessClassification` | 产品、业务线、业务场景、交易类型、订单类型分类结果 |
| `dsv_order_risk_snapshot` | `order_id` | `Order + RiskSnapshot` | 风控产品、风控子类、RR 等级、风控版本、可信环境 |
| `dsv_order_repayment_snapshot` | `order_id + snapshot_date` | `OrderRepaymentSnapshot` | 订单观察日的还款、逾期、剩余本金、费用、结清状态 |
| `dsv_user_repayment_risk_snapshot` | `user_id + snapshot_date` | `User + OrderRepaymentSnapshot` | 用户当前剩余本金、逾期本金、最大逾期天数、逾期订单数 |
| `dsv_user_order_7d` | `user_id + stat_date` | `User + Order` | 7 天订单数、订单金额、产品、业务线、风险快照 |
| `dsv_user_order_30d` | `user_id + stat_date` | `User + Order` | 30 天订单数、订单金额、产品、业务线、风险快照 |
| `dsv_user_membership_snapshot` | `user_id + snapshot_date` | `User + MembershipState` | 会员状态快照 |
| `dsv_user_risk_snapshot` | `user_id + snapshot_date` | `User + RiskLevelState` | 风险分层快照 |

