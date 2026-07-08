# Governance 治理层

`data/governance/` 存放长期有效的治理契约、决策台账和校验配置，用来约束 Evidence / Ontology / Mapping / Analytics / Routing / Registry 之间的跨层一致性。

## 放什么

| 文件 | 职责 |
|---|---|
| `pending-decisions.md` | 跨层待确认项和业务复核结论的唯一事实源，各层只引用 `Decision ID`。 |
| `ontology-change-gate.md` | 新增表、字段、路由、JOIN 进入 Ontology / Mapping / Registry 前的准入流程。 |
| `runtime-scope-contract.md` | 多实现表、指标和规则的运行时适用范围契约，会被编译进 semantic registry。 |
| `field-ambiguity-register.md` | 跨表同名字段差异登记，避免 AI 只凭字段名复用语义。 |
| `registry-quality-baseline.json` | Registry 质量门禁的历史债务 baseline，供校验脚本读取。 |

## 不放什么

阶段性盘点、目标表设计草案、生成方案和评审报告不放在 governance 根目录。它们应放到对应设计目录，例如：

```text
data/designs/atomic-layer/
```

这样 `governance` 只保留会长期约束项目行为的规则和配置；具体方案沉淀到 `designs`，避免治理层变成阶段文档堆放区。

## 修改纪律

1. 修改 `pending-decisions.md` 后运行 `python tools/validate_decisions.py --root .`。
2. 修改 `runtime-scope-contract.md` 或 `registry-quality-baseline.json` 后运行 Registry 构建和质量校验。
3. 新增高风险表或路由时，先走 `ontology-change-gate.md`：Evidence -> table-card -> mapping -> rules/decisions -> runtime scope -> registry validation。
4. 不把一次性设计草案、临时评审记录、业务分析过程文档继续放进 governance 根目录。

