# 测试执行摘要（含 Clarification Gate）

| 编号 | 查询语句 | 期望Ontology | 期望表 | 结果 | 严重程度 | 自动解决 |
|------|----------|-------------|--------|------|---------|----------|
| 新测1 | 查询用户画像中年龄在25到35岁之间的用户数量 | `ont.state.user_profile_snapshot` | `lx_dwd.dwd_usr_all_user_flag_df` | 通过 | warn | "时间未明确，但 Ontology 节点 ['ont.ent |
| 新测2 | 按风险分层统计用户数 | `ont.state.risk_level` | `dp_fk_mart.all_user_risk_level_df` | 通过 | warn | "时间未明确，但 Ontology 节点 ['ont.ent |
| 新测3 | 查询账单号为123456的账单逾期天数 | `ont.entity.repayment_bill` | `dp_fk_mart.fkfx_repay_detail` | 部分通过 | block |  |
| 新测4 | 查询昨日催收通话次数和平均通话时长 | `ont.event.collection_call` | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | 通过 | warn |  |
| 新测5 | 查询本月外部投诉工单数量和处理完结数 | `ont.case.complaint` | `dp_fk_mart.t_newticket_external_all` | 通过 | warn |  |
| 新测6 | 按产品分类统计昨日成交订单数 | `ont.entity.product_offering` | `dp_fk_mart.fkfx_order_detail` | 通过 | warn |  |
| 新测7 | 按业务线统计最近7天成交总金额 | `ont.entity.order` | `dp_fk_mart.fkfx_order_detail` | 通过 | warn |  |
| 新测8 | 查询上月已结清订单数和结清金额 | `ont.state.order_repayment_snapshot` | `dp_fk_mart.fkfx_order_backtrack_day` | 部分通过 | block |  |
| 新测9 | 查询最近30天超市卡退款金额和退款次数 | `ont.entity.order` | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | 通过 | warn |  |
| 新测10 | 查询本月会员开卡数和续费数 | `ont.state.membership` | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | 通过 | warn |  |
| 新测11 | 查询昨日授信通过且成交的订单金额 | `ont.state.order_state` | `dp_fk_mart.fkfx_order_detail` | 通过 | warn |  |
| 新测12 | 查询当前逾期天数大于30天的订单数和逾期本金 | `ont.state.order_repayment_snapshot` | `dp_fk_mart.fkfx_order_backtrack_day` | 部分通过 | block |  |
| 新测13 | 查询昨日催收通话中意图为承诺还款的通话次数 | `ont.observation.call_insight` | `lx_dwd.dwd_col_all_collector_trans_result_df` | 通过 | warn |  |
| 新测14 | 按地域统计用户数和平均额度 | `ont.state.user_profile_snapshot` | `lx_dwd.dwd_usr_all_user_flag_df` | 通过 | warn | "时间未明确，但 Ontology 节点 ['ont.ent |
| 新测15 | 查询昨日关单订单数和关单金额 | `ont.state.order_state` | `dp_fk_mart.fkfx_order_detail` | 通过 | warn |  |
| 新测16 | 查询最近7天电商成交订单数和成交金额 | `ont.entity.order` | `lx_dwd.dwd_ord_eco_order_detail_df` | 通过 | warn |  |
| 新测17 | 查询账单123456的还款流水明细 | `ont.entity.repayment_bill` | `dp_fk_mart.fkfx_repay_detail` | 部分通过 | block |  |
| 新测18 | 按风控产品统计昨日成功订单数 | `ont.entity.order` | `dp_fk_mart.fkfx_order_detail` | 通过 | warn |  |
| 新测19 | 查询高风险用户的逾期订单数和逾期本金合计 | `ont.state.risk_level` | `dp_fk_mart.fkfx_order_backtrack_day` | 部分通过 | block |  |
| 新测20 | 查询昨日所有业务线的成交订单数、成交金额和平均订单金额 | `ont.entity.order` | `dp_fk_mart.fkfx_order_detail` | 通过 | warn |  |

通过: 15, 部分通过: 5, 不通过: 0

## Clarification Gate 影响分析

- 自动解决时间问题的测试数：3
- 这些测试原本会被标记为"部分通过"，现在通过自动默认策略变为"通过"
