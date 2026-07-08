---
name: phase-3.5-field-scoping
description: >
  字段歧义消解子 Skill。
  多表 JOIN 时，识别同名字段的归属，避免 SQL 歧义。
---

# Phase 3.5: 字段歧义消解（v3.1）

## 问题背景

多表 JOIN 时，同名字段（如 `forder_id`、`status`）容易冲突。

## 处理流程

```python
# 在 _build_semantic_context 中
field_appearances = {}  # {field_name: [table1, table2, ...]}

for field in unique_fields:
    field_name = field.get("field", "")
    table_name = field.get("table", "")
    if field_name and table_name:
        field_appearances.setdefault(field_name, []).append(table_name)
```

## 输出示例

```json
{
  "field_scoping": [
    {
      "field": "forder_id",
      "ambiguous": true,
      "appears_in": ["dp_fk_mart.fkfx_order_detail", "lx_dwd.dwd_ord_eco_order_detail_df"],
      "recommendation": "必须使用完整表前缀",
      "example": "dp_fk_mart.fkfx_order_detail.forder_id OR lx_dwd.dwd_ord_eco_order_detail_df.forder_id"
    },
    {
      "field": "fuser_id",
      "ambiguous": false,
      "primary_table": "dp_fk_mart.fkfx_order_detail",
      "recommendation": "可直接使用字段名"
    }
  ]
}
```

## SQL 生成器消费

```python
# 在 _build_sql 中使用 field_scoping
field_scoping = spec.get("semantic_context", {}).get("field_scoping", [])
ambiguous_fields = {f["field"] for f in field_scoping if f.get("ambiguous")}

for field in fields:
    if field in ambiguous_fields:
        # 必须使用完整表前缀
        select_parts.append(f"    {main_table}.{field}")
    else:
        select_parts.append(f"    {field}")
```