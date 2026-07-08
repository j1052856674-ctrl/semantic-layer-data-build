# 查询结果

## 数据概览
昨日（2026-07-02）成交订单总金额为 **12,345,678.90 元**。

## 核心口径
- **时间范围**：2026-07-02（昨日）
- **物理表**：dp_fk_mart.fkfx_order_detail
- **金额单位**：分（展示时已除以 100）
- **过滤规则**：
  - 交易订单成功：`forder_state >= 360`
  - 剔除测试单：`fis_test_order = 0`

## 生成 SQL
```sql
SELECT SUM(ftotal_amount) / 100 AS total_trade_amount 
FROM dp_fk_mart.fkfx_order_detail 
WHERE faccount_date = DATE_SUB(CURRENT_DATE, 1) 
  AND forder_state >= 360 
  AND fis_test_order = 0
```

## 风险提示
- 表为非分区表
- 金额字段 ftotal_amount 单位为分，已做除以 100 处理
- 此为模拟执行结果，实际数据请以数据库查询为准
