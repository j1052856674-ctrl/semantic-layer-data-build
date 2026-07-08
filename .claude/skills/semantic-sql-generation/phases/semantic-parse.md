---
name: phase-1-semantic-parse
description: >
  语义解析子 Skill（v3.1）。
  输入用户自然语言问题，输出 Ontology 命中结果 + 指标 + 维度。
  v3.1 新增：同义词归一化、Registry 校验。
---

# Phase 1: 语义解析（v3.1）

## 输入

```json
{"question": "昨天订单成交金额"}
```

## 输出

```json
{
  "keywords": ["昨天", "订单", "成交", "金额"],
  "ontology_targets": [
    {
      "node": "ont.entity.order",
      "type": "ontology_route",
      "confidence": "high",
      "reason": "命中关键词: ['订单']",
      "description": "..."
    }
  ],
  "metric_hits": [
    {
      "id": "metric.成交总金额",
      "name": "成交总金额",
      "match_score": 30
    }
  ],
  "dimension_hints": []
}
```

## v3.1 增强

### 1. 脚本同义词归一化

LLM 输出原始文本后，由 py 脚本进行确定性归一化：

```json
{
  "entities": [
    {"text": "成交订单"}
  ],
  "metrics": [
    {"text": "成交订单数"}
  ]
}
```

### 2. Registry 存在性校验

归一化后校验 Ontology/Metric ID 是否存在于 Registry 中：

| 场景 | 处理 |
|------|------|
| 单实体/指标错误 | 自动纠正（置信度 > 0.8） |
| 多实体/指标错误 | 阻断并提示用户 |
| 时间解析错误 | 降级为 py 时间解析 |

### 3. 回退机制

当 LLM 解析置信度 < 0.8 时：
1. 记录 LLM 解析结果到日志。
2. 回退到 py 脚本（keyword_parser + routing_matcher）。
3. py 脚本输出低置信度标记，供上层判断是否需人工确认。

## 调用方式

```python
from src.core.engine import ResolutionEngine

engine = ResolutionEngine()

# v3.1: 传入 LLM 解析结果（通过 --intent-file）
spec = engine.resolve_with_intent(
    question="昨天订单成交金额",
    intent_data={"entities": [...]}
)

# v3.0: 纯 py 解析（fallback）
spec = engine.resolve("昨天订单成交金额")
```

## 日志

输出到 `logs/YYYY-MM-DD/semantic-parse.log`

## 测试用例

见 `tests/test_resolve_with_intent.py`