# 语义层数据资产总览（AI 入口指南）

> 版本: v2.2
> 最后更新: 2026-06-26
> 用途: 为 AI Agent 提供项目结构总览和读取顺序指引

## 一、项目定位

本项目是**语义层数据资产库**，用于支撑 DataAgent 的自然语言问数、Text-to-SQL、归因诊断和报告生成。

v2 采用四层架构：

```
原始数据（Excel / 数据字典 / SQL）
    │
    ▼
【第一层】表级语义证据层 (data/domains/)
    │     表级字段语义、枚举、口径、SQL 示例
    ▼
【第二层】Ontology 层 (data/ontology/)
    │     业务本体模型（Entity / State / Event / Case / Observation / Rule）
    ▼
【第三层】语义映射层 (data/mappings/)
    │     表/字段/规则到 Ontology 的映射
    ▼
【第四层】分析层 (data/analytics/)
          指标、维度、特征、衍生视图
    ▼
AI Routing (data/_ai-routing.md)
    │     关键词 → Ontology → Mapping → 表
    ▼
Governance Runtime Contract
          多实现表、规则和指标的运行时适用边界
    ▼
AI Agent
```

---

## 二、AI 读取顺序

**标准顺序**：`Registry` → `Ontology` → `Mapping` / `Analytics` → `Domains`

| 优先级 | 层 | 目录/文件 | 运行时角色 | 说明 |
|-------|----|----------|-----------|------|
| 1 | Registry | `data/semantic-registry/` | 机器检索入口 | 第一优先级，负责召回候选节点、表、字段、指标、规则 |
| 2 | Ontology | `data/ontology/` | 业务世界模型 | 第二优先级，判断用户问的对象类型和关系 |
| 3 | Mapping | `data/mappings/` | 表/字段/规则落地层 | 第三优先级，把 Ontology 转成物理查询上下文 |
| 3 | Analytics | `data/analytics/` | 指标、维度、特征定义 | 第三优先级，和分析相关时读取 |
| 4 | Domains | `data/domains/` | 表级证据层 | 兜底读取，字段原始说明、SQL 示例、口径校验 |

**详细阅读顺序**：
1. `data/ontology/ontology-model.md` — 业务本体总图
2. `data/mappings/table-to-ontology.md` — 表级映射
3. `data/mappings/field-to-ontology.md` — 字段级映射
4. `data/mappings/table-cards/*.md` — 单表映射卡片
5. `data/ontology/rules/business-rules.md` — 业务规则
6. `data/analytics/*.md` — 指标、维度、特征、衍生视图
7. `data/domains/*/tables/*.md` — 表级证据（兜底）

---

## 三、运行时关键纪律

### 3.1 预计算表纪律

1. 预计算表必须进入正式 Runtime Contract，不能只存在于示例流程中。
2. 预计算表没有独立 Evidence 文件时，必须降级到来源明细表。
3. 预计算表字段单位必须独立声明，不能直接继承来源明细表单位。
4. 预计算表只有在时间、粒度、指标、维度、规则、字段都覆盖时，才允许优先使用。

### 3.2 时间语义纪律

缺时间时，运行时必须先判断时间语义类型，而不是一律默认昨天：

1. `explicit_time`：用户明确给时间。
2. `latest_snapshot`：用户画像、风险等级、会员状态等快照类问题，默认取最新可用快照。
3. `default_yesterday`：日级经营指标且未给时间时，默认昨天。
4. `no_time_filter`：目标表无显式时间字段，本次不加时间条件，但必须在结果中说明。

### 3.3 输出纪律

结果必须解释本次时间依据，至少说明以下四种之一：

1. 用户指定时间范围
2. 默认昨天
3. 最新快照
4. 无时间过滤

---

## 四、各层文件用途与边界

### 4.1 表级语义证据层 (`data/domains/`)

- **用途**：记录每张表的字段语义、枚举值、业务含义、SQL 示例、指标口径
- **谁维护**：`semantic-induction` Skill（Phase 1）
- **谁消费**：AI Agent 运行时兜底读取
- **注意**：是**证据层**，不是运行时主推理层。Ontology / Mapping 是运行时权威

### 4.2 Ontology 层 (`data/ontology/`)

- **用途**：定义业务本体（Entity / State / Event / Case / Observation / Rule）
- **谁维护**：`ontology-modeling` Skill（Phase 2）
- **谁消费**：Gateway Agent、SQL Generator、Attribution Agent
- **注意**：表只是 Ontology 的证据，不要把表名直接当 Entity

### 4.3 语义映射层 (`data/mappings/`)

- **用途**：表/字段/规则到 Ontology 的映射，包含物理表粒度、JOIN 条件、规则 SQL
- **谁维护**：`ontology-modeling` Skill（Phase 3）
- **谁消费**：SQL Generator、Attribution Agent
- **注意**：JOIN 条件放在 Mapping，不放在 Ontology 中

### 4.4 分析层 (`data/analytics/`)

- **用途**：指标、维度、特征、衍生视图定义
- **谁维护**：`ontology-modeling` Skill（Phase 4）
- **谁消费**：SQL Generator、Attribution Agent
- **注意**：指标、维度、特征不进 Ontology 核心层

---

## 五、关键决策文件

| 文件 | 用途 | 读取时机 |
|------|------|---------|
| `data/governance/pending-decisions.md` | 跨层待确认决策台账 | Gateway 路由不确定时 |
| `data/governance/ontology-change-gate.md` | 新增表和 Ontology 变更准入门禁 | 新增表、字段、路由、JOIN 或 Registry 质量治理时 |
| `data/governance/runtime-scope-contract.md` | 多实现表、规则和指标的运行时适用范围 | 同一 Ontology 节点命中多张表、规则或指标时 |
| `data/mappings/precomputed-metrics.md` | 预计算表覆盖与降级规则 | 命中预计算表候选时 |
| `data/governance/field-ambiguity-register.md` | 跨表同名字段差异登记 | 字段名复用、字段语义不确定时 |
| `data/_ai-routing.md` | 关键词 → Ontology → 表 路由说明 | 运行时快速定位 |
| `_agent-runtime-flow.md`（根目录） | DataAgent 运行时交互规则 | Agent 初始化时 |

---

## 六、禁止事项

- ❌ **不要把表当 Entity**：表只是 Ontology 的证据，Entity 是业务本体概念
- ❌ **不要把指标塞进 Ontology**：指标、维度、特征属于 Analytics 层
- ❌ **不要把 JOIN 条件当 Ontology 关系**：JOIN 条件放在 Mapping 层
- ❌ **不要默认全量读取 `data/domains/`**：只在证据不足时兜底读取，最多 3 张候选表
- ❌ **不要在 Mapping / Analytics 缺失时凭字段名编造口径**：必须回读规则或澄清
- ❌ **不要用 `domains` 中旧的"实体"字段覆盖 v2 Ontology 判断**：Ontology 是运行时权威
- ❌ **不要让新增表绕过 table-card 直接进入 AI Routing**：新增表必须先按 `data/governance/ontology-change-gate.md` 通过准入流程
- ❌ **不要只凭 `ont.entity.order` 召回全部 Order 表和规则**：必须使用 `runtime-scope-contract.md` 编译进 Registry 的场景、指标和规则范围
- ❌ **不要默认跨表同名字段等价**：先查 `field-ambiguity-register.md` 或字段级 `semantic_property`
- ❌ **不要把未指定时间一律理解成昨天**：先判断是 `latest_snapshot`、`default_yesterday` 还是 `no_time_filter`
- ❌ **不要因为来源明细表有单位就跳过预计算表 Evidence**：预计算路径单位必须单独声明

---

## 七、状态说明

- `_schema.md` 和 `_calibers.md` 在 v2 中已**降级为兼容索引**，不再作为权威结构源。权威结构由 `ontology-modeling` 阶段在 `data/ontology/` 中生成。
- `_progress.json` 记录 v1 完成状态和统计信息，作为历史记录保留。

## 八、维护与校验

新增表、字段映射、AI Routing、JOIN 或业务规则后，必须按顺序运行：

```powershell
python tools/validate_decisions.py --root .
python tools/build_semantic_registry.py --root .
python tools/validate_registry_quality.py --root .
```

`validate_registry_quality.py` 会拦截缺 table-card 的新表、高风险但无规则/Decision ID 保护的路由，以及缺少粒度/风险说明的 JOIN。当前历史债务登记在 `data/governance/registry-quality-baseline.json`，不要把新增问题随手加入 baseline。

v2.5 后，质量门禁还会检查：

- `ont.*` 引用必须存在，或作为父节点可展开的虚拟子节点声明。
- 映射到 `ont.entity.order` 的多实现表必须有 `scenario_profile` 和 `runtime_priority`。
- 依赖 `ont.entity.order` 的指标必须有首选表和粒度。
- 适用于 `ont.entity.order` 的规则必须有适用表和适用指标。
