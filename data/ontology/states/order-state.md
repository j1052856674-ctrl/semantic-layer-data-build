# State: OrderState 订单状态

> id: `ont.state.order_state`
> type: `State`
> subject: `ont.entity.order`
> status: `draft_pending_business_review`

## 定义

订单状态表示订单对象当前或最终所处的生命周期状态。典型字段是 `forder_state`，它是订单状态机编码，可用于判断订单是否进入审核通过、成交、关单等阶段。

## 来源字段示例

| 字段 | 语义 |
|---|---|
| `forder_state` | 订单状态码 |
| `fsale_state` | 电商订单状态 |
| `fpay_state` | 首付支付状态 |
| `faccept_state` | 接单状态 |
| `fdelivery_flag` | 配送订单标记 |
| `forder_360_time` | 360 状态时间 |

## 生命周期节点

| 字段 | 节点 |
|---|---|
| `fcreate_time` | 下单时间 |
| `f1st_approve_time` | 一审通过时间 |
| `fsubmit_time` | 提交二审时间 |
| `f2nd_approve_time` | 二审通过时间 |
| `fpurchase_time` | 采购成功时间 |
| `freceive_time` | 收货时间 |
| `fclose_time` | 关单时间 |
| `faccount_date` | 订单成交/入账日期 |

## 边界

- 当前状态码是 State 属性，不是独立 Entity。
- 生命周期时间字段是 `Order.lifecycle` 的节点。
- 若未来出现 `order_id + old_state + new_state + change_time` 的状态流水表，再新增 `OrderStateChangedEvent`。

## 规则

| 规则 | 说明 |
|---|---|
| `rule.order_success` | 成功订单/成交订单分发规则，交易订单、电商订单、授信订单需分别套用对应阈值 |
| `rule.order_closed` | 关单判定，待确认状态码或 `fclose_time` 口径 |
