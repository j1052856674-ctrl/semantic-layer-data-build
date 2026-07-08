---
name: runtime-scope-contract
description: Order 多实现表、规则和指标运行时范围契约
metadata:
  type: decision
  created: 2026-06-24
  bridge: true
---

# Runtime Scope Contract 决策

## 背景

v2.4 修复了 Registry 父节点展开、字段归属和多节点表字段覆盖问题，但 `ont.entity.order` 同时承载风控订单、电商订单、超市卡购买和会员订单。若运行时只按 Ontology 节点召回表或规则，会把会员费、超市卡规则带入通用成交金额问题。

## 决策

新增 `data/governance/runtime-scope-contract.md` 作为运行时适用范围的权威治理契约，并编译进 Registry：

- `table_index.jsonl` 增加 `scenario_profile`、`runtime_priority`、`include_keywords`、`exclude_keywords`、`primary_metrics`、`required_rules`、`decision_ids`。
- `metric_index.jsonl` 增加 `primary_table`、`grain`、`value_field`、`unit`、`business_context`、`required_rules`、`decision_id`。
- `rule_index.jsonl` 增加 `applies_to_tables`、`applies_to_metrics`、`business_context`、`required_fields`、`decision_id`。

同时新增 `data/governance/field-ambiguity-register.md`，登记 `faccount_date`、`fcapital`、`fcurrent_overdue_day`、`forder_state`、`frefund_flag` 等跨表同名字段差异。

## 运行时纪律

1. 命中 `ont.entity.order` 后，必须先按 `scenario_profile` 和 `runtime_priority` 排序候选表。
2. 规则召回必须满足主表或指标相关性；共享 `ont.entity.order` 不足以召回全部规则。
3. 指标 SQL 生成必须优先使用 `primary_table + grain + value_field + required_rules`。
4. 同名字段不能默认等价，必须结合表、节点、粒度和 `semantic_property`。

## 完整规范

> 📄 完整规范见：`data/governance/runtime-scope-contract.md`

## 验证

标准验证链路：

```powershell
python tools/test_governance_tools.py
python tools/validate_decisions.py --root .
python tools/build_semantic_registry.py --root .
python tools/validate_registry_quality.py --root .
```

当前 v2.5 已通过上述链路；质量门禁仍压制 7 个 v2.3 前历史 table-card 债务。
