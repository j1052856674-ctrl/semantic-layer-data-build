# Table to Ontology Mapping

> 版本: v2.0
> 最后更新: 2026-06-17
> 状态: draft_pending_business_review

| 物理表 | 逻辑表 | 表粒度 | 主 Ontology 节点 | 类型 | 语义切面 | 证据 |
|---|---|---|---|---|---|---|
| `dp_fk_mart.fkfx_order_detail` | 风控订单宽表 | `order_id` | `ont.entity.order` | Entity | `core,lifecycle,state,amount,classification,product,merchant,payment,repayment_plan,pricing,risk_snapshot,business,delivery,environment,technical_metadata` | `data/mappings/table-cards/fkfx_order_detail.md` |
| `dp_fk_mart.dsv_order_daily` | 订单日汇总预计算表 | `fdate + 常用订单维度` | `ont.entity.order` | Entity | `precomputed,metrics,amount,business,classification,geography,channel` | `data/mappings/table-cards/dsv_order_daily.md` |
| `lx_dwd.dwd_ord_eco_order_detail_df` | 电商订单整合宽表 | 订单 | `ont.entity.order` | Entity | `core,lifecycle,state,amount,product,business,membership_snapshot,risk_snapshot` | `data/domains/order/tables/电商订单整合宽表.md` |
| `dp_fk_mart.fkfx_order_backtrack_day` | 用户账单宽表 / 订单还款状态日快照 | `fuid + forder_id + f_p_date` | `ont.state.order_repayment_snapshot` | State | `identity,loan_amount,repayment_creation,repayment_progress,overdue_status,history_overdue,remaining_balance,installment_progress,due_schedule,clearance_status,pricing,technical_metadata` | `data/mappings/table-cards/fkfx_order_backtrack_day.md` |
| `dp_fk_mart.fkfx_repay_detail` | 风控账单宽表 | `frepay_id` | `ont.entity.repayment_bill` | Entity | `identity,classification,due_schedule,payable_amount,paid_amount,actual_cash_paid,remaining_balance,repayment_status,overdue_status,delay_status,reduction,finance_flow,technical_metadata` | `data/mappings/table-cards/fkfx_repay_detail.md` |
| `lx_dwd.dwd_usr_all_user_flag_df` | 用户基础信息标签宽表 | 用户快照 | `ont.state.user_profile_snapshot` | State | `identity,profile,credit,income,asset,membership,risk_snapshot` | `data/domains/user-credit/tables/用户基础信息标签宽表.md` |
| `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | 用户购买超市卡明细表 | 购买记录/订单 | `ont.entity.order` | Entity | `core,product,amount,business,repayment_plan,giftcard_snapshot` | `data/mappings/table-cards/giftcard_purchase_detail.md` |
| `lx_dws.dws_txn_all_cash_vip_order_detail_di` | 会员VIP订单明细表 | 会员订单 | `ont.entity.order` | Entity | `core,state,amount,membership_snapshot,product,business,refund` | `data/mappings/table-cards/vip_order_detail.md` |
| `lx_dws.dws_txn_all_cash_vip_order_detail_di` | 会员VIP订单明细表 | 用户会员状态 | `ont.state.membership` | State | `membership_status,validity,renewal,refund` | `data/mappings/table-cards/vip_order_detail.md` |
| `lx_dws.dws_ac_all_credit_order_detail_rt` | 授信提额事件宽表 | 授信/提额事件候选 | `ont.event.credit_authorization` | Event | `identity,lifecycle,amount,technical_metadata` | `data/mappings/table-cards/credit_authorization_event.md` |
| `dp_fk_mart.all_user_risk_level_df` | 用户风险分层表 | 用户风险快照 | `ont.state.risk_level` | State | `identity,risk_level,business_type` | `data/domains/risk-control/tables/用户风险分层表.md` |
| `dp_fk_mart.t_newticket_external_all` | 外部投诉工单表 | 工单 | `ont.case.complaint.external` | Case | `identity,lifecycle,status,category,handling_result` | `data/domains/risk-control/tables/外部投诉工单表.md` |
| `dp_fk_mart.t_newticket_isr_all` | 内部投诉工单表 | 工单 | `ont.case.complaint.internal` | Case | `identity,lifecycle,status,category,handling_result` | `data/domains/risk-control/tables/内部投诉工单表.md` |
| `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | 催收通话记录表 | 通话记录 | `ont.event.collection_call` | Event | `identity,lifecycle,call_result,overdue_snapshot,business_context` | `data/domains/risk-control/tables/催收通话记录表.md` |
| `lx_dwd.dwd_col_all_collector_trans_result_df` | 客服催收通话内容识别结果表 | 通话识别结果 | `ont.observation.call_insight` | Observation | `identity,intent,emotion,tag,model_result` | `data/domains/risk-control/tables/客服催收通话内容识别结果表.md` |
| `dp_fk_mart.fkfx_user_detail` | 用户明细宽表 | 用户快照 | `ont.state.user_profile_snapshot` | State | `identity,profile,credit,income,asset,risk_snapshot,channel,technical_metadata` | `data/mappings/table-cards/fkfx_user_detail.md` |
| `dp_fk_mart.dws_usr_all_flag_df` | 用户标签宽表 | 用户快照 | `ont.state.user_profile_snapshot` | State | `identity,profile,credit,income,asset,risk_snapshot,channel,technical_metadata` | `data/mappings/table-cards/dws_usr_all_flag_df.md` |
| `lx_dws.dws_usr_all_flag_df` | 用户标签宽表 | 用户快照 | `ont.state.user_profile_snapshot` | State | `identity,profile,credit,income,asset,risk_snapshot,channel,technical_metadata` | `data/mappings/table-cards/dws_usr_all_flag_df.md` |
| `lx_dws.dws_usr_eco_user_label_df` | 电商业务-用户标签集合表 | 用户快照 | `ont.state.user_profile_snapshot` | State | `identity,profile,credit,income,asset,risk_snapshot,channel,technical_metadata` | `data/mappings/table-cards/dws_usr_eco_user_label_df.md` |
| `dp_jckx_mart.jsjq_wide_order_id` | 极速借钱宽表 | 订单 | `ont.entity.order` | Entity | `core,lifecycle,state,product,user_classification,technical_metadata` | `data/domains/order/tables/极速借钱宽表.md` |
| `dp_fk_cm_mart.jy_order_scenes_new_driver_2` | 订单场景流水表 | 订单场景 | `ont.entity.order` | Entity | `core,lifecycle,state,product,scene,technical_metadata` | `data/domains/order/tables/订单场景流水表.md` |
| `dp_jckx_mart.rmodel3_loanin_order_risk_label` | 订单级逾期标签表 | 订单逾期标签 | `ont.state.order_repayment_snapshot` | State | `identity,overdue_status,risk_snapshot,technical_metadata` | `data/domains/risk-control/tables/订单级逾期标签表.md` |
| `dp_jckx_mart.rmodel3_daily_order_dz_score` | 订单维度评分宽表 | 订单评分 | `ont.state.risk_level` | State | `identity,risk_score,technical_metadata` | `data/domains/risk-control/tables/订单维度评分宽表.md` |
| `dp_jckx_mart.rmodel3_daily_user_dz_score` | 用户维度评分宽表 | 用户评分 | `ont.state.risk_level` | State | `identity,risk_score,technical_metadata` | `data/domains/risk-control/tables/用户维度评分宽表.md` |
| `lx_dwd.dwd_rsk_all_credit_detail_df` | 授信-各类型额度基础表 | 额度基础 | `ont.state.user_profile_snapshot` | State | `identity,credit,limit,technical_metadata` | `data/domains/user-credit/tables/授信-各类型额度基础表.md` |
| `dp_jckx_mart.mis_union` | 订单还款-余额月快照宽表 | 订单月快照 | `ont.state.order_repayment_snapshot` | State | `identity,loan_amount,repayment_progress,remaining_balance,technical_metadata` | `data/domains/user-credit/tables/订单还款-余额月快照宽表.md` |


