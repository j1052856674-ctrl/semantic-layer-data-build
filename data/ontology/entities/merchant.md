# Entity: Merchant 商户

> id: `ont.entity.merchant`
> type: `Entity`
> status: `draft_pending_business_review`

## 定义

商户是订单交易中的供给方或销售主体，可由商户 ID、父商户 ID、商户类型和销售类型识别。当前项目先作为订单相关辅助对象，是否扩展为完整商户本体需看后续商户分析需求。

## 来源字段示例

| 字段 | 说明 |
|---|---|
| `fmerch_id` | 商户 ID |
| `fp_merch_id` | 父商户 ID |
| `fmerch_type` | 商户类型 |
| `fmerch_sale_type` | 商户销售类型 |
| `fmerch_amount` | 商户订单金额 |
| `fdevelopment_department_id` | 商户区域 ID |

## 关系

| 关系 | 目标节点 | 说明 |
|---|---|---|
| `receives_order` | `ont.entity.order` | 商户承接订单 |

