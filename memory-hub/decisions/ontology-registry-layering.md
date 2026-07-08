---
name: ontology-registry-layering
description: Ontology/Mapping/Analytics/Registry 分层设计决策
metadata:
  type: decision
  created: 2026-06-17
  bridge: true
---

# Ontology / Registry 分层设计决策

## 背景

原项目产物主要是表级 MD 与 Excel 补全流程，能做人读知识库，但不足以支撑大型项目中的 AI 精准查询、指标归因和 text-to-SQL。

## 决策

将语义资产拆成四层：

| 层 | 职责 | 目录 |
|---|---|---|
| 表级证据层 | 物理表、字段、字段含义、PII、枚举 | `data/domains/*/tables/*.md` |
| Ontology 层 | Entity / State / Event / Case / Observation / Rule | `data/ontology/` |
| Mapping 层 | 表/字段/规则到 ontology 的映射 | `data/mappings/` |
| Analytical 层 | Metric / Dimension / Feature / Derived View | `data/analytics/` |
| Registry 层 | AI 可检索机器索引 | `data/semantic-registry/` |

## 理由

- AI 不应直接读取全量 MD 做盲猜，而应先查 registry，再按命中打开少量证据文档。
- Ontology 只负责“业务世界是什么”，指标、维度、衍生视图放入 Analytical Layer。
- Mapping 是表世界和 ontology 世界之间的翻译层，避免把 JOIN、SQL、表名混入本体关系。

## 当前落地

- `data/ontology/ontology-model.md` 已建立当前项目业务本体总图。
- `data/mappings/table-to-ontology.md`、`field-to-ontology.md`、`rule-to-sql.md` 已建立。
- `data/analytics/*.md` 已建立。
- `tools/build_semantic_registry.py` 已生成 `data/semantic-registry/*.jsonl`。

