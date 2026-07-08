---
name: phase-4-validate
description: >
  验证子 Skill。输入 SQL + 规则 + 约束，输出验证报告。
  包含：分区字段检查、字段单位检查、规则覆盖检查。
---

# Phase 4: 验证

## 输入

Phase 3 的 SQL 输出。

## 输出

```json
{
  "status": "pass",
  "checks": [
    {"check": "分区字段过滤", "status": "pass"},
    {"check": "字段单位确认", "status": "pass"},
    {"check": "规则覆盖", "status": "pass"}
  ]
}
```

## 调用方式

```python
from src.core.engine import ResolutionEngine
engine = ResolutionEngine()
spec = engine.resolve("昨天订单成交金额")
```

## 日志

输出到 `logs/YYYY-MM-DD/validate.log`

## 测试用例

见 `tests/test_phase_4.py`
