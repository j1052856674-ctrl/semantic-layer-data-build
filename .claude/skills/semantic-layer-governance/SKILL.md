---
name: semantic-layer-governance
description: >
  治理和重构语义层 Ontology 项目的分层资产。用于用户要求“统一待确认项”“Decision ID 台账”“表资产瘦身”“domains 证据层治理”“表到 Ontology 归属卡”“同步 Ontology/Mapping/Analytics/Routing”“构建或校验 semantic registry”“防止确认项多处不一致”时。也用于将旧表级语义资产重构为 Evidence / Ontology / Mapping / Analytics / Governance 分层体系。
---

# Semantic Layer Governance Skill

治理语义层项目的资产边界、待确认项、跨层同步和 Registry 校验。它补充 `ontology-modeling`：后者负责建模，本 Skill 负责让建模产物长期可维护。

## 核心原则

1. `data/domains/` 是 Evidence / Physical 层，只保留表事实、字段事实、真实枚举/分段、真实 SQL 和轻量归属摘要。
2. `data/mappings/table-cards/` 承载“表到 Ontology 的判断过程”，不要把判断过程塞回表资产。
3. `data/governance/pending-decisions.md` 是跨层待确认项唯一事实源。
4. 各层文件只引用稳定 `Decision ID`，不要重复维护完整待确认结论。
5. 确认业务口径后，先改决策台账，再按“相关文件”同步 Ontology / Mapping / Analytics / Routing。
6. 每次结构性重构后必须运行决策校验和 Registry 构建。
7. 新增表或高风险路由必须通过 `data/governance/ontology-change-gate.md`，不要让新表绕过 table-card 直接进入 AI Routing。

## 启动读取顺序

在项目根目录内优先读取：

1. `AGENTS.md`，若存在。
2. `memory-hub/MEMORY.md` 和 `memory-hub/status/project-status.md`，若存在。
3. `data/governance/pending-decisions.md`，若存在。
4. `data/governance/ontology-change-gate.md`，若存在。
5. `data/domains/README.md` 与目标 `data/domains/*/tables/*.md`。
6. 目标表对应的 `data/mappings/table-cards/*.md`。
7. `data/ontology/README.md`、`data/mappings/README.md`、`data/analytics/README.md`、`data/_ai-routing.md`。

若项目尚无 Governance 层，先创建 `data/governance/pending-decisions.md`。

## 工作流

### Step 1: 划清资产边界

检查目标表或目录是否混杂：

- 字段证据、枚举、分区、SQL 示例 → `data/domains/*/tables/*.md`
- 表粒度、主节点、关联节点、字段切面、规则候选、AI Routing 提示 → `data/mappings/table-cards/*.md`
- Entity / State / Event / Case / Observation / Rule 定义 → `data/ontology/`
- Metric / Dimension / Feature / Derived View → `data/analytics/`
- 待确认项与业务复核结论 → `data/governance/pending-decisions.md`

### Step 2: 瘦身表证据层

对旧 11 章表资产执行瘦身：

1. 保留 `基础信息` 和完整 `字段语义`。
2. 只保留真实来源提供的枚举、分段、单位和 SQL。
3. 删除大量 `-`、`待补充` 的逐字段占位。
4. 添加 `Ontology 归属摘要`，指向 table-card 和 mapping 文件。
5. 把待确认问题改为 `Decision ID` 引用。

模板见 `references/table-evidence-template.md`。若项目已有 `data/domains/_table-evidence-template.md`，优先使用项目模板。

### Step 3: 规划原子语义层

当用户要求“原子层重构”“推荐生成表清单”“哪些表保留/重构”时，使用 Evidence-first 原子语义层规划：

1. 证据层保真：原始物理表和表级 Evidence 不因“不适合作为原子主表”而删除；“不保留”只表示不作为原子层主入口或核心语义入口。
2. 核心事实表保持瘦：只放稳定、通用、高频、跨场景都成立的主键、状态、金额、时间和核心外键。
3. 垂直业务属性放切面表：会员、超市卡、退款等只在部分订单成立的字段，优先进入 `atomic_order_*_attr` 订单切面表，不直接塞入 `atomic_core_order_fact`。
4. 不做极端雪花：不要为了范式漂亮，把所有枚举、产品、商户、活动都拆成需要频繁 join 的物理小表。
5. 维度先逻辑登记：产品、商户、活动等先登记为 `logical_dim_*` 候选逻辑维度；只有存在权威主数据、业务字典或配置表时，才升级为物理维表。禁止从宽表 `select distinct` 抽取后再 join 回事实表作为默认方案。
6. 单表来源不默认物理拆表：如果物理来源是一张稳定、粒度清楚、主键明确的表，优先保留物理来源，只通过 table-card、字段映射、规则和 runtime scope 治理语义；只有确实需要独立生命周期、独立时间轴或高频复用时，才升级为独立事件/快照/切面表。
7. 新原子表字段命名优先沿用数仓现有风格：用户 ID 用 `fuid`，订单 ID 用 `forder_id`，账单 ID 用 `frepay_id`，不要为了抽象统一而先改掉物理来源字段名。
8. 状态/事件按生命周期升级：会员状态、卡余额、冻结/解冻等只有在业务需要独立时间轴或稳定生命周期查询时，才从切面升级为 `atomic_snapshot_*` 或 `atomic_event_*`。
9. 上层可拼宽：原子层负责语义治理，服务层/应用层可按场景提供宽视图，避免把业务使用者暴露在 join 地狱里。

推荐输出至少包含：

- 推荐表名、中文名、类型、粒度/主键、来源表、处理建议。
- 每张推荐表的字段结构，以及“来源表/来源字段”列。
- “默认生成 / 可选升级 / 仅逻辑登记 / 暂不作为主入口”的处理等级。
- 最高优先级 Decision ID。
- 生成顺序与残留风险。

### Step 4: 字段有效性分级

不要直接物理删除无效字段。先在 Evidence / table-card / 推荐清单中分级标记：

| 字段类型 | 默认处理 |
|---|---|
| 技术字段、ETL 时间、分区字段 | 保留在 Evidence，原子表可标记为 `technical` |
| 空值率高、无人能解释字段 | 标记 `low_value` / `pending_review`，默认不进核心语义 |
| 重复字段、同义字段 | 保留来源，登记 canonical 字段候选 |
| 敏感字段，如手机号、身份证、录音地址 | 默认不进问数层，标记敏感字段治理 |
| 已废弃字段 | 标记 `deprecated`，业务确认后再剔除 |
| 垂直场景字段 | 不进核心事实表，放切面表 |
| 完全无来源解释且无人使用字段 | 进入待剔除清单，业务确认后再移除 |

原则：证据层保留，原子核心层瘦身，服务层按需暴露。

### Step 5: 建或补 table-card

每张核心表至少一张归属卡，放在 `data/mappings/table-cards/`。归属卡要回答：

- 一行代表什么。
- 主键/准主键是什么。
- 主 Ontology 节点和类型是什么。
- 关联哪些 Ontology 节点。
- 字段切面如何拆分。
- 哪些规则、指标、路由场景需要引用该表。
- 哪些待确认项引用哪些 `Decision ID`。

不要在 table-card 中把业务结论写死成多个独立版本；使用 `Decision ID` 指向台账。

### Step 6: 建 Decision ID 台账

若没有台账，创建：

```text
data/governance/pending-decisions.md
```

Decision ID 命名：

```text
decision.<domain>.<topic>
```

示例：

```text
decision.order.success_state
decision.order.product_classification
decision.repayment.bill_source_table
decision.membership.valid_state
```

**usage-driven 原则**：禁止预占位。只在以下场景新增 Decision ID：
- 有真实 SQL 支撑，但跨表口径存在差异需统一
- 存在业务歧义，不同部门对同一概念理解不同
- 当前指标/分析中实际用到，需要跨层协调

以下情况**不**登记 Decision ID：
- "以后可能用到"的预置占位
- 金额单位、日期格式等已有统一约定的通用规则
- 为了"完整"而自动生成的模板化内容
- 当前没有使用需求的口径

台账字段至少包括：

- Decision ID
- 主题
- 状态：`pending` / `confirmed` / `rejected` / `superseded` / `needs_source_table`
- 优先级
- 影响层
- 权威结论
- 相关文件
- 更新时间

详细模板见 `references/pending-decisions-template.md`，但不要照抄项目专有条目到无关项目；只复制结构。

### Step 7: 同步跨层引用

在这些位置引用 Decision ID：

- `data/mappings/table-cards/*.md` 的待确认决策引用表。
- `data/ontology/rules/business-rules.md` 的规则说明。
- `data/mappings/rule-to-sql.md` 的 SQL 待复核说明。
- `data/analytics/*.md` 的指标/维度/特征口径说明。
- `data/_ai-routing.md` 的路由风险或待确认说明。
- `data/domains/*/tables/*.md` 的轻量证据卡待确认段落。

禁止把同一个问题用不同中文描述散落到多个文件中。

### Step 8: 校验

若项目有 `tools/validate_decisions.py`，运行：

```powershell
python tools/validate_decisions.py --root .
```

若没有，将 `scripts/validate_decisions.py` 复制到项目 `tools/validate_decisions.py` 后再运行。

然后运行 Registry：

```powershell
python tools/build_semantic_registry.py --root .
```

通过标准：

- 所有 `decision.*.*` 引用都存在于台账。
- 台账中”相关文件”路径存在。
- Registry 构建成功。
- 关键 table_index / field_index / rule_index 仍能查到目标表和规则。

**Registry 质量门禁（可选）**：

若项目有 `tools/validate_registry_quality.py`：

```powershell
python tools/validate_registry_quality.py --root .
```

质量门禁检查项：
- `missing_table_card`：Evidence 文件缺少对应 table-card
- `missing_field_mapping`：字段未映射到 ontology 节点
- `missing_order_scope_profile`：映射到 `ont.entity.order` 的表缺少 runtime scenario profile
- `orphan_decision_reference`：Decision ID 引用了不存在的文件

**已知债务豁免**：项目可在 `data/governance/registry-quality-baseline.json` 中登记已知质量债务，作为临时例外。新增债务必须经过评估，禁止无限制膨胀 baseline。

**StarRocks 引擎优先级**：同一逻辑表存在多物理实例时，优先选择 StarRocks 引擎实例。此规则写入 `data/_ai-routing.md` 运行时契约。

## 业务确认后的标准动作

当某个决策确认，例如 `decision.order.success_state`：

1. 修改 `data/governance/pending-decisions.md`：状态改为 `confirmed`，写入权威结论。
2. 按“相关文件”同步修改规则、SQL、指标、维度、路由、table-card。
3. 若新增证据来自字段字典或 SQL，补充 `data/domains/*/tables/*.md`。
4. 运行 `python tools/validate_decisions.py --root .`。
5. 运行 `python tools/build_semantic_registry.py --root .`。
6. 若项目已有 `tools/validate_registry_quality.py`，运行 `python tools/validate_registry_quality.py --root .`。
7. 更新 `memory-hub/status/project-status.md` 或相关决策记忆。

## 常见反模式

- 把表名直接当 Entity，再让表资产承担所有语义职责。
- 在 `domains`、`ontology`、`analytics` 里各写一份“待确认”，但没有共同 ID。
- 业务确认后只改 SQL，不改 Ontology 规则和 AI Routing。
- 删除旧表级 MD，导致证据不可追溯。
- 把 JOIN 条件写成 Ontology 关系；JOIN 应在 Mapping / Registry。
- 新增表直接进入 `_ai-routing.md`，没有 table-card、粒度说明或 Decision ID 消歧。
- 为了去冗余而从宽表抽取维表，再让所有使用场景 join 回去。
- 把会员、超市卡、退款等稀疏垂直属性全部塞进订单核心事实表。
- 看到状态字段就立即拆状态表，未先判断是否存在独立生命周期或时间轴查询需求。

## Windows 写文件注意

在 PowerShell 中生成 Markdown：

- 优先使用单引号 here-string `@' ... '@`。
- 不要在双引号字符串里直接写 Markdown 反引号字段名。
- 动态生成含反引号的字段表时，用 `StringBuilder` 并显式转义。
- 写完立即抽查 `Get-Content -Encoding UTF8 -TotalCount 40`。

## 输出要求

完成治理重构后汇报：

- 新增/更新的 governance 文件。
- 瘦身的表证据文件。
- 新增/更新的 table-card。
- 改为 Decision ID 引用的核心文件。
- `validate_decisions.py` 与 registry 构建结果。
- `validate_registry_quality.py` 质量门禁结果，若项目已有该脚本。
- 仍需业务确认的最高优先级 Decision ID。
