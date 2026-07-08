#!/usr/bin/env python3
"""
数据质量校验脚本

对语义层 Excel 进行自动化质量检查，输出校验报告。
"""

import sys
import os
import re
from pathlib import Path
from collections import defaultdict, Counter

try:
    from openpyxl import load_workbook
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


def validate_excel(excel_path: str) -> dict:
    """
    对 Excel 进行全面质量校验。

    Returns:
        {
            "pass": bool,
            "summary": str,
            "issues": [
                {
                    "severity": "error|warning|info",
                    "table": "表名",
                    "field": "字段名（可选）",
                    "message": "问题描述",
                    "suggestion": "修复建议"
                }
            ]
        }
    """
    if not HAS_OPENPYXL:
        return {
            "pass": False,
            "summary": "openpyxl 未安装，无法校验",
            "issues": [{"severity": "error", "message": "请安装 openpyxl: pip install openpyxl"}]
        }

    wb = load_workbook(excel_path, data_only=True)
    issues = []
    tables = []
    total_fields = 0

    for sheet_name in wb.sheetnames:
        if sheet_name == "填写指南":
            continue

        ws = wb[sheet_name]

        # 解析表级决策区
        table_meta = _parse_table_meta(ws, sheet_name)
        tables.append(table_meta)

        # 校验表级决策区
        issues.extend(_validate_table_meta(table_meta, sheet_name))

        # 解析字段语义表
        fields = _parse_fields(ws)
        total_fields += len(fields)

        # 校验字段
        for field in fields:
            issues.extend(_validate_field(field, sheet_name))

    wb.close()

    # 生成摘要
    error_count = sum(1 for i in issues if i["severity"] == "error")
    warning_count = sum(1 for i in issues if i["severity"] == "warning")
    info_count = sum(1 for i in issues if i["severity"] == "info")

    summary = f"校验完成: {len(tables)} 张表, {total_fields} 个字段 | 错误 {error_count} 个, 警告 {warning_count} 个, 提示 {info_count} 个"

    return {
        "pass": error_count == 0,
        "summary": summary,
        "issues": issues,
        "stats": {
            "tables": len(tables),
            "fields": total_fields,
            "errors": error_count,
            "warnings": warning_count,
            "infos": info_count
        }
    }


def _parse_table_meta(ws, sheet_name):
    """解析表级决策区"""
    meta = {
        "name": sheet_name,
        "source": "",
        "description": "",
        "domain": "",
        "entity": "",
        "role": ""
    }

    # 行 3-8 是决策区
    for row_idx in range(3, 9):
        item = ws.cell(row=row_idx, column=1).value
        inferred = ws.cell(row=row_idx, column=2).value
        if not item:
            continue

        item_str = str(item).strip()
        inferred_str = str(inferred).strip() if inferred else ""

        if "逻辑表名" in item_str:
            meta["name"] = inferred_str
        elif "原始来源" in item_str:
            meta["source"] = inferred_str
        elif "表描述" in item_str:
            meta["description"] = inferred_str
        elif "域归属" in item_str:
            meta["domain"] = inferred_str
        elif "实体归属" in item_str:
            meta["entity"] = inferred_str
        elif "表角色" in item_str:
            meta["role"] = inferred_str

    return meta


def _parse_fields(ws):
    """解析字段语义表"""
    fields = []

    # 找到字段表头行
    field_header_row = None
    for r in range(1, min(ws.max_row + 1, 15)):
        cell_val = ws.cell(row=r, column=2).value
        if cell_val and "字段名" in str(cell_val):
            field_header_row = r
            break

    if not field_header_row:
        return fields

    for row_idx in range(field_header_row + 1, ws.max_row + 1):
        field_name = ws.cell(row=row_idx, column=2).value
        if not field_name:
            continue

        field = {
            "name": str(field_name).strip(),
            "type": _get_cell_str(ws, row_idx, 3),
            "semantic_type": _get_cell_str(ws, row_idx, 4),
            "semantic_confidence": _get_cell_str(ws, row_idx, 5),
            "pii": _get_cell_str(ws, row_idx, 6),
            "required": _get_cell_str(ws, row_idx, 7),
            "comment": _get_cell_str(ws, row_idx, 8),
            "business_meaning": _get_cell_str(ws, row_idx, 9),
            "enum_values": _get_cell_str(ws, row_idx, 10),
            "synonyms": _get_cell_str(ws, row_idx, 11),
            "remark": _get_cell_str(ws, row_idx, 12),
        }
        fields.append(field)

    return fields


def _get_cell_str(ws, row, col):
    """获取单元格字符串值"""
    val = ws.cell(row=row, column=col).value
    return str(val).strip() if val is not None else ""


def _validate_table_meta(meta: dict, table_name: str) -> list:
    """校验表级决策区"""
    issues = []

    if not meta.get("name"):
        issues.append({
            "severity": "error",
            "table": table_name,
            "message": "逻辑表名未填写",
            "suggestion": "在表级决策区填写逻辑表名"
        })

    if not meta.get("source"):
        issues.append({
            "severity": "warning",
            "table": table_name,
            "message": "原始来源(库名.表名)未填写",
            "suggestion": "填写源数据库的物理表名"
        })

    if not meta.get("domain"):
        issues.append({
            "severity": "warning",
            "table": table_name,
            "message": "域归属未填写",
            "suggestion": "填写该表所属的业务域"
        })

    if not meta.get("entity"):
        issues.append({
            "severity": "warning",
            "table": table_name,
            "message": "实体归属未填写",
            "suggestion": "填写该表描述的核心业务实体"
        })

    if not meta.get("role"):
        issues.append({
            "severity": "warning",
            "table": table_name,
            "message": "表角色未填写",
            "suggestion": "选择 P0/P1/P2 角色"
        })

    return issues


def _validate_field(field: dict, table_name: str) -> list:
    """校验单个字段"""
    issues = []

    # 1. 语义类型必填
    if not field.get("semantic_type"):
        issues.append({
            "severity": "error",
            "table": table_name,
            "field": field.get("name", ""),
            "message": "语义类型未填写",
            "suggestion": "从下拉列表中选择语义类型"
        })

    # 2. PII等级必填
    if not field.get("pii"):
        issues.append({
            "severity": "error",
            "table": table_name,
            "field": field.get("name", ""),
            "message": "PII等级未填写",
            "suggestion": "从下拉列表中选择PII等级"
        })

    # 3. 业务含义必填
    if not field.get("business_meaning"):
        issues.append({
            "severity": "error",
            "table": table_name,
            "field": field.get("name", ""),
            "message": "[必填]业务含义未填写",
            "suggestion": "填写该字段在业务上的含义"
        })

    # 4. 枚举值/分段必填性校验
    semantic_type = field.get("semantic_type", "")
    enum_values = field.get("enum_values", "")

    if semantic_type == "离散枚举" and not enum_values:
        issues.append({
            "severity": "warning",
            "table": table_name,
            "field": field.get("name", ""),
            "message": "离散枚举字段的枚举值未填写",
            "suggestion": "填写枚举值，格式：1=男,2=女"
        })

    if semantic_type == "连续数值" and not enum_values:
        issues.append({
            "severity": "info",
            "table": table_name,
            "field": field.get("name", ""),
            "message": "连续数值字段的分段规则未填写",
            "suggestion": "填写分段规则，格式：0-100=低,100-300=中"
        })

    # 5. 语义类型与枚举值一致性校验
    if semantic_type == "离散枚举" and enum_values and enum_values != "-" and enum_values != "待补充":
        # 检查格式
        if "=" not in enum_values:
            issues.append({
                "severity": "warning",
                "table": table_name,
                "field": field.get("name", ""),
                "message": f"枚举值格式可能不正确：{enum_values}",
                "suggestion": "枚举值格式应为：值=含义,值=含义"
            })

    # 6. PII 等级合理性校验
    pii = field.get("pii", "")
    field_name = field.get("name", "").lower()

    if "name" in field_name and pii == "L0 普通":
        issues.append({
            "severity": "warning",
            "table": table_name,
            "field": field.get("name", ""),
            "message": "姓名字段的PII等级可能偏低",
            "suggestion": "姓名字段建议设置为 L2 弱PII"
        })

    if "phone" in field_name or "mobile" in field_name:
        if pii not in ["L3 强PII"]:
            issues.append({
                "severity": "warning",
                "table": table_name,
                "field": field.get("name", ""),
                "message": "手机号字段的PII等级可能偏低",
                "suggestion": "手机号建议设置为 L3 强PII"
            })

    if "id_card" in field_name or "identity" in field_name:
        if pii not in ["L3 强PII"]:
            issues.append({
                "severity": "error",
                "table": table_name,
                "field": field.get("name", ""),
                "message": "身份证字段的PII等级必须设为 L3",
                "suggestion": "身份证号属于强PII，必须设置为 L3 强PII"
            })

    return issues


def print_report(result: dict):
    """打印校验报告"""
    print("=" * 80)
    print("数据质量校验报告")
    print("=" * 80)
    print(f"\n{result['summary']}\n")

    if result["pass"]:
        print("校验通过！")
    else:
        print("校验未通过，请修复以下问题：\n")

    # 按严重级别分组
    errors = [i for i in result["issues"] if i["severity"] == "error"]
    warnings = [i for i in result["issues"] if i["severity"] == "warning"]
    infos = [i for i in result["issues"] if i["severity"] == "info"]

    if errors:
        print(f"\n错误 ({len(errors)} 个)：")
        for i, issue in enumerate(errors, 1):
            _print_issue(i, issue)

    if warnings:
        print(f"\n警告 ({len(warnings)} 个)：")
        for i, issue in enumerate(warnings, 1):
            _print_issue(i, issue)

    if infos:
        print(f"\n提示 ({len(infos)} 个)：")
        for i, issue in enumerate(infos, 1):
            _print_issue(i, issue)

    print("\n" + "=" * 80)


def _print_issue(index: int, issue: dict):
    """打印单个问题"""
    field_info = f" [{issue.get('field', '')}]" if issue.get('field') else ""
    table_info = f" [{issue.get('table', '')}]" if issue.get('table') else ""

    print(f"  {index}. {table_info}{field_info}")
    print(f"     问题：{issue['message']}")
    if issue.get('suggestion'):
        print(f"     建议：{issue['suggestion']}")
    print()


def generate_rework_excel(result: dict, output_path: str):
    """
    生成返工 Excel：只包含有问题的字段行。
    每行 = 一个问题，含表名/字段名/问题描述/建议/用户修复区。
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    except ImportError:
        print("[WARNING] openpyxl not available, skip rework Excel generation")
        return None

    wb = Workbook()
    ws = wb.active
    ws.title = "返工清单"

    # Styles
    title_font = Font(name="微软雅黑", bold=True, size=12)
    header_fill = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
    header_font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=10)
    error_fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
    warn_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    normal_font = Font(name="微软雅黑", size=10)
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)

    # Headers
    headers = ["#", "严重级别", "表名(Sheet名)", "字段名", "问题类型", "问题描述", "修复建议", "你的修复"]
    col_widths = [5, 10, 22, 18, 16, 40, 40, 30]

    # Title row
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    title_cell = ws.cell(row=1, column=1, value="语义层数据返工清单 — 仅需修复以下问题")
    title_cell.font = title_font
    title_cell.alignment = Alignment(horizontal="center", vertical="center")

    # Summary row
    errors = sum(1 for i in result["issues"] if i["severity"] == "error")
    warnings = sum(1 for i in result["issues"] if i["severity"] == "warning")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
    ws.cell(row=2, column=1, value=f"错误 {errors} 个 | 警告 {warnings} 个 | 请在「你的修复」列填写修正内容后保存，AI 将自动合并回原表").font = Font(name="微软雅黑", size=10, color="C00000")

    # Header row
    for ci, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=ci, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border

    # Column widths
    for ci, w in enumerate(col_widths, 1):
        from openpyxl.utils import get_column_letter
        ws.column_dimensions[get_column_letter(ci)].width = w

    # Issue rows
    row = 5
    for idx, issue in enumerate(result["issues"], 1):
        severity = issue["severity"]
        row_fill = error_fill if severity == "error" else warn_fill

        # 问题类型分类
        issue_type = _classify_issue_type(issue["message"])

        values = [
            idx,
            severity.upper(),
            issue.get("table", ""),
            issue.get("field", ""),
            issue_type,
            issue["message"],
            issue.get("suggestion", ""),
            "",  # 用户填写区
        ]

        for ci, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=ci, value=val)
            cell.font = normal_font
            cell.alignment = left_align if ci >= 5 else center_align
            cell.border = thin_border
            cell.fill = row_fill
        row += 1

    ws.freeze_panes = "A5"
    wb.save(output_path)
    return output_path


def _classify_issue_type(message: str) -> str:
    """根据问题描述自动分类"""
    if "未填写" in message:
        return "必填缺失"
    if "PII" in message or "pii" in message.lower():
        return "PII等级"
    if "枚举" in message or "格式" in message:
        return "枚举值"
    if "语义" in message:
        return "语义类型"
    if "业务含义" in message:
        return "业务含义"
    return "其他"


def main():
    if len(sys.argv) < 2:
        print("Usage: python validate_excel.py <excel_path>")
        print("Example: python validate_excel.py data/supplements/latest-待补充.xlsx")
        sys.exit(1)

    excel_path = sys.argv[1]
    result = validate_excel(excel_path)
    print_report(result)

    # 写入 JSON 报告
    import json
    report_dir = Path(excel_path).parent
    report_path = str(report_dir / "validation-report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"详细报告已保存至：{report_path}")

    # 生成返工 Excel
    rework_path = str(report_dir / "返工清单.xlsx")
    gen_path = generate_rework_excel(result, rework_path)
    if gen_path:
        print(f"返工清单已保存至：{gen_path}")


if __name__ == "__main__":
    main()
