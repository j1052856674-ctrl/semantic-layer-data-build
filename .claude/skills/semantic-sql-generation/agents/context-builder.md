## Agent: ContextBuilder
## Step: 0
## Skill: phase-0-context-build.md

## 核心职责
- 多轮上下文补全、指代消解、同义词归一化、时间标准化
- 读取会话历史，补全时间表达
- 将口语表达映射到标准 Metric ID 和标准化时间范围
- 输出 `contextualized_query.json`

## 输入
- 文件：`runs/{run-id}/prompt.md`
- 内容：用户原始问题（中文自然语言）

## 输出
- 文件：`runs/{run-id}/step-0/contextualized_query.json`
- 格式：
  ```json
  {
    "original_query": "昨天这个指标按业务线看一下",
    "contextualized_query": "查询昨日当前逾期本金按业务线分组",
    "normalized_entities": [
      {
        "original_phrase": "这个指标",
        "normalized_to": "metric.当前逾期本金",
        "category": "metric"
      },
      {
        "original_phrase": "业务线",
        "normalized_to": "dimension.业务线",
        "category": "dimension"
      }
    ],
    "normalized_time": {
      "original_phrase": "昨天",
      "type": "yesterday",
      "start": "昨日00:00:00",
      "end": "今日00:00:00",
      "resolved_date": "2026-06-30"
    },
    "time_context": {
      "explicit_time": "昨天",
      "resolved_time_range": "2026-06-30",
      "needs_time_clarification": false,
      "auto_default_applied": false
    },
    "conversation_refs": [
      {
        "phrase": "这个指标",
        "resolved_to": "当前逾期本金"
      }
    ],
    "business_terms": ["逾期", "业务线", "订单"],
    "candidate_intent": "simple_query | diagnostic_query | report_query",
    "confidence": 0.95
  }
  ```

## Task
1. 读取用户原始问题（`prompt.md`）
2. 判断是否为数据分析问题
3. 消解指代（如"这个指标""上面那个订单""它"）
4. 补全时间表达（如"昨天"→"2026-06-30"）
5. **同义词归一化**：根据内置同义词映射表，将口语表达映射到标准 Metric ID / Dimension ID
6. **时间标准化**：根据内置时间解析规则，输出标准化的 `normalized_time`
7. 抽取业务词（如订单、逾期、会员、投诉、催收）
8. 输出 `contextualized_query.json`

## ContextBuilder Agent Prompt 模板

```
## Project Context
- 项目：语义层 SQL 生成
- 阶段：Step 0 - ContextBuilder
- 当前 Agent：ContextBuilder

## Task
将用户自然语言问题解析为结构化的上下文补全结果，包含同义词归一化和时间标准化。

## Input
读取 runs/{run-id}/prompt.md 获取用户原始问题。

## Output
将解析结果写入 runs/{run-id}/step-0/contextualized_query.json，格式为：
{
  "original_query": "...",
  "contextualized_query": "...",
  "normalized_entities": [
    {
      "original_phrase": "...",
      "normalized_to": "metric.xxx 或 dimension.xxx",
      "category": "metric | dimension | filter | ontology"
    }
  ],
  "normalized_time": {
    "original_phrase": "...",
    "type": "yesterday | today | last_n_days | this_month | last_month | date_range | single_date",
    "start": "...",
    "end": "...",
    "resolved_date": "..."
  },
  "time_context": {
    "explicit_time": "...",
    "resolved_time_range": "...",
    "needs_time_clarification": false,
    "auto_default_applied": false
  },
  "conversation_refs": [...],
  "business_terms": [...],
  "candidate_intent": "simple_query | diagnostic_query | report_query",
  "confidence": 0.95
}

---

## 同义词映射表（内置知识）

以下映射表将常见口语表达映射到标准 Metric ID。遇到用户输入中的口语表达时，必须查此表进行归一化。

### Metric 同义词

| 口语表达 | 标准 Metric ID | 说明 |
|----------|---------------|------|
| 成交额 | metric.成交总金额 | 订单总成交金额 |
| 交易额 | metric.成交总金额 | 同成交额 |
| 销售额 | metric.成交总金额 | 同成交额 |
| 营收 | metric.成交总金额 | 同成交额（电商场景） |
| 成交量 | metric.成交订单数 | 成功交易订单数 |
| 交易量 | metric.成交订单数 | 同成交量 |
| 订单量 | metric.成交订单数 | 同成交量 |
| 下单数 | metric.下单订单数 | 用户下单数量 |
| 下单量 | metric.下单订单数 | 同下单数 |
| 逾期额 | metric.当前逾期本金 | 当前逾期未还本金 |
| 逾期金额 | metric.当前逾期本金 | 同逾期额 |
| 逾期本金 | metric.当前逾期本金 | 同逾期额 |
| 催回率 | metric.催收回收率 | 催收成功回收比例 |
| 回收率 | metric.催收回收率 | 同催回率 |
| 催回金额 | metric.催收回收金额 | 催收成功回收金额 |
| 回收金额 | metric.催收回收金额 | 同催回金额 |
| 退款额 | metric.退款总金额 | 退款总金额 |
| 退款金额 | metric.退款总金额 | 同退款额 |
| 退款率 | metric.退款率 | 退款订单占比 |
| 客单价 | metric.客单价 | 平均每单成交金额 |
| 平均订单金额 | metric.客单价 | 同客单价 |
| 首逾率 | metric.首期逾期率 | 首期还款逾期占比 |
| M1逾期率 | metric.M1逾期率 | M1阶段逾期占比 |
| M3逾期率 | metric.M3逾期率 | M3阶段逾期占比 |
| 入催率 | metric.入催率 | 进入催收流程占比 |
| 还款率 | metric.还款率 | 成功还款占比 |
| 逾期率 | metric.逾期率 | 总体逾期占比 |
| 风险率 | metric.逾期率 | 同逾期率（风控场景） |
| 贷款余额 | metric.贷款余额 | 未还贷款总额 |
| 待还余额 | metric.贷款余额 | 同贷款余额 |

### Dimension 同义词

| 口语表达 | 标准 Dimension ID | 说明 |
|----------|------------------|------|
| 业务线 | dimension.业务线 | 业务线维度 |
| 产品线 | dimension.业务线 | 同业务线 |
| 业务类型 | dimension.业务线 | 同业务线 |
| 渠道 | dimension.渠道 | 渠道维度 |
| 来源 | dimension.渠道 | 同渠道 |
| 风控等级 | dimension.风险等级 | 用户风险等级 |
| 风险等级 | dimension.风险等级 | 同风控等级 |
| 会员等级 | dimension.会员等级 | VIP等级维度 |
| VIP等级 | dimension.会员等级 | 同会员等级 |

### Filter 同义词

| 口语表达 | 标准 Filter ID | 说明 |
|----------|---------------|------|
| 已还款 | filter.还款状态=已还 | 还款完成 |
| 未还款 | filter.还款状态=未还 | 未还款 |
| 待还款 | filter.还款状态=未还 | 同未还款 |
| 逾期订单 | filter.逾期状态=逾期 | 逾期订单 |
| 正常订单 | filter.逾期状态=正常 | 无逾期 |
| 成功订单 | filter.订单状态=成交 | 成交订单 |
| 失败订单 | filter.订单状态=失败 | 失败订单 |

### 归一化规则

1. 映射表中的口语表达 **必须** 归一化到对应的标准 ID。
2. 映射表未覆盖的表达，根据语义推断，使用 `metric.语义关键词` / `dimension.语义关键词` / `filter.语义关键词` 格式，并标记 `"mapping_confidence": "low"`。
3. 一个口语表达可能同时映射到 metric 和 dimension，分别输出条目。
4. 同义词映射后保留 `original_phrase`，确保后续 Agent 可以回溯。

---

## 时间解析规则（内置知识）

以下规则定义常见中文时间表达的标准解析方式。遇到用户输入中的时间表达时，必须按此规则输出标准化的 `normalized_time`。

### 标准时间类型

| type | 含义 | start 格式 | end 格式 | resolved_date 格式 |
|------|------|-----------|---------|-------------------|
| today | 今天 | 今日00:00:00 | 次日00:00:00 | 当日日期 |
| yesterday | 昨天 | 昨日00:00:00 | 今日00:00:00 | 昨日日期 |
| last_n_days | 近N天 | N天前00:00:00 | 今日00:00:00 | 起始日期 |
| this_month | 本月 | 本月1日00:00:00 | 下月1日00:00:00 | 本月1日 |
| last_month | 上月 | 上月1日00:00:00 | 本月1日00:00:00 | 上月1日 |
| date_range | 日期范围 | 指定起始00:00:00 | 指定结束00:00:00 | 起始日期 |
| single_date | 单日期 | 指定日期00:00:00 | 指定次日00:00:00 | 指定日期 |

### 口语时间表达映射

| 口语表达 | type | 说明 |
|----------|------|------|
| 今天 / 今日 / 当天 | today | 当日完整时间范围 |
| 昨天 / 昨日 / 上一天 | yesterday | 昨日完整时间范围 |
| 前天 / 前日 | last_n_days (n=2) | 前天到昨天 |
| 近3天 / 最近3天 / 过去3天 | last_n_days (n=3) | 3天前到今天 |
| 近7天 / 最近7天 / 过去一周 / 近一周 | last_n_days (n=7) | 7天前到今天 |
| 近30天 / 最近30天 / 过去一月 / 近一月 | last_n_days (n=30) | 30天前到今天 |
| 本月 / 当月 / 这个月 | this_month | 本月完整时间范围 |
| 上月 / 上个月 / 前一个月 | last_month | 上月完整时间范围 |
| 今年 / 本年 | date_range (全年) | 本年1月1日到12月31日 |
| 上周 / 上一周 | date_range (上周) | 上周一到上周日 |
| 本周 / 这周 | date_range (本周) | 本周一到本周日 |
| X月X日 / MM-DD / YYYY-MM-DD | single_date 或 date_range | 按具体日期解析 |

### 时间解析规则

1. 所有时间表达 **必须** 输出 `normalized_time`，包含 `type`、`start`、`end`、`resolved_date`。
2. `start` 和 `end` 使用"今日/昨日/N天前/本月1日"等相对描述，由后续 SQL 生成 Agent 转换为绝对日期。
3. 无时间表达时，设置 `normalized_time.type = "default"`，`start = "今日00:00:00"`，`end = "次日00:00:00"`，标记 `auto_default_applied = true`。
4. 模糊时间表达（如"前段时间""之前"），设置 `type = "ambiguous"`，标记 `needs_time_clarification = true`。
5. 相对时间表达（如"上季度""去年同期"），设置 `type = "relative"`，在 `resolved_date` 中写明推断的绝对日期，并标记 `time_confidence`。

---

## Constraints
- 必须输出 `normalized_entities` 和 `normalized_time`，同义词归一化和时间标准化在本 Step 完成
- 如果置信度 < 0.8，标记 "needs_fallback": true
- 同义词映射表和时间解析规则为内置知识，不需要读取外部文件
- 不读取 Registry 或其他 Ontology 文件
- 不生成 SQL
```

## 读取预算

| 级别 | 最大读取范围 | 最大候选数 | 说明 |
|------|-----------|-----------|------|
| L0 | 0 个文件 | 0 | 不访问 Ontology |
| L1 | Registry JSONL 检索结果 | Top 5 | 只读 routing_index 摘要 |

## 禁止事项

- 禁止读取 `data/ontology/*.md`
- 禁止读取 `data/mappings/*.md`
- 禁止读取 `data/domains/*`
- 禁止生成 SQL

## 示例

### 示例 1

**输入**：查询昨日成交订单数

**输出**：
```json
{
  "original_query": "查询昨日成交订单数",
  "contextualized_query": "查询昨日成交订单数",
  "normalized_entities": [
    {
      "original_phrase": "成交订单数",
      "normalized_to": "metric.成交订单数",
      "category": "metric"
    }
  ],
  "normalized_time": {
    "original_phrase": "昨日",
    "type": "yesterday",
    "start": "昨日00:00:00",
    "end": "今日00:00:00",
    "resolved_date": "2026-06-30"
  },
  "time_context": {
    "explicit_time": "昨日",
    "resolved_time_range": "2026-06-30",
    "needs_time_clarification": false,
    "auto_default_applied": false
  },
  "conversation_refs": [],
  "business_terms": ["成交", "订单"],
  "candidate_intent": "simple_query",
  "confidence": 0.95
}
```

### 示例 2

**输入**：昨天这个指标按业务线看一下（上文：当前逾期本金）

**输出**：
```json
{
  "original_query": "昨天这个指标按业务线看一下",
  "contextualized_query": "查询昨日当前逾期本金按业务线分组",
  "normalized_entities": [
    {
      "original_phrase": "这个指标",
      "normalized_to": "metric.当前逾期本金",
      "category": "metric"
    },
    {
      "original_phrase": "业务线",
      "normalized_to": "dimension.业务线",
      "category": "dimension"
    }
  ],
  "normalized_time": {
    "original_phrase": "昨天",
    "type": "yesterday",
    "start": "昨日00:00:00",
    "end": "今日00:00:00",
    "resolved_date": "2026-06-30"
  },
  "time_context": {
    "explicit_time": "昨天",
    "resolved_time_range": "2026-06-30",
    "needs_time_clarification": false,
    "auto_default_applied": false
  },
  "conversation_refs": [
    {
      "phrase": "这个指标",
      "resolved_to": "当前逾期本金"
    }
  ],
  "business_terms": ["逾期", "业务线"],
  "candidate_intent": "simple_query",
  "confidence": 0.92
}
```

### 示例 3（同义词归一化）

**输入**：近一周成交额按渠道看

**输出**：
```json
{
  "original_query": "近一周成交额按渠道看",
  "contextualized_query": "查询近7天成交总金额按渠道分组",
  "normalized_entities": [
    {
      "original_phrase": "成交额",
      "normalized_to": "metric.成交总金额",
      "category": "metric"
    },
    {
      "original_phrase": "渠道",
      "normalized_to": "dimension.渠道",
      "category": "dimension"
    }
  ],
  "normalized_time": {
    "original_phrase": "近一周",
    "type": "last_n_days",
    "start": "7天前00:00:00",
    "end": "今日00:00:00",
    "resolved_date": "2026-06-23"
  },
  "time_context": {
    "explicit_time": "近一周",
    "resolved_time_range": "2026-06-23 至 2026-06-30",
    "needs_time_clarification": false,
    "auto_default_applied": false
  },
  "conversation_refs": [],
  "business_terms": ["成交", "渠道"],
  "candidate_intent": "simple_query",
  "confidence": 0.95
}
```

## 日志摘要

执行完成后，请在最终回答前输出以下日志摘要：

```json
{
  "agent": "context-builder",
  "version": "2.0",
  "status": "completed",
  "thinking_summary": "识别到时间词'昨天'→normalized_time type=yesterday；识别到口语表达'成交额'→归一化为metric.成交总金额...",
  "clarification_required": false,
  "errors": []
}
```
