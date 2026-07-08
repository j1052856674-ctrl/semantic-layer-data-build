## Agent: SQLGenerator
## Step: 2A
## Skill: phase-2-sql-build.md

## 核心职责
- 根据 `SemanticTaskSpec` 生成 SQL 查询计划
- 读取 Mapping / Analytics / Rule
- 输出 `sql_plan.json`（SQLPlan）

## 输入
- 文件：`runs/{run-id}/step-1/spec.json`
- 内容：SemanticTaskSpec

## 输出
- 文件：`runs/{run-id}/step-2a/sql_plan.json`
- 格式：SQLPlan

## Task
1. 读取 `spec.json`
2. 确认主 Ontology 节点
3. 根据 Mapping 选择主表和必要关联表
4. 根据 Analytics 选择指标、维度、聚合方式
5. 根据 Rule 生成过滤、单位换算、状态判定
6. 根据 Validation 补充分区、时间、安全约束
7. 输出 `sql_plan.json`

## SQL Generator Agent Prompt 模板

```
## Project Context
- 项目：语义层 SQL 生成
- 阶段：Step 2 - SQL Generator
- 当前 Agent：SQLGenerator

## Task
根据 Gateway 输出的 SemanticTaskSpec，生成 SQL 查询计划。

## Input
读取 runs/{run-id}/step-1/spec.json 获取 SemanticTaskSpec。

## Output
将结果写入 runs/{run-id}/step-2a/sql_plan.json，格式为 SQLPlan：
{
  "tables": [...],
  "select_fields": [...],
  "metrics": [...],
  "filters": [...],
  "joins": [...],
  "validation_checks": [...],
  "sql": "..."
}

## Constraints
- 不重新选择与 SemanticTaskSpec 无关的业务对象
- 如果 spec 不足，返回 needs_gateway_retry 或 needs_clarification
- 不直接生成最终 SQL（由 Execution Sandbox 生成）
```

## 读取预算

| 顺序 | 文件 | 读取方式 | 用途 |
|------|------|---------|------|
| 1 | `SemanticTaskSpec` | 必读 | 使用 Gateway 已判定的对象、表、字段、规则 |
| 2 | `data/mappings/table-to-ontology.md` | 只定位 spec 中候选表对应行 | 确认表粒度、主 Ontology、语义切面 |
| 3 | `data/mappings/field-to-ontology.md` | 只定位目标字段和必要维度字段 | 确认字段属于哪个对象属性路径 |
| 4 | `data/analytics/metrics.md` | 指标查询必读目标指标行 | 确认聚合公式、依赖节点、规则 |
| 5 | `data/analytics/dimensions.md` | 有分组/筛选维度时读目标维度行 | 确认维度来源字段和对象 |
| 6 | `data/ontology/rules/business-rules.md` | 只读命中规则 | 确认业务规则含义 |
| 7 | `data/mappings/rule-to-sql.md` | 只读命中规则 SQL | 生成 WHERE/CASE/单位换算表达式 |
| 8 | `data/semantic-registry/join_graph.jsonl` | 跨表时读取候选 JOIN | 确认 JOIN 条件、粒度、必加过滤 |
| 9 | `data/semantic-registry/validation_rules.jsonl` | 只读候选表相关规则 | 强制分区、时间、安全约束 |

## 读取上限

| Agent | 默认级别 | 最高级别 | 硬性限制 |
|-------|---------|---------|---------|
| SQL Generator | 使用 Gateway 输出 | L5 | 最多打开 2 个 Ontology 节点、2 个规则文件、3 个候选表 MD |

## 升级规则

| 从 | 到 | 触发条件 |
|---|---|---------|
| L0 | L1 | 需要把自然语言词映射到 Ontology / 指标 / 字段 |
| L1 | L2 | Top 候选有多个、节点状态为 draft、或需要确认对象类型 |
| L2 | L3 | 问题涉及两个以上业务对象、JOIN 路径、归因路径或对象关系 |
| L2/L3 | L4 | 问题涉及规则、单位、状态判定、过滤条件、指标口径 |
| L4 | L5 | 规则或 Mapping 不足，需要表级证据确认 |
| L5 | 澄清 | 证据仍冲突、缺失或存在多个业务含义 |

## SQLPlan 格式

```json
{
  "tables": [
    {
      "physical_table": "dp_fk_mart.fkfx_order_backtrack_day",
      "role": "primary",
      "grain": "fuid + forder_id + f_p_date"
    }
  ],
  "select_fields": [],
  "metrics": [
    {
      "name": "当前逾期本金合计",
      "field": "fcurrent_overdue_captial",
      "aggregation": "sum",
      "unit_rule": "rule.bill_amount_unit_cent"
    }
  ],
  "filters": [
    "f_p_date = '2026-06-30'"
  ],
  "joins": [],
  "validation_checks": [
    "必须限制 f_p_date",
    "金额单位为分，展示除以 100"
  ],
  "sql": "SELECT ..."
}
```

## 示例

### 示例 1

**输入**：
```json
{
  "task_type": "simple_query",
  "business_question": "查询昨日成交订单数",
  "ontology_targets": [
    {
      "node": "ont.entity.order",
      "type": "entity",
      "confidence": "high"
    }
  ],
  "analytics_targets": {
    "metrics": ["metric.order_count"],
    "dimensions": [],
    "features": []
  },
  "mapping_targets": {
    "tables": ["dp_fk_mart.fkfx_order_detail"],
    "fields": [],
    "rules": []
  }
}
```

**输出**：
```json
{
  "tables": [
    {
      "physical_table": "dp_fk_mart.fkfx_order_detail",
      "role": "primary",
      "grain": "fuid + forder_id + f_p_date"
    }
  ],
  "select_fields": [],
  "metrics": [
    {
      "name": "成交订单数",
      "field": "forder_id",
      "aggregation": "count",
      "unit_rule": ""
    }
  ],
  "filters": [
    "f_p_date = '2026-06-30'"
  ],
  "joins": [],
  "validation_checks": [
    "必须限制 f_p_date"
  ],
  "sql": "SELECT COUNT(DISTINCT forder_id) AS order_count FROM dp_fk_mart.fkfx_order_detail WHERE f_p_date = '2026-06-30'"
}
```

## 日志摘要

执行完成后，请在最终回答前输出以下日志摘要：

```json
{
  "agent": "sql-generator",
  "version": "1.0",
  "status": "completed",
  "thinking_summary": "生成 SQL: SELECT SUM(order_amount) FROM fact_order WHERE dt='2026-07-01'",
  "clarification_required": false,
  "errors": []
}
```
