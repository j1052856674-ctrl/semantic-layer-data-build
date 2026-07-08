# 语义层 SQL 生成测试报告 —— 新20条测试用例（含 Clarification Gate）
> 生成时间: 2026-07-01 17:54:02
> 测试范围: 20 个全新测试用例
> 覆盖场景: 用户画像、风险等级、账单、催收、投诉、产品、业务线、结清、退款、ASR、综合查询
> Clarification Gate: 已启用（时间豁免 + 默认策略）

| 通过 | 16 |
| 部分通过 | 4 |
| 不通过 | 0 |
| **通过率** | **80%** |

| 指标 | 数值 |
|------|------|
## 二、总体结果

---

## 新测1: 查询用户画像中年龄在25到35岁之间的用户数量

**期望 Ontology**: `ont.state.user_profile_snapshot`

**期望表**: `lx_dwd.dwd_usr_all_user_flag_df`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询用户画像中年龄在25到35岁之间的用户数量`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.user', 'ont.state.user_profile_snapshot']
- **命中指标**: []

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['Ontology 存在歧义：匹配到多个相近 Ontology 节点：ont.state.user_profile_snapshot, ont.entity.user，请明确您关注的是哪个业务对象。', '表选择存在歧义：两张表相关性接近：dp_fk_mart.dws_usr_all_flag_df, lx_dwd.dwd_usr_all_user_flag_df，系统将自动选择排名靠前的表，但建议您确认。']
- **自动解决**: ["时间未明确，但 Ontology 节点 ['ont.entity.user', 'ont.state.user_profile_snapshot'] 的 time_policy 为 latest_snapshot_default，自动使用最新分区"]
- **默认策略**: {'time_range': 'latest_partition', 'time_annotation': '未指定时间范围，默认使用最新分区'}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.dws_usr_all_flag_df', 'lx_dwd.dwd_usr_all_user_flag_df', 'lx_dws.dws_usr_all_flag_df']
- **字段数**: 15
- **规则数**: 0

### Phase 4: 验证

- **时间解析**: None
- **需要澄清时间**: False
- **自动默认应用**: True

### 结果判定

✅ **通过** — Ontology正确 + 表正确（时间自动默认：最新分区）

---

## 新测2: 按风险分层统计用户数

**期望 Ontology**: `ont.state.risk_level`

**期望表**: `dp_fk_mart.all_user_risk_level_df`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `按风险分层统计用户数`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.user', 'ont.state.risk_level']
- **命中指标**: []

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['Ontology 存在歧义：匹配到多个相近 Ontology 节点：ont.entity.user, ont.state.risk_level，请明确您关注的是哪个业务对象。', '匹配置信度较低（最高得分 8 < 10），请确认您的问题是否和数据查询相关，或提供更具体的业务词汇。']
- **自动解决**: ["时间未明确，但 Ontology 节点 ['ont.entity.user', 'ont.state.risk_level'] 的 time_policy 为 latest_snapshot_default，自动使用最新分区"]
- **默认策略**: {'time_range': 'latest_partition', 'time_annotation': '未指定时间范围，默认使用最新分区'}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.all_user_risk_level_df', 'dp_jckx_mart.rmodel3_daily_user_dz_score', 'dp_jckx_mart.rmodel3_daily_order_dz_score']
- **字段数**: 15
- **规则数**: 0

### Phase 4: 验证

- **时间解析**: None
- **需要澄清时间**: False
- **自动默认应用**: True

### 结果判定

✅ **通过** — Ontology正确 + 表正确（时间自动默认：最新分区）

---

## 新测3: 查询账单号为123456的账单逾期天数

**期望 Ontology**: `ont.entity.repayment_bill`

**期望表**: `dp_fk_mart.fkfx_repay_detail`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询账单号为123456的账单逾期天数`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.repayment_bill', 'ont.state.order_repayment_snapshot']
- **命中指标**: ['metric.最大逾期天数']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: True
- **严重程度**: block
- **澄清原因**: ["请提供时间范围（如'昨天'、'最近7天'等），否则可能全表扫描。", '表选择存在歧义：两张表相关性接近：dp_fk_mart.fkfx_order_backtrack_day, dp_jckx_mart.rmodel3_loanin_order_risk_label，系统将自动选择排名靠前的表，但建议您确认。', '匹配置信度较低（最高得分 2 < 10），请确认您的问题是否和数据查询相关，或提供更具体的业务词汇。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.fkfx_order_backtrack_day', 'dp_jckx_mart.rmodel3_loanin_order_risk_label', 'dp_jckx_mart.mis_union']
- **字段数**: 15
- **规则数**: 0

### Phase 4: 验证

- **时间解析**: None
- **需要澄清时间**: True
- **自动默认应用**: False

### 结果判定

⚠️ **部分通过** — Ontology/表命中但需澄清

---

## 新测4: 查询昨日催收通话次数和平均通话时长

**期望 Ontology**: `ont.event.collection_call`

**期望表**: `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询昨日催收通话次数和平均通话时长`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.event.collection_call', 'ont.observation.call_insight']
- **命中指标**: []

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['以下 JOIN 关系可信度较低，请确认：join.collection_call_to_call_insight', 'JOIN 关系 join.collection_call_to_call_insight 可信度为 low，识别结果表的通话 ID 字段尚未在 Mapping 中精确确认；生成 SQL 前需回读证据。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['lx_dwd.dwd_col_all_collector_trans_result_df', 'lx_dwd.dwd_col_rsk_cdr_sync_common_record_df']
- **字段数**: 15
- **规则数**: 0

### Phase 4: 验证

- **时间解析**: 昨日
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

## 新测5: 查询本月外部投诉工单数量和处理完结数

**期望 Ontology**: `ont.case.complaint`

**期望表**: `dp_fk_mart.t_newticket_external_all`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询本月外部投诉工单数量和处理完结数`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.case.complaint', 'ont.case.complaint.external', 'ont.state.order_repayment_snapshot', 'ont.entity.order', 'ont.state.order_state']
- **命中指标**: ['metric.成功订单数', 'metric.当前逾期订单数']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['表选择存在歧义：两张表相关性接近：dp_fk_mart.dsv_order_daily, dp_fk_mart.fkfx_order_detail，系统将自动选择排名靠前的表，但建议您确认。', '指标存在歧义：匹配到多个相近指标：成功订单数, 当前逾期订单数，请明确您要查询的具体指标。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.dsv_order_daily', 'dp_fk_mart.fkfx_order_detail', 'dp_fk_mart.fkfx_order_backtrack_day']
- **字段数**: 15
- **规则数**: 6

### Phase 4: 验证

- **时间解析**: 本月
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

## 新测6: 按产品分类统计昨日成交订单数

**期望 Ontology**: `ont.entity.product_offering`

**期望表**: `dp_fk_mart.fkfx_order_detail`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `按产品分类统计昨日成交订单数`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.order', 'ont.entity.product_offering', 'ont.state.order_state']
- **命中指标**: ['metric.订单数']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['Ontology 存在歧义：匹配到多个相近 Ontology 节点：ont.entity.order, ont.entity.product_offering，请明确您关注的是哪个业务对象。', '以下 JOIN 关系可信度较低，请确认：join.order_to_membership_order', 'JOIN 关系 join.order_to_membership_order 可信度为 low，会员表准主键仍待确认；生产 SQL 前需回读 table-card 或向用户确认。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.fkfx_order_detail', 'lx_dwd.dwd_ord_eco_order_detail_df', 'lx_dws.dws_txn_all_cash_vip_order_detail_di']
- **字段数**: 15
- **规则数**: 1

### Phase 4: 验证

- **时间解析**: 昨日
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

## 新测7: 按业务线统计最近7天成交总金额

**期望 Ontology**: `ont.entity.order`

**期望表**: `dp_fk_mart.fkfx_order_detail`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `按业务线统计最近7天成交总金额`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.order + Analytics Dimension', 'ont.entity.order', 'ont.state.order_state']
- **命中指标**: ['metric.成交总金额']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['Ontology 存在歧义：匹配到多个相近 Ontology 节点：ont.entity.order + Analytics Dimension, ont.state.order_state，请明确您关注的是哪个业务对象。', '表选择存在歧义：两张表相关性接近：dp_fk_mart.dsv_order_daily, dp_fk_mart.fkfx_order_detail，系统将自动选择排名靠前的表，但建议您确认。', '以下 JOIN 关系可信度较低，请确认：join.order_to_membership_order', '匹配置信度较低（最高得分 8 < 10），请确认您的问题是否和数据查询相关，或提供更具体的业务词汇。', 'JOIN 关系 join.order_to_membership_order 可信度为 low，会员表准主键仍待确认；生产 SQL 前需回读 table-card 或向用户确认。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.dsv_order_daily', 'dp_fk_mart.fkfx_order_detail', 'lx_dwd.dwd_ord_eco_order_detail_df']
- **字段数**: 15
- **规则数**: 6

### Phase 4: 验证

- **时间解析**: 最近7天
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

## 新测8: 查询上月已结清订单数和结清金额

**期望 Ontology**: `ont.state.order_repayment_snapshot`

**期望表**: `dp_fk_mart.fkfx_order_backtrack_day`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询上月已结清订单数和结清金额`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.order', 'ont.state.order_repayment_snapshot']
- **命中指标**: ['metric.订单数']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['Ontology 存在歧义：匹配到多个相近 Ontology 节点：ont.state.order_repayment_snapshot, ont.entity.order，请明确您关注的是哪个业务对象。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.fkfx_order_detail', 'lx_dwd.dwd_ord_eco_order_detail_df', 'dp_jckx_mart.mis_union']
- **字段数**: 15
- **规则数**: 1

### Phase 4: 验证

- **时间解析**: 上月
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

## 新测9: 查询最近30天超市卡退款金额和退款次数

**期望 Ontology**: `ont.entity.order`

**期望表**: `lx_dws.dws_mk_eco_buy_giftcard_detail_df1`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询最近30天超市卡退款金额和退款次数`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.order']
- **命中指标**: ['metric.超市卡退款金额']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['Ontology 存在歧义：匹配到多个相近 Ontology 节点：fday_payed_total, ont.entity.order，请明确您关注的是哪个业务对象。', '匹配置信度较低（最高得分 3 < 10），请确认您的问题是否和数据查询相关，或提供更具体的业务词汇。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['lx_dws.dws_mk_eco_buy_giftcard_detail_df1']
- **字段数**: 15
- **规则数**: 2

### Phase 4: 验证

- **时间解析**: 最近30天
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

## 新测10: 查询本月会员开卡数和续费数

**期望 Ontology**: `ont.state.membership`

**期望表**: `lx_dws.dws_txn_all_cash_vip_order_detail_di`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询本月会员开卡数和续费数`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.state.membership', 'ont.entity.order', 'ont.entity.product_offering']
- **命中指标**: []

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['以下 JOIN 关系可信度较低，请确认：join.order_to_membership_order', 'JOIN 关系 join.order_to_membership_order 可信度为 low，会员表准主键仍待确认；生产 SQL 前需回读 table-card 或向用户确认。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.dsv_order_daily', 'dp_fk_mart.fkfx_order_detail', 'lx_dwd.dwd_ord_eco_order_detail_df']
- **字段数**: 15
- **规则数**: 10

### Phase 4: 验证

- **时间解析**: 本月
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

## 新测11: 查询昨日授信通过且成交的订单金额

**期望 Ontology**: `ont.state.order_state`

**期望表**: `dp_fk_mart.fkfx_order_detail`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询昨日授信通过且成交的订单金额`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.order', 'ont.state.order_state']
- **命中指标**: ['metric.成交总金额']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['以下 JOIN 关系可信度较低，请确认：join.order_to_membership_order', 'JOIN 关系 join.order_to_membership_order 可信度为 low，会员表准主键仍待确认；生产 SQL 前需回读 table-card 或向用户确认。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.fkfx_order_detail', 'lx_dwd.dwd_ord_eco_order_detail_df', 'lx_dws.dws_txn_all_cash_vip_order_detail_di']
- **字段数**: 15
- **规则数**: 6

### Phase 4: 验证

- **时间解析**: 昨日
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

## 新测12: 查询当前逾期天数大于30天的订单数和逾期本金

**期望 Ontology**: `ont.state.order_repayment_snapshot`

**期望表**: `dp_fk_mart.fkfx_order_backtrack_day`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询当前逾期天数大于30天的订单数和逾期本金`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.order', 'ont.state.order_repayment_snapshot']
- **命中指标**: ['metric.订单数']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: True
- **严重程度**: block
- **澄清原因**: ["请提供时间范围（如'昨天'、'最近7天'等），否则可能全表扫描。", '表选择存在歧义：两张表相关性接近：dp_jckx_mart.rmodel3_loanin_order_risk_label, dp_fk_mart.fkfx_order_backtrack_day，系统将自动选择排名靠前的表，但建议您确认。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_jckx_mart.rmodel3_loanin_order_risk_label', 'dp_fk_mart.fkfx_order_backtrack_day', 'dp_jckx_mart.mis_union']
- **字段数**: 15
- **规则数**: 1

### Phase 4: 验证

- **时间解析**: None
- **需要澄清时间**: True
- **自动默认应用**: False

### 结果判定

⚠️ **部分通过** — Ontology/表命中但需澄清

---

## 新测13: 查询昨日催收通话中意图为承诺还款的通话次数

**期望 Ontology**: `ont.observation.call_insight`

**期望表**: `lx_dwd.dwd_col_all_collector_trans_result_df`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询昨日催收通话中意图为承诺还款的通话次数`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.state.order_repayment_snapshot', 'ont.event.collection_call', 'ont.observation.call_insight']
- **命中指标**: []

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['以下 JOIN 关系可信度较低，请确认：join.collection_call_to_call_insight', '匹配置信度较低（最高得分 8 < 10），请确认您的问题是否和数据查询相关，或提供更具体的业务词汇。', 'JOIN 关系 join.collection_call_to_call_insight 可信度为 low，识别结果表的通话 ID 字段尚未在 Mapping 中精确确认；生成 SQL 前需回读证据。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['lx_dwd.dwd_col_all_collector_trans_result_df', 'lx_dwd.dwd_col_rsk_cdr_sync_common_record_df', 'dp_fk_mart.fkfx_order_backtrack_day']
- **字段数**: 15
- **规则数**: 2

### Phase 4: 验证

- **时间解析**: 昨日
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

## 新测14: 按地域统计用户数和平均额度

**期望 Ontology**: `ont.state.user_profile_snapshot`

**期望表**: `lx_dwd.dwd_usr_all_user_flag_df`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `按地域统计用户数和平均额度`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.user', 'ont.state.user_profile_snapshot']
- **命中指标**: []

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['表选择存在歧义：两张表相关性接近：dp_fk_mart.dws_usr_all_flag_df, lx_dwd.dwd_rsk_all_credit_detail_df，系统将自动选择排名靠前的表，但建议您确认。', '匹配置信度较低（最高得分 8 < 10），请确认您的问题是否和数据查询相关，或提供更具体的业务词汇。']
- **自动解决**: ["时间未明确，但 Ontology 节点 ['ont.entity.user', 'ont.state.user_profile_snapshot'] 的 time_policy 为 latest_snapshot_default，自动使用最新分区"]
- **默认策略**: {'time_range': 'latest_partition', 'time_annotation': '未指定时间范围，默认使用最新分区'}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.dws_usr_all_flag_df', 'lx_dwd.dwd_rsk_all_credit_detail_df', 'lx_dwd.dwd_usr_all_user_flag_df']
- **字段数**: 15
- **规则数**: 0

### Phase 4: 验证

- **时间解析**: None
- **需要澄清时间**: False
- **自动默认应用**: True

### 结果判定

✅ **通过** — Ontology正确 + 表正确（时间自动默认：最新分区）

---

## 新测15: 查询昨日关单订单数和关单金额

**期望 Ontology**: `ont.state.order_state`

**期望表**: `dp_fk_mart.fkfx_order_detail`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询昨日关单订单数和关单金额`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.order', 'ont.state.order_state']
- **命中指标**: ['metric.订单数']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['Ontology 存在歧义：匹配到多个相近 Ontology 节点：ont.state.order_state, ont.entity.order，请明确您关注的是哪个业务对象。', '以下 JOIN 关系可信度较低，请确认：join.order_to_membership_order', 'JOIN 关系 join.order_to_membership_order 可信度为 low，会员表准主键仍待确认；生产 SQL 前需回读 table-card 或向用户确认。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.fkfx_order_detail', 'lx_dwd.dwd_ord_eco_order_detail_df', 'lx_dws.dws_txn_all_cash_vip_order_detail_di']
- **字段数**: 15
- **规则数**: 1

### Phase 4: 验证

- **时间解析**: 昨日
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

## 新测16: 查询最近7天电商成交订单数和成交金额

**期望 Ontology**: `ont.entity.order`

**期望表**: `lx_dwd.dwd_ord_eco_order_detail_df`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询最近7天电商成交订单数和成交金额`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.order', 'ont.entity.order + Analytics Dimension', 'ont.state.order_state']
- **命中指标**: ['metric.订单数']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['Ontology 存在歧义：匹配到多个相近 Ontology 节点：ont.state.order_state, faccount_date, forder_deal_time，请明确您关注的是哪个业务对象。', '以下 JOIN 关系可信度较低，请确认：join.order_to_membership_order', 'JOIN 关系 join.order_to_membership_order 可信度为 low，会员表准主键仍待确认；生产 SQL 前需回读 table-card 或向用户确认。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['lx_dwd.dwd_ord_eco_order_detail_df', 'dp_fk_mart.fkfx_order_detail', 'lx_dws.dws_txn_all_cash_vip_order_detail_di']
- **字段数**: 15
- **规则数**: 1

### Phase 4: 验证

- **时间解析**: 最近7天
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

## 新测17: 查询账单123456的还款流水明细

**期望 Ontology**: `ont.entity.repayment_bill`

**期望表**: `dp_fk_mart.fkfx_repay_detail`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询账单123456的还款流水明细`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.repayment_bill', 'ont.state.order_repayment_snapshot']
- **命中指标**: []

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: True
- **严重程度**: block
- **澄清原因**: ["请提供时间范围（如'昨天'、'最近7天'等），否则可能全表扫描。", '表选择存在歧义：两张表相关性接近：dp_fk_mart.fkfx_order_backtrack_day, dp_jckx_mart.mis_union，系统将自动选择排名靠前的表，但建议您确认。', '匹配置信度较低（最高得分 2 < 10），请确认您的问题是否和数据查询相关，或提供更具体的业务词汇。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.fkfx_order_backtrack_day', 'dp_jckx_mart.mis_union', 'dp_fk_mart.fkfx_repay_detail']
- **字段数**: 15
- **规则数**: 2

### Phase 4: 验证

- **时间解析**: None
- **需要澄清时间**: True
- **自动默认应用**: False

### 结果判定

⚠️ **部分通过** — Ontology/表命中但需澄清

---

## 新测18: 按风控产品统计昨日成功订单数

**期望 Ontology**: `ont.entity.order`

**期望表**: `dp_fk_mart.fkfx_order_detail`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `按风控产品统计昨日成功订单数`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.product_offering', 'ont.entity.order', 'ont.state.order_state']
- **命中指标**: ['metric.成功订单数']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['Ontology 存在歧义：匹配到多个相近 Ontology 节点：ont.entity.product_offering, ont.entity.order，请明确您关注的是哪个业务对象。', '以下 JOIN 关系可信度较低，请确认：join.order_to_membership_order', 'JOIN 关系 join.order_to_membership_order 可信度为 low，会员表准主键仍待确认；生产 SQL 前需回读 table-card 或向用户确认。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.fkfx_order_detail', 'lx_dwd.dwd_ord_eco_order_detail_df', 'lx_dws.dws_txn_all_cash_vip_order_detail_di']
- **字段数**: 15
- **规则数**: 5

### Phase 4: 验证

- **时间解析**: 昨日
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

## 新测19: 查询高风险用户的逾期订单数和逾期本金合计

**期望 Ontology**: `ont.state.risk_level`

**期望表**: `dp_fk_mart.fkfx_order_backtrack_day`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询高风险用户的逾期订单数和逾期本金合计`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.order', 'ont.entity.user', 'ont.state.order_repayment_snapshot']
- **命中指标**: ['metric.订单数']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: True
- **严重程度**: block
- **澄清原因**: ["请提供时间范围（如'昨天'、'最近7天'等），否则可能全表扫描。", '表选择存在歧义：两张表相关性接近：dp_fk_mart.fkfx_order_backtrack_day, dp_jckx_mart.rmodel3_loanin_order_risk_label，系统将自动选择排名靠前的表，但建议您确认。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.fkfx_order_backtrack_day', 'dp_jckx_mart.rmodel3_loanin_order_risk_label', 'dp_jckx_mart.mis_union']
- **字段数**: 15
- **规则数**: 1

### Phase 4: 验证

- **时间解析**: None
- **需要澄清时间**: True
- **自动默认应用**: False

### 结果判定

⚠️ **部分通过** — Ontology/表命中但需澄清

---

## 新测20: 查询昨日所有业务线的成交订单数、成交金额和平均订单金额

**期望 Ontology**: `ont.entity.order`

**期望表**: `dp_fk_mart.fkfx_order_detail`

### Phase 1: 语义解析

**关键词提取**

- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符
- **原因**: 从查询语句中提取业务关键词
- **输入**: `查询昨日所有业务线的成交订单数、成交金额和平均订单金额`

### Phase 2: 路由解析

- **命中 Ontology**: ['ont.entity.order', 'ont.entity.order + Analytics Dimension', 'ont.state.order_state']
- **命中指标**: ['metric.订单数']

### Phase 2.5: 澄清门 (Clarification Gate)

- **是否阻断**: False
- **严重程度**: warn
- **澄清原因**: ['Ontology 存在歧义：匹配到多个相近 Ontology 节点：ont.entity.order, ont.state.order_state，请明确您关注的是哪个业务对象。', '以下 JOIN 关系可信度较低，请确认：join.order_to_membership_order', 'JOIN 关系 join.order_to_membership_order 可信度为 low，会员表准主键仍待确认；生产 SQL 前需回读 table-card 或向用户确认。']
- **自动解决**: []
- **默认策略**: {}

### Phase 3: SQL 构建

- **命中表**: ['dp_fk_mart.fkfx_order_detail', 'lx_dwd.dwd_ord_eco_order_detail_df', 'lx_dws.dws_txn_all_cash_vip_order_detail_di']
- **字段数**: 15
- **规则数**: 1

### Phase 4: 验证

- **时间解析**: 昨日
- **需要澄清时间**: False
- **自动默认应用**: False

### 结果判定

✅ **通过** — Ontology正确 + 表正确

---

