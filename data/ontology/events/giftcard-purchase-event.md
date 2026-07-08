# Event: GiftCardPurchaseEvent 超市卡购买事件（兼容入口）

> id: `ont.event.giftcard_purchase`
> type: `Event`
> actor: `ont.entity.user`
> status: `superseded_by_ont.entity.order`

## 定义

兼容旧入口：用户购买超市卡/超市金相关的交易事实。v2.1 后，超市卡购买明细的主归属为 `ont.entity.order`，产品/卡类型归入产品或礼品卡切面；只有找到独立礼品卡事件流水或稳定事件 ID 时，才重新升级为 Event。

## 关键语义

| 语义 | 字段示例 | 说明 |
|---|---|---|
| 订单 ID | `fgift_order_id` | 礼品卡订单 ID |
| 用户 ID | `fuid` | 用户唯一 ID |
| 订单状态 | `fgift_order_state` | 成功购买规则使用 |
| 购买金额 | `fgift_amount` | 礼品卡金额 |
| 退款标记 | `frefund_flag` | 1 表示退卡 |
| 退款金额 | `frefund_amount` | 退款金额 |
| 卡类型 | `fis_csj_flag` | 0=超市卡，1=超市金 |
| 过期时间 | `fgift_expire_time` | 礼品卡过期时间 |

## 规则

| 规则节点 | 说明 |
|---|---|
| `rule.giftcard_purchase_success` | `fgift_order_state >= 350` 视为成功购买 |
| `rule.giftcard_refund` | `frefund_flag = 1` 视为退卡 |
| `rule.exclude_csj` | `fis_csj_flag = 0` 限定超市卡，排除超市金 |

## 来源映射

| 来源 | 值 |
|---|---|
| 逻辑表 | 用户购买超市卡明细表 |
| 物理表 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` |
| 证据文件 | `data/domains/user-credit/tables/用户购买超市卡明细表.md` |


