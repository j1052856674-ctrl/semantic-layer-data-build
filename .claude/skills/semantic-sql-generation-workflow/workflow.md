# Semantic SQL Generation Workflow

## Step 0: Context Builder

### Input
- `prompt.md`: User's natural language query
- `conversation_history.json`: Previous conversation rounds (if any)

### Process
1. Read user query from `prompt.md`
2. If conversation history exists:
   - Extract antecedents (e.g., "this metric" → previous metric)
   - Resolve time references ("yesterday" → calculate actual date)
3. If context is insufficient:
   - **STOP and ask user for clarification**
   - Wait for user response before proceeding

### Output
`logs/workflow_output/contextualized_query.json`:
```json
{
  "original_query": "昨天订单成交金额",
  "contextualized_query": "2026-07-02订单成交金额",
  "resolved_time": "2026-07-02",
  "antecedents": {
    "metric": "订单成交金额",
    "source_conversation_round": -1
  }
}
```

### Clarification Gate
- **Trigger**: Unresolved pronouns, missing time references, ambiguous references
- **Action**: Ask user, do not proceed until clarified

---

## Step 1: Planner

### Input
- `logs/workflow_output/contextualized_query.json`

### Process (并行)
1. **并行发起三个请求**：
   - `GET /api/v1/query/search?q={keywords}&entity_type=metric`
   - `GET /api/v1/query/search?q={keywords}&entity_type=table`
   - `GET /api/v1/config/rules/{rule_id}`
2. 等待所有请求返回后，合并结果
3. Evaluate results:
   - **If multiple entities match** → STOP and ask user to specify
   - **If no entities match** → STOP and ask user to rephrase
   - **If single entity matches** → proceed
4. Set intent_type: `simple_query` or `attribution_query`

### Output
`logs/workflow_output/spec.json`:
```json
{
  "intent_type": "simple_query",
  "ontology": "ont.entity.order",
  "metrics": ["metric.order_gmv"],
  "time_range": "2026-07-02",
  "filters": []
}
```

### API Fallback
- **Timeout**: Retry once, then use local YAML cache
- **404**: Report error to user, stop execution
- **Other errors**: Log and proceed with local cache

---

## Step 2: SQL Builder + Hit Process Formatter（对应 SKILL.md 的 Step 2 + Step 3，本文档合并描述；产出 `final_output.json`）

### Input
- `logs/workflow_output/spec.json`

### Process (并行)
1. **并行发起请求**：
   - `GET /api/v1/config/tables/{name}`
   - `GET /api/v1/config/rules/{id}`
2. **调用 `/api/v1/relationships/join-path` 获取 JOIN 路径**（当 spec.json 中识别到多实体时）：
   - 默认 `allow_grain_expansion=false`
   - **处理响应**：
     - 安全路径 → 继续 JOIN 流程（edges 写入 hit_process.join_paths）
     - `UnsafeJoinPathError` → **向用户确认是否使用 UNION 策略**：说明"检测到 1:N 关联，JOIN 会导致聚合结果翻倍。建议使用 UNION 策略替代，是否继续？"，用户确认后进入 UNION 分支
     - `NoJoinPathFound` → 返回错误给用户："实体间不存在可用的 JOIN 路径"
3. 等待所有请求返回后，合并结果生成 SQL
4. Strip `table.` prefix from API-returned IDs
5. Select physical instance:
   - Default: `role: "primary"`
   - If multiple engines and user specified: use specified engine
   - If multiple engines and user not specified: STOP and ask
6. **生成 SQL**：
   - **JOIN 策略**（安全路径时）：按 JOIN 路径的 edges 生成 JOIN 子句，确保 JOIN 条件正确，注意 N:1 聚合方式避免粒度膨胀
   - **UNION 策略**（UnsafeJoinPathError + 用户确认后）：
     1. 为每个实体分别写子查询
     2. 确保所有子查询 SELECT 列的类型和别名一致
     3. 使用 `NULL` 填充不存在的字段
     4. 每个子查询增加 `source` 鉴别列（如 `'order' AS source`）
     5. 使用 `UNION ALL` 合并结果
     6. 在最终外层查询中做聚合
7. **格式化命中过程**：
   - 组装 hit_process 字段（意图、时间、表、指标、规则、JOIN 路径等）
   - 生成 reasoning 字段（自然语言解释）
8. 组装 final_output.json（含 `execution` 初始结构，status=pending；**执行前 reasoning 禁止写具体数值**）

### Output
`logs/workflow_output/final_output.json`:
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
    "rules_applied": ["rule.gmv_calculation"],
    "physical_instance": {
      "engine": "hive",
      "database": "lx_dwd",
      "table": "dwd_ord_eco_order_detail_df",
      "role": "primary"
    }
  },
  "execution": {
    "status": "pending",
    "trigger": "manual",
    "engine_selected": "hive",
    "engine_actual": null,
    "row_count": null,
    "columns": null,
    "preview": null,
    "fallback_from": null,
    "retry_count": 0,
    "error": null,
    "duration_ms": null
  },
  "reasoning": "用户询问'昨天订单成交金额'，识别为聚合查询意图，命中订单实体 Ontology，使用订单明细表，应用 GMV 计算规则，时间解析为昨天（2026-07-02）。具体金额待执行后回填。",
  "feedback": {
    "requested": true,
    "session_id": "uuid",
    "prompt": "这个 SQL + 跑出来的数正确吗？如果不正确，请告诉我哪里错了。"
  },
  "diagnostics": null
}
```

---

## Step 3.5: Execute（跑数）

### Purpose
按用户口令在会话侧通过 MCP 执行 SQL 取数，把真实结果回填到 `final_output.execution`，作为 Step 4 反馈的依据。

### Input
- `logs/workflow_output/final_output.json`（由上方 SQL Builder + Hit Process 产出；含 `sql` + `hit_process.physical_instance`，`execution.status=pending`）

### Process（严格按顺序，不要跳过）
1. **多表 JOIN 安全检测**：SQL 最外层 FROM/JOIN 逻辑基表 >= 2 时，检查 Step 2 中 `/relationships/join-path` 的调用结果：
   - **安全路径已获取** → 正常执行（JOIN 或 UNION SQL 已在 Step 2 生成）
   - **未调用 join-path API** 或 **NoJoinPathFound** → 不执行：`execution.status = "skipped"`，向用户反馈"无法获取跨表关联路径，暂无法执行"，追加执行日志，进入 Step 4
   - 无法判定逻辑基表数时，按【视为跨表、需 join-path 确认】处理
   2. **展示 + 询问**：按 SKILL.md「展示模板 > 执行前块」渲染查询方案（意图+表+SQL+行内注释+口径），询问用户："是否执行此 SQL 取数？回复'跑'执行，'改'回到生成，其他视为不跑。"
3. **处理口令**（以整句意图为准，关键字出现不等于授权）：
   - 表达执行意图且无否定/延迟修饰（「跑」「跑一下」「执行」「跑吧」）→ 按【引擎决策】执行
   - 含「跑/执行」但被否定或延迟词修饰（「先别跑」「别执行」「等下再跑」「跑不了就算了」「不跑」）→ 归为【不跑】
   - 「改」→ 回 Step 2 重新生成
   - 其他 → `execution.status = "skipped"`，追加执行日志，进入 Step 4
4. **执行 + 回填**：调用 MCP 取数，把结果写入 `final_output.execution`，追加执行日志，进入 Step 4。

### 引擎决策（写死，显式传 engine，不依赖自动路由）

| 选定实例 | 执行引擎 | 失败回退顺序 |
|----------|----------|--------------|
| starrocks | `mcp__lexin-data-fetch__run_query(sql, engine="starrocks")` | SR → Presto → Hive |
| hive | `mcp__lexin-data-fetch__run_query(sql, engine="presto")` | Presto → Hive（`engine="hive"`） |

- **语义**：hive 实例="可走 Presto 或 Hive"；starrocks 实例="走 SR"。`engine` 参数【禁止留空】传给 `run_query`/`pull_data`（留空触发自动路由会路由错 9 张同源镜像表）。
- **presto 复用 hive 物理表名**：配置【无单独 presto 实例】（presto 经 HCatalog 读 hive 那份 HDFS）。回退/选定到 `engine=presto` 时，物理表名【等于该表 hive 实例的 physical_name】（`engine=hive` 同样如此，两者共用 hive 实例表名），绝不取 engine=presto 实例。
- **SR 回退到 presto/hive 时，2 张物理名不同的表须重建 SQL**（SR 表名 ≠ hive 表名）：
  - `table.eco.giftcard_order`：SR=`lx_dws.dws_mk_eco_buy_giftcard_detail_df1` / hive & presto=`lx_dws.dws_mk_eco_buy_giftcard_detail_df`
  - `table.usr.user_basic_tags`：SR=`dp_fk_mart.dws_usr_all_flag_df` / hive & presto=`lx_dwd.dwd_usr_all_user_flag_df`
  - 重建：重新调 `GET /api/v1/config/tables/{name}` 取该表**hive 实例**的 `physical_name`（presto/hive 共用），替换 SQL 中的 SR 表名后再执行。
  - 其余 9 张 SR/hive 物理名相同的表回退时表名不变，无需重建。

### 执行工具
- 同步（默认）→ `mcp__lexin-data-fetch__run_query(sql, engine)`，内存返回：`<=30 行`全量、`>30 行`前 20 行 + 总行数。
- 异步（`>1 万行`，前期手动触发）→ `mcp__lexin-data-fetch__pull_data(sql, output_file, engine)` 返回 `job_id`，再用 `mcp__lexin-data-fetch__check_pull_status(job_id)` 轮询。
- 【不得用 curl 调后端执行】，后端无执行能力。

### 重试（写死）
- 语法/权限错误 → **不重试**，`execution.status = "failed"`，`execution.error = 原因`，报错让用户改 SQL。
- 超时/OOM/引擎不可达 → 降级重试，**最多 2 次**，不死循环；降级路径记入 `execution.fallback_from`（如 `"starrocks->presto->hive"`）。

### 禁止捏造（铁律，执行环节生效；详见 SKILL.md）
1. 任何数值或近似量级只能来自 execution 真实返回。
2. `execution.status` 为 `failed`/`skipped` 时，reasoning/结论一律标"未取到数（{reason}）"，数值字段保持 null。
3. `status=succeeded` 且 `row_count=0`（查无数据）属有效结论，照实陈述"已执行，结果 0 行"，`preview` 用 `[]`；不得标"未取到数"也不得补值。
4. 预览截断（`>30 行` 返回前 20 行+总行数）不算部分成功，总 `row_count` 必须如实陈述。
5. 执行前任何字段不得出现具体数值结论或近似量级（自检：扫一遍 reasoning/展示文案，删【数据结论数值或量级】或改"待执行后回填"；SQL 字面量、解析后日期、过滤值不在禁令内）。

### 执行日志
每次执行（含 skipped/failed）追加一行 JSON 到 `logs/query_execution/exec_YYYY-MM-DD.jsonl`（当天日期，append-only）。字段：`ts, session_id, sql, engine_selected, engine_actual, physical_table, status, row_count, duration_ms, retry_count, fallback_from, error, result_digest`。`status` 取值 `succeeded/failed/skipped`。

---

## Step 4: Feedback Collection

### Purpose
在输出最终结果后，收集用户对 **SQL + 跑出来的数** 的反馈，形成闭环。

### Prompt Template
在输出最终结果后，询问用户：

> "这个 SQL + 跑出来的数正确吗？如果不正确，请告诉我哪里错了（SQL 问题 / 跑数结果问题）。"

如果用户反馈不正确，记录以下信息：
- 原始查询（original_query）
- 生成的 SQL（generated_sql）
- 执行结果摘要（execution_summary：含 `status` 与 `row_count`；`succeeded`+`row_count=0` 记"已执行 0 行（查无数据）"；`failed`/`skipped` 记"未取到数（{reason}）"）
- 用户指出的问题类别（table / metric / time / filter / execution / 其他）
- 用户的修正建议（user_correction）

### Process
1. 读取 `logs/workflow_output/final_output.json`，提取 `sql`、`hit_process`、`execution` 和 `feedback.session_id`
2. 按 SKILL.md「展示模板 > 执行后块」渲染结果（按 execution.status 分流：succeeded→数据表+总结性一句话+追问；failed/skipped→图标+文案；日志字段不进对话）。总结性一句话格式：谁+何时+什么指标+多少+口径。追问从维度池选 2–3 个。反馈与追问融合为一句询问。
3. 等待用户反馈：
   - **正确** → 通过 API 创建反馈记录（`POST /api/v1/feedback`，status: `"open"`），`user_feedback` 中 `status: "resolved"`
   - **不正确** → 通过 API 创建反馈记录，记录问题分类和修正建议，`user_feedback` 中 `status: "rejected"`
   - **无响应** → **不记录任何反馈**，直接结束

### Output
仅在用户回复后通过 API 创建 → 文件存到 `runtime/feedback/active/{session_id}.json`（由 FeedbackCollector 自动处理）

### Feedback Categories
| Category | Description | Example |
|----------|-------------|---------|
| table | 命中了错误的表 | 应查询 order_detail 而非 order_wide |
| metric | 命中了错误的指标/字段 | 应使用 order_amount 而非 gmv |
| time | 时间解析错误 | 应为最近7天而非昨天 |
| filter | 过滤条件缺失或错误 | 需要加上 status='paid' 条件 |
| execution | 跑数结果错误（数值/行数/字段对不上） | SQL 对但跑出的金额与预期不符 |
| other | 其他问题 | SQL 语法错误、结果与预期不符 |

---

## Clarification Gate Rules

### When to STOP and Ask User

| Condition | Question to User |
|-----------|------------------|
| Ambiguous intent | "Do you want to query data or analyze reasons?" |
| Multiple matching metrics | "Which metric do you mean? [List options]" |
| Unresolved pronouns | "Which metric/table do you refer to?" |
| Missing time range | "Please specify the time range" |
| 多实例且其中含 starrocks | 默认选 starrocks（性能优先，不询问）；仅当用户显式要求 hive 时才用 hive |

### When to Proceed

- Single clear intent
- Single matching metric
- Resolved time references
- Specified engine (or single primary instance)

---

## API Contract

### Endpoints Used

| Method | Endpoint | Purpose | 调用方式 | Fallback |
|--------|----------|---------|----------|----------|
| GET | `/api/v1/query/search` | Search entities | curl | Local YAML |
| GET | `/api/v1/config/tables/{name}` | Table structure | curl | Local YAML |
| GET | `/api/v1/config/rules/{id}` | Rule SQL fragments | curl | Local YAML |
| GET | `/api/v1/relationships/join-path` | Get JOIN path between two entities | curl | None (error to user) |
| GET | `/api/v1/ontologies/{id}/relationships` | Get entity relationships | curl | Local YAML |
| POST | `/api/v1/feedback` | Create feedback record | curl | N/A |
| — | MCP `run_query` / `pull_data` | 执行 SQL 取数（A 阶段，会话侧） | MCP 工具 | 降级回退（见 Step 3.5） |

> 取数执行【不是 curl】——后端无数仓客户端依赖，仅能会话侧通过 MCP 工具调用。

### Error Handling

- **Timeout**: Retry once, then fallback
- **404**: Report to user, stop
- **Other 4xx**: Log, fallback to local

---

## Performance Notes

### 非分区表风险提示
- 当命中 `table.eco.order_wide`（物理表 `dp_fk_mart.fkfx_order_detail`）时，必须在 `hit_process` 中标注：
  ```json
  {
    "performance_risk": "非分区表，按日期查询可能触发全表扫描",
    "recommendation": "如数据量大，建议使用预计算日汇总表"
  }
  ```

## 已知限制 / 后续待办

- **跨表 JOIN**：已支持。系统自动推导 JOIN 路径，Python 层提供 JOIN 路径（BFS 发现），Claude Skill 层负责 SQL 生成。当检测到 1:N 粒度膨胀风险时，会向用户确认是否使用 UNION 策略替代。
- **触发方式**：前期手动触发，积累后切换"按规模自动判断"（阈值预定 `>1 万行` 走 `pull_data` 异步）。
- **B 阶段（后续）**：将 MCP 执行能力下沉到后端，新增 `src/services/query_executor.py` + `src/routers/execute.py`，复用 `config_service.get_table_by_physical_name` 解析 engine。
