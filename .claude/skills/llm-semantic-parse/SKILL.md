---
name: llm-semantic-parse
description: >
  LLM 语义解析 Skill（v3.1）。
  将用户自然语言问句解析为结构化意图（StructuredIntent）。
  v3.1 变更：LLM 只输出原始文本，归一化由 py 脚本完成。
---

# LLM Semantic Parse Skill（v3.1）

## 核心变更（v3.1）

**v3.0**: LLM 输出 `normalized` Ontology 节点
**v3.1**: LLM 只输出原始 `text`，归一化由 py 脚本完成

```json
{
  "intent": "aggregate",
  "entities": [
    {"text": "成交订单"}
  ],
  "metrics": [
    {"text": "成交订单数"}
  ],
  ...
}
```

## 核心原则

1. **只解析，不生成 SQL**：LLM 只做语义理解，不做 SQL 拼装。
2. **只输出原始文本**：LLM 不输出 `normalized`，只输出 `text`
3. **结构化输出**：输出必须是严格格式的 JSON，禁止自由文本。
4. **同义词识别**："逾期天数"、"超期天数"、"晚还天数" → 识别为同一语义，但**不映射到 Ontology 节点**。
5. **时间标准化**：将自然语言时间转换为标准格式（yesterday/this_month/last_7_days 等）。
6. **置信度评分**：对每个解析结果给出 0.0~1.0 的置信度。

## 输入

```text
用户问句（中文自然语言）
```

## 输出

```json
{
  "intent": "aggregate",
  "entities": [
    {"text": "成交订单"}
  ],
  "time_context": {
    "explicit_time": "昨天",
    "time_type": "yesterday"
  },
  "metrics": [
    {"text": "成交订单数"}
  ],
  "dimensions": [
    {"text": "业务线"}
  ],
  "confidence": 0.95
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `intent` | string | `query` / `aggregate` / `compare` / `trend` |
| `entities` | array | 提取的业务实体，`text` 是原文 |
| `time_context.explicit_time` | string | 用户提到的时间词原文 |
| `time_context.time_type` | string | 标准化时间类型（见下表） |
| `metrics` | array | 用户要查询的指标（原文） |
| `dimensions` | array | 用户要分组的维度（原文） |
| `confidence` | float | LLM 对解析结果的置信度 0.0~1.0 |

### time_type 标准

| time_type | 示例 |
|-----------|------|
| `yesterday` | 昨天、昨日 |
| `today` | 今天 |
| `this_week` | 本周 |
| `this_month` | 本月 |
| `last_month` | 上月 |
| `last_7_days` | 最近7天 |
| `last_30_days` | 最近30天 |
| `custom` | 其他明确时间范围 |
| `none` | 未指定时间 |

## Few-shot 示例

### 示例 1

**输入**：查询昨日成交订单数

**输出**：
```json
{
  "intent": "aggregate",
  "entities": [
    {"text": "成交订单"}
  ],
  "time_context": {
    "explicit_time": "昨天",
    "time_type": "yesterday"
  },
  "metrics": [
    {"text": "成交订单数"}
  ],
  "dimensions": [],
  "confidence": 0.95
}
```

### 示例 2

**输入**：按业务线统计最近7天成交总金额

**输出**：
```json
{
  "intent": "aggregate",
  "entities": [
    {"text": "成交"}
  ],
  "time_context": {
    "explicit_time": "最近7天",
    "time_type": "last_7_days"
  },
  "metrics": [
    {"text": "成交总金额"}
  ],
  "dimensions": [
    {"text": "业务线"}
  ],
  "confidence": 0.93
}
```

### 示例 3（同义词识别，但不映射）

**输入**：查询当前超期天数大于30天的订单

**输出**：
```json
{
  "intent": "query",
  "entities": [
    {"text": "超期天数"}
  ],
  "time_context": {
    "explicit_time": "当前",
    "time_type": "none"
  },
  "metrics": [
    {"text": "当前逾期天数"}
  ],
  "dimensions": [],
  "confidence": 0.85
}
```

> 注：LLM 识别 "超期天数" 与 "逾期天数" 语义相近，但**不输出 normalized**。归一化由 py 脚本完成。

## 与 py 脚本的交互

### v3.1 流程

```
用户问句
    │
    ▼
┌─────────────────────────────┐
│ Phase 1: LLM 语义解析       │  ← 当前 Skill
│ └─ 输出原始文本（text）      │
└─────────────────────────────┘
    │
    ▼
┌─────────────────────────────┐
│ Phase 1.5: 脚本同义词归一化  │  ← py
│ └─ text → normalized        │
│ └─ Registry 存在性校验      │
└─────────────────────────────┘
    │
    ▼
  ...
```

### 方式 1：文件管道（推荐）

```bash
# Skill 执行解析，输出 JSON 到文件
claude skill llm-semantic-parse "查询昨日成交订单数" > /tmp/intent.json

# py 脚本读取 JSON，继续执行
python src/core/engine.py --intent-file /tmp/intent.json
```

### 方式 2：直接调用（开发调试）

```python
from src.parsers.py_semantic_parser import parse_with_py

# py 脚本读取 Skill 输出
intent = parse_with_py("查询昨日成交订单数", registry=registry)
print(intent.to_dict())
```

## 禁止事项

- **禁止生成 SQL**：SQL 生成由 py 脚本负责，LLM 只输出结构化意图。
- **禁止输出 normalized**：LLM 只输出原始 `text`，`normalized` 由 py 脚本完成。
- **禁止编造数据**：Ontology 节点、指标名禁止自由发明。
- **禁止输出自由文本**：输出必须是严格 JSON 格式。
- **禁止忽略时间**：必须解析时间，未指定时间时 `time_type` 设为 `none`。

## 回退机制

当 LLM 解析置信度 < 0.8 时：

1. 记录 LLM 解析结果到日志。
2. 回退到 py 脚本（keyword_parser + routing_matcher）。
3. py 脚本输出低置信度标记，供上层判断是否需人工确认。