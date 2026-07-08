# AI 问数路由说明书

> 版本: v2.1
> 最后更新: 2026-06-17
> 用途: 为 AI Agent 提供从自然语言到 Ontology、Mapping、Analytics、表证据的导航能力。

## 一、阅读优先级

1. `data/ontology/ontology-model.md`
2. `data/mappings/table-to-ontology.md`
3. `data/mappings/field-to-ontology.md`
4. `data/mappings/table-cards/*.md`
5. `data/ontology/rules/business-rules.md`
6. `data/analytics/*.md`
7. 对应 `data/domains/*/tables/*.md`

## 二、核心路由原则

- 同一逻辑表存在多物理实例时，**优先选择 StarRocks 引擎**（`engine == 'starrocks'`），其次 Hive。StarRocks 实例查询性能更优，且为实时/准实时数据。
- 订单类问题优先定位 `ont.entity.order`，再按问题判断是否需要订单状态、产品、业务线、风控快照、还款快照。
- 逾期、还款、剩余本金、账期、结清类问题优先定位 `ont.state.order_repayment_snapshot` 和 `dp_fk_mart.fkfx_order_backtrack_day`。
- 单个账单 ID、账单明细类问题优先定位 `dp_fk_mart.fkfx_repay_detail`，其中 `frepay_id` 为账单号。
- 指标、维度、特征、衍生视图在 `data/analytics/`，不要从 Ontology 节点直接编造指标口径。
- 规则必须回读 `data/ontology/rules/business-rules.md` 和 `data/mappings/rule-to-sql.md`。

## 三、表路由

| 业务场景 | 首选表 | 主 Ontology | 说明 |
|---|---|---|---|
| 订单、下单、交易类型、订单状态、产品、业务线、风控产品 | `dp_fk_mart.fkfx_order_detail` / `lx_dwd.dwd_ord_eco_order_detail_df` | `ont.entity.order` | 订单对象主入口；风控订单总表待补入 domains 证据文件 |
| 逾期、还款、剩余本金、逾期本金、账期、结清 | `dp_fk_mart.fkfx_order_backtrack_day` | `ont.state.order_repayment_snapshot` | 用户 + 订单 + 日期粒度的还款状态日快照 |
| 单账单、账单号、账单明细、账单还款流水、延期、减免 | `dp_fk_mart.fkfx_repay_detail` | `ont.entity.repayment_bill` | 单账单明细主入口，`frepay_id` 为账单号 |
| 用户画像、额度、收入、地域、资产标签 | `lx_dwd.dwd_usr_all_user_flag_df` | `ont.state.user_profile_snapshot` | 用户快照 |
| 风险等级、风险分层 | `dp_fk_mart.all_user_risk_level_df` | `ont.state.risk_level` | 风险状态快照 |
| 会员、VIP、开卡、续费、退费 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `ont.state.membership` / `ont.entity.order` | 会员状态与会员订单并存 |
| 会员费、超级会员费、plus会员费 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` / 候选 `lx_dws.dws_cash_vip_order_detail` | `ont.entity.order` / `ont.state.membership` | 必须套用 `rule.membership_fee_scope`；来源表差异见 `decision.membership.fee_scope` |
| 超市卡、礼品卡、超市金、购买、退款 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `ont.entity.order` | 作为订单/购买记录处理，超市卡规则单独判定 |
| 投诉、工单、和解、完结 | `dp_fk_mart.t_newticket_external_all` / `dp_fk_mart.t_newticket_isr_all` | `ont.case.complaint` | 外部/内部投诉工单 |
| 催收、通话、拨打、接听、挂断 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `ont.event.collection_call` | 催收通话事件 |
| ASR、通话内容、意图识别、情绪识别 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `ont.observation.call_insight` | 通话识别结果 |

## 四、关键词到 Ontology

| 关键词 | Ontology 节点 | 说明 |
|---|---|---|
| 用户、fuid、uid | `ont.entity.user` | 用户对象 |
| 订单、交易订单、授信订单、订单号 | `ont.entity.order` | 稳定订单对象 |
| 订单状态、支付状态、成交、关单、二审、360状态 | `ont.state.order_state` | 订单生命周期状态和节点；成功/成交口径必须回读 `rule.order_success`、`rule.order_trade_success`、`rule.order_credit_auth_success` 与 `decision.order.success_state` |
| 授信通过、授信成功、授信订单成功、credit_auth_success | `ont.state.order_state` | 授信成功口径必须回读 `rule.order_credit_auth_success` 与 `decision.order.success_state`，不得直接沿用交易订单成功阈值 |
| 产品、商品、SKU、SPU、乐花卡、乐花借钱、风控产品 | `ont.entity.product_offering` | 产品/商品/授信产品；当前不预设分类口径，后续有 SQL 或字段字典时再补规则 |
| 业务线、消金、普惠、电商 | `ont.entity.order` + Analytics Dimension | 业务线和业务场景为可交叉维度；当前不预设分类口径，后续有 SQL 或字段字典时再补规则 |
| 逾期、逾期天数、逾期本金、剩余本金、还款、结清、账期 | `ont.state.order_repayment_snapshot` | 订单还款状态日快照；当前逾期口径回读 `rule.current_overdue` 与 `decision.repayment.current_overdue_rule`；结清口径后续有 SQL 使用证据时再补 |
| 单账单、账单ID、bill_id、frepay_id | `ont.entity.repayment_bill` | 已确认来源表 `dp_fk_mart.fkfx_repay_detail`，账单号字段为 `frepay_id` |
| 用户画像、年龄、性别、地域、额度、收入 | `ont.state.user_profile_snapshot` | 用户快照 |
| 风险等级、风险分层 | `ont.state.risk_level` | 风险状态 |
| 会员、VIP、开卡、续费、退费 | `ont.state.membership` / `ont.entity.order` | 会员状态和会员订单；当前不预设有效状态、订单成功和退费口径，后续有 SQL 使用证据时再补 |
| 会员费、超级会员费、plus会员费 | `ont.entity.order` / `ont.state.membership` / `ont.entity.product_offering` | 会员费指标范围需套用 `rule.membership_fee_scope`，并复核 `decision.membership.fee_scope` |
| 投诉、工单、和解、完结 | `ont.case.complaint` | 投诉工单 |
| 催收、通话 | `ont.event.collection_call` | 催收通话事件 |
| 意图识别、情绪识别、ASR | `ont.observation.call_insight` | 通话识别结果 |

## 五、关键词到字段

| 关键词 | 字段 | 首选表 | 备注 |
|---|---|---|---|
| 用户ID | `fuid`, `uid` | 多数表 | 通用关联键 |
| 订单ID/订单号 | `order_id`, `forder_id` | 订单表、还款快照表 | 订单对象主键 |
| 订单状态 | `forder_state`, `fsale_state` | 订单表 | 状态码需结合枚举和规则 |
| 下单时间 | `fcreate_time` | 订单表 | 生命周期节点 |
| 二审通过时间 | `f2nd_approve_time` | 订单表 | 生命周期节点 |
| 关单时间 | `fclose_time` | 订单表 | 生命周期节点 |
| 成交/入账日期 | `faccount_date`, `forder_deal_time` | 订单表 | 表不同字段可能不同 |
| 产品 | `fproduct_id`, `fsku_id`, `frisk_product_code` | 订单表 | 产品分类需规则确认 |
| 业务线 | `fbusiness_*`, `fcompany_id`, `frisk_product_code` | 订单表 | 消金/普惠/电商边界待确认 |
| 当前逾期天数 | `fcurrent_overdue_day` | `fkfx_order_backtrack_day` | 快照字段 |
| 当前逾期本金 | `fcurrent_overdue_captial` | `fkfx_order_backtrack_day` | 单位为分 |
| 当前剩余本金 | `fcurrent_left_fcapital` | `fkfx_order_backtrack_day` | 单位为分 |
| 当日还款金额 | `fday_payed_total` | `fkfx_order_backtrack_day` | 单位为分 |
| 结清日期 | `fclear_date` | `fkfx_order_backtrack_day` | 结清规则待复核 |
| 账单号 | `frepay_id` | `fkfx_repay_detail` | 单账单主键 |
| 账单当前逾期天数 | `frepay_overdue` | `fkfx_repay_detail` | 单账单字段 |
| 待还本金 | `frepay_capital` | `fkfx_repay_detail` | 单账单字段，金额单位按字段证据处理 |
| 快照日期 | `f_p_date` | `fkfx_order_backtrack_day` | 查询还款快照必须限制 |

## 六、指标路由

| 指标/问题 | Analytics 定义 | 首选 Ontology | 首选表 |
|---|---|---|---|
| 订单数 | `data/analytics/metrics.md` | `ont.entity.order` | 订单表 |
| 成功订单数 | `data/analytics/metrics.md` + 场景规则 | `ont.entity.order` | 订单表；交易订单、电商订单、授信订单必须分场景选择规则 |
| 成交总金额 | `data/analytics/metrics.md` | `ont.entity.order` | 订单表 |
| 会员费 | `data/analytics/metrics.md` + `rule.membership_fee_scope` | `ont.entity.order` / `ont.state.membership` | 会员VIP订单明细表 |
| 当前剩余本金合计 | `data/analytics/metrics.md` | `ont.state.order_repayment_snapshot` | `fkfx_order_backtrack_day` |
| 当前逾期本金合计 | `data/analytics/metrics.md` | `ont.state.order_repayment_snapshot` | `fkfx_order_backtrack_day` |
| 最大逾期天数 | `data/analytics/metrics.md` | `ont.state.order_repayment_snapshot` | `fkfx_order_backtrack_day` |
| 当前逾期订单数 | `data/analytics/metrics.md` + `rule.current_overdue` | `ont.state.order_repayment_snapshot` | `fkfx_order_backtrack_day` |

## 七、查询保护规则

1. `fkfx_order_backtrack_day` 是日快照表，查询必须明确 `f_p_date` 或时间范围。
2. `fkfx_order_backtrack_day` 金额单位为分，展示金额时使用 `rule.bill_amount_unit_cent`。
3. 订单成功、逾期、结清、产品分类、业务线分类均为规则口径，不能只凭字段名编造。
4. 问“账单 ID / bill_id / frepay_id”时，优先使用 `dp_fk_mart.fkfx_repay_detail`；问订单在某观察日的账务风险时，优先使用 `dp_fk_mart.fkfx_order_backtrack_day`。
5. 业务线和业务场景可交叉：消金/普惠是业务线，电商更偏场景，不要当成互斥枚举树。
