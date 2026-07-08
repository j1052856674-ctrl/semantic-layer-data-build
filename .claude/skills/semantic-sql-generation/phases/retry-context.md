---
name: phase-4.5-retry-context
description: >
  结构化重试子 Skill。
  区分可重试/不可重试错误，重试 2 次失败后返回降级方案。
---

# Phase 4.5: 结构化重试（v3.1）

## 核心设计

```
SQL 验证
    │
    ▼
┌─────────────────────────────┐
│ ErrorClassifier              │
│ ├─ 可重试错误 → 自动修复      │
│ │   ├─ 语法错误               │
│ │   ├─ 缺少 GROUP BY          │
│ │   ├─ 字段前缀缺失            │
│ │   └─ 类型不匹配              │
│ └─ 不可重试错误 → 直接阻断    │
│     ├─ 表不存在（Registry 错误）│
│     ├─ 字段不存在              │
│     ├─ 无效分区                │
│     └─ 权限不足                │
└─────────────────────────────┘
    │
    ▼
┌─────────────────────────────┐
│ RetryContext                 │
│ ├─ 最多重试 2 次              │
│ └─ 失败 → 降级方案            │
└─────────────────────────────┘
```

## 降级方案输出

```sql
-- 系统自动生成遇到困难，请人工调整以下 SQL
-- 原始问句: 查询昨日成交订单数按业务线
-- 命中表: dp_fk_mart.fkfx_order_detail
-- 失败原因: 连续2次重试未能通过验证

SELECT *
FROM dp_fk_mart.fkfx_order_detail
WHERE 1=1
  -- 请补充时间过滤条件
  -- 请补充业务规则
```

## 调用方式

```python
from src.core.retry_context import RetryContext
from src.core.error_classifier import ErrorClassifier

retry_ctx = RetryContext()
result = retry_ctx.attempt(sql, spec, validator_func)

# result:
# {
#   "status": "success" | "blocked" | "fallback",
#   "sql": "...",
#   "message": "...",
#   "attempts": 2,
#   "retry_history": [...]
# }
```