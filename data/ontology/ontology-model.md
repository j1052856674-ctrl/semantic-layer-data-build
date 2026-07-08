# 项目 Ontology 总图

> 版本: v2.0
> 最后更新: 2026-06-17
> 来源: `data/domains/*/tables/*.md`, `data/_ai-routing.md`, 用户业务复核
> 状态: draft_pending_business_review

## 一、核心结论

当前项目的 v2 本体不再只以 `User` 为中心，而是以风控常用的核心对象和观察粒度组织：

- `User`: 用户对象。
- `Order`: 订单对象。全量交易和授信订单以稳定 `order_id` 追踪。
- `OrderRepaymentSnapshot`: 订单还款状态日快照。粒度是用户 + 订单 + 观察日期，用于风控日常看逾期、剩余本金、还款和结清状态。
- `RepaymentBill`: 还款账单对象。已确认 `dp_fk_mart.fkfx_repay_detail` 提供稳定账单号 `frepay_id`。
- `ProductOffering`: 产品/商品/授信产品对象或分类结果。
- `ComplaintCase`: 投诉工单。
- `CollectionCallEvent` 与 `CallInsightObservation`: 催收通话和通话识别结果。
- `CreditAuthorizationEvent`: 授信申请、通过或额度调整过程的候选事件节点。

加工宽表的主节点按表粒度决定；字段再拆成语义切面，而不是把一张宽表直接等同于一个 Event 或 State。

## 二、当前核心节点

| 业务对象/事实 | 来源域 | Ontology 类型 | 节点 | 判断理由 |
|---|---|---|---|---|
| 用户 | user-credit | Entity | `ont.entity.user` | 有稳定 `fuid/uid`，可长期追踪 |
| 风控订单 | risk/order | Entity | `ont.entity.order` | 一行一个 `order_id`，全量交易和授信订单主对象 |
| 订单状态 | risk/order | State | `ont.state.order_state` | `forder_state` 等状态码表示订单生命周期状态 |
| 订单还款状态日快照 | user-credit | State/Snapshot | `ont.state.order_repayment_snapshot` | `fuid + forder_id + f_p_date` 粒度观察订单账务/逾期状态 |
| 还款账单 | user-credit | Entity | `ont.entity.repayment_bill` | `dp_fk_mart.fkfx_repay_detail` 提供稳定账单号 `frepay_id` |
| 产品/商品/授信产品 | order/risk | Entity / Classification | `ont.entity.product_offering` | `fproduct_id`、`fsku_id`、风控产品、还款方式等可形成产品轴 |
| 商户 | order | Entity draft | `ont.entity.merchant` | `fmerch_id`、父商户等可追踪商户对象 |
| 用户画像快照 | user-credit | State/Snapshot | `ont.state.user_profile_snapshot` | 用户基础信息、额度、收入、标签等快照 |
| 风险分层 | risk-control | State/Snapshot | `ont.state.risk_level` | 用户或订单观察时点的风险等级/业务分类 |
| 会员状态 | membership | State/Snapshot | `ont.state.membership` | 用户会员有效期、VIP 标记等状态 |
| 投诉工单 | risk-control | Case | `ont.case.complaint` | 有创建、处理、关闭生命周期 |
| 催收通话 | risk-control | Event | `ont.event.collection_call` | 一次拨打/接听/挂断通话行为 |
| 授信/提额事件 | user-credit | Event | `ont.event.credit_authorization` | 授信申请、通过或额度调整过程；字段字典确认前为候选节点 |
| 通话识别 | risk-control | Observation | `ont.observation.call_insight` | 对通话文本/情绪/意图的识别结果 |

## 三、关系图

```mermaid
graph TD
    User["Entity: User 用户"]
    Order["Entity: Order 订单"]
    OrderState["State: OrderState 订单状态"]
    RepaySnapshot["State: OrderRepaymentSnapshot 订单还款状态日快照"]
    RepaymentBill["Entity: RepaymentBill 还款账单"]
    Product["Entity: ProductOffering 产品/商品/授信产品"]
    Merchant["Entity draft: Merchant 商户"]
    UserProfile["State: UserProfileSnapshot 用户画像快照"]
    RiskLevel["State: RiskLevelState 风险分层"]
    Membership["State: MembershipState 会员状态"]
    Complaint["Case: ComplaintCase 投诉工单"]
    CollectionCall["Event: CollectionCallEvent 催收通话"]
    CallInsight["Observation: CallInsightObservation 通话识别"]

    User -->|places_or_owns| Order
    User -->|has_snapshot| UserProfile
    User -->|has_risk_state| RiskLevel
    User -->|has_membership_state| Membership

    Order -->|has_state| OrderState
    Order -->|has_repayment_snapshot| RepaySnapshot
    Order -->|may_generate| RepaymentBill
    Order -->|uses_product| Product
    Order -->|placed_at| Merchant
    Order -->|has_risk_snapshot| RiskLevel
    Order -->|has_membership_snapshot| Membership

    RepaySnapshot -->|observes| Order
    RepaySnapshot -->|related_to| User
    RepaySnapshot -->|summarizes| RepaymentBill

    Complaint -->|related_to| User
    Complaint -->|may_related_to| Order
    Complaint -->|may_related_to| RepaymentBill

    User -->|receives| CollectionCall
    CollectionCall -->|has_observation| CallInsight
```

## 四、顶层关系词表

| 关系 | 主语 | 宾语 | 说明 |
|---|---|---|---|
| `places_or_owns` | User | Order | 用户发起或拥有一笔订单/授信交易 |
| `has_state` | Order | OrderState | 订单拥有当前或最终生命周期状态 |
| `has_repayment_snapshot` | Order | OrderRepaymentSnapshot | 订单在某观察日的还款/逾期状态 |
| `observes` | OrderRepaymentSnapshot | Order | 快照观察某笔订单 |
| `related_to` | OrderRepaymentSnapshot | User | 快照关联用户 |
| `may_generate` | Order | RepaymentBill | 订单成交后可能生成一组还款账单 |
| `summarizes` | OrderRepaymentSnapshot | RepaymentBill | 快照可汇总底层账单状态，账单明细来源为 `fkfx_repay_detail` |
| `uses_product` | Order | ProductOffering | 订单对应产品、商品、授信产品或产品分类 |
| `placed_at` | Order | Merchant | 订单关联商户 |
| `has_snapshot` | User | UserProfileSnapshot | 用户在某观察日/加工口径下的画像快照 |
| `has_risk_state` | User | RiskLevelState | 用户风险分层状态 |
| `has_risk_snapshot` | Order | RiskLevelState | 订单发生时携带的风控快照 |
| `has_membership_state` | User | MembershipState | 用户会员状态 |
| `related_to` | ComplaintCase | User/Order/RepaymentBill | 投诉工单关联用户、订单或账单 |
| `receives` | User | CollectionCallEvent | 用户收到催收通话 |
| `has_observation` | CollectionCallEvent | CallInsightObservation | 通话事件产生识别结果 |

## 五、关键建模取舍

### 1. 订单从 Event 修正为 Entity

订单有稳定 `order_id`，并且在风控中长期被追踪、关联账单、支付、产品、商户、风险决策和生命周期状态，因此建为 `ont.entity.order`。

`forder_state` 是订单状态机编码，归入 `ont.state.order_state`。下单、二审、360 状态、关单等时间字段是订单生命周期节点；只有出现订单状态流水表时，才单独升级为 `OrderStateChangedEvent`。

### 2. 订单还款回溯表不是单账单 Entity

`dp_fk_mart.fkfx_order_backtrack_day` 是风控加工后的用户 + 订单 + 日期快照，用来观察每一天订单维度的还款、逾期、剩余本金、费用和结清状态。它归为 `ont.state.order_repayment_snapshot`。

底层账单业务对象 `RepaymentBill` 已由 `dp_fk_mart.fkfx_repay_detail` 确认；其主键为 `frepay_id`，可作为单账单明细查询入口。

### 3. 宽表字段按语义切面归属

订单宽表中描述用户、产品、商户、风控、支付、还款计划和下单环境的字段，不都算订单核心属性。它们在 Mapping 中分别标注为 `user_snapshot`、`product`、`merchant`、`risk_snapshot`、`payment`、`repayment_plan`、`environment` 等语义切面。

### 4. 分析对象仍然放在 Analytics

产品、业务线、风险产品、订单状态、逾期状态等可以作为维度；剩余本金、逾期本金、成交金额等是指标；用户当前最大逾期天数、近 N 日还款行为等是特征。这些不进入 Ontology 核心层。

## 六、证据文件

| 证据 | 用途 |
|---|---|
| `data/domains/order/tables/电商订单整合宽表.md` | 订单生命周期、金额、产品、渠道等证据 |
| `data/domains/user-credit/tables/用户账单宽表.md` | 订单还款状态日快照、逾期、剩余本金、账期进度证据 |
| `data/domains/user-credit/tables/风控账单宽表.md` | 单账单明细、账单号、应还/已还/待还、延期、减免和资金流证据 |
| `data/domains/user-credit/tables/用户基础信息标签宽表.md` | 用户画像和额度快照证据 |
| `data/domains/risk-control/tables/用户风险分层表.md` | 风险分层证据 |
| `data/domains/membership/tables/会员VIP订单明细表.md` | 会员订单、会员状态、有效期、续费和退费证据；完整归属卡见 `data/mappings/table-cards/vip_order_detail.md` |
| `data/domains/risk-control/tables/*.md` | 投诉、催收、通话识别证据 |
| `data/mappings/table-cards/*.md` | 每张表到 Ontology 的归属卡 |


