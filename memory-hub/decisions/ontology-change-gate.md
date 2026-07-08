---
name: ontology-change-gate
description: Ontology 新增表和 AI Routing 变更准入门禁，防止表增长后的噪音与幻觉
metadata:
  type: decision
  created: 2026-06-24
  bridge: true
---

# Ontology 变更准入门禁

## 背景

表和字段数量增长后，AI 容易基于相似字段名误匹配，尤其是订单状态、金额、产品、业务线、逾期、会员费、退费等高频概念。仅增加 MD 文档会放大检索噪音，不能解决运行时幻觉。

## 决策

建立新增表和高风险路由的准入门禁：

1. 新增表先进入 `data/domains/*/tables/` 作为 Evidence。
2. 核心表必须有 `data/mappings/table-cards/*.md` 承接粒度、主键、Ontology 归属和字段切面判断。
3. 不确定口径进入 `data/governance/pending-decisions.md`，各层只引用 `Decision ID`。
4. 高风险路由必须引用 `rule.*` 或 `decision.*`，不能只写自然语言描述。
5. Registry 构建后必须运行 `tools/validate_registry_quality.py`。

## 落地

- 新增 `data/governance/ontology-change-gate.md`。
- 新增 `tools/validate_registry_quality.py`。
- 新增 `data/governance/registry-quality-baseline.json`，只登记 v2.3 前历史债务。
- 更新 `data/_ai-routing.md` 的高风险路由保护提示。

## 完整规范

> 📄 完整规范见：`data/governance/ontology-change-gate.md`

## 验证

标准命令：

```powershell
python tools/validate_decisions.py --root .
python tools/build_semantic_registry.py --root .
python tools/validate_registry_quality.py --root .
python tools/test_governance_tools.py
```

## 禁止动作

- 新增表直接进入 `_ai-routing.md`。
- 新增 registry 质量问题时直接加入 baseline 逃避修复。
- 用字段名相似性替代 table-card 和 Decision ID 消歧。
