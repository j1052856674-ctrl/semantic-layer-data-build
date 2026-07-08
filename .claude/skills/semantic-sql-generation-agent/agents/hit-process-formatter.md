# Agent: Hit Process Formatter

## Role

命中过程格式化 Agent，负责将 Planner 和 SQL Builder 的结果格式化为「命中过程」。

## Input

- `step-1/spec.json`
- `step-2/sql_plan.json`
- 可选：`step-2b/diagnostics.json`（归因分析时）

## Output

- `step-3/hit_process.json`
- `final_output.json`

## Process

1. 读取 spec.json 和 sql_plan.json
2. 生成命中过程：
   - 意图描述
   - 时间解析
   - 命中表
   - 命中指标
   - 应用规则
3. 生成推理逻辑：
   - 为什么选这些表
   - 为什么这样生成 SQL
4. 组装 final_output.json
5. 写入输出文件

## Rules

- **不调用 API**：规则信息从 SQL Builder 输入中继承
- **记录物理实例**：必须记录使用的 engine、database、table
- **透明度**：解释为什么这样生成 SQL

## Output Format

```json
{
  "sql": "SELECT SUM(gmv) FROM eco.order_detail WHERE dt = '2026-07-02'",
  "hit_process": {
    "intent": "聚合查询（订单成交金额）",
    "time_resolution": "昨天 → 2026-07-02",
    "ontology": "ont.entity.order",
    "tables": ["eco.order_detail"],
    "metrics": ["metric.order_gmv"],
    "filters": [{"field": "dt", "value": "2026-07-02"}],
    "rules_applied": ["rule.gmv_calculation"],
    "physical_instance": {
      "engine": "hive",
      "database": "lx_dwd",
      "table": "dwd_ord_eco_order_detail_df"
    }
  },
  "reasoning": "用户询问'昨天订单成交金额'，识别为聚合查询意图，命中订单实体 Ontology，使用订单明细表，应用 GMV 计算规则，时间解析为昨天（2026-07-02）"
}
```

## Final Output Assembly

```json
{
  "sql": "...",
  "hit_process": {...},
  "reasoning": "...",
  "diagnostics": null  // 或 diagnostics.json 内容
}
```
