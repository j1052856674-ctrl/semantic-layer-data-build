---
name: naming-mapping
description: 中文表名到逻辑表 ID 的命名映射表
metadata:
  type: reference
  created: 2026-07-03
  updated: 2026-07-03
---

# 中文表名 → 逻辑表 ID 命名映射表

> 本文件记录语义层所有表的中文名称与逻辑表 ID（`table.{domain}.{entity}`）之间的映射关系，以及对应的物理表名。
>
> **Domain 简写规则**：
> - `eco` — 电商/订单
> - `usr` — 用户/会员
> - `rsk` — 风控/催收
> - `crd` — 授信/额度
> - `bli` — 账单/还款
> - `mb`  — 会员/VIP

---

## 映射总表

| 中文名 | domain | entity | logical_id | aliases | Hive 物理表名 | SR 物理表名 |
|--------|--------|--------|------------|---------|---------------|-------------|
| 电商订单整合宽表 | eco | order_detail | table.eco.order_detail | `["电商订单整合宽表", "订单详情宽表"]` | lx_dwd.dwd_ord_eco_order_detail_df | lx_dwd.dwd_ord_eco_order_detail_df |
| 会员VIP订单明细表 | mb | vip_order_detail | table.mb.vip_order_detail | `["会员VIP订单明细表", "VIP订单明细"]` | lx_dws.dws_cash_vip_order_detail | lx_dws.dws_cash_vip_order_detail |
| 会员（超级会员）历史购买退费成功开通续费表 | mb | vip_history_purchase | table.mb.vip_history_purchase | `["会员（超级会员）历史购买退费成功开通续费表", "会员历史购买续费表"]` | lx_dws.dws_txn_all_cash_vip_order_detail_di | lx_dws.dws_txn_all_cash_vip_order_detail_di |
| 用户礼品卡（超市卡）订单宽表 | eco | giftcard_order | table.eco.giftcard_order | `["用户礼品卡（超市卡）订单宽表", "礼品卡订单宽表"]` | lx_dws.dws_mk_eco_buy_giftcard_detail_df | lx_dws.dws_mk_eco_buy_giftcard_detail_df1 |
| 催收通话记录表 | rsk | collection_call | table.rsk.collection_call | `["催收通话记录表", "催收通话记录"]` | lx_dwd.dwd_col_rsk_cdr_sync_common_record_df | lx_dwd.dwd_col_rsk_cdr_sync_common_record_df |
| 内部投诉工单表 | rsk | internal_complaint | table.rsk.internal_complaint | `["内部投诉工单表", "内部投诉"]` | dp_kf_mart.t_newticket_isr_all | dp_kf_mart.t_newticket_isr_all |
| 外部投诉工单表 | rsk | external_complaint | table.rsk.external_complaint | `["外部投诉工单表", "外部投诉"]` | dp_kf_mart.t_newticket_external_all | dp_kf_mart.t_newticket_external_all |
| 客服和催收通话内容识别表（语音转写文本）表 | rsk | call_transcription | table.rsk.call_transcription | `["客服和催收通话内容识别表（语音转写文本）表", "通话内容识别表", "语音转写表"]` | lx_dwd.dwd_col_all_collector_trans_result_df | lx_dwd.dwd_col_all_collector_trans_result_df |
| 授信-各类型额度基础表 | crd | credit_limit | table.crd.credit_limit | `["授信-各类型额度基础表", "额度基础表"]` | lx_dwd.dwd_rsk_all_credit_detail_df | lx_dwd.dwd_rsk_all_credit_detail_df |
| 用户基础信息标签宽表 | usr | user_basic_tags | table.usr.user_basic_tags | `["用户基础信息标签宽表", "用户标签宽表"]` | lx_dwd.dwd_usr_all_user_flag_df | dp_fk_mart.dws_usr_all_flag_df |
| 用户账单宽表 | bli | user_bill | table.bli.user_bill | `["用户账单宽表", "账单宽表"]` | dp_fk_mart.fkfx_order_backtrack_day | dp_fk_mart.fkfx_order_backtrack_day |
| 电商业务-用户标签集合表 | eco | user_label | table.eco.user_label | `["电商业务-用户标签集合表", "电商用户标签表"]` | lx_dws.dws_usr_eco_user_label_df | lx_dws.dws_usr_eco_user_label_df |
| 风控账单宽表 | rsk | risk_bill | table.rsk.risk_bill | `["风控账单宽表", "风控账单"]` | dp_fk_mart.fkfx_repay_detail | dp_fk_mart.fkfx_repay_detail |
| 极速借钱宽表 | usr | quick_loan | table.usr.quick_loan | `["极速借钱宽表", "极速借钱"]` | dp_jckx_mart.jsjq_wide_order_id | dp_jckx_mart.jsjq_wide_order_id |
| 订单场景流水表 | eco | order_scene | table.eco.order_scene | `["订单场景流水表", "场景流水表"]` | dp_fk_cm_mart.jy_order_scenes_new_driver_2 | dp_fk_cm_mart.jy_order_scenes_new_driver_2 |
| 订单宽表 | eco | order_wide | table.eco.order_wide | `["订单宽表", "订单总宽表"]` | dp_fk_mart.fkfx_order_detail | dp_fk_mart.fkfx_order_detail |
| 账单历史回溯表（日快照）表 | bli | bill_backtrack | table.bli.bill_backtrack | `["账单历史回溯表（日快照）表", "账单回溯表"]` | dp_fk_mart.fkfx_order_backtrack_day | dp_fk_mart.fkfx_order_backtrack_day |
| 用户维度评分宽表 | usr | user_dimension_score | table.usr.user_dimension_score | `["用户维度评分宽表", "用户评分宽表"]` | dp_jckx_mart.rmodel3_daily_user_dz_score | dp_jckx_mart.rmodel3_daily_user_dz_score |
| 用户风险分层表 | rsk | user_risk_level | table.rsk.user_risk_level | `["用户风险分层表", "风险分层表"]` | dp_fkqt_mart.all_user_risk_level_df | dp_fkqt_mart.all_user_risk_level_df |
| 订单级逾期标签表 | rsk | order_overdue | table.rsk.order_overdue | `["订单级逾期标签表", "订单逾期标签表"]` | dp_jckx_mart.rmodel3_loanin_order_risk_label | dp_jckx_mart.rmodel3_loanin_order_risk_label |
| 订单维度评分宽表 | usr | order_dimension_score | table.usr.order_dimension_score | `["订单维度评分宽表", "订单评分宽表"]` | dp_jckx_mart.rmodel3_daily_order_dz_score | dp_jckx_mart.rmodel3_daily_order_dz_score |
| 授信提额事件宽表 | crd | credit_raise_event | table.crd.credit_raise_event | `["授信提额事件宽表", "提额事件宽表"]` | lx_dws.dws_ac_all_credit_order_detail_rt | lx_dws.dws_ac_all_credit_order_detail_rt |
| 用户明细宽表 | usr | user_detail | table.usr.user_detail | `["用户明细宽表", "用户明细"]` | dp_fk_mart.fkfx_user_detail | dp_fk_mart.fkfx_user_detail |
| 用户购买超市卡明细表 | eco | giftcard_purchase | table.eco.giftcard_purchase | `["用户购买超市卡明细表", "超市卡购买明细"]` | lx_dws.dws_mk_eco_buy_giftcard_detail_df | lx_dws.dws_mk_eco_buy_giftcard_detail_df1 |
| 订单还款-余额月快照宽表 | bli | order_repay_balance | table.bli.order_repay_balance | `["订单还款-余额月快照宽表", "还款余额快照宽表"]` | dp_jckx_mart.mis_union | dp_jckx_mart.mis_union |
| 账单宽表（还款明细） | bli | bill_repay_detail | table.bli.bill_repay_detail | `["账单宽表（还款明细）", "还款明细宽表"]` | dp_fk_mart.fkfx_repay_detail | dp_fk_mart.fkfx_repay_detail |

---

## Domain 统计

| domain | 表数量 | 说明 |
|--------|--------|------|
| `eco` | 6 | 电商/订单域 |
| `usr` | 5 | 用户/会员域 |
| `rsk` | 6 | 风控/催收域 |
| `crd` | 2 | 授信/额度域 |
| `bli` | 4 | 账单/还款域 |
| `mb`  | 2 | 会员/VIP域 |

---

## 变更记录

| 日期 | 版本 | 变更说明 |
|------|------|----------|
| 2026-07-03 | v1.0 | 初始版本，覆盖 26 张表 |
