---
name: ontology-chain-diagnostics
description: Ontology 链路测试后发现的 Registry 匹配、字段归属和父子节点展开问题
metadata:
  type: lesson
  created: 2026-06-24
  bridge: true
---

# Ontology 链路诊断经验

## 触发场景

当链路测试发现“Ontology 命中了但表为空”“字段无法按节点聚合排序”“同一表映射多个节点但字段都归到一个节点”时，必须优先检查 Registry 构建逻辑，而不是只调整路由文案。

## 已确认问题

1. 父节点路由到 `ont.case.complaint` 时，表索引只挂在 `ont.case.complaint.external/internal`，如果运行时只做精确匹配会查不到表。
2. `用户账单宽表 / 订单还款状态日快照` 在 `table-to-ontology.md` 中使用复合逻辑名，而证据文件中逻辑名是 `用户账单宽表`，旧构建逻辑只按完整逻辑名匹配，导致 backtrack_day 50 个字段缺 `ontology_node`。
3. `会员VIP订单明细表` 同时映射 `ont.entity.order` 和 `ont.state.membership`，旧构建逻辑只取表级第一个节点，导致会员状态字段无法归到 membership 节点。

## 修复策略

- `table_index` 输出 `ontology_nodes` 和 `ontology_ancestors`，支持父节点展开。
- `build_field_index` 使用逻辑表名、物理表名、复合逻辑名拆分项和文件 stem 做别名匹配。
- `field-to-ontology.md` 的显式字段映射可以覆盖表级主节点，用于多节点表的字段归属。
- `validate_registry_quality.py` 增加字段节点覆盖和父节点展开检查。

## 禁止动作

- 不要把父节点查不到表的问题只靠 `_ai-routing.md` 写多个路由条目解决。
- 不要为了修多节点表，把整张表的所有字段都复制到多个 Ontology 节点。
- 不要忽略复合逻辑名和证据文件逻辑名不一致的问题。

## 验证方式

```powershell
python tools/build_semantic_registry.py --root .
python tools/validate_registry_quality.py --root .
python tools/test_governance_tools.py
```

关键期望：

- `field_index` 缺 `ontology_node` 数量为 0。
- `fkfx_order_backtrack_day` 50 个字段均归到 `ont.state.order_repayment_snapshot`。
- `会员VIP订单明细表` 至少会员状态、有效期、续费、退费字段归到 `ont.state.membership`。
- `ont.case.complaint.external/internal` 的 `ontology_nodes` 包含父节点 `ont.case.complaint`。
