---
name: ontology-governance-decision-source
description: Ontology v2.1 后待确认项单一事实源与跨层同步机制
metadata:
  type: decision
  created: 2026-06-17
  bridge: true
---

# Ontology 待确认项治理决策

## 背景

Ontology v2.1 后，待确认项分散在 `domains` 表证据、`mappings/table-cards`、`ontology/rules`、`analytics`、`_ai-routing` 中，容易出现业务确认后只改一处、其他层仍保留旧口径的问题。

## 决策

建立 `data/governance/pending-decisions.md` 作为待确认项唯一事实源。跨层待确认项必须分配稳定 `Decision ID`，各层文件只引用 ID，不重复维护完整结论。

## 落地

- 新增 `data/governance/pending-decisions.md`，首批 17 个 Decision ID。
- 新增 `tools/validate_decisions.py`，校验引用是否存在、台账相关文件路径是否存在。
- Registry 构建前运行：`python tools/validate_decisions.py --root .`。
- 业务确认后先改台账状态和权威结论，再按“相关文件”同步 Ontology / Mapping / Analytics / Routing。

## 关键理由

待确认项是跨层治理问题，不属于任意单一层。用 Decision ID 作为稳定引用，可以避免中文问题描述漂移造成漏改。

## 指针

- `data/governance/pending-decisions.md`
- `tools/validate_decisions.py`
- `data/mappings/table-cards/*.md`
- `data/ontology/rules/business-rules.md`
