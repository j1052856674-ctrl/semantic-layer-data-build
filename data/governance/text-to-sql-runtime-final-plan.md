---
title: Text-to-SQL Runtime 最终方案
status: final_recommended
owner: codex
created: 2026-06-26
updated: 2026-06-26
review_report: memory-hub/reviews/review-20260626-text-to-sql-runtime-plan.md
related_files:
  - data/governance/runtime-scope-contract.md
  - data/mappings/precomputed-metrics.md
  - data/mappings/rule-to-sql.md
  - data/governance/pending-decisions.md
---

# Text-to-SQL Runtime 最终方案

## 1. 方案定位

本方案是当前项目问数 Agent 的 Runtime 执行契约建议稿，目标是把“自然语言 -> SQL”的链路从流程说明升级为可执行、可审计、可降级、可治理的运行时协议。

本方案不推翻现有 v2.5 之后的 Registry / Runtime Scope / Evidence / Mapping 体系，而是在现有基础上补齐四类缺口：

1. 预计算表适用性判定。
2. 规则状态结构化表达。
3. SQL 输出前静态审计。
4. 反馈归因到治理闭环。

## 2. 核心结论

推荐采用本方案，但必须同时接受以下三条 P0 强制纪律：

1. 预计算表不能只存在于示例流程中，必须进入正式 Runtime Contract 或其编译源。
2. 预计算表没有独立 Evidence 文件时，必须降级到来源明细表，禁止猜测结构。
3. 预计算路径的字段单位必须独立声明，禁止直接继承明细表单位。

当前项目的关键现实约束如下：

1. `data/mappings/precomputed-metrics.md` 已声明 `dp_fk_mart.dsv_order_daily`。
2. `data/governance/runtime-scope-contract.md` 的正式 Profile 表当前未列出 `dsv_order_daily`，但运行示例中已把它视为预计算优先候选。
3. `data/domains/order/tables/dsv_order_daily.md` 已补为 Runtime 最小 Evidence，但字段集合仍是最小集，不等于完整字段字典。
4. `data/domains/order/tables/订单宽表.md` 已明确 `ftotal_amount` 为“分”。

因此，final 方案必须把“契约分叉 + Evidence 缺失 + 单位未闭环”作为显式风险，而不是默认已解决。

## 3. 权威分层

### 3.1 语义与路由

- `data/semantic-registry/*.jsonl`
- `data/governance/runtime-scope-contract.md`

负责：实体、指标、规则、场景、候选表、运行时边界。

### 3.2 物理元数据

- `data/domains/*/tables/*.md`

负责：分区字段、业务日期字段、字段单位、预计算表字段、覆盖维度、刷新周期。

### 3.3 规则与预计算映射

- `data/mappings/rule-to-sql.md`
- `data/mappings/precomputed-metrics.md`

负责：规则 SQL 翻译、预计算覆盖与降级线索。

### 3.4 待确认口径

- `data/governance/pending-decisions.md`

负责：待复核或已确认的跨层口径决策。

## 4. 总体流程

```text
Step 0  问题标准化
Step 1  Runtime Scope 路由
Step 2  物理元数据读取 + 预计算覆盖判定
Step 3  SQL 构建
Step 3.5 SQL 静态审计
Step 4  结果封装
Step 5  反馈归因与治理闭环（外围）
```

## 5. Step 0 问题标准化

### 5.1 输出要求

不得只输出一个总置信度，必须拆成以下维度：

```json
{
  "intent": "metric_query",
  "business_entity": "ont.entity.order",
  "metrics": ["metric.order_success_count", "metric.total_amount"],
  "scenario_profile": "general_order",
  "time_range": "yesterday",
  "filters": [],
  "dimensions": [],
  "confidence": {
    "entity": 0.95,
    "metric": 0.92,
    "scenario": 0.82,
    "time": 1.0
  },
  "defaulted": {
    "time_range": false
  },
  "ambiguities": [],
  "clarification_level": 0
}
```

### 5.2 澄清纪律

1. 实体低置信：问业务对象。
2. 指标低置信：问目标指标。
3. 场景冲突：优先问通用订单/会员订单/超市卡订单等业务场景。
4. 时间缺失时，不能一律默认昨天，必须先判定时间语义类型。

### 5.3 时间语义类型

运行时必须先判断当前问题和目标表属于哪一类时间语义：

1. `explicit_time`
   用户明确给了时间范围，如“昨天”“本月”“2026-06-01”。
2. `latest_snapshot`
   用户问的是快照/画像/状态类问题，且未给时间，默认取“最新可用快照”。
   典型场景：用户画像、风险等级、会员状态。
3. `default_yesterday`
   用户问的是日级经营指标，且未给时间，默认昨天。
   典型场景：昨日订单数、成交金额、逾期订单数。
4. `no_time_filter`
   目标表本身没有时间字段，或问题查询的是无时间维主数据/宽表属性，不应强行加时间过滤。

### 5.4 时间缺失处理纪律

1. 指标类问题不能自动一律走 `default_yesterday`，必须结合目标表类型判断。
2. 快照类表若存在 `f_p_date` 或等价快照日期，且用户未给时间，默认走 `latest_snapshot`。
3. 非分区、无时间字段表，允许 `no_time_filter`，但结果中必须明确说明“该表无显式时间过滤”。
4. 若问题语义必须依赖时间、而表也存在多个时间候选字段且无法判定，应进入澄清，而不是硬猜。

## 6. Step 1 Runtime Scope 路由

### 6.1 目标

在 Runtime 阶段把语义意图收敛到正确场景、候选表、指标字段和规则集合。

### 6.2 强制约束

1. 候选表排序必须先看 `scenario_profile`，再看关键词、排除词和 `runtime_priority`。
2. Rule 召回必须满足“适用表”或“适用指标”之一，且业务场景一致。
3. 指标解析必须尊重 `primary_table + grain + value_field + required_rules`。
4. 共享父节点不能作为召回全部规则的理由。

### 6.3 当前必须修正的契约点

若继续将 `dsv_order_daily` 作为预计算优先候选，则必须在正式 Contract 或其编译源中显式登记下列字段：

- `table_type: precomputed`
- `scenario_profile: general_order`
- `runtime_priority`
- `coverage_grain`
- `covered_metrics`
- `covered_dimensions`
- `materialized_rules`
- `residual_rules`
- `evidence_file`

若这些字段未登记，运行时不得把它视为正式首选候选。

## 7. Step 2 物理元数据读取与预计算覆盖判定

### 7.1 判定矩阵

预计算表命中后，必须依次检查六项：

1. 时间覆盖。
2. 粒度覆盖。
3. 指标覆盖。
4. 维度覆盖。
5. 规则覆盖。
6. 字段覆盖。

六项全部满足，才可走预计算路径。

### 7.2 P0 强制纪律

1. **预计算表无独立 Evidence 文件 -> 强制降级**。
2. **预计算表字段单位未独立声明 -> 允许读取但必须标记高风险；默认推荐降级**。
3. **预计算表若需补规则，而规则所需字段不存在 -> 强制降级**。

### 7.3 Rule State 模型

每条规则在最终表上的状态必须结构化：

```json
{
  "rule_id": "rule.exclude_test_order",
  "status": "materialized",
  "sql_clause": null,
  "decision_id": "decision.order.exclude_test_order"
}
```

允许值：

- `materialized`
- `required`
- `not_applicable`
- `pending_decision`
- `missing_required_field`

### 7.4 字段与单位校验

生成 SQL 前必须确认：

1. SELECT 字段存在。
2. WHERE 字段存在。
3. 时间字段存在。
4. GROUP BY 字段存在。
5. 单位已确认，或显式标记待确认。
6. 二次聚合是否被允许。

## 8. Step 3 SQL 构建

### 8.1 构建纪律

1. `materialized` 规则不得重复进 WHERE。
2. `required` 规则必须落为 WHERE。
3. `pending_decision` 规则默认只入风险提示，不直接硬编码到 WHERE，除非 Contract 明确允许候选执行。
4. 非分区表禁止使用虚构分区字段。
5. 粒度不匹配时禁止二次聚合。

### 8.2 预计算 SQL 特别规则

1. 若预计算表已存指标列，优先 `SUM(metric_column)`。
2. 若预计算表仍是明细粒度，才允许 `COUNT(DISTINCT id)` / `SUM(value_field)`。
3. 是否允许二次聚合必须来自 `precomputed-metrics.md` 或预计算表 Evidence。

## 9. Step 3.5 SQL 静态审计

SQL 输出前必须做最小必要静态审计。

### 9.1 硬阻断

出现以下任一情况时，终止生成：

1. 时间字段缺失。
2. SELECT 字段不存在。
3. 规则字段不存在。
4. 非分区表误用分区字段。
5. 预计算路径 Evidence 缺失。

### 9.2 警告项

以下情况可生成，但必须带风险提示：

1. 默认补时间。
2. 单位待确认。
3. pending Decision 命中。
4. 预计算表最新分区接近边界。
5. 使用 `latest_snapshot` 或 `no_time_filter`，需在结果中显式解释时间依据。

## 10. Step 4 结果封装

最终输出必须包含：

1. 检索过程摘要。
2. 最终 SQL。
3. 风险提示。
4. `query_hash`。
5. `sql_hash`。
6. 时间依据说明。

时间依据说明至少要落入以下四种之一：

1. `用户指定时间范围`：例如“查询 2026-06-25”。
2. `默认昨天`：例如“用户未指定时间，本次按日级经营指标默认昨天”。
3. `最新快照`：例如“用户未指定时间，本次按最新可用用户画像快照查询”。
4. `无时间过滤`：例如“目标表无显式时间字段，本次未附加时间条件”。

推荐支持两种视图：

1. 用户版：只显示命中场景、最终选表、核心规则、风险提示。
2. 调试版：显示候选表、Rule State、Decision ID、读取文件、降级链路、审计结果。

## 11. Step 5 反馈归因与治理闭环

### 11.1 归因枚举

- `intent_parse_error`
- `scenario_routing_error`
- `metric_mapping_error`
- `evidence_metadata_error`
- `rule_translation_error`
- `precomputed_coverage_error`
- `sql_generation_error`
- `data_freshness_error`

### 11.2 回流规则

1. 元数据问题 -> 回写 Evidence 或登记修复队列。
2. 规则冲突 -> 升级到 `pending-decisions.md`。
3. 路由错误 -> 修订 `runtime-scope-contract.md`。
4. 预计算覆盖错误 -> 修订 `precomputed-metrics.md`。
5. 重复问题 -> 沉淀到 `memory-hub/lessons/`。

## 12. 当前项目的落地建议

### P0

1. 在正式 Runtime Contract 或其编译源中补入 `dsv_order_daily` 的正式候选描述。
2. 补 `data/domains/order/tables/dsv_order_daily.md`，明确：
   - 粒度
   - 分区字段
   - 业务日期字段
   - 覆盖指标
   - 覆盖维度
   - 字段单位
   - 是否允许二次聚合
   - 已固化规则和残余规则
3. 在 `precomputed-metrics.md` 中把“覆盖时间和粒度”扩展为“覆盖时间、粒度、指标、维度、规则、字段”六项检查。

### P1

1. 为 Runtime 输出补 `rule_states` 结构。
2. 为 Step 0 补多维度置信度结构。
3. 为 SQL 生成补静态审计器。
4. 为反馈闭环补归因枚举和治理回流。

## 13. 推荐实施顺序

1. 先修契约分叉。
2. 再补预计算表 Evidence。
3. 再实现覆盖判定与 Rule State。
4. 再补静态审计。
5. 最后接反馈归因闭环。

## 14. 最终推荐

推荐采用本方案作为当前项目的问数 Runtime 最终方案基础稿，但有一个很明确的前提：

在 `dsv_order_daily` 的正式契约与 Evidence 补齐之前，运行时虽然可以保留“预计算优先”的设计目标，但执行上必须把“Evidence 缺失即降级”当作硬门禁，而不能把示例链路当成已落地事实。
