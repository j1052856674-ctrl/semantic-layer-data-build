---
name: phase-5-safe-output
description: >
  安全输出子 Skill。
  使用填空式 Prompt 生成自然语言摘要，SafetyCheck 验证数值篡改。
---

# Phase 5: 安全输出（v3.1）

## 核心设计

```
SQL 查询结果
    │
    ▼
┌─────────────────────────────┐
│ 填空式 Prompt               │
│ ├─ 指标名称                  │
│ ├─ 指标值                    │
│ ├─ 时间范围                  │
│ └─ 分组维度                  │
└─────────────────────────────┘
    │
    ▼
┌─────────────────────────────┐
│ LLM 生成自然语言            │
│ （受约束：禁止编造数据）     │
└─────────────────────────────┘
    │
    ▼
┌─────────────────────────────┐
│ SafetyCheck                  │
│ ├─ 数值篡改检测              │
│ ├─ 事实编造检测             │
│ └─ 敏感信息检测             │
└─────────────────────────────┘
    │
    ▼
受约束的自然语言摘要
```

## 填空式 Prompt

```
给你以下结构化数据，请生成一段不超过3句话的自然语言描述。
要求：不得添加以下数据中未出现的任何数字或事实。

指标名称：{metric_name}
指标值：{metric_value}
时间范围：{time_range}
分组维度：{dimensions}
其他说明：{annotations}

请填空：
```

## SafetyCheck 验证

```python
from src.validation.safety_check import SafetyCheck

checker = SafetyCheck()
result = checker.check(llm_output, ground_truth)

# result:
# {
#   "passed": False,
#   "issues": ["摘要中数字 1243 未出现在原始结果中"],
#   "suggested_action": "reject"
# }
```