# Event: EcommerceOrderEvent 电商订单事件（兼容入口）

> id: `ont.event.ecommerce_order`
> type: `Event`
> status: `superseded_by_order_entity`

## 说明

本文件保留为 v1 兼容入口。v2 建模中，订单有稳定 `order_id`，订单宽表的主节点已修正为：

```text
ont.entity.order
```

订单表中的下单、支付、审核、成交、关单等字段是 `Order.lifecycle` 的生命周期节点；`forder_state` 是 `OrderState` 的状态机编码。

只有在出现订单状态流水表，例如 `order_id + old_state + new_state + change_time` 时，才新增真正的订单状态变更事件：

```text
OrderStateChangedEvent
```

权威定义见：

- `data/ontology/entities/order.md`
- `data/ontology/states/order-state.md`

