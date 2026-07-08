# SQL模板表与语义层表字段重叠对比报告
生成时间: 2026-06-25
SQL模板表数: 17
现有语义层表数: 13

## 一、纯新表（SQL模板中出现但语义层未收录）

- `dp_fk_mart.fkfx_user_detail` (42 个字段)
- `lx_dim.dim_usr_all_user_credit_df` (6 个字段)
- `lx_dim.dim_usr_all_user_credit_limit_df` (8 个字段)
- `lx_dws.dws_cash_vip_order_detail` (26 个字段)
- `lx_dws.dws_clk_fql_user_behavior_page_path_business_di` (8 个字段)
- `lx_dws.dws_mk_eco_use_giftcard_detail_df` (5 个字段)
- `lx_dws.dws_usr_all_flag_df` (19 个字段)
- `lx_dws.dws_usr_eco_user_label_df` (28 个字段)

共 8 张纯新表

## 二、已有表字段重叠分析

### 用户画像详情 vs 用户基础信息标签宽表

- SQL表: `dp_fk_mart.fkfx_user_detail` (42 字段)
- 语义层表: `lx_dwd.dwd_usr_all_user_flag_df` (63 字段)
- **重叠字段数**: 7 (16.7%)
- SQL独有字段: 35
- 语义层独有字段: 56

**重叠字段**:
  - `fcompany`
  - `fdomicile_area`
  - `fdomicile_city`
  - `fdomicile_provice`
  - `fec_auth_time`
  - `fis_employee`
  - `fuser_type`

**SQL独有字段**:
  - `factivity_name`
  - `fagent`
  - `fagent_code_name`
  - `fauth_jsjq_user_type`
  - `fbind_time`
  - `fbirthday`
  - `fcollege_level`
  - `fcontract_cnt`
  - `fcredit_card_type_name_first`
  - `fcredit_get_time`
  - `fcredit_limit_level`
  - `fcredit_limit_type`
  - `fdipaijia_tag`
  - `fdomicile_city_level`
  - `fdomicile_city_level_name`
  - `ffirst_channel_code`
  - `ffirst_channel_name`
  - `fgroup_code`
  - `fgroup_name`
  - `fhometown`
  ... 等共 35 个

### 用户额度详情 vs 用户基础信息标签宽表

- SQL表: `lx_dim.dim_usr_all_user_credit_limit_df` (8 字段)
- 语义层表: `lx_dwd.dwd_usr_all_user_flag_df` (63 字段)
- **重叠字段数**: 0 (0.0%)
- SQL独有字段: 8
- 语义层独有字段: 63

**SQL独有字段**:
  - `fcreate_time`
  - `fcredit_card_type`
  - `fcredit_card_type_name`
  - `fle_create_time`
  - `fle_gu_credit_limit`
  - `fzx_total_credit_limit`
  - `fzx_total_usable_credit_limit`
  - `fzx_total_val_credit_limit`

### 用户信贷详情 vs 用户基础信息标签宽表

- SQL表: `lx_dim.dim_usr_all_user_credit_df` (6 字段)
- 语义层表: `lx_dwd.dwd_usr_all_user_flag_df` (63 字段)
- **重叠字段数**: 1 (16.7%)
- SQL独有字段: 5
- 语义层独有字段: 62

**重叠字段**:
  - `fbill_day`

**SQL独有字段**:
  - `fauth_jsjq_user_type`
  - `fgroup_name`
  - `fis_lhk`
  - `fis_pre_auth`
  - `fpre_auth_status`

### 电商用户标签 vs 用户基础信息标签宽表

- SQL表: `lx_dws.dws_usr_eco_user_label_df` (28 字段)
- 语义层表: `lx_dwd.dwd_usr_all_user_flag_df` (63 字段)
- **重叠字段数**: 0 (0.0%)
- SQL独有字段: 28
- 语义层独有字段: 63

**SQL独有字段**:
  - `falipay_contract_flag`
  - `falipay_contract_time`
  - `fapp_active_in30d`
  - `fapp_active_in60d`
  - `fapp_active_in7d`
  - `fapp_active_label`
  - `feco_deal_amount_in30d`
  - `feco_deal_cnt_in30d`
  - `feco_liulan_in30d`
  - `feco_liulan_in7d`
  - `feco_liulan_label`
  - `feco_order_cnt_in30d`
  - `feco_total_deal_amount`
  - `feco_total_deal_cnt`
  - `feco_total_order_amount`
  - `feco_total_order_cnt`
  - `ffirst_app_active_date`
  - `flast_app_active_date`
  - `flast_open_app_version`
  - `flast_open_device_brand`
  ... 等共 28 个

### 用户标签宽表 vs 用户基础信息标签宽表

- SQL表: `lx_dws.dws_usr_all_flag_df` (19 字段)
- 语义层表: `lx_dwd.dwd_usr_all_user_flag_df` (63 字段)
- **重叠字段数**: 19 (100.0%)
- SQL独有字段: 0
- 语义层独有字段: 44

**重叠字段**:
  - `fcar_flag`
  - `fent_status`
  - `fhas_child`
  - `fhouse_flag`
  - `findustry_category_lvl1`
  - `findustry_category_lvl2`
  - `fjy_income_date`
  - `fjy_income_flag`
  - `fjy_income_grp`
  - `fjy_income_score`
  - `fmarriage_flag`
  - `fshare_holder`
  - `fxf_income_date`
  - `fxf_income_flag`
  - `fxf_income_grp`
  - `fxf_income_score`
  - `income_date`
  - `income_flag`
  - `income_grp`

### SQL电商订单 vs 语义层电商订单

- SQL表: `lx_dwd.dwd_ord_eco_order_detail_df` (4 字段)
- 语义层表: `lx_dwd.dwd_ord_eco_order_detail_df` (105 字段)
- **重叠字段数**: 0 (0.0%)
- SQL独有字段: 4
- 语义层独有字段: 105

**SQL独有字段**:
  - `eco_deal_amount`
  - `eco_deal_cnt`
  - `eco_order_amount`
  - `eco_order_cnt`

### SQL超市卡购买 vs 语义层超市卡购买

- SQL表: `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` (10 字段)
- 语义层表: `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` (113 字段)
- **重叠字段数**: 0 (0.0%)
- SQL独有字段: 10
- 语义层独有字段: 113

**SQL独有字段**:
  - `gc_active_cnt`
  - `gc_buy`
  - `gc_buy_amt`
  - `gc_cnt`
  - `gc_frozen_amt`
  - `gc_frozen_cnt`
  - `gc_last`
  - `gc_ref_amt`
  - `gc_ref_cnt`
  - `gc_remain_amt`

### SQL账单回溯 vs 语义层账单回溯

- SQL表: `dp_fk_mart.fkfx_order_backtrack_day` (28 字段)
- 语义层表: `dp_fk_mart.fkfx_order_backtrack_day` (50 字段)
- **重叠字段数**: 23 (82.1%)
- SQL独有字段: 5
- 语义层独有字段: 27

**重叠字段**:
  - `fannual_rate`
  - `fbefore_clear_flag`
  - `fclear_date`
  - `fcurrent_is_delay`
  - `fcurrent_left_fcapital`
  - `fcurrent_left_fee`
  - `fcurrent_left_handle_fee`
  - `fcurrent_left_index`
  - `fcurrent_left_manage_fee`
  - `fcurrent_left_penalty`
  - `fcurrent_month_repay`
  - `fcurrent_overdue_captial`
  - `fcurrent_overdue_day`
  - `fdate`
  - `ffirst_repay_date`
  - `ffour_repay_date`
  - `fhistory_first_overdue_day`
  - `fis_create_repay`
  - `forder_capital`
  - `forder_id`
  ... 等共 23 个

**SQL独有字段**:
  - `d1`
  - `d2`
  - `d3`
  - `d4`
  - `left_idx`

### SQL还款明细 vs 语义层还款明细

- SQL表: `dp_fk_mart.fkfx_repay_detail` (9 字段)
- 语义层表: `dp_fk_mart.fkfx_repay_detail` (106 字段)
- **重叠字段数**: 0 (0.0%)
- SQL独有字段: 9
- 语义层独有字段: 106

**SQL独有字段**:
  - `max_overdue_day`
  - `overdue_amt`
  - `overdue_cnt`
  - `paid_amt`
  - `paid_cnt`
  - `pending_cnt`
  - `should_repay_amt`
  - `should_repay_cnt`
  - `ym`

### SQL风险分层 vs 语义层风险分层

- SQL表: `dp_fk_mart.all_user_risk_level_df` (3 字段)
- 语义层表: `dp_fk_mart.all_user_risk_level_df` (5 字段)
- **重叠字段数**: 3 (100.0%)
- SQL独有字段: 0
- 语义层独有字段: 2

**重叠字段**:
  - `cust_prime_level`
  - `f_p_date`
  - `fuser_business_type`

### SQL外部投诉 vs 语义层外部投诉

- SQL表: `dp_fk_mart.t_newticket_external_all` (33 字段)
- 语义层表: `dp_fk_mart.t_newticket_external_all` (50 字段)
- **重叠字段数**: 16 (48.5%)
- SQL独有字段: 17
- 语义层独有字段: 34

**重叠字段**:
  - `fcate_level_1`
  - `fcate_level_2`
  - `fcate_level_3`
  - `fcomplete_path`
  - `fcreate_time`
  - `fdescription`
  - `flevel_1`
  - `flevel_2`
  - `flevel_3`
  - `flevel_4`
  - `flevel_5`
  - `flevel_6`
  - `flevel_7`
  - `flevel_8`
  - `fprocess_result`
  - `fticket_id`

**SQL独有字段**:
  - `channel`
  - `demand`
  - `ext_account`
  - `ext_blackcat`
  - `ext_collection`
  - `ext_credit`
  - `ext_derivative`
  - `ext_last_time`
  - `ext_open`
  - `ext_regulator`
  - `ext_severe`
  - `ext_total`
  - `fcontent`
  - `fund_party`
  - `severity`
  - `src`
  - `status`

### SQL内部投诉 vs 语义层内部投诉

- SQL表: `dp_fk_mart.t_newticket_isr_all` (11 字段)
- 语义层表: `dp_fk_mart.t_newticket_isr_all` (75 字段)
- **重叠字段数**: 0 (0.0%)
- SQL独有字段: 11
- 语义层独有字段: 75

**SQL独有字段**:
  - `isr_angry`
  - `isr_claim`
  - `isr_collection`
  - `isr_complain`
  - `isr_credit`
  - `isr_last_time`
  - `isr_max_claim`
  - `isr_mention_loss`
  - `isr_open`
  - `isr_severe`
  - `isr_total`

### SQL催收通话 vs 语义层催收通话

- SQL表: `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` (17 字段)
- 语义层表: `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` (62 字段)
- **重叠字段数**: 7 (41.2%)
- SQL独有字段: 10
- 语义层独有字段: 55

**重叠字段**:
  - `fanswer_status`
  - `fcall_time`
  - `fcollection_case_status`
  - `fcontact_relation`
  - `fduration`
  - `foverdue_day`
  - `fqueue_name`

**SQL独有字段**:
  - `cnt`
  - `col_connected`
  - `col_last_call`
  - `col_max_dpd`
  - `col_promise`
  - `col_stopped`
  - `col_to_self`
  - `col_to_third`
  - `col_total`
  - `conn`

### SQL授信提额 vs 语义层授信提额

- SQL表: `lx_dws.dws_ac_all_credit_order_detail_rt` (4 字段)
- 语义层表: `lx_dws.dws_ac_all_credit_order_detail_rt` (7 字段)
- **重叠字段数**: 0 (0.0%)
- SQL独有字段: 4
- 语义层独有字段: 7

**SQL独有字段**:
  - `cnt`
  - `dt`
  - `last_succ_time`
  - `succ`

## 三、总结与建议

### 3.1 表级别结论

| 表名 | 状态 | 重叠度 | 建议 |
|------|------|--------|------|
| `dp_fk_mart.all_user_risk_level_df` | 已有 | 100% | 字段基本覆盖 |
| `dp_fk_mart.fkfx_order_backtrack_day` | 已有 | 82% | 字段基本覆盖 |
| `dp_fk_mart.fkfx_repay_detail` | 已有 | 0% | 需补充字段 |
| `dp_fk_mart.fkfx_user_detail` | 新表 | N/A | 建议创建Evidence+table-card |
| `dp_fk_mart.t_newticket_external_all` | 已有 | 48% | 需补充字段 |
| `dp_fk_mart.t_newticket_isr_all` | 已有 | 0% | 需补充字段 |
| `lx_dim.dim_usr_all_user_credit_df` | 新表 | N/A | 建议创建Evidence+table-card |
| `lx_dim.dim_usr_all_user_credit_limit_df` | 新表 | N/A | 建议创建Evidence+table-card |
| `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | 已有 | 41% | 需补充字段 |
| `lx_dwd.dwd_ord_eco_order_detail_df` | 已有 | 0% | 需补充字段 |
| `lx_dws.dws_ac_all_credit_order_detail_rt` | 已有 | 0% | 需补充字段 |
| `lx_dws.dws_cash_vip_order_detail` | 新表 | N/A | 建议创建Evidence+table-card |
| `lx_dws.dws_clk_fql_user_behavior_page_path_business_di` | 新表 | N/A | 建议创建Evidence+table-card |
| `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | 已有 | 0% | 需补充字段 |
| `lx_dws.dws_mk_eco_use_giftcard_detail_df` | 新表 | N/A | 建议创建Evidence+table-card |
| `lx_dws.dws_usr_all_flag_df` | 新表 | N/A | 建议创建Evidence+table-card |
| `lx_dws.dws_usr_eco_user_label_df` | 新表 | N/A | 建议创建Evidence+table-card |

### 3.2 字段重叠管理建议

1. **用户画像类表（fkfx_user_detail, dim_usr_all_user_credit_limit_df 等）**:
   - 与 `用户基础信息标签宽表` 存在大量字段重叠
   - 建议作为 `ont.state.user_profile_snapshot` 的补充来源，而非替代
   - 重复字段在 Mapping 中标注多来源

2. **订单/账单类表**:
   - 字段重叠度较高，SQL模板中的字段基本被语义层覆盖
   - SQL模板中的计算字段（如 eco_order_cnt）属于派生指标，不在语义层字段中

3. **新表加入优先级**:
   - P0: `fkfx_user_detail`（用户画像核心，字段最多）
   - P1: `dws_usr_eco_user_label_df`, `dws_usr_all_flag_df`（电商标签、用户标签）
   - P2: `dws_mk_eco_use_giftcard_detail_df`（超市卡核销）
   - P2: `dws_clk_fql_user_behavior_page_path_business_di`（行为路径）

