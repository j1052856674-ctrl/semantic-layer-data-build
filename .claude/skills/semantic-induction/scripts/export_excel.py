#!/usr/bin/env python3
"""
语义层数据归纳 Skill — 待补充 Excel 导出脚本

输入：JSON（命令行参数或 stdin）
输出：单 Sheet 按表分页的 xlsx 文件，每表一个 Sheet
降级：openpyxl 不可用时输出 CSV 文件
稳定别名：同时生成 data/supplements/latest-待补充.xlsx
完成信号：写入 data/_result.json

JSON 参数结构:
{
  "tables": [{
    "name": "用户基础信息标签宽表",
    "source": "lx_dwd.dwd_usr_all_user_flag_df",
    "domain": "user",
    "entity": "user_profile",
    "role": "P0 核心表",
    "fields": [{
      "name": "fsex", "type": "int", "comment": "性别",
      "semantic_type": "离散枚举", "semantic_confidence": "高",
      "pii": "L2 弱PII", "pii_confidence": "中",
      "gap_type": null, "gap_description": null,
      "example": "1=男,2=女"
    }]
  }],
  "merge_with": "path/to/old.xlsx"
}
"""

import json
import sys
import os
import shutil
import fnmatch
from datetime import datetime, timezone
from pathlib import Path

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False


# =============================================================================
# JSON Schema for input validation
# =============================================================================

INPUT_SCHEMA = {
    "type": "object",
    "required": ["tables"],
    "properties": {
        "tables": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["name", "fields"],
                "properties": {
                    "name": {"type": "string", "minLength": 1},
                    "source": {"type": "string"},
                    "domain": {"type": "string"},
                    "entity": {"type": "string"},
                    "role": {"type": "string"},
                    "fields": {
                        "type": "array",
                        "minItems": 1,
                        "items": {
                            "type": "object",
                            "required": ["name"],
                            "properties": {
                                "name": {"type": "string", "minLength": 1},
                                "type": {"type": "string"},
                                "comment": {"type": "string"},
                                "semantic_type": {"type": "string"},
                                "semantic_confidence": {"type": "string"},
                                "pii": {"type": "string"},
                                "pii_confidence": {"type": "string"},
                                "gap_type": {},
                                "gap_description": {},
                                "example": {"type": "string"},
                                "required": {"type": "string"},
                                "business_meaning": {"type": "string"},
                                "enum_values": {"type": "string"},
                                "synonyms": {"type": "string"},
                                "completeness": {"type": "string"},
                                "remark": {"type": "string"},
                                "high_confidence_review": {"type": "boolean"},
                            },
                            "additionalProperties": True,
                        },
                    },
                },
                "additionalProperties": True,
            },
        },
        "merge_with": {"type": "string"},
    },
    "additionalProperties": True,
}


# =============================================================================
# Validation
# =============================================================================

def validate_input(data: dict):
    """Validate input JSON against schema. Raise ValueError with clear message on failure."""
    if HAS_JSONSCHEMA:
        try:
            jsonschema.validate(instance=data, schema=INPUT_SCHEMA)
        except jsonschema.ValidationError as e:
            path = " -> ".join(str(p) for p in e.absolute_path) if e.absolute_path else "root"
            raise ValueError(f"输入 JSON 校验失败 [{path}]: {e.message}") from e
    else:
        _manual_validate(data)


def _manual_validate(data: dict):
    """Manual JSON schema validation fallback (no jsonschema library)."""
    if not isinstance(data, dict):
        raise ValueError("输入必须是 JSON 对象")

    if "tables" not in data:
        raise ValueError("缺少必填字段: 'tables'")

    tables = data["tables"]
    if not isinstance(tables, list):
        raise ValueError("'tables' 必须是数组")
    if len(tables) == 0:
        raise ValueError("'tables' 数组不能为空，至少需要一张表")

    for ti, table in enumerate(tables):
        if not isinstance(table, dict):
            raise ValueError(f"tables[{ti}] 必须是 JSON 对象")

        if "name" not in table or not isinstance(table.get("name"), str) or not table["name"].strip():
            raise ValueError(f"tables[{ti}]: 缺少必填字段 'name'（表名，非空字符串）")

        if "fields" not in table:
            raise ValueError(f"表 '{table['name']}': 缺少必填字段 'fields'")
        if not isinstance(table["fields"], list):
            raise ValueError(f"表 '{table['name']}': 'fields' 必须是数组")
        if len(table["fields"]) == 0:
            raise ValueError(f"表 '{table['name']}': 'fields' 数组不能为空，至少需要一个字段")

        for fi, field in enumerate(table["fields"]):
            if not isinstance(field, dict):
                raise ValueError(f"表 '{table['name']}' fields[{fi}]: 必须是 JSON 对象")
            if "name" not in field or not isinstance(field.get("name"), str) or not field["name"].strip():
                raise ValueError(
                    f"表 '{table['name']}' fields[{fi}]: 缺少必填字段 'name'（字段名，非空字符串）"
                )

    if "merge_with" in data and data["merge_with"] is not None:
        if not isinstance(data["merge_with"], str):
            raise ValueError("'merge_with' 必须是字符串路径")


# =============================================================================
# Inference rules loading
# =============================================================================

def load_inference_rules() -> dict:
    """Read inference rules from scripts/inference_rules.json, or return built-in defaults.

    Supports two file formats:
      - Flat array:    {"semantic_type": [{...}, ...], ...}
      - Nested object: {"semantic_type": {"rules": [...], "default": "...", ...}, ...}

    Returns a dict whose values are flat rule lists (the format apply_inference_rules expects).
    """
    script_dir = Path(__file__).resolve().parent
    rules_path = script_dir / "inference_rules.json"

    if rules_path.exists():
        try:
            with open(rules_path, "r", encoding="utf-8") as f:
                raw = json.load(f)

            # Normalize: unwrap nested {rules: [...], default: ..., default_confidence: ...}
            # into the flat list format that apply_inference_rules uses.
            normalized = {}
            for key in ("semantic_type", "pii_level", "table_role"):
                if key in raw:
                    val = raw[key]
                    if isinstance(val, dict) and "rules" in val:
                        # Nested object format
                        normalized[key] = val["rules"]
                    elif isinstance(val, list):
                        # Flat array format (legacy / BUILTIN_RULES style)
                        normalized[key] = val
                    else:
                        print(f"[WARNING] 规则文件 '{key}' 格式无法识别，使用内置默认值",
                              file=sys.stderr)
                        normalized[key] = BUILTIN_RULES[key]
                else:
                    print(f"[WARNING] 规则文件缺少 '{key}'，使用内置默认值补充",
                          file=sys.stderr)
                    normalized[key] = BUILTIN_RULES[key]
            return normalized
        except (json.JSONDecodeError, IOError) as e:
            print(f"[WARNING] 无法读取推理规则文件 {rules_path}: {e}", file=sys.stderr)
            print("[WARNING] 将使用内置默认规则", file=sys.stderr)

    return BUILTIN_RULES


BUILTIN_RULES = {
    "semantic_type": [
        {"pattern": "*_id",     "condition": "is_primary_key",    "infer": "主键标识", "confidence": "高", "note": "主键ID"},
        {"pattern": "*_id",     "condition": "not_primary_key",   "infer": "外键引用", "confidence": "高", "note": "外键ID"},
        {"pattern": "*_key",    "condition": "is_primary_key",    "infer": "主键标识", "confidence": "高", "note": "主键"},
        {"pattern": "*_key",    "condition": "not_primary_key",   "infer": "外键引用", "confidence": "高", "note": "外键"},
        {"pattern": "*_status",                                  "infer": "离散枚举", "confidence": "高", "note": "状态字段"},
        {"pattern": "*_type",                                    "infer": "离散枚举", "confidence": "高", "note": "类型字段"},
        {"pattern": "*_flag",                                    "infer": "离散枚举", "confidence": "高", "note": "标志位"},
        {"pattern": "is_*",                                      "infer": "离散枚举", "confidence": "高", "note": "布尔判断"},
        {"pattern": "has_*",                                     "infer": "离散枚举", "confidence": "高", "note": "布尔判断"},
        {"pattern": "*_amount",                                  "infer": "连续数值", "confidence": "高", "note": "金额字段"},
        {"pattern": "*_days",                                    "infer": "连续数值", "confidence": "高", "note": "天数字段"},
        {"pattern": "*_count",                                   "infer": "连续数值", "confidence": "高", "note": "计数字段"},
        {"pattern": "*_rate",                                    "infer": "连续数值", "confidence": "高", "note": "比率字段"},
        {"pattern": "*_score",                                   "infer": "连续数值", "confidence": "高", "note": "评分字段"},
        {"pattern": "*_num",                                     "infer": "连续数值", "confidence": "中", "note": "数字字段"},
        {"pattern": "*_time",                                    "infer": "时间",     "confidence": "高", "note": "时间戳"},
        {"pattern": "*_date",                                    "infer": "时间",     "confidence": "高", "note": "日期字段"},
        {"pattern": "*_at",                                      "infer": "时间",     "confidence": "高", "note": "时间点"},
        {"pattern": "create_*",                                  "infer": "时间",     "confidence": "高", "note": "创建时间"},
        {"pattern": "update_*",                                  "infer": "时间",     "confidence": "高", "note": "更新时间"},
        {"pattern": "*_name",                                    "infer": "自由文本", "confidence": "高", "note": "名称字段"},
        {"pattern": "*_phone",                                   "infer": "自由文本", "confidence": "高", "note": "手机号"},
        {"pattern": "*_id_card",                                 "infer": "自由文本", "confidence": "高", "note": "身份证号"},
        {"pattern": "*_address",                                 "infer": "自由文本", "confidence": "高", "note": "地址字段"},
        {"pattern": "*_remark",                                  "infer": "自由文本", "confidence": "高", "note": "备注字段"},
        {"pattern": "*_desc",                                    "infer": "自由文本", "confidence": "高", "note": "描述字段"},
        {"pattern": "*_note",                                    "infer": "自由文本", "confidence": "高", "note": "注释字段"},
        {"pattern": "*",                                         "infer": "离散枚举", "confidence": "低", "note": "兜底规则"},
    ],
    "pii_level": [
        {"pattern": "*_id_card",     "infer": "L3 强PII",    "confidence": "高", "note": "身份证号"},
        {"pattern": "*_phone",       "infer": "L3 强PII",    "confidence": "高", "note": "手机号"},
        {"pattern": "*_mobile",      "infer": "L3 强PII",    "confidence": "高", "note": "手机号变体"},
        {"pattern": "*_bank_card",   "infer": "L3 强PII",    "confidence": "高", "note": "银行卡号"},
        {"pattern": "*_bank_account","infer": "L3 强PII",    "confidence": "高", "note": "银行账号"},
        {"pattern": "*_address",     "infer": "L3 强PII",    "confidence": "中", "note": "地址信息"},
        {"pattern": "*_name",        "infer": "L2 弱PII",    "confidence": "中", "note": "姓名"},
        {"pattern": "*_age",         "infer": "L2 弱PII",    "confidence": "中", "note": "年龄"},
        {"pattern": "*_birthday",    "infer": "L2 弱PII",    "confidence": "中", "note": "生日"},
        {"pattern": "*_birth",       "infer": "L2 弱PII",    "confidence": "中", "note": "出生日期"},
        {"pattern": "*_gender",      "infer": "L2 弱PII",    "confidence": "中", "note": "性别"},
        {"pattern": "*_income",      "infer": "L2 弱PII",    "confidence": "中", "note": "收入信息"},
        {"pattern": "*_salary",      "infer": "L2 弱PII",    "confidence": "中", "note": "薪资信息"},
        {"pattern": "*_occupation",  "infer": "L2 弱PII",    "confidence": "中", "note": "职业信息"},
        {"pattern": "*_job",         "infer": "L2 弱PII",    "confidence": "中", "note": "工作信息"},
        {"pattern": "*_email",       "infer": "L2 弱PII",    "confidence": "高", "note": "邮箱地址"},
        {"pattern": "*_amount",      "infer": "L1 业务敏感", "confidence": "中", "note": "金额数据"},
        {"pattern": "*_score",       "infer": "L1 业务敏感", "confidence": "中", "note": "评分数据"},
        {"pattern": "*_days",        "infer": "L1 业务敏感", "confidence": "中", "note": "天数数据"},
        {"pattern": "*_rate",        "infer": "L1 业务敏感", "confidence": "中", "note": "比率数据"},
        {"pattern": "*_balance",     "infer": "L1 业务敏感", "confidence": "中", "note": "余额数据"},
        {"pattern": "*_limit",       "infer": "L1 业务敏感", "confidence": "中", "note": "额度数据"},
        {"pattern": "*",             "infer": "L0 普通",     "confidence": "低", "note": "兜底规则"},
    ],
    "table_role": [
        {"condition": "field_count >= 10 AND has_primary_key",
         "infer": "P0 核心表", "confidence": "高", "note": "字段数>=10且含主键"},
        {"condition": "field_count >= 5 AND field_count <= 9 AND has_foreign_key",
         "infer": "P1 辅助表", "confidence": "中", "note": "字段数5-9且含外键"},
        {"condition": "field_count < 5 OR (only_foreign_key_pairs AND field_count <= 5)",
         "infer": "P2 映射表", "confidence": "中", "note": "字段数少或仅含外键对"},
        {"condition": "table_name_matches: *_log",      "infer": "P2 归档/临时表", "confidence": "高"},
        {"condition": "table_name_matches: *_hist",     "infer": "P2 归档/临时表", "confidence": "高"},
        {"condition": "table_name_matches: *_history",  "infer": "P2 归档/临时表", "confidence": "高"},
        {"condition": "table_name_matches: *_bak",      "infer": "P2 归档/临时表", "confidence": "高"},
        {"condition": "table_name_matches: *_backup",   "infer": "P2 归档/临时表", "confidence": "高"},
        {"condition": "table_name_matches: *_tmp",      "infer": "P2 归档/临时表", "confidence": "高"},
        {"condition": "table_name_matches: *_temp",     "infer": "P2 归档/临时表", "confidence": "高"},
        {"condition": "table_name_matches: *_snapshot", "infer": "P2 归档/临时表", "confidence": "高"},
    ],
}


def apply_inference_rules(data: dict, rules: dict):
    """
    Fill missing semantic_type / pii / role using inference rules.
    Only fills when the value is empty in the input data.
    Confidence from rules is used only when the input has no confidence value.
    """
    semantic_rules = rules.get("semantic_type", [])
    pii_rules = rules.get("pii_level", [])
    role_rules = rules.get("table_role", [])

    for table in data.get("tables", []):
        table_name = table.get("name", "")
        table_source = table.get("source", "")
        fields = table.get("fields", [])

        # Identify primary key candidates: field marked as PK or containing "主键"
        pk_candidates = set()
        for f in fields:
            fn = f.get("name", "").lower()
            st = f.get("semantic_type", "")
            if st == "主键标识" or "pk" in fn or "primary" in fn:
                pk_candidates.add(f.get("name", ""))

        # Fill missing table role
        if not table.get("role"):
            for rule in role_rules:
                if _check_table_condition(rule.get("condition", ""), table_name, table_source, fields, pk_candidates):
                    table["role"] = rule["infer"]
                    table["role_confidence"] = rule.get("confidence", "中")
                    break

        # Fill missing fields
        for field in fields:
            field_name = field.get("name", "")

            # Fill missing semantic_type
            if not field.get("semantic_type"):
                for rule in semantic_rules:
                    pattern = rule.get("pattern", "")
                    condition = rule.get("condition", "")
                    if fnmatch.fnmatch(field_name.lower(), pattern.lower()):
                        if _check_field_condition(condition, field_name, pk_candidates):
                            field["semantic_type"] = rule["infer"]
                            if not field.get("semantic_confidence"):
                                field["semantic_confidence"] = rule.get("confidence", "低")
                            break

            # Fill missing pii
            if not field.get("pii"):
                for rule in pii_rules:
                    pattern = rule.get("pattern", "")
                    if fnmatch.fnmatch(field_name.lower(), pattern.lower()):
                        field["pii"] = rule["infer"]
                        if not field.get("pii_confidence"):
                            field["pii_confidence"] = rule.get("confidence", "低")
                        break

    return data


def _check_field_condition(condition: str, field_name: str, pk_candidates: set) -> bool:
    """Check a field-level condition string against context."""
    if not condition:
        return True
    if condition == "is_primary_key":
        return field_name in pk_candidates
    if condition == "not_primary_key":
        return field_name not in pk_candidates
    return True


def _check_table_condition(condition: str, table_name: str, table_source: str,
                           fields: list, pk_candidates: set) -> bool:
    """Check a table-level condition string against context."""
    if not condition:
        return True

    # Handle table_name_matches: prefix
    if condition.startswith("table_name_matches: "):
        pattern = condition[len("table_name_matches: "):].strip()
        name_to_check = table_source or table_name
        return fnmatch.fnmatch(name_to_check.lower(), pattern.lower())

    # Handle compound conditions (simple parser)
    # field_count >= N, field_count <= M, has_primary_key, has_foreign_key
    field_count = len(fields)
    has_pk = len(pk_candidates) > 0

    # Check for foreign keys: fields not in pk_candidates that match *_id or *_key
    has_fk = False
    for f in fields:
        fn = f.get("name", "")
        if fn not in pk_candidates and (fn.endswith("_id") or fn.endswith("_key")):
            has_fk = True
            break
    only_fk_pairs = has_fk and len([f for f in fields
                                    if f.get("name", "").endswith(("_id", "_key"))]) >= len(fields) * 0.6

    # Build evaluation context
    context = {
        "field_count": field_count,
        "has_primary_key": has_pk,
        "has_foreign_key": has_fk,
        "only_foreign_key_pairs": only_fk_pairs,
    }

    # Simple expression evaluator for AND/OR/>=/<=/==/</>
    return _eval_condition_expr(condition, context)


def _eval_condition_expr(expr: str, ctx: dict) -> bool:
    """Evaluate a simple condition expression with AND/OR and comparisons."""
    # Split by OR first (lowest precedence we support)
    or_parts = _split_on_token(expr, " OR ")
    for part in or_parts:
        # Each OR part is an AND group
        and_parts = _split_on_token(part, " AND ")
        if all(_eval_atom(a.strip(), ctx) for a in and_parts):
            return True
    return False


def _split_on_token(expr: str, token: str) -> list:
    """Split expression on a token, respecting parentheses."""
    parts = []
    depth = 0
    current = ""
    i = 0
    while i < len(expr):
        if expr[i] == "(":
            depth += 1
            current += expr[i]
        elif expr[i] == ")":
            depth -= 1
            current += expr[i]
        elif depth == 0 and expr[i:i+len(token)] == token:
            if current.strip():
                parts.append(current)
            current = ""
            i += len(token) - 1
        else:
            current += expr[i]
        i += 1
    if current.strip():
        parts.append(current)
    return parts


def _eval_atom(atom: str, ctx: dict) -> bool:
    """Evaluate a single comparison atom like 'field_count >= 10'."""
    atom = atom.strip().strip("()")
    if not atom:
        return True

    import re
    m = re.match(r'(\w+)\s*(>=|<=|==|!=|>|<)\s*(\d+)', atom)
    if m:
        var, op, val_str = m.group(1), m.group(2), m.group(3)
        val = int(val_str)
        var_val = ctx.get(var, 0)
        if op == ">=":
            return var_val >= val
        elif op == "<=":
            return var_val <= val
        elif op == "==":
            return var_val == val
        elif op == "!=":
            return var_val != val
        elif op == ">":
            return var_val > val
        elif op == "<":
            return var_val < val

    # Boolean lookup
    if atom in ctx:
        return bool(ctx[atom])

    return True


def _calc_completeness(field: dict) -> str:
    """Auto-calculate completeness based on field state.

    Returns: 已完整 / 待补充 / 无
    """
    # If explicitly provided in input, use it
    if field.get("completeness"):
        return field["completeness"]

    semantic_type = field.get("semantic_type", "")
    pii = field.get("pii", "")
    business_meaning = field.get("business_meaning", "")
    enum_values = field.get("enum_values", "")
    gap_type = field.get("gap_type")

    # If gap_type is set, it's explicitly incomplete
    if gap_type:
        return "待补充"

    # Core fields must be filled
    has_core = bool(semantic_type and pii and business_meaning)

    # For discrete enum and time fields, enum_values must also be filled
    needs_enum = semantic_type in ("离散枚举", "时间")
    if needs_enum:
        if has_core and enum_values:
            return "已完整"
        return "待补充"

    if has_core:
        return "已完整"
    return "待补充"


# =============================================================================
# Enum vs Segment classification
# =============================================================================

def classify_enum_or_segment(field: dict, value: str) -> tuple:
    """
    根据语义类型判断 [必填]枚举值/分段 列的内容应归档到哪个章节。

    Args:
        field: 字段字典，包含 semantic_type 等信息
        value: [必填]枚举值/分段 列的填写值

    Returns:
        (section, value)，其中 section 为 "§3" 或 "§4"
    """
    if not value or not str(value).strip():
        return ("§3", value)

    semantic_type = field.get("semantic_type", "")

    # 连续数值 → §4 分段规则
    if semantic_type == "连续数值":
        return ("§4", value)

    # 离散枚举、时间、主键标识、外键引用、自由文本 → §3 枚举定义
    return ("§3", value)


# =============================================================================
# Column definitions (Chinese headers only)
# =============================================================================

TABLE_DECISION_HEADERS = ["决策项", "推测值", "置信度", "你的决定"]
TABLE_DECISION_COL_WIDTHS = [14, 20, 8, 45]

FIELD_HEADERS = [
    "#", "字段名", "数据类型", "语义类型", "置信度", "PII等级", "原表非空约束",
    "当前注释", "[必填]业务含义", "[必填]枚举值/分段", "同义词/别名", "备注"
]
FIELD_COL_WIDTHS = [5, 16, 12, 14, 8, 12, 14, 30, 38, 38, 24, 14]

# Columns that require user input (yellow header + visual marking)
REQUIRED_FILL_COLS = {9, 10}  # [必填]业务含义, [必填]枚举值/分段

# Dropdown enum values for validation
SEMANTIC_TYPE_OPTIONS = "主键标识,外键引用,离散枚举,连续数值,时间,自由文本"
PII_LEVEL_OPTIONS = "L0 普通,L1 业务敏感,L2 弱PII,L3 强PII"

# Table-level decision area: 4th column prompt (free text)
DECISION_PROMPT = "确认 / 改为："


# =============================================================================
# Excel workbook generation
# =============================================================================

def _add_dropdown_validation(ws, table: dict, num_cols: int):
    """
    Add DataValidation dropdown lists for 语义类型 (col 4) and PII等级 (col 6).
    Applied to all data rows in the field table.
    """
    try:
        from openpyxl.worksheet.datavalidation import DataValidation

        fields = table.get("fields", [])
        data_start_row = 9  # field_header_row + 1
        last_row = data_start_row + len(fields) - 1

        if last_row < data_start_row:
            return

        # 语义类型 dropdown (col D)
        dv_semantic = DataValidation(
            type="list",
            formula1=f'"{SEMANTIC_TYPE_OPTIONS}"',
            allow_blank=True,
            showDropDown=False,  # WPS compatible: False means SHOW the arrow
        )
        dv_semantic.error = "请从下拉列表中选择语义类型"
        dv_semantic.errorTitle = "输入错误"
        dv_semantic.prompt = "选择语义类型"
        dv_semantic.promptTitle = "语义类型"
        dv_semantic.add(f"D{data_start_row}:D{last_row}")
        ws.add_data_validation(dv_semantic)

        # PII等级 dropdown (col F)
        dv_pii = DataValidation(
            type="list",
            formula1=f'"{PII_LEVEL_OPTIONS}"',
            allow_blank=True,
            showDropDown=False,
        )
        dv_pii.error = "请从下拉列表中选择PII等级"
        dv_pii.errorTitle = "输入错误"
        dv_pii.prompt = "选择PII等级"
        dv_pii.promptTitle = "PII等级"
        dv_pii.add(f"F{data_start_row}:F{last_row}")
        ws.add_data_validation(dv_pii)

    except Exception as e:
        # DataValidation not supported in older openpyxl or WPS has issues
        print(f"[WARNING] 下拉验证添加失败: {e}", file=sys.stderr)


def _write_guide_sheet(ws):
    """
    Write the 填写指南 sheet explaining each column, enums, and filling rules.
    """
    def safe_val(text):
        if text is None:
            return None
        if isinstance(text, str):
            return text.encode('utf-8', 'surrogatepass').decode('utf-8', 'replace')
        return text

    guide_title_font = Font(name="微软雅黑", bold=True, size=14)
    section_font = Font(name="微软雅黑", bold=True, size=11)
    normal_font = Font(name="微软雅黑", size=10)
    bold_font = Font(name="微软雅黑", bold=True, size=10)
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=10)
    required_header_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )
    wrap_align = Alignment(horizontal="left", vertical="top", wrap_text=True)
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # Column widths for guide sheet
    ws.column_dimensions['A'].width = 14
    ws.column_dimensions['B'].width = 16
    ws.column_dimensions['C'].width = 10
    ws.column_dimensions['D'].width = 50
    ws.column_dimensions['E'].width = 40

    # ---- Section 1: 列说明 ----
    row = 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    cell = ws.cell(row=row, column=1, value="填写指南 — 语义层数据归纳待补充 Excel")
    cell.font = guide_title_font
    cell.alignment = Alignment(horizontal="center", vertical="center")
    row += 2

    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    cell = ws.cell(row=row, column=1, value="一、列含义与填写规则")
    cell.font = section_font
    row += 1

    # Table headers
    guide_col_headers = ["列名", "类型", "必填?", "含义", "填写示例"]
    for ci, h in enumerate(guide_col_headers, 1):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
    row += 1

    # Column explanations (matching FIELD_HEADERS order)
    col_explanations = [
        ("#",            "只读",  "—",    "行序号，自动编号",                                    "1, 2, 3..."),
        ("字段名",       "只读",  "—",    "原始字段名（数据库中的列名），不可修改",                  "user_id, bill_amount"),
        ("数据类型",     "只读",  "—",    "原始数据库类型（int/varchar/date等），不可修改",           "bigint, varchar(50)"),
        ("语义类型",     "下拉",  "是",    "字段值的语义分类，从下拉选择或确认/修改预填值。6种类型见下方枚举说明",  "离散枚举 (如status字段)"),
        ("置信度",       "只读",  "—",    "推测的置信程度。高=可靠推测，低=需重点复核",              "高 / 中 / 低"),
        ("PII等级",      "下拉",  "是",    "个人隐私信息分级，从下拉选择或确认/修改预填值。4级定义见下方枚举说明",  "L2 弱PII (如姓名)"),
        ("原表非空约束", "只读",  "—",    "原表是否必填（Y/N），来自源数据",                        "Y / N"),
        ("当前注释",     "只读",  "—",    "原表中的字段注释（如有的话），仅供参考",                  "用户ID / 性别"),
        ("[必填]业务含义","填写",  "是",    "这个字段在业务上代表什么含义。写一句话描述字段的业务语义",      "用户当前应还款总金额"),
        ("[必填]枚举值/分段","填写","条件必填","离散枚举/连续数值字段必填。枚举：`值=含义,值=含义`；分段：`区间=标签,区间=标签`；其他类型写`-`；值过多写`值过多见{字典表}`；找不到写`字典待补充`","1=正常,2=逾期 / 0-100=低,100-300=中"),
        ("同义词/别名",   "填写",  "可选",  "同一业务概念在不同团队/系统中的其他叫法",                  "应还总额 / 欠款金额"),
        ("备注",         "填写",  "可选",  "补充信息、特殊情况说明、对推测值的修正理由等",              "该字段含义争议较大"),
    ]

    for col_info in col_explanations:
        col_name, col_type, is_req, meaning, example = col_info
        is_required = is_req in ("是", "条件必填")

        for ci, val in enumerate([col_name, col_type, is_req, meaning, example], 1):
            cell = ws.cell(row=row, column=ci, value=val)
            if is_required and ci == 1:
                cell.font = bold_font
                cell.fill = required_header_fill
            else:
                cell.font = normal_font
            cell.alignment = wrap_align
            cell.border = thin_border
        row += 1

    # ---- Section 2: 枚举说明 ----
    row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    cell = ws.cell(row=row, column=1, value="二、枚举值定义")
    cell.font = section_font
    row += 1

    # 语义类型枚举
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    cell = ws.cell(row=row, column=1, value="语义类型（6种，下拉选择）")
    cell.font = bold_font
    row += 1

    enum_headers = ["枚举值", "含义", "适用场景", "填写示例", ""]
    for ci, h in enumerate(enum_headers[:4], 1):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
    row += 1

    semantic_enum_defs = [
        ("主键标识", "唯一标识一条记录的字段", "主键、唯一ID",                          "bill_id 是账单主键"),
        ("外键引用", "引用其他表主键的字段",     "关联其他表的外键ID",                      "user_id 引用用户表"),
        ("离散枚举", "取值有限可枚举的字段",     "状态、类型、标志位、布尔判断",             "bill_status: 1=正常,2=逾期"),
        ("连续数值", "取值为数值且不可枚举",     "金额、天数、计数、比率、评分",            "bill_amount 是连续金额"),
        ("时间",     "表示时间点/日期的字段",     "创建时间、更新时间、日期",                "create_time 是创建时间戳"),
        ("自由文本", "非结构化的文本内容",         "名称、地址、备注、描述",                  "user_name 是自由文本姓名"),
    ]
    for enum_def in semantic_enum_defs:
        for ci, val in enumerate(enum_def, 1):
            cell = ws.cell(row=row, column=ci, value=val)
            cell.font = normal_font
            cell.alignment = wrap_align
            cell.border = thin_border
        row += 1

    # PII等级枚举
    row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    cell = ws.cell(row=row, column=1, value="PII等级（4级，下拉选择）")
    cell.font = bold_font
    row += 1

    for ci, h in enumerate(enum_headers[:4], 1):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
    row += 1

    pii_enum_defs = [
        ("L0 普通",     "非敏感业务数据，可公开",   "计数、状态、标志位",         "bill_count 是L0普通"),
        ("L1 业务敏感", "涉及业务核心指标，不可公开", "金额、比率、评分、天数",     "bill_amount 是L1业务敏感"),
        ("L2 弱PII",    "可间接识别个人的信息",       "姓名、性别、年龄、收入",     "user_name 是L2弱PII"),
        ("L3 强PII",    "可直接定位个人的唯一标识",   "身份证、手机号、银行卡号",   "id_card 是L3强PII"),
    ]
    for enum_def in pii_enum_defs:
        for ci, val in enumerate(enum_def, 1):
            cell = ws.cell(row=row, column=ci, value=val)
            cell.font = normal_font
            cell.alignment = wrap_align
            cell.border = thin_border
        row += 1

    # ---- Section 3: 颜色说明 ----
    row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    cell = ws.cell(row=row, column=1, value="三、颜色标记说明")
    cell.font = section_font
    row += 1

    color_defs = [
        ("绿色底(#E2EFDA)", "已完整 / 高置信度", "该行信息已完整，或推测置信度高，你只需快速复核"),
        ("橙色底(#FCE4D6)", "待补充 / 低置信度", "该行信息不完整或推测不可靠，需要重点填写"),
        ("灰色底(#F2F2F2)", "只读列",            "系统自动填充，不可修改（序号、字段名、数据类型等）"),
        ("黄色列头(#FFF2CC)", "必填列",            "列头为黄色的列是你需要填写的重点，缺了就影响语义完整性"),
        ("白底(无色)",      "可填写区",           "自由填写区域，填或不填不影响完整性判定"),
    ]

    for ci, h in enumerate(["颜色", "含义", "说明"], 1):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
    row += 1

    for color_def in color_defs:
        for ci, val in enumerate(color_def, 1):
            cell = ws.cell(row=row, column=ci, value=val)
            cell.font = normal_font
            cell.alignment = wrap_align
            cell.border = thin_border
        row += 1

    # ---- Section 4: 表级决策说明 ----
    row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    cell = ws.cell(row=row, column=1, value="四、表级决策区说明（每个 Sheet 顶部 4 行）")
    cell.font = section_font
    row += 1

    decision_defs = [
        ("原始来源(库名.表名)", "源数据库中的物理表名，唯一锚点。请确认是否正确", "lx_dwd.dwd_usr_all_user_flag_df"),
        ("域归属",   "该表属于哪个业务板块。确认或修改推测值",            "user-credit（信贷域）"),
        ("实体归属", "该表描述的核心业务实体是什么。确认或修改推测值",      "loan（借款实体）"),
        ("表角色",   "该表在域中的重要程度。确认或修改推测值",             "P0 核心表 / P1 辅助表 / P2 映射表"),
    ]

    for ci, h in enumerate(["决策项", "含义", "填写示例"], 1):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
    row += 1

    for dec_def in decision_defs:
        for ci, val in enumerate(dec_def, 1):
            cell = ws.cell(row=row, column=ci, value=val)
            cell.font = normal_font
            cell.alignment = wrap_align
            cell.border = thin_border
        row += 1

    # ---- Section 5: 业务含义 vs 同义词 ----
    row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    cell = ws.cell(row=row, column=1, value="五、[必填]业务含义 与 同义词/别名 的区别")
    cell.font = section_font
    row += 1

    diff_defs = [
        ("[必填]业务含义", "这个字段在业务上是什么意思", "描述字段的业务语义",  "bill_amount = 用户当前应还款总金额"),
        ("同义词/别名",    "同一概念在不同团队/系统中的其他叫法",  "记录其他命名",        "应还总额 / 欠款金额 / 待还本金"),
    ]

    for ci, h in enumerate(["列名", "核心问题", "你该写什么", "示例"], 1):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
    row += 1

    for diff_def in diff_defs:
        for ci, val in enumerate(diff_def, 1):
            cell = ws.cell(row=row, column=ci, value=val)
            cell.font = normal_font
            cell.alignment = wrap_align
            cell.border = thin_border
        row += 1

    # ---- Section 6: 置信度说明 ----
    row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    cell = ws.cell(row=row, column=1, value="六、置信度说明（帮助你判断推测值是否可靠）")
    cell.font = section_font
    row += 1

    for ci, h in enumerate(["置信度", "含义", "你应该怎么做"], 1):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
    row += 1

    conf_defs = [
        ("高", "字段名模式非常明显（如*_status→离散枚举、create_time→时间），推测非常可靠", "快速看一眼，大概率是对的，不需要花太多时间"),
        ("中", "字段名有一定特征但不强（如*_num可能是计数也可能是编号），有依据但不绝对", "建议看一眼，确认一下是否符合业务常识"),
        ("低", "字段名没有明显模式（如some_unknown_field），脚本靠猜或兜底", "必须认真填写，这个推测大概率是错的"),
    ]
    for conf_def in conf_defs:
        for ci, val in enumerate(conf_def, 1):
            cell = ws.cell(row=row, column=ci, value=val)
            cell.font = normal_font
            cell.alignment = wrap_align
            cell.border = thin_border
        row += 1

    # ---- Section 7: 表角色说明 ----
    row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    cell = ws.cell(row=row, column=1, value="七、表角色说明（P0/P1/P2 分别代表什么）")
    cell.font = section_font
    row += 1

    for ci, h in enumerate(["表角色", "通俗理解", "判断标准", "例子"], 1):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
    row += 1

    role_defs = [
        ("P0 核心表", "主角，业务围绕它转", "字段多(>=10)、有主键、承载核心实体", "user_base_info(用户信息)、bill(账单)、order(订单)"),
        ("P1 辅助表", "配角，补充描述主角", "字段中等(5-9)、有外键、依附核心表", "user_address(用户地址)、user_tag(用户标签)"),
        ("P2 映射表", "字典/桥梁，建立关系", "字段少(<5)、主要是外键对、用于关联", "user_role_mapping(用户-角色关联)、order_coupon(订单-优惠券关联)"),
    ]
    for role_def in role_defs:
        for ci, val in enumerate(role_def, 1):
            cell = ws.cell(row=row, column=ci, value=val)
            cell.font = normal_font
            cell.alignment = wrap_align
            cell.border = thin_border
        row += 1

    ws.freeze_panes = "A2"

    # Clean all cell values to remove surrogate characters
    for row_cells in ws.iter_rows():
        for cell in row_cells:
            if cell.value and isinstance(cell.value, str):
                try:
                    cell.value = cell.value.encode('utf-8', 'surrogatepass').decode('utf-8', 'replace')
                except (UnicodeEncodeError, UnicodeDecodeError):
                    pass


def _clean_text(text):
    """Clean text by removing surrogate characters that cause UnicodeEncodeError."""
    if not isinstance(text, str):
        return text
    return text.encode('utf-8', 'surrogatepass').decode('utf-8', 'replace')


def _safe_sheet_name(name: str) -> str:
    """Make a safe Excel sheet name (max 31 chars, no forbidden chars)."""
    safe = name.replace("[", "(").replace("]", ")").replace(":", "-").replace("*", "-")
    safe = safe.replace("?", "").replace("/", "-").replace("\\", "-")
    return safe[:31]


def create_workbook(data: dict) -> openpyxl.Workbook:
    """Create a workbook with a guide sheet + one sheet per table."""
    wb = openpyxl.Workbook()
    default_sheet = wb.active

    # Sheet 0: 填写指南
    default_sheet.title = "填写指南"
    _write_guide_sheet(default_sheet)

    # Sheets 1+: per-table data sheets
    tables = data.get("tables", [])
    for i, table in enumerate(tables):
        table_name = table.get("name", f"表{i + 1}")
        sheet_name = _safe_sheet_name(table_name)

        ws = wb.create_sheet(title=sheet_name)
        _write_table_sheet(ws, table)

        # Add dropdown validations for 语义类型 and PII等级
        _add_dropdown_validation(ws, table, len(FIELD_HEADERS))

    return wb


def _write_table_sheet(ws, table: dict):
    """
    Write a single table sheet with:
      - Table-level decision area (rows 1-5), including source (库名.表名)
      - Field semantic table (row 7+), 12 columns
      - Yellow header for required-fill columns
      - Row background color replaces 完备性/缺口原因 columns
    """
    table_name = table.get("name", "")
    source = table.get("source", "")
    domain = table.get("domain", "")
    entity = table.get("entity", "")
    role = table.get("role", "")
    description = table.get("description", "")
    role_confidence = table.get("role_confidence", "中")
    fields = table.get("fields", [])

    # ---- Styles ----
    title_font = Font(name="微软雅黑", bold=True, size=11)
    title_fill = PatternFill(start_color="D9E2F3", end_color="D9E2F3", fill_type="solid")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=10)
    field_header_fill = PatternFill(start_color="548235", end_color="548235", fill_type="solid")
    # Yellow header for required-fill columns
    required_fill_header = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )
    high_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")   # light green
    low_fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")    # light orange
    readonly_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")  # gray
    data_font = Font(name="微软雅黑", size=9)
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)

    # ---- Build decision data ----
    decisions = [
        {"item": "逻辑表名", "inferred": table_name, "confidence": "高"},
        {"item": "原始来源(库名.表名)", "inferred": source, "confidence": "高"},
        {"item": "表描述", "inferred": description, "confidence": "高"},
        {"item": "域归属",   "inferred": domain, "confidence": "中"},
        {"item": "实体归属", "inferred": entity, "confidence": "中"},
        {"item": "表角色",   "inferred": role,   "confidence": role_confidence},
    ]

    # ---- Row 1: Title ----
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(TABLE_DECISION_HEADERS))
    title_text = f"表级决策 — {table_name}"
    if source:
        title_text = f"表级决策 — {source}（逻辑名: {table_name}）"
    title_cell = ws.cell(row=1, column=1, value=title_text)
    title_cell.font = title_font
    title_cell.fill = title_fill
    title_cell.alignment = Alignment(horizontal="left", vertical="center")
    for c in range(1, len(TABLE_DECISION_HEADERS) + 1):
        ws.cell(row=1, column=c).fill = title_fill
        ws.cell(row=1, column=c).border = thin_border

    # ---- Row 2: Decision headers ----
    for ci, header in enumerate(TABLE_DECISION_HEADERS, 1):
        cell = ws.cell(row=2, column=ci, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border

    # ---- Rows 3-8: Decision rows (6 rows: 逻辑表名, 原始来源, 表描述, 域归属, 实体归属, 表角色) ----
    for di, dec in enumerate(decisions):
        row_idx = 3 + di
        conf = dec.get("confidence", "中")
        row_fill = high_fill if conf == "高" else (low_fill if conf == "低" else None)

        values = [dec["item"], dec["inferred"], conf, DECISION_PROMPT]
        for ci, val in enumerate(values, 1):
            cell = ws.cell(row=row_idx, column=ci, value=val)
            cell.font = data_font
            cell.alignment = left_align
            cell.border = thin_border
            if row_fill:
                cell.fill = row_fill

    # ---- Separator (row 9) ----

    # ---- Row 10: Field table headers ----
    field_header_row = 10
    for ci, header in enumerate(FIELD_HEADERS, 1):
        cell = ws.cell(row=field_header_row, column=ci, value=header)
        if ci in REQUIRED_FILL_COLS:
            # Yellow header for required-fill columns
            cell.fill = required_fill_header
            cell.font = Font(name="微软雅黑", bold=True, size=10)
        else:
            cell.fill = field_header_fill
            cell.font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=10)
        cell.alignment = center_align
        cell.border = thin_border

    # ---- Rows 9+: Field data rows ----
    data_start_row = field_header_row + 1
    for fi, field in enumerate(fields):
        row_idx = data_start_row + fi

        semantic_type = field.get("semantic_type", "")
        semantic_conf = field.get("semantic_confidence", "低")
        pii = field.get("pii", "")
        pii_conf = field.get("pii_confidence", "低")

        comment = field.get("comment", "")
        example = field.get("example", "")
        business_meaning = field.get("business_meaning", "")
        enum_values = field.get("enum_values", "") or example
        synonyms = field.get("synonyms", "")
        required = field.get("required", "")
        remark = field.get("remark", "")
        high_conf_review = field.get("high_confidence_review", False)

        # Determine row completeness for background color
        completeness = _calc_completeness(field)

        # 12-column values (no 完备性/缺口原因 columns)
        values = [
            fi + 1,                # # (1-based sequence)
            field.get("name", ""), # 字段名
            field.get("type", ""), # 数据类型
            semantic_type,         # 语义类型 (always pre-filled)
            semantic_conf,         # 置信度
            pii,                   # PII等级 (always pre-filled)
            required,              # 必填
            comment,               # 当前注释
            business_meaning,      # [必填]业务含义
            enum_values,           # [必填]枚举值/分段
            synonyms,              # 同义词/别名
            remark,                # 备注
        ]

        # Readonly columns: 1(#), 2(字段名), 3(数据类型), 5(置信度), 7(必填), 8(当前注释)
        readonly_cols = {1, 2, 3, 5, 7, 8}

        # Confidence-based fill for confidence column
        conf_fill = high_fill if semantic_conf == "高" else (low_fill if semantic_conf == "低" else None)

        # Row-level completeness fill (applied to ALL cells as base)
        if completeness == "已完整":
            row_base_fill = high_fill
        elif completeness == "待补充":
            row_base_fill = low_fill
        else:
            row_base_fill = readonly_fill

        for ci, val in enumerate(values, 1):
            cell = ws.cell(row=row_idx, column=ci, value=val)
            cell.font = data_font
            cell.alignment = left_align if ci > 8 else center_align
            cell.border = thin_border

            if ci in readonly_cols:
                if ci == 5:
                    cell.fill = conf_fill if conf_fill else readonly_fill
                else:
                    cell.fill = readonly_fill
            elif ci in REQUIRED_FILL_COLS:
                # Required-fill columns: white background for user editing
                # (no fill override, keep default white)
                pass
            elif ci in (4, 6) and high_conf_review:
                cell.fill = high_fill
            elif ci == 12:
                # 备注: completeness-based fill
                cell.fill = row_base_fill
            else:
                # Other editable columns (语义类型, PII等级, 同义词/别名):
                # use row_base_fill to indicate completeness status
                cell.fill = row_base_fill


    # ---- Column widths ----
    # Use the wider of decision and field widths for overlapping columns
    all_widths = list(TABLE_DECISION_COL_WIDTHS)
    while len(all_widths) < len(FIELD_COL_WIDTHS):
        all_widths.append(0)
    for i, w in enumerate(FIELD_COL_WIDTHS):
        all_widths[i] = max(all_widths[i], w)

    for ci, width in enumerate(all_widths, 1):
        ws.column_dimensions[get_column_letter(ci)].width = width

    # ---- Freeze and filter ----
    ws.freeze_panes = f"A{data_start_row}"
    if fields:
        last_row = data_start_row + len(fields) - 1
        ws.auto_filter.ref = f"A{field_header_row}:{get_column_letter(len(FIELD_HEADERS))}{last_row}"

    # Clean all cell values to remove surrogate characters
    for row_cells in ws.iter_rows():
        for cell in row_cells:
            if cell.value and isinstance(cell.value, str):
                try:
                    cell.value = cell.value.encode('utf-8', 'surrogatepass').decode('utf-8', 'replace')
                except (UnicodeEncodeError, UnicodeDecodeError):
                    pass


# =============================================================================
# Merge with old Excel
# =============================================================================

def merge_with_old(new_data: dict, old_path: str) -> dict:
    """
    Merge new data with user-filled values from a previous Excel export.
    Reads old per-table sheets and transfers user-filled columns to new data.
    """
    if not HAS_OPENPYXL or not os.path.exists(old_path):
        print(f"[WARNING] 无法打开旧 Excel 进行合并: {old_path}", file=sys.stderr)
        return new_data

    try:
        wb = openpyxl.load_workbook(old_path)

        for table in new_data.get("tables", []):
            table_name = table.get("name", "")
            sheet_name = _safe_sheet_name(table_name)

            # Try to find the matching sheet
            if sheet_name not in wb.sheetnames:
                found = None
                for sn in wb.sheetnames:
                    if _safe_sheet_name(sn) == sheet_name:
                        found = sn
                        break
                if not found:
                    continue
                sheet_name = found

            ws = wb[sheet_name]

            # --- Extract table-level decisions (rows 3-6, 4 rows including source) ---
            old_decisions = {}
            for row in ws.iter_rows(min_row=3, max_row=6, values_only=True):
                if not row or not row[0]:
                    continue
                item = str(row[0]).strip()
                decision = str(row[3]).strip() if len(row) > 3 and row[3] else ""
                if item and decision:
                    old_decisions[item] = decision

            # Apply table-level decisions to table metadata
            if "域归属" in old_decisions:
                dec = old_decisions["域归属"]
                if _parse_decision(dec) and not dec.startswith("A)"):
                    table["domain"] = _parse_decision(dec) or table.get("domain", "")
            if "实体归属" in old_decisions:
                dec = old_decisions["实体归属"]
                if _parse_decision(dec) and not dec.startswith("A)"):
                    table["entity"] = _parse_decision(dec) or table.get("entity", "")

            # --- Extract field-level user fills ---
            # Locate the field header row
            field_header_row = None
            for row_idx in range(1, min(ws.max_row + 1, 15)):
                cell_val = ws.cell(row=row_idx, column=2).value
                if cell_val and "字段名" in str(cell_val):
                    field_header_row = row_idx
                    break

            if not field_header_row:
                continue

            # Read user-filled values keyed by field name
            old_field_fills = {}
            for row in ws.iter_rows(min_row=field_header_row + 1, values_only=True):
                if not row or len(row) < 2:
                    continue
                fn = str(row[1]).strip() if row[1] else ""
                if not fn:
                    continue
                fills = {}
                # Col 4 (0-based 3) = 语义类型
                if len(row) > 3 and row[3] and str(row[3]).strip():
                    fills["semantic_type"] = str(row[3]).strip()
                # Col 6 (0-based 5) = PII等级
                if len(row) > 5 and row[5] and str(row[5]).strip():
                    fills["pii"] = str(row[5]).strip()
                # Col 9 (0-based 8) = [必填]业务含义
                if len(row) > 8 and row[8] and str(row[8]).strip():
                    fills["business_meaning"] = str(row[8]).strip()
                # Col 10 (0-based 9) = [必填]枚举值/分段
                if len(row) > 9 and row[9] and str(row[9]).strip():
                    fills["enum_values"] = str(row[9]).strip()
                # Col 11 (0-based 10) = 同义词/别名
                if len(row) > 10 and row[10] and str(row[10]).strip():
                    fills["synonyms"] = str(row[10]).strip()
                if fills:
                    old_field_fills[fn] = fills

            # Apply to new data
            for field in table.get("fields", []):
                fn = field.get("name", "")
                if fn in old_field_fills:
                    fills = old_field_fills[fn]
                    for key in ("semantic_type", "pii", "business_meaning", "enum_values", "synonyms"):
                        if key in fills:
                            field[key] = fills[key]

        wb.close()
    except Exception as e:
        print(f"[WARNING] 合并旧 Excel 失败: {e}", file=sys.stderr)


    return new_data


def _parse_decision(decision: str) -> str | None:
    """
    Parse a user decision string (free text format).
    - "" or "确认" -> returns empty (user confirmed, no change)
    - "改为<value>" or starts with "改为" -> returns <value>
    - "不清楚" or "待定" -> returns None (user skipped)
    - any other text -> returns the text (user provided a new value)
    """
    if not decision:
        return ""  # empty = confirmed

    decision = decision.strip()

    if decision in ("确认", "同意", "OK", "ok"):
        return ""  # confirmed, no change

    if decision.startswith("改为"):
        val = decision[2:].strip()
        return val if val else None

    if decision in ("不清楚", "待定", "不确定", "待确认"):
        return None  # unclear, skip

    # Any other text: treat as the new value
    return decision


# =============================================================================
# CSV fallback
# =============================================================================

def export_csv(data: dict, output_dir: str, timestamp: str) -> list:
    """Fallback: export one CSV per table when openpyxl is unavailable."""
    import csv

    paths = []
    for table in data.get("tables", []):
        table_name = table.get("name", "unknown")
        safe_name = _safe_sheet_name(table_name).replace(" ", "_")
        csv_path = os.path.join(output_dir, f"{timestamp}-{safe_name}-字段语义.csv")

        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(FIELD_HEADERS)

            for fi, field in enumerate(table.get("fields", [])):
                semantic_type = field.get("semantic_type", "")
                semantic_conf = field.get("semantic_confidence", "低")
                pii = field.get("pii", "")
                pii_conf = field.get("pii_confidence", "低")

                writer.writerow([
                    fi + 1,
                    field.get("name", ""),
                    field.get("type", ""),
                    semantic_type,
                    semantic_conf,
                    pii,
                    field.get("required", ""),
                    field.get("comment", ""),
                    field.get("business_meaning", ""),
                    field.get("enum_values", "") or field.get("example", ""),
                    field.get("synonyms", ""),
                    field.get("remark", ""),
                ])

        paths.append(csv_path)

    # Also write a table-level decisions summary CSV
    decisions_path = os.path.join(output_dir, f"{timestamp}-表级决策.csv")
    with open(decisions_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["表名", "原始来源", "域归属", "实体归属", "表角色"])
        for table in data.get("tables", []):
            writer.writerow([
                table.get("name", ""),
                table.get("source", ""),
                table.get("domain", ""),
                table.get("entity", ""),
                table.get("role", ""),
            ])
    paths.append(decisions_path)

    print(
        "[WARNING] openpyxl 未安装，已导出 CSV 文件替代。安装 openpyxl: pip install openpyxl",
        file=sys.stderr,
    )
    for p in paths:
        print(f"CSV: {p}", file=sys.stderr)

    return paths


# =============================================================================
# Result JSON
# =============================================================================

def write_result_json(output_path: str, data: dict, timestamp_iso: str):
    """Write data/_result.json with generation metadata."""
    cwd = Path.cwd()
    result_path = cwd / "data" / "_result.json"

    total_fields = sum(len(t.get("fields", [])) for t in data.get("tables", []))
    total_tables = len(data.get("tables", []))

    result = {
        "status": "ok",
        "output": str(Path(output_path).absolute()),
        "sheets": total_tables,
        "rows": total_fields,
        "timestamp": timestamp_iso,
    }

    result_path.parent.mkdir(parents=True, exist_ok=True)
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    return result


# =============================================================================
# Normalize input (handle legacy dict-format tables)
# =============================================================================

def normalize_input(data: dict) -> dict:
    """
    Normalize input data to the standard list format.
    Supports legacy format where 'tables' is a dict keyed by table name.
    """
    tables = data.get("tables")
    if isinstance(tables, dict):
        # Legacy format: {"table_name": {...}}
        normalized = []
        for tname, tdata in tables.items():
            tdata["name"] = tdata.get("name", tname)
            # Normalize legacy field keys: field->name, data_type->type, current_comment->comment
            for f in tdata.get("fields", []):
                if "field" in f and "name" not in f:
                    f["name"] = f["field"]
                if "data_type" in f and "type" not in f:
                    f["type"] = f["data_type"]
                if "current_comment" in f and "comment" not in f:
                    f["comment"] = f["current_comment"]

                    f["type"] = f["data_type"]
            normalized.append(tdata)
        data["tables"] = normalized
    return data


# =============================================================================
# Main
# =============================================================================

def main():
    # Parse input: argv[1] or stdin
    if len(sys.argv) > 1:
        input_str = sys.argv[1]
    else:
        input_str = sys.stdin.read()

    try:
        data = json.loads(input_str)
    except json.JSONDecodeError as e:
        print(f"ERROR: 输入不是有效的 JSON: {e}", file=sys.stderr)
        sys.exit(1)

    # Normalize legacy input format
    data = normalize_input(data)

    # Validate
    try:
        validate_input(data)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)

    # Load inference rules and fill gaps
    rules = load_inference_rules()
    data = apply_inference_rules(data, rules)

    # Determine output paths
    cwd = Path.cwd()
    output_dir = cwd / "data" / "supplements"
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    timestamp_iso = datetime.now(timezone.utc).isoformat()

    # Merge with old Excel if specified
    merge_path = data.get("merge_with")
    if merge_path:
        if not Path(merge_path).is_absolute():
            merge_path = str(cwd / merge_path)
        data = merge_with_old(data, merge_path)

    if HAS_OPENPYXL:
        # Create workbook
        wb = create_workbook(data)
        output_path = output_dir / f"{timestamp}-待补充.xlsx"
        wb.save(str(output_path))

        # Stable alias: copy to latest-待补充.xlsx
        stable_path = output_dir / "latest-待补充.xlsx"
        try:
            shutil.copy2(str(output_path), str(stable_path))
        except OSError as e:
            print(f"[WARNING] 无法创建稳定别名 {stable_path}: {e}", file=sys.stderr)

        # Write _result.json
        write_result_json(str(output_path), data, timestamp_iso)

        # Output stable alias path to stdout
        print(str(stable_path.absolute()))
    else:
        # CSV fallback
        csv_paths = export_csv(data, str(output_dir), timestamp)
        primary = csv_paths[0] if csv_paths else ""
        if primary:
            write_result_json(primary, data, timestamp_iso)
        print(str(Path(primary).absolute()) if primary else "")


if __name__ == "__main__":
    main()
