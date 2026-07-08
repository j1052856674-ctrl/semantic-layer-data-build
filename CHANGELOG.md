# 语义库更新汇总报告

> 生成时间: 2026-07-02
> 版本: v3.2
> 更新范围: Agent-Driven 架构重构、Prompt 驱动、上下文隔离、统一日志采集

---

### 3. 项目文件标准化归纳（2026-07-02）

**背景**：项目文件存在重复内容、不同版本、历史遗留和用途相近的文件，需要进行标准化归纳。

**执行内容**：

| 任务 | 动作 | 状态 |
|---|---|---|
| 归档旧版本文档 | `docs/llm-py-hybrid-architecture-v3.md` → `docs/archive/` | ✅ |
| 归档旧版本文档 | `docs/architecture-v3.1.md` → `docs/archive/` | ✅ |
| 删除旧版测试报告 | `docs/test-report-new-20-detailed.md` | ✅ |
| 合并并删除旧版表文件 | `内诉工单表（内部投诉记录）表.md` → `内部投诉工单表.md` | ✅ |
| 合并并删除旧版表文件 | `外诉工单表（外部投诉记录）表.md` → `外部投诉工单表.md` | ✅ |
| 合并并删除旧版表文件 | `客服催收通话内容识别结果表.md` → `客服和催收通话内容识别表（语音转写文本）表.md` | ✅ |
| 建立 memory-hub 引用 | `ontology-change-gate.md` 增加指向 `data/governance` 的链接 | ✅ |
| 建立 memory-hub 引用 | `runtime-scope-contract.md` 增加指向 `data/governance` 的链接 | ✅ |
| 同步 .agents/skills/ | `.claude/skills/` → `.agents/skills/` | ✅ |
| 建立项目规范 | 新增 `CLAUDE.md`（文件生命周期管理、单一事实源、命名规范） | ✅ |

**风险说明**：
- `dsv_order_daily.md` 在 `data/domains/order/tables/` 和 `data/mappings/table-cards/` 下均有存在，经核实为**互补关系**（Evidence vs table-card），非重复
- `memory-hub/decisions/` 与 `data/governance/` 下的同名文件（`ontology-change-gate.md`、`runtime-scope-contract.md`）为**不同定位**（摘要 vs 完整规范），已建立引用关系

### 4. 根目录文件归属调整（2026-07-02）

**背景**：根目录下积累了报告、方案、模板等文件，需要按归属分类整理。

**调整内容**：

| 文件 | 原位置 | 新位置 | 定位 |
|---|---|---|---|
| `标准化归纳完整方案.md` | 根目录 | `docs/reports/标准化归纳方案.md` | 项目报告 |
| `标准化归纳最终报告.md` | 根目录 | `docs/reports/标准化归纳报告.md` | 项目报告 |
| `文件标准化诊断报告.md` | 根目录 | `docs/reports/文件标准化诊断报告.md` | 项目报告 |
| `Ontology建模标准.md` | 根目录 | `docs/standards/Ontology建模标准.md` | 项目标准 |
| `表到Ontology归属卡模板.md` | 根目录 | `docs/templates/表到Ontology归属卡模板.md` | 项目模板 |

**根目录保留文件**：
- `README.md` - 项目主入口
- `CLAUDE.md` - 项目规范（已更新文件归属说明）
- `AGENTS.md` - 项目级 AGENTS 定义
- `CHANGELOG.md` - 版本更新日志
- `_agent-runtime-flow.md` - 运行时交互规则（v3.2）

**新增目录**：
- `docs/reports/` - 项目报告存放处
- `docs/standards/` - 项目标准存放处
- `docs/templates/` - 项目模板存放处

---

## v3.2 主要变更（2026-07-02）

### 1. Agent-Driven 架构重构

**架构升级**：从单 Agent 串行执行升级为多 Agent 协作架构

| 变更项 | 变更前 | 变更后 |
|---|---|---|
| 架构模式 | 单 Agent 串行执行 | 多 Agent 协作（Prompt 驱动） |
| Agent 定义 | 无（所有逻辑集中在 engine.py） | 每个 Agent 是一个 Prompt |
| 状态传递 | 内存对象 | 文件传递（step-N/output.json） |
| 上下文隔离 | 无（LLM 上下文污染） | 每个 Agent 只持有自己需要的上下文 |
| 日志采集 | 分散在各模块 | 统一采集到 run-log.md |

**新增 Agent**：

| Agent | 文件 | 职责 |
|-------|------|------|
| Orchestrator | `skills/semantic-sql-generation/agents/orchestrator.md` | 任务分发、状态管理 |
| ContextBuilder | `skills/semantic-sql-generation/agents/context-builder.md` | 上下文补全、时间补全、指代消解 |
| Gateway | `skills/semantic-sql-generation/agents/gateway.md` | 意图识别、Ontology 路由 |
| SQL Generator | `skills/semantic-sql-generation/agents/sql-generator.md` | SQL 查询计划生成 |
| Execution Sandbox | `skills/semantic-sql-generation/agents/execution-sandbox.md` | SQL 执行与自愈 |
| Report | `skills/semantic-sql-generation/agents/report.md` | 安全输出、自然语言摘要 |

### 2. 目录结构调整

```
skills/semantic-sql-generation/
  ├── README.md                         # 快速入门
  ├── SKILL.md                          # 主入口
  ├── orchestrator.md                   # Orchestrator 主控 Prompt
  ├── agents/                           # Agent Prompt 模板
  │   ├── _template.md                  # 通用 Agent 模板
  │   ├── orchestrator.md               # 主控 Agent
  │   ├── context-builder.md            # Step 0
  │   ├── gateway.md                    # Step 1
  │   ├── sql-generator.md              # Step 2
  │   ├── execution-sandbox.md          # Step 3
  │   └── report.md                     # Step 5
  ├── phases/                           # 子 Skill（被 Agent 引用）
  │   ├── semantic-parse.md
  │   ├── synonym-normalization.md
  │   ├── routing-resolve.md
  │   ├── clarification-gate.md
  │   ├── field-scoping.md
  │   ├── retry-context.md
  │   ├── validate.md
  │   └── safe-output.md
  └── scripts/                          # Python 脚本（项目自己实现）
      ├── registry.py                   # Registry 查询（必须）
      ├── engine.py                     # 路由解析（必须）
      ├── sql_generator.py              # SQL 生成（必须）
      ├── execution_sandbox.py          # SQL 执行（必须）
      ├── synonym_normalizer.py         # 同义词归一化（可选）
      ├── clarification_gate.py         # 澄清门（可选）
      ├── retry_context.py              # 重试逻辑（可选）
      ├── safety_check.py               # SafetyCheck（可选）
      └── logger.py                     # 日志（可选）
```

### 3. 核心目标

1. **上下文隔离**：每个 Agent 只持有自己需要的上下文，避免 LLM 上下文污染
2. **统一日志采集**：所有 Agent 通过标准化日志接口记录，统一采集到 `run-log.md`
3. **模块化**：新增 Agent 只需新增文件，不改主流程
4. **可中断**：Clarification 时可以暂停，用户回复后从断点恢复

### 4. 文件传递契约

```
runs/{run-id}/
  state.yaml                          # 全局状态（带文件锁）
  prompt.md                           # 用户原始问题
  run-log.md                          # 统一执行日志
  registry-snapshot.json              # Registry 快照（只读）

  step-0/
    contextualized_query.json         # ContextBuilder 输出

  step-1/
    spec.json                         # Gateway 输出（SemanticTaskSpec）

  step-2a/
    sql_plan.json                     # SQL Generator 输出

  step-3/
    result.json                       # Execution Sandbox 输出

  step-5/
    answer.md                         # Report Agent 输出

  blocked/                            # Clarification 中断保存
    state.json
    questions.json
    round_count.json                  # 澄清轮次计数
```

---

## 历史变更

### 1. `data/governance/runtime-scope-contract.md` (v2.5 → v2.6)

**新增"分区字段"列**（第一节"Order 多实现表运行时 Profile"）

| 物理表 | 场景 Profile | 分区字段 | 备注 |
|---|---|---|---|
| `dp_fk_mart.fkfx_order_detail` | `general_order` | **无（非分区表）** | 全量更新，按 `faccount_date` 过滤 |
| `lx_dwd.dwd_ord_eco_order_detail_df` | `ecommerce_order_compat` | **无（非分区表）** | |
| `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | `giftcard_order` | **无（非分区表）** | |
| `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `membership_order` | **无（非分区表）** | |
| `dp_jckx_mart.jsjq_wide_order_id` | `jsjq_order` | **`f_p_date`** | 日分区 |
| `dp_fk_cm_mart.jy_order_scenes_new_driver_2` | `order_scene_flow` | **`f_p_date`** | 日分区 |

**新增"分区字段"列**（第二节"指标运行时范围"）

| 指标 | 首选表 | 分区字段 |
|---|---|---|
| 订单数、成功订单数、成交总金额等 | `dp_fk_mart.fkfx_order_detail` | **无（非分区表）** |
| 当前剩余本金、当前费用、当前逾期本金等 | `dp_fk_mart.fkfx_order_backtrack_day` | **`f_p_date`** |
| 超市卡购买次数、退款金额 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | **无（非分区表）** |
| 会员费 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | **无（非分区表）** |

**运行时使用纪律新增第 5 条**：

> **分区字段使用纪律**：
> - 生成 SQL 前必须读取本契约的"分区字段"列，确认表是否为分区表。
> - **非分区表禁止在 SQL 中使用 `WHERE f_p_date = xxx`**，应按实际业务日期字段过滤。
> - 默认 **T+1 更新**（当天更新落库到昨天分区）。

---

### 2. `data/mappings/table-cards/fkfx_order_detail.md`

| 修改项 | 修改前 | 修改后 |
|---|---|---|
| 分区字段 | 待确认 | **非分区表（全量更新，无 `f_p_date` 字段）** |
| 快照日期字段 | 不适用/待确认 | **不适用（非分区表）** |

---

### 3. `data/domains/order/tables/订单宽表.md`

| 修改项 | 修改前 | 修改后 |
|---|---|---|
| 分区字段 | 无分区/待确认 | **非分区表（全量更新，无 `f_p_date` 字段）** |

---

### 4. `.claude/skills/semantic-layer-governance/references/table-evidence-template.md`

**新增"分区策略"章节**（第 2 节）：

```markdown
## 2. 分区策略

> 重要：Agent 生成 SQL 前必须读取本章节，禁止假设所有表都有 f_p_date。

| 项 | 内容 | 备注 |
|---|---|---|
| 是否分区表 | 是 / 否 | 必填 |
| 分区字段 | 如 f_p_date、dt 等 | 非分区表填"不适用" |
| 分区类型 | 日分区 / 月分区 / 其他 | 非分区表填"不适用" |
| 时间过滤建议 | 如 WHERE f_p_date = '...' | 按实际字段填写 |

非分区表注意事项：
- 禁止在 SQL 中使用 WHERE f_p_date = xxx
- 按实际业务日期字段过滤（如 faccount_date、fcreate_time 等）

> 分区日期默认含义：如无特殊说明，默认理解为 T+1 更新。
```

**同步到**：`.agents/skills/semantic-layer-governance/references/table-evidence-template.md`

---

### 5. `.claude/skills/semantic-layer-governance/SKILL.md`

| 修改位置 | 修改内容 |
|---|---|
| Step 6 建 Decision ID 台账 | 新增 **usage-driven 原则**：禁止预占位 |
| Step 8 校验 | 新增 **Registry 质量门禁**：`validate_registry_quality.py` |
| Step 8 校验 | 新增 **已知债务豁免**：`registry-quality-baseline.json` |
| Step 8 校验 | 新增 **StarRocks 引擎优先级**规则 |

**同步到**：`.agents/skills/semantic-layer-governance/SKILL.md`

---

### 6. `test-report.md`（SQL 生成测试报告）

**修正内容**：

| # | 测试用例 | 修正项 |
|---|---|---|
| 7 | 按用户风险分层统计订单数 | 修正 `fkfx_order_detail` 分区字段：`f_p_date` → `faccount_date` |
| 9 | 剔除测试单后的昨日成交总金额 | 修正 `fkfx_order_detail` 分区字段：`f_p_date` → `faccount_date` |

**新增待改进项**：

| # | 问题 | 优先级 |
|---|------|--------|
| 5 | `fkfx_order_detail` 不是分区表，Agent 错误假设 `f_p_date` | P0 |

---

## 二、Registry 构建结果

```
✅ Semantic registry generated: data/semantic-registry/
   ontology_nodes.jsonl: 21
   ontology_edges.jsonl: 16
   table_index.jsonl: 25
   field_index.jsonl: 1642
   metric_index.jsonl: 13
   rule_index.jsonl: 12
   routing_index.jsonl: 32
   join_graph.jsonl: 9
   validation_rules.jsonl: 12

✅ Decision validation passed: 6 decisions, 163 references
✅ Registry quality validation passed: 14 checked findings, 14 baselined
```

---

## 三、所有表的分区字段清单

| # | 物理表 | 分区字段 | 来源 |
|---|--------|---------|------|
| 1 | `dp_fk_mart.fkfx_order_detail` | **无（非分区表）** | schema_json |
| 2 | `dp_fk_mart.fkfx_order_backtrack_day` | `f_p_date` | schema_json |
| 3 | `dp_fk_mart.fkfx_repay_detail` | `fpartition_account_date` | schema_json |
| 4 | `dp_fk_mart.all_user_risk_level_df` | `f_p_date` | schema_json |
| 5 | `dp_fk_mart.fkfx_user_detail` | **无（非分区表）** | schema_json |
| 6 | `dp_fk_mart.t_newticket_external_all` | **无（非分区表）** | schema_json |
| 7 | `dp_fk_mart.t_newticket_isr_all` | **无（非分区表）** | schema_json |
| 8 | `dp_fk_mart.dws_usr_all_flag_df` | `f_p_date` | schema_json |
| 9 | `lx_dwd.dwd_ord_eco_order_detail_df` | **无（非分区表）** | schema_json |
| 10 | `lx_dws.dws_mk_eco_buy_giftcard_detail_df1` | **无（非分区表）** | schema_json |
| 11 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | **无（非分区表）** | schema_json |
| 12 | `lx_dws.dws_usr_eco_user_label_df` | **无（非分区表）** | schema_json |
| 13 | `dp_jckx_mart.jsjq_wide_order_id` | `f_p_date` | schema_json |
| 14 | `dp_jckx_mart.mis_union` | `f_p_mon` | schema_json |
| 15 | `dp_jckx_mart.rmodel3_daily_order_dz_score` | `f_p_date` | schema_json |
| 16 | `dp_jckx_mart.rmodel3_daily_user_dz_score` | `f_p_date` | schema_json |
| 17 | `dp_jckx_mart.rmodel3_loanin_order_risk_label` | `f_p_date` | schema_json |
| 18 | `dp_fk_cm_mart.jy_order_scenes_new_driver_2` | `f_p_date` | schema_json |
| 19 | `lx_dwd.dwd_col_all_collector_trans_result_df` | `f_p_date` | schema_json |
| 20 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` | `f_p_date` | schema_json |
| 21 | `lx_dwd.dwd_rsk_all_credit_detail_df` | `f_p_date` | schema_json |

---

## 四、文件变更清单

| # | 文件 | 变更类型 | 说明 |
|---|------|---------|------|
| 1 | `data/governance/runtime-scope-contract.md` | 修改 | 新增"分区字段"列、新增使用纪律第5条、版本号 v2.5→v2.6 |
| 2 | `data/mappings/table-cards/fkfx_order_detail.md` | 修改 | 修正分区字段为"非分区表" |
| 3 | `data/domains/order/tables/订单宽表.md` | 修改 | 修正分区字段为"非分区表" |
| 4 | `.claude/skills/semantic-layer-governance/references/table-evidence-template.md` | 修改 | 新增"分区策略"章节 |
| 5 | `.agents/skills/semantic-layer-governance/references/table-evidence-template.md` | 同步 | 同步修改 |
| 6 | `.claude/skills/semantic-layer-governance/SKILL.md` | 修改 | 新增 usage-driven 原则、Registry 质量门禁 |
| 7 | `.agents/skills/semantic-layer-governance/SKILL.md` | 同步 | 同步修改 |
| 8 | `test-report.md` | 修改 | 修正测试7、9的SQL，新增待改进项 |
| 9 | `data/semantic-registry/*.jsonl` | 重建 | Registry 重建成功 |

---

## 五、待确认项（下次更新时处理）

| # | 待确认项 | 影响 | 优先级 |
|---|---------|------|--------|
| 1 | `dp_fk_mart.fkfx_repay_detail` 分区字段 `fpartition_account_date` 具体含义 | 还款账单查询 | P2 |
| 2 | `dp_jckx_mart.mis_union` 分区字段 `f_p_mon` 是否为月快照 | 月快照查询 | P2 |
| 3 | 其他表的"当天更新落库到当天分区 vs 昨天分区"细节 | 实时性要求 | P2 |
| 4 | `ftotal_amount` 单位确认（分 vs 元） | 金额指标口径 | P0 |
| 5 | "审批通过"语义是否需新增独立规则 | 场景流水表查询 | P1 |

---

## 六、结论

**本次更新核心成果**：
1. ✅ 分区字段在 `runtime-scope-contract.md` 中统一管理，Agent 不再默认假设所有表都有 `f_p_date`
2. ✅ `fkfx_order_detail` 等非分区表已明确标注，防止 SQL 生成错误
3. ✅ Skill 文档（`semantic-layer-governance`）已同步更新分区策略章节
4. ✅ Registry 构建和验证全部通过
5. ✅ 测试报告已修正相关 SQL

**下次更新触发条件**：
- 新增物理表时，同步在 `runtime-scope-contract.md` 中登记分区字段
- 实时表接入时，更新"分区日期默认含义"说明
- `ftotal_amount` 等单位确认后，更新指标运行时范围表


---

# 语义库更新汇总报告（v2.7）

> 生成时间: 2026-06-26
> 版本: v2.7
> 更新范围: 分区字段移除、预计算指标索引、字段单位管理、反馈日志

---

## 一、你的决策及执行结果

| # | 问题 | 你的决策 | 执行结果 | 状态 |
|---|------|---------|---------|------|
| 1 | `runtime-scope-contract.md` 是否保留"分区字段"列？ | **B. 移除**（物理信息归物理层） | ✅ 已从第一节、第二节移除"分区字段"列；第四节第5条更新为"从 Evidence 文件读取分区信息" | 已完成 |
| 2 | 是否需要 `precomputed-metrics.md`？ | **A. 需要**，但定位为映射配置 | ✅ 已创建 `data/mappings/precomputed-metrics.md`，与 runtime-scope-contract 打通 | 已完成 |
| 3 | `ftotal_amount` 单位是否现在补充 Decision ID？ | **B. 以后再说**，但在 Evidence 中标注 | ✅ 已在 `订单宽表.md` 中新增"字段单位管理"章节 | 已完成 |
| 4 | 反馈闭环机制是否现在实现？ | **A. 现在实现**，但最小化版本 | ✅ 已创建 `data/governance/feedback-log.jsonl` | 已完成 |

---

## 二、文件变更清单

### 修改的文件

| # | 文件 | 变更内容 | 版本 |
|---|------|---------|------|
| 1 | `data/governance/runtime-scope-contract.md` | 移除第一节、第二节"分区字段"列；第四节第5条更新为从 Evidence 文件读取；新增第五节"预计算指标使用"；版本 v2.6→v2.7 | v2.7 |
| 2 | `data/domains/order/tables/订单宽表.md` | 新增第13节"字段单位管理"，标注各金额字段单位及待确认项 | 已更新 |

### 新增的文件

| # | 文件 | 内容 |
|---|------|------|
| 1 | `data/mappings/precomputed-metrics.md` | 预计算指标索引，包含 `dsv_order_daily`、`dsv_repayment_daily` 等日汇总表 |
| 2 | `data/governance/feedback-log.jsonl` | 最小化版本反馈日志，字段：`ts`、`query_hash`、`sql_hash`、`feedback`、`issue`、`phase_suspect` |

---

## 三、核心设计原则（已落地）

### 职责分离

| 信息类型 | 权威来源 | 说明 |
|---------|---------|------|
| 业务规则 | `runtime-scope-contract.md` | 场景、指标、规则、纪律 |
| 物理元数据 | `data/domains/*/tables/*.md`（Evidence） | 分区字段、字段单位、表结构 |
| 预计算指标 | `data/mappings/precomputed-metrics.md` | 物化视图、汇总表、降级规则 |
| 用户反馈 | `data/governance/feedback-log.jsonl` | 问题定位、元数据完善驱动 |

### Agent 读取顺序

```
Phase 1（语义解析）
  → runtime-scope-contract.md（业务规则）
  
Phase 2（SQL 构建）
  → Evidence 文件（物理元数据：分区字段、字段单位）
  → precomputed-metrics.md（预计算指标）
  → rule-to-sql.md（规则 SQL 表达式）
  
Phase 3（结果封装）
  → feedback-log.jsonl（记录反馈）
```

---

## 四、Registry 构建结果

```
✅ Semantic registry: 重建成功
   ontology_nodes.jsonl: 21
   table_index.jsonl: 25
   field_index.jsonl: 1642
   rule_index.jsonl: 12

✅ Decision validation: 6 decisions, 163 references — 全部通过
```

---

## 五、下一步（按需执行）

| # | 待办 | 触发条件 | 优先级 |
|---|------|---------|--------|
| 1 | 预计算表 `dsv_order_daily`、`dsv_repayment_daily` 实际创建 | 数仓团队确认 | P1 |
| 2 | `ftotal_firstpay` 单位确认 | 业务反馈"首付金额不对" | P2 |
| 3 | 反馈日志分析面板 | 积累 50+ 条记录后 | P3 |
| 4 | 其他 Evidence 文件补充"字段单位管理"章节 | 新增表时 | P2 |

---

## 六、总结

**四个问题全部按你的决策执行完毕**：
1. ✅ 分区字段从 runtime-scope-contract 移除，物理信息归 Evidence 文件
2. ✅ 预计算指标索引已创建，与 runtime-scope-contract 打通
3. ✅ 字段单位在 Evidence 文件中管理，不创建 Decision ID
4. ✅ 反馈日志最小化版本已创建，先积累数据

**核心原则已落地**：每类信息只有一个权威来源，Agent 按职责读取对应源，不在多个文件中重复维护同一件事。


---

# 语义库更新汇总报告（v2.8）

> 生成时间: 2026-06-26
> 版本: v2.8
> 更新范围: Agent SQL 生成流程修正（6 个问题）

---

## 一、问题清单与修正

### 问题 1：Phase 2 读取顺序错误

**问题**：precomputed-metrics 应该在 Evidence 之前读取。如果查询匹配预计算表，Agent 不需要读明细表的 Evidence。

**修正**：
```
Phase 2（SQL 构建）
  → precomputed-metrics.md（先判断走预计算还是明细）
  → Evidence 文件（读取对应表的物理元数据）
  → rule-to-sql.md（仅在走明细表时需要）
```

**影响文件**：
- `data/governance/runtime-scope-contract.md` §四（Agent 读取顺序与运行纪律）

---

### 问题 2：precomputed-metrics.md 缺少 Evidence 路径

**问题**：Agent 决定用预计算表后，不知道去哪里读这张表的字段单位、分区信息。

**修正**：在预计算指标索引中增加两列：
- **预计算表 Evidence 路径**：如 `data/domains/order/tables/dsv_order_daily.md`
- **明细表 Evidence 路径**：如 `data/domains/order/tables/订单宽表.md`

**影响文件**：
- `data/mappings/precomputed-metrics.md` §一

---

### 问题 3：Phase 1 输出结构模糊

**问题**："命中相关表"是一个表还是多个表？优先级排序在哪个环节做？

**修正**：Phase 1 输出明确为结构化对象：
```
Phase 1 输出：
  - 场景标识：ont.entity.order
  - 候选表清单（按优先级排序）：
    1. dsv_order_daily（预计算，优先匹配）
    2. fkfx_order_detail（通用明细）
    3. jsjq_wide_order_id（场景明细，仅当命中关键词时）
  - 命中指标：[成功订单数(count), 成交金额(sum)]
  - 命中规则：[rule.order_trade_success, rule.exclude_test_order]
  - 绑定 Decision ID：[decision.order.xxx]（如有）
```

**影响文件**：
- `data/governance/runtime-scope-contract.md` §四

---

### 问题 4：Phase 3 feedback 写入时机错误

**问题**：feedback-log 的写入是在用户给出反馈之后才发生，不是 Agent 生成 SQL 的同时写入。

**修正**：
- Phase 3 只负责格式化输出 + 生成 hash
- 反馈写入是外围独立机制

```
Phase 3 输出：
  1. 格式化输出（最终 SQL + 检索过程 + 风险提示）
  2. 生成 query_hash 和 sql_hash（为后续反馈做准备）
  3. 告知用户："如有问题请反馈，反馈码：[query_hash]"

反馈写入（独立于 3 阶段之外）：
  用户反馈 → 匹配 query_hash → 写入 feedback-log.jsonl
```

**影响文件**：
- `data/governance/runtime-scope-contract.md` §四

---

### 问题 5：缺少"检索过程"输出格式定义

**问题**：流程没有明确 Agent 输出给用户时，"检索过程"应该包含什么。

**修正**：在 `runtime-scope-contract.md` 中新增 §六，定义 Agent 输出格式：

```
📋 检索过程
  - Phase 1 命中场景: ont.entity.order
  - 候选表: dsv_order_daily (预计算, 优先级:高) > fkfx_order_detail (通用, 优先级:100)
  - 最终选表: dsv_order_daily ✓（覆盖昨日，粒度匹配）
  - 读取文件: 
    · runtime-scope-contract.md §1, §2, §3
    · precomputed-metrics.md → 命中预计算表
    · data/domains/order/tables/dsv_order_daily.md → 确认分区字段 fdate, 金额单位元
  - 应用规则: rule.order_trade_success, rule.exclude_test_order

📊 最终 SQL
  SELECT ...

⚠️ 风险提示
  - 无（本次查询所有元数据已确认）
```

**影响文件**：
- `data/governance/runtime-scope-contract.md` §六

---

### 问题 6：预计算表 Evidence 文件不存在的处理

**问题**：如果 `dsv_order_daily.md` 这个 Evidence 文件还没创建怎么办？

**修正**：新增 §七 纪律，明确降级规则：

| 场景 | 处理 | 说明 |
|------|------|------|
| 预计算表命中但无对应 Evidence 文件 | 降级到来源明细表 | 标记 `⚠ 预计算表元数据缺失`，并记录到 feedback-log |
| 预计算表覆盖范围不匹配 | 降级到明细表 | 按正常降级路径处理 |
| 明细表 Evidence 缺失 | 终止生成，返回错误 | 标记 `⚠ 明细表元数据缺失，无法生成 SQL` |

**原因**：预计算表的字段、单位、分区方式与明细表完全不同，不能混用。如果预计算表没有独立的 Evidence 文件，Agent 不应猜测其结构。

**影响文件**：
- `data/governance/runtime-scope-contract.md` §七

---

## 二、文件变更清单

| # | 文件 | 变更内容 | 版本 |
|---|------|---------|------|
| 1 | `data/governance/runtime-scope-contract.md` | §四重构为"Agent 读取顺序与运行纪律"，明确 Phase 1/2/3 输入输出；新增 §六"Agent 输出格式定义"；新增 §七"预计算表 Evidence 缺失降级" | v2.7→v2.8 |
| 2 | `data/mappings/precomputed-metrics.md` | §一增加"预计算表 Evidence 路径"和"明细表 Evidence 路径"两列 | v1.0→v1.1 |

---

## 三、修正后的 Agent SQL 生成流程

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              用户问题输入                                      │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  PHASE 1: 语义解析                                                            │
│  ─────────────────────────────────────────────────────────────────────────   │
│  📄 runtime-scope-contract.md                                                  │
│  输出：候选表清单（按优先级排序）+ 命中指标 + 命中规则 + Decision ID         │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  PHASE 2: SQL 构建                                                            │
│  ─────────────────────────────────────────────────────────────────────────   │
│  1. 📄 precomputed-metrics.md → 判断是否命中预计算表                         │
│     ├─ 命中 → 读预计算表 Evidence → 生成 SQL                                 │
│     └─ 未命中 → 读明细表 Evidence → 读 rule-to-sql.md → 生成 SQL            │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  PHASE 3: 结果封装                                                            │
│  ─────────────────────────────────────────────────────────────────────────   │
│  输出：检索过程 + 最终 SQL + 风险提示 + query_hash（供后续反馈）             │
│  反馈写入：用户反馈 → 匹配 query_hash → 写入 feedback-log.jsonl（外围机制） │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 四、下一步（按需执行）

| # | 待办 | 触发条件 | 优先级 |
|---|------|---------|--------|
| 1 | 预计算表 `dsv_order_daily`、`dsv_repayment_daily` 实际创建 | 数仓团队确认 | P1 |
| 2 | 预计算表 Evidence 文件创建（`dsv_order_daily.md`、`dsv_repayment_daily.md`） | 预计算表创建后 | P1 |
| 3 | `ftotal_firstpay` 单位确认 | 业务反馈"首付金额不对" | P2 |
| 4 | 反馈日志分析面板 | 积累 50+ 条记录后 | P3 |
| 5 | 其他 Evidence 文件补充"字段单位管理"章节 | 新增表时 | P2 |

---

## 五、总结

**6 个问题全部修正完毕**：
1. ✅ Phase 2 读取顺序修正：precomputed-metrics → Evidence → rule-to-sql
2. ✅ precomputed-metrics.md 增加 Evidence 路径列
3. ✅ Phase 1 输出明确为排序后的候选表清单
4. ✅ Phase 3 改为生成 hash + 提示反馈码，实际写入在外围
5. ✅ 新增 Agent 输出格式定义（检索过程 + SQL + 风险提示）
6. ✅ 新增预计算表 Evidence 缺失降级纪律

**版本变更**：
- `runtime-scope-contract.md`: v2.7 → **v2.8**
- `precomputed-metrics.md`: v1.0 → **v1.1**
