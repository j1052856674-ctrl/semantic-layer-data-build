# Analytical Layer

> 版本: v1.0
> 最后更新: 2026-06-17
> 状态: draft_from_existing_md

## 定位

Analytical Layer 负责把 Ontology 转成可分析对象：

- Dimension
- Metric
- Feature
- Cohort
- Time Window
- Derived View

## 原则

1. 不把分析概念塞回 Ontology。
2. 指标必须能追溯到 Ontology 节点和规则。
3. Derived View 是 Ontology 的可计算投影，不是新世界模型。
4. 依赖宽父节点（尤其 `ont.entity.order`）的指标必须在 `data/governance/runtime-scope-contract.md` 中登记首选表、粒度、值字段和必需规则。

## 文件

| 文件 | 内容 |
|---|---|
| `dimensions.md` | 分析维度 |
| `metrics.md` | 业务指标 |
| `features.md` | 派生特征 |
| `derived-views.md` | 衍生视图 |
| `../governance/runtime-scope-contract.md` | 指标运行时范围与规则适用边界 |
