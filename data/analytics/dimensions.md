# Dimensions

> 版本: v2.0
> 最后更新: 2026-06-17

| 维度 | 适用 Ontology | 来源字段 | 说明 |
|---|---|---|---|
| 快照日期 | `ont.state.order_repayment_snapshot` | `f_p_date` | 还款/逾期观察日期 |
| 订单状态 | `ont.state.order_state` | `forder_state`, `fsale_state` | 订单生命周期状态切分 |
| 订单类型 | `ont.entity.order` | `forder_type` | 订单类型切分 |
| 交易类型 | `ont.entity.order` | `fsale_type` | 交易类型切分 |
| 业务子分类 | `ont.entity.order` | `fsub_order_type` | 业务子分类 |
| 产品 | `ont.entity.product_offering` | `fproduct_id`, `fsku_id`, `frisk_product_code`, `rule.classify_order_product` | 产品/商品/授信产品切分 |
| 业务线 | `ont.entity.order` | `fbusiness_*`, `fcompany_id`, `rule.classify_business_line` | 消金、普惠等业务线，待业务确认 |
| 业务场景 | `ont.entity.order` | 表来源、订单类型、`rule.classify_business_context` | 电商、会员、超市卡等场景，可与业务线交叉 |
| 风控产品大类 | `ont.entity.order` | `frisk_product_code`, `frisk_product_name` | 风控产品切分 |
| 风控产品子类 | `ont.entity.order` | `frisk_sub_product_code`, `frisk_sub_product_name` | 风控子类切分 |
| 风控决策版本 | `ont.entity.order` | `frisk_decision_type` | 风控 1.0/2.0 等版本 |
| 是否可信环境 | `ont.entity.order` | `fis_credible_mac` | 下单环境风险切分 |
| 是否逾期 | `ont.state.order_repayment_snapshot` | `fcurrent_overdue_day`, `fcurrent_overdue_captial` | 当前逾期状态 |
| 逾期账期 | `ont.state.order_repayment_snapshot` | `fcurrent_overdue_index` | 当前逾期账期 |
| 是否提前结清 | `ont.state.order_repayment_snapshot` | `fbefore_clear_flag` | 结清行为切分 |
| 地域 | `ont.state.user_profile_snapshot` | `fdomicile_provice`, `fdomicile_city`, `fdomicile_area` | 用户地域切分 |
| 风险等级 | `ont.state.risk_level` | `cust_prime_level` | 用户风险等级切分 |
| 会员状态 | `ont.state.membership` | `fstatus`, `fis_vip_user_valid_flag` | 会员状态切分 |
| 投诉层级 | `ont.case.complaint` | `flevel_1`~`flevel_8` | 投诉分类切分 |

