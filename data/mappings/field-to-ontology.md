# Field to Ontology Mapping

> 版本: v2.0
> 最后更新: 2026-06-17
> 状态: draft_pending_business_review

## 1. 风控订单宽表 / Order

| 表 | 字段 | Ontology 节点 | 属性路径 | 语义切面 | 字段角色 |
|---|---|---|---|---|---|
| 风控订单宽表 | `order_id` | `ont.entity.order` | `core.order_id` | identity | 主键 |
| 风控订单宽表 | `fp_order_id` | `ont.entity.order` | `core.parent_order_id` | identity | 父订单 |
| 风控订单宽表 | `fuid` | `ont.entity.user` | `user_id` | identity | 用户外键 |
| 风控订单宽表 | `forder_type` | `ont.entity.order` | `classification.order_type` | classification | 订单类型 |
| 风控订单宽表 | `fsale_type` | `ont.entity.order` | `classification.sale_type` | classification | 交易类型 |
| 风控订单宽表 | `fsub_order_type` | `ont.entity.order` | `classification.sub_order_type` | classification | 业务子分类 |
| 风控订单宽表 | `ftype_org` | `ont.entity.order` | `classification.original_trade_node` | classification | 原始交易节点 |
| 风控订单宽表 | `ftype_new` | `ont.entity.order` | `classification.trade_node` | classification | 交易节点 |
| 风控订单宽表 | `forder_state` | `ont.state.order_state` | `current_state` | state | 订单状态码 |
| 风控订单宽表 | `fpay_state` | `ont.state.order_state` | `pay_state` | state | 首付支付状态 |
| 风控订单宽表 | `faccept_state` | `ont.state.order_state` | `accept_state` | state | 订单接单情况 |
| 风控订单宽表 | `fcreate_time` | `ont.entity.order` | `lifecycle.created_at` | lifecycle | 下单时间 |
| 风控订单宽表 | `f1st_approve_time` | `ont.entity.order` | `lifecycle.first_approved_at` | lifecycle | 一审通过时间 |
| 风控订单宽表 | `fsubmit_time` | `ont.entity.order` | `lifecycle.second_approval_submitted_at` | lifecycle | 提交二审时间 |
| 风控订单宽表 | `f2nd_approve_time` | `ont.entity.order` | `lifecycle.second_approved_at` | lifecycle | 二审通过时间 |
| 风控订单宽表 | `fclose_time` | `ont.entity.order` | `lifecycle.closed_at` | lifecycle | 关单时间 |
| 风控订单宽表 | `faccount_date` | `ont.entity.order` | `lifecycle.accounted_date` | lifecycle | 成交/入账日期 |
| 风控订单宽表 | `forder_360_time` | `ont.entity.order` | `lifecycle.state_360_at` | lifecycle | 360 状态时间 |
| 风控订单宽表 | `ftotal_amount` | `ont.entity.order` | `amount.total_amount` | amount | 订单金额 |
| 风控订单宽表 | `fmerch_amount` | `ont.entity.order` | `amount.merchant_order_amount` | amount | 商户订单金额 |
| 风控订单宽表 | `fdiscount_amount` | `ont.entity.order` | `amount.discount_amount` | amount | 优惠券金额 |
| 风控订单宽表 | `freduce_amount` | `ont.entity.order` | `amount.flash_discount_amount` | amount | 限时惠优惠金额 |
| 风控订单宽表 | `ftotal_firstpay` | `ont.entity.order` | `payment.firstpay_amount` | payment | 首付金额 |
| 风控订单宽表 | `fpay_type` | `ont.entity.order` | `payment.firstpay_type` | payment | 首付支付方式 |
| 风控订单宽表 | `fpay_way` | `ont.entity.order` | `payment.pay_way` | payment | 支付方式 |
| 风控订单宽表 | `fpay_order_id` | `ont.entity.order` | `payment.pay_order_id` | payment | 支付单 ID |
| 风控订单宽表 | `ffirstpay_time` | `ont.entity.order` | `payment.firstpay_at` | payment | 首付时间 |
| 风控订单宽表 | `fsku_id` | `ont.entity.product_offering` | `sku_id` | product | 商品 SKU |
| 风控订单宽表 | `fproduct_id` | `ont.entity.product_offering` | `product_id` | product | 商品/产品 ID |
| 风控订单宽表 | `fproduct_info` | `ont.entity.product_offering` | `product_info` | product | 商品信息 |
| 风控订单宽表 | `frepayment_type` | `ont.entity.product_offering` | `repayment_type` | product | 产品还款方式 |
| 风控订单宽表 | `fsuihuan_flag` | `ont.entity.product_offering` | `is_suihuan` | product | 随借随还标记 |
| 风控订单宽表 | `fmerch_id` | `ont.entity.merchant` | `merchant_id` | merchant | 商户 ID |
| 风控订单宽表 | `fp_merch_id` | `ont.entity.merchant` | `parent_merchant_id` | merchant | 父商户 ID |
| 风控订单宽表 | `fmerch_type` | `ont.entity.merchant` | `merchant_type` | merchant | 商户类型 |
| 风控订单宽表 | `frepay_type` | `ont.entity.order` | `repayment_plan.repay_type` | repayment_plan | 还款类型 |
| 风控订单宽表 | `fmax_fq_num` | `ont.entity.order` | `repayment_plan.installment_count` | repayment_plan | 分期数 |
| 风控订单宽表 | `fnext_repay_day` | `ont.entity.order` | `repayment_plan.first_repay_day` | repayment_plan | 首次还款日 |
| 风控订单宽表 | `ftotal_capital` | `ont.entity.order` | `repayment_plan.monthly_capital` | repayment_plan | 每月应还本金 |
| 风控订单宽表 | `ftotal_mon_fee` | `ont.entity.order` | `repayment_plan.monthly_service_fee` | repayment_plan | 每月应还服务费 |
| 风控订单宽表 | `frisk_product_code` | `ont.entity.order` | `risk_snapshot.risk_product_code` | risk_snapshot | 风控大类 code |
| 风控订单宽表 | `frisk_product_name` | `ont.entity.order` | `risk_snapshot.risk_product_name` | risk_snapshot | 风控大类名称 |
| 风控订单宽表 | `frisk_sub_product_code` | `ont.entity.order` | `risk_snapshot.risk_sub_product_code` | risk_snapshot | 风控子类 code |
| 风控订单宽表 | `frisk_decision_type` | `ont.entity.order` | `risk_snapshot.risk_decision_type` | risk_snapshot | 风控版本/决策类型 |
| 风控订单宽表 | `fis_credible_mac` | `ont.entity.order` | `risk_snapshot.is_credible_mac` | risk_snapshot | 是否可信环境 |
| 风控订单宽表 | `fbusiness_department_id` | `ont.entity.order` | `business.department_id` | business | 业务部门 ID |
| 风控订单宽表 | `fbusiness_one_level_name` | `ont.entity.order` | `business.level1_name` | business | 一级业务名称 |
| 风控订单宽表 | `fbusiness_two_level_name` | `ont.entity.order` | `business.level2_name` | business | 二级业务名称 |
| 风控订单宽表 | `fbusiness_own` | `ont.entity.order` | `business.finance_kpi_class` | business | 财务 KPI 分类 |
| 风控订单宽表 | `fcompany_id` | `ont.entity.order` | `business.company_id` | business | 公司 |
| 风控订单宽表 | `ftag` | `ont.entity.order` | `environment.cookie_or_machine_code` | environment | 下单 cookie/机器码 |
| 风控订单宽表 | `fip` | `ont.entity.order` | `environment.ip` | environment | 下单 IP |
| 风控订单宽表 | `fapp_source` | `ont.entity.order` | `environment.app_source` | environment | 下单环境 |
| 风控订单宽表 | `fetl_time` | `ont.entity.order` | `technical_metadata.etl_time` | technical_metadata | ETL 时间 |

## 2. 订单还款状态日快照 / OrderRepaymentSnapshot

| 表 | 字段 | Ontology 节点 | 属性路径 | 语义切面 | 字段角色 |
|---|---|---|---|---|---|
| 用户账单宽表 | `fuid` | `ont.entity.user` | `user_id` | identity | 用户外键 |
| 用户账单宽表 | `forder_id` | `ont.entity.order` | `core.order_id` | identity | 订单外键 |
| 用户账单宽表 | `f_p_date` | `ont.state.order_repayment_snapshot` | `identity.snapshot_date` | identity | 快照日期 |
| 用户账单宽表 | `fdate` | `ont.state.order_repayment_snapshot` | `identity.business_date` | identity | 时间 |
| 用户账单宽表 | `fcapital` | `ont.state.order_repayment_snapshot` | `loan_amount.bill_capital_amount` | loan_amount | 账单贷款金额 |
| 用户账单宽表 | `forder_capital` | `ont.state.order_repayment_snapshot` | `loan_amount.order_capital_amount` | loan_amount | 订单贷款金额 |
| 用户账单宽表 | `frepay_create_time` | `ont.state.order_repayment_snapshot` | `repayment_creation.created_at` | repayment_creation | 账单生成日期 |
| 用户账单宽表 | `fis_create_repay` | `ont.state.order_repayment_snapshot` | `repayment_creation.is_create_and_repay_same_month` | repayment_creation | 生成当月是否还款 |
| 用户账单宽表 | `fcurrent_month_repay` | `ont.state.order_repayment_snapshot` | `repayment_progress.current_month_repay_amount` | repayment_progress | 当月还款 |
| 用户账单宽表 | `fcurrent_month_repay_total` | `ont.state.order_repayment_snapshot` | `repayment_progress.current_month_repay_total_amount` | repayment_progress | 当月还款金额 |
| 用户账单宽表 | `fday_payed_capital` | `ont.state.order_repayment_snapshot` | `repayment_progress.day_paid_capital_amount` | repayment_progress | 当日还款本金 |
| 用户账单宽表 | `fday_payed_total` | `ont.state.order_repayment_snapshot` | `repayment_progress.day_paid_total_amount` | repayment_progress | 当日还款金额 |
| 用户账单宽表 | `fcurrent_overdue_day` | `ont.state.order_repayment_snapshot` | `overdue_status.current_overdue_days` | overdue_status | 当前逾期天数 |
| 用户账单宽表 | `fcurrent_first_overdue_day` | `ont.state.order_repayment_snapshot` | `overdue_status.current_first_overdue_days` | overdue_status | 当前首个账单逾期天数 |
| 用户账单宽表 | `fcurrent_repay_overdue_day` | `ont.state.order_repayment_snapshot` | `overdue_status.current_repay_overdue_days` | overdue_status | 当前账单最大逾期天数 |
| 用户账单宽表 | `fcurrent_overdue_index` | `ont.state.order_repayment_snapshot` | `overdue_status.current_overdue_index` | overdue_status | 当前逾期账期 |
| 用户账单宽表 | `fcurrent_overdue_captial` | `ont.state.order_repayment_snapshot` | `overdue_status.current_overdue_capital_amount` | overdue_status | 当前逾期本金 |
| 用户账单宽表 | `fhistory_overdue_index` | `ont.state.order_repayment_snapshot` | `history_overdue.max_overdue_index` | history_overdue | 历史最大逾期账期 |
| 用户账单宽表 | `fcurrent_left_fcapital` | `ont.state.order_repayment_snapshot` | `remaining_balance.remaining_principal_amount` | remaining_balance | 当前剩余本金 |
| 用户账单宽表 | `fcurrent_left_handle_fee` | `ont.state.order_repayment_snapshot` | `remaining_balance.remaining_handle_fee` | remaining_balance | 当前待还手续费 |
| 用户账单宽表 | `fcurrent_left_fee` | `ont.state.order_repayment_snapshot` | `remaining_balance.remaining_service_fee` | remaining_balance | 当前待还服务费 |
| 用户账单宽表 | `fcurrent_left_manage_fee` | `ont.state.order_repayment_snapshot` | `remaining_balance.remaining_manage_fee` | remaining_balance | 当前待还管理费 |
| 用户账单宽表 | `fcurrent_left_penalty` | `ont.state.order_repayment_snapshot` | `remaining_balance.remaining_penalty_amount` | remaining_balance | 当前剩余罚息 |
| 用户账单宽表 | `fpayed_index` | `ont.state.order_repayment_snapshot` | `installment_progress.paid_installment_index` | installment_progress | 已还账期 |
| 用户账单宽表 | `fcurrent_left_index` | `ont.state.order_repayment_snapshot` | `installment_progress.remaining_installment_index` | installment_progress | 剩余未还账期 |
| 用户账单宽表 | `fmax_repay_date` | `ont.state.order_repayment_snapshot` | `due_schedule.max_repay_date` | due_schedule | 最大应还款日期 |
| 用户账单宽表 | `ffirst_repay_date` | `ont.state.order_repayment_snapshot` | `due_schedule.first_repay_date` | due_schedule | 第一期应还款日期 |
| 用户账单宽表 | `ftwo_repay_date` | `ont.state.order_repayment_snapshot` | `due_schedule.second_repay_date` | due_schedule | 第二期应还款日期 |
| 用户账单宽表 | `fclear_date` | `ont.state.order_repayment_snapshot` | `clearance_status.cleared_at` | clearance_status | 结清日期 |
| 用户账单宽表 | `fbefore_clear_flag` | `ont.state.order_repayment_snapshot` | `clearance_status.is_early_cleared` | clearance_status | 是否提前结清 |
| 用户账单宽表 | `fannual_rate` | `ont.state.order_repayment_snapshot` | `pricing.annual_rate` | pricing | 优惠后年化利率 |
| 用户账单宽表 | `fetl_time` | `ont.state.order_repayment_snapshot` | `technical_metadata.etl_time` | technical_metadata | ETL 时间 |


## 3. 风控账单宽表 / RepaymentBill

| 表 | 字段 | Ontology 节点 | 属性路径 | 语义切面 | 字段角色 |
|---|---|---|---|---|---|
| 风控账单宽表 | `frepay_id` | `ont.entity.repayment_bill` | `identity.bill_id` | identity | 账单号/主键 |
| 风控账单宽表 | `forder_id` | `ont.entity.order` | `core.order_id` | identity | 订单外键 |
| 风控账单宽表 | `fuid` | `ont.entity.user` | `user_id` | identity | 用户外键 |
| 风控账单宽表 | `frelation_order_id` | `ont.entity.order` | `core.related_order_id` | identity | 关联订单 |
| 风控账单宽表 | `frepay_index` | `ont.entity.repayment_bill` | `classification.installment_index` | classification | 账单序号 |
| 风控账单宽表 | `frepay_type` | `ont.entity.repayment_bill` | `classification.repay_type` | classification | 还款类型 |
| 风控账单宽表 | `frepay_state` | `ont.state.repayment_bill_state` | `repayment_status.repay_state` | repayment_status | 还款状态 |
| 风控账单宽表 | `fsub_repay_state` | `ont.state.repayment_bill_state` | `repayment_status.sub_repay_state` | repayment_status | 还款衍生状态 |
| 风控账单宽表 | `fbill_date` | `ont.entity.repayment_bill` | `due_schedule.bill_date` | due_schedule | 出账日期 |
| 风控账单宽表 | `frepay_date` | `ont.entity.repayment_bill` | `due_schedule.due_date` | due_schedule | 约定还款日 |
| 风控账单宽表 | `faccount_date` | `ont.state.repayment_bill_state` | `repayment_status.actual_repay_date` | repayment_status | 实际还款日 |
| 风控账单宽表 | `fcapital` | `ont.entity.repayment_bill` | `payable_amount.capital` | payable_amount | 应还本金，单位分 |
| 风控账单宽表 | `fmon_fee` | `ont.entity.repayment_bill` | `payable_amount.service_fee` | payable_amount | 应还服务费，单位分 |
| 风控账单宽表 | `fhandle_fee` | `ont.entity.repayment_bill` | `payable_amount.handle_fee` | payable_amount | 应还手续费，单位分 |
| 风控账单宽表 | `fmanage_fee` | `ont.entity.repayment_bill` | `payable_amount.manage_fee` | payable_amount | 应还管理费，单位分 |
| 风控账单宽表 | `fpenalty` | `ont.entity.repayment_bill` | `payable_amount.penalty` | payable_amount | 应还罚息 |
| 风控账单宽表 | `fpayed_capital` | `ont.entity.repayment_bill` | `paid_amount.capital` | paid_amount | 已还本金，单位分 |
| 风控账单宽表 | `factual_payed_capital` | `ont.entity.repayment_bill` | `actual_cash_paid.capital` | actual_cash_paid | 用户实还本金 |
| 风控账单宽表 | `frepay_capital` | `ont.state.repayment_bill_state` | `remaining_balance.capital` | remaining_balance | 待还本金 |
| 风控账单宽表 | `frepay_fee` | `ont.state.repayment_bill_state` | `remaining_balance.service_fee` | remaining_balance | 待还服务费 |
| 风控账单宽表 | `frepay_penalty` | `ont.state.repayment_bill_state` | `remaining_balance.penalty` | remaining_balance | 待还罚息 |
| 风控账单宽表 | `frepay_overdue` | `ont.state.repayment_bill_state` | `overdue_status.current_overdue_days` | overdue_status | 当前逾期天数 |
| 风控账单宽表 | `fdelay_mon` | `ont.state.repayment_bill_state` | `delay_status.delay_months` | delay_status | 延期月数 |
| 风控账单宽表 | `freduced_amount` | `ont.entity.repayment_bill` | `reduction.total_amount` | reduction | 减免 |
| 风控账单宽表 | `ffinance_type` | `ont.entity.repayment_bill` | `finance_flow.finance_type` | finance_flow | 还款资金流类型 |
| 风控账单宽表 | `fpartition_account_date` | `ont.entity.repayment_bill` | `technical_metadata.partition_account_date` | technical_metadata | 分区字段 |
## 4. 其他现有表兼容映射

| 表 | 字段 | Ontology 节点 | 属性路径 | 语义切面 | 字段角色 |
|---|---|---|---|---|---|
| 用户基础信息标签宽表 | `fage` | `ont.state.user_profile_snapshot` | `profile.age` | profile | 年龄 |
| 用户基础信息标签宽表 | `fsex` | `ont.state.user_profile_snapshot` | `profile.sex` | profile | 性别 |
| 用户基础信息标签宽表 | `fdomicile_provice` | `ont.state.user_profile_snapshot` | `profile.native_province` | profile | 户籍省份 |
| 用户基础信息标签宽表 | `fcredit_limit` | `ont.state.user_profile_snapshot` | `credit.credit_limit` | credit | 总授信额度 |
| 用户基础信息标签宽表 | `fusable_credit` | `ont.state.user_profile_snapshot` | `credit.usable_credit` | credit | 可用额度 |
| 用户风险分层表 | `cust_prime_level` | `ont.state.risk_level` | `risk_level` | risk | 风险等级 |
| 用户风险分层表 | `fuser_business_type` | `ont.state.risk_level` | `business_type` | business | 用户业务分类 |
| 会员VIP订单明细表 | `fstatus` | `ont.state.membership` | `membership_status` | membership | 会员状态 |
| 会员VIP订单明细表 | `fis_vip_user_valid_flag` | `ont.state.membership` | `membership_status.is_valid` | membership | 当前会员是否生效中 |
| 会员VIP订单明细表 | `fvalid_start_time` | `ont.state.membership` | `valid_start_at` | membership | 有效期开始 |
| 会员VIP订单明细表 | `fvalid_end_time` | `ont.state.membership` | `valid_end_at` | membership | 有效期结束 |
| 会员VIP订单明细表 | `fis_chose_auto_flag` | `ont.state.membership` | `renewal.is_auto_renewal_chosen` | membership | 是否选择自动续费 |
| 会员VIP订单明细表 | `frenewal_time` | `ont.state.membership` | `renewal.renewed_at` | membership | 续费时间 |
| 会员VIP订单明细表 | `frefund_flag` | `ont.state.membership` | `refund.is_refunded` | membership | 是否退费 |
| 会员VIP订单明细表 | `frefund_state` | `ont.state.membership` | `refund.state` | membership | 退款状态 |
| 会员VIP订单明细表 | `frefund_time` | `ont.state.membership` | `refund.refunded_at` | membership | 退款时间 |
| 会员VIP订单明细表 | `frefund_amount` | `ont.state.membership` | `refund.amount` | membership | 退款金额 |
| 会员VIP订单明细表 | `frefund_to_user_amount` | `ont.state.membership` | `refund.to_user_amount` | membership | 退还用户金额 |
| 会员VIP订单明细表 | `frefund_Type` | `ont.state.membership` | `refund.close_type` | membership | 会员关单类型 |
| 会员VIP订单明细表 | `frefund_type_detail_close_flag` | `ont.state.membership` | `refund.close_flag` | membership | 退款类型描述-是否关单 |
| 会员VIP订单明细表 | `frefund_type_detail_refund_flag` | `ont.state.membership` | `refund.refund_flag` | membership | 退款类型描述-是否退费 |
| 外部投诉工单表 | `fticket_id` | `ont.case.complaint.external` | `case_id` | identity | 工单 ID |
| 外部投诉工单表 | `fticket_status` | `ont.case.complaint.external` | `case_status` | state | 工单状态 |
| 催收通话记录表 | `fcall_id` | `ont.event.collection_call` | `call_id` | identity | 通话 ID |
| 催收通话记录表 | `fcall_time` | `ont.event.collection_call` | `called_at` | lifecycle | 通话时间 |
