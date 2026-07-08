---
name: ontology-modeling-anti-patterns
description: 从表级知识库升级 Ontology 时的反模式与防范
metadata:
  type: lesson
  created: 2026-06-17
  bridge: true
---

# Ontology 建模反模式

## 反模式一：把表名直接当 Entity

现象：`用户风险分层表`、`用户账单宽表`、`客服通话识别结果表` 被直接当成业务实体。

问题：宽表通常是状态快照、事件投影或观测结果，不是业务世界里的稳定主体。

修正：先判断表承载的是 Entity、State、Event、Case、Observation 还是 Rule；旧表级 MD 只作为证据层。

## 反模式二：把指标塞进 Ontology

现象：把逾期率、订单金额、下单率等分析概念混入本体层。

问题：会混淆“业务世界是什么”和“如何分析/聚合”，导致 AI 路由和 SQL 生成边界不清。

修正：指标、维度、特征、衍生视图统一放入 `data/analytics/`。

## 反模式三：让 AI 直接读全量 MD 搜答案

现象：大型项目中希望 AI 在几百张表、几万字段的 MD 中直接理解并生成 SQL。

问题：上下文不可控，容易漏召回、误匹配、慢且不可验证。

修正：将 MD 编译成 `data/semantic-registry/*.jsonl`，运行时先查 registry，再打开命中文档。

