# 推荐生成原子表清单

> 日期: 2026-06-24
> 来源: `data/designs/atomic-layer/atomic-layer-table-review-20260624.md`
> 状态: draft_for_review_v2_order_core_plus_attr
> 说明: 本文件是目标原子层/派生层表设计草案。虚拟表名用于讨论和后续落表设计，不代表现有物理表已存在。

## 1. 命名约定

- `atomic_core_*`: 核心业务事实表，优先进入运行时主入口。
- `atomic_snapshot_*`: 状态/快照表，必须带观察日期、分区日期或有效期窗口。
- `atomic_event_*`: 事件表，一行是一件发生过的行为。
- `atomic_order_*_attr`: 订单可选切面表，一行仍围绕 `forder_id` 或订单类 ID，不污染订单核心表。
- `atomic_case_*`: 案件/工单表，一行是一个有生命周期的 case。
- `atomic_observation_*`: 识别、转写、模型观测结果表。
- `logical_dim_*`: 候选逻辑维度登记，不默认物理生成；只有存在权威主数据/业务字典表时，才升级为物理维表。
- 字段类型先沿用来源表类型；若来源表为 `string` 但语义是日期/金额，先保留来源类型并在备注中标记待确认。

## 1.1 建模约束

- 原子语义层治理不等于默认物理拆表。若来源是一张稳定、粒度清楚、主键明确的表，优先保留物理来源，通过 table-card、字段映射、规则和 runtime scope 维护语义，不为了模型整齐强行拆成多张物理表。
- 新推荐表字段名优先沿用数仓现有风格：用户 ID 用 `fuid`，订单 ID 用 `forder_id`，账单 ID 用 `frepay_id`，状态和时间字段尽量保留源字段名；统一语义放到 `semantic_property` / mapping 中表达。
- 只有当业务需要独立生命周期、独立时间轴、独立主键或高频复用时，才从单表切面升级为独立 `atomic_event_*` / `atomic_snapshot_*` / derived view。
- `dp_fk_mart.fkfx_order_detail` 中 `forder_type = 100` 是授信单；在后续单独授信表整理进来前，可作为授信通过事件的兼容来源。

## 2. 推荐表总览

| 推荐表名 | 中文名 | 表类型 | 推荐粒度/主键 | 来源表 | 处理建议 |
|---|---|---|---|---|---|
| `atomic_core_order_fact` | 订单核心事实表 | core fact | `forder_id` / `order_id` | `dp_fk_mart.fkfx_order_detail` | 直接保留物理来源并治理字段切面，不默认拆物理表 |
| `atomic_core_repayment_bill_fact` | 账单核心事实表 | core fact | `frepay_id` | `dp_fk_mart.fkfx_repay_detail` | 直接保留 |
| `atomic_snapshot_order_repayment_day` | 订单还款状态日快照 | snapshot | `fuid + forder_id + f_p_date` | `dp_fk_mart.fkfx_order_backtrack_day` | 直接保留，JOIN 必须限制观察日期 |
| `atomic_snapshot_user_profile_day` | 用户画像日快照 | snapshot | `fuid + f_p_date` | `lx_dwd.dwd_usr_all_user_flag_df` | 保留但补 table-card；该表字段为 `fuid` |
| `atomic_snapshot_user_risk_level_day` | 用户风险分层日快照 | snapshot | `fuid + f_p_date` | `dp_fk_mart.all_user_risk_level_df` | 保留但补 table-card |
| `atomic_snapshot_user_credit_limit_day` | 用户授信额度日快照 | snapshot | `fuid + f_p_date` | `lx_dim.dim_usr_all_user_credit_limit_df` | 新增候选；需确认分区/刷新与额度单位 |
| `atomic_snapshot_user_credit_account_day` | 用户信贷账户日快照 | snapshot | `fuid + f_p_date` | `lx_dim.dim_usr_all_user_credit_df` | 新增候选；聚焦账单日、预授信、乐花卡状态 |
| `atomic_snapshot_user_eco_behavior_label_day` | 用户电商行为标签日快照 | snapshot / derived feature | `fuid + f_p_date` | `lx_dws.dws_usr_eco_user_label_df` | 新增候选；更偏派生特征快照 |
| `atomic_event_collection_call` | 催收通话事件表 | event | `fcall_id` 或 `fcall_record_seq` | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | 保留但确认主键优先级 |
| `atomic_event_credit_authorization` | 授信/提额事件表 | event | `fuid + f_p_date + forder_id` 或事件序列 | `lx_dws.dws_ac_all_credit_order_detail_rt` / 兼容 `fkfx_order_detail where forder_type=100` | 新增候选；按申请/成功事件建模，未来由单独授信表承接 |
| `atomic_event_app_page_visit` | App 页面访问事件表 | event | `fuid + visit_time + page` | `lx_dws.dws_clk_fql_user_behavior_page_path_business_di` | 新增候选；路径汇总放分析层 |
| `atomic_case_complaint` | 投诉工单统一事实表 | case fact | `source_system + fticket_id` | 内部/外部投诉工单表 | 合并内外部模型 |
| `atomic_event_giftcard_spend` | 超市卡核销消费事件表 | event | `fuid + fcreate_time + fproduct_name` | `lx_dws.dws_mk_eco_use_giftcard_detail_df` | 新增候选；与购买表分离 |
| `atomic_observation_call_transcript_utterance` | 通话转写片段表 | observation | `ftask_id + findex` 或 `fid` | `lx_dwd.dwd_col_all_collector_trans_result_df` | 从“通话级 insight”拆为片段级 |
| `atomic_observation_call_insight_summary` | 通话识别汇总表 | derived observation | `call_join_key` | 转写片段表派生 | 后续由规则/模型聚合生成 |
| `atomic_order_membership_attr` | 订单会员切面表 | order attr | `forder_id` | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | 会员是订单上下文标签，默认不单独拆会员订单/会员状态 |
| `atomic_order_giftcard_attr` | 订单超市卡切面表 | order attr | `fgift_order_id` / `forder_id` | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | 超市卡购买先作为订单垂直切面，不污染通用订单核心表 |
| `atomic_order_refund_attr` | 订单退款/退费切面表 | order attr | `forder_id + frefund_type` | 会员表、超市卡表 | 统一订单类退款切面；多次退款或独立流水确认后再升级 event |
| `atomic_snapshot_membership_state` | 会员状态快照表 | optional snapshot | `fuid + fdate` 或 `fuid + valid window` | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | 暂不默认生成；仅当需要用户会员状态时间轴时升级 |
| `atomic_snapshot_giftcard_state` | 超市卡状态快照表 | optional snapshot | `fgift_rule_id` 或 `fgift_cdkey_id` + observation date | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | 暂不默认生成；仅当卡余额/有效期需独立追踪时升级 |

## 3. 表结构草案

### 3.1 `atomic_core_order_fact` 订单核心事实表

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `forder_id` / `order_id` | 待确认 | PK | 订单 ID | `dp_fk_mart.fkfx_order_detail` | `order_id` | 核心主键；落表时优先沿用物理源字段，若源表确为 `order_id` 则保留 |
| `parent_order_id` | 待确认 | FK | 父订单 ID | `dp_fk_mart.fkfx_order_detail` | `fp_order_id` | 可为空 |
| `fuid` | 待确认 | FK | 用户 ID | `dp_fk_mart.fkfx_order_detail` | `fuid` | 用户统一标识，推荐原子表沿用 `fuid` |
| `order_type` | 待确认 | dimension key | 订单类型 | `dp_fk_mart.fkfx_order_detail` | `forder_type` | 产品分类依赖字段 |
| `sale_type` | 待确认 | dimension key | 交易类型 | `dp_fk_mart.fkfx_order_detail` | `fsale_type` | 产品分类依赖字段 |
| `sub_order_type` | 待确认 | dimension key | 子订单类型 | `dp_fk_mart.fkfx_order_detail` | `fsub_order_type` | 业务子分类 |
| `order_state` | 待确认 | state | 订单状态码 | `dp_fk_mart.fkfx_order_detail` | `forder_state` | 见 `decision.order.success_state` |
| `pay_state` | 待确认 | state | 支付状态 | `dp_fk_mart.fkfx_order_detail` | `fpay_state` | 订单状态切面 |
| `accept_state` | 待确认 | state | 接单状态 | `dp_fk_mart.fkfx_order_detail` | `faccept_state` | 订单状态切面 |
| `created_at` | 待确认 | time | 下单时间 | `dp_fk_mart.fkfx_order_detail` | `fcreate_time` | 生命周期 |
| `first_approved_at` | 待确认 | time | 一审通过时间 | `dp_fk_mart.fkfx_order_detail` | `f1st_approve_time` | 生命周期 |
| `second_approved_at` | 待确认 | time | 二审通过时间 | `dp_fk_mart.fkfx_order_detail` | `f2nd_approve_time` | 生命周期 |
| `accounted_date` | 待确认 | time | 成交/入账日期 | `dp_fk_mart.fkfx_order_detail` | `faccount_date` | 成功口径候选 |
| `closed_at` | 待确认 | time | 关单时间 | `dp_fk_mart.fkfx_order_detail` | `fclose_time` | 生命周期 |
| `state_360_at` | 待确认 | time | 360 状态时间 | `dp_fk_mart.fkfx_order_detail` | `forder_360_time` | 成功口径候选 |
| `total_amount` | 待确认 | amount | 订单金额 | `dp_fk_mart.fkfx_order_detail` | `ftotal_amount` | 单位见 `金额单位待有 SQL 注释或字段字典时再确认` |
| `merchant_order_amount` | 待确认 | amount | 商户订单金额 | `dp_fk_mart.fkfx_order_detail` | `fmerch_amount` | 单位待确认 |
| `discount_amount` | 待确认 | amount | 优惠金额 | `dp_fk_mart.fkfx_order_detail` | `fdiscount_amount` | 单位待确认 |
| `firstpay_amount` | 待确认 | amount | 首付金额 | `dp_fk_mart.fkfx_order_detail` | `ftotal_firstpay` | 单位待确认 |
| `sku_id` | 待确认 | FK/logic dimension key | 商品 SKU | `dp_fk_mart.fkfx_order_detail` | `fsku_id` | 先保留来源字段；登记为 `logical_dim_product_offering` 候选 |
| `product_id` | 待确认 | FK/logic dimension key | 产品 ID | `dp_fk_mart.fkfx_order_detail` | `fproduct_id` | 先保留来源字段；登记为 `logical_dim_product_offering` 候选 |
| `merchant_id` | 待确认 | FK/logic dimension key | 商户 ID | `dp_fk_mart.fkfx_order_detail` | `fmerch_id` | 先保留来源字段；登记为 `logical_dim_merchant_supplier` 候选 |
| `parent_merchant_id` | 待确认 | FK | 父商户 ID | `dp_fk_mart.fkfx_order_detail` | `fp_merch_id` | 商户层级 |
| `risk_product_code` | 待确认 | dimension key | 风控产品编码 | `dp_fk_mart.fkfx_order_detail` | `frisk_product_code` | 产品/风控分类 |
| `business_level1_name` | 待确认 | dimension | 一级业务线 | `dp_fk_mart.fkfx_order_detail` | `fbusiness_one_level_name` | 见 `后续有 SQL 或字段字典时再补业务线/业务场景口径` |
| `business_level2_name` | 待确认 | dimension | 二级业务线 | `dp_fk_mart.fkfx_order_detail` | `fbusiness_two_level_name` | 见 `后续有 SQL 或字段字典时再补业务线/业务场景口径` |
| `company_id` | 待确认 | dimension key | 公司 ID | `dp_fk_mart.fkfx_order_detail` | `fcompany_id` | 业务归属 |
| `etl_time` | 待确认 | technical | ETL 时间 | `dp_fk_mart.fkfx_order_detail` | `fetl_time` | 技术字段 |

### 3.2 `atomic_core_repayment_bill_fact` 账单核心事实表

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `repay_id` | string | PK | 账单号 | `dp_fk_mart.fkfx_repay_detail` | `frepay_id` | 已确认账单稳定 ID |
| `forder_id` | string | FK | 订单号 | `dp_fk_mart.fkfx_repay_detail` | `forder_id` | 关联订单 |
| `fuid` | bigint | FK | 用户 ID | `dp_fk_mart.fkfx_repay_detail` | `fuid` | 关联用户 |
| `frelation_order_id` | string | FK | 关联订单号 | `dp_fk_mart.fkfx_repay_detail` | `frelation_order_id` | 可为空 |
| `repay_index` | 待确认 | dimension | 账单期数/序号 | `dp_fk_mart.fkfx_repay_detail` | `frepay_index` | 分期序号 |
| `repay_type` | 待确认 | dimension | 还款类型 | `dp_fk_mart.fkfx_repay_detail` | `frepay_type` | 枚举待补 |
| `repay_state` | 待确认 | state | 还款状态 | `dp_fk_mart.fkfx_repay_detail` | `frepay_state` | 账单状态 |
| `sub_repay_state` | 待确认 | state | 还款衍生状态 | `dp_fk_mart.fkfx_repay_detail` | `fsub_repay_state` | 账单状态 |
| `bill_date` | 待确认 | time | 出账日期 | `dp_fk_mart.fkfx_repay_detail` | `fbill_date` | 应还计划 |
| `due_date` | 待确认 | time | 约定还款日 | `dp_fk_mart.fkfx_repay_detail` | `frepay_date` | 应还计划 |
| `actual_repay_date` | 待确认 | time | 实际还款日 | `dp_fk_mart.fkfx_repay_detail` | `faccount_date` | 实还状态 |
| `payable_capital` | 待确认 | amount | 应还本金 | `dp_fk_mart.fkfx_repay_detail` | `fcapital` | 单位分 |
| `payable_service_fee` | 待确认 | amount | 应还服务费 | `dp_fk_mart.fkfx_repay_detail` | `fmon_fee` | 单位分 |
| `payable_handle_fee` | 待确认 | amount | 应还手续费 | `dp_fk_mart.fkfx_repay_detail` | `fhandle_fee` | 单位分 |
| `paid_capital` | 待确认 | amount | 已还本金 | `dp_fk_mart.fkfx_repay_detail` | `fpayed_capital` | 单位分 |
| `actual_paid_capital` | 待确认 | amount | 真金白银实还本金 | `dp_fk_mart.fkfx_repay_detail` | `factual_payed_capital` | 现金流口径 |
| `remaining_capital` | 待确认 | amount | 待还本金 | `dp_fk_mart.fkfx_repay_detail` | `frepay_capital` | 单位分 |
| `current_overdue_days` | 待确认 | measure | 当前逾期天数 | `dp_fk_mart.fkfx_repay_detail` | `frepay_overdue` | 账单级逾期 |
| `delay_months` | 待确认 | measure | 延期月数 | `dp_fk_mart.fkfx_repay_detail` | `fdelay_mon` | 延期切面 |
| `reduced_amount` | 待确认 | amount | 减免金额 | `dp_fk_mart.fkfx_repay_detail` | `freduced_amount` | 减免切面 |
| `finance_type` | 待确认 | dimension | 资金流类型 | `dp_fk_mart.fkfx_repay_detail` | `ffinance_type` | 资金流 |
| `partition_account_date` | string | partition | 分区字段 | `dp_fk_mart.fkfx_repay_detail` | `fpartition_account_date` | 特殊 `2999-12-31` 语义需说明 |

### 3.3 `atomic_snapshot_order_repayment_day` 订单还款状态日快照

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `fuid` | int | PK part/FK | 用户 ID | `dp_fk_mart.fkfx_order_backtrack_day` | `fuid` | 准主键组成 |
| `forder_id` | string | PK part/FK | 订单 ID | `dp_fk_mart.fkfx_order_backtrack_day` | `forder_id` | 准主键组成 |
| `snapshot_date` | date | PK part/partition | 快照日期 | `dp_fk_mart.fkfx_order_backtrack_day` | `f_p_date` | 必须限制 |
| `business_date` | date | time | 业务日期 | `dp_fk_mart.fkfx_order_backtrack_day` | `fdate` | 与分区日期关系待确认 |
| `bill_capital_amount` | bigint | amount | 账单贷款金额 | `dp_fk_mart.fkfx_order_backtrack_day` | `fcapital` | 单位待确认 |
| `order_capital_amount` | bigint | amount | 订单贷款金额 | `dp_fk_mart.fkfx_order_backtrack_day` | `forder_capital` | 单位待确认 |
| `repay_created_at` | 待确认 | time | 账单生成日期 | `dp_fk_mart.fkfx_order_backtrack_day` | `frepay_create_time` | 还款生成 |
| `current_month_repay_amount` | 待确认 | amount | 当月还款金额 | `dp_fk_mart.fkfx_order_backtrack_day` | `fcurrent_month_repay_total` | 还款进度 |
| `day_paid_capital_amount` | 待确认 | amount | 当日还款本金 | `dp_fk_mart.fkfx_order_backtrack_day` | `fday_payed_capital` | 还款进度 |
| `current_overdue_days` | 待确认 | measure | 当前逾期天数 | `dp_fk_mart.fkfx_order_backtrack_day` | `fcurrent_overdue_day` | 见 `decision.repayment.current_overdue_rule` |
| `current_overdue_index` | 待确认 | dimension | 当前逾期账期 | `dp_fk_mart.fkfx_order_backtrack_day` | `fcurrent_overdue_index` | 逾期账期 |
| `current_overdue_capital` | 待确认 | amount | 当前逾期本金 | `dp_fk_mart.fkfx_order_backtrack_day` | `fcurrent_overdue_captial` | 原字段拼写保留来源 |
| `remaining_principal` | 待确认 | amount | 当前剩余本金 | `dp_fk_mart.fkfx_order_backtrack_day` | `fcurrent_left_fcapital` | 单位分 |
| `remaining_handle_fee` | 待确认 | amount | 当前待还手续费 | `dp_fk_mart.fkfx_order_backtrack_day` | `fcurrent_left_handle_fee` | 单位分 |
| `remaining_service_fee` | 待确认 | amount | 当前待还服务费 | `dp_fk_mart.fkfx_order_backtrack_day` | `fcurrent_left_fee` | 单位分 |
| `remaining_manage_fee` | 待确认 | amount | 当前待还管理费 | `dp_fk_mart.fkfx_order_backtrack_day` | `fcurrent_left_manage_fee` | 单位分 |
| `remaining_penalty` | 待确认 | amount | 当前剩余罚息 | `dp_fk_mart.fkfx_order_backtrack_day` | `fcurrent_left_penalty` | 单位分 |
| `paid_installment_index` | 待确认 | measure | 已还账期 | `dp_fk_mart.fkfx_order_backtrack_day` | `fpayed_index` | 分期进度 |
| `remaining_installment_index` | 待确认 | measure | 剩余未还账期 | `dp_fk_mart.fkfx_order_backtrack_day` | `fcurrent_left_index` | 分期进度 |
| `max_repay_date` | date | time | 最大应还款日期 | `dp_fk_mart.fkfx_order_backtrack_day` | `fmax_repay_date` | 还款计划 |
| `first_repay_date` | date | time | 第一期应还款日期 | `dp_fk_mart.fkfx_order_backtrack_day` | `ffirst_repay_date` | 还款计划 |
| `clear_date` | date | time/state | 结清日期 | `dp_fk_mart.fkfx_order_backtrack_day` | `fclear_date` | 见 `结清口径待有 SQL 使用证据时再补` |
| `is_early_cleared` | 待确认 | flag | 是否提前结清 | `dp_fk_mart.fkfx_order_backtrack_day` | `fbefore_clear_flag` | 结清切面 |
| `annual_rate` | 待确认 | rate | 优惠后年化利率 | `dp_fk_mart.fkfx_order_backtrack_day` | `fannual_rate` | 定价 |

### 3.4 `atomic_snapshot_user_profile_day` 用户画像日快照

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `fuid` | int | PK part/FK | 用户 ID | `lx_dwd.dwd_usr_all_user_flag_df` | `fuid` | 业务已确认该表字段为 `fuid` |
| `snapshot_date` | date | PK part/partition | 快照日期 | `lx_dwd.dwd_usr_all_user_flag_df` | `f_p_date` | T+1 |
| `age` | 待确认 | profile | 年龄 | `lx_dwd.dwd_usr_all_user_flag_df` | `fage` | 来源于现有 mapping |
| `sex` | 待确认 | profile | 性别 | `lx_dwd.dwd_usr_all_user_flag_df` | `fsex` | 来源于现有 mapping |
| `native_province` | 待确认 | profile | 户籍省份 | `lx_dwd.dwd_usr_all_user_flag_df` | `fdomicile_provice` | 原字段拼写保留来源 |
| `credit_id` | string | weak pii/key | 身份证 ID | `lx_dwd.dwd_usr_all_user_flag_df` | `fcredit_id` | 敏感字段，是否进原子表需复核 |
| `mobile_valid_flag` | string | flag | 手机是否验证 | `lx_dwd.dwd_usr_all_user_flag_df` | `fmoblie_valid` | 原字段拼写保留来源 |
| `credit_limit` | 待确认 | amount | 总授信额度 | `lx_dwd.dwd_usr_all_user_flag_df` | `fcredit_limit` | 来源于现有 mapping |
| `usable_credit` | 待确认 | amount | 可用额度 | `lx_dwd.dwd_usr_all_user_flag_df` | `fusable_credit` | 来源于现有 mapping |

### 3.5 `atomic_snapshot_user_risk_level_day` 用户风险分层日快照

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `fuid` | int | PK part/FK | 用户 ID | `dp_fk_mart.all_user_risk_level_df` | `fuid` | 准主键组成 |
| `snapshot_date` | date | PK part/partition | 分区日期 | `dp_fk_mart.all_user_risk_level_df` | `f_p_date` | 需补刷新周期 |
| `risk_level` | string | state/dimension | 用户风险分层 | `dp_fk_mart.all_user_risk_level_df` | `cust_prime_level` | 枚举待补 |
| `user_business_type` | string | dimension | 用户业务分类 | `dp_fk_mart.all_user_risk_level_df` | `fuser_business_type` | 枚举待补 |
| `etl_time` | timestamp | technical | 更新时间 | `dp_fk_mart.all_user_risk_level_df` | `fetl_time` | 技术字段 |

### 3.6 `atomic_event_collection_call` 催收通话事件表

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `call_id` | string | PK candidate | 通话 ID | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fcall_id` | 主键优先级待确认 |
| `call_record_seq` | string | PK candidate | 通话记录序号 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fcall_record_seq` | 全局唯一候选 |
| `source_id` | string | FK | 来源 ID | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fsource_id` | 来源系统 |
| `asset_id` | string | FK | 资产号 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fasset_id` | 资产切面 |
| `fuid` | bigint | FK | 用户 ID | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fuid` | 用户关联 |
| `worker_id` | bigint | FK | 催员 ID | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fworker_id` | 坐席/催员 |
| `answer_status` | string | state | 接听状态 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fanswer_status` | 接通率规则来源 |
| `call_time` | timestamp | time | 拨打时间 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fcall_time` | 生命周期 |
| `hangup_time` | timestamp | time | 挂断时间 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fcall_hangup_time` | 生命周期 |
| `duration_seconds` | bigint | measure | 通话时长 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fduration` | 有效通话规则候选 |
| `ring_seconds` | bigint | measure | 振铃时长 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fring_time` | 呼叫过程 |
| `call_type` | string | dimension | 名单/呼叫类型 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fcall_type` | 业务分类 |
| `call_strategy` | string | dimension | 呼叫策略 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fcall_strategy` | 策略维度 |
| `business_type` | string | dimension | 业务类型 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `fbusiness_type` | 枚举待补 |
| `overdue_days` | bigint | measure | 逾期天数 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `foverdue_day` | 通话时逾期快照 |
| `partition_date` | date | partition | 分区日期 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `f_p_date` | 源表分区 |

### 3.7 `atomic_case_complaint` 投诉工单统一事实表

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `source_system` | string | PK part | 来源系统 | `dp_fk_mart.t_newticket_external_all` / `dp_fk_mart.t_newticket_isr_all` | 常量: `external` / `internal` | 合并后区分来源 |
| `ticket_id` | string | PK part | 工单号 | 内部/外部投诉工单表 | `fticket_id` | 统一主键组成 |
| `fuid` | string | FK | 用户 ID | 内部/外部投诉工单表 | `fuid` | 用户关联 |
| `forder_id` | string | FK | 订单 ID | 内部/外部投诉工单表 | `forder_id` | 可为空 |
| `category_id` | string | FK/dimension | 表象树分类 ID | 内部/外部投诉工单表 | `fcategory_bx_id` | 分类维度 |
| `category_path` | string | dimension | 表象树完整路径 | 内部/外部投诉工单表 | `fcomplete_path` | 分类层级 |
| `category_level_1` | string | dimension | 一级分类 | 内部/外部投诉工单表 | `flevel_1` | 分类层级 |
| `category_level_2` | string | dimension | 二级分类 | 内部/外部投诉工单表 | `flevel_2` | 分类层级 |
| `complaint_channel` | string | dimension | 投诉渠道 | 外部投诉工单表 / 内部投诉工单表 | `ftousu_channel_reb` / `ftousu_channel` | 字段需归一 |
| `case_type` | string | dimension | 案件类型 | 外部投诉工单表 | `fcase_type_reb` | 内部表可用 `fnew_case_type` 补齐 |
| `severity` | string | dimension | 严重程度 | 外部投诉工单表 / 内部投诉工单表 | `fseverity_reb` / `fseverity` | 字段需归一 |
| `created_at` | timestamp | time | 创建时间 | 内部/外部投诉工单表 | `fcreate_time` | 生命周期 |
| `latest_process_at` | timestamp | time | 最新处理时间 | 内部/外部投诉工单表 | `fnew_time` | 生命周期 |
| `ticket_status` | string | state | 工单状态 | 内部/外部投诉工单表 | `fticket_status` | 状态机 |
| `process_result` | string | state/result | 处理结果 | 内部/外部投诉工单表 | `fprocess_result` | 处理结果 |
| `is_settled` | string | flag | 是否和解 | 外部投诉工单表 | `fis_hj` / `fhj_final` | 内部表可用 `fhj_final` |
| `requirement_id` | string | FK | 诉求 ID | 内部投诉工单表 | `frequirement_id` | 外部表若无则为空 |
| `claim_amount` | string | amount | 提出赔偿金额 | 内部投诉工单表 | `fclaim_amount` | 类型需复核 |
| `etl_time` | timestamp | technical | ETL 时间 | 内部/外部投诉工单表 | `fetl_time` | 技术字段 |

### 3.8 `atomic_observation_call_transcript_utterance` 通话转写片段表

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `utterance_id` | string | PK derived | 片段 ID | `lx_dwd.dwd_col_all_collector_trans_result_df` | `concat(ftask_id, '-', findex)` 或 `fid` | 待确认 |
| `task_id` | string | PK part/FK | 捷通转写任务 ID | `lx_dwd.dwd_col_all_collector_trans_result_df` | `ftask_id` | 通话 join 候选 |
| `utterance_index` | int | PK part | 对话序号 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `findex` | 片段顺序 |
| `user_id` | int | FK | 用户 ID | `lx_dwd.dwd_col_all_collector_trans_result_df` | `fuid` | 用户关联 |
| `mobile` | string | PII | 手机号 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `fmobile` | 敏感字段，建议默认不进问数层 |
| `file_name` | string | technical | 文件名称 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `ffile_name` | 转写文件 |
| `role` | string | dimension | 说话角色 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `frole` | 枚举待补 |
| `text` | string | text | 文本内容 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `ftext` | 文本敏感性需评估 |
| `call_time` | timestamp | time | 拨打时间 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `fcall_time` | 与通话事件关联候选 |
| `company_id` | int | dimension key | 公司编号 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `fcompany_id` | 组织维度 |
| `worker_id` | int | FK | 催员编号 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `fworker_id` | 坐席关联 |
| `record_url` | string | technical | 录音地址 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `frecord_url` | 敏感字段，建议脱敏或不暴露 |
| `emotion_score` | double | measure | 情绪分 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `femotion_score` | 观测结果 |
| `emotion` | string | observation | 情绪识别结果 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `femotion` | 观测结果 |
| `span_start` | int | measure | 开始节点 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `fstart` | 文本片段位置 |
| `span_end` | int | measure | 结束节点 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `fend` | 文本片段位置 |
| `partition_date` | date | partition | 分区日期 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `f_p_date` | 分区 |

### 3.9 `atomic_observation_call_insight_summary` 通话识别汇总表

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `call_join_key` | string | PK/FK | 通话关联键 | `atomic_observation_call_transcript_utterance` | `task_id` 或后续确认的 `call_id` | 见 `通话识别关联键待实际使用时再补` |
| `user_id` | int | FK | 用户 ID | `atomic_observation_call_transcript_utterance` | `user_id` | 派生 |
| `call_time` | timestamp | time | 通话时间 | `atomic_observation_call_transcript_utterance` | `call_time` | 派生 |
| `utterance_count` | int | metric | 片段数 | `atomic_observation_call_transcript_utterance` | `count(*)` | 派生 |
| `max_emotion_score` | double | metric | 最大情绪分 | `atomic_observation_call_transcript_utterance` | `max(emotion_score)` | 派生 |
| `dominant_emotion` | string | observation | 主要情绪 | `atomic_observation_call_transcript_utterance` | `femotion` 聚合 | 规则待确认 |
| `has_negative_emotion` | boolean | flag | 是否负向情绪 | `atomic_observation_call_transcript_utterance` | `femotion` / `emotion_score` | 规则待确认 |
| `partition_date` | date | partition | 分区日期 | `atomic_observation_call_transcript_utterance` | `partition_date` | 派生 |

### 3.10 `atomic_order_membership_attr` 订单会员切面表

> 默认生成。会员当前按“订单上下文标签/切面”处理，不默认拆独立会员订单事实表或会员状态快照表。只有当业务需要回答“某用户某天是否会员”或确认稳定会员订阅 ID 时，再升级为 `atomic_snapshot_membership_state`。

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `forder_id` | string | PK/FK | 会员相关订单 ID | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `forder_id` | 订单切面主键 |
| `fuid` | string | FK | 用户 ID | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fuid` | 用户关联 |
| `data_date` | date | partition/snapshot | 数据日期 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fdate` | 若一单多日，需确认去重规则 |
| `is_membership_order` | boolean | flag | 是否会员订单 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fdata_type`, `fproduct_id`, `fsku_id` | 规则见 `decision.membership.fee_scope` |
| `membership_data_type` | string | dimension | 会员数据类型 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fdata_type` | 会员周期内下单/开通超级会员 |
| `membership_order_source` | string | dimension | 会员订单来源 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `forder_source` | 来源枚举 |
| `membership_order_state` | int | state | 会员订单状态 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `forder_state` | 见 `会员订单成功待有 SQL 使用证据时再补` |
| `membership_created_at` | string | time | 会员订单创建时间 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fcreate_time` | 来源为 string |
| `membership_accounted_date` | string | time | 会员订单成交日期 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `faccount_date` | 成功口径候选 |
| `membership_closed_at` | string | time | 会员关单时间 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fvip_order_close_date` | 生命周期 |
| `membership_total_amount` | bigint | amount | 会员订单总金额 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `ftotal_amount` | 单位待确认 |
| `membership_actual_order_amount` | int | amount | 实际成交订单金额 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `factual_order_amount` | 会员费候选 |
| `membership_total_fee` | bigint | amount | 服务费 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `ftotal_fee` | 单位待确认 |
| `membership_sku_id` | string | FK | 会员 SKU | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fsku_id` | 指向产品维表 |
| `membership_sku_name` | string | dimension | 会员类型名称 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fsku_name` | 产品维度 |
| `membership_product_id` | string | FK | 会员产品分类 ID | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fproduct_id` | 1000/2000/5000/7000 待复核 |
| `membership_product_name` | string | dimension | 会员产品名称 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fproduct_name` | 产品维度 |
| `membership_status_at_order` | string | state | 订单记录携带的会员状态 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fstatus` | 作为订单发生时标签 |
| `is_vip_valid_at_order` | int | flag | 订单记录携带的会员是否有效 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fis_vip_user_valid_flag` | 不是独立用户状态权威 |
| `membership_valid_start_time` | string | time | 会员起效时间 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fvalid_start_time` | 有效期标签 |
| `membership_valid_end_time` | string | time | 会员失效时间 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fvalid_end_time` | 有效期标签 |
| `is_auto_renewal_chosen` | int | flag | 是否选择续费 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fis_chose_auto_flag` | 续费标签 |
| `membership_renewed_at` | timestamp | time | 续费时间 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `frenewal_time` | 续费标签 |
| `membership_business_line` | string | dimension | 业务类型 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fvip_order_business_line` | 业务维度 |
| `membership_business_own` | string | dimension | 订单业务归属 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fbusiness_own` | 业务归属 |
| `membership_risk_level_daily` | string | dimension | 下单时日维度 RR | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fcreate_rr_level_dayily` | 订单时点风险标签 |
| `membership_cust_prime_level` | string | dimension | 客户基础分层类别 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fcust_prime_level` | 订单时点用户标签 |

### 3.11 `atomic_order_giftcard_attr` 订单超市卡切面表

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `fgift_order_id` | string | PK | 礼品卡订单 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_order_id` | 订单切面主键 |
| `fparent_order_id` | string | FK | 父订单 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fparent_order_id` | 组合购买 |
| `fmain_order_id` | string | FK | 主商品订单 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fmain_order_id` | 主商品关联 |
| `fsource_order_id` | string | FK | 返卡来源订单 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fsource_order_id` | 返卡场景 |
| `fcredential_id` | string | FK | 消金对应订单 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fcredential_id` | 消金关联 |
| `fuid` | int | FK | 用户 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fuid` | 用户关联 |
| `created_at` | timestamp | time | 创建时间 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fcreate_time` | 事件时间 |
| `gift_order_state` | int | state | 礼品卡订单状态 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_order_state` | 见 `decision.giftcard.success_state` |
| `main_order_state` | int | state | 主商品订单状态 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fmain_order_state` | 主商品状态 |
| `gift_sku_id` | string | FK | 礼品卡 SKU | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_sku_id` | 产品维度 |
| `gift_product_id` | string | FK | 礼品卡 SPU | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_product_id` | 产品维度 |
| `gift_product_name` | string | dimension | 礼品卡 SPU 名称 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_fproduct_name` | 产品维度 |
| `gift_amount` | double | amount | 礼品卡价格 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_amount` | 金额 |
| `gift_total_amount` | double | amount | 礼品卡订单金额 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_total_amount` | 金额 |
| `main_total_amount` | double | amount | 主商品订单金额 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fmain_total_amount` | 金额 |
| `parent_order_type` | string | dimension | 组合/单独购买类型 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fparent_order_type` | 场景 |
| `business_channel_code` | string | dimension | 业务渠道码 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fbusiness_channel_code` | 渠道 |
| `first_business_scene` | string | dimension | 一级场景码 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `ffirst_business_scene` | 场景 |
| `second_business_scene` | string | dimension | 二级场景码 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fsecond_business_scene` | 场景 |
| `is_csj` | int | flag | 是否超市金 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fis_csj_flag` | 超市卡过滤规则 |
| `is_xj_buy` | int | flag | 是否消金/普惠购买 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fxj_is_buy_flag` | 业务场景 |
| `pay_way_desc` | string | dimension | 支付方式描述 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fpay_way_desc` | 支付维度 |

### 3.12 `atomic_order_refund_attr` 订单退款/退费切面表

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `refund_attr_id` | string | PK derived | 退款切面 ID | 会员表、超市卡表 | `concat(source_system, order_id, refund_type)` | 若多次退款需升级 event |
| `source_system` | string | PK part | 来源系统 | 会员表、超市卡表 | 常量: `membership` / `giftcard` | 区分来源 |
| `order_id` | string | FK | 订单 ID | 会员表、超市卡表 | `forder_id` / `fgift_order_id` | 统一订单类 ID |
| `user_id` | string | FK | 用户 ID | 会员表、超市卡表 | `fuid` | 用户关联 |
| `refund_flag` | string | flag | 是否退款/退费 | 会员表、超市卡表 | `frefund_flag` | 会员为 int，超市卡为 string |
| `refund_state` | string | state | 退款状态 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `frefund_state` | 会员来源字段 |
| `refund_type` | string | dimension | 退款/关单类型 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `frefund_Type` | 与 `frefund_type` 大小写待复核 |
| `refund_close_flag` | string | flag | 退款类型是否关单 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `frefund_type_detail_close_flag` | 会员来源字段 |
| `refund_detail_flag` | string | flag | 退款类型是否退费 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `frefund_type_detail_refund_flag` | 会员来源字段 |
| `refund_amount` | double | amount | 退款/退费金额 | 会员表、超市卡表 | `frefund_amount` | 单位待确认 |
| `refund_to_user_amount` | int | amount | 退还用户金额 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `frefund_to_user_amount` | 会员来源字段 |
| `refunded_at` | string | time | 退款/退费时间 | 会员表、超市卡表 | `frefund_time` | 来源为 string |
| `operator_min` | string | dimension | 退费操作人 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `foperate_min` | 会员来源字段 |

### 3.13 `atomic_snapshot_membership_state` 会员状态快照表（可选升级）

> 暂不默认生成。仅当业务需要跨订单查询“用户在某天是否会员”、确认稳定会员订阅 ID，或需要独立维护会员有效期时间轴时，再从 `atomic_order_membership_attr` 升级生成。

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `user_id` | string | PK part/FK | 用户 ID | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fuid` | 准主键组成 |
| `snapshot_date` | date | PK part | 数据日期 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fdate` | 或使用有效期窗口 |
| `source_order_id` | string | FK | 来源会员订单 ID | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `forder_id` | 溯源订单 |
| `membership_status` | string | state | 会员状态 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fstatus` | 见 `会员有效状态待有 SQL 使用证据时再补` |
| `is_valid_member` | int | flag | 当前会员是否生效中 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fis_vip_user_valid_flag` | 见 `会员有效状态待有 SQL 使用证据时再补` |
| `valid_start_at` | string | time | 会员起效时间 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fvalid_start_time` | 有效期窗口 |
| `valid_end_at` | string | time | 会员失效时间 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `fvalid_end_time` | 有效期窗口 |

### 3.14 `atomic_snapshot_giftcard_state` 超市卡状态快照表（可选升级）

> 暂不默认生成。仅当业务需要独立追踪卡余额、冻结/解冻、兑换/过期时间轴时，再从 `atomic_order_giftcard_attr` 升级生成。

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `gift_card_id` | string | PK candidate | 礼品卡卡号 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_rule_id` | 与 `fgift_cdkey_id` 主键关系待确认 |
| `gift_cdkey_id` | string | PK candidate | 礼品卡 cdkey | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_cdkey_id` | 主键候选 |
| `gift_order_id` | string | FK | 礼品卡订单 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_order_id` | 回连购买事件 |
| `user_id` | int | FK | 用户 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fuid` | 用户关联 |
| `giftcard_state` | int | state | 礼品卡状态码 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgiftcard_state` | 状态 |
| `giftcard_state_desc` | string | state desc | 礼品卡状态描述 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgiftcard_state_desc` | 状态描述 |
| `use_begin_time` | timestamp | time | 使用开始时间 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_use_begin_time` | 有效期 |
| `use_end_time` | timestamp | time | 使用结束时间 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_use_end_time` | 有效期 |
| `remain_amount` | double | amount | 剩余金额 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgiftcard_remain_amount` | 卡余额 |
| `exchange_time` | timestamp | time | 兑换时间 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_exchange_time` | 生命周期 |
| `frozen_time` | timestamp | time | 冻结时间 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_frozen_time` | 生命周期 |
| `unfrozen_time` | timestamp | time | 解冻时间 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_unfrozen_time` | 生命周期 |
| `expire_time` | timestamp | time | 过期时间 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_expire_time` | 生命周期 |
| `card_model` | int | dimension | 卡模式类型 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fcard_model` | 1 固定面额 / 2 动态面额 |
| `role_type` | string | dimension | 超市卡类型 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `frole_type` | 普通卡/主卡/副卡 |
| `master_item_id` | string | FK | 主卡 item ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fmaster_item_id` | 主副卡关系 |
| `salve_item_id` | string | FK | 副卡 item ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fsalve_item_id` | 原字段名疑似 slave 拼写 |

## 4. 候选逻辑维度登记

> 当前阶段不默认生成物理维表。以下内容只登记“哪些字段具备维度语义、未来可由权威主数据/业务字典承接”。除非确认存在稳定权威来源表，否则不要从订单/会员/超市卡宽表中 `select distinct` 抽取后再 join 回事实表。

### 4.1 `logical_dim_product_offering` 产品/SKU/权益逻辑维度候选

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `product_key` | string | logical key candidate | 产品统一键 | 多来源 | `product_id/sku_id/risk_product_code` | 仅登记候选；需权威业务字典定版后才物理化 |
| `source_system` | string | context | 来源系统 | 多来源 | 常量 | 区分订单/会员/超市卡 |
| `product_id` | string | natural key | 产品 ID | 订单/会员/超市卡表 | `fproduct_id`, `fgift_product_id`, `fmain_product_id` | 字段归一 |
| `sku_id` | string | natural key | SKU ID | 订单/会员/超市卡表 | `fsku_id`, `fgift_sku_id`, `fmain_fsku_id` | 字段归一 |
| `product_name` | string | dimension | 产品名称 | 会员/超市卡表 | `fproduct_name`, `fgift_fproduct_name`, `fmain_fproduct_name` | 命名归一 |
| `sku_name` | string | dimension | SKU 名称 | 会员表 | `fsku_name` | 会员产品 |
| `risk_product_code` | string | dimension | 风控产品编码 | `dp_fk_mart.fkfx_order_detail` | `frisk_product_code` | 风控产品 |
| `risk_product_name` | string | dimension | 风控产品名称 | `dp_fk_mart.fkfx_order_detail` | `frisk_product_name` | 风控产品 |
| `product_category` | string | derived dimension | 产品分类 | 多来源 | 规则派生 | 见 `后续有 SQL 或字段字典时再补产品分类口径` / `会员产品分类待有 SQL 使用证据时再补` |

### 4.2 `logical_dim_merchant_supplier` 商户/供应商逻辑维度候选

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `merchant_supplier_key` | string | logical key candidate | 商户/供应商统一键 | 订单/超市卡表 | 多字段归一 | 仅登记候选；需权威商户/供应商主数据后才物理化 |
| `source_type` | string | dimension | merchant/supplier | 订单/超市卡表 | 常量/规则 | 超市卡表多个商户字段实际为供应商 |
| `merchant_id` | string | natural key | 商户 ID | `dp_fk_mart.fkfx_order_detail` | `fmerch_id` | 订单商户 |
| `parent_merchant_id` | string | natural key | 父商户 ID | `dp_fk_mart.fkfx_order_detail` | `fp_merch_id` | 订单商户 |
| `gift_supplier_id` | string | natural key | 礼品卡供应商 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_supplier_id` | 供应商 |
| `gift_supplier_name` | string | dimension | 礼品卡供应商名称 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fgift_supplier_name` | 供应商 |
| `main_supplier_id` | string | natural key | 主商品供应商 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fmain_supplier_id` | 供应商 |
| `main_supplier_name` | string | dimension | 主商品供应商名称 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fmain_supplier_name` | 供应商 |

### 4.3 `logical_dim_campaign` 活动/营销逻辑维度候选

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `campaign_key` | string | logical key candidate | 活动统一键 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | 多字段归一 | 仅登记候选；需权威活动配置表后才物理化 |
| `prize_pkg_id` | string | natural key | 奖励包 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fprize_pkg_id` | 发放奖励包 |
| `prize_pkg_name` | string | dimension | 奖励包名称 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fprize_pkg_name` | 发放奖励包 |
| `prize_pkg_type` | int | dimension | 奖励库存类型 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fprize_pkg_type` | 0/1/2 |
| `activity_id` | string | natural key | 礼品卡发放活动 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `factivity_id` | 活动 |
| `activity_name` | string | dimension | 活动名称 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `factivity_name` | 活动 |
| `mk_base_id` | string | natural key | 返卡促销 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fmk_base_id` | 返卡 |
| `mk_activity_id` | string | natural key | 返卡活动 ID | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fmk_activity_id` | 返卡 |
| `mk_event_name` | string | dimension | 返卡促销名称 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fmk_event_name` | 返卡 |
| `mk_event_type` | string | dimension | 返卡促销类型 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `fmk_event_type` | 返卡 |

### 4.4 `logical_dim_credit_account` 授信/账户状态逻辑维度候选

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `credit_account_key` | string | logical key candidate | 授信账户统一键 | 多来源 | `fuid + account_type` | 仅登记候选；需权威账户主数据后再物理化 |
| `credit_limit_total` | amount | state | 总授信额度 | `lx_dim.dim_usr_all_user_credit_limit_df` | `fzx_total_credit_limit` | 额度状态 |
| `credit_limit_usable` | amount | state | 可用授信额度 | `lx_dim.dim_usr_all_user_credit_limit_df` | `fzx_total_usable_credit_limit` | 额度状态 |
| `credit_limit_value` | amount | state | 估值额度 | `lx_dim.dim_usr_all_user_credit_limit_df` | `fzx_total_val_credit_limit` | 额度状态 |
| `credit_type_name` | string | dimension | 额度/产品类型名称 | `lx_dim.dim_usr_all_user_credit_limit_df` | `fcredit_card_type_name` | 类型名称 |
| `credit_bill_day` | string/date | dimension | 账单日 | `lx_dim.dim_usr_all_user_credit_df` | `fbill_day` | 账户状态 |
| `pre_auth_status` | string | state | 预授信状态 | `lx_dim.dim_usr_all_user_credit_df` | `fpre_auth_status` | 授信过程 |

### 4.5 `logical_dim_app_behavior` App 行为逻辑维度候选

| 字段名 | 建议类型 | 字段角色 | 业务含义 | 来源表 | 来源字段 | 备注 |
|---|---|---|---|---|---|---|
| `page_name` | string | dimension | 页面名称 | `lx_dws.dws_clk_fql_user_behavior_page_path_business_di` | `fcurrent_page_name` | 行为路径 |
| `from_page_name` | string | dimension | 前序页面 | `lx_dws.dws_clk_fql_user_behavior_page_path_business_di` | `ffront_page_name_1` | 路径 |
| `to_page_name` | string | dimension | 后序页面 | `lx_dws.dws_clk_fql_user_behavior_page_path_business_di` | `fafter_page_name_1` | 路径 |
| `stay_seconds` | number | measure | 停留时长 | `lx_dws.dws_clk_fql_user_behavior_page_path_business_di` | `fleave_time_unix - fenter_time_unix` | 只做分析层指标 |

## 5. 最高优先级待确认项

| Decision ID | 为什么影响生成表 |
|---|---|
| `会员订阅实体待实际使用时再建模` | 决定是否需要从 `atomic_order_membership_attr` 升级独立 `atomic_snapshot_membership_state`。 |
| `decision.membership.fee_scope` | 决定 `atomic_order_membership_attr` 中会员费指标的过滤字段和金额字段。 |
| `授信额度与信贷账户边界待实际使用时再补` | 决定 `atomic_snapshot_user_credit_limit_day` 与 `atomic_snapshot_user_credit_account_day` 是否合并为同一信贷状态快照。 |
| `用户行为画像边界待实际使用时再补` | 决定 `atomic_snapshot_user_eco_behavior_label_day` 是否仅作为分析层派生特征，不进入核心原子主表。 |
| `App 页面访问粒度待实际使用时再补` | 决定 `atomic_event_app_page_visit` 的粒度是页面访问事件还是路径转移事件。 |
| `超市卡核销消费事件边界待实际使用时再补` | 决定超市卡核销消费是独立事件还是仅保留在购买切面附属字段。 |
| `通话识别关联键待实际使用时再补` | 决定 `atomic_observation_call_transcript_utterance` 如何关联 `atomic_event_collection_call`。 |
| `decision.giftcard.success_state` | 决定 `atomic_order_giftcard_attr` 中超市卡成功购买过滤规则。 |
| `uid/fuid 混用待新来源实际出现时再补` | 仅在后续新来源实际存在 `uid/fuid` 混用时，决定是否可统一为 `fuid`；当前用户画像表已确认为 `fuid`。 |
| `decision.order.success_state` | 决定订单核心事实表、电商兼容表、会员/超市卡订单切面的成功口径是否共享。 |

## 6. 生成顺序建议

1. 先落 `atomic_core_order_fact`、`atomic_core_repayment_bill_fact`、`atomic_snapshot_order_repayment_day` 三张核心表。
2. 再补 `atomic_snapshot_user_profile_day`、`atomic_snapshot_user_risk_level_day`，统一使用 `fuid` 作为用户关联字段。
3. 并行补 `atomic_snapshot_user_credit_limit_day`、`atomic_snapshot_user_credit_account_day`、`atomic_snapshot_user_eco_behavior_label_day`，把授信与行为标签从用户基础画像里拆出去。
4. P0 生成 `atomic_order_membership_attr`、`atomic_order_giftcard_attr`、`atomic_order_refund_attr` 三张订单切面表，避免把会员/超市卡字段塞进订单核心表。
5. P0 拆 `atomic_event_collection_call`、`atomic_observation_call_transcript_utterance`，确认通话 join 后再生成 summary。
6. P1 按需升级 `atomic_snapshot_membership_state`、`atomic_snapshot_giftcard_state`；只有需要独立状态时间轴时才生成。
7. P2 只登记产品、商户/供应商、活动、授信账户、App 行为等逻辑维度候选；暂不从原始宽表抽取聚合成物理维表。确认存在权威主数据/业务字典表后，再单独设计维表。

