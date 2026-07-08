# 语义层数据搭建 — 项目记忆索引

> 最后更新: 2026-06-26

## 启动必读

- [memory-spec](MEMORY-SPEC.md) — memory-hub 写入、索引、桥接与归档规范
- [architecture-map](arch/architecture-map.md) — 项目架构图：文件结构、数据流、核心模块
- [project-status](status/project-status.md) — 项目状态：当前阶段、已完成事项、待办
- [semantic-layer-governance-skill](decisions/semantic-layer-governance-skill.md) — 语义层治理 Skill 能力归属与使用边界
- [skill-capability-matrix](decisions/skill-capability-matrix.md) — 项目本地 Skills 能力矩阵、调用路由与权威边界
- [run-centric-logging](decisions/run-centric-logging.md) — Run-Centric 统一日志采集方案（三层兜底、防幻觉）
- [github-publish-boundary](decisions/github-publish-boundary.md) — GitHub 发布边界：只上传脚本、方法论、Skill 与通用治理模板

## 按需读取

- [ai-routing-design](decisions/ai-routing-design.md) — AI 问数路由设计决策
- [cross-domain-association](decisions/cross-domain-association.md) — 多域归属处理规则
- [skill-llm-split-decision](decisions/skill-llm-split-decision.md) — 脚本与 LLM 分工
- [llm-py-hybrid-architecture](decisions/llm-py-hybrid-architecture.md) — v3.0 LLM + py 混合架构决策（DECISION-2026-0701-001）
- [ontology-registry-layering](decisions/ontology-registry-layering.md) — Ontology/Mapping/Analytics/Registry 分层设计决策
- [ontology-governance-decision-source](decisions/ontology-governance-decision-source.md) — Ontology 待确认项单一事实源与 Decision ID 治理
- [ontology-change-gate](decisions/ontology-change-gate.md) — 新增表和高风险 AI Routing 进入 Registry 前的质量门禁
- [table-evidence-layer-slimming](decisions/table-evidence-layer-slimming.md) — 表资产瘦身为 Evidence 证据层的重构决策
- [ontology-chain-diagnostics](lessons/ontology-chain-diagnostics.md) — 链路测试发现的父子节点、字段归属和多节点表修复经验
- [runtime-scope-contract](decisions/runtime-scope-contract.md) — Order 多实现表、规则和指标运行时范围契约
- [text-to-sql-runtime-plan-review](reviews/review-20260626-text-to-sql-runtime-plan.md) — Text-to-SQL Runtime 方案评审与风险结论
- [atomic-layer-table-review](../data/designs/atomic-layer/atomic-layer-table-review-20260624.md) — 原子层表资产保留/重构盘点与优先级
- [recommended-atomic-table-list](../data/designs/atomic-layer/recommended-atomic-table-list-20260624.md) — 推荐生成原子表清单、虚拟表名与字段来源映射
- [ontology-modeling-anti-patterns](lessons/ontology-modeling-anti-patterns.md) — 从表级知识库升级 Ontology 时的反模式与防范
- [powershell-markdown-escaping-lessons](lessons/powershell-markdown-escaping-lessons.md) — PowerShell 写 Markdown 反引号/句柄踩坑

## 当前推荐入口

- Runtime / Text-to-SQL 改造：先读 `status/project-status.md`，再读 `decisions/runtime-scope-contract.md`，必要时回读 `../data/governance/text-to-sql-runtime-final-plan.md`

## 评审记录

评审报告默认按需读取，不再全部作为启动记忆。历史报告位于 [reviews/](reviews/)。

- [review-20260703-api-design-unified-v4.0](reviews/review-20260703-api-design-unified-v4.0.md) — API 设计文档 v4.0 深度评审：2 项严重缺陷 + 6 项高风险问题，不建议直接进入编码
