---
name: architecture-map
description: 语义层数据搭建项目架构图——文件结构、数据流、核心模块、Skill 管线
metadata:
  type: project
  created: 2026-06-16
  updated: 2026-07-02
  bridge: true
---

# 语义层数据搭建 — 架构图

## 项目定位

非代码项目（文档工作区）。v1 将风控数据宽表（Excel）归纳为语义层表级 MD；v2 已重构为 Ontology / Mapping / Analytics / Routing 分层体系；v3 引入 Agent-Driven 架构，Prompt 驱动。

## 文件结构

```
E:\语义层数据搭建\
├── 风控数据常用宽表(SR).xlsx          ← 原始数据源（10 张表，648 字段）
├── _agent-runtime-flow.md              ← DataAgent 运行时交互规则（AI 使用规范）
├── skills/                             ← Skill 目录
│   └── semantic-sql-generation/        ← 语义 SQL 生成 Skill
│       ├── README.md                   ← 快速入门
│       ├── SKILL.md                    ← 主入口
│       ├── orchestrator.md             ← Orchestrator 主控 Prompt
│       ├── agents/                     ← Agent Prompt 模板
│       │   ├── _template.md            ← 通用 Agent 模板
│       │   ├── orchestrator.md         ← 主控 Agent
│       │   ├── context-builder.md      ← Step 0
│       │   ├── gateway.md              ← Step 1
│       │   ├── sql-generator.md        ← Step 2
│       │   ├── execution-sandbox.md    ← Step 3
│       │   └── report.md               ← Step 5
│       ├── phases/                     ← 子 Skill
│       │   ├── semantic-parse.md
│       │   ├── synonym-normalization.md
│       │   ├── routing-resolve.md
│       │   ├── clarification-gate.md
│       │   ├── field-scoping.md
│       │   ├── retry-context.md
│       │   ├── validate.md
│       │   └── safe-output.md
│       └── scripts/                    ← Python 脚本（项目自己实现）
│           ├── registry.py             ← Registry 查询（必须）
│           ├── engine.py               ← 路由解析（必须）
│           ├── sql_generator.py        ← SQL 生成（必须）
│           ├── execution_sandbox.py    ← SQL 执行（必须）
│           ├── synonym_normalizer.py   ← 同义词归一化（可选）
│           ├── clarification_gate.py   ← 澄清门（可选）
│           ├── retry_context.py        ← 重试逻辑（可选）
│           ├── safety_check.py         ← SafetyCheck（可选）
│           └── logger.py               ← 日志（可选）
├── data/
│   ├── README.md                       ← AI 入口指南（读取顺序、层说明、禁止事项）
│   ├── semantic-registry/              ← Registry（AI 运行时机器检索入口）
│   │   ├── manifest.json
│   │   ├── ontology_nodes.jsonl
│   │   ├── ontology_edges.jsonl
│   │   ├── table_index.jsonl
│   │   ├── field_index.jsonl
│   │   ├── metric_index.jsonl
│   │   ├── rule_index.jsonl
│   │   ├── routing_index.jsonl
│   │   ├── join_graph.jsonl
│   │   └── validation_rules.jsonl
│   ├── ontology/                       ← Ontology 层
│   ├── mappings/                       ← Mapping 层
│   ├── analytics/                      ← Analytics 层
│   ├── domains/                        ← 表级证据（兜底）
│   └── governance/                   ← 治理文档
├── memory-hub/                         ← 项目记忆
│   ├── arch/                           ← 架构图
│   ├── decisions/                      ← 决策记录
│   ├── lessons/                        ← 踩坑记录
│   ├── reviews/                        ← 评审记录
│   └── status/                         ← 项目状态
└── docs/                               ← 文档
    └── agent-driven-architecture-v3.2.md
```

## v3.2 Runtime 数据流（Agent-Driven）

```
用户问句
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 0: ContextBuilder Agent                                │
│ agents/context-builder.md                                   │
│ ├─ 读取 prompt.md                                           │
│ ├─ 上下文补全、时间补全、指代消解                           │
│ └─ 输出: step-0/contextualized_query.json                    │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 1: Gateway Agent                                       │
│ agents/gateway.md                                           │
│ ├─ 读取 contextualized_query.json                           │
│ ├─ 意图识别、Ontology 路由                                  │
│ ├─ Registry 查询（调用 scripts/registry.py）               │
│ ├─ Clarification Gate（调用 scripts/clarification_gate.py） │
│ └─ 输出: step-1/spec.json（SemanticTaskSpec）               │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 2: SQL Generator Agent                               │
│ agents/sql-generator.md                                     │
│ ├─ 读取 spec.json                                           │
│ ├─ 生成 SQL 查询计划（调用 scripts/sql_generator.py）      │
│ └─ 输出: step-2a/sql_plan.json（SQLPlan）                  │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 3: Execution Sandbox Agent                           │
│ agents/execution-sandbox.md                                 │
│ ├─ 读取 sql_plan.json                                       │
│ ├─ 执行 SQL（调用 scripts/execution_sandbox.py）           │
│ ├─ 安全检查（分区、敏感字段）                                │
│ ├─ 自愈重试（调用 scripts/retry_context.py）               │
│ └─ 输出: step-3/result.json（ExecutionResult）               │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 5: Report Agent                                       │
│ agents/report.md                                            │
│ ├─ 读取 result.json                                         │
│ ├─ SafetyCheck 验证（调用 scripts/safety_check.py）       │
│ ├─ 生成自然语言摘要                                         │
│ └─ 输出: step-5/answer.md                                   │
└─────────────────────────────────────────────────────────────┘
```

### LLM vs py 分工

| 任务 | 负责方 | 说明 |
|------|--------|------|
| 意图识别 | **LLM（Agent）** | Claude 执行 Skill 完成语义理解 |
| 同义词归一 | **LLM（Agent）** | "逾期"、"超期"、"晚还" 语义等价 |
| 复杂时间解析 | **LLM（Agent）** | "上周一到周三" 需要理解 |
| Registry 查询 | **py（Script）** | 确定性查询 |
| SQL 生成 | **LLM（Agent）**（受约束） | 灵活拼装，但需结构化输入 |
| SQL 验证 | **py（Script）** | 确定性规则 |
| EXPLAIN 解析 | **py（Script）** | 结构化提取 |
| 自然语言翻译 | **LLM（Agent）**（受约束） | 灵活表达，禁止编造 |

### Agent 与 Script 交互方式

1. **Agent 执行**：`agents/*.md` 定义 Prompt，Claude 执行 Agent 逻辑
2. **Script 调用**：Agent 通过 `@tool` 或 `@script` 调用 Python 脚本
3. **文件传递**：Agent 之间通过文件（`step-N/output.json`）传递状态
4. **状态管理**：Orchestrator 维护 `state.yaml`，跟踪全局状态

## v3.0 Runtime 数据流（LLM + py 混合）

## v3.0 Runtime 数据流（LLM + py 混合）

```
用户问句
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 1: LLM 语义解析（Skill）                               │
│  .claude/skills/llm-semantic-parse/SKILL.md                 │
│  ├─ Claude 执行：意图识别、实体提取、时间解析、同义词归一      │
│  └─ 输出: StructuredIntent JSON                              │
└───────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 2: py 确定性执行                                       │
│  src/core/engine.py                                          │
│  ├─ Registry 查询（表、字段、规则）                          │
│  ├─ 表排序（scenario_profile / runtime_priority）          │
│  └─ JOIN 路径解析                                           │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 2.5: Clarification Gate                                │
│  └─ 时间豁免、歧义检测、阻断/警告/自动默认                   │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 3: SQLGenerationContext 组装                           │
│  └─ 组装 SQLGenerationContext                                │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 4: SQL 生成 + 验证                                     │
│  ├─ LLM（Skill）: 根据 SQLGenerationContext 生成 SQL        │
│  ├─ py: 语法验证、分区检查、聚合一致性                       │
│  └─ RetryContext: 验证失败 → 自动重试（最多2次）             │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 5: 安全输出                                            │
│  ├─ py: EXPLAIN 解析（cost/rows/key）                        │
│  ├─ LLM（Skill）: 结构化指标 → 自然语言翻译（受约束）        │
│  └─ SafetyCheck: 验证 LLM 未编造数据                         │
└─────────────────────────────────────────────────────────────┘
```

### LLM vs py 分工

| 任务 | 负责方 | 说明 |
|------|--------|------|
| 意图识别 | **LLM（Skill）** | Claude 执行 Skill 完成语义理解 |
| 同义词归一 | **LLM（Skill）** | "逾期"、"超期"、"晚还" 语义等价 |
| 复杂时间解析 | **LLM（Skill）** | "上周一到周三" 需要理解 |
| 简单时间解析 | **py** | 确定性强 |
| Registry 查询 | **py** | 确定性查询 |
| SQL 生成 | **LLM（Skill）**（受约束） | 灵活拼装，但需结构化输入 |
| SQL 验证 | **py** | 确定性规则 |
| EXPLAIN 解析 | **py** | 结构化提取 |
| 自然语言翻译 | **LLM（Skill）**（受约束） | 灵活表达，禁止编造 |

### Skill 与 py 交互方式

1. **Skill 输出 JSON**：`.claude/skills/llm-semantic-parse/SKILL.md` 定义 Prompt 和输出格式
2. **py 接收 JSON**：`src/core/engine.py` 读取 StructuredIntent，继续执行 Registry 查询
3. **py 回退**：当 Skill 不可用或置信度低时，回退到 `py_semantic_parser.py`

## v1 数据流（五阶段管线）

```
原始数据源 (Excel)
    │
    ▼
Phase 1: 解析与推测 → export_excel.py
    │  输出: 待补充 Excel（每表一个 Sheet，含推测值）
    ▼
Phase 2: 用户填写 Excel（业务含义/枚举值/同义词）
    │
    ▼
Phase 3: 质量校验 → validate_excel.py
    │  输出: 校验报告 + 返工清单 Excel
    ▼
Phase 4: Excel→MD 同步 → sync_excel_to_md.py
    │  输出: §1~§4、§8 结构化的 MD 文件
    ▼
Phase 5: LLM 后处理（语义拆分）
    │  输入: 用户 SQL + MD 文件
    │  输出: §5 业务视图、§7 时间语义、§10 指标口径、§11 使用示例
    ▼
MD 文件 → 迁移到 domains/{domain}/tables/
```

## v2 数据流（Ontology 分层）

```
表级 MD 证据层 (data/domains/*/tables/*.md)
    │
    ▼
Ontology Layer (data/ontology/)
    │  Entity / State / Event / Case / Observation / Rule
    ▼
Semantic Mapping Layer (data/mappings/)
    │  table_to_ontology / field_to_ontology / rule_to_sql
    ▼
Analytical Layer (data/analytics/)
    │  Dimension / Metric / Feature / Derived View
    ▼
AI Routing Layer (data/_ai-routing.md)
    │  自然语言 → Ontology → Mapping → SQL 上下文
    ▼
AI Agent
```

## 关键决策

- **脚本 vs LLM 分工**：§1~§4、§8 由脚本机械映射，§5、§7、§10、§11 由 LLM 语义拆分（见 SKILL.md Phase 5）
- **PII 宽表例外**：宽表数据已加密脱敏，PII 等级偏低是正常的，校验时不过度告警
- **离散枚举→§3，连续数值→§4**：Excel 的"枚举值/分段"列按语义类型自动分入 MD 对应章节
- **分区字段**：f_p_date / f_P_date 为分区字段，信息写入 §1 和 §7
- **多域归属**：主域唯一存放 + 关联域声明 + 双向引用（README §三/§四），禁止 MD 副本（见 SKILL.md 多域归属处理规则）

## 当前状态

- 10 张表全部完成 v1，648 字段
- 6 张表已写入 SQL 示例和指标口径（§10、§11）
- 4 张表待补 SQL（内部投诉、用户风险分层、会员VIP、客服通话识别）
- §5 业务视图、§9 字段组合规则 待深度补充
- `_ai-routing.md` 已建立，AI Agent 可通过关键词匹配定位表和字段

## v2 状态（2026-06-17）

- 已新增 `data/ontology/`，完成当前业务对象重分类：
  - Entity: User
  - State: UserProfileState, CreditBillState, RiskLevelState, MembershipState
  - Event: EcommerceOrderEvent, GiftCardPurchaseEvent, MembershipOrderEvent, CollectionCallEvent
  - Case: ComplaintCase
  - Observation: CallInsightObservation
  - Rule: 订单成功、剔除微信支付、超市卡成功、退卡、金额单位等
- 已新增 `data/mappings/`：
  - `table-to-ontology.md`
  - `field-to-ontology.md`
  - `rule-to-sql.md`
- 已新增 `data/analytics/`：
  - `dimensions.md`
  - `metrics.md`
  - `features.md`
  - `derived-views.md`
- `_schema.md`、`_calibers.md` 已降级为兼容索引。
- `data/domains/*/README.md` 已改为表级证据目录，指向 Ontology 归属。
- 已新增项目本地 Skill：`.agents/skills/ontology-modeling/SKILL.md`，用于后续从一堆表拆成完整 Ontology 模型。
