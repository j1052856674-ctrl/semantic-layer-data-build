---
name: semantic-layer-governance-skill
description: 新增 semantic-layer-governance Skill 的能力归属与使用边界
metadata:
  type: decision
  created: 2026-06-17
  bridge: true
---

# Semantic Layer Governance Skill

## 能力归属

- `ontology-modeling` 负责从表、SQL、字段字典拆出 Ontology / Mapping / Analytics / Registry 的建模方法。
- `semantic-layer-governance` 负责语义层项目的治理维护：表证据瘦身、Decision ID 台账、跨层同步、决策校验、Registry 验证。
- `semantic-layer-governance` 也负责原子语义层重构规划：Evidence-first、瘦核心事实表、可插拔切面表、候选逻辑维度登记、无效字段分级治理，以及推荐生成表清单的治理口径。

## 新 Skill 位置

`E:/语义层数据搭建/.agents/skills/semantic-layer-governance/`

## 触发场景

用户要求统一待确认项、表资产瘦身、domains 证据层治理、表到 Ontology 归属卡、原子层表资产盘点、推荐生成原子表清单、订单核心表与切面表规划、无效字段治理、同步 Ontology/Mapping/Analytics/Routing、构建或校验 semantic registry、防止确认项多处不一致时使用。

## 原子语义层方法论

- 先保留原始证据，再识别稳定原子事实；“不保留”只表示不作为原子主入口，不代表删除物理源表或 Evidence。
- 核心事实表保持瘦，只放稳定、通用、高频字段。
- 会员、超市卡、退款等垂直属性默认进订单切面表，不全部塞进订单核心表。
- 产品、商户、活动等维度先登记为 `logical_dim_*`，没有权威主数据/业务字典时不默认物理化。
- 会员状态、卡余额等只有在需要独立生命周期或时间轴查询时，才升级为 State/Event。
- 无效字段先分级标记为 `technical`、`low_value`、`deprecated`、`sensitive`、`pending_review` 等，再由业务确认是否剔除。
- 原子层负责治理，服务层/应用层可按场景拼宽视图。

## 资源

- `scripts/validate_decisions.py`: 可复制到项目 `tools/` 的 Decision ID 引用校验器。
- `references/table-evidence-template.md`: 轻量表证据卡模板。
- `references/pending-decisions-template.md`: 决策台账模板。

## 验证

- `quick_validate.py .agents/skills/semantic-layer-governance` 已通过。
- `.agents/skills/semantic-layer-governance/scripts/validate_decisions.py --root .` 已通过。
