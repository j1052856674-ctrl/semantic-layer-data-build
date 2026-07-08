# DataAgent 运行时交互规则

> 版本: v3.2
> 最后更新: 2026-07-02
> 适用范围: DataAgent 问数、Text-to-SQL、归因诊断、报告生成
> 依赖资产: `data/semantic-registry/`, `data/ontology/`, `data/mappings/`, `data/analytics/`, `data/domains/`
> 架构: Agent-Driven（Prompt 驱动，文件传递状态）

## 一、核心原则

DataAgent 运行时不直接把 `data/domains` 当主知识库阅读。

标准顺序是：

```text
用户问题
  -> ContextBuilder 补全上下文
  -> Gateway 查 Registry 并读取必要 Ontology
  -> Gateway 结合 Mapping / Analytics 判定可执行性和分支
  -> SQL Generator 或 Attribution Agent 生成查询计划
  -> 执行沙箱
  -> Viz / Report 输出
  -> 必要时回读 domains 作为证据兜底
```

各层职责：

| 层 | 运行时角色 | 读取优先级 |
|---|---|---|
| `data/semantic-registry/` | 机器检索入口，负责召回候选节点、表、字段、指标、规则 | 第一优先级 |
| `data/ontology/` | 业务世界模型，负责判断用户问的对象类型和关系 | 第二优先级 |
| `data/mappings/` | 表/字段/规则落地层，负责把 Ontology 转成物理查询上下文 | 第三优先级 |
| `data/analytics/` | 指标、维度、特征、衍生视图定义 | 第三优先级 |
| `data/domains/` | 表级证据层，负责字段原始说明、SQL 示例、补充口径校验 | 兜底读取 |

禁止事项：

- 禁止运行时默认全量读取 `data/domains/*/tables/*.md`。
- 禁止绕过 Ontology，直接由表名或字段名决定 SQL。
- 禁止把指标、维度、特征当成 Ontology 节点。
- 禁止把 JOIN 条件当成 Ontology 关系。
- 禁止在 Mapping / Analytics 缺少定义时凭字段名编造口径。

## 二、Agent 总览

> **Agent-Driven 架构**：每个 Agent 是一个 Prompt，通过文件传递状态。
> Orchestrator 负责任务分发，子 Agent 负责具体执行。
> 详见 `skills/semantic-sql-generation/orchestrator.md` 和 `docs/agent-driven-architecture-v3.2.md`。

| Agent                | 主要职责                              | 主要输入                                    | 主要输出                             | 是否读 Ontology | Skill 文件 |
| -------------------- | --------------------------------- | --------------------------------------- | -------------------------------- | ------------ | ---------- |
| ContextBuilder Agent | 多轮上下文补全、时间补全、指代消解                 | 用户原始问题、会话历史                             | `RefinedQuery`                   | L0-L1        | `phase-0-context-build.md` |
| Gateway Agent        | 意图识别、Ontology 路由、可执行性判断、安全初筛、分支选择 | `RefinedQuery`、Registry 召回结果            | `SemanticTaskSpec`               | 重点           | `phase-1-gateway.md` |
| SQL Generator Agent  | 生成 SQL 查询计划和 SQL                  | `SemanticTaskSpec`、Mapping、Analytics、规则 | `SQLPlan`、`SQL`                  | L1-L5        | `phase-2-sql-build.md` |
| Attribution Agent    | 归因任务编排、多维下钻、贡献度计算                 | `SemanticTaskSpec`、指标/维度候选、业务事件         | `AttributionPlan`、`SQLList`、诊断结论 | 重点           | `phase-2-attribution.md` |
| Viz Generator Agent  | 根据结果集生成图表配置                       | 查询结果、图表模板                               | `VizSpec`、图表产物                   | 基本不读         |
| Report Agent         | 输出简答或深度报告，解释口径和风险                 | 查询结果、图表、语义上下文                           | `Answer` 或 `Report`              | L0-L5        |

## 三、统一数据契约

### 3.1 RefinedQuery

由 ContextBuilder 输出。

```json
{
  "original_query": "用户原始问题",
  "rewritten_query": "补全指代、时间和上下文后的问题",
  "time_context": {
    "explicit_time": "用户明确时间",
    "resolved_time_range": "标准时间范围",
    "needs_time_clarification": false
  },
  "conversation_refs": [
    {
      "phrase": "它/这个指标/那张表",
      "resolved_to": "上文实体或指标"
    }
  ],
  "business_terms": ["逾期", "业务线", "订单"],
  "candidate_intent": "simple_query | diagnostic_query | unclear | non_data"
}
```

### 3.2 SemanticTaskSpec

由 Gateway 输出，是后续 Agent 的核心输入。

```json
{
  "task_type": "simple_query | compound_query | diagnostic_query | report_query | clarification",
  "business_question": "标准业务问题",
  "ontology_targets": [
    {
      "node": "ont.state.order_repayment_snapshot",
      "type": "State",
      "confidence": "high",
      "reason": "命中逾期、还款、剩余本金关键词"
    }
  ],
  "analytics_targets": {
    "metrics": ["metric.current_overdue_capital_sum"],
    "dimensions": ["dimension.business_line"],
    "features": []
  },
  "mapping_targets": {
    "tables": ["dp_fk_mart.fkfx_order_backtrack_day"],
    "fields": ["fcurrent_overdue_captial", "f_p_date"],
    "rules": ["rule.bill_amount_unit_cent"]
  },
  "constraints": {
    "time_required": true,
    "partition_required": true,
    "pii_policy": "mask_or_aggregate",
    "security_level": "normal"
  },
  "evidence_policy": {
    "domains_read_required": false,
    "reason": ""
  },
  "clarification": {
    "required": false,
    "questions": []
  }
}
```

### 3.3 SQLPlan

由 SQL Generator 输出。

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
  "metrics": [],
  "filters": [],
  "joins": [],
  "validation_checks": [
    "必须限制 f_p_date",
    "金额单位为分，展示除以 100"
  ],
  "sql": "SELECT ..."
}
```

### 3.4 AttributionPlan

由 Attribution Agent 输出。

```json
{
  "target_metric": "metric.current_overdue_capital_sum",
  "base_period": "对照期",
  "current_period": "分析期",
  "candidate_dimensions": ["business_line", "product", "risk_level"],
  "depth": 1,
  "sql_list": [],
  "checkpoint_policy": {
    "trigger_depth": 3,
    "trigger_when_cost_high": true
  }
}
```

## 四、端到端工作流程

### Step 0: 资产初始化

系统启动或语义资产更新后，加载机器索引：

| 文件 | 用途 |
|---|---|
| `data/semantic-registry/routing_index.jsonl` | 自然语言关键词到 Ontology / 字段 / 指标的路由 |
| `data/semantic-registry/ontology_nodes.jsonl` | Ontology 节点索引 |
| `data/semantic-registry/ontology_edges.jsonl` | Ontology 关系索引 |
| `data/semantic-registry/table_index.jsonl` | 表索引 |
| `data/semantic-registry/field_index.jsonl` | 字段索引 |
| `data/semantic-registry/metric_index.jsonl` | 指标索引 |
| `data/semantic-registry/rule_index.jsonl` | 规则索引 |
| `data/semantic-registry/validation_rules.jsonl` | 查询保护规则 |
| `data/semantic-registry/join_graph.jsonl` | 可用 JOIN 关系 |

初始化只加载 Registry，不加载 `domains` 全量 MD。

初始化读取链路：

1. 读取 `data/semantic-registry/manifest.json`，确认索引生成时间、来源目录和各 JSONL 记录数。
2. 如果 `manifest.json` 缺失、记录数为 0、或生成时间早于最近一次语义资产更新，则阻断运行时查询，要求先执行 `python tools/build_semantic_registry.py --root .`。
3. 加载以下小索引到内存倒排结构：`routing_index.jsonl`、`ontology_nodes.jsonl`、`metric_index.jsonl`、`table_index.jsonl`。
4. 对大索引采用按需检索，不默认全量塞进 LLM 上下文：`field_index.jsonl` 只返回 Top 10 字段候选；`rule_index.jsonl` 只在命中指标、规则词或 SQL 生成阶段读取；`join_graph.jsonl` 只在跨表或维度不在主表时读取；`validation_rules.jsonl` 只在选定候选表后读取对应规则。

初始化输出：

```json
{
  "registry_status": "ready",
  "generated_at": "manifest.generated_at",
  "record_counts": {
    "ontology_nodes": 20,
    "tables": 12,
    "fields": 736,
    "metrics": 12,
    "join_edges": 8
  }
}
```

### Step 1: ContextBuilder 处理用户问题

输入：

- 用户当前问题
- 会话历史
- 已执行过的指标、表、时间范围

工作：

1. 判断是否为数据分析问题。
2. 消解指代，如“这个指标”“上面那个订单”“它”。
3. 补全时间表达，如“昨天”“本月”“最近 7 天”。
4. 抽取业务词，如订单、逾期、会员、投诉、催收。
5. 输出 `RefinedQuery`。

文件读取链路：

| 顺序 | 文件 | 读取方式 | 用途 | 输出字段 |
|---|---|---|---|---|
| 1 | 会话缓存 / 历史上下文 | 读取最近 N 轮，不读语义层文件 | 解决“它、这个指标、刚才那张表” | `conversation_refs` |
| 2 | `routing_index.jsonl` | 仅检索业务词 Top 5 | 判断是否像数据问题，抽取候选业务词 | `business_terms` |
| 3 | `ontology_nodes.jsonl` | 只读候选节点摘要，不打开 MD | 当词语可能是对象时确认类型 | `candidate_objects` |

禁止读取：

- 不打开 `data/ontology/*.md` 正文。
- 不打开 `data/mappings/*.md`。
- 不打开 `data/domains/*`。

示例：

```text
用户: 昨天这个指标按业务线看
历史: 上一轮指标 = 当前逾期本金
ContextBuilder 读取:
  - 会话缓存: 当前逾期本金
  - routing_index: 业务线、逾期本金
输出 rewritten_query:
  昨天当前逾期本金按业务线分组查询
```

Ontology 阅读规则：

| 情况              | 是否读 Ontology                  | 阅读程度                                     |
| --------------- | ----------------------------- | ---------------------------------------- |
| 只是补全时间、代词、会话上下文 | 不读                            | 无                                        |
| 用户问题中出现多个可能业务对象 | 少量读 Registry 的 ontology alias | 只读 `routing_index` / `ontology_nodes` 摘要 |
| 上文对象需要确认类型      | 少量读                           | 只确认节点名称和类型，不打开完整 MD                      |

ContextBuilder 不读取 `domains`。

输出：

- `RefinedQuery`
- 如果问题无关或无法补全，输出澄清问题。

### Step 2: Gateway 语义路由与分支

输入：

- `RefinedQuery`
- Registry 召回结果

工作：

1. 识别业务意图：简单查询、复合查询、归因诊断、报告型问题、无关问题。
2. 从 `routing_index` 命中候选 Ontology 节点。
3. 从 `ontology_nodes` / `ontology_edges` 判断对象类型和关系。
4. 从 `metric_index` / `field_index` / `table_index` 找到候选指标、字段、表。
5. 从 `validation_rules` 找到分区、单位、PII、安全约束。
6. 判断是否需要澄清。
7. 选择分支：SQL Generator 或 Attribution Agent。
8. 输出 `SemanticTaskSpec`。

文件读取链路：

| 顺序  | 文件                                | 读取方式                                      | 用途                                             | 进入下一步条件                      |
| --- | --------------------------------- | ----------------------------------------- | ---------------------------------------------- | ---------------------------- |
| 1   | `routing_index.jsonl`             | 关键词精确匹配优先，再别名模糊匹配；Top 5                   | 从自然语言路由到 ontology/table/field 候选               | 至少命中 1 个候选，或进入澄清             |
| 2   | `ontology_nodes.jsonl`            | 读取候选节点摘要；Top 5                            | 确认候选是 Entity/State/Event/Case/Observation/Rule | 单节点高置信或多节点待消歧                |
| 3   | `metric_index.jsonl`              | 只在问题含“数、率、金额、合计、平均、最大”等分析词时读取；Top 5       | 判断是否是指标问题                                      | 命中指标则进入 analytics 路径         |
| 4   | `field_index.jsonl`               | 在目标对象/指标已知后过滤字段；Top 10                    | 找字段候选                                          | 字段可映射到表或 semantic_property   |
| 5   | `table_index.jsonl`               | 根据 ontology_node、ontology_nodes、field、metric 反查候选表；Top 5 | 找主表                                            | 有 P0/P1 表优先                  |
| 6   | `validation_rules.jsonl`          | 只读取候选表相关规则                                | 识别分区、单位、PII、安全约束                               | 必须约束写入 `constraints`         |
| 7   | `join_graph.jsonl`                | 仅当维度/指标不在同一主表时读取                          | 判断是否可跨表                                        | medium/high 可直接规划；low 需兜底或澄清 |
| 8   | `data/ontology/{type}/{node}.md`  | 仅当对象边界、草案状态或关系不清时打开；最多 2 个节点              | 确认定义、状态、边界                                     | 输出风险或澄清                      |
| 9   | `data/ontology/ontology-model.md` | 仅跨对象问题读取关系词表和关系图                          | 确认对象关系                                         | 能解释业务路径                      |

Gateway 不直接打开 `data/domains` 正文。若发现需要证据，设置：

```json
"evidence_policy": {
  "domains_read_required": true,
  "reason": "字段枚举/单位/表粒度需要证据确认"
}
```

Gateway 输出 `SemanticTaskSpec` 时必须保留命中来源：

```json
{
  "ontology_targets": [
    {
      "node": "ont.state.order_repayment_snapshot",
      "source": "data/semantic-registry/routing_index.jsonl",
      "matched_keywords": ["逾期本金", "还款"]
    }
  ],
  "mapping_targets": {
    "tables": [
      {
        "physical_table": "dp_fk_mart.fkfx_order_backtrack_day",
        "source": "data/semantic-registry/table_index.jsonl"
      }
    ]
  }
}
```

Ontology 阅读规则：

| 情况 | 阅读程度 |
|---|---|
| 单一关键词高置信命中，如“订单数” | 读 Registry 摘要即可 |
| 用户问题涉及对象边界，如“账单”和“订单还款状态” | 打开对应 Ontology 节点 MD |
| 问题涉及跨对象关系，如“用户的订单逾期” | 读取 `ontology-model.md` 中关系图和关系词表 |
| 问题涉及草案节点，如 `RepaymentBill` | 打开节点 MD，检查 `status`，必要时触发澄清 |
| 问题涉及规则，如“成功订单”“当前逾期”“金额单位” | 读取 `data/ontology/rules/business-rules.md` |

Gateway 默认不读 `domains`，但可以设置 `evidence_policy.domains_read_required = true`。

表解析规则：

1. 精确匹配优先：先用候选 `ontology_node` 匹配 `table_index.ontology_node`。
2. 父子节点展开：若精确匹配无表，或候选节点是父节点，则匹配 `table_index.ontology_nodes`。例如 `ont.case.complaint` 应展开到 `ont.case.complaint.external` 与 `ont.case.complaint.internal`。
3. 多实现表排序：同一 Ontology 节点下存在多张物理表时，优先使用 `table_index.scenario_profile`、`runtime_priority`、`include_keywords`、`exclude_keywords`、`primary_metrics` 和 `required_rules` 排序，不得把全部同节点表等权输出。
4. 指标和规则约束：若用户问题命中指标，优先使用 `metric_index.primary_table`、`grain`、`value_field`、`business_context` 和 `required_rules`；若命中规则，只能召回 `rule_index.applies_to_tables` 或 `applies_to_metrics` 与主表/指标相关的规则。
5. 场景优先级：

| 场景关键词 | 优先表 | 说明 |
|---|---|---|
| 消金、普惠、风控、通用订单、成交金额 | `dp_fk_mart.fkfx_order_detail` | 通用风控订单主入口 |
| 电商、分期、包邮 | `lx_dwd.dwd_ord_eco_order_detail_df` | 电商订单兼容入口 |
| 超市卡、礼品卡、超市金、退卡 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | 超市卡/礼品卡场景 |
| 会员、VIP、开卡、续费、会员费、退费 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | 会员订单和会员状态场景 |

当问题命中 `ont.entity.order` 但没有任何场景词时，默认优先 `runtime_priority` 最高的 `general_order` 表，并把其他 Order 实现表作为候选而非主表。当前 runtime scope 权威源为 `data/governance/runtime-scope-contract.md`，编译结果在 `data/semantic-registry/table_index.jsonl`、`metric_index.jsonl` 和 `rule_index.jsonl`。

Gateway 触发澄清的情况：

- 命中多个 Ontology 节点且置信度接近。
- 指标存在多个业务口径。
- 缺失必须时间范围或分区日期。
- 用户请求涉及草案节点，缺少来源表确认。
- 问题需要明细数据但涉及 PII 或越权字段。
- Mapping 找不到可执行表或字段。

输出：

- `SemanticTaskSpec`
- 或用户澄清问题。

### Step 3A: SQL Generator 生成查询

适用场景：

- 明细查询
- 聚合查询
- 指标查询
- 复合筛选查询
- 可用单轮 SQL 或少量 SQL 完成的问题

输入：

- `SemanticTaskSpec`
- `data/mappings/table-to-ontology.md`
- `data/mappings/field-to-ontology.md`
- `data/mappings/rule-to-sql.md`
- `data/analytics/*.md`
- Registry 命中的 validation rules

工作：

1. 确认主 Ontology 节点。
2. 根据 Mapping 选择主表和必要关联表。
3. 根据 Analytics 选择指标、维度、聚合方式。
4. 根据 Rule 生成过滤、单位换算、状态判定。
5. 根据 Validation 补充分区、时间、安全约束。
6. 输出 `SQLPlan` 和 SQL。
7. SQL 执行失败时进入一次自愈回环。

文件读取链路：

| 顺序 | 文件 | 读取方式 | 用途 | 输出到 SQLPlan |
|---|---|---|---|---|
| 1 | `SemanticTaskSpec` | 必读，不再重新发散召回 | 使用 Gateway 已判定的对象、表、字段、规则 | `semantic_context` |
| 2 | `data/mappings/table-to-ontology.md` | 只定位 spec 中候选表对应行 | 确认表粒度、主 Ontology、语义切面 | `from_tables`、`table_grain` |
| 3 | `data/mappings/field-to-ontology.md` | 只定位目标字段和必要维度字段 | 确认字段属于哪个对象属性路径 | `select_fields`、`group_by_fields` |
| 4 | `data/analytics/metrics.md` | 指标查询必读目标指标行 | 确认聚合公式、依赖节点、规则 | `metrics` |
| 5 | `data/analytics/dimensions.md` | 有分组/筛选维度时读目标维度行 | 确认维度来源字段和对象 | `dimensions` |
| 6 | `data/ontology/rules/business-rules.md` | 只读命中规则 | 确认业务规则含义 | `business_rules` |
| 7 | `data/mappings/rule-to-sql.md` | 只读命中规则 SQL | 生成 WHERE/CASE/单位换算表达式 | `rule_sql` |
| 8 | `data/semantic-registry/join_graph.jsonl` | 跨表时读取候选 JOIN | 确认 JOIN 条件、粒度、必加过滤 | `joins` |
| 9 | `data/semantic-registry/validation_rules.jsonl` | 只读候选表相关规则 | 强制分区、时间、安全约束 | `validations` |
| 10 | `data/domains/{domain}/tables/{table}.md` | 仅兜底，最多 3 张候选表 | 查字段原始含义、枚举、分区、SQL 示例 | `evidence_refs` |

SQL Generator 不能重新选择与 `SemanticTaskSpec` 无关的业务对象。若发现 spec 不足，返回 `needs_gateway_retry` 或 `needs_clarification`，而不是自行扩大检索范围。

示例 SQLPlan 片段：

```json
{
  "primary_table": "dp_fk_mart.fkfx_order_backtrack_day",
  "table_grain": "fuid + forder_id + f_p_date",
  "metric": {
    "name": "当前逾期本金合计",
    "field": "fcurrent_overdue_captial",
    "aggregation": "sum",
    "unit_rule": "rule.bill_amount_unit_cent"
  },
  "required_filters": ["f_p_date = <yesterday>"],
  "evidence_refs": [
    "data/mappings/table-to-ontology.md",
    "data/analytics/metrics.md",
    "data/semantic-registry/validation_rules.jsonl"
  ]
}
```

Ontology 阅读规则：

| 情况 | 阅读程度 |
|---|---|
| `SemanticTaskSpec` 已明确节点、表、字段、规则 | 不再打开 Ontology，使用 spec |
| SQL 生成时发现字段属于多个语义切面 | 读对应节点 MD 的属性组 |
| 需要判断 JOIN 是否符合业务关系 | 读 `ontology_edges` 和 `join_graph`，必要时读 `ontology-model.md` |
| 规则口径不明确 | 读 `business-rules.md` 和 `rule-to-sql.md` |
| 节点状态是 `draft_pending_*` | 不直接生成最终口径，返回澄清或标注风险 |

SQL Generator 触发 `domains` 兜底的情况：

- `field_index` 中字段 business meaning 不足以确认语义。
- `field-to-ontology.md` 没有覆盖目标字段。
- `table-to-ontology.md` 表粒度不清。
- `rule-to-sql.md` 没有目标规则，但表级 MD 的 SQL 示例存在相关逻辑。
- 分区字段、更新时间、单位、枚举只在表级 MD 中有说明。
- 执行失败提示字段不存在，需要核对表级字段清单。

兜底读取范围：

1. 只打开候选表对应的 `data/domains/{domain}/tables/{table}.md`。
2. 优先读取基础信息、字段语义、枚举定义、时间语义、指标口径、使用示例。
3. 不读取无关 domain。
4. 不把 `domains` 中旧的“实体”字段当作 Ontology 权威判断。

输出：

- `SQLPlan`
- SQL
- 执行结果或错误
- 自愈后仍失败时，输出失败原因和需要补充的语义资产。

### Step 3B: Attribution Agent 归因诊断

适用场景：

- “为什么上涨/下跌”
- “是什么导致变化”
- “按哪些维度拆一下”
- “哪个因素贡献最大”
- “异常原因分析”

输入：

- `SemanticTaskSpec`
- Analytics 指标和维度
- Ontology 节点关系
- Mapping 表字段
- 业务事件库

工作：

1. 确认目标指标和观察对象。
2. 确认本期、基期、时间窗口。
3. 从 Analytics 中读取候选维度。
4. 用 Ontology 关系过滤不合理下钻路径。
5. 生成 `SQLList`，例如本期、基期、多维分片。
6. 并行执行 SQL。
7. 计算贡献度。
8. 深度大于等于 3 或成本过高时触发交互中断点。
9. 输出归因结论。

文件读取链路：

| 顺序 | 文件 | 读取方式 | 用途 | 输出到 AttributionPlan |
|---|---|---|---|---|
| 1 | `SemanticTaskSpec` | 必读 | 确定目标指标、对象、时间窗口 | `target_metric`、`target_node` |
| 2 | `data/analytics/metrics.md` | 读取目标指标行 | 确认本期/基期计算口径 | `metric_formula` |
| 3 | `data/analytics/dimensions.md` | 读取目标节点可用维度；Top 10 | 生成候选下钻维度池 | `candidate_dimensions` |
| 4 | `data/analytics/features.md` | 只在用户问用户画像/风险特征时读取 | 补充特征切分 | `candidate_features` |
| 5 | `ontology_edges.jsonl` | 读取目标节点相邻边 | 过滤不合理维度路径 | `allowed_paths` |
| 6 | `data/ontology/ontology-model.md` | 仅多跳归因时读取 | 确认跨对象路径 | `diagnostic_graph` |
| 7 | `join_graph.jsonl` | 维度字段不在主表时读取 | 确认跨表 SQLList 是否可执行 | `join_plan` |
| 8 | `data/mappings/field-to-ontology.md` | 读取入选维度字段 | 生成分片 SQL | `dimension_fields` |
| 9 | `data/domains/...` | 仅枚举/口径/快照不清时兜底 | 解释维度值和口径风险 | `evidence_refs` |

归因维度筛选规则：

1. 优先选择 `analytics/dimensions.md` 中显式定义的维度。
2. 再选择目标 Ontology 节点的属性组维度。
3. 跨对象维度必须通过 `ontology_edges` 和 `join_graph` 双重确认。
4. 任何需要 low confidence JOIN 的维度，默认不进入自动下钻，只能作为用户可选项。

Ontology 阅读规则：

| 情况 | 阅读程度 |
|---|---|
| 选择可下钻维度 | 读目标节点相关关系和属性组 |
| 跨对象归因，如订单 -> 产品 -> 商户 -> 用户风险 | 读 `ontology-model.md` 关系图 |
| 判断维度是否属于状态快照还是稳定实体 | 读对应节点 MD |
| 排除不合理归因路径 | 读 `ontology_edges` |
| 业务事件解释异常 | 不读 domains，读业务事件库 |

Attribution Agent 触发 `domains` 兜底的情况：

- 维度在 Analytics 中定义不足，但表级字段有业务含义。
- 指标波动和 SQL 示例口径冲突。
- 需要确认枚举值含义，如订单状态、风险等级、投诉状态。
- 需要确认快照日期、分区日期、T+1/T0 口径。
- 需要核对历史表级指标口径或示例 SQL。

输出：

- `AttributionPlan`
- `SQLList`
- 贡献度结果
- 下钻建议
- 需要用户选择时的 `InteractiveCheckpoint`

### Step 4: Execution Sandbox 执行与自愈

输入：

- SQL 或 SQLList
- 安全约束
- 查询资源限制

工作：

1. 做 SQL 安全检查。
2. 检查是否包含必须分区。
3. 检查是否访问敏感字段。
4. 执行 SQL。
5. 如果失败，将错误返回给 SQL Generator 或 Attribution Agent。
6. 最多允许一次自愈重试。

不读 Ontology，也不读 domains。

输出：

- 成功结果集
- 或失败原因、错误码、问题字段。

### Step 5: Viz Generator 可视化

输入：

- 结果集
- 指标类型
- 分组维度
- 图表模板

工作：

1. 判断图表类型。
2. 生成可视化配置或 Python 绘图代码。
3. 执行失败时允许一次自愈。

Ontology 阅读规则：

| 情况 | 是否读 |
|---|---|
| 常规图表 | 不读 |
| 图表标题需要业务对象中文名 | 使用 `SemanticTaskSpec` 中已传递的节点名称，不额外读 |
| 需要解释维度层级 | 可少量读 Ontology 摘要 |

不读 `domains`。

输出：

- `VizSpec`
- 图表文件或图表 URL。

### Step 6: Report Agent 输出

输入：

- 用户问题
- `SemanticTaskSpec`
- SQLPlan 或 AttributionPlan
- 结果集
- 图表
- 口径和风险说明

工作：

1. 判断 DIRECT 简答或 REPORT 深报。
2. 用业务语言解释结果。
3. 说明核心口径，如时间范围、分区、金额单位、过滤规则。
4. 对草案节点、兜底证据、未确认规则做风险提示。
5. 将优质 SQL 或成功自愈案例送入异步学习。

Ontology 阅读规则：

| 情况 | 阅读程度 |
|---|---|
| 简答 | 使用上游传入的节点名称，不额外读 |
| 深报 | 可读 Ontology 摘要解释对象关系 |
| 用户问“为什么这么建模” | 读 `ontology-model.md` 和相关节点 MD |

Report Agent 只有在需要引用证据时才读取 `domains`，例如：

- 用户要求说明字段来源。
- 结果涉及未确认口径，需要列证据。
- 报告要附“数据来源表和字段说明”。

输出：

- 简答
- 深度报告
- 风险提示
- 可复用 SQL / Case 反馈。

## 五、Ontology 阅读深度分级

| 级别 | 名称 | 读取内容 | 适用 Agent |
|---|---|---|---|
| L0 | 不读 | 不访问 Ontology | Viz、Sandbox |
| L1 | Registry 摘要 | `ontology_nodes.jsonl`, `routing_index.jsonl` | ContextBuilder、Gateway |
| L2 | 节点详情 | 具体 `data/ontology/{type}/{node}.md` | Gateway、SQL Generator、Attribution |
| L3 | 总图关系 | `data/ontology/ontology-model.md` 的关系图和关系词表 | Gateway、Attribution |
| L4 | 规则详情 | `data/ontology/rules/business-rules.md` + `data/mappings/rule-to-sql.md` | Gateway、SQL Generator |
| L5 | 证据回读 | `data/domains/*/tables/*.md` | SQL Generator、Attribution、Report |

## 六、读取预算与升级规则

“少量读”“按需读”在运行时必须解释为明确的读取预算，不允许由 Agent 自由发挥。

### 6.1 统一读取预算

| 级别 | 最大读取范围 | 最大候选数 | 单项最大内容 | 停止条件 |
|---|---:|---:|---:|---|
| L0 | 0 个文件 | 0 | 0 | 不访问语义资产 |
| L1 | Registry JSONL 检索结果 | Top 5 ontology、Top 10 field、Top 5 metric、Top 5 rule、Top 5 table | 每条只取 id/name/type/aliases/description/source/status | 候选置信度足够且无歧义 |
| L2 | Ontology 节点 MD | 最多 2 个节点文件 | 只读 frontmatter、定义、属性组、证据/状态，不读全文示例 | 确认对象类型、状态、属性边界 |
| L3 | Ontology 总图 | 1 个文件 | 只读核心节点表、关系图、关系词表、关键建模取舍 | 确认跨对象路径或排除错误路径 |
| L4 | 规则文件 | 最多 2 个规则文件 | 只读命中规则、SQL 表达式、单位/过滤/状态判定 | 得到可执行规则或确认缺口 |
| L5 | domains 证据 | 最多 3 个候选表 MD | 只读基础信息、字段语义、枚举、时间语义、指标口径、SQL 示例 | 得到证据或确认资产缺口 |

Top N 排序规则：

1. 精确关键词命中优先。
2. Ontology 路由命中优先于字段别名命中。
3. 已有 `SemanticTaskSpec` 中的节点、表、字段优先。
4. 若候选表存在 `scenario_profile`，匹配用户关键词、指标 `primary_table` 或规则 `applies_to_tables` 的候选优先。
5. `runtime_priority` 高的候选优先；但命中 `exclude_keywords` 时降级为备选。
6. `status = confirmed` 优先于 `draft_pending_*`。
7. P0 核心表优先于 P1/P2。
8. 同分时保留多个候选并触发澄清，不强行选择。

### 6.2 各 Agent 读取上限

| Agent | 默认级别 | 最高级别 | 硬性限制 |
|---|---|---|---|
| ContextBuilder | L0 | L1 | 最多读取 Registry Top 5 ontology alias；不得打开 MD 文件 |
| Gateway | L1 | L4 | 最多打开 2 个 Ontology 节点、1 次总图、2 个规则文件；不得读取 domains 正文 |
| SQL Generator | 使用 Gateway 输出 | L5 | 最多打开 2 个 Ontology 节点、2 个规则文件、3 个候选表 MD |
| Attribution Agent | L2-L3 | L5 | 最多打开 3 个 Ontology 节点、1 次总图、3 个候选表 MD |
| Execution Sandbox | L0 | L0 | 不访问语义资产 |
| Viz Generator | L0 | L1 | 只使用上游传入的业务名称；特殊情况下最多查 1 个节点摘要 |
| Report Agent | 使用上游输出 | L5 | 只有溯源、风险说明、建模解释时才读；最多 2 个节点 MD、2 个表 MD |

### 6.3 升级规则

Agent 必须逐级升级，不能从 L1 直接全量读 L5。

```text
L0 -> L1 -> L2 -> L3/L4 -> L5 -> 澄清或资产缺口
```

升级条件：

| 从 | 到 | 触发条件 |
|---|---|---|
| L0 | L1 | 需要把自然语言词映射到 Ontology / 指标 / 字段 |
| L1 | L2 | Top 候选有多个、节点状态为 draft、或需要确认对象类型 |
| L2 | L3 | 问题涉及两个以上业务对象、JOIN 路径、归因路径或对象关系 |
| L2/L3 | L4 | 问题涉及规则、单位、状态判定、过滤条件、指标口径 |
| L4 | L5 | 规则或 Mapping 不足，需要表级证据确认 |
| L5 | 澄清 | 证据仍冲突、缺失或存在多个业务含义 |

禁止升级的情况：

- Viz Generator 不能升级到 L5。
- Sandbox 不能读取任何语义资产。
- ContextBuilder 不能打开 Ontology MD 或 domains MD。
- Gateway 不能用 domains 正文做最终路由，只能标记 `domains_read_required` 交给下游。

### 6.4 不读取 Ontology 的影响

如果运行时跳过 Ontology，常见影响如下：

| 影响 | 例子 | 后果 |
|---|---|---|
| 表名被误当业务实体 | 把“用户账单宽表”当成单账单 Entity | SQL 粒度错误 |
| 快照和事件混淆 | 把 `fuid + forder_id + f_p_date` 快照当成流水事件 | 时间过滤和聚合错误 |
| 指标被当成对象 | 把逾期率、GMV、订单数当成 Ontology 节点 | 路由边界混乱 |
| JOIN 路径失真 | 只因两个表都有 `fuid` 就强行关联 | 结果重复、漏数或语义错误 |
| 粒度误用 | 用订单还款状态日快照查询单账单号 | 应路由到 `dp_fk_mart.fkfx_repay_detail`，其中 `frepay_id` 是账单号 |
| 规则丢失 | 忽略金额单位为分、成功订单规则、分区限制 | 结果量级或口径错误 |

因此，Gateway 必须至少执行 L1；复杂对象、跨对象、规则类问题必须升级到 L2-L4。

### 6.5 默认策略

- ContextBuilder 最高到 L1。
- Gateway 默认 L1，复杂问题升到 L2/L3/L4。
- SQL Generator 默认使用 Gateway 输出，必要时升到 L2/L4/L5。
- Attribution 默认 L2/L3，必要时升到 L5。
- Viz L0。
- Report 默认使用上游结果，必要时 L2/L5。

## 七、domains 兜底规则

`data/domains` 是证据层，不是运行时主推理层。

只有以下情况进入 domains：

| 触发类型 | 具体情况 | 读取目标 |
|---|---|---|
| 字段证据不足 | Registry 或 Mapping 中字段说明为空、冲突或未覆盖 | 候选表 MD 的字段语义 |
| 口径证据不足 | Analytics / Rule 中没有指标口径或规则 SQL | 候选表 MD 的指标口径、使用示例 |
| 枚举值不足 | 状态码、风险等级、投诉状态等枚举不清 | 候选表 MD 的枚举定义 |
| 时间分区不清 | 分区字段、T0/T+1、观察日不确定 | 候选表 MD 的基础信息、时间语义 |
| 执行错误 | SQL 报字段不存在、表不存在、类型不匹配 | 候选表 MD 的字段清单 |
| 用户要求溯源 | 用户问“这个字段/口径依据是什么” | 对应表 MD 和 README |
| 草案节点校验 | Ontology 节点状态为 `draft_pending_*` | 来源表 MD 和 table-card |
| 冲突排查 | Ontology / Mapping / Analytics 之间不一致 | 对应证据表 MD |

兜底读取限制：

1. 只能读取已由 Registry / Mapping 命中的候选表。
2. 每次优先读取 1 到 3 个最相关表，不全量扫描。
3. 读取后必须把结论回填到上游上下文：字段、规则、风险、证据路径。
4. 如果 domains 与 ontology 冲突，以 ontology/mapping 为运行时权威，但必须标注冲突并建议修订语义资产。
5. domains 中历史“实体”字段不能覆盖 v2 Ontology 判断。

## 八、澄清规则

以下情况必须问用户，不能强行生成 SQL：

- 用户没有提供必须时间范围，且默认时间会影响结果。
- 指标有多个口径且没有默认权威定义。
- Ontology 命中多个对象，例如“账单”可能指 `RepaymentBill` 或 `OrderRepaymentSnapshot`。
- 用户要求明细级敏感数据。
- 目标节点是草案，且缺少来源表确认。
- 目标字段在多个表中同名但含义不同。
- JOIN 路径不存在或不可信。

澄清问题必须短而具体，例如：

```text
你这里的“账单”是指单个还款账单 `frepay_id`，还是订单在某天的还款状态快照？
```

## 九、安全与验证规则

SQL 生成前必须检查：

- 是否访问敏感字段。
- 是否包含必须分区。
- 是否有时间范围。
- 是否使用了规则定义中的单位换算。
- 是否使用明确 JOIN 条件。
- 是否避免 `SELECT *`。
- 是否对明细导出做行数限制。

执行失败后：

1. 先分析报错类型。
2. 字段/表错误时回查 Registry 和必要 domains。
3. 口径错误时回查 Rule / Analytics。
4. 最多自愈一次。
5. 仍失败时返回失败原因和需要补充的语义资产。

## 十、JOIN 图使用规则

当前 `data/semantic-registry/join_graph.jsonl` 包含 1 条泛化候选关联和 7 条精确/待确认关联。泛化关联如下：

```json
{
  "id": "join.any_table_by_fuid",
  "left": "*",
  "right": "*",
  "condition": "t1.fuid = t2.fuid",
  "description": "所有表均含 fuid，跨表关联通过 fuid 进行"
}
```

这条泛化规则只能作为候选提示，不能作为可靠 JOIN 事实直接使用。其他精确/待确认关联包含 `confidence`、`cardinality`、`required_filters`、`risk`、`ontology_edge` 等字段，SQL Generator 必须按这些字段决定是否可直接 JOIN、是否需要加过滤、是否需要回读证据或澄清。

### 10.1 当前限制

`join_graph` 现在已经补入部分可用关系，但仍不是完整企业级 JOIN 图。当前关系主要来自已确认或半确认的 Ontology 关系、table-card 和字段证据。

风险：

- 不是所有表都一定有 `fuid`。
- 即使都有 `fuid`，粒度可能不同，JOIN 后会重复计数。
- 用户、订单、快照、通话、投诉等对象之间的关系不能只靠 `fuid` 表达。
- 快照表还必须考虑 `f_p_date` 或观察日。
- 订单相关表通常还需要 `order_id` / `forder_id`。

### 10.2 运行时 JOIN 决策

SQL Generator 生成跨表 SQL 时必须遵守：

1. 先从 `SemanticTaskSpec.mapping_targets.tables` 取候选表。
2. 查 `table_index` 确认每张表粒度。
3. 查 `field_index` 确认关联键是否真实存在。
4. 查 `field-to-ontology.md` 确认字段是否映射到同一业务对象或关系对象。
5. 查 `ontology_edges` 确认业务关系是否存在。
6. 只有以上都通过，才允许生成 JOIN。

如果只命中 `join.any_table_by_fuid`，则必须降级为“候选 JOIN”，并执行以下动作之一：

- 读取候选表的 table-card 或 domains 证据确认粒度。
- 向用户澄清是否接受按用户维度关联。
- 返回语义资产缺口，建议补充精确 JOIN 图。

### 10.3 当前已覆盖的 JOIN 类型

| JOIN ID | 用途 | 可信度 | 关键约束 |
|---|---|---|---|
| `join.any_table_by_fuid` | 任意含 `fuid` 表的候选用户关联 | low | 只能提示，不能直接用 |
| `join.user_to_order` | 用户到风控订单 | medium | 左表必须是真实用户侧表 |
| `join.order_to_repayment_snapshot` | 订单到订单还款状态日快照 | medium | 必须限制 `snapshot.f_p_date` |
| `join.user_to_user_profile_snapshot` | 用户到用户画像快照 | medium | 必须限制 `profile.f_p_date` |
| `join.user_to_risk_level_state` | 用户到风险分层状态 | medium | 必须限制 `risk_level.f_p_date` 或版本 |
| `join.order_to_membership_order` | 风控订单到会员订单 | low | 会员表准主键待确认 |
| `join.user_to_membership_state` | 用户到会员状态 | low | 必须限制会员有效期或观察日 |
| `join.collection_call_to_call_insight` | 催收通话到通话识别结果 | low | 通话 ID 字段待确认 |

### 10.4 JOIN 图应继续补充的结构

后续 `join_graph.jsonl` 应继续扩展精确关系：

```json
{
  "id": "join.order_to_repayment_snapshot",
  "left_table": "dp_fk_mart.fkfx_order_detail",
  "right_table": "dp_fk_mart.fkfx_order_backtrack_day",
  "left_grain": "order_id",
  "right_grain": "fuid + forder_id + f_p_date",
  "condition": "order.order_id = snapshot.forder_id",
  "required_filters": ["snapshot.f_p_date"],
  "relationship": "one_to_many_by_snapshot_date",
  "ontology_edge": "Order has_repayment_snapshot OrderRepaymentSnapshot",
  "risk": "joining without snapshot date multiplies rows",
  "source": "data/mappings/table-cards/fkfx_order_backtrack_day.md"
}
```

建议继续补充：

| 关系 | 推荐 JOIN 键 | 必要约束 |
|---|---|---|
| User -> Order | `fuid` | 注意订单表粒度 |
| Order -> OrderRepaymentSnapshot | `order_id = forder_id` | 必须限制 `f_p_date` |
| User -> UserProfileSnapshot | `fuid` | 必须限制画像快照日期 |
| User -> RiskLevelState | `fuid` | 必须限制风险快照日期或版本 |
| User -> MembershipState | `fuid` | 必须限制会员有效期或观察日 |
| User -> ComplaintCase | `fuid` 或工单用户字段 | 注意投诉表用户字段是否存在 |
| User -> CollectionCallEvent | `fuid` | 注意通话时间窗口 |
| CollectionCallEvent -> CallInsightObservation | `call_id` | 需要确认识别结果表通话 ID |

在精确 JOIN 图补齐前，跨表查询必须更保守：宁可澄清或提示资产缺口，也不要因为共享字段名直接 JOIN。

## 十一、典型流程示例

### 示例 0: 启动阶段 Registry 检查

场景：DataAgent 服务启动。

读取链路：

```text
1. 读取 data/semantic-registry/manifest.json
2. 检查 generated_at、sources、files.count
3. 加载 routing_index / ontology_nodes / metric_index / table_index 到内存索引
4. field_index 只建立倒排检索，不直接塞入 LLM prompt
5. join_graph / validation_rules 延迟到 Gateway 或 SQL 阶段读取
```

预期结果：

```json
{
  "registry_status": "ready",
  "ontology_nodes": 20,
  "tables": 12,
  "fields": 736,
  "metrics": 12,
  "joins": 8
}
```

如果 `field_index` 为 0 或 `join_graph` 缺失，不阻断所有查询，但跨表 SQL 和字段检索必须降级为澄清或证据回读。

### 示例 1: 简单指标查询

用户问题：

```text
昨天当前逾期本金按业务线看一下
```

流程：

1. ContextBuilder 解析时间：昨天。
2. Gateway 从 routing 命中：
   - `逾期本金` -> `ont.state.order_repayment_snapshot`
   - `业务线` -> Analytics Dimension
3. Gateway 读取：
   - Registry L1
   - 必要时 `analytics/metrics.md`
   - `validation_rules.jsonl`
4. Gateway 输出 `SemanticTaskSpec`。
5. SQL Generator 读取 Mapping：
   - 表：`dp_fk_mart.fkfx_order_backtrack_day`
   - 字段：`fcurrent_overdue_captial`
   - 分区：`f_p_date`
   - 单位：分
6. 若业务线字段不在还款快照表，需要查 Mapping / join_graph 判断是否可 JOIN 订单表。
7. 如果 JOIN 路径不明确，向用户澄清或提示语义资产缺口。
8. 执行 SQL。
9. Report 输出结果，并说明金额单位和时间口径。

详细文件链路：

```text
ContextBuilder:
  读 routing_index.jsonl
  命中: 逾期本金、业务线、昨天

Gateway:
  读 routing_index.jsonl
    逾期本金 -> ont.state.order_repayment_snapshot
    业务线 -> ont.entity.order + Analytics Dimension
  读 metric_index.jsonl
    当前逾期本金合计 -> metric.current_overdue_capital_sum
  读 table_index.jsonl
    ont.state.order_repayment_snapshot -> dp_fk_mart.fkfx_order_backtrack_day
  读 field_index.jsonl
    逾期本金 -> fcurrent_overdue_captial
  读 validation_rules.jsonl
    fkfx_order_backtrack_day requires f_p_date
  读 join_graph.jsonl
    业务线不在还款快照主表，需要 Order 维度时命中 join.order_to_repayment_snapshot

SQL Generator:
  读 data/mappings/table-to-ontology.md
    确认 fkfx_order_backtrack_day 粒度 = fuid + forder_id + f_p_date
  读 data/analytics/metrics.md
    确认当前逾期本金合计 = sum(fcurrent_overdue_captial)
  读 data/mappings/rule-to-sql.md
    确认金额单位规则，展示时除以 100
  读 join_graph.jsonl
    使用 orders.order_id = snapshot.forder_id，并添加 snapshot.f_p_date
```

如果 `join_graph` 中业务线 JOIN 只有 low confidence，SQL Generator 不直接生成跨表 SQL，而是返回：

```text
业务线维度需要关联订单表，但当前 JOIN 关系可信度不足。请确认业务线取订单创建时口径，还是还款快照观察日口径？
```

### 示例 2: 账单语义歧义

用户问题：

```text
看一下账单逾期情况
```

流程：

1. Gateway 命中：
   - `ont.entity.repayment_bill`
   - `ont.state.order_repayment_snapshot`
2. 读取 `ontology-model.md` 和 `repayment-bill.md`。
3. 发现 `RepaymentBill` 已确认来源表 `dp_fk_mart.fkfx_repay_detail`，主键为 `frepay_id`。
4. 若问题是单账单明细，生成 SQL 时使用 `fkfx_repay_detail`；若问题是订单观察日账务风险，使用 `fkfx_order_backtrack_day`。
5. 澄清：

```text
当前项目里单账单明细表已确认：`dp_fk_mart.fkfx_repay_detail`，账单号字段是 `frepay_id`。你是想看订单维度的还款状态日快照，还是要查单个账单明细？
```

详细文件链路：

```text
Gateway:
  读 routing_index.jsonl
    账单 -> ont.entity.repayment_bill / ont.state.order_repayment_snapshot
  读 ontology_nodes.jsonl
    RepaymentBill.status = confirmed; source = dp_fk_mart.fkfx_repay_detail; bill_id = frepay_id
  打开 data/ontology/entities/repayment-bill.md
    单账单 Entity 使用 frepay_id，订单快照仍使用 fkfx_order_backtrack_day
  打开 data/ontology/ontology-model.md
    确认 OrderRepaymentSnapshot 是当前可用还款状态日快照

输出:
  不生成 SQL，转澄清。
```

### 示例 3: domains 兜底

用户问题：

```text
当前剩余本金这个金额单位是什么？
```

流程：

1. Gateway 命中 `ont.state.order_repayment_snapshot`。
2. Mapping 命中字段 `fcurrent_left_fcapital`。
3. Rule / validation 中若已有金额单位，则直接回答。
4. 如果规则不完整，SQL Generator 或 Report 回读：
   - `data/domains/user-credit/tables/用户账单宽表.md`
5. 从表级 MD 的业务视图或 SQL 示例确认金额单位。
6. 输出答案并附证据路径。

详细文件链路：

```text
Gateway:
  读 routing_index.jsonl -> ont.state.order_repayment_snapshot
  读 field_index.jsonl -> fcurrent_left_fcapital

Report 或 SQL Generator:
  先查 rule_index.jsonl / validation_rules.jsonl
  如果没有金额单位说明:
    打开 data/domains/user-credit/tables/用户账单宽表.md
    只读 §5 业务视图、§10 指标口径、§11 使用示例
  命中证据:
    “账单金额单位为分，展示时需除以 100”
```

注意：即使 `domains` 中基础信息仍写着旧实体 `bill`，也不能覆盖 v2 Ontology 中 `ont.state.order_repayment_snapshot` 的判断。

### 示例 4: 归因诊断查询

用户问题：

```text
最近 7 天当前逾期本金为什么上涨？
```

流程：

```text
ContextBuilder:
  解析时间 = 最近 7 天；识别“为什么上涨”为 diagnostic_query

Gateway:
  routing_index -> 逾期本金 -> ont.state.order_repayment_snapshot
  metric_index -> 当前逾期本金合计
  validation_rules -> 必须限制 f_p_date
  分支 -> Attribution Agent

Attribution:
  读 data/analytics/metrics.md
    确认指标公式
  读 data/analytics/dimensions.md
    召回候选维度: 快照日期、是否逾期、逾期账期、业务线、产品、风险分层
  读 ontology_edges.jsonl
    过滤与还款快照无关系的维度
  读 join_graph.jsonl
    业务线/产品需要 Order 关系；风险分层需要 User -> RiskLevelState
  自动第一层下钻:
    只使用 medium confidence 且有必要过滤的维度
  low confidence 维度:
    作为 InteractiveCheckpoint 备选，不自动执行
```

示例输出：

```json
{
  "diagnostic_path": [
    "snapshot_date",
    "overdue_index",
    "business_line_candidate"
  ],
  "blocked_dimensions": [
    {
      "dimension": "membership_state",
      "reason": "join.user_to_membership_state confidence=low，需要会员有效期口径确认"
    }
  ]
}
```

### 示例 5: 催收通话 + ASR 识别跨表查询

用户问题：

```text
昨天催收通话里，用户负面情绪最多的是哪些通话结果？
```

流程：

```text
Gateway:
  routing_index:
    催收/通话 -> ont.event.collection_call
    情绪识别/ASR -> ont.observation.call_insight
  ontology_edges:
    CollectionCallEvent has_observation CallInsightObservation
  join_graph:
    join.collection_call_to_call_insight confidence=low

决策:
  因为 JOIN 为 low confidence，不能直接生成最终 SQL。
  设置 evidence_policy.domains_read_required = true。

SQL Generator:
  回读候选表:
    data/domains/risk-control/tables/催收通话记录表.md
    data/domains/risk-control/tables/客服催收通话内容识别结果表.md
  查字段语义和主键字段，确认通话 ID 是否分别为 fcall_id / call_id 或其他字段。

如果确认失败:
  输出澄清或语义资产缺口。
```

示例澄清：

```text
当前通话记录表与通话识别结果表的关联字段还未在 Mapping 中确认。请确认识别结果表中与通话记录表 `fcall_id` 对应的字段名。
```

## 十二、Agent 间交互序列

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant CB as ContextBuilder
    participant GW as Gateway
    participant REG as Semantic Registry
    participant ONT as Ontology
    participant MAP as Mapping
    participant ANA as Analytics
    participant DOM as Domains Evidence
    participant SQL as SQL Generator
    participant ATTR as Attribution
    participant DB as Execution Sandbox
    participant VIZ as Viz Generator
    participant RP as Report

    U->>CB: 原始问题
    CB->>CB: 指代/时间/上下文补全
    CB->>GW: RefinedQuery
    GW->>REG: 关键词和候选召回
    REG-->>GW: ontology/table/field/metric/rule candidates
    GW->>ONT: 必要时读取节点或关系
    GW->>MAP: 表字段规则可执行性判断
    GW->>ANA: 指标/维度/特征判断

    alt 需要澄清
        GW-->>U: Clarification
    else 简单或复合查询
        GW->>SQL: SemanticTaskSpec
        SQL->>MAP: 读取表字段规则
        SQL->>ANA: 读取指标定义
        opt 证据不足
            SQL->>DOM: 回读候选表 MD
            DOM-->>SQL: 字段/枚举/时间/示例证据
        end
        SQL->>DB: SQL
        DB-->>SQL: 结果或报错
        SQL->>VIZ: 结果集
    else 归因诊断
        GW->>ATTR: SemanticTaskSpec
        ATTR->>ONT: 读取关系和可下钻路径
        ATTR->>ANA: 候选维度和指标
        opt 证据不足
            ATTR->>DOM: 回读候选表 MD
        end
        ATTR->>DB: SQLList
        DB-->>ATTR: 多组结果
        ATTR->>VIZ: 归因结果
    end

    VIZ->>RP: 图表与结果
    RP-->>U: 结论/报告/风险提示
```

## 十三、产物沉淀规则

运行中发现语义资产缺口时，不在运行时临时“记忆”为事实，应进入语义资产维护流程：

| 缺口 | 应更新位置 |
|---|---|
| 新业务对象或对象类型修正 | `data/ontology/` |
| 表粒度、字段归属、属性路径修正 | `data/mappings/` |
| 指标、维度、特征、衍生视图 | `data/analytics/` |
| 字段原始业务含义、枚举、SQL 示例 | `data/domains/` |
| 机器检索索引 | 重新生成 `data/semantic-registry/` |
| 重复失败案例 | Case Base / 错题本 |

语义资产更新后必须重新生成 Registry。
