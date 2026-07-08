---
name: table-evidence-layer-slimming
description: 表资产从语义层大杂烩降级为 Evidence 证据层的重构原则
metadata:
  type: decision
  created: 2026-06-17
  bridge: true
---

# 表证据层瘦身决策

## 背景

项目早期希望表资产文件直接作为语义层，因此 `data/domains/*/tables/*.md` 中包含字段、枚举、业务视图、口径、同义词、指标、SQL 示例等 11 章内容。Ontology v2.1 分层后，这会导致 Evidence / Mapping / Ontology / Analytics 职责混淆。

## 决策

`data/domains` 只保留表级证据：基础信息、字段清单、原始枚举/分段证据、真实 SQL/使用证据、Ontology 归属摘要和 Decision ID 引用。完整归属判断进入 `data/mappings/table-cards/`，指标进入 `data/analytics/`，规则进入 `data/ontology/rules/` 与 `data/mappings/rule-to-sql.md`。

## 落地样板

- `data/domains/membership/tables/会员VIP订单明细表.md` 已瘦身为轻量证据卡。
- `data/mappings/table-cards/vip_order_detail.md` 承接完整表到 Ontology 归属判断。
- `data/domains/_table-evidence-template.md` 成为后续新增表证据模板。
- `data/domains/user-credit/tables/用户账单宽表.md`、`data/domains/user-credit/tables/用户购买超市卡明细表.md`、`data/domains/order/tables/电商订单整合宽表.md` 已继续瘦身为轻量 Evidence 证据卡。
- `data/mappings/table-cards/giftcard_purchase_detail.md` 承接超市卡购买明细表到 Ontology 的归属判断。
- `data/domains/README.md` 明确 domains 是 Evidence / Physical 层。

## 关键理由

表是证据容器，不是本体本身。保留字段事实和来源证据，避免表资产继续承担语义判断、指标定义和 AI 路由三种职责。
