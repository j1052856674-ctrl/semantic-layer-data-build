# Entity: ProductOffering 产品/商品/授信产品

> id: `ont.entity.product_offering`
> type: `Entity`
> status: `draft_pending_business_review`

## 定义

ProductOffering 表示订单中被购买、使用或授信的产品/商品/产品工厂对象。它可以来自商品 SKU/SPU，也可以来自风控产品大类、授信卡类型、还款方式或 `order_type + sale_type` 的产品分类规则。

## 建模边界

- 有稳定产品 ID、产品名称、产品规则或产品生命周期时，可作为 ProductOffering。
- 仅由字段组合临时推导出的“产品概念”，先作为分类规则和分析维度，不直接升级为独立 Entity。
- 产品、业务线、业务场景是不同语义轴，不应强行建成单一树。

## 来源字段示例

| 来源 | 字段 | 说明 |
|---|---|---|
| 订单宽表 | `fsku_id`, `fproduct_id`, `fproduct_info`, `fproduct_id_version` | 商品/SKU/SPU/产品工厂产品 |
| 风控订单宽表 | `frisk_product_code`, `frisk_product_name`, `frisk_sub_product_code`, `frisk_sub_product_name` | 风控产品大类/子类 |
| 订单宽表 | `frepayment_type`, `fsuihuan_flag`, `fcredit_card_type`, `fcredit_card_type_name` | 还款方式、随借随还、授信卡类型 |
| 分类规则 | `forder_type + fsale_type` | 可推导乐花卡、乐花借钱等产品概念，待业务确认 |

## 关系

| 关系 | 目标节点 | 说明 |
|---|---|---|
| `used_by` | `ont.entity.order` | 订单使用或购买该产品 |
| `classified_by` | `ont.rule.classification` | 产品分类可能由规则推导 |

