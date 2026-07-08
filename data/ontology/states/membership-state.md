# State: MembershipState 会员状态

> id: `ont.state.membership`
> type: `State`
> subject: `ont.entity.user`
> status: `draft_pending_business_review`

## 定义

用户会员身份、有效期、VIP 标识、自动续费和退费相关的状态。会员订单本身按 `ont.entity.order` 建模，本节点只承载用户会员状态和会员状态切面。

## 关键属性组

| 属性组 | 字段示例 | 说明 |
|---|---|---|
| 会员状态 | `fstatus`, `fis_vip_user_valid_flag` | 会员状态、当前是否生效 |
| 有效期 | `fvalid_start_time`, `fvalid_end_time` | 会员起效和失效时间 |
| 自动续费 | `fis_chose_auto_flag`, `frenewal_time`, `fvip_auto_renew_flag` | 是否续费、续费时间、自动续费标识 |
| VIP 标识 | `forder_vip_flag`, `forder_plus_vip_flag`, `fopen_sence_flag` | 电商订单中的会员标识 |
| 退款状态 | `frefund_flag`, `frefund_time`, `frefund_state`, `frefund_amount` | 退费相关状态和金额 |

## 来源映射

| 来源 | 值 |
|---|---|
| 逻辑表 | 会员VIP订单明细表、电商订单整合宽表 |
| 物理表 | `lx_dws.dws_txn_all_cash_vip_order_detail_di`, `lx_dwd.dwd_ord_eco_order_detail_df` |
| 证据文件 | `data/domains/membership/tables/会员VIP订单明细表.md`, `data/domains/order/tables/电商订单整合宽表.md` |

## 待确认决策引用

| Decision ID | 影响 | 优先级 |
|---|---|---|
| 会员订阅实体待实际使用时再建模 | 是否新增 MembershipSubscription Entity | P0 |
| 会员有效状态待有 SQL 使用证据时再补 | 会员有效状态规则 | P0 |


