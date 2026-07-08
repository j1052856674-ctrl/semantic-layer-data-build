# Event: CreditAuthorization 授信/提额事件

> id: `ont.event.credit_authorization`
> status: draft_pending_evidence

## 定义

授信/提额事件表示用户发生授信申请、授信通过、提额申请或额度调整的业务过程。当前节点为候选建模入口，用于承接后续单独授信表；在字段字典和事件粒度未确认前，不替代订单表中的兼容授信通过口径。

## 核心属性

| 属性 | 字段候选 | 说明 |
|---|---|---|
| `event_identity` | `fuid`, `forder_id`, `f_p_date` | 用户、授信订单和日期候选；真实事件 ID 待确认 |
| `event_time` | `fcreate_time`, `fsuccess_time` | 申请、通过或成功时间候选 |
| `credit_amount` | `fcredit_limit`, `fcredit_limit_change` | 授信额度或额度变更候选，单位待确认 |
| `source_state` | 待补字段 | 成功/失败/审批状态待源表字段字典确认 |

## 来源

| 项 | 内容 |
|---|---|
| 候选来源表 | `lx_dws.dws_ac_all_credit_order_detail_rt` |
| Evidence | `data/domains/user-credit/tables/授信提额事件宽表.md` |
| Table-card | `data/mappings/table-cards/credit_authorization_event.md` |
| 兼容来源 | `dp_fk_mart.fkfx_order_detail where forder_type = 100` |

## 决策引用

| Decision ID | 影响 |
|---|---|
| 授信通过权威来源迁移待单独授信表字段字典和 SQL 使用证据补齐后再新增 Decision | 决定授信通过事件权威来源何时从订单兼容来源迁移到单独授信表 |
| 授信额度与信贷账户边界待实际使用时再补 | 决定授信额度、信贷账户快照与授信事件的边界 |


