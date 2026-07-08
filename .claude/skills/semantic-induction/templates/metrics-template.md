# 指标口径定义

> **注意**：本文件存放跨表、跨字段的指标口径定义。
> 单表口径声明在 `data/domains/{domain}/tables/{table}.md` §6 中引用。

---

## {指标名}

### 基础信息

| 属性 | 值 |
|------|-----|
| 指标名 | `{metric_name}` |
| 业务定义 | `{business_definition}` |
| 计量单位 | `{unit}` |
| 统计周期 | `{period}` |
| 适用域 | `{domain}` |

### 计算口径

#### 口径版本 {version}

| 版本 | 口径定义 | 适用场景 | 生效日期 |
|------|---------|---------|---------|
| v1.0 | `{definition}` | `{scene}` | `{date}` |
| v1.1 | `{definition}` | `{scene}` | `{date}` |

### 计算公式

```sql
-- {口径名称}（{version}）
SELECT 
    {numerator} / {denominator} AS {metric_name}
FROM {table_name}
WHERE {conditions}
```

### 涉及字段

| 表名 | 字段名 | 字段作用 | 备注 |
|------|--------|---------|------|
| `{table1}` | `{field1}` | 分子 | ... |
| `{table2}` | `{field2}` | 分母 | ... |

### 口径差异说明

| 口径版本 | 差异点 | 业务背景 | 使用建议 |
|----------|--------|---------|---------|
| v1.0 vs v1.1 | `{difference}` | `{context}` | `{suggestion}` |

### 变更历史

| 版本 | 变更内容 | 变更日期 | 变更人 | 审批人 |
|------|---------|---------|--------|--------|
| v1.0 | 初始创建 | `{date}` | `{person}` | `{approver}` |
| v1.1 | `{change}` | `{date}` | `{person}` | `{approver}` |
