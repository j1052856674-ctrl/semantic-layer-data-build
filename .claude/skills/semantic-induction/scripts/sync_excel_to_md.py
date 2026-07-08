#!/usr/bin/env python3
"""
Excel → MD 同步脚本

读取用户填写后的 Excel，生成对应的 MD 文件。
自动将 [必填]枚举值/分段 列的内容按语义类型归档到 §3 或 §4。
"""

import sys
import os
import re
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))
from export_excel import classify_enum_or_segment

try:
    from openpyxl import load_workbook
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


def _safe_md(text: str) -> str:
    """Escape special chars for Markdown."""
    if not text:
        return ""
    text = str(text)
    # Replace pipe to avoid breaking tables
    text = text.replace("|", "\\|")
    return text


def _parse_excel(excel_path: str) -> list:
    """Parse filled Excel and return list of table dicts."""
    if not HAS_OPENPYXL:
        raise RuntimeError("openpyxl not installed. Run: pip install openpyxl")

    wb = load_workbook(excel_path, data_only=True)
    tables = []

    for sheet_name in wb.sheetnames:
        if sheet_name == "填写指南":
            continue

        ws = wb[sheet_name]

        # Find table-level decision area (rows 1-8)
        table_meta = {
            "name": "",
            "source": "",
            "description": "",
            "domain": "",
            "entity": "",
            "role": "",
        }

        # Row 1: title, extract name and source
        title = ws.cell(row=1, column=1).value or ""
        # Pattern: "表级决策 — {source}（逻辑名: {name}）"
        m = re.search(r'表级决策\s*[—-]\s*(.+?)\s*（逻辑名:\s*(.+?)）', title)
        if m:
            table_meta["source"] = m.group(1).strip()
            table_meta["name"] = m.group(2).strip()
        else:
            table_meta["name"] = sheet_name

        # Decision area: rows 3-8
        for row_idx in range(3, 9):
            item = ws.cell(row=row_idx, column=1).value
            inferred = ws.cell(row=row_idx, column=2).value
            if not item:
                continue
            item_str = str(item).strip()
            inferred_str = str(inferred).strip() if inferred else ""

            if "逻辑表名" in item_str:
                table_meta["name"] = inferred_str or table_meta["name"]
            elif "原始来源" in item_str:
                table_meta["source"] = inferred_str or table_meta["source"]
            elif "表描述" in item_str:
                table_meta["description"] = inferred_str
            elif "域归属" in item_str:
                table_meta["domain"] = inferred_str
            elif "实体归属" in item_str:
                table_meta["entity"] = inferred_str
            elif "表角色" in item_str:
                table_meta["role"] = inferred_str

        # Find field header row (should be row 10)
        field_header_row = None
        for r in range(1, min(ws.max_row + 1, 15)):
            cell_val = ws.cell(row=r, column=2).value
            if cell_val and "字段名" in str(cell_val):
                field_header_row = r
                break

        if not field_header_row:
            print(f"[WARN] {sheet_name}: field header not found, skip")
            continue

        # Read fields
        fields = []
        for row_idx in range(field_header_row + 1, ws.max_row + 1):
            field_name = ws.cell(row=row_idx, column=2).value  # B: 字段名
            if not field_name:
                continue

            field = {
                "name": str(field_name).strip(),
                "type": _get_cell_value(ws, row_idx, 3),
                "semantic_type": _get_cell_value(ws, row_idx, 4),
                "semantic_confidence": _get_cell_value(ws, row_idx, 5),
                "pii": _get_cell_value(ws, row_idx, 6),
                "required": _get_cell_value(ws, row_idx, 7),
                "comment": _get_cell_value(ws, row_idx, 8),
                "business_meaning": _get_cell_value(ws, row_idx, 9),
                "enum_values": _get_cell_value(ws, row_idx, 10),
                "synonyms": _get_cell_value(ws, row_idx, 11),
                "remark": _get_cell_value(ws, row_idx, 12),
            }

            # Classify enum/segment
            section, classified_value = classify_enum_or_segment(field, field.get("enum_values", ""))
            field["enum_section"] = section
            field["classified_value"] = classified_value

            fields.append(field)

        table_meta["fields"] = fields
        tables.append(table_meta)

    wb.close()
    return tables


def _get_cell_value(ws, row, col):
    """Get cell value, return empty string if None."""
    val = ws.cell(row=row, column=col).value
    return str(val).strip() if val is not None else ""


def _generate_enum_section(fields: list) -> str:
    """Generate §3 枚举定义 section."""
    enum_fields = [f for f in fields if f.get("enum_section") == "§3" and f.get("enum_values")]
    if not enum_fields:
        return ""

    lines = ["## 3. 枚举定义\n", "> 来源：Excel `[必填]枚举值/分段` 列（语义类型为离散枚举/时间/主键/外键/自由文本）\n", "\n| 字段名 | 枚举值定义 | 补充说明 |", "|--------|-----------|---------|"]

    for f in enum_fields:
        name = _safe_md(f["name"])
        val = _safe_md(f["enum_values"])
        remark = _safe_md(f.get("remark", ""))
        lines.append(f"| `{name}` | `{val}` | {remark} |")

    lines.append("\n---\n")
    return "\n".join(lines)


def _generate_segment_section(fields: list) -> str:
    """Generate §4 分段规则 section."""
    segment_fields = [f for f in fields if f.get("enum_section") == "§4" and f.get("enum_values")]
    if not segment_fields:
        return ""

    lines = ["## 4. 分段规则\n", "> 来源：Excel `[必填]枚举值/分段` 列（语义类型为连续数值）\n", "\n| 字段名 | 分段规则 | 业务含义 |", "|--------|---------|---------|"]

    for f in segment_fields:
        name = _safe_md(f["name"])
        val = _safe_md(f["enum_values"])
        business_meaning = _safe_md(f.get("business_meaning", ""))
        lines.append(f"| `{name}` | `{val}` | {business_meaning} |")

    lines.append("\n---\n")
    return "\n".join(lines)


def _generate_field_semantic_section(fields: list) -> str:
    """Generate §2 字段语义 section."""
    lines = ["## 2. 字段语义\n", "> 来源：Excel 字段语义表\n", "\n| 字段名 | 数据类型 | 语义类型 | PII等级 | 原表非空约束 | 业务含义 |", "|--------|---------|---------|--------|-----------|---------|"]

    for f in fields:
        name = _safe_md(f["name"])
        ftype = _safe_md(f["type"])
        semantic = _safe_md(f["semantic_type"])
        pii = _safe_md(f["pii"])
        required = _safe_md(f["required"])
        meaning = _safe_md(f["business_meaning"])
        lines.append(f"| `{name}` | {ftype} | {semantic} | {pii} | {required} | {meaning} |")

    lines.append("\n---\n")
    return "\n".join(lines)


def _generate_table_md(table: dict) -> str:
    """Generate a single table MD file."""
    lines = []
    today = datetime.now().strftime("%Y-%m-%d")

    # §1 基础信息
    lines.append("## 1. 基础信息\n")
    lines.append("| 属性 | 值 | 来源 |\n|------|-----|------|\n")
    lines.append(f"| 物理表名 | `{_safe_md(table.get('source', ''))}` | Excel 表级决策区 |\n")
    lines.append(f"| 逻辑表名 | `{_safe_md(table.get('name', ''))}` | Excel Sheet 名 |\n")
    lines.append(f"| 所属域 | `{_safe_md(table.get('domain', ''))}` | Excel 表级决策区 |\n")
    lines.append(f"| 实体 | `{_safe_md(table.get('entity', ''))}` | Excel 表级决策区 |\n")
    lines.append(f"| 表角色 | `{_safe_md(table.get('role', ''))}` | Excel 表级决策区 |\n")
    lines.append(f"| 更新时间 | `{today}` | 系统生成 |\n")
    lines.append("\n---\n")

    fields = table.get("fields", [])

    # §2 字段语义
    lines.append(_generate_field_semantic_section(fields))

    # §3 枚举定义
    lines.append(_generate_enum_section(fields))

    # §4 分段规则
    lines.append(_generate_segment_section(fields))

    # 其余章节留空，等待用户补充
    lines.append("## 5. 业务视图\n\n> 待补充\n\n---\n")
    lines.append("## 6. 口径适用声明\n\n> 待补充\n\n---\n")
    lines.append("## 7. 时间语义\n\n> 待补充\n\n---\n")
    lines.append("## 8. 同义词\n\n> 待补充\n\n---\n")
    lines.append("## 9. 字段组合规则\n\n> 待补充\n\n---\n")
    lines.append("## 10. 指标口径\n\n> 待补充\n\n---\n")
    lines.append("## 11. 使用示例\n\n> 待补充\n\n---\n")

    return "\n".join(lines)


def sync_excel_to_md(excel_path: str, output_dir: str):
    """Main entry: parse Excel and generate MD files."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"读取 Excel: {excel_path}")
    tables = _parse_excel(excel_path)
    print(f"共 {len(tables)} 张表")

    for table in tables:
        name = table.get("name", "unknown")
        md_content = _generate_table_md(table)
        md_path = output_dir / f"{name}.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content)
        print(f"  已生成: {md_path}")

    return tables


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python sync_excel_to_md.py <excel_path> [output_dir]")
        print("Example: python sync_excel_to_md.py data/supplements/latest-待补充.xlsx data/domains/")
        sys.exit(1)

    excel_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "data/domains/sync_output"
    sync_excel_to_md(excel_path, output_dir)
