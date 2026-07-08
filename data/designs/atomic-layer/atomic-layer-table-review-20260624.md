# 原子层表资产重构盘点

> 日期: 2026-06-24
> 范围: `data/domains/*/tables/*.md`、`data/mappings/table-cards/*.md`、`data/semantic-registry/*.jsonl`
> 口径: 本报告中的“不保留”指不保留为原子层主表或核心语义入口，不代表删除物理源表或 Evidence 证据文件。

## 1. 判定标准

合格原子表优先满足：

- 一行粒度明确，例如一笔订单、一个账单、一条通话、一个工单、一个用户-日期快照。
- 主键或准主键明确，且能说明是否需要观察日期、分区日期或有效期窗口。
- 主语义对象单一，字段可以有切面，但不能把多个独立对象的生命周期混成一个主入口。
- 有对应 table-card 或可补出 table-card，能回答主 Ontology 节点、关联节点、字段切面、规则、指标和路由边界。
- 高风险口径通过 Decision ID 管理，而不是在多个文件里散写中文结论。

## 2. 总体结论

当前 12 张 Evidence 表中：

- 3 张可以直接保留为核心原子主表：风控订单宽表、风控账单宽表、订单还款状态日快照。
- 5 张建议保留，但需要补 table-card 或统一粒度口径：用户画像快照、风险分层、催收通话、内部投诉、外部投诉。
- 1 张建议降级为兼容/历史口径：电商订单整合宽表。
- 3 张建议原子层重构拆分：会员 VIP 订单明细、超市卡购买明细、通话内容识别结果。

用户画像查询模板新增暴露了 8 类候选来源表。它们不是新的 Ontology 主体，而是围绕 `User`、`Order`、`RepaymentBill`、`ComplaintCase`、`CollectionCall` 的画像服务层取数入口。原子层处理上应优先拆成状态、事件、订单切面或衍生特征快照，避免形成新的画像大宽表主入口。

## 3. 逐表建议

| 物理表 | 逻辑表 | 当前主节点/粒度 | 结论 | 原子层处理建议 |
|---|---|---|---|---|
| `dp_fk_mart.fkfx_order_detail` | 风控订单宽表 | `ont.entity.order`；`order_id` / `forder_id` | 保留 | 作为通用订单核心原子表。补数据更新周期、分区字段、金额单位；订单成功已确认需按交易订单/电商订单/授信订单分场景套用规则；Evidence 文件仍是旧 11 章，应瘦身到轻量模板。 |
| `dp_fk_mart.fkfx_repay_detail` | 风控账单宽表 | `ont.entity.repayment_bill`；`frepay_id` | 保留 | 作为单账单核心原子表。继续补账单状态枚举、金额单位、分区口径；与订单日快照保持边界。 |
| `dp_fk_mart.fkfx_order_backtrack_day` | 用户账单宽表 / 订单还款状态日快照 | `ont.state.order_repayment_snapshot`；`fuid + forder_id + f_p_date` | 保留 | 作为订单还款状态日快照保留，不再叫单账单表；所有 JOIN 必须限制观察日期，避免订单金额被快照天数放大。 |
| `lx_dwd.dwd_usr_all_user_flag_df` | 用户基础信息标签宽表 | `ont.state.user_profile_snapshot`；用户 + 日期快照 | 保留但标准化 | 补 table-card；业务已确认该表用户字段为 `fuid`，不是 `uid`；按 profile、credit、income、asset、membership、risk_snapshot 切面标准化字段。 |
| `dp_fk_mart.all_user_risk_level_df` | 用户风险分层表 | `ont.state.risk_level`；用户 + 日期快照 | 保留但标准化 | 作为 P1 风险分层状态/维度表保留。补 table-card、分区/刷新、风险等级枚举和业务分类口径。 |
| `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | 催收通话记录表 | `ont.event.collection_call`；通话记录 | 保留但标准化 | 作为催收通话事件表保留。补 table-card，明确 `fcall_id`、`fcall_record_seq`、`fid` 的主键优先级；补接通率/有效通话规则。 |
| `dp_fk_mart.t_newticket_external_all` | 外部投诉工单表 | `ont.case.complaint.external`；`fticket_id` | 保留但合并建模 | 物理表保留；原子语义层建议统一到 `ComplaintCase`，用投诉来源/渠道区分内外部，而不是长期维护两套重复 Case 模型。 |
| `dp_fk_mart.t_newticket_isr_all` | 内部投诉工单表 | `ont.case.complaint.internal`；`fticket_id` | 保留但合并建模 | 同外部投诉。建议建设统一 `complaint_case_fact` 派生视图，并保留 source_system/channel 维度。 |
| `lx_dwd.dwd_ord_eco_order_detail_df` | 电商订单整合宽表 | `ont.entity.order`；电商订单兼容口径 | 不保留为核心原子主表 | 降级为 `ecommerce_order_compat` 或历史电商口径证据。通用订单问题优先走 `fkfx_order_detail`；如仍服务电商专题，必须单独补 table-card 和 runtime scope。 |
| `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | 用户购买超市卡明细表 | `ont.entity.order`；礼品卡/超市卡订单明细 | 原子层重构拆分 | Evidence 保留，但原子层不建议继续混在通用 Order。建议拆出 `giftcard_purchase_fact`、`giftcard_state_snapshot`、`giftcard_refund_event`，供应商/活动字段做维度或切面。 |
| `lx_dws.dws_txn_all_cash_vip_order_detail_di` | 会员VIP订单明细表 | `ont.entity.order` + `ont.state.membership`；一表双节点 | 原子层重构拆分 | Evidence 保留，但不保留为单一原子表。建议拆 `membership_order_fact`、`membership_state_snapshot`、`membership_refund_event`、`membership_product_dim`；先确认是否存在稳定订阅 ID。 |
| `lx_dwd.dwd_col_all_collector_trans_result_df` | 客服催收通话内容识别结果表 | `ont.observation.call_insight`；疑似通话转写片段/识别结果 | 原子层重构拆分 | Evidence 保留，但当前粒度不像通话级 Insight。建议拆为 `call_transcript_utterance`，粒度 `ftask_id + findex` 或等价键；再派生 `call_insight_summary`。通话表 JOIN 键仍需确认。 |

## 3.1 用户画像查询模板新增来源表复核

> 来源: 用户提供的 StarRocks 用户画像查询模板。以下表尚未都进入 Evidence/table-card，先作为原子层补充候选登记；新增表进入 Ontology / Mapping / Routing 前仍需按 `data/governance/ontology-change-gate.md` 走 Evidence、table-card、Decision ID 和 Registry 质量门禁。

| 物理表 | 查询块 | Ontology 归属 | 原子层处理建议 | 说明 |
|---|---|---|---|---|
| `dp_fk_mart.fkfx_user_detail` | `user_detail` | `ont.state.user_profile_snapshot` | 暂不作为核心原子主表；登记为 `user_profile_serving_compat` 或补充画像切面来源 | 该表是 mart 层用户详情画像，字段覆盖基础资料、渠道、认证、住址、公司、标签等，适合服务层画像查询；底层原子层仍优先使用更贴近源头的用户画像/认证/渠道/额度状态表。 |
| `lx_dim.dim_usr_all_user_credit_limit_df` | `credit_limit` | `ont.state.credit_account` / `ont.state.user_credit_limit` 候选 | 新增 `atomic_snapshot_user_credit_limit_day` 候选 | 额度总额、可用额度、估值额度、分期乐额度、额度类型等是用户授信状态切面；需确认分区/刷新日期和额度单位。 |
| `lx_dim.dim_usr_all_user_credit_df` | `credit` | `ont.state.credit_account` | 新增 `atomic_snapshot_user_credit_account_day` 候选 | 账单日、乐花卡、预授信状态、分组等属于用户信贷账户状态；不应混入用户基础画像核心字段。 |
| `lx_dws.dws_usr_eco_user_label_df` | `eco_label` | `ont.state.user_behavior_profile` / `analytics.features` | 新增 `atomic_snapshot_user_eco_behavior_label_day` 候选，偏衍生特征快照 | 电商累计/近 30 天、App 活跃、设备、还款履约等多为聚合标签；若用于 AI 问数，应明确指标窗口和派生来源。 |
| `lx_dws.dws_mk_eco_use_giftcard_detail_df` | `giftcard_spend` | `ont.event.giftcard_spend` 候选 | 新增 `atomic_event_giftcard_spend` 候选 | 该表表示超市卡实际核销消费，和购买表 `dws_mk_eco_buy_giftcard_detail_df1` 粒度不同；应作为独立消费事件，不塞进购买切面表。 |
| `lx_dws.dws_usr_all_flag_df` | `user_flag` | `ont.state.user_profile_snapshot` / `analytics.features` | 作为 `atomic_snapshot_user_profile_day` 的收入、资产、家庭、行业切面补充来源 | 字段包含婚姻/子女/车房/行业/收入分组，需确认与现有 `lx_dwd.dwd_usr_all_user_flag_df` 的关系、刷新周期和字段权威性。 |
| `lx_dws.dws_ac_all_credit_order_detail_rt` | `behavior_credit_monthly` | `ont.event.credit_application` / `ont.event.credit_limit_change` 候选 | 新增 `atomic_event_credit_authorization` 候选 | 授信/提额记录是事件，不是用户静态属性；当前 SQL 按 `f_p_date` 聚合，原子层应尽量保留申请/成功时间和订单级事件粒度。 |
| `lx_dws.dws_clk_fql_user_behavior_page_path_business_di` | `behavior_page_summary`, `behavior_credit_path` | `ont.event.app_page_visit` / `ont.event.app_page_transition` 候选 | 新增 `atomic_event_app_page_visit` 候选；路径汇总放分析层 derived view | 页面访问和前后页路径是行为事件；近 90 天汇总、平均停留时长、信贷转化路径属于分析层指标/派生视图。 |
| `lx_dws.dws_cash_vip_order_detail` | `vip_*` | `ont.entity.order` / `ont.state.membership` | 继续作为 `decision.membership.fee_scope` 的候选来源表 | 已在待确认项登记；需确认它与 `lx_dws.dws_txn_all_cash_vip_order_detail_di` 是否同源、别名或新权威来源。 |

模板中已覆盖的既有表继续沿用昨日判断：`all_user_risk_level_df` 保留为风险分层状态快照，`dwd_ord_eco_order_detail_df` 降级为电商兼容口径，`fkfx_order_backtrack_day` 保留为订单还款日快照，`fkfx_repay_detail` 保留为账单核心事实，内外部投诉表合并到 `ComplaintCase`，催收通话表保留为 `CollectionCall` 事件。

## 4. 优先级

P0 先做：

1. 会员 VIP 订单明细拆分，因为它当前一张表同时承载订单和会员状态，且影响会员费 P0 决策。
2. 电商订单整合宽表降级为兼容表，避免和风控订单核心表争夺通用 Order 主入口。
3. 通话内容识别结果表重新确认粒度，避免把转写片段误当成通话级观测结果。
4. 补齐 7 张 baseline 历史债务表的 table-card，补完后从 `registry-quality-baseline.json` 移除。
5. 按画像查询模板补充 `dim_usr_all_user_credit_limit_df`、`dim_usr_all_user_credit_df`、`dws_mk_eco_use_giftcard_detail_df`、`dws_ac_all_credit_order_detail_rt`、`dws_clk_fql_user_behavior_page_path_business_di` 的 Evidence/table-card 候选，先不直接进 `_ai-routing.md`。

P1 再做：

1. 超市卡明细拆分为购买、卡状态、退款、活动/供应商切面。
2. 内外部投诉工单统一为 `ComplaintCase` 标准事实视图。
3. 为缺 `semantic_property` 的表补字段属性，尤其是会员、超市卡、投诉、通话相关表。

## 5. 建议后的目标结构

```text
atomic/core/
  order_fact                <- dp_fk_mart.fkfx_order_detail
  repayment_bill_fact       <- dp_fk_mart.fkfx_repay_detail
  order_repayment_snapshot  <- dp_fk_mart.fkfx_order_backtrack_day

atomic/user/
  user_profile_snapshot     <- lx_dwd.dwd_usr_all_user_flag_df
  risk_level_snapshot       <- dp_fk_mart.all_user_risk_level_df

atomic/risk_control/
  complaint_case_fact       <- internal/external complaint normalized union
  collection_call_event     <- lx_dwd.dwd_col_rsk_cdr_sync_common_record_df
  call_transcript_utterance <- lx_dwd.dwd_col_all_collector_trans_result_df
  call_insight_summary      <- derived from transcript/recognition
  credit_authorization_event <- lx_dws.dws_ac_all_credit_order_detail_rt

atomic/behavior/
  app_page_visit_event      <- lx_dws.dws_clk_fql_user_behavior_page_path_business_di
  app_page_path_derived_view <- derived from page visit event

atomic/user/
  user_credit_limit_snapshot <- lx_dim.dim_usr_all_user_credit_limit_df
  user_credit_account_snapshot <- lx_dim.dim_usr_all_user_credit_df
  user_eco_behavior_label_snapshot <- lx_dws.dws_usr_eco_user_label_df

atomic/vertical/
  giftcard_purchase_fact
  giftcard_spend_event
  giftcard_state_snapshot
  giftcard_refund_event
  membership_order_fact
  membership_state_snapshot
  membership_refund_event
```

## 6. 已运行校验

- `python tools/validate_decisions.py --root .`：通过，22 decisions / 331 references。
- `python tools/build_semantic_registry.py --root .`：通过，生成 20 ontology nodes、13 table index、842 field index、16 rule index、16 validation rules。
- `python tools/validate_registry_quality.py --root .`：通过；7 个历史缺 table-card 问题仍由 baseline 压制。
