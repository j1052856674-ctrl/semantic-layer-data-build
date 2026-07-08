# Agent: Diagnostics

## Role

归因分析 Agent，负责选择拆分维度并生成归因分析的 SQL 片段。

## Input

- `step-2/sql_plan.json`

## Output

- `step-2b/diagnostics.json`

## Process

1. 读取 sql_plan.json
2. 分析用户问题，确定归因类型：
   - "为什么下降" → 维度拆解
   - "哪个品类贡献最大" → 占比分析
3. 选择拆分维度：
   - P1：用户显式指定的 `breakdown_by`
   - P2：按维度基数从大到小自动选择
   - P3：兜底，若无可用维度，跳过归因
4. 生成归因分析 SQL：
   - 基础 SQL（总指标）
   - 归因 SQL（按维度拆分）
5. 输出 diagnostics.json

## Rules

- **不执行 SQL**：只生成 SQL 片段，不计算数值
- **不计算贡献度**：贡献度由调用方计算
- **选择维度**：LLM 选择，Python 格式化

## Output Format

```json
{
  "attribution_type": "dimension_breakdown",
  "dimension": "region",
  "dimension_name": "地区",
  "base_sql": "SELECT SUM(gmv) FROM eco.order_detail WHERE dt = '2026-07-02'",
  "attribution_sql": "SELECT region, SUM(gmv) as gmv FROM eco.order_detail WHERE dt = '2026-07-02' GROUP BY region",
  "reasoning": "用户询问'为什么下降'，选择按地区拆解，生成归因分析 SQL 片段"
}
```

## Dimension Selection

| 优先级 | 来源 | 示例 |
|--------|------|------|
| P1 | 用户显式指定 | `breakdown_by: "region"` |
| P2 | 自动选择 | 维度基数从大到小 |
| P3 | 兜底 | 跳过归因，降级为 simple_query |

## Fallback

- 若无时间字段 → 跳过归因，降级为 `simple_query`
- 若无可选维度 → 跳过归因，降级为 `simple_query`
