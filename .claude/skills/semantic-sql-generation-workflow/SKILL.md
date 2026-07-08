---
name: semantic-sql-generation-workflow
description: Use when converting natural language queries to SQL in Claude Code sessions, requiring high-certainty standardized queries with context integration and ambiguity handling.
---

# Semantic SQL Generation Workflow

## Overview

This Skill converts natural language queries into SQL by:
1. Integrating historical conversation context
2. Resolving ambiguities through clarification (not guessing)
3. Generating SQL with verified table structures from API
4. (A 阶段新增) 按用户口令在会话侧通过 MCP 执行 SQL 取数，回填真实结果

**Core principle**: When in doubt, ask. Never guess table names, metrics, or time ranges.

## 禁止捏造数据（铁律，与"When in doubt, ask"并列）

取数执行环节相关的五条不可绕过规则，违反任何一条即为严重错误：

1. **任何数值只能来自 execution 真实返回**：SQL 实际跑出的数字可直接引用；除此之外，任何具体数字或近似量级（行数、金额、占比、汇总值，以及"约 X 万""数万""上千""通常在 X 左右"等量级估计）一律不得出现在输出中。
2. **执行前不写具体数值结论**：`reasoning` 及任何向用户呈现的结论中，在 `execution.status` 变为 `succeeded` 之前，禁止出现任何具体数字或近似量级结论（可作意图/方案描述，不得写"总额为 X""共 N 行""结果大概数万行"等数值/量级句式）。**自检**：执行前扫一遍 `reasoning` / `hit_process.forward` / 展示文案，凡有【数据结论数值或量级】一律删去或改为"待执行后回填"。**自检范围仅限数据结论**——SQL 字面量（如 `forder_state >= 360`、`dt = '2026-07-06'`）、解析后的时间日期、过滤参数值不在禁令内，保留。
3. **未取到数就标注"未取到数"**：当 `execution.status` 为 `failed` / `skipped`（执行未成功或未执行）时，下游反馈与结论一律标注"未取到数（{reason}）"，禁止凭模型印象、历史会话、训练知识补值。
4. **查无数据照实陈述**：`execution.status = "succeeded"` 且 `row_count = 0` 属于【查无数据】，是有效结论，须照实陈述"已执行，结果 0 行（查无数据）"，【不得】标"未取到数"（明明跑通了），【也不得】补值。同时 `preview` 对空结果用 `[]`（非 `null`），与"未执行"的 `null` 严格区分。
5. **预览截断不算部分成功**：`>30 行` 时 `run_query` 返回前 20 行 + `row_count`（总行数）。这里的 `row_count` 是引擎真实返回的总行数，必须如实陈述；预览只展示部分行【不属于】"部分成功"，不得以"只跑了一部分"为由下报总行数。"部分成功只说跑到的"仅适用于未来多步执行确实只取回部分逻辑的场景，A 阶段单 SQL 执行不触发。

> 违规示例：执行前在 reasoning 写"昨天订单总额约 123 万"或"结果大概数万行"；未执行就向用户报"共 8321 行"；SR 失败后凭印象填一个上次的数；跑了 0 行却标"未取到数"。四者皆踩红线。

## When to Use

- Standardized queries with clear intent (e.g., "yesterday's order GMV")
- High-certainty scenarios where user provides complete information
- When API is available for table structure validation

## When NOT to Use

- Complex multi-step analysis requiring reasoning
- Queries with unresolved ambiguities (use Agent scheme instead)

## API 调用规范

**重要**: 所有 API 调用必须用 Bash 的 `curl` 命令，**禁止使用 WebFetch**（不支持 localhost URL）。

```bash
curl -s 'http://localhost:8000/api/v1/config/health'
curl -s 'http://localhost:8000/api/v1/query/search?q=%E8%AE%A2%E5%8D%95%E9%87%91%E9%A2%9D'
curl -s 'http://localhost:8000/api/v1/config/tables/table.ord.order_wide'
curl -s 'http://localhost:8000/api/v1/config/rules/rule.ord.order_trade_success'
```

中文字符需要直接传递中文，curl 会自动编码。

解析响应统一用 `python -c "import json, sys; ..." ` 管道（不要把完整 JSON 倒出来，只提取关键字段）。

### 执行 SQL 取数：用 MCP，不是 curl（A 阶段新增）

【后端无 SQL 执行能力】（FastAPI 只提供配置/搜索 API；无数仓客户端依赖）。取数执行**只能会话侧**通过 MCP 服务 `lexin-data-fetch` 完成：

| 场景 | 工具 | 说明 |
|------|------|------|
| 同步取数（默认，前期主力） | `mcp__lexin-data-fetch__run_query(sql, engine?)` | 内存返回，`<=30 行`全量、`>30 行`前 20 行+总行数 |
| 异步取数（>1 万行触发） | `mcp__lexin-data-fetch__pull_data(sql, output_file, engine?)` | 后台拉 CSV，返回 `job_id` |
| 异步进度查询 | `mcp__lexin-data-fetch__check_pull_status(job_id)` | 轮询直到完成 |

- `engine` 参数取值 `starrocks` / `presto` / `hive`，**必须显式传**（见 Step 3.5 引擎决策，不依赖 MCP 自动路由）。
- 执行取数【不得用 curl 调后端】，后端没有也不计划具备执行能力。

## API Health Check

**Purpose**: 在 Skill 执行前快速检测 API 可用性

**Process**:
1. `curl -s 'http://localhost:8000/api/v1/config/health'` 检查状态
2. If status_code == 200 and data.status == "healthy": proceed with API
3. If failed: attempt to start API service (`python main.py &`), sleep 3, retry once
4. If still failed: fallback to local YAML cache with warning

## Workflow

### Step 0: Context Builder

**Purpose**: Integrate user query with conversation history

**Rules**:
- Extract antecedents from prior conversation (e.g., "this metric" → previous metric)
- Resolve time references ("yesterday" → calculate actual date)
- **After extracting antecedents, MUST validate via API** (`GET /api/v1/query/search`)
- If extracted metric not found in API → **STOP and ask user to clarify**
- If context is insufficient → **STOP and ask user for clarification**

**Output**: 写入 `logs/workflow_output/contextualized_query.json`

### Step 1: Planner

**Purpose**: Identify intent and route to correct Ontology

**Rules**:
- `curl -s 'http://localhost:8000/api/v1/query/search?q={中文关键词}'` 搜索候选实体
- If multiple entities match → **STOP and ask user to specify**
- If no entities match → **STOP and ask user to rephrase**
- Validate time references against API (not guess)

**Output**: `logs/workflow_output/spec.json`

### Step 2: SQL Builder

**Purpose**: Generate SQL with verified table structures and JOIN paths

**Rules**:
1. `curl -s 'http://localhost:8000/api/v1/config/tables/{name}'` 获取表结构
2. **调用 `/api/v1/relationships/join-path` 获取 JOIN 路径**（当查询涉及多实体时）：
   - 默认 `allow_grain_expansion=false`（v5.2 仅支持全局级开关，metric/dimension 级列入远期规划）
   - **处理响应**：
     - 安全路径（hops >= 1，无 1:N 粒度膨胀风险） → 继续 JOIN 流程
     - `UnsafeJoinPathError` → **向用户确认是否使用 UNION 策略**：说明"检测到 1:N 关联，JOIN 会导致聚合结果翻倍。建议使用 UNION 策略替代，是否继续？"，用户确认后进入 UNION 分支
     - `NoJoinPathFound` → 返回错误给用户："实体间不存在可用的 JOIN 路径"
3. Strip `table.` prefix from API-returned table IDs
4. **引擎选择优先级**（严格按顺序）：starrocks > presto > hive。从 `physical_instances` 中选择优先级最高的引擎对应的实例
5. 如果只有一种引擎 → 直接使用
6. 如果同时有 starrocks + hive → **必须选 starrocks**（性能远优于 hive，表结构一致）
7. 如果物理实例 `partition_field` 不为空 → SQL **必须包含分区过滤条件**，否则全表扫描
8. `curl -s 'http://localhost:8000/api/v1/config/rules/{id}'` 获取规则 SQL 片段
9. **生成 SQL**：
   - **JOIN 策略**（安全路径时）：按 JOIN 路径的 edges 生成 JOIN 子句，确保 JOIN 条件正确，注意 N:1 聚合方式避免粒度膨胀
   - **UNION 策略**（UnsafeJoinPathError + 用户确认后）：
     1. 为每个实体分别写子查询
     2. 确保所有子查询 SELECT 列的类型和别名一致
     3. 使用 `NULL` 填充不存在的字段
     4. 每个子查询增加 `source` 鉴别列（如 `'order' AS source`）
     5. 使用 `UNION ALL` 合并结果
     6. 在最终外层查询中做聚合

**UNION 策略示例**：
```sql
SELECT 
  SUM(gmv) AS total_gmv 
FROM (
  -- 订单实体子查询
  SELECT 
    forder_id AS id,
    ftotal_amount AS gmv,
    'order' AS source
  FROM dwd_ord_order_detail_df
  WHERE forder_status = 'success'
  
  UNION ALL
  
  -- 退款实体子查询
  SELECT 
    frefund_id AS id,
    frefund_amount AS gmv,
    'refund' AS source
  FROM dwd_ord_refund_detail_df
  WHERE frefund_status = 'completed'
) t
```

**Output**: `logs/workflow_output/sql_plan.json`

### Step 3: Hit Process Formatter

**Purpose**: Format output with hit process

**Output**: `logs/workflow_output/final_output.json`

### Step 3.5: Execute（跑数）

**Purpose**: 按【用户口令】在会话侧通过 MCP 执行 SQL 取数，把真实结果回填到 `final_output.execution`。执行前 SQL 已由 Step 3 产出并选定 `physical_instance.engine/database/table`。

**完整流程**（严格按顺序，不要跳过）：

1. **多表 JOIN 安全检测**：SQL 最外层 FROM/JOIN 逻辑基表 >= 2 时，检查 Step 2 中 `/relationships/join-path` 的调用结果：
   - **安全路径已获取** → 正常执行（JOIN 或 UNION SQL 已在 Step 2 生成）
   - **未调用 join-path API** 或 **NoJoinPathFound** → 不执行。回填 `execution.status = "skipped"`，向用户反馈"无法获取跨表关联路径，暂无法执行"，追加一行到执行日志，直接进入 Step 4
   - 无法判定逻辑基表数时，按【视为跨表、需 join-path 确认】处理
2. **展示 + 询问**：展示 SQL + hit_process，询问用户："是否执行此 SQL 取数？回复『跑』执行，『改』回到生成，其他视为不跑。"
3. **处理用户口令**（以整句意图为准，关键字出现不等于授权执行）：
   - 表达执行意图且无否定/延迟修饰（如「跑」「跑一下」「执行」「跑吧」）→ 按【引擎决策】执行
   - 含「跑/执行」但被否定或延迟词修饰（如「先别跑」「别执行」「等下再跑」「跑不了就算了」「不跑」）→ 归为【不跑】
   - 收到「改」→ 回到 Step 2 重新生成
   - 其他 → `execution.status = "skipped"`，进入 Step 4
4. **回填结果**：执行结果写入 `final_output.execution`，追加执行日志，进入 Step 4。

**引擎决策（写死，显式传 engine 给 MCP，不依赖自动路由）**：

| 选定实例 | 执行引擎 | 失败回退顺序 |
|----------|----------|--------------|
| starrocks | `engine=starrocks`（跑 StarRocks） | SR → Presto → Hive |
| hive | `engine=presto`（默认读同一份 HDFS） | Presto → Hive（`engine=hive`） |

- 语义总结：**hive 实例** = "可走 Presto 或 Hive"；**starrocks 实例** = "走 SR"。显式传 engine 表达配置层意图。`engine` 参数【禁止留空】传给 `run_query`/`pull_data`——留空会触发 MCP 自动路由，而 9 张 SR/hive 物理名相同的表会被路由错引擎。
- **presto 复用 hive 物理表名**：配置中【无单独 presto 实例】（presto 经 HCatalog 读 hive 那份 HDFS 数据）。因此回退/选定到 `engine=presto` 时，物理表名【等于该表 hive 实例的 physical_name】，绝不取 engine=presto 实例（不存在）。仅 `engine=hive` 时物理名同样是 hive 实例的 physical_name。即 presto 与 hive 共用 hive 实例的 physical_name。
- **SR 回退到 presto/hive 时，2 张物理名不同的表必须重建 SQL**（SR 表名 ≠ hive 表名）：
  - `table.eco.giftcard_order`：SR=`lx_dws.dws_mk_eco_buy_giftcard_detail_df1` / hive & presto=`lx_dws.dws_mk_eco_buy_giftcard_detail_df`
  - `table.usr.user_basic_tags`：SR=`dp_fk_mart.dws_usr_all_flag_df` / hive & presto=`lx_dwd.dwd_usr_all_user_flag_df`
  - 重建方式：重新调 `GET /api/v1/config/tables/{name}` 取该表**hive 实例**的 `physical_name`（presto/hive 共用此名），替换 SQL 中的 SR 表名后再执行。
  - 其余 9 张 SR/hive 物理名相同的表（SR 是 hive 表的 OLAP 镜像，同源数据）回退 presto/hive 时表名不变，无需重建。
- 显式传 engine 的原因：9 张表 SR/hive 物理名相同，自动路由分不清配置层意图。

**执行工具**（见"API 调用规范 > 执行 SQL 取数"）：
- 同步取数（默认）→ `mcp__lexin-data-fetch__run_query(sql, engine)`，内存返回。
- 异步取数（>1 万行触发，前期手动）→ `mcp__lexin-data-fetch__pull_data` + `check_pull_status` 轮询。

**结果呈现**：
- `run_query` 内存返回：`<=30 行` 全量返回；`>30 行` 返回前 20 行 + 总行数。
- 预留"按规模自动判断"开关：前期手动触发；积累后切换，阈值预定 `>1 万行` 走 `pull_data` 异步。

**重试（写死）**：
- 语法/权限错误 → **不重试**，报错让用户改 SQL，`execution.status = "failed"`。
- 超时/OOM/引擎不可达 → 降级重试，最多 2 次，不死循环；降级路径记入 `execution.fallback_from`。

**执行日志**：每次执行（含 skipped/failed）追加一行 JSON 到 `logs/query_execution/exec_YYYY-MM-DD.jsonl`（日期取当天，append-only）。字段结构见 `references/file-contracts.md`。



## 展示模板（Step 3.5 & Step 4 严格按此渲染，不再即兴）

所有用户可见输出按固定块渲染。**日志字段**（session_id / result_digest / duration_ms / retry_count / fallback_from 完整路径 / physical_table 全名）只写文件（`logs/query_execution/exec_*.jsonl`），不进对话。引擎透明度用一句话简述（如 `starrocks` 或 `presto（由 starrocks 降级）`），不堆原始字段值。

### 执行前块（Step 3.5 展示 + 询问口令）

```
## 🧮 查询方案
**意图**：{intent}
**表**：{logic_table} → {engine} · {database}.{physical_table}

### SQL
```sql
{sql}  -- 行内注释标注每个过滤条件的业务含义（如 -- 数据日期=昨天、-- 仅退费订单）
```

**口径**：{one_line_caliber}（度量字段+聚合方式+单位转换+过滤限定）

❓ 是否执行此 SQL 取数？回复「跑」执行，「改」回到生成，其他视为不跑。
```

**规则**：
- SQL 必须带行内注释（`--`）解释 `WHERE` 中每个条件的业务含义，非技术用户也能读懂
- 口径一行说清 度量、聚合、单位转换、过滤限定
- 执行前 block 不得出现任何数据结论或数值量级（铁律 #2）

### 执行后块（Step 4 展示结果 + 总结 + 追问 + 反馈融合询问）

按 `execution.status` 分流：

| status | 图标 | 结果区 | 总结 | 追问 |
|--------|------|--------|------|------|
| `succeeded` + row>0 | ✅ | 数据表（≤30 行全量；>30 行前 20 行 + 注明总行数） | 谁+何时+什么指标+多少+口径 | 按查询类型提议 2–3 个 |
| `succeeded` + row=0 | ✅ | `（结果 0 行，查无数据）` | 如实陈述 0 行 | 建议换时间/放宽条件 |
| `failed` | ❌ | 不展示 | 未取到数（{error}） | 建议改 SQL/换引擎 |
| `skipped` | ⏭️ | 不展示 | 未执行（跳过） | 无 |

#### succeeded + row>0 完整模板

```
## 🧮 SQL & 口径
```sql
{sql_with_inline_comments}
```
引擎 {engine_actual} · 表 {database}.{physical_table}

## 📊 结果
| {col1} | {col2} | ... |
|--------|--------|-----|
| {val}  | {val}  | ... |

**{时间}{指标}{数值}{单位}**。口径：{one_line_caliber}。

❓ 这个数对吗？不对请指出问题；或选一个继续：
① {追问选项1} ② {追问选项2} ③ {追问选项3} ④ 其他
```

#### succeeded + row=0 模板

```
## 🧮 SQL & 口径
```sql
{sql_with_inline_comments}
```
引擎 {engine_actual} · 表 {database}.{physical_table}

## 📊 结果
已执行，结果 0 行（查无数据）。

❓ 这个结论对吗？或选一个继续：
① 换时间范围重查 ② 放宽过滤条件 ③ 其他
```

#### failed / skipped 模板

```
## 🧮 SQL
```sql
{sql_with_inline_comments}
```

{图标} {status_conclusion}（如：未取到数（OOM）/ 未执行（跳过）/ 无法获取跨表关联路径）

❓ 需要调整 SQL 重试吗？
```

### 追问维度池（按查询类型选 2–3 个，不堆满）

| 查询类型 | 备选追问 |
|----------|----------|
| 单值聚合 | ① 近 7 天趋势 ② 维度下钻（如按类型/区域） ③ 口径切换（如净额 vs 总额） |
| 分组聚合 | ① 补加合计行 ② 换维度 ③ TopN / BottomN |
| 明细列表 | ① 排序（金额最大/最新） ② 加过滤 ③ 换时间范围 |
| 查无数据 | ① 换时间范围 ② 放宽过滤条件 ③ 确认表是否覆盖 |

**边界**：追问只**提议** SQL 可达的下一步，不自动执行；不暗示"当前结果有问题"。

### 总结性一句话规则

- **格式**：谁 + 何时 + 什么指标 + 多少 + 单位 + 口径
- **数值**：只来自 `execution.preview` / `row_count`，禁止外部来源
- **口径**：复述 hit_process 中的度量+过滤+转换逻辑
- **禁止**：优劣/趋势/异常判断（无外部基准=捏造）

### Step 4: Feedback Collection

**Purpose**: 展示 SQL + 跑出来的数，等待用户反馈

**流程** (严格按顺序执行，不要跳过)：

1. **展示结果**：按 Output Format 展示 SQL、hit_process 与 execution（若 `execution.status` 非 `succeeded`，执行结果区域必须明确标注"未取到数"）
2. **询问用户**："这个 SQL + 跑出来的数正确吗？如果不正确，请告诉我哪里错了（SQL 问题 / 跑数结果问题）。"
3. **停止，等待用户回复** — 不要在用户回复前就结束流程
4. **根据用户回复处理**：
   - 用户确认正确 → 调用 API 创建反馈记录：`POST /api/v1/feedback`，status: `"open"`，`user_feedback` 中 `status: "resolved"`，`problem_category: null`
   - 用户报告错误 → 调用 API 创建反馈记录：`POST /api/v1/feedback`，status: `"open"`，`user_feedback` 中 `status: "rejected"` + 问题分类 (table/metric/time/filter/execution/other) 和用户修正
   - 用户没有回复 → **不记录任何反馈**，直接结束

**API 调用示例**：
```bash
curl -s -X POST 'http://localhost:8000/api/v1/feedback' \
  -H 'Content-Type: application/json' \
  -d '{
    "session_id": "uuid-here",
    "user_query": "昨天订单金额",
    "llm_output": {"sql": "...", "hit_process": {...}, "execution": {...}},
    "user_feedback": {"status": "resolved", "problem_category": null}
  }'
```

**核心原则**：没有用户回复，就不创建反馈记录。不要预创建。

**Output**：通过 API 创建，文件存到 `runtime/feedback/active/{session_id}.json`（由 FeedbackCollector 自动处理）

## Clarification Gate

**Trigger conditions** (STOP and ask user):

| Condition | Action |
|-----------|--------|
| Ambiguous intent | Ask: "Do you want to query data or analyze reasons?" |
| Multiple matching metrics | Ask: "Which metric do you mean? [List options]" |
| Unresolved pronouns | Ask: "Which metric/table do you refer to?" |
| Missing time range | Ask: "Please specify the time range" |
| API timeout after retry | Log warning, proceed with local YAML fallback |

## Output Format

```json
{
  "sql": "SELECT ...",
  "hit_process": {
    "intent": "...",
    "tables": ["..."],
    "metrics": ["..."],
    "filters": [...],
    "physical_instance": {"engine": "...", "database": "...", "table": "...", "role": "primary"}
  },
  "execution": {
    "status": "pending",
    "trigger": "manual",
    "engine_selected": "starrocks",
    "engine_actual": null,
    "row_count": null,
    "columns": null,
    "preview": null,
    "fallback_from": null,
    "retry_count": 0,
    "error": null,
    "duration_ms": null
  },
  "reasoning": "...",
  "feedback": {
    "requested": true,
    "session_id": "uuid",
    "prompt": "这个 SQL + 跑出来的数正确吗？如果不正确，请告诉我哪里错了（SQL 问题 / 跑数结果问题）。"
  },
  "diagnostics": null
}
```

**execution.status 取值**：`pending` / `succeeded` / `failed` / `skipped`。（`running` 仅预留异步 pull_data 场景，A 阶段同步执行不产生此态，列于枚举但不注入。）

**execution 字段说明**：

| 字段 | 说明 | 取值示例 |
|------|------|----------|
| status | 执行状态 | `succeeded` / `failed` / `skipped` / `pending` |
| trigger | 触发方式（前期固定 manual） | `manual` |
| engine_selected | 配置层选定引擎 | `starrocks` / `hive` |
| engine_actual | 实际跑通引擎（含回退）；`fallback_from` 非 null 时必须等于回退链路末端引擎 | `starrocks` / `presto` / `hive` / `null` |
| row_count | **结果集总行数**（引擎真实返回，非预览行数；`>30 行` 时仍为总行数，与预览长度解耦）；`succeeded` 时不得为 null | `120` / `0` |
| columns | 列名数组 | `["dt", "gmv"]` |
| preview | **预览行数组**（`<=30 行` 全量；`>30 行` 前 20 行；`row_count=0` 时为 `[]`；未执行为 `null`） | `[[..],[..]]` / `[]` / `null` |
| fallback_from | 降级**全路径**（含起点，如 `starrocks->presto->hive`）；无回退为 `null` | `"starrocks->presto->hive"` / `null` |
| retry_count | 降级重试次数 | `0` |
| error | 失败原因 | `"OOM"` / `null` |
| duration_ms | 执行耗时 | `5230` |

> **铁律复述**：`execution.status` 为 `failed`/`skipped` 时，`reasoning` 及展示文案一律标"未取到数（{reason}）"，数值字段（row_count/preview 等）保持 null，禁止补值；`status=succeeded` 且 `row_count=0` 时改为照实陈述"已执行，结果 0 行（查无数据）"，`preview` 用 `[]`。

## Error Handling

- **API timeout**: Retry once, then fallback to local YAML
- **404 errors**: Report to user, stop execution
- **Other 4xx**: Log warning, fallback to local YAML
- **Fallback priority**:
  1. Retry API (max 1 time)
  2. Use local YAML cache
  3. If YAML also missing → STOP and report error

## Physical Instance Transparency

After selecting physical instance, MUST record in `hit_process`:

```json
{
  "physical_instance": {
    "engine": "hive",
    "database": "lx_dwd",
    "table": "dwd_ord_eco_order_detail_df",
    "role": "primary"
  }
}
```

This ensures users know which engine was used for the query.

## 已知限制 / 后续待办

- **跨表 JOIN**：已支持。系统自动推导 JOIN 路径，支持多表 JOIN。Python 层提供 JOIN 路径（BFS 发现），Claude Skill 层负责 SQL 生成。
- **触发方式**：前期手动触发（用户回「跑」才执行）；积累后切换"按规模自动判断"（阈值预定 `>1 万行` 走 `pull_data` 异步）。
- **B 阶段（后续）**：将 MCP 执行能力下沉到后端，新增 `src/services/query_executor.py` + `src/routers/execute.py`，复用 `config_service.get_table_by_physical_name` 解析 engine。届时 Skill 改为调后端执行接口，MCP 会话侧执行退化为兜底。
- **UNION 策略**：当 `/relationships/join-path` 返回 `UnsafeJoinPathError`（所有路径均含 1:N 关联）时，先向用户说明原因并确认是否使用 UNION 策略替代 JOIN，确认后按 UNION 规则生成 SQL（NULL 填充不存在的字段 + source 鉴别列 + UNION ALL + 外层聚合）。
