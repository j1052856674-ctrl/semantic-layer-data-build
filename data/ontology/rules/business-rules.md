# Rule: 业务规则本体

> 版本: v2.0
> 最后更新: 2026-06-17
> 状态: draft_pending_business_review

## 一、规则列表

| 规则 ID | 名称 | 适用节点 | SQL/表达式 | 业务含义 | 来源 |
|---|---|---|---|---|---|
| `rule.order_success` | 订单成功/成交判定分发规则 | `ont.entity.order`, `ont.state.order_state` | 按场景选择 `rule.order_trade_success` / `rule.ecommerce_order_success` / `rule.order_credit_auth_success` | 通用占位规则；实际使用必须先判断交易订单、电商订单或授信订单场景 | `decision.order.success_state`, 用户复核 |
| `rule.order_trade_success` | 交易订单成功/成交判定 | `ont.entity.order`, `ont.state.order_state` | `forder_state >= 360` | 交易订单中 `350` 表示二审通过，`>=360` 才是放款成功/交易成功 | 用户复核 |
| `rule.order_credit_auth_success` | 授信订单通过判定 | `ont.entity.order`, `ont.state.order_state` | `forder_type = 100 AND forder_state >= 350` | 授信订单无放款后续环节，`350` 表示授信通过 | 用户复核 |
| `rule.ecommerce_order_success` | 电商订单成功判定（兼容） | `ont.entity.order`, `ont.state.order_state` | `forder_state >= 350` | 电商订单 `>=350` 可算成功；`360` 表示用户点击收货并触发放款节点 | `data/_ai-routing.md`, 用户复核 |
| `rule.exclude_wechat_pay` | 剔除微信支付 | `ont.entity.order` | `fpay_way_desc <> '微信支付'` | 历史电商分期口径中剔除全款微信支付 | `data/_ai-routing.md` |
| `rule.exclude_test_order` | 剔除测试单 | `ont.entity.order` | `fis_test_order = 0` | 指标口径中是否剔除测试单；见 `decision.order.exclude_test_order` | 用户提供字段清单 |
| `rule.bill_amount_unit_cent` | 账务金额单位换算 | `ont.state.order_repayment_snapshot`, `ont.entity.repayment_bill` | `/ 100` | `fkfx_order_backtrack_day` 金额单位为分，展示时转元 | `data/_ai-routing.md`, 用户账单宽表 |
| `rule.current_overdue` | 当前逾期判定 | `ont.state.order_repayment_snapshot` | 待复核；候选 `fcurrent_overdue_day > 0` 或 `fcurrent_overdue_captial > 0` | 判断某观察日订单是否当前逾期；见 `decision.repayment.current_overdue_rule` | 用户账单宽表 |
| `rule.giftcard_purchase_success` | 超市卡成功购买判定 | `ont.entity.order` | `fgift_order_state >= 350` | 礼品卡/超市卡订单成功口径；见 `decision.giftcard.success_state` | `data/_ai-routing.md` |
| `rule.giftcard_refund` | 超市卡退款判定 | `ont.entity.order` | `frefund_flag = 1` | 退款标记为 1 视为退卡 | `data/_ai-routing.md` |
| `rule.exclude_csj` | 限定超市卡 | `ont.entity.order` | `fis_csj_flag = 0` | 0=超市卡，1=超市金，需排除超市金 | `data/_ai-routing.md` |
| `rule.membership_fee_scope` | 会员费计算范围 | `ont.entity.order`, `ont.state.membership`, `ont.entity.product_offering` | 候选：`fdata_type = '开通超级会员订单' AND (frefund_type IN (10,20) OR forder_state >= 360) AND fsku_id != 'SKU20231027180431001' AND fsale_type != '51363588' AND fproduct_id IN (1000,7000)` | 限定会员费指标只保留超级会员/plus会员并过滤超市卡；见 `decision.membership.fee_scope` | 用户补充 SQL |

## 二、规则分层

| 类型 | 说明 | 例子 |
|---|---|---|
| 判定规则 | 判断对象状态、事件阶段或事实是否成立 | 成功订单、当前逾期、结清 |
| 过滤规则 | 查询时必须排除或限定范围 | 剔除测试单、剔除微信支付 |
| 分类规则 | 把字段组合映射成产品、业务线、业务场景；当前无 SQL 支撑的分类规则不预先登记 | 后续有 SQL 或字段字典时再补 |
| 单位规则 | 数值解释和展示单位 | 金额分转元 |
| 时间规则 | 分区、观察日、时间窗口约束 | T0/T+1 分区、近 30 天窗口 |

## 三、待确认决策引用

| Decision ID | 主题 | 优先级 |
|---|---|---|
| decision.order.success_state | 分场景订单成功/成交状态口径 | P0 |
| decision.order.exclude_test_order | 订单指标是否默认剔除测试单 | P0 |
| decision.repayment.current_overdue_rule | 当前逾期判定规则 | P0 |
| decision.giftcard.success_state | 超市卡成功购买口径 | P1 |
| decision.membership.fee_scope | 会员费计算范围 | P0 |

