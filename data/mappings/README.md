# Semantic Mapping Layer

> 版本: v2.0
> 最后更新: 2026-06-17
> 状态: draft_pending_business_review

## 定位

Mapping 层负责把物理表、字段、SQL 规则和 Ontology 节点连接起来。

v2 中，Mapping 不再只表达“一张表对应一个节点”，而是表达：

- 一张表的表粒度是什么。
- 主 Ontology 节点是什么。
- 这张表还携带了哪些关联节点或语义切面。
- 字段分别描述主对象、状态、快照、规则还是分析候选。

## 文件

| 文件/目录 | 内容 |
|---|---|
| `table-to-ontology.md` | 表到主 Ontology 节点的汇总映射 |
| `field-to-ontology.md` | 字段到 Ontology 属性路径/语义切面的映射 |
| `rule-to-sql.md` | 规则到 SQL 表达式的映射 |
| `table-cards/` | 每张表的详细 Ontology 归属卡 |
| `../governance/runtime-scope-contract.md` | 多实现表、规则和指标的运行时适用范围 |
| `../governance/field-ambiguity-register.md` | 跨表同名字段差异登记 |
| `../governance/ontology-change-gate.md` | 新增表和路由进入 Registry 前的准入门禁 |

## v2 映射原则

1. 表映射先写主节点，再写包含的语义切面。
2. 宽表字段不能默认归为主对象属性；要按字段描述对象拆到属性路径。
3. 快照表必须标注快照日期和粒度。
4. 规则类逻辑进入 `rule-to-sql.md`，不要硬塞进 Entity 定义。
5. Analytics 候选项只在表卡中标注，权威定义仍在 `data/analytics/`。
6. 新增核心表进入 `table-to-ontology.md` 前必须先有 table-card；历史例外只能登记在 `data/governance/registry-quality-baseline.json`，不得作为新表默认做法。
7. 高风险路由关键词（状态、成功、产品、业务线、逾期、结清、会员费、退费等）必须引用 `rule.*` 或 `decision.*`。
8. 多张表共享 `ont.entity.order` 时，必须在 `runtime-scope-contract.md` 中登记场景 Profile、优先级、包含/排除关键词、主指标和必需规则。
9. 跨表同名字段不得默认等价；高风险字段必须补 `semantic_property` 或登记到 `field-ambiguity-register.md`。

## 质量校验

Mapping 或 Routing 变更后运行：

```powershell
python tools/build_semantic_registry.py --root .
python tools/validate_registry_quality.py --root .
```

若 `validate_registry_quality.py` 报新增问题，优先补 table-card、规则或 Decision ID；只有明确接受为临时债务时，才允许更新 baseline。
