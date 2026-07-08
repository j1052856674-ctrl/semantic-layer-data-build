# Entity: User 用户

> id: `ont.entity.user`
> type: `Entity`
> status: `draft_pending_business_review`

## 定义

用户是平台中的稳定业务主体，是订单、还款状态、风险分层、会员状态、投诉和催收通话等对象的共同关联主体。

## 标识

| 语义键 | 物理字段 | 证据 |
|---|---|---|
| 用户唯一 ID | `fuid` | 多数表通用关联键 |
| 用户唯一 ID | `uid` | 用户基础信息标签宽表 |

> 待确认：`uid/fuid 混用待新来源实际出现时再补`，确认 `uid` 与 `fuid` 是否完全等价，或仅在不同来源表中表示同一用户主键。

## 状态/快照

| 节点 | 说明 |
|---|---|
| `ont.state.user_profile_snapshot` | 用户画像、额度、收入、资产、标签等快照 |
| `ont.state.risk_level` | 用户风险分层和业务分类 |
| `ont.state.membership` | 用户会员有效期、会员状态、VIP 标识 |
| `ont.state.order_repayment_snapshot` | 用户关联订单在观察日的还款、逾期、剩余本金和结清快照 |

## 关联对象/事件

| 节点 | 说明 |
|---|---|
| `ont.entity.order` | 用户发起或拥有的订单/授信交易 |
| `ont.entity.repayment_bill` | 用户的还款账单对象，待账单明细表确认 |
| `ont.event.collection_call` | 用户收到的催收通话 |

## 案件与观测

| 节点 | 说明 |
|---|---|
| `ont.case.complaint.external` | 外部投诉工单 |
| `ont.case.complaint.internal` | 内部投诉工单 |
| `ont.observation.call_insight` | 通话内容识别结果 |

## 证据

- `data/_ai-routing.md`: 通用关联键 `fuid`
- `data/domains/user-credit/tables/用户基础信息标签宽表.md`
- `data/domains/user-credit/tables/用户账单宽表.md`
- `data/domains/risk-control/tables/用户风险分层表.md`



