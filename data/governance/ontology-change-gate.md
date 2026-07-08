# Ontology 变更准入与 Registry 质量门禁

> 版本: v2.5
> 最后更新: 2026-06-24
> 用途: 控制新增表、字段和路由进入 Ontology / Mapping / Registry 的流程，降低表增长后的噪音、误匹配和 AI 幻觉。

## 一、问题背景

表和字段增多后，风险不在于信息不够，而在于相似信息太多：

- 多张表都包含 `fuid`、`order_id`、`forder_state`、`amount`、`fcreate_time` 等高频字段。
- 同一个自然语言关键词可能命中多个业务对象，例如“订单”“产品”“会员费”“逾期”。
- 宽表字段容易被误认为本体节点，指标字段容易被误塞进 Ontology。
- JOIN 如果缺少粒度、分区和时间约束，会造成行数放大或指标重复累计。

因此，新增表不能直接进入 AI 路由。它必须先变成可审计的 Evidence，再通过 table-card、Decision ID 和 Registry 质量门禁进入运行时。

## 二、准入原则

1. **Evidence 先行**：新增表先进入 `data/domains/*/tables/`，只记录真实表事实、字段事实、枚举、分区、SQL 证据。
2. **table-card 必填**：核心表进入 `data/_ai-routing.md` 或 `data/mappings/table-to-ontology.md` 前，必须有 `data/mappings/table-cards/*.md`。
3. **复用优先**：除非存在稳定 ID、独立生命周期或独立业务对象，否则优先映射到已有 Ontology 节点。
4. **Decision ID 消歧**：跨层口径、候选表、字段含义、JOIN 键和状态码不确定时，先进入 `data/governance/pending-decisions.md`。
5. **路由不承载结论**：`data/_ai-routing.md` 只做导航；高风险场景必须指向 `rule.*` 或 `decision.*`，不得把未确认口径写成事实。
6. **Registry 是运行时入口**：AI 运行时先查 `data/semantic-registry/`，再按命中打开少量 Ontology / Mapping / Evidence 文件。
7. **运行时范围契约必填**：共享父节点（尤其 `ont.entity.order`）的多实现表、规则和指标必须登记在 `data/governance/runtime-scope-contract.md`，不能只靠自然语言说明适用范围。
8. **同名字段差异登记**：跨表复用的高风险字段必须登记在 `data/governance/field-ambiguity-register.md` 或补充明确的 `semantic_property`。

## 三、新增表准入流程

| 步骤 | 动作 | 产物 | 门禁 |
|---|---|---|---|
| 1 | 新增或更新表证据 | `data/domains/*/tables/*.md` | 只写事实，不直接写本体判断 |
| 2 | 建表归属卡 | `data/mappings/table-cards/*.md` | 说明粒度、主键、主 Ontology 节点、字段切面 |
| 3 | 更新表映射 | `data/mappings/table-to-ontology.md` | `证据` 列优先指向 table-card |
| 4 | 更新字段映射 | `data/mappings/field-to-ontology.md` | 高频字段必须有语义属性路径 |
| 5 | 抽取规则和待确认项 | `data/ontology/rules/business-rules.md`、`data/mappings/rule-to-sql.md`、`data/governance/pending-decisions.md` | 未确认口径只引用 Decision ID |
| 6 | 更新分析层 | `data/analytics/*.md` | 指标、维度、特征不进入 Ontology 核心层 |
| 7 | 更新路由 | `data/_ai-routing.md` | 高风险关键词必须指向 `rule.*` 或 `decision.*` |
| 8 | 更新运行时范围契约 | `data/governance/runtime-scope-contract.md` | 多实现表、Order 指标和规则必须有结构化范围 |
| 9 | 登记同名字段风险 | `data/governance/field-ambiguity-register.md` | 跨表同名字段不得默认等价 |
| 10 | 编译与校验 | `data/semantic-registry/*.jsonl` | 运行三类校验脚本 |

标准校验命令：

```powershell
python tools/validate_decisions.py --root .
python tools/build_semantic_registry.py --root .
python tools/validate_registry_quality.py --root .
```

## 四、table-card 必答问题

每张核心表的归属卡至少回答：

- 一行代表什么。
- 主键/准主键是什么。
- 是否有稳定业务 ID。
- 是否是日快照、历史拉链、明细表或聚合表。
- 主 Ontology 节点是什么，类型是 Entity / State / Event / Case / Observation / Rule 哪一种。
- 关联哪些 Ontology 节点。
- 字段如何拆成 identity、lifecycle、state、amount、classification、product、risk_snapshot、technical_metadata 等切面。
- 哪些规则、指标、路由场景依赖该表。
- 哪些不确定点引用哪些 `Decision ID`。

## 五、高风险路由关键词

以下关键词进入路由时，必须在说明中引用 `rule.*` 或 `decision.*`：

| 关键词类型 | 风险 | 保护方式 |
|---|---|---|
| 订单状态、成交、成功 | 状态码跨表不一致 | 回读 `rule.order_success`、分场景成功规则和 `decision.order.success_state` |
| 产品、SKU、风控产品 | 产品 ID、商品、风控产品可能不是同一分类 | 当前无 SQL 支撑的分类规则不进 Decision；生成 SQL 前必须回读字段证据和 table-card |
| 业务线、消金、普惠、电商 | 业务线和业务场景可能交叉 | 当前无 SQL 支撑的业务线分类规则不进 Decision；生成 SQL 前必须回读字段证据和 table-card |
| 逾期、结清、还款 | 订单快照、账单明细、观察日口径不同 | 当前逾期回读 `rule.current_overdue` 和 `decision.repayment.current_overdue_rule`；结清无 SQL 支撑时不生成规则 |
| 会员费、退费、退款 | 金额范围、产品过滤、状态口径复杂 | 会员费回读 `rule.membership_fee_scope` 和 `decision.membership.fee_scope`；退费/有效状态无 SQL 支撑时不生成规则 |

## 六、Registry 质量门禁

`tools/validate_registry_quality.py` 当前检查：

- `table_index` 中的映射来源是否为 `data/mappings/table-cards/*.md`。
- `table_index` 中子节点映射是否暴露父节点 `ontology_nodes`，避免父节点路由查不到子表。
- `field_index` 中每个字段是否都有 `ontology_node`，避免字段评分和表反查失效。
- `table_index`、`field_index`、`metric_index`、`rule_index`、`routing_index` 和 `join_graph` 中引用的 `ont.*` 是否已定义，或是否作为可展开子节点声明。
- 映射到 `ont.entity.order` 的多实现表是否有运行时 `scenario_profile` 和排序优先级。
- 依赖 `ont.entity.order` 的指标是否有 `primary_table`、`grain` 等运行时范围。
- 适用于 `ont.entity.order` 的规则是否有 `applies_to_tables`、`applies_to_metrics` 等运行时范围。
- 高风险路由是否引用了 `rule.*` 或 `decision.*`。
- `join_graph` 是否包含 `condition`、`cardinality`、`confidence`、`risk`。
- `state_snapshot` JOIN 是否包含 `required_filters`。

当前历史债务登记在：

```text
data/governance/registry-quality-baseline.json
```

baseline 只用于压住 v2.3 之前已经存在的旧问题。新增发现不得随手加入 baseline；只有明确接受为临时债务时才允许登记，并应写明原因和清理路径。

## 七、维护纪律

- 新增表时，不要直接改 `data/_ai-routing.md`。
- 不要把 `data/domains/` 中的表名、字段名直接升级为 Ontology 节点。
- 不要用字段名相似性替代 `semantic_property + grain + Decision ID` 判断。
- 不要让规则只挂在父节点，例如只写 `ont.entity.order` 后默认所有 Order 场景适用；必须同时登记适用表、适用指标和业务场景。
- 不要把 JOIN 写进 Ontology 边；JOIN 属于 Mapping / Registry。
- 业务确认后，先改 `pending-decisions.md`，再同步相关 Ontology / Mapping / Analytics / Routing 文件，最后重新构建 Registry。

## 八、清理优先级

优先补齐这些旧表的 table-card，以减少 baseline：

1. `data/domains/order/tables/电商订单整合宽表.md`
2. `data/domains/user-credit/tables/用户基础信息标签宽表.md`
3. `data/domains/risk-control/tables/用户风险分层表.md`
4. `data/domains/risk-control/tables/外部投诉工单表.md`
5. `data/domains/risk-control/tables/内部投诉工单表.md`
6. `data/domains/risk-control/tables/催收通话记录表.md`
7. `data/domains/risk-control/tables/客服催收通话内容识别结果表.md`

