---
name: phase-1.5-synonym-normalization
description: >
  脚本同义词归一化子 Skill。
  将 LLM 输出的原始文本映射到标准 Ontology 节点，并进行 Registry 存在性校验。
---

# Phase 1.5: 脚本同义词归一化（v3.1）

## 核心原则

LLM 只管给出原始 entity 文本，**归一化由脚本根据同义词库完成**。

## 输入

Phase 1 的输出（LLM 原始解析结果）：

```json
{
  "intent": "aggregate",
  "entities": [
    {"text": "成交订单"}
  ],
  "time_context": {"explicit_time": "昨天", "time_type": "yesterday"},
  "metrics": [{"text": "成交订单数"}],
  "dimensions": [{"text": "业务线"}],
  "confidence": 0.95
}
```

## 处理流程

```
LLM 原始输出
    │
    ▼
┌─────────────────────────────┐
│ SynonymNormalizer           │
│ ├─ 直接匹配 canonical        │
│ ├─ 别名匹配                  │
│ └─ 模糊匹配（编辑距离）      │
└─────────────────────────────┘
    │
    ▼
┌─────────────────────────────┐
│ IntentValidator              │
│ ├─ 校验 Ontology ID 存在性   │
│ ├─ 校验 Metric ID 存在性     │
│ ├─ 自动纠错（模糊匹配）        │
│ └─ 阻断（如果无法纠正）        │
└─────────────────────────────┘
    │
    ▼
归一化后的 StructuredIntent
```

## 输出

```json
{
  "intent": "aggregate",
  "entities": [
    {"text": "成交订单", "normalized": "ont.entity.order"}
  ],
  "metrics": [
    {"text": "成交订单数", "id": "metric.成交订单数"}
  ],
  "validation": {
    "valid": true,
    "auto_corrected": {},
    "warnings": []
  }
}
```

## 调用方式

```python
from src.parsers.synonym_normalizer import SynonymNormalizer
from src.parsers.intent_validator import IntentValidator
from src.registry import Registry

registry = Registry()
normalizer = SynonymNormalizer(registry=registry)
validator = IntentValidator(registry=registry)

# Normalize
normalized = normalizer.normalize_entity("成交订单")
# → "ont.entity.order"

# Validate
result = validator.validate(intent_data)
# → {"valid": true, "errors": [], "auto_corrected": {}}
```

## 同义词库

- 文件：`data/semantic-registry/synonyms.jsonl`
- 来源：从 `routing_index` + `ontology_nodes` 自动提取
- 维护：每次 Registry 更新时同步审查

## 阻断策略

| 场景 | 处理 | 示例 |
|------|------|------|
| 单实体/指标错误 | 自动纠正（置信度 > 0.8） | `ont.entity.ordre` → `ont.entity.order` |
| 多实体/指标错误 | 阻断并提示用户 | "存在多个无法识别的实体" |
| 时间解析错误 | 降级为 py 时间解析 | `time_type` → `"none"` |

## 回退机制

当 LLM 解析置信度 < 0.8 或 Registry 校验失败时：
1. 记录 LLM 解析结果到日志。
2. 回退到 py 脚本（keyword_parser + routing_matcher）。
3. py 脚本输出低置信度标记，供上层判断是否需人工确认。