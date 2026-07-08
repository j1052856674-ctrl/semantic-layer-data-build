# Precomputed Metrics 预计算指标索引

> 版本: v1.1
> 最后更新: 2026-06-26
> 用途: 记录预计算指标、物化视图和汇总表，Agent 生成 SQL 时优先查询此索引。
> 设计原则：即使物化视图由数仓维护，Agent 也必须有"优先用预计算表"的决策逻辑。
> 执行纪律：预计算表只有在时间、粒度、指标、维度、规则、字段六项都被覆盖，且存在独立 Evidence 文件时，才允许优先使用。
> 时间说明：本文件只约束预计算表覆盖，不定义所有问题的默认时间。缺时间时，需由运行时先判断是 `default_yesterday`、`latest_snapshot` 还是 `no_time_filter`。

## 一、预计算指标清单

| 指标 | 预计算表 | 预计算表 Evidence 路径 | 粒度 | 来源明细表 | 明细表 Evidence 路径 | 刷新频率 | 优先级 | 允许二次聚合 |
|---|---|---|---|---|---|---|---|---|
| 订单数 | `dp_fk_mart.dsv_order_daily` | `data/domains/order/tables/dsv_order_daily.md` | `fdate` | `dp_fk_mart.fkfx_order_detail` | `data/domains/order/tables/订单宽表.md` | 每日 T+1 | 高 | 否 |
| 成功订单数 | `dp_fk_mart.dsv_order_daily` | `data/domains/order/tables/dsv_order_daily.md` | `fdate` | `dp_fk_mart.fkfx_order_detail` | `data/domains/order/tables/订单宽表.md` | 每日 T+1 | 高 | 否 |
| 成交总金额 | `dp_fk_mart.dsv_order_daily` | `data/domains/order/tables/dsv_order_daily.md` | `fdate` | `dp_fk_mart.fkfx_order_detail` | `data/domains/order/tables/订单宽表.md` | 每日 T+1 | 高 | 否 |
| 当前逾期订单数 | `dp_fk_mart.dsv_repayment_daily` | `data/domains/repayment/tables/dsv_repayment_daily.md` | `f_p_date` | `dp_fk_mart.fkfx_order_backtrack_day` | `data/domains/repayment/tables/订单日快照表.md` | 每日 T+1 | 高 | 否 |
| 当前逾期本金合计 | `dp_fk_mart.dsv_repayment_daily` | `data/domains/repayment/tables/dsv_repayment_daily.md` | `f_p_date` | `dp_fk_mart.fkfx_order_backtrack_day` | `data/domains/repayment/tables/订单日快照表.md` | 每日 T+1 | 高 | 否 |

## 二、预计算表详情

### `dp_fk_mart.dsv_order_daily`（订单日汇总表）

| 项 | 内容 |
|---|---|
| 粒度 | `fdate`（日期） |
| 覆盖指标 | 订单数、成功订单数、成交总金额、首付金额、优惠金额 |
| 覆盖维度 | `forder_type`、`fsale_type`、`fbusiness_department_id` 等 |
| 刷新频率 | 每日 T+1 |
| 来源明细表 | `dp_fk_mart.fkfx_order_detail` |
| 字段单位 | 与独立 Evidence 文件一致；当前按 `trade_amount`/`discount_amount`/`reduce_amount` 使用“分”，禁止沿用明细表字段名直接猜测 |
| 规则状态 | `rule.order_trade_success`、`rule.exclude_test_order` 已固化 |
| 二次聚合 | 不允许对底层业务字段重算；应优先聚合预计算指标列 |

### `dp_fk_mart.dsv_repayment_daily`（还款日汇总表）

| 项 | 内容 |
|---|---|
| 粒度 | `f_p_date`（日快照） |
| 覆盖指标 | 当前逾期订单数、当前逾期本金合计、最大逾期天数 |
| 覆盖维度 | `forder_type`、`frepay_type` 等 |
| 刷新频率 | 每日 T+1 |
| 来源明细表 | `dp_fk_mart.fkfx_order_backtrack_day` |

## 三、降级规则

当预计算表不满足查询条件时，按以下顺序降级：

```
优先级排序：
1. 预计算表（如果覆盖查询时间、粒度、指标、维度、规则、字段，且 Evidence 存在）
   ↓ 不满足
2. 通用明细表（如 dp_fk_mart.fkfx_order_detail，general_order，priority=100）
   ↓ 不满足
3. 场景明细表（如 dp_jckx_mart.jsjq_wide_order_id，jsjq_order，priority=75）
```

**降级触发条件**：
- 预计算表 Evidence 文件缺失
- 预计算表字段单位未独立声明或无法确认
- 查询维度不在预计算表覆盖范围内（如预计算表没有 `fscene_tag`，但查询需要按场景分组）
- 查询时间范围超出预计算表最新分区
- 需要明细级字段（如 `forder_id` 级别追溯）
- 规则未固化且预计算表缺少规则所需字段

## 四、使用示例

**示例 1：查询昨日成交总金额**

```sql
-- 预计算表优先（时间/粒度/指标/维度/规则/字段全部覆盖）
SELECT SUM(trade_amount) AS total_trade_amount
FROM dp_fk_mart.dsv_order_daily
WHERE fdate = DATE_SUB(CURRENT_DATE(), 1)
```

**示例 2：按场景标签统计昨日成交总金额**

```sql
-- 降级到明细表（预计算表无 fscene_tag 维度）
SELECT fscene_tag, SUM(ftotal_amount) AS total_trade_amount
FROM dp_fk_mart.fkfx_order_detail
WHERE faccount_date = DATE_SUB(CURRENT_DATE(), 1)
  AND forder_state >= 360
  AND fis_test_order = 0
GROUP BY fscene_tag
```

## 五、待补充

| 序号 | 预计算表 | 缺失原因 | 优先级 |
|---|---|---|---|
| 1 | 会员费日汇总 | 尚未建立 | P1 |
| 2 | 超市卡日汇总 | 尚未建立 | P1 |
| 3 | 用户风险分层日汇总 | 尚未建立 | P2 |

## 六、运行时检查清单

Agent 命中预计算表后，必须逐项检查：

1. 时间覆盖
2. 粒度覆盖
3. 指标覆盖
4. 维度覆盖
5. 规则覆盖
6. 字段覆盖
7. Evidence 文件存在
8. 字段单位独立可确认

只要任一关键项失败，就降级到来源明细表。
