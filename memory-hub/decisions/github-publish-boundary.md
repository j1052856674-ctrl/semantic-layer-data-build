---
name: github-publish-boundary
description: GitHub 发布边界：只上传脚本、方法论、Skill 与通用治理模板，不上传生产数据和具体业务方案
metadata:
  type: decision
  created: 2026-06-24
  updated: 2026-06-24
  bridge: true
---

# GitHub 发布边界

本项目若同步到 GitHub，默认只同步可复用方法论、脚本、Skill、模板和通用治理规则。生产数据、真实表字段、推荐生成表清单和具体业务方案不上传。

## 可以上传

| 类型 | 示例 | 条件 |
|---|---|---|
| 本地 Skill 方法论 | `.agents/skills/*/SKILL.md` | 不含真实生产表字段明细或客户数据 |
| 通用脚本 | `tools/validate_decisions.py`、`tools/build_semantic_registry.py`、`tools/validate_registry_quality.py` | 不内置生产表名白名单或敏感口径 |
| 通用治理模板 | `data/domains/_table-evidence-template.md`、`data/governance/ontology-change-gate.md` | 模板化、可复用、无真实数据 |
| Skill 能力矩阵 | `memory-hub/decisions/skill-capability-matrix.md` | 保持抽象能力边界，不展开具体业务表方案 |
| 抽象方法论决策 | Evidence-first、Decision ID、Registry 分层原则 | 去除真实表名、字段名和业务指标细节 |

## 不上传

| 类型 | 示例 | 原因 |
|---|---|---|
| 推荐生成表清单 | `data/governance/recommended-atomic-table-list-*.md` | 含真实表名、字段名、业务拆表方案 |
| 原子层表资产盘点方案 | `data/governance/atomic-layer-table-review-*.md` | 含具体表保留/重构判断 |
| 生产证据层 | `data/domains/` | 含真实表结构、字段、枚举和 SQL |
| table-card | `data/mappings/table-cards/` | 含表到 Ontology 归属判断和业务口径 |
| Registry 产物 | `data/semantic-registry/` | 编译后可能暴露完整表字段索引 |
| 待确认台账 | `data/governance/pending-decisions.md` | 含具体业务口径和相关文件路径 |
| 字段歧义登记 | `data/governance/field-ambiguity-register.md` | 含真实字段名和差异说明 |
| 运行时范围契约 | `data/governance/runtime-scope-contract.md` | 含具体表、指标、规则适用范围 |
| 项目状态/过程记录 | `memory-hub/status/`、`progress.md`、`findings.md`、`task_plan.md` | 可能包含真实表名、字段名和阶段性方案 |
| 原始数据与导出文件 | Excel、CSV、样例数据、生产导出 | 敏感和合规风险 |
| 凭据和本地运行态 | API Key、连接串、Cookie、settings、cache | 安全红线 |

## 发布前检查

发布或提交前必须执行：

1. 检查 `.gitignore` 是否仍覆盖推荐清单、生产证据层、table-card、Registry 和状态记录。
2. 搜索真实生产表名前缀、字段名前缀、内部库名和业务敏感词。
3. 确认上传资产只包含方法论、模板、脚本和抽象规则。
4. 若需要发布某个方案文件，先做脱敏副本，不直接发布原文件。

## 默认策略

如果不确定是否能上传，默认不上传。先抽象成模板或方法论，再单独评审。
