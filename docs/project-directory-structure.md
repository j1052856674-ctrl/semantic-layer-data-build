# 语义层数据搭建 — 项目目录结构总览

> 版本: v1.0  
> 日期: 2026-07-08  
> 用途: 完整记录项目所有目录、文件及其作用，供重构治理参考  

---

## 一、根目录入口（Root）

| 文件 | 类型 | 作用说明 |
|------|------|----------|
| `main.py` | 入口 | FastAPI 应用启动入口，挂载路由、中间件 |
| `requirements.txt` | 依赖 | Python 依赖清单 |
| `pytest.ini` | 配置 | pytest 运行配置（测试发现、标记等） |
| `.env.example` | 模板 | 环境变量模板，供开发者参考 |
| `README.md` | 文档 | 项目主入口，项目背景、快速开始 |
| `CLAUDE.md` | 规范 | 项目级规范：目录边界、命名约定、生命周期管理 |
| `AGENTS.md` | 文档 | 项目级 Agent/Skill 定义说明 |
| `CHANGELOG.md` | 日志 | 版本更新日志（v1.0 → v4.0 演进记录） |
| `MIGRATION-PACKAGE.md` | 文档 | 迁移包说明（v3→v4 迁移指引） |
| `API.md` | 文档 | API 接口完整文档 |
| `API测试报告.md` | 报告 | API 自动化测试结果汇总 |
| `_agent_runtime_flow.md` | 规范 | Agent 运行时交互规则（v3.2） |
| `.gitignore` | Git | Git 忽略规则 |
| `.gitattributes` | Git | Git 属性配置 |

### 根目录待治理文件

| 文件 | 问题 | 建议 |
|------|------|------|
| `output.md` | 临时产物，无版本价值 | 删除 |
| `result-summary.md` | 临时产物，无版本价值 | 删除 |
| `check_api.py` | 调试脚本，非生产代码 | 移入 `scripts/` 或 `tmp/` |

---

## 二、源码层（`src/`）

### 2.1 应用层

| 文件 | 作用 |
|------|------|
| `src/app.py` | FastAPI 应用实例，注册所有路由、中间件、全局异常处理 |
| `src/config.py` | 全局配置：路径常量、环境变量读取、目录校验 |

### 2.2 中间件（`src/middleware/`）

| 文件 | 作用 |
|------|------|
| `__init__.py` | 包声明 |
| `audit_middleware.py` | 审计中间件：记录请求/响应内容、耗时、状态码，写入 `runtime/logs/audit.log` |

### 2.3 数据模型（`src/models/`）

| 文件 | 作用 |
|------|------|
| `__init__.py` | 包声明，导出所有模型 |
| `common.py` | 通用基类：`Field`、`Column`、`BaseSemanticModel` 等，被 table/metric 继承 |
| `table.py` | 表模型：Table 的 Pydantic 定义，字段校验、序列化/反序列化 |
| `metric.py` | 指标模型：Metric 的 Pydantic 定义，含指标表达式、依赖表 |
| `ontology.py` | Ontology 模型：实体、状态、事件、关系的结构化定义 |
| `rule.py` | 规则模型：业务规则 YAML 的数据结构 |
| `feedback.py` | 反馈模型：QueryFeedback 的数据结构，用于反馈收集 |

### 2.4 API 路由（`src/routers/`）

| 文件 | 作用 |
|------|------|
| `__init__.py` | 包声明 |
| `tables.py` | 表 CRUD 路由：创建、读取、更新、删除表配置 |
| `metrics.py` | 指标路由：指标注册、查询、校验 |
| `ontologies.py` | Ontology 路由：实体/状态/事件的增删改查 |
| `rules.py` | 规则路由：业务规则 YAML 的读写 |
| `query.py` | 查询路由：Text-to-SQL 核心入口，接收 NL 查询返回 SQL |
| `sync.py` | 同步路由：触发配置同步（Git ↔ SQLite） |
| `feedback.py` | 反馈路由：接收用户反馈，写入 feedback 表 |
| `relationships.py` | 关系路由：表间关系、Join 路径查询 |
| `health.py` | 健康检查：/health 端点，返回服务状态 |

### 2.5 业务服务（`src/services/`）

| 文件 | 作用 |
|------|------|
| `__init__.py` | 包声明 |
| `config_service.py` | 配置服务：YAML 文件的读写、验证、路径安全（防遍历） |
| `sqlite_service.py` | SQLite 服务：本地 SQLite 数据库的 CRUD、表结构维护 |
| `relationship_service.py` | 关系服务：Join 路径发现、表关系图构建 |
| `query_normalizer.py` | 查询规范化：自然语言预处理、时间表达标准化 |
| `grain_validator.py` | 粒度校验：验证 SQL 结果粒度是否符合指标定义 |
| `git_service.py` | Git 服务：配置文件的版本控制、提交、回滚 |
| `sync_service.py` | 同步服务：YAML ↔ SQLite 双向同步 |
| `feedback_collector.py` | 反馈收集器：聚合 query feedback，生成改进建议 |

### 2.6 工具类（`src/utils/`）

| 文件 | 作用 |
|------|------|
| `__init__.py` | 包声明 |
| `errors.py` | 异常定义：自定义业务异常（NotFoundError、ValidationError 等） |
| `filelock.py` | 文件锁：跨进程 YAML 文件读写锁，防止并发冲突 |

---

## 三、配置层（`config/`）

### 3.1 表配置（`config/tables/`）

| 文件 | 作用 | 对应业务域 |
|------|------|-----------|
| `table.bli.bill_backtrack.yml` | 账单历史回溯表配置 | 账单 (bill) |
| `table.bli.bill_repay_detail.yml` | 账单还款明细表配置 | 账单 |
| `table.bli.order_repay_balance.yml` | 订单还款余额表配置 | 账单 |
| `table.bli.user_bill.yml` | 用户账单表配置 | 账单 |
| `table.crd.credit_limit.yml` | 授信额度表配置 | 授信 (credit) |
| `table.crd.credit_raise_event.yml` | 授信提额事件表配置 | 授信 |
| `table.eco.giftcard_order.yml` | 礼品卡订单表配置 | 电商 (eco) |
| `table.eco.giftcard_purchase.yml` | 礼品卡购买表配置 | 电商 |
| `table.eco.order_detail.yml` | 订单明细表配置 | 电商 |
| `table.eco.order_scene.yml` | 订单场景流水表配置 | 电商 |
| `table.eco.user_label.yml` | 用户标签表配置 | 电商 |
| `table.mb.vip_history_purchase.yml` | VIP 历史购买表配置 | 会员 (membership) |
| `table.mb.vip_order_detail.yml` | VIP 订单明细表配置 | 会员 |
| `table.ord.order_wide.yml` | 订单宽表配置 | 订单 (order) |
| `table.rsk.call_transcription.yml` | 催收通话转写表配置 | 风控 (risk) |
| `table.rsk.collection_call.yml` | 催收通话记录表配置 | 风控 |
| `table.rsk.external_complaint.yml` | 外部投诉表配置 | 风控 |
| `table.rsk.internal_complaint.yml` | 内部投诉表配置 | 风控 |
| `table.rsk.order_overdue.yml` | 订单逾期表配置 | 风控 |
| `table.rsk.risk_bill.yml` | 风控账单表配置 | 风控 |
| `table.rsk.user_risk_level.yml` | 用户风险分层表配置 | 风控 |
| `table.usr.order_dimension_score.yml` | 订单维度评分表配置 | 用户 (user) |
| `table.usr.quick_loan.yml` | 极速借钱表配置 | 用户 |
| `table.usr.user_basic_tags.yml` | 用户基础标签表配置 | 用户 |
| `table.usr.user_detail.yml` | 用户明细表配置 | 用户 |
| `table.usr.user_dimension_score.yml` | 用户维度评分表配置 | 用户 |

### 3.2 Ontology 配置（`config/ontologies/`）

| 文件 | 类型 | 作用 |
|------|------|------|
| `ont.entity.merchant.yml` | 实体 | 商户实体定义 |
| `ont.entity.order.yml` | 实体 | 订单实体定义 |
| `ont.entity.product_offering.yml` | 实体 | 产品/服务实体定义 |
| `ont.entity.repayment_bill.yml` | 实体 | 还款账单实体定义 |
| `ont.entity.user.yml` | 实体 | 用户实体定义 |
| `ont.state.credit_bill.yml` | 状态 | 账单状态定义 |
| `ont.state.membership.yml` | 状态 | 会员状态定义 |
| `ont.state.order_repayment_snapshot.yml` | 状态 | 订单还款快照定义 |
| `ont.state.order_state.yml` | 状态 | 订单状态机定义 |
| `ont.state.repayment_bill_state.yml` | 状态 | 还款账单状态定义 |
| `ont.state.risk_level.yml` | 状态 | 风险等级定义 |
| `ont.state.user_profile_snapshot.yml` | 状态 | 用户画像快照定义 |

### 3.3 规则配置（`config/rules/`）

| 文件 | 对应域 | 作用 |
|------|--------|------|
| `rule.bli.bill_amount_unit_cent.yml` | 账单 | 账单金额单位（分） |
| `rule.bli.current_overdue.yml` | 账单 | 当前逾期规则 |
| `rule.crd.order_credit_auth_success.yml` | 授信 | 订单授信成功规则 |
| `rule.eco.ecommerce_order_success.yml` | 电商 | 电商订单成功规则 |
| `rule.eco.exclude_csj.yml` | 电商 | 排除测试规则 |
| `rule.eco.giftcard_purchase_success.yml` | 电商 | 礼品卡购买成功规则 |
| `rule.eco.giftcard_refund.yml` | 电商 | 礼品卡退款规则 |
| `rule.mb.membership_fee_scope.yml` | 会员 | 会员费范围规则 |
| `rule.ord.exclude_test_order.yml` | 订单 | 排除测试订单规则 |
| `rule.ord.order_success.yml` | 订单 | 订单成功规则 |
| `rule.ord.order_trade_success.yml` | 订单 | 订单交易成功规则 |

### 3.4 指标配置（`config/metrics/`）

| 文件 | 指标名 | 作用 |
|------|--------|------|
| `metric.超市卡购买次数.yml` | 超市卡购买次数 | 统计超市卡购买笔数 |
| `metric.超市卡退款金额.yml` | 超市卡退款金额 | 统计超市卡退款总额 |
| `metric.成功订单数.yml` | 成功订单数 | 统计成功订单笔数 |
| `metric.成交总金额.yml` | 成交总金额 | 统计成交金额总和 |
| `metric.当前费用合计.yml` | 当前费用合计 | 统计费用合计 |
| `metric.当前剩余本金合计.yml` | 当前剩余本金合计 | 统计剩余本金 |
| `metric.当前逾期本金合计.yml` | 当前逾期本金合计 | 统计逾期本金 |
| `metric.当前逾期订单数.yml` | 当前逾期订单数 | 统计逾期订单笔数 |
| `metric.订单数.yml` | 订单数 | 总订单数 |
| `metric.会员费.yml` | 会员费 | 会员费金额 |
| `metric.首付金额.yml` | 首付金额 | 首付金额统计 |
| `metric.优惠金额.yml` | 优惠金额 | 优惠金额统计 |
| `metric.最大逾期天数.yml` | 最大逾期天数 | 最大逾期天数统计 |

---

## 四、数据资产层（`data/`）

### 4.1 分析定义（`data/analytics/`）

| 文件 | 作用 |
|------|------|
| `README.md` | 目录说明 |
| `dimensions.md` | 分析维度定义（时间、地区、渠道等） |
| `metrics.md` | 业务指标定义（含计算公式、口径） |
| `features.md` | 特征定义（模型特征、衍生特征） |
| `derived-views.md` | 派生视图定义（基于基础表的聚合/加工） |

### 4.2 设计方案（`data/designs/`）

| 文件 | 作用 |
|------|------|
| `atomic-layer/atomic-layer-table-review-20260624.md` | 原子层表评审记录 |
| `atomic-layer/recommended-atomic-table-list-20260624.md` | 推荐原子表清单 |
| `sql_template_overlap_report.md` | SQL 模板重叠分析报告 |

### 4.3 业务域表（`data/domains/`）

#### membership（会员域）

| 文件 | 作用 |
|------|------|
| `README.md` | 会员域说明 |
| `tables/会员（超级会员）历史购买退费成功开通续费表.md` | 会员历史购买/退费/开通/续费全记录 |
| `tables/会员VIP订单明细表.md` | VIP 订单明细 |

#### order（订单域）

| 文件 | 作用 |
|------|------|
| `README.md` | 订单域说明 |
| `tables/电商订单整合宽表.md` | 电商订单宽表（整合多源数据） |
| `tables/订单场景流水表.md` | 订单场景流水记录 |
| `tables/订单宽表.md` | 主订单宽表 |
| `tables/极速借钱宽表.md` | 极速借钱业务宽表 |
| `tables/用户礼品卡（超市卡）订单宽表.md` | 礼品卡订单宽表 |
| `tables/账单历史回溯表（日快照）表.md` | 账单日快照 |

#### risk-control（风控域）

| 文件 | 作用 |
|------|------|
| `README.md` | 风控域说明 |
| `tables/催收通话记录表.md` | 催收外呼通话记录 |
| `tables/订单级逾期标签表.md` | 订单逾期标签 |
| `tables/订单维度评分宽表.md` | 订单维度评分 |
| `tables/客服和催收通话内容识别表（语音转写文本）表.md` | 通话语音转写文本 |
| `tables/内部投诉工单表.md` | 内部投诉记录 |
| `tables/外部投诉工单表.md` | 外部投诉记录 |
| `tables/用户风险分层表.md` | 用户风险等级分层 |
| `tables/用户维度评分宽表.md` | 用户维度评分 |

#### user-credit（用户授信域）

| 文件 | 作用 |
|------|------|
| `README.md` | 用户授信域说明 |
| `tables/电商业务-用户标签集合表.md` | 用户标签集合 |
| `tables/订单还款-余额月快照宽表.md` | 还款余额月快照 |
| `tables/风控账单宽表.md` | 风控账单宽表 |
| `tables/授信-各类型额度基础表.md` | 授信额度基础 |
| `tables/授信提额事件宽表.md` | 提额事件记录 |
| `tables/用户购买超市卡明细表.md` | 超市卡购买明细 |
| `tables/用户基础信息标签宽表.md` | 用户基础标签 |
| `tables/用户明细宽表.md` | 用户明细宽表 |
| `tables/用户账单宽表.md` | 用户账单宽表 |
| `tables/账单宽表（还款明细）.md` | 还款明细宽表 |

### 4.4 治理规范（`data/governance/`）

| 文件 | 作用 |
|------|------|
| `README.md` | 治理规范总览 |
| `ontology-change-gate.md` | Ontology 变更门禁规则（变更审批、影响分析） |
| `runtime-scope-contract.md` | Runtime 范围契约（Text-to-SQL 能力边界） |
| `pending-decisions.md` | 待决策事项清单 |
| `pending-tables.md` | 待治理表清单 |
| `domain-definitions.md` | 业务域定义（域边界、主键、负责人） |
| `field-ambiguity-register.md` | 字段歧义登记表（同名不同义字段） |
| `feedback-log.jsonl` | 反馈日志（JSONL 格式，记录每次 Query 的问题和修正） |
| `registry-quality-baseline.json` | 注册表质量基线 |
| `text-to-sql-runtime-final-plan.md` | Text-to-SQL Runtime 最终方案 |

### 4.5 映射关系（`data/mappings/`）

| 文件 | 作用 |
|------|------|
| `README.md` | 映射关系总览 |
| `table-to-ontology.md` | 表 → Ontology 归属映射 |
| `field-to-ontology.md` | 字段 → Ontology 属性映射 |
| `rule-to-sql.md` | 业务规则 → SQL 实现映射 |
| `precomputed-metrics.md` | 预计算指标定义（物化视图/每日跑批） |
| `table-cards/` | 表归属卡（28 张）：每张卡记录一个物理表到逻辑表的映射证据 |

### 4.6 Ontology 定义（`data/ontology/`）

| 目录/文件 | 作用 |
|-----------|------|
| `README.md` | Ontology 总览 |
| `ontology-model.md` | Ontology 模型设计文档（ER 图、层级关系） |
| `_table-ontology-template.md` | 表归属卡模板（新建归属卡时参考） |
| `entities/` | 实体定义（merchant, order, user, repayment-bill, product-offering） |
| `events/` | 事件定义（ecommerce-order, giftcard-purchase, credit-authorization, membership-order, collection-call） |
| `states/` | 状态定义（order-state, credit-bill-state, membership-state, repayment-bill-state, risk-level-state, user-profile-state） |
| `cases/` | 案例定义（complaint-case） |
| `observations/` | 观察定义（call-insight-observation） |
| `rules/business-rules.md` | 业务规则总集（自然语言描述 + 对应 SQL） |

### 4.7 语义注册表（`data/semantic-registry/`）

| 文件 | 作用 |
|------|------|
| `manifest.json` | 注册表清单（版本、更新时间、校验和） |
| `table_index.jsonl` | 表索引（每张表的 ID、名称、域、物理名） |
| `field_index.jsonl` | 字段索引（字段 → 表、字段 → Ontology） |
| `metric_index.jsonl` | 指标索引（指标 → 计算逻辑、依赖表） |
| `rule_index.jsonl` | 规则索引（规则 → SQL、规则 → 适用范围） |
| `ontology_nodes.jsonl` | Ontology 节点（实体、事件、状态、属性） |
| `ontology_edges.jsonl` | Ontology 边（关系：has_a, part_of, triggers, results_in） |
| `join_graph.jsonl` | Join 关系图（表 → 表 → Join 条件 → 置信度） |
| `routing_index.jsonl` | 路由索引（查询关键词 → 目标表/指标） |
| `synonyms.jsonl` | 同义词库（业务术语 ↔ 标准术语） |
| `validation_rules.jsonl` | 校验规则（字段类型、范围、枚举值约束） |

### 4.8 其他

| 文件 | 作用 |
|------|------|
| `_ai-routing.md` | AI 路由设计文档 |
| `_calibers.md` | 口径定义文档 |
| `_progress.json` | 项目进度 JSON |
| `_schema.md` | 全局 Schema 定义 |
| `supplements/语义层-v1-已完稿.xlsx` | 语义层 v1 完整 Excel（已归档） |

---

## 五、文档层（`docs/`）

### 5.1 架构与设计文档

| 文件 | 作用 |
|------|------|
| `agent-driven-architecture-v3.2.md` | 当前架构设计（Agent-Driven，v3.2 定稿） |
| `api-design-unified-v4.0.md` | API 统一设计（v4.0） |
| `three-layer-join-support-v5.1.md` | 三层 Join 支持方案 |
| `join-implementation-plan-v5.2.md` | Join 实现计划 |
| `v5.1-implementation-plan.md` | v5.1 实施计划 |
| `optimization-plan.md` / `optimization-plan-v2.md` | 优化方案 v1/v2 |

### 5.2 归档文档（`docs/archive/`）

| 文件 | 原版本 | 归档原因 |
|------|--------|----------|
| `architecture-v3.1.md` | v3.1 | 被 v3.2 替代 |
| `llm-py-hybrid-architecture-v3.md` | v3 | 被 v3.2 替代 |
| `phase3-governance-mechanism.md` | - | 旧治理机制 |
| `three-layer-join-support*.md` (×7) | v2~v5.0 | 渐进迭代版本 |
| `2026-07-03-dynamic-config-api-design.md` | - | 动态配置 API 设计（已合并） |
| `2026-07-03-semantic-sql-v4-api-design.md` | - | 语义 SQL v4 API 设计（已合并） |

### 5.3 规范与模板（`docs/standards/`、`docs/templates/`）

| 文件 | 作用 |
|------|------|
| `standards/Ontology建模标准.md` | Ontology 建模标准（命名、粒度、关系定义） |
| `templates/表到Ontology归属卡模板.md` | 归属卡 Markdown 模板 |

### 5.4 项目报告（`docs/reports/`）

| 文件 | 作用 |
|------|------|
| `标准化归纳报告.md` | 语义层标准化归纳成果 |
| `标准化归纳方案.md` | 标准化归纳方法论 |
| `文件标准化诊断报告.md` | 文件标准化问题诊断 |
| `测试报告/test-report-new-20-detailed.md` | 新 20 条测试详细报告 |

### 5.5 Superpowers 计划（`docs/superpowers/`）

| 文件 | 作用 |
|------|------|
| `agent-dispatch-scheme.md` | Agent 调度方案 |
| `plans/` | 各轮 Run 的实施计划（7 篇） |
| `specs/` | 设计规格（Run-Centric Logging 等） |

---

## 六、运行时层

### 6.1 运行时目录（`runtime/`）

| 目录/文件 | 作用 |
|-----------|------|
| `logs/audit.log` | 审计日志（由 audit_middleware 写入） |
| `server.log` | 服务运行日志 |
| `cache/` | 运行时缓存（表结构缓存、Ontology 缓存等） |
| `feedback/` | 运行时反馈数据（待持久化到 SQLite） |
| `staging/` | 临时数据目录（导入导出中间文件） |

### 6.2 运行实例（`runs/`）

| 目录 | 作用 |
|------|------|
| `test-auto-log-20260702-195245/` | 自动化测试 Run 实例 |
| `昨天订单成交金额-20260702-192500/` | 具体查询 Run 实例（含 step-0~step-5 中间产物） |
| `昨天订单成交金额-20260703-021140/` | 同上（另一次运行） |
| `output-sql-generator-table-mapping.md` | SQL 生成器表映射输出 |
| `result-summary-sql-generator-table-mapping.md` | 结果汇总 |

> **治理建议**: `runs/` 下历史实例应定期清理，不应长期保留在版本库中。

### 6.3 日志目录（`logs/`）

| 文件 | 作用 |
|------|------|
| `api.log` | API 请求/响应日志 |
| `api_server.log` | API 服务器启动/关闭日志 |

---

## 七、脚本层（`scripts/`）

| 文件 | 作用 |
|------|------|
| `check-file-health.sh` | 文件健康检查（YAML 合法性、命名规范） |
| `generate_index.py` | 索引导出（从 YAML 生成注册表 JSONL） |
| `rewrite_to_logical_id.py` | 逻辑 ID 重写（物理名 → 逻辑 ID） |
| `search_table.py` | 表搜索 CLI 工具 |
| `sync_ontology_to_config.py` | Ontology YAML 同步到 config/ontologies/ |
| `archive/rewrite_tables.py` | 旧版表重写（v1） |
| `archive/rewrite_tables_v2.py` | 旧版表重写（v2） |
| `archive/rewrite_tables_v3.py` | 旧版表重写（v3） |

---

## 八、测试层（`tests/`）

### 8.1 测试用例

| 文件 | 测试对象 |
|------|----------|
| `conftest.py` | pytest 全局 fixture、配置 |
| `test_models.py` | Pydantic 模型（table, metric, ontology, rule） |
| `test_audit.py` | 审计中间件 |
| `test_health.py` | 健康检查路由 |
| `test_integration.py` | 集成测试（端到端 API） |
| `test_pipeline.py` | Text-to-SQL Pipeline（端到端） |
| `test_rules.py` | 规则引擎 |
| `test_sync.py` | 同步服务（YAML ↔ SQLite） |
| `test_sqlite_service.py` | SQLite 服务 |
| `test_git_service.py` | Git 服务 |
| `test_run_centric_logging.py` | Run 级日志 |
| `test_resolve_with_intent.py` | 意图解析 |
| `api_real_test.py` | 真实环境 API 测试 |
| `run_new_20_tests.py` | 新 20 条用例测试 |

### 8.2 测试工具与报告

| 文件 | 作用 |
|------|------|
| `collect_api_samples.py` | API 请求/响应样本收集（用于回归） |
| `generate_report.py` | 测试报告生成 |
| `summary_report.py` | 汇总报告生成 |
| `intent_example.json` | 意图解析测试用例数据 |
| `shadow_test/shadow_runner.py` | 影子测试运行器（对比新旧版本输出） |
| `reports/api_e2e_test_report.md` | E2E 测试报告 |
| `reports/api_real_test_report.md` | 真实 API 测试报告 |

---

## 九、Skill / Agent 定义层

### 9.1 Claude Skills（`.claude/skills/`）— 权威源

| 目录 | Skill 名称 | 作用 |
|------|-----------|------|
| `llm-semantic-parse/` | LLM 语义解析 | 自然语言 → 结构化语义（字段、条件、聚合） |
| `ontology-modeling/` | Ontology 建模 | 辅助构建 Ontology（实体、事件、状态） |
| `semantic-induction/` | 语义归纳 | 从 Excel/表定义中提取语义，生成标准定义 |
| `semantic-layer-governance/` | 语义层治理 | 治理决策校验、冲突检测 |
| `semantic-sql-generation/` | 语义 SQL 生成 | **核心 Skill**，Text-to-SQL 完整链路 |
| `semantic-sql-generation-agent/` | 语义 SQL 生成（Agent 版） | Agent 驱动的 SQL 生成（替代版） |
| `semantic-sql-generation-workflow/` | 语义 SQL 生成（Workflow 版） | Workflow 驱动的 SQL 生成（当前 Workflow 版） |
| `semantic-sql-generation-workflow.old/` | 语义 SQL 生成（旧 Workflow 版） | 旧版 Workflow（已废弃） |

### 9.2 `.agents/skills/` — 单向镜像备份

> 与 `.claude/skills/` 结构完全一致，是 Claude Skills 的**单向同步副本**。  
> **修改位置**: 只改 `.claude/skills/`，然后执行 `cp -r .claude/skills/* .agents/skills/` 同步。

---

## 十、项目管理记忆层（`memory-hub/`）

### 10.1 核心索引

| 文件 | 作用 |
|------|------|
| `MEMORY.md` | 记忆总索引（≤20 条，记录所有记忆文件指针） |
| `MEMORY-SPEC.md` | 记忆文件规范（frontmatter、格式、生命周期） |

### 10.2 架构记忆（`memory-hub/arch/`）

| 文件 | 作用 |
|------|------|
| `architecture-map.md` | 项目架构图（表格形式，核心模块、依赖关系） |

### 10.3 技术决策（`memory-hub/decisions/`）

| 文件 | 决策主题 |
|------|----------|
| `ai-routing-design.md` | AI 路由设计决策 |
| `cross-domain-association.md` | 跨域关联设计决策 |
| `github-publish-boundary.md` | GitHub 发布边界决策 |
| `llm-py-hybrid-architecture.md` | LLM+Python 混合架构决策 |
| `ontology-change-gate.md` | Ontology 变更门禁决策 |
| `ontology-governance-decision-source.md` | Ontology 治理权威源决策 |
| `ontology-registry-layering.md` | Ontology 注册表分层决策 |
| `ontology-v2-object-grain.md` | Ontology v2 对象粒度决策 |
| `run-centric-logging.md` | Run 级日志设计决策 |
| `runtime-scope-contract.md` | Runtime 范围契约决策 |
| `semantic-layer-governance-skill.md` | 治理 Skill 归属决策 |
| `skill-capability-matrix.md` | Skill 能力矩阵决策 |
| `skill-llm-split-decision.md` | Skill 与 LLM 分工决策 |
| `table-evidence-layer-slimming.md` | 表证据层瘦身决策 |

### 10.4 踩坑记录（`memory-hub/lessons/`）

| 文件 | 主题 |
|------|------|
| `ontology-chain-diagnostics.md` | Ontology 链诊断踩坑 |
| `ontology-modeling-anti-patterns.md` | Ontology 建模反模式 |
| `powershell-markdown-escaping-lessons.md` | PowerShell Markdown 转义踩坑 |

### 10.5 评审记录（`memory-hub/reviews/`）

| 文件 | 评审内容 |
|------|----------|
| `review-20260612-semantic-induction.md` | 语义归纳评审 |
| `review-20260612-semantic-induction-design.md` | 语义归纳设计评审 |
| `review-20260616-text-to-sql-approach.md` | Text-to-SQL 方案评审 |
| `review-20260622-local-skills.md` | 本地 Skill 评审 |
| `review-20260626-text-to-sql-runtime-plan.md` | Runtime 计划评审 |
| `review-20260703-api-design-unified-v4.0.md` | API 设计 v4.0 评审 |

### 10.6 项目状态（`memory-hub/status/`）

| 文件 | 作用 |
|------|------|
| `project-status.md` | 项目当前状态、里程碑、待办事项 |

---

## 十一、部署脚本（根目录）

| 文件 | 作用 |
|------|------|
| `deploy.ps1` | PowerShell 部署脚本（全量部署） |
| `deploy-incremental.ps1` | PowerShell 增量部署 |
| `deploy_v2.py` | Python 部署脚本 v2 |
| `do_deploy.py` | 执行部署（被 deploy 脚本调用） |
| `do_deploy_incremental.py` | 执行增量部署 |
| `sync_prod_to_source.py` | 生产环境 → 源文件同步（回写） |

---

## 十二、待治理项汇总

### 12.1 冗余/重复

| 位置 | 问题 | 影响 |
|------|------|------|
| `.agents/skills/` | `.claude/skills/` 的单向镜像，内容 100% 重复 | 双写风险、版本不一致 |
| `semantic-sql-generation-workflow.old/` | 旧 Workflow 版，已废弃 | 占用空间、干扰选择 |
| `scripts/archive/` | 3 个旧版重写脚本 | 历史遗留，可归档 |
| `semantic-sql-generation/scripts/archive/` | 20+ 旧版 Python 脚本 | 历史遗留，可归档 |

### 12.2 临时/调试文件

| 文件 | 问题 | 建议 |
|------|------|------|
| `output.md` | 临时输出 | 删除 |
| `result-summary.md` | 临时结果 | 删除 |
| `check_api.py` | 调试脚本 | 移入 `scripts/` 或 `tmp/` |
| `.sync-backup/` | 同步备份文件 | 加入 `.gitignore`，清理 |
| `runs/` 历史实例 | 历史 Run 数据残留 | 清理旧实例，只保留最近 3 次 |

### 12.3 缓存/构建产物

| 位置 | 问题 | 建议 |
|------|------|------|
| `__pycache__/` | Python 字节码缓存 | 已入 `.gitignore`，无需版本追踪 |
| `.pytest_cache/` | pytest 缓存 | 已入 `.gitignore`，无需版本追踪 |
| `.sync-backup/` | 自动备份 | 加入 `.gitignore`，清理历史 |

### 12.4 版本库体积优化

| 位置 | 建议 |
|------|------|
| `docs/archive/` | 已归档 10+ 篇，可保留（有历史价值） |
| `data/supplements/语义层-v1-已完稿.xlsx` | 二进制文件，考虑移入 LFS 或外部存储 |
| `tests/reports/` | 测试报告应入 `.gitignore`，由 CI 生成 |

---

## 附录：目录总览图

```
语义层数据搭建/
├── .claude/skills/          ← Skill 权威源（8 个 Skill）
├── .agents/skills/          ← Skill 镜像备份（单向同步）
├── config/                  ← YAML 配置（表/Ontology/规则/指标）
├── data/                    ← 数据资产（域表/治理/映射/注册表/Ontology）
├── docs/                    ← 文档（架构/规范/报告/归档）
├── logs/                    ← 运行时日志
├── memory-hub/              ← 项目记忆（决策/踩坑/评审/状态）
├── runs/                    ← Run 实例（查询中间产物）
├── runtime/                 ← 运行时（缓存/反馈/审计）
├── scripts/                 ← 运维脚本
├── src/                     ← API 源码
├── tests/                   ← 测试用例与报告
├── tmp/                     ← 临时文件（不入版本库）
├── deploy*.py/ps1           ← 部署脚本
└── [根目录入口文件]         ← main.py / README.md / 规范文档
```

---

> 本目录结构文档是重构治理的**决策基础**。请在确认保留清单后，基于此文档制定新的目录结构方案。
