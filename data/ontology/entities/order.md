# Entity: Order 订单

> id: `ont.entity.order`
> type: `Entity`
> status: `draft_pending_business_review`

## 定义

订单是公司交易和授信业务中的稳定业务对象，以 `order_id` / `forder_id` 追踪。订单可关联用户、产品、商户、支付、还款计划、风险快照、会员快照和还款状态日快照。

在本项目 v2 中，订单宽表不再整体归为 Event。订单本身是业务对象；下单、审核、成交、关单等是订单生命周期节点；`forder_state` 是订单状态机编码。

## 表粒度

| 项 | 内容 |
|---|---|
| 典型粒度 | 一行一个订单 |
| 主键/准主键 | `order_id`, `forder_id` |
| 主要证据表 | `dp_fk_mart.fkfx_order_detail`、`lx_dwd.dwd_ord_eco_order_detail_df` |

## 关键属性组

| 属性组 | 字段示例 | 说明 |
|---|---|---|
| `core` | `order_id`, `forder_id`, `fp_order_id`, `fuid`, `fcompany_id` | 订单标识、父订单、用户关系、公司归属 |
| `classification` | `forder_type`, `fsale_type`, `fsub_order_type`, `ftype_org`, `ftype_new`, `fbusiness_id` | 订单类型、交易类型、业务分类、交易节点 |
| `lifecycle` | `fcreate_time`, `f1st_approve_time`, `fsubmit_time`, `f2nd_approve_time`, `fclose_time`, `faccount_date`, `forder_360_time` | 订单生命周期时间点 |
| `state` | `forder_state`, `fpay_state`, `faccept_state`, `fdelivery_flag` | 订单、支付、接单、履约状态 |
| `amount` | `ftotal_amount`, `fmerch_amount`, `fdiscount_amount`, `freduce_amount`, `ftotal_firstpay` | 订单金额、商户金额、优惠、首付 |
| `product` | `fsku_id`, `fproduct_id`, `fproduct_info`, `fproduct_id_version`, `frepayment_type`, `fsuihuan_flag` | 商品、产品工厂产品、还款方式 |
| `merchant` | `fmerch_id`, `fp_merch_id`, `fmerch_type`, `fmerch_sale_type` | 商户和商户销售类型 |
| `payment` | `fpay_type`, `fpay_way`, `fpay_channel`, `fpay_order_id`, `ffirstpay_time` | 首付和支付信息 |
| `repayment_plan` | `frepay_type`, `fmax_fq_num`, `fnext_repay_day`, `ftotal_capital`, `ftotal_mon_fee` | 下单时生成或约定的还款计划信息 |
| `risk_snapshot` | `frisk_product_code`, `frisk_product_name`, `frisk_sub_product_code`, `frisk_sub_product_name`, `frisk_decision_type`, `fis_credible_mac` | 下单时风控产品、决策版本、可信环境 |
| `environment` | `ftag`, `fip`, `fapp_source`, `fapp_source_name` | 下单设备、IP、App 环境 |
| `technical_metadata` | `fetl_time`, `fmodify_time`, deprecated RR fields | ETL、修改时间、废弃字段 |

## 关系

| 关系 | 目标节点 | 说明 |
|---|---|---|
| `placed_by` | `ont.entity.user` | 订单由用户发起或归属用户 |
| `has_state` | `ont.state.order_state` | 订单生命周期状态 |
| `has_repayment_snapshot` | `ont.state.order_repayment_snapshot` | 订单在观察日的还款/逾期快照 |
| `may_generate` | `ont.entity.repayment_bill` | 订单成交后可能生成还款账单 |
| `uses_product` | `ont.entity.product_offering` | 订单关联商品、产品或授信产品 |
| `placed_at` | `ont.entity.merchant` | 订单关联商户 |

## 边界

- `Order` 是稳定业务对象。
- `OrderState` 是订单状态，不是独立 Entity。
- 下单、支付、审核、成交、关单若只有时间字段，先作为生命周期节点；若有状态流转流水表，再升级为 `OrderStateChangedEvent`。
- 产品、业务线、交易类型的组合分类优先进入 Rule 和 Analytics，不为每个组合创建新 Entity。

