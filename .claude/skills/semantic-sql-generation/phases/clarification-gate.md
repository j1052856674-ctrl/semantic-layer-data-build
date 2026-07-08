---
name: phase-2.5-clarification-gate
description: >
  澄清门增强子 Skill。
  在路由解析后、SQL 构建前进行质量门禁：时间豁免、歧义检测、数据新鲜度检查。
---

# Phase 2.5: 澄清门（v3.1）

## 增强内容

v3.1 相比 v3.0 新增：
1. **time_policy 配置化**（从代码移到 `ontology_nodes.jsonl`）
2. **数据新鲜度检查**（最新分区完整度/延迟）

## 检查项

| 检查项 | 说明 | 来源 |
|--------|------|------|
| 时间豁免 | 是否自动使用最新分区 | `ontology_nodes.time_policy` |
| Ontology 歧义 | 多个相近 Ontology 节点 | routing_hits 分数差 |
| 表歧义 | 多张表相关性接近 | table relevance 差 |
| JOIN 可信度 | 低可信度 JOIN 警告 | `join_graph.confidence` |
| 指标歧义 | 多个相近指标 | metric match_score 差 |
| 绝对置信度 | 匹配置信度 < 10 阻断 | routing_hits top score |
| **数据新鲜度** | **最新分区完整度/延迟** | **table_index.partition_metadata** |

## time_policy 配置

```json
{
  "id": "ont.state.user_profile_snapshot",
  "time_policy": "latest_snapshot_default",
  "time_policy_config": {
    "default_partition_strategy": "latest_available",
    "max_staleness_hours": 24,
    "require_completeness_check": true
  }
}
```

| time_policy | 说明 | 示例 |
|-------------|------|------|
| `explicit_required` | 必须明确时间，否则阻断 | 账单、订单明细 |
| `latest_snapshot_default` | 自动使用最新分区 | 用户画像、风险等级 |
| `not_applicable` | 不适用时间过滤 | 配置表 |

## 数据新鲜度检查

```python
from src.clarification.data_freshness_checker import DataFreshnessChecker

checker = DataFreshnessChecker(registry)
result = checker.check_freshness("dp_fk_mart.fkfx_order_detail")

# result:
# {
#   "is_fresh": False,
#   "latest_partition": "2026-06-30",
#   "completeness": 0.60,
#   "delay_hours": 3,
#   "recommendation": "explicit_required",
#   "reason": "最新分区数据完整度仅 60%"
# }
```

## 降级策略

当数据新鲜度不足时：
1. 标记 `auto_default_applied` = False
2. 设置 `needs_time_clarification` = True
3. 提示用户："最新分区数据不完整，请明确指定时间范围"