# 语义层 SQL 生成管道 — 脚本 vs LLM 分工图

## 总览

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           用户输入自然语言问句                                 │
│                    "查询昨日成交订单数和成交金额"                              │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  Phase 1: 语义解析                                                            │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │ 🟩 脚本 (Registry 索引检索)                                             │ │
│  │    ├── 关键词提取      → CJK/英文分词、停用词过滤                        │ │
│  │    ├── 路由匹配        → routing_index.jsonl 倒排检索                    │ │
│  │    ├── 指标匹配        → metric_index.jsonl 语义匹配                     │ │
│  │    └── Ontology 解析   → 类型优先级排序 (Entity > Event > State)         │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  Phase 2: 路由解析                                                            │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │ 🟩 脚本 (确定性匹配与排序)                                               │ │
│  │    ├── 表解析          → P0/P1/P2 排序、预计算优先级、exclude 惩罚        │ │
│  │    ├── 字段解析        → field_index 精确映射（语义类型→物理字段）      │ │
│  │    ├── 规则匹配        → applies_to_tables/metrics 过滤                 │ │
│  │    ├── JOIN 路径规划   → join_graph 最短路径/外键推导                   │ │
│  │    └── 验证规则加载    → validation_rules 元数据                        │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  Phase 2.5: 澄清门                                                            │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │ 🟩 脚本 (元数据驱动判断)                                                  │ │
│  │    ├── 时间豁免判断    → time_policy (explicit_required / latest_snapshot │ │
│  │    ├── Ontology 歧义   → score diff <= AMBIGUITY_SCORE_DIFF (默认 2)    │ │
│  │    ├── 表选择歧义      → relevance diff <= TABLE_RELEVANCE_DIFF (默认 5) │ │
│  │    ├── 指标歧义检测    → score diff <= METRIC_SCORE_DIFF (默认 5)        │ │
│  │    ├── JOIN 低置信度   → confidence == "low"                              │ │
│  │    └── 绝对置信度下限   → top_score < ABSOLUTE_CONFIDENCE_MIN (默认 10)   │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  🎯 输出: SemanticTaskSpec                                                    │
│  ├── ontology_targets: ["ont.entity.order"]                                   │
│  ├── mapping_targets:                                                         │
│  │    ├── tables: ["dp_fk_mart.fkfx_order_detail"]                          │
│  │    ├── fields: ["forder_id", "forder_state", "faccount_date"]            │
│  │    └── rules: ["rule.order_success"]                                     │
│  ├── time_context:                                                            │
│  │    ├── explicit_time: "昨日"                                              │
│  │    └── resolved_range: "2026-06-25"                                       │
│  ├── join_candidates: []                                                      │
│  ├── sql_annotations: ["时间策略: 默认昨天"]                                   │
│  └── semantic_context:          ← 新增                                       │
│       ├── field_relations:      # 字段间业务关系                               │
│       ├── field_enums:           # 字段枚举值                                  │
│       ├── metric_calibers:       # 指标计算口径                                │
│       ├── time_field_semantics:  # 时间字段业务含义                             │
│       └── dimension_drilldowns:  # 维度下钻可选项                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  Phase 3: SQL 构建                                                            │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │ Phase 3a: 🟩 脚本 (SQLGenerationContext 组装)                           │ │
│  │    ├── 主表确定         → primary_table                                 │ │
│  │    ├── SELECT 字段组装   → select_fields (role + aggregation + alias)  │ │
│  │    ├── WHERE 条件组装    → where_clauses (rule + time + partition)       │ │
│  │    ├── JOIN 条件组装     → join_clauses (left + right + on + type)       │ │
│  │    ├── GROUP BY 组装     → group_by_fields / grain                       │ │
│  │    ├── 安全约束注入      → forbidden_patterns                            │ │
│  │    └── 聚合粒度声明      → grain                                         │ │
│  │                                                                         │ │
│  │ Phase 3b: 🟦 LLM (SQL 语法拼装)                                          │ │
│  │    ├── 接收 SQLGenerationContext + semantic_context                      │ │
│  │    ├── 生成标准 SQL     → SELECT / WHERE / JOIN / GROUP BY / ORDER BY   │ │
│  │    ├── 处理复杂表达式   → CASE WHEN、窗口函数、CTE                       │ │
│  │    └── 生成业务注释     → 口径解释、风险提示、数据来源                     │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  Phase 4: SQL 验证                                                            │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │ 🟩 脚本 (确定性校验)                                                      │ │
│  │    ├── 语法校验         → sqlparse/sqlglot 解析                          │ │
│  │    ├── 分区字段检查     → partition 元数据匹配                           │ │
│  │    ├── 敏感字段检查     → pii_policy 脱敏校验                            │ │
│  │    ├── 业务口径校验     → 规则表达式匹配                                   │ │
│  │    └── 聚合一致性检查   → COUNT/SUM/AVG 粒度匹配                         │ │
│  │                                                                         │ │
│  │ 🟦 LLM (语义校验)                                                        │ │
│  │    └── 复杂逻辑校验     → 窗口函数范围、子查询嵌套语义                   │ │
│  │                                                                         │ │
│  │ 验证结果:                                                                 │ │
│  │    ├── [通过] ──→ Phase 5                                                 │ │
│  │    └── [失败] ──→ RetryContext ──→ Phase 3b (最多重试 2 次)              │ │
│  │                              └── 重试次数 >= 2 ──→ 阻断，返回人工          │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  Phase 5: 结果输出                                                            │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │ 🟩 脚本 (格式化)                                                          │ │
│  │    └── SQL 格式化        → 统一缩进、换行                               │ │
│  │                                                                         │ │
│  │ 🟦 LLM (解释性内容)                                                       │ │
│  │    ├── 执行计划解释      → EXPLAIN 分析                                  │ │
│  │    ├── 异常诊断建议      → 错误原因 + 修复建议                           │ │
│  │    └── 结果解读          → 业务含义翻译                                  │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 脚本 vs LLM 分工原则

| 维度 | 🟩 脚本（确定性） | 🟦 LLM（灵活性） |
|------|------------------|----------------|
| **核心能力** | 精确匹配、元数据驱动、可解释 | 语法拼装、上下文理解、创造性 |
| **处理对象** | 结构化数据（索引、元数据、规则） | 非结构化文本（SQL 语法、自然语言） |
| **容错要求** | 零容错（表名错一个字都不行） | 可容错（语法风格差异可接受） |
| **失败影响** | 高（选错表 = 数据错误） | 低（语法错误可修复） |
| **典型任务** | 选表、字段映射、时间解析、规则过滤 | SQL 拼装、注释生成、异常解释 |
| **输出特征** | 结构化（JSON/字典）、可追踪 | 非结构化（文本）、自然语言 |

---

## 关键决策点

### 1. 为什么选表必须脚本做？

LLM 容易犯的错：
- "电商订单" → 选了 `fkfx_order_detail`（交易订单表）❌
- "会员费" → 选了 `fkfx_order_detail`（会员费实际在 `dws_txn_all_cash_vip_order_detail_di`）❌

脚本的做法：
- `routing_index.jsonl` 精确映射关键词 → Ontology 节点
- `table_index.jsonl` 按 `scenario_profile` + `runtime_priority` + `exclude_keywords` 精确排序

### 2. 为什么 SQL 拼装适合 LLM 做？

脚本硬拼的问题：
- `CASE WHEN` 嵌套逻辑复杂，脚本写死了很难维护
- 多表 JOIN 的字段选择需要根据上下文灵活调整
- SQL 注释、格式化需要自然语言表达能力

LLM 的优势：
- 接收精确的 Schema 上下文（表、字段、规则），生成符合语法的 SQL
- 自动处理 `GROUP BY` 粒度、子查询、CTE 等复杂语法
- 生成人类可读的业务注释

### 3. 验证为什么主要脚本做？

- **语法校验**：`sqlparse/sqlglot` 比 LLM 更可靠
- **分区字段检查**：元数据匹配，脚本零误差
- **敏感字段检查**：规则引擎比 LLM 更确定

---

## 当前实现状态

| Phase | 模块 | 状态 |
|-------|------|------|
| Phase 1 | 语义解析 | ✅ 已完成 |
| Phase 2 | 路由解析 | ✅ 已完成 |
| Phase 2.5 | 澄清门 | 🔶 部分完成（metric/join 待实现，需增加绝对置信度下限） |
| Phase 3 | SQL 构建 | ⏳ 未开始（需要脚本组装 + LLM 生成） |
| Phase 4 | SQL 验证 | ⏳ 未开始（需增加重试闭环） |
| Phase 5 | 结果输出 | ⏳ 未开始（需脚本 EXPLAIN + LLM 解读） |

---

## 评审发现与修正方案

### 🔍 评审 1：Phase 2 → Phase 3 存在信息断层

**问题：** SemanticTaskSpec 输出后，Phase 3 "脚本组装 Schema 上下文"这一步没有明确说明组装的具体内容。LLM 生成 SQL 需要的不只是表名和字段名，还需要字段间的业务关系、枚举值、指标计算口径等。

**修正方案：** 在 Phase 2 输出中增加 `semantic_context` 字段，结构化传递：

```python
semantic_context = {
    "field_relations": [
        # 字段间业务关系（来源: rule_index.expression + required_fields）
        {"field": "forder_state", "condition": "= 'success'", "meaning": "成交状态"},
        {"field": "fpay_amount", "aggregation": "SUM", "when": "forder_state = 'success'"}
    ],
    "field_enums": {
        # 字段枚举值（来源: field_index.semantic_type='离散枚举' + 补充枚举映射表）
        "forder_state": ["pending", "success", "cancelled", "refunded"],
        "forder_type": ["100=授信", "200=交易", "300=电商"]
    },
    "metric_calibers": [
        # 指标计算口径（来源: metric_index.value_field + rule_index.expression）
        {"metric": "成交金额", "expression": "SUM(fpay_amount)", "filter": "forder_state = 'success'"}
    ],
    "time_field_semantics": [
        # 时间字段业务含义（来源: field_index.business_meaning）
        {"field": "faccount_date", "meaning": "记账日期（T+1）", "vs": "fcreate_time: 系统创建时间"}
    ],
    "dimension_drilldowns": [
        # 维度下钻可选项（来源: ontology_nodes.dimensions + field_index）
        {"dimension": "日期", "fields": ["faccount_date"]},
        {"dimension": "品类", "fields": ["fproduct_id"]},
        {"dimension": "渠道", "fields": ["fchannel_id"]}
    ]
}
```

**数据来源映射表：**

| semantic_context 子项 | 数据来源（Registry 索引） | 完整性 | 备注 |
|----------------------|------------------------|--------|------|
| field_relations | `rule_index.jsonl` 的 `expression` + `required_fields` | ✅ 已具备 | 从规则表达式中解析字段关系 |
| field_enums | `field_index.jsonl` 的 `semantic_type='离散枚举'` | ⚠️ 部分缺失 | 需补充枚举值映射表（当前只有类型，无具体枚举值） |
| metric_calibers | `metric_index.jsonl` 的 `value_field` + `rule_index.jsonl` 的 `expression` | ✅ 已具备 | 指标计算口径可从规则中推导 |
| time_field_semantics | `field_index.jsonl` 的 `business_meaning` | ✅ 已具备 | 字段业务含义已有 |
| dimension_drilldowns | `ontology_nodes.jsonl` 的 `dimensions` + `field_index.jsonl` | ⚠️ 需关联 | 需建立维度与字段的映射关系 |

**缺失数据补充方案：**
1. **`field_enums`**：在 `field_index.jsonl` 中增加 `enums` 字段，或在 `data/governance/field-enum-mappings.json` 中维护枚举值映射
2. **`dimension_drilldowns`**：在 `ontology_nodes.jsonl` 中增加 `dimensions` 字段，或在 `data/analytics/dimensions.md` 中维护维度定义

---

### 🔍 评审 2：Phase 3 脚本组装部分过于单薄

**问题：** 当前描述只有一行"Schema 上下文组装 → SemanticTaskSpec → 结构化 prompt"，但实际 SQL 生成质量取决于这一步的精确度。

**修正方案：** 细化为 `SQLGenerationContext` 结构：

```python
SQLGenerationContext = {
    "primary_table": "dp_fk_mart.fkfx_order_detail",
    "select_fields": [
        {"field": "forder_id", "role": "entity_id", "alias": "订单ID"},
        {"field": "fpay_amount", "role": "measure", "aggregation": "SUM", "alias": "成交金额"},
        {"field": "faccount_date", "role": "dimension", "alias": "日期"}
    ],
    "where_clauses": [
        {"type": "rule", "expression": "forder_state = 'success'", "source": "rule.order_success"},
        {"type": "time", "expression": "faccount_date = '2026-06-25'", "source": "time_context"}
    ],
    "join_clauses": [
        {"left": "fkfx_order_detail", "right": "user_profile", "on": "fuser_id", "type": "LEFT"}
    ],
    "group_by_fields": ["faccount_date"],
    "order_by_fields": [{"field": "faccount_date", "direction": "DESC"}],
    "forbidden_patterns": ["SELECT *", "CROSS JOIN"]
}
```

**不同 Ontology 类型的字段选择策略：**

| Ontology 类型 | 默认选择字段 | 示例 |
|--------------|------------|------|
| Entity | 主键 + 名称字段 | `forder_id`, `forder_no` |
| Event | 度量字段 + 时间维度 | `famount`, `fevent_time` |
| State | 状态字段 + 快照日期 | `fstatus`, `fsnapshot_date` |
| **Case** | **工单 ID + 状态 + 处理时间** | `fticket_id`, `fstatus`, `fhandle_time` |
| **Observation** | **观测对象 + 观测值 + 时间戳** | `fcall_id`, `fintent`, `ftranscript_time` |
| **Rule** | **仅用于 WHERE 条件（不进入 SELECT）** | 规则表达式如 `forder_state = 'success'` |

**Case 类型字段选择策略（以 `ont.case.complaint` 为例）：**
- **主键字段**：`fticket_id`（投诉工单 ID）
- **状态字段**：`fstatus`（待处理/处理中/已完结）
- **时间字段**：`fcreate_time`（创建时间）、`fhandle_time`（处理时间）
- **分类字段**：`fcomplaint_type`（投诉类型）、`fcomplaint_source`（投诉来源）
- **处理结果字段**：`fresolution`（处理结果）、`fsatisfaction_score`（满意度评分）

**Observation 类型字段选择策略（以 `ont.observation.call_insight` 为例）：**
- **观测对象**：`fcall_id`（通话 ID）
- **观测值**：`fintent`（意图识别结果）、`fsentiment`（情绪识别结果）
- **时间戳**：`ftranscript_time`（识别时间）
- **关联对象**：`fuser_id`（用户 ID）、`fcollector_id`（催收员 ID）

**Rule 类型字段选择策略：**
- **不进入 SELECT**：Rule 类型的 Ontology 节点仅用于生成 WHERE 条件
- **仅引用字段**：如 `rule.order_success` 引用 `forder_state` 和 `forder_type`
- **表达式注入**：将 `expression` 字段直接注入 WHERE 子句

---

### 🔍 评审 3：Phase 4 验证缺少回退闭环

**问题：** 当前流程是线性的 `Phase 3 → Phase 4 → Phase 5`，验证失败时无修复回路。

**修正方案：** 增加 `RetryContext` 和重试闭环：

```python
RetryContext = {
    "error_type": "aggregation_mismatch",
    "description": "SUM(fpay_amount) 缺少 GROUP BY，但 SELECT 中包含非聚合字段 forder_id",
    "suggested_fix": "添加 GROUP BY forder_id 或将 forder_id 移除",
    "attempt_count": 1,  # 当前重试次数
    "max_attempts": 2    # 最大重试次数
}
```

**修正后流程：**

```
Phase 3a: 脚本组装 SQLGenerationContext
    │
    ▼
Phase 3b: LLM 生成 SQL（第 1 次）
    │
    ▼
Phase 4: 脚本验证 + LLM 语义验证
    │
    ├── [通过] ──→ Phase 5
    │
    └── [失败] ──→ RetryContext 组装（脚本）
                        │
                        ├── error_type: 分类错误类型
                        ├── description: 错误描述
                        ├── suggested_fix: 修复建议
                        ├── attempt_count: 当前重试次数（1 或 2）
                        ├── max_attempts: 最大重试次数（固定 2）
                        └── original_sql: 原始 SQL
                            │
                            ▼
                    Phase 3b: LLM 重新生成 SQL（带 RetryContext）
                        │
                        └── attempt_count >= 2 ──→ 阻断，返回人工
```

**RetryContext 传递方式：**

```python
# Phase 4 验证失败时，组装 RetryContext
retry_context = {
    "error_type": "aggregation_mismatch",  # 错误类型分类
    "description": "SUM(fpay_amount) 缺少 GROUP BY，但 SELECT 中包含非聚合字段 forder_id",
    "suggested_fix": "添加 GROUP BY forder_id 或将 forder_id 移除",
    "attempt_count": 1,  # 当前重试次数
    "max_attempts": 2,   # 最大重试次数（固定 2）
    "original_sql": "SELECT forder_id, SUM(fpay_amount) FROM ..."  # 原始 SQL
}

# 将 RetryContext 注入 SQLGenerationContext
sql_generation_context["retry_context"] = retry_context

# LLM 重新生成时，prompt 中包含：
# "之前的 SQL 存在以下问题：{description}。建议修复：{suggested_fix}。请重新生成。"
```

**重试策略：**

| 重试次数 | 触发条件 | 修复策略 | 结果 |
|---------|---------|---------|------|
| 第 1 次 | 语法错误、分区字段缺失、聚合不一致 | 修正语法 + 补充分区字段 + 调整 GROUP BY | 重试 |
| 第 2 次 | 第 1 次修复后仍失败 | 简化 SQL / 移除复杂表达式 / 降级为单表查询 | 重试 |
| >= 3 次 | 第 2 次修复后仍失败 | **阻断，返回人工** | 不再重试 |

**重试次数设定依据：**
- **为什么是 2 次？** 第一次修复常见错误（语法、分区、聚合），第二次修复复杂逻辑错误（JOIN 条件、子查询嵌套）。超过 2 次说明问题超出自动修复能力，应返回人工。
- **token 消耗控制：** 每次重试增加约 1k-2k tokens（含原始 SQL + 错误描述 + 修复建议），2 次重试总增加 2k-4k tokens，可控。
- **避免无限循环：** 明确 max_attempts=2，达到上限后强制阻断。

---

### 🔍 评审 4：澄清门触发条件存在盲区

**问题：** 当前歧义检测仅基于相对差距（score diff），未考虑绝对置信度下限。

**修正方案：** 增加绝对置信度下限 + 阈值参数化：

```python
class ClarificationGate:
    def __init__(self, registry=None):
        self.registry = registry
        # 阈值参数化
        self.AMBIGUITY_SCORE_DIFF = 2       # Ontology 歧义阈值
        self.TABLE_RELEVANCE_DIFF = 5       # 表歧义阈值
        self.METRIC_SCORE_DIFF = 5          # 指标歧义阈值
        self.ABSOLUTE_CONFIDENCE_MIN = 10   # 绝对置信度下限
```

**触发条件：**
- 歧义检测：`top_score - second_score <= threshold`（相对差距小）
- **新增：** 即使无歧义，若 `top_score < ABSOLUTE_CONFIDENCE_MIN`，也触发 warn

**示例：**
- Ontology A 得分 8，Ontology B 得分 7 → diff = 1（< 2，歧义）✅
- Ontology A 得分 8，无第二名 → 绝对置信度 8 < 10 → 触发 warn ✅

---

### 🔍 评审 5：Phase 5 LLM 做 EXPLAIN 分析存在幻觉风险

**问题：** 让 LLM 直接解释执行计划可能编造索引信息、错误解释性能瓶颈。

**修正方案：**

| 步骤 | 执行方 | 具体内容 |
|------|--------|---------|
| EXPLAIN 执行 | 🟩 脚本 | 执行 `EXPLAIN` 命令，解析 cost/rows/key 等结构化指标 |
| 结果翻译 | 🟦 LLM | 将结构化指标翻译成自然语言（如"预计扫描 10 万行，耗时 0.5s"） |
| 业务解读 | 🟦 LLM | 基于 SemanticTaskSpec 中的业务定义进行解读 |

**约束：** LLM 解读时必须关联 `SemanticTaskSpec.semantic_context`，禁止自由发挥。

---
