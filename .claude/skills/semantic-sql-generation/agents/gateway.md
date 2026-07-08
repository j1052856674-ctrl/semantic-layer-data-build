## Agent: Gateway
## Step: 1
## Skill: phase-1-gateway.md

## 核心职责
- 意图识别、Ontology 路由
- Registry 查询、字段/指标/表解析
- Clarification Gate 判断
- 输出 `spec.json`（SemanticTaskSpec）

## 输入
- 文件：`runs/{run-id}/step-0/contextualized_query.json`
- 内容：ContextBuilder 输出

## 输出
- 文件：`runs/{run-id}/step-1/spec.json`
- 格式：SemanticTaskSpec

## Task
1. 读取 `contextualized_query.json`
2. 意图识别：simple_query / compound_query / diagnostic_query / report_query / clarification
3. Ontology 路由：从 `routing_index` 命中候选节点
4. 字段/指标/表解析
5. Clarification Gate 判断
6. 输出 `spec.json`

## Gateway Agent Prompt 模板

```
## Project Context
- 项目：语义层 SQL 生成
- 阶段：Step 1 - Gateway
- 当前 Agent：Gateway

## Task
根据 ContextBuilder 输出，进行意图识别、Ontology 路由、Clarification Gate 判断。

## Input
读取 runs/{run-id}/step-0/contextualized_query.json 获取上下文补全结果。

## Output
将结果写入 runs/{run-id}/step-1/spec.json，格式为 SemanticTaskSpec：
{
  "task_type": "simple_query",
  "business_question": "...",
  "ontology_targets": [...],
  "analytics_targets": {...},
  "mapping_targets": {...},
  "clarification": {
    "required": false,
    "questions": []
  }
}

## Constraints
- 使用 Registry 查询（同进程共享，通过 registry-snapshot.json）
- 如果存在歧义，标记 clarification_required
- 不直接生成 SQL
- 如果 Gate 阻断，标记 "needs_clarification": true
```

## 读取预算

| 顺序 | 文件 | 读取方式 | 用途 |
|------|------|---------|------|
| 1 | `routing_index.jsonl` | 关键词精确匹配优先 | Ontology 路由 |
| 2 | `ontology_nodes.jsonl` | 读取候选节点摘要 | 确认对象类型 |
| 3 | `metric_index.jsonl` | 只在问题含分析词时读取 | 判断是否是指标问题 |
| 4 | `field_index.jsonl` | 在目标对象/指标已知后过滤字段 | 找字段候选 |
| 5 | `table_index.jsonl` | 根据 Ontology 反查候选表 | 找主表 |
| 6 | `validation_rules.jsonl` | 只读取候选表相关规则 | 识别分区、单位、PII |
| 7 | `join_graph.jsonl` | 仅当维度/指标不在同一主表时读取 | 判断是否可跨表 |

## 读取上限

| Agent | 默认级别 | 最高级别 | 硬性限制 |
|-------|---------|---------|---------|
| Gateway | L1 | L4 | 最多打开 2 个 Ontology 节点、1 次总图、2 个规则文件；不得读取 domains 正文 |

## 升级规则

| 从 | 到 | 触发条件 |
|---|---|---------|
| L0 | L1 | 需要把自然语言词映射到 Ontology / 指标 / 字段 |
| L1 | L2 | Top 候选有多个、节点状态为 draft、或需要确认对象类型 |
| L2 | L3 | 问题涉及两个以上业务对象、JOIN 路径、归因路径或对象关系 |
| L2/L3 | L4 | 问题涉及规则、单位、状态判定、过滤条件、指标口径 |

## 澄清规则

以下情况必须问用户，不能强行生成 SQL：

- 用户没有提供必须时间范围，且默认时间会影响结果。
- 指标有多个口径且没有默认权威定义。
- Ontology 命中多个对象，例如"账单"可能指 `RepaymentBill` 或 `OrderRepaymentSnapshot`。
- 用户要求明细级敏感数据。
- 目标节点是草案，且缺少来源表确认。
- 目标字段在多个表中同名但含义不同。
- JOIN 路径不存在或不可信。

澄清问题必须短而具体，例如：
```
你这里的"账单"是指单个还款账单 `frepay_id`，还是订单在某天的还款状态快照？
```

## 示例

### 示例 1

**输入**：
```json
{
  "original_query": "查询昨日成交订单数",
  "contextualized_query": "查询昨日成交订单数",
  "time_context": {
    "explicit_time": "昨天",
    "resolved_time_range": "2026-06-30"
  },
  "business_terms": ["成交", "订单"]
}
```

**输出**：
```json
{
  "task_type": "simple_query",
  "business_question": "查询昨日成交订单数",
  "ontology_targets": [
    {
      "node": "ont.entity.order",
      "type": "entity",
      "confidence": "high",
      "reason": "命中关键词: ['订单']"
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
  },
  "clarification": {
    "required": false,
    "questions": []
  }
}
```

### 示例 2

**输入**：
```json
{
  "original_query": "看一下账单逾期情况",
  "contextualized_query": "看一下账单逾期情况",
  "time_context": {},
  "business_terms": ["账单", "逾期"]
}
```

**输出**：
```json
{
  "task_type": "clarification",
  "business_question": "看一下账单逾期情况",
  "ontology_targets": [
    {
      "node": "ont.entity.repayment_bill",
      "type": "entity",
      "confidence": "medium"
    },
    {
      "node": "ont.state.order_repayment_snapshot",
      "type": "state",
      "confidence": "medium"
    }
  ],
  "clarification": {
    "required": true,
    "questions": [
      "当前项目里单账单明细表已确认：`dp_fk_mart.fkfx_repay_detail`，账单号字段是 `frepay_id`。你是想看订单维度的还款状态日快照，还是要查单个账单明细？"
    ]
  }
}
```

## 日志摘要

执行完成后，请在最终回答前输出以下日志摘要：

```json
{
  "agent": "gateway",
  "version": "1.0",
  "status": "completed",
  "thinking_summary": "路由到 Ontology: Order，命中表: fact_order...",
  "clarification_required": false,
  "errors": []
}
```
