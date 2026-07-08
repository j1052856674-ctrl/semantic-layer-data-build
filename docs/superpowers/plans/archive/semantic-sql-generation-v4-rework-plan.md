# Semantic SQL Generation v4.0 重构实施计划

> **版本**: v3.4
> **日期**: 2026-07-03
> **定位**: 基于 `api-design-unified-v4.0.md` 的 Skill 重构实施计划
> **核心变更**: Skill 职责收缩至「语义理解 → SQL 生成」，输出「SQL + 命中过程」，后续执行与报告不处理

---

## 1. 定位与使用场景

本项目是为 **Claude Code 会话内使用** 而设计的 Skill。

**核心定位**：
- Skill **只负责语义理解到 SQL 生成**
- **不执行 SQL**、**不生成报告**
- 最终输出：**SQL + 命中过程**（命中了哪些表/字段/规则、推理逻辑）
- 命中过程本身即日志，可解释、可审计

**适用场景**：

| 场景 | 示例 | 输出 |
|------|------|------|
| 标准化查询 | "昨天订单成交金额" | SQL + 命中过程 |
| 复杂分析 | "为什么上周 GMV 下降了" | SQL + 命中过程 + 归因分析过程 |

**关键约束**：
- **运行环境**：Claude Code 会话内，不依赖外部常驻服务
- **API 定位**：仅用于配置查询和元数据获取（知识库）
- **LLM 定位**：意图识别、SQL 生成、归因分析的逻辑推理
- **本地 Python**：Agent 方案中负责辅助计算（如 Diagnostics 贡献度），Workflow 方案不使用 Python

---

## 2. 项目背景与目标

### 2.1 背景

现有 `semantic-sql-generation` v3.2 采用 Agent-Driven 架构，但缺乏与 v4.0 统一 API 的对齐。随着 `api-design-unified-v4.0.md` 的定稿，需要重构 Skill。

### 2.2 目标

产出两个独立 Skill：

| Skill | 定位 | 适用场景 | 特点 |
|-------|------|----------|------|
| **`semantic-sql-generation-workflow`** | **纯 Skill 编排** | 标准化查询（如"昨天 GMV""本月订单量"） | 高确定性，不 dispatch Agent，不使用 Python 脚本 |
| **`semantic-sql-generation-agent`** | **Agent 驱动** | 复杂分析（如"为什么下降""哪个品类贡献最大"） | 需多轮推理，dispatch Agent，可使用 Python 脚本辅助计算 |

---

## 3. 设计原则

| 原则 | 说明 |
|------|------|
| **职责边界清晰** | Skill 只到 SQL 生成，不执行、不报告 |
| **API 是知识库** | API 只提供配置查询（Ontology、Table、Rule 的元数据），不执行 SQL |
| **LLM 是智能核心** | 意图识别、SQL 生成、归因分析的逻辑推理，均由 LLM 完成 |
| **Workflow 纯 Prompt** | Workflow 方案是纯 Prompt 编排，不 dispatch Agent，不使用 Python 脚本 |
| **Agent 可扩展** | Agent 方案可以 dispatch Agent，可使用 Python 脚本做辅助计算 |
| **输出即日志** | 命中过程（命中了哪些表/字段/规则、推理逻辑）天然就是可解释日志 |

---

## 4. 核心职责分配（LLM / API / Python）

### 4.1 职责矩阵

| 环节 | LLM | API | 本地 Python（Agent 方案） | 本地 Python（Workflow 方案） |
|------|-----|-----|--------------------------|----------------------------|
| **Planner** | ✅ 意图识别、关键信息提取 | `GET /api/v1/query/search` | ❌ 不适用 | ❌ 不适用 |
| **SQL Builder** | ✅ 根据表结构生成 SQL | `GET /api/v1/config/tables/{name}` | ❌ 不适用 | ❌ 不适用 |
| **Diagnostics** | ✅ 维度选择、分析逻辑 | ❌ | ❌ **不涉及** | ❌ **不涉及** |

### 4.2 SQL 执行说明

- **Skill 不执行 SQL**，也不校验 SQL 安全性（由调用方负责）
- SQL 执行由以下方式之一完成：
  - **后端 API**：`POST /api/v1/query/execute`（调用方决定）
  - **MCP 工具**：Claude Code 通过 MCP 连接数据库执行
  - **用户手动**：Skill 输出 SQL，由用户在 Claude Code 会话中确认后执行

---

## 5. 整体架构

### 5.1 输出物：SQL + 命中过程

```json
{
  "sql": "SELECT SUM(gmv) FROM eco.order_detail WHERE dt = '2026-07-02'",
  "hit_process": {
    "intent": "聚合查询（订单成交金额）",
    "time_resolution": "昨天 → 2026-07-02",
    "ontology": "ont.entity.order",
    "tables": ["eco.order_detail"],
    "metrics": ["metric.order_gmv"],
    "filters": [{"field": "dt", "value": "2026-07-02"}],
    "rules_applied": ["rule.gmv_calculation"]
  },
  "reasoning": "用户询问'昨天订单成交金额'，识别为聚合查询意图，命中订单实体 Ontology，使用订单明细表，应用 GMV 计算规则，时间解析为昨天（2026-07-02）"
}
```

### 5.2 Workflow 方案（纯 Skill 编排，只支持 simple_query）

```
用户问题（Claude Code 会话中输入）
    │
    ▼
Step 0: Context Builder（LLM 上下文整合）
    │         输入: prompt.md + 历史对话上下文（如有）
    │         输出: step-0/contextualized_query.json
    ▼
Step 1: Planner（LLM 意图识别）
    │         API: GET /api/v1/query/search（搜索实体）
    │         输出: step-1/spec.json
    ▼
Step 2: SQL Builder（LLM 生成 SQL）
    │         API: GET /api/v1/config/tables/{name}（获取表结构）
    │         输出: step-2/sql_plan.json
    ▼
Step 3: Hit Process Formatter（LLM 生成命中过程）
              输出: step-3/hit_process.json + final_output.json
```

**核心特征**：
- **不 dispatch Agent**，Claude Code 按 `workflow.md` 顺序执行
- **不使用 Python 脚本**，纯 Prompt 驱动
- **不支持归因查询**（无 Diagnostics 步骤）
- **最终输出**：`final_output.json`（包含 SQL + 命中过程）

### 5.3 Agent 方案（Agent 驱动，支持 simple_query + attribution_query）

```
用户问题（Claude Code 会话中输入）
    │
    ▼
Orchestrator Agent dispatch Context Builder Agent
    │
    ▼
dispatch Planner Agent
    │
    ├─ [intent_type: simple_query]
    │   │
    │   SQL Builder Agent -> Hit Process Formatter Agent
    │
    └─ [intent_type: attribution_query]
        │
        SQL Builder Agent -> Diagnostics Agent（LLM 选维度 + Python 计算贡献度）
        │
        Hit Process Formatter Agent
```

**核心特征**：
- **dispatch 子 Agent**，每个 Agent 自主决策
- **可使用 Python 脚本**（`diagnostics_engine.py`）→ **已移除，纯 LLM 处理**
- **支持归因查询**（Diagnostics 步骤，纯 LLM，不使用 Python 脚本）
- **最终输出**：`final_output.json`（包含 SQL + 命中过程 + 归因分析 SQL 片段）

### 5.4 编排方式差异

| 维度 | Workflow 方案 | Agent 方案 |
|------|---------------|------------|
| **Orchestrator** | `workflow.md`（线性流程定义） | Agent Prompt（`agents/orchestrator.md`）dispatch 子 Agent |
| **执行方式** | Claude Code 按流程定义逐步执行 | `Agent()` 工具 dispatch |
| **Context Builder** | Step 0（workflow.md 内定义） | Agent（`agents/context-builder.md`）|
| **Planner** | 直接调用 LLM | Agent（`agents/planner.md`）调用 LLM |
| **SQL Builder** | 直接调用 LLM | Agent（`agents/sql-builder.md`）调用 LLM |
| **Diagnostics** | ❌ **不涉及** | ✅ Agent + Python 脚本 |
| **最终输出** | `final_output.json` | `final_output.json` |
| **智能决策** | 规则驱动（代码硬编码分支） | LLM 自主决策 |
| **延迟** | 低（无 Agent dispatch 开销） | 较高 |

---

## 6. 目录结构

### 6.1 Workflow 方案（纯 Skill 编排，无 Agent，无 Python 脚本）

```
semantic-sql-generation-workflow/
├── SKILL.md              # 入口：简介、使用方式、适用场景对比、高层流程图
├── workflow.md           # 详细流程定义（每步调用什么 API/LLM，输入输出文件）
└── references/
    ├── api-contracts.md  # API 接口契约（来自 API.md）
    └── file-contracts.md # 文件契约 + 日志规范 + state.yaml Schema
```

**核心文件说明**：
- `SKILL.md`：入口文件，包含 Skill 简介、使用方式、适用场景对比、高层流程图（1 页概览）
- `workflow.md`：详细流程定义，包含每一步的具体操作（调用什么 API、调用什么 LLM、Prompt 模板片段、输入输出文件路径）
- **没有 `agents/` 目录**（不 dispatch Agent）
- **没有 `scripts/` 目录**（不使用 Python 脚本）

**Claude Code 执行时**：读 `SKILL.md` → 内部引用 "详细流程见 workflow.md" → LLM 读取 workflow.md 按步骤执行。

### 6.2 Agent 方案（Agent 驱动）

```
semantic-sql-generation-agent/
├── SKILL.md                          # 入口：简介、使用方式、适用场景对比
├── agents/
│   ├── orchestrator.md               # 轻量 Orchestrator Prompt（dispatch 子 Agent）
│   ├── context-builder.md            # 上下文整合（LLM）
│   ├── planner.md                    # 意图识别 + 路由（LLM + API）
│   ├── sql-builder.md              # SQL 生成（LLM + API）
│   ├── hit-process-formatter.md    # 命中过程格式化（LLM）
│   └── diagnostics.md                # 归因分析（LLM 选维度 + 生成 SQL 片段，不使用 Python 脚本）
```

---

## 7. API 接口评估

### 7.1 API.md 已覆盖的接口（够用）

| 接口 | 用途 | Skill 中使用环节 |
|------|------|-----------------|
| `GET /api/v1/config/health` | 健康检查 | 启动检查 |
| `GET /api/v1/config/ontologies/{id}` | 获取 Ontology 定义 | Planner L2 确认 |
| `GET /api/v1/config/tables/{name}` | 获取表结构 | SQL Builder 生成 SQL |
| `GET /api/v1/config/rules/{id}` | 获取规则定义 | Hit Process Formatter 查询口径 |
| `GET /api/v1/query/search` | 搜索实体 | Planner 查找候选实体 |

### 7.2 待后端补充的接口（不影响主流程）

| 缺失接口 | 用途 | 当前替代方案 |
|----------|------|-------------|
| `POST /api/v1/query/execute` | SQL 执行 | **不处理**，由调用方执行 |
| `POST /api/v1/validate/rules` | SQL 预验证 | **不处理**，由调用方校验 |

**结论**：`API.md` 中的接口**够用**，Skill 主流程不依赖缺失接口。

---

## 8. 关键设计点

### 8.1 Context Builder（上下文整合）

- **职责**：将用户原始问题与历史对话上下文整合，补全时间、消解指代
- **LLM**：理解用户问题，结合历史对话上下文，输出补全后的查询
- **API**：`GET /api/v1/config/ontologies/{id}` 获取 Ontology 定义（含状态映射）
- **输入**：`prompt.md` + 历史对话上下文（如有）
- **输出**：`step-0/contextualized_query.json`

**Workflow 方案**：在 `workflow.md` 中作为 Step 0 定义，Claude Code 按步骤执行。

**Agent 方案**：由 `agents/context-builder.md` 定义，Orchestrator 首先 dispatch。

**历史对话上下文获取方式**：

> 在 Claude Code 会话中，历史对话上下文由会话自然提供。Context Builder 在执行时，Claude Code 会将整个会话上下文作为 context 参数传入。Context Builder Agent 只需从 context 中提取最近 N 轮对话（默认最近 3 轮）即可。
> 
> **获取方式**：
> - Claude Code Skill 调用时，自动传入当前会话的完整上下文
> - Context Builder 从 context 中提取 `messages` 字段
> - 取最近 N 轮（默认 3 轮）用户和 assistant 的对话作为历史上下文
> 
> **注意事项**：
> - 历史上下文只包含对话文本，不包含之前的文件输出
> - 如果用户明确说"不用考虑之前的问题"，则忽略历史上下文

**Ontology 状态映射辅助语义理解**：

API 返回的 Ontology 包含 `states` 字段：

```json
"states": [
  {"id": 20, "name": "订单关闭"},
  {"id": 350, "name": "审核通过"},
  {"id": 360, "name": "订单完成"}
]
```

Context Builder 可利用此映射做语义理解：
- 用户说"关闭的订单" → `forder_state = 20`
- 用户说"已审核通过的" → `forder_state >= 350`

**Clarification Gate（澄清门）**：

当以下条件满足时，停止流程并询问用户：

| 场景 | 判定条件 | 询问内容 |
|------|----------|----------|
| **意图不明确** | 无法确定是 simple_query 还是 attribution_query | "您是想查询数据，还是分析原因？" |
| **时间描述模糊** | 时间描述为"最近""这段时间"等无明确范围 | "请明确时间范围，如'最近7天''本月''上周'" |
| **指代消解失败** | 存在"这个""那个"但前文无明确指代 | "请明确您指的指标/表是？" |
| **多 Ontology 匹配** | 同一关键词匹配到多个 Ontology | "您想查询哪个实体的数据？" |

### 8.2 Planner

- **LLM**：理解用户问题，识别意图（simple vs attribution），提取关键信息（时间、维度、指标）
- **API**：`GET /api/v1/query/search` 搜索相关实体
- **输入**：`step-0/contextualized_query.json`（由 Context Builder 输出）
- **输出**：`step-1/spec.json`（含 `intent_type`、`breakdown_by` 等）

**归因路由触发条件**（仅 Agent 方案）：

| 规则 | 匹配条件 | 示例 |
|------|----------|------|
| **显式归因** | 用户问题包含 `(为什么|原因|贡献|归因|哪个.*最多|占比)` 且包含可拆分维度 | "为什么昨日订单下降" |
| **默认** | 不匹配以上规则 | "昨天订单成交金额" |

**Workflow 方案**：只支持 simple_query，不涉及归因路由。

### 8.2 SQL Builder

- **LLM**：根据 `spec.json` 和表结构生成 SQL
- **API**：`GET /api/v1/config/tables/{name}` 获取表结构，作为 LLM 生成 SQL 的上下文
- **输入**：`step-1/spec.json`
- **输出**：`step-2/sql_plan.json`

**表名处理规则**：

API 返回的 Table ID 带 `table.` 前缀，SQL Builder 生成 SQL 时需要剥离：

| API 返回 | SQL 中使用 |
|----------|-----------|
| `table.eco.order_detail` | `eco.order_detail` |

**物理实例选择策略**：

API 返回的 Table 包含 `physical_instances`：

```json
"physical_instances": [
  {
    "physical_name": "lx_dwd.dwd_ord_eco_order_detail_df",
    "engine": "hive",
    "database": "lx_dwd",
    "partition_field": "f_p_date",
    "role": "primary"
  },
  {
    "physical_name": "lx_dwd.dwd_ord_eco_order_detail_df",
    "engine": "starrocks",
    "database": "lx_dwd",
    "partition_field": "无分区/待确认",
    "role": "secondary"
  }
]
```

选择策略：

| 优先级 | 选择逻辑 |
|--------|----------|
| **P1** | 默认选择 `role: "primary"` 的实例 |
| **P2** | 如果用户指定了 engine，按指定 engine 选择 |
| **P3** | 如果 primary 不可用，fallback 到 secondary |

**Rule SQL 片段嵌入规则**：

API 返回的 Rule 中 `sql` 字段是片段，需要嵌入到完整 SQL 中：

```json
{
  "id": "rule.eco.order_trade_success",
  "sql": "forder_state >= 360"
}
```

嵌入规则：
- Rule SQL 片段放入 `WHERE` 子句（如 `forder_state >= 360`）
- 多个 Rule 片段用 `AND` 连接
- 如果 Rule SQL 是 `CASE WHEN` 片段，放入 `SELECT` 子句

**Clarification Gate（澄清门）**：

| 场景 | 判定条件 | 询问内容 |
|------|----------|----------|
| **指标歧义** | 同一 Ontology 下多个同名指标 | "您想查询哪个指标？" |
| **口径歧义** | 存在多条 Rule 匹配同一指标 | "存在多条口径，您想用哪条？" |
| **物理实例歧义** | 存在多个 engine 实例且未指定 | "请选择查询引擎：Hive / StarRocks？" |

### 8.2.5 Orchestrator Dispatch 流程（Agent 方案）

`agents/orchestrator.md` 中的 dispatch 逻辑：

```markdown
## Dispatch 流程

1. **Step 0: dispatch Context Builder Agent**
   - 输入：`prompt.md` + 历史对话上下文
   - 输出：`step-0/contextualized_query.json`
   - 说明：始终首先执行，补全上下文

2. **Step 1: dispatch Planner Agent**
   - 输入：`step-0/contextualized_query.json`
   - 输出：`step-1/spec.json`
   - 说明：进行意图识别和 Ontology 路由

3. **Step 2: dispatch SQL Builder Agent**
   - 输入：`step-1/spec.json`
   - 输出：`step-2/sql_plan.json`
   - 说明：根据表结构生成 SQL

4. **Step 3: 根据 intent_type 分支**
   - `simple_query`：
     - 直接 dispatch Hit Process Formatter Agent
   - `attribution_query`：
     - 先 dispatch Diagnostics Agent
     - 再 dispatch Hit Process Formatter Agent

5. **Step 4: 组装 final_output.json**
   - 读取各步骤输出，组装为最终输出
```

**Dispatch 条件判定**：

| 步骤 | Agent | 触发条件 | 输入文件 | 输出文件 |
|------|-------|----------|----------|----------|
| Step 0 | Context Builder | 始终执行 | `prompt.md` | `step-0/contextualized_query.json` |
| Step 1 | Planner | Step 0 完成后 | `step-0/contextualized_query.json` | `step-1/spec.json` |
| Step 2 | SQL Builder | Step 1 完成后 | `step-1/spec.json` | `step-2/sql_plan.json` |
| Step 3a | Diagnostics | `intent_type == "attribution_query"` | `step-2/sql_plan.json` | `step-2b/diagnostics.json` |
| Step 3b | Hit Process Formatter | Step 2（或 Step 3a）完成后 | `step-2/sql_plan.json` + 可选 `step-2b/diagnostics.json` | `step-3/hit_process.json` + `final_output.json` |

### 8.3 Hit Process Formatter

- **职责**：将 Planner 和 SQL Builder 的结果格式化为「命中过程」
- **LLM**：生成自然语言解释（为什么命中这些表/字段/规则）
- **输入**：`step-1/spec.json`、`step-2/sql_plan.json`
- **输出**：`step-3/hit_process.json`

> **优化**：Hit Process Formatter **不调用 API**，规则信息（`rules_applied`）从 SQL Builder 的输入输出中继承，减少一次 API 调用。

**命中过程格式**：

```json
{
  "intent": "聚合查询（订单成交金额）",
  "time_resolution": "昨天 → 2026-07-02",
  "ontology": "ont.entity.order",
  "tables": ["eco.order_detail"],
  "metrics": ["metric.order_gmv"],
  "filters": [{"field": "dt", "value": "2026-07-02"}],
  "rules_applied": ["rule.gmv_calculation"],
  "reasoning": "用户询问'昨天订单成交金额'，识别为聚合查询意图，命中订单实体 Ontology..."
}
```

### 8.4 Diagnostics（简化版，仅 Agent 方案）

> **重要**：根据 v3.2 定位，Skill **不执行 SQL**，因此 Diagnostics **不计算数值贡献度**，只输出**归因分析的 SQL 片段**。

- **LLM**：选择拆分维度（时间/地区/品类），生成归因分析的 SQL 片段
- **不使用 Python 脚本**
- **不执行 SQL，不计算贡献度**
- **输入**：`step-2/sql_plan.json`
- **输出**：`step-2b/diagnostics.json`（归因分析的 SQL 片段）
- **兜底**：若无时间字段，跳过归因，降级为 `simple_query`

**Diagnostics 输出格式**：

```json
{
  "attribution_type": "维度拆解",
  "dimension": "region",
  "dimension_name": "地区",
  "base_sql": "SELECT SUM(gmv) FROM eco.order_detail WHERE dt = '2026-07-02'",
  "attribution_sql": "SELECT region, SUM(gmv) as gmv FROM eco.order_detail WHERE dt = '2026-07-02' GROUP BY region",
  "reasoning": "用户询问'为什么下降'，选择按地区拆解，生成归因分析 SQL 片段，由调用方执行后计算贡献度"
}
```

**模板选择机制**：

| 优先级 | 选择逻辑 |
|--------|----------|
| **P1** | 从 `spec.json` 中提取用户**显式指定**的 `breakdown_by` |
| **P2** | 若未指定，按**维度基数从大到小**自动选择 |
| **P3** | 兜底：若无任何可用维度，跳过归因 |

**职责边界**：

| 职责 | Diagnostics Agent | 调用方 |
|------|-------------------|--------|
| 选择拆分维度 | ✅ LLM | ❌ |
| 生成归因 SQL 片段 | ✅ LLM + Python | ❌ |
| 执行 SQL | ❌ | ✅ 调用方 |
| 计算贡献度（同比/环比/占比） | ❌ | ✅ 调用方 |

### 8.5 API 降级策略（各 Agent Prompt 统一写入）

```markdown
## 降级策略
- API 超时（> 5s）或返回 5xx：重试 1 次，仍失败则读取本地 `data/` 目录下的 YAML 文件
- API 返回 404：直接报错，提示用户检查配置
- API 返回 4xx（非 404）：读取本地缓存或 YAML 降级
```

---

## 9. 文件契约（runs/{run-id}/）

```
runs/{run-id}/
  state.yaml                          # 全局状态（当前步骤、意图类型、执行状态）
  prompt.md                           # 用户原始问题
  run-log.md                          # 统一执行日志（append-only，每行独立 JSON）
  
  step-0/
    contextualized_query.json         # Context Builder 输出（补全后的查询）
  
  step-1/
    spec.json                         # Planner 输出 (SemanticTaskSpec)
    
  step-2/
    sql_plan.json                       # SQL Builder 输出
    
  step-2b/                            # Diagnostics 输出（归因分支，仅 Agent 方案）
    diagnostics.json
    
  step-3/
    hit_process.json                  # Hit Process Formatter 输出
    
  final_output.json                     # 最终输出（SQL + 命中过程 + 归因分析过程）
```

### 9.1 state.yaml Schema

```yaml
run_id: run-2026-0703-001
current_step: step-3                # 当前执行到哪一步
status: running                     # running | completed | failed | degraded
intent_type: simple_query           # simple_query | attribution_query
error_count: 0

steps:
  step-1:
    status: completed               # pending | in_progress | completed | failed
    input: prompt.md
    output: step-1/spec.json
    started_at: "2026-07-03T10:00:00Z"
    completed_at: "2026-07-03T10:00:05Z"
    duration_ms: 5000
    retry_count: 0
  step-2:
    status: completed
    input: step-1/spec.json
    output: step-2/sql_plan.json
    started_at: "2026-07-03T10:00:06Z"
    completed_at: "2026-07-03T10:00:10Z"
    duration_ms: 4000
    retry_count: 0
  step-3:
    status: in_progress
    input: step-2/sql_plan.json
    output: step-3/hit_process.json
    started_at: "2026-07-03T10:00:11Z"
    completed_at: null
    duration_ms: null
    retry_count: 0
```

### 9.2 final_output.json Schema

```json
{
  "sql": "SELECT SUM(gmv) FROM eco.order_detail WHERE dt = '2026-07-02'",
  "hit_process": {
    "intent": "聚合查询（订单成交金额）",
    "time_resolution": "昨天 → 2026-07-02",
    "ontology": "ont.entity.order",
    "tables": ["eco.order_detail"],
    "metrics": ["metric.order_gmv"],
    "filters": [{"field": "dt", "value": "2026-07-02"}],
    "rules_applied": ["rule.gmv_calculation"]
  },
  "reasoning": "用户询问'昨天订单成交金额'，识别为聚合查询意图，命中订单实体 Ontology，使用订单明细表，应用 GMV 计算规则，时间解析为昨天（2026-07-02）",
  "diagnostics": null
}
```

**diagnostics 字段处理规则**：

| 方案 | intent_type | diagnostics 字段值 | 说明 |
|------|-------------|---------------------|------|
| **Workflow** | simple_query | `null` | Workflow 方案不支持归因查询 |
| **Agent** | simple_query | `null` | 非归因查询，无 diagnostics |
| **Agent** | attribution_query | 有值 | 包含归因分析的 SQL 片段 |

**说明**：
- Workflow 方案：`diagnostics` 字段**始终为 `null`**
- Agent 方案：`intent_type=simple_query` 时 `diagnostics` 为 `null`；`intent_type=attribution_query` 时有值

---

## 10. run-log.md 写入机制

> **关于 trace_id**：当前版本不使用 trace_id。`run_id` 已足够定位一次完整执行。如果在 Claude Code 会话中多次执行 Skill，可在 `run_id` 中增加执行次数后缀（如 `run-2026-0703-001-1`）。trace_id 作为未来扩展点。

### 10.1 Workflow 方案

每个 Step 的 Prompt 模板末尾，要求 LLM 在执行完毕后**追加 JSON 日志到 run-log.md**：

```markdown
## 日志记录
执行完成后，请在 `runs/{run-id}/run-log.md` 末尾追加一条 JSON 日志：
```json
{"timestamp": "...", "step": "step-1", "status": "completed", "duration_ms": 5000}
```
```

### 10.2 Agent 方案

- **Orchestrator**：dispatch Agent 后，记录调度日志
- **子 Agent**：各自在执行完成后，追加 JSON 日志到 `run-log.md`

---

## 11. 实施阶段

### Phase 1：基础框架（预计 2 天）

| 任务 | 说明 | 产出文件 |
|------|------|----------|
| 1.1 创建目录结构 | 两个 Skill 的目录结构（Workflow 无 agents/、无 scripts/） | 目录树 |
| 1.2 编写 Workflow `SKILL.md` | 入口 + 适用场景对比 + 高层流程图 | `semantic-sql-generation-workflow/SKILL.md` |
| 1.3 编写 Workflow `workflow.md` | 详细流程定义（每步 API/LLM、输入输出） | `semantic-sql-generation-workflow/workflow.md` |
| 1.4 编写 Agent `SKILL.md` | 入口 + 适用场景对比 + Agent 协作图 | `semantic-sql-generation-agent/SKILL.md` |
| 1.5 编写 `api-contracts.md` | API 接口契约（来自 API.md）+ 降级策略 | `references/api-contracts.md`（两个方案） |
| 1.6 编写 `file-contracts.md` | 文件契约 + 日志规范 + state.yaml Schema + run-log 写入机制 + final_output.json Schema | `references/file-contracts.md`（两个方案） |

**验收标准**：
- [ ] 目录结构正确（Workflow 无 `agents/`、`scripts/`；Agent 有）
- [ ] `SKILL.md` 和 `workflow.md` 职责边界清晰
- [ ] `file-contracts.md` 包含 run-log 写入机制和 final_output.json Schema

### Phase 2：核心逻辑（预计 4 天）

| 任务 | 说明 | 产出文件 |
|------|------|----------|
| 2.0 同步更新 Workflow `workflow.md` | 将 Phase 2 定稿的 Planner 路由规则、API 降级策略、Clarification Gate 触发条件同步写入 Workflow 方案 | `semantic-sql-generation-workflow/workflow.md` |
| 2.1 编写 `agents/context-builder.md` | 上下文整合（时间补全、指代消解、历史对话整合） | `semantic-sql-generation-agent/agents/context-builder.md` |
| 2.2 编写 `agents/planner.md` | 意图识别 + 路由（LLM + API）+ 降级策略 | `semantic-sql-generation-agent/agents/planner.md` |
| 2.3 编写 `agents/sql-builder.md` | SQL 生成（LLM + API）+ 降级策略 | `semantic-sql-generation-agent/agents/sql-builder.md` |
| 2.4 编写 `agents/hit-process-formatter.md` | 命中过程格式化（LLM） | `semantic-sql-generation-agent/agents/hit-process-formatter.md` |
| 2.5 编写 `agents/orchestrator.md` | 轻量 Orchestrator Prompt + dispatch 逻辑 | `semantic-sql-generation-agent/agents/orchestrator.md` |
| 2.6 编写 `references/state-machine.md` | Orchestrator 状态机详细定义 | `semantic-sql-generation-agent/references/state-machine.md` |
| 2.7 编写 `references/agent-template.md` | 通用 Agent Prompt 模板 | `semantic-sql-generation-agent/references/agent-template.md` |

**验收标准**：
- [ ] Workflow `workflow.md` 定义完整，包含 API/LLM 调用说明
- [ ] 所有 Agent Prompt 包含职责、API 交互、输入输出、降级策略
- [ ] Orchestrator 能正确 dispatch 各 Agent

### Phase 3：Diagnostics 与完善（预计 2 天）

| 任务 | 说明 | 产出文件 |
|------|------|----------|
| 3.1 编写 `agents/diagnostics.md` | 归因分析（LLM 选维度 + Python 计算）+ 降级策略 | `semantic-sql-generation-agent/agents/diagnostics.md` |
| 3.2 编写 `diagnostics-spec.md` | Diagnostics 规范 + 模板选择优先级 | `semantic-sql-generation-agent/references/diagnostics-spec.md` |
| 3.3 编写 `scripts/diagnostics_engine.py` | ~~贡献度计算~~ → **已移除，纯 LLM 处理** | ~~`semantic-sql-generation-agent/scripts/diagnostics_engine.py`~~ |
| 3.4 两个方案的文件同步 | `.claude/skills/` -> `.agents/skills/` | 同步脚本或手动复制 |
| 3.5 基础测试 | 验证流程、文件契约、状态机 | 测试记录 |

**验收标准**：
- [ ] Diagnostics Agent 能正确按维度拆分计算贡献度
- [ ] ~~`diagnostics_engine.py` 计算逻辑正确~~ → **已移除，纯 LLM 处理**
- [ ] 两个方案的 `.claude/skills/` 和 `.agents/skills/` 保持一致

---

## 12. 使用方式（Claude Code 会话内）

### 12.1 Workflow 方案

```bash
# 完整流程（Claude Code 按 workflow.md 顺序执行）
claude skill semantic-sql-generation-workflow "昨天订单成交金额"

# 分步调试（Claude Code 执行到指定步骤）
claude skill semantic-sql-generation-workflow --step planner --input runs/{run-id}/prompt.md
```

### 12.2 Agent 方案

```bash
# 完整流程（Orchestrator dispatch 子 Agent）
claude skill semantic-sql-generation-agent "昨天订单成交金额"

# 分步调试（参数传递模式）
claude skill semantic-sql-generation-agent --step planner --input runs/{run-id}/prompt.md
```

---

## 13. 风险与应对

| 风险 | 影响 | 应对措施 |
|------|------|----------|
| SQL 执行不在 Skill 内 | 低 | 明确职责边界，输出 SQL + 命中过程，由调用方执行 |
| API 降级逻辑不完善 | 中 | 各 Agent Prompt 包含统一降级策略（超时重试、404 报错、其他降级） |
| Workflow 与 Agent 职责混淆 | 中 | SKILL.md 开头明确适用场景对比表 |
| run-log.md 写入遗漏 | 低 | Workflow 方案每个 Step Prompt 末尾要求追加日志；Agent 方案各 Agent 各自追加 |
| 文件契约变更 | 低 | 文件契约写入 `references/file-contracts.md`，变更时统一更新 |

---

## 14. 变更记录

| 版本 | 日期 | 变更 |
|------|------|------|
| v2.1 | 2026-07-03 | 明确 Workflow 方案为**纯 Prompt 编排**，Agent 方案为**Agent 驱动** |
| v3.0 | 2026-07-03 | 职责收缩至「语义理解 → SQL 生成」，砍掉 Execution Sandbox、Presentation Agent，新增 Hit Process Formatter，输出 SQL + 命中过程 |
| v3.1 | 2026-07-03 | 新增 Context Builder（上下文整合）环节，支持历史对话信息整合、时间补全、指代消解 |
| v3.2 | 2026-07-03 | 补充 API 出入参影响：表名剥离 `table.` 前缀、物理实例选择策略（primary/secondary）、Rule SQL 片段嵌入规则、Ontology 状态映射辅助语义理解、Clarification Gate（澄清门）机制 |
| **v3.3** | **2026-07-03** | **修正 4 个 P1 问题 + 采纳 2 个 P3 优化建议**：① Phase 2 增加 Workflow workflow.md 同步更新任务；② 新增 Orchestrator Dispatch 流程章节；③ Diagnostics 重新设计为只输出归因分析 SQL 片段（不计算数值）；④ 明确 final_output.json 中 diagnostics 字段处理规则；⑤ Hit Process Formatter 不调用 API（复用 SQL Builder 数据）；⑥ Context Builder 明确历史对话上下文获取方式；⑦ run-log.md 不使用 trace_id（作为未来扩展点） |

---

## 15. 下一步行动

1. **确认本计划**：Fan 确认计划内容和时间节点。
2. **开始 Phase 1**：按任务清单逐项执行。
3. **定期同步**：每完成一个 Phase，同步进展并调整计划。

---

> **备注**：本计划为 v3.4，核心变更是 Skill 职责收缩至「语义理解 → SQL 生成」，输出「SQL + 命中过程」，不执行 SQL、不生成报告。新增 Context Builder（上下文整合）环节，支持历史对话信息整合、时间补全、指代消解。补充 API 出入参影响：表名剥离 `table.` 前缀、物理实例选择策略（primary/secondary）、Rule SQL 片段嵌入规则、Ontology 状态映射辅助语义理解、Clarification Gate（澄清门）机制。修正 4 个 P1 问题 + 采纳 2 个 P3 优化建议。**砍掉 `scripts/diagnostics_engine.py`，Diagnostics 纯 LLM 处理，不使用 Python 脚本。**
