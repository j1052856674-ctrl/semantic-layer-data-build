---
name: phase-2-routing-resolve
description: >
  路由解析子 Skill。输入 Ontology 命中结果，输出排序后的候选表清单 + 规则 + Decision ID。
  包含：物理表解析、字段解析、规则解析、JOIN 关系。
---

# Phase 2: 路由解析

## 输入

Phase 1 的输出结果。

## 输出

```json
{
  "tables": [
    {
      "physical_table": "dp_fk_mart.dsv_order_daily",
      "logical_table": "订单日汇总表",
      "role": "P0 核心表",
      "relevance": 50
    }
  ],
  "fields": ["total_amount", "fdate"],
  "rules": ["rule.order_trade_success", "rule.exclude_test_order"],
  "joins": []
}
```

## 调用方式

```python
from src.core.engine import ResolutionEngine
engine = ResolutionEngine()
spec = engine.resolve("昨天订单成交金额")
```

## 日志

输出到 `logs/YYYY-MM-DD/routing-resolve.log`

## 测试用例

见 `tests/test_phase_2.py`
