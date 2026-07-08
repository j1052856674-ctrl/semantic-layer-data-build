# Pending Decisions 待确认决策台账

> 版本: v1.0
> 最后更新: 2026-06-17
> 用途: 作为跨 Evidence / Ontology / Mapping / Analytics / Routing 的待确认项唯一事实源。各层文件只引用 `Decision ID`，不重复维护完整待确认结论。

## 状态枚举

| 状态 | 含义 |
|---|---|
| `pending` | 待业务或数仓确认 |
| `confirmed` | 已确认，可作为权威口径使用 |
| `rejected` | 已确认不采用 |
| `superseded` | 已被其他决策替代 |
| `needs_source_table` | 业务对象存在，但缺权威来源表 |

## 决策台账

| Decision ID | 主题 | 状态 | 优先级 | 影响层 | 权威结论 | 相关文件 | 更新时间 |
|---|---|---|---|---|---|---|---|
| `decision.order.success_state` | 统一订单成功/成交状态口径 | pending | P0 | ontology,mapping,analytics,routing | 待确认；历史候选含 `forder_state >= 350`，是否适用于风控订单总表、会员订单、超市卡订单待复核。 | `data/ontology/rules/business-rules.md`; `data/mappings/rule-to-sql.md`; `data/mappings/table-cards/fkfx_order_detail.md`; `data/mappings/table-cards/vip_order_detail.md`; `data/analytics/metrics.md`; `data/_ai-routing.md` | 2026-06-17 |
| `decision.order.exclude_test_order` | 订单指标是否默认剔除测试单 | pending | P0 | mapping,analytics | 待确认；候选字段 `fis_test_order`。 | `data/ontology/rules/business-rules.md`; `data/mappings/rule-to-sql.md`; `data/mappings/table-cards/fkfx_order_detail.md`; `data/analytics/metrics.md` | 2026-06-17 |
| `decision.order.product_classification` | 订单产品分类规则 | pending | P0 | ontology,mapping,analytics,routing | 待确认；候选字段 `forder_type`, `fsale_type`, `fproduct_id`, `frisk_product_code`，用于推导乐花卡、乐花借钱等产品。 | `data/ontology/rules/business-rules.md`; `data/mappings/rule-to-sql.md`; `data/mappings/table-cards/fkfx_order_detail.md`; `data/analytics/dimensions.md`; `data/_ai-routing.md` | 2026-06-17 |
| `decision.order.business_line_context` | 消金/普惠/电商业务线与业务场景边界 | pending | P0 | ontology,mapping,analytics,routing | 待确认；业务线与业务场景可能是交叉维度，不应强行互斥。 | `data/ontology/rules/business-rules.md`; `data/mappings/rule-to-sql.md`; `data/mappings/table-cards/fkfx_order_detail.md`; `data/analytics/dimensions.md`; `data/_ai-routing.md` | 2026-06-17 |
| `decision.order.amount_unit` | 订单金额字段单位 | pending | P0 | evidence,mapping,analytics | 待确认；影响 `ftotal_amount`, `fmerch_amount`, `ftotal_firstpay` 等订单金额指标。 | `data/domains/order/tables/fkfx_order_detail.md`; `data/mappings/table-cards/fkfx_order_detail.md`; `data/analytics/metrics.md` | 2026-06-17 |
| `decision.repayment.snapshot_grain` | 订单还款状态日快照准主键 | pending | P0 | ontology,mapping,registry | 待确认；候选准主键为 `fuid + forder_id + f_p_date`。 | `data/mappings/table-cards/fkfx_order_backtrack_day.md`; `data/ontology/states/order-repayment-snapshot.md`; `data/semantic-registry/join_graph.jsonl` | 2026-06-17 |
| `decision.repayment.current_overdue_rule` | 当前逾期判定规则 | pending | P0 | ontology,mapping,analytics | 待确认；候选为 `fcurrent_overdue_day > 0` 或逾期本金大于 0。 | `data/ontology/rules/business-rules.md`; `data/mappings/rule-to-sql.md`; `data/mappings/table-cards/fkfx_order_backtrack_day.md`; `data/analytics/metrics.md`; `data/analytics/features.md` | 2026-06-17 |
| `decision.repayment.cleared_rule` | 订单/账务结清判定规则 | pending | P0 | ontology,mapping,analytics | 待确认；候选为 `fclear_date is not null`，是否还需结合剩余本金/费用待复核。 | `data/ontology/rules/business-rules.md`; `data/mappings/rule-to-sql.md`; `data/mappings/table-cards/fkfx_order_backtrack_day.md`; `data/analytics/metrics.md` | 2026-06-17 |
| `decision.repayment.bill_source_table` | 带 `bill_id` 的账单明细表来源 | needs_source_table | P0 | evidence,ontology,mapping,routing | 待找到权威账单明细表后，确认 `RepaymentBill` 是否升级为 `confirmed`。 | `data/ontology/entities/repayment-bill.md`; `data/ontology/states/repayment-bill-state.md`; `data/mappings/table-cards/fkfx_order_backtrack_day.md`; `data/_ai-routing.md` | 2026-06-17 |
| `decision.membership.subscription_entity` | 是否存在稳定会员订阅 ID / 权益实例 ID | pending | P0 | ontology,mapping | 待确认；若存在稳定订阅或权益实例 ID，可新增 `MembershipSubscription` Entity。 | `data/mappings/table-cards/vip_order_detail.md`; `data/ontology/states/membership-state.md`; `data/domains/membership/tables/会员VIP订单明细表.md` | 2026-06-17 |
| `decision.membership.valid_state` | 会员有效状态口径 | pending | P0 | ontology,mapping,analytics | 待确认；候选字段 `fstatus`, `fis_vip_user_valid_flag`, `fvalid_start_time`, `fvalid_end_time`。 | `data/mappings/table-cards/vip_order_detail.md`; `data/ontology/states/membership-state.md`; `data/analytics/dimensions.md` | 2026-06-17 |
| `decision.membership.order_success_state` | 会员订单成功口径 | pending | P0 | mapping,analytics | 待确认；会员订单中的 `forder_state` 与统一订单成功口径关系待复核。 | `data/mappings/table-cards/vip_order_detail.md`; `data/analytics/metrics.md`; `data/mappings/rule-to-sql.md` | 2026-06-17 |
| `decision.membership.product_classification` | 会员产品分类规则 | pending | P0 | mapping,analytics,routing | 待确认；`fproduct_id` 描述含 `1000超级会员 / 2000金猪 / 5000礼品卡`，权威性待复核。 | `data/mappings/table-cards/vip_order_detail.md`; `data/domains/membership/tables/会员VIP订单明细表.md`; `data/analytics/dimensions.md`; `data/_ai-routing.md` | 2026-06-17 |
| `decision.membership.amount_refund_unit` | 会员金额和退费口径 | pending | P0 | evidence,mapping,analytics | 待确认；影响会员订单金额、退费金额、成本等指标。 | `data/domains/membership/tables/会员VIP订单明细表.md`; `data/mappings/table-cards/vip_order_detail.md`; `data/analytics/metrics.md` | 2026-06-17 |
| `decision.giftcard.success_state` | 超市卡成功购买口径 | pending | P1 | mapping,analytics | 当前兼容候选为 `fgift_order_state >= 350`，是否与统一订单成功口径一致待确认。 | `data/ontology/rules/business-rules.md`; `data/mappings/rule-to-sql.md`; `data/ontology/events/giftcard-purchase-event.md`; `data/analytics/metrics.md` | 2026-06-17 |
| `decision.user.uid_equivalence` | `uid` 与 `fuid` 是否等价 | pending | P1 | ontology,mapping,registry | 待确认；影响用户维度跨表 join 和用户身份统一。 | `data/ontology/entities/user.md`; `data/mappings/field-to-ontology.md`; `data/semantic-registry/join_graph.jsonl` | 2026-06-17 |
| `decision.collection.call_insight_join` | 催收通话与通话识别结果关联键 | pending | P1 | mapping,registry | 待确认；影响 `join.collection_call_to_call_insight` 是否可直接使用。 | `_agent-runtime-flow.md`; `data/semantic-registry/join_graph.jsonl`; `data/mappings/table-to-ontology.md` | 2026-06-17 |

## 使用纪律

1. 新增跨层待确认项时，必须先在本文件新增 `Decision ID`。
2. 各层文件只引用 `Decision ID`，避免重复维护完整结论。
3. 决策从 `pending` 改为 `confirmed` 后，必须同步更新 `相关文件` 中列出的文件。
4. Registry 构建前应运行：`python tools/validate_decisions.py --root .`。
