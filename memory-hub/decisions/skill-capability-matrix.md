---
name: skill-capability-matrix
description: 项目本地 Skills 能力矩阵、权威边界与调用顺序
metadata:
  type: decision
  created: 2026-06-24
  updated: 2026-06-24
  bridge: true
---

# Skill 能力矩阵

本矩阵是项目内 Skill 能力归属的权威索引。目标是避免多个 Skill 重复实现同一能力，减少“该用哪个 Skill”的判断成本。

## 总览

| Skill | 阶段定位 | 权威能力 | 典型输入 | 典型输出 | 不负责 |
|---|---|---|---|---|---|
| `semantic-induction` | Phase 1：表级证据归纳 | 从原始 Excel/CSV/TXT/字段清单生成表级 Evidence MD | 字段字典、表结构、业务描述、待补充 Excel | `data/domains/*/tables/*.md`、待确认 Excel、字段语义补全 | 不直接产出 Ontology 节点、不做原子层表重构决策 |
| `ontology-modeling` | Phase 2：Ontology / Mapping / Analytics 建模 | 从 Evidence 识别 Entity/State/Event/Case/Observation/Rule，并生成映射与分析层 | 已有 Evidence、SQL、table-card、业务规则 | `data/ontology/`、`data/mappings/`、`data/analytics/`、Registry 构建建议 | 不维护 Decision 台账、不绕过 Evidence 直接定论 |
| `semantic-layer-governance` | 横向治理：资产边界、决策、质量门禁 | Evidence 瘦身、Decision ID、table-card、Registry 校验、原子层表资产规划、无效字段治理 | 现有语义资产、待确认项、推荐表清单、治理问题 | `data/governance/*`、table-card 方案、原子层推荐清单、校验结果、状态记忆 | 不做原始字段归纳；不替代 Ontology 建模主体判断 |

## 调用路由

| 用户意图 / 任务 | 首选 Skill | 协作 Skill | 说明 |
|---|---|---|---|
| “给你一批表结构/字段字典，生成语义层 MD” | `semantic-induction` | `ontology-modeling` | 先产出 Evidence，再进入 Ontology 建模。 |
| “做 Ontology 建模 / 从表拆 Entity/Event/State” | `ontology-modeling` | `semantic-layer-governance` | 建模为主；若涉及待确认项、跨层同步、Registry 门禁，再调用治理。 |
| “表资产瘦身 / domains 证据层治理” | `semantic-layer-governance` | `ontology-modeling` | 治理 Skill 负责 Evidence 边界和 Decision ID。 |
| “哪些表保留，哪些表重构” | `semantic-layer-governance` | `ontology-modeling` | 产出原子层表资产盘点、推荐生成清单和处理等级。 |
| “订单核心表要不要放会员/超市卡/退款字段” | `semantic-layer-governance` | `ontology-modeling` | 使用 Evidence-first 原子语义层规划：瘦核心 + 订单切面。 |
| “产品/商户/活动维表要不要物理拆” | `semantic-layer-governance` | `ontology-modeling` | 默认先 `logical_dim_*` 登记；有权威主数据/业务字典后再物理化。 |
| “无效字段、废弃字段、敏感字段怎么处理” | `semantic-layer-governance` | `semantic-induction` | 治理 Skill 负责分级策略；归纳 Skill 可在 Evidence 阶段标注字段属性。 |
| “统一待确认项 / Decision ID 台账” | `semantic-layer-governance` | 无 | `data/governance/pending-decisions.md` 是唯一事实源。 |
| “Registry 构建失败 / 质量门禁失败” | `semantic-layer-governance` | `ontology-modeling` | 先定位治理链路，再按需修 Ontology/Mapping。 |
| “补 table-card / 表到 Ontology 归属卡” | `semantic-layer-governance` | `ontology-modeling` | table-card 是治理资产，Ontology 节点判断由建模原则支撑。 |

## 原子语义层重构权威规则

该能力归属 `semantic-layer-governance`，由 `ontology-modeling` 提供对象类型判断支撑。

| 规则 | 默认动作 |
|---|---|
| 原始表不合格 | 不删除，保留为 Evidence；只是不作为原子层主入口 |
| 核心事实表字段 | 只放稳定、通用、高频、跨场景成立的字段 |
| 会员/超市卡/退款等垂直属性 | 默认进入 `atomic_order_*_attr` 切面表 |
| 状态/事件表 | 只有存在独立生命周期或时间轴查询时才升级 |
| 产品/商户/活动等维度 | 默认登记为 `logical_dim_*`，不从宽表抽取物理维表 |
| 无效字段 | 先分级标记，再由业务确认是否剔除 |
| 上层使用体验 | 可在服务层/应用层拼宽视图，不要求业务直接 join 所有原子表 |

## 字段有效性治理标签

| 标签 | 含义 | 默认处理 |
|---|---|---|
| `technical` | ETL、分区、加载时间等技术字段 | Evidence 保留；核心语义默认弱暴露 |
| `low_value` | 空值率高、无人解释、低使用价值 | 默认不进核心事实表，待业务复核 |
| `deprecated` | 已废弃或历史兼容字段 | 保留来源，业务确认后再剔除 |
| `sensitive` | 手机号、身份证、录音地址、文本隐私等 | 默认不进问数层，进入敏感治理 |
| `pending_review` | 语义或用途未确认 | 不作为 confirmed 规则或核心字段 |
| `vertical_attr` | 只在垂直业务场景有效 | 放切面表，不塞进核心事实表 |
| `canonical_candidate` | 同义/重复字段的标准字段候选 | 登记 canonical 映射，保留来源差异 |

## 交接顺序

```text
原始字段/表结构
  -> semantic-induction
  -> Evidence MD
  -> ontology-modeling
  -> Ontology / Mapping / Analytics
  -> semantic-layer-governance
  -> Decision ID / table-card / Registry quality / 原子层推荐清单
```

若任务从治理问题开始，例如“原子层要怎么重构”，可直接进入 `semantic-layer-governance`，再按需回读 Evidence 和 Ontology。

## 禁止越界

- `semantic-induction` 不直接确认 Entity/Event/State，不直接生成原子表推荐清单。
- `ontology-modeling` 不把待确认项散落到多个文件；涉及口径确认必须交给 `semantic-layer-governance` 的 Decision ID 台账。
- `semantic-layer-governance` 不凭空创造字段语义；必须回溯 Evidence、table-card、SQL 或用户确认。
- 任何 Skill 都不能用物理删除替代语义治理；删除或剔除字段前必须有业务确认和可追溯记录。

## 维护规则

- 新增或修改 Skill 能力时，先更新对应 `SKILL.md`，再同步本矩阵。
- 如果两个 Skill 都能处理同一任务，本矩阵的“首选 Skill”优先。
- 若能力归属发生变化，更新 `memory-hub/decisions/semantic-layer-governance-skill.md` 或新增对应决策记录。
