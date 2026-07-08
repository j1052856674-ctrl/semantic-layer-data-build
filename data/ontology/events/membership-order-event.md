# Event: MembershipOrderEvent 会员订单事件

> id: `ont.event.membership_order`
> type: `Event`
> actor: `ont.entity.user`
> status: `superseded_by_ont.entity.order`

## 定义

兼容旧入口：用户开通、续费、退费会员相关的订单事件。v2.1 后，会员订单主归属为 `ont.entity.order`，会员有效期和状态归入 `ont.state.membership`；只有找到独立事件流水或稳定事件 ID 时，才重新拆分会员开卡/续费/退费事件。

## 关键语义

| 语义 | 字段示例 | 说明 |
|---|---|---|
| 订单 ID | `forder_id` | 会员订单 ID |
| 用户 ID | `fuid` | 用户唯一 ID |
| 订单类型 | `forder_type`, `fsale_type`, `fdata_type` | 开通、周期内下单等类型 |
| 订单状态 | `forder_state` | 订单状态 |
| 创建时间 | `fcreate_time` | 订单创建时间 |
| 成交日期 | `faccount_date` | 成交日期 |
| 起效/失效 | `fvalid_start_time`, `fvalid_end_time` | 会员有效期 |
| 续费 | `fis_chose_auto_flag`, `frenewal_time` | 是否续费、续费时间 |
| 退费 | `frefund_flag`, `frefund_time`, `frefund_amount`, `frefund_state` | 退费相关字段 |

## 来源映射

| 来源 | 值 |
|---|---|
| 逻辑表 | 会员VIP订单明细表 |
| 物理表 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` |
| 证据文件 | `data/domains/membership/tables/会员VIP订单明细表.md` |

## 待确认

- 若找到独立会员事件流水或稳定事件 ID，再评估是否拆成 `MembershipOpenedEvent`、`MembershipRenewedEvent`、`MembershipRefundedEvent`。


