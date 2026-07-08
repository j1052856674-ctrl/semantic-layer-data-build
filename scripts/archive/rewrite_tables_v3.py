#!/usr/bin/env python3
"""
批量重写 YAML 表文件：从旧格式（中文文件名）到新格式（table.{domain}.{entity}.yml）。
"""
import re
from pathlib import Path

# ──────────────────────── 配置 ────────────────────────
BASE_DIR = Path(r"E:\语义层数据搭建")
TABLES_DIR = BASE_DIR / "data" / "tables"
MAPPING_FILE = BASE_DIR / "docs" / "naming-mapping.md"

# ──────────────────────── 解析 naming-mapping.md ────────────────────────
def parse_naming_mapping(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    tables = []
    # 匹配 Markdown 表格数据行（跳过表头和分隔行）
    # 格式: | 中文名 | domain | entity | logical_id | aliases | Hive | SR |
    pattern = re.compile(
        r"\|\s*([^|]+?)\s*\|"         # 中文名
        r"\s*([^|]+?)\s*\|"            # domain
        r"\s*([^|]+?)\s*\|"            # entity
        r"\s*([^|]+?)\s*\|"            # logical_id
        r"\s*([^|]+?)\s*\|"            # aliases
        r"\s*([^|]+?)\s*\|"            # Hive 物理表名
        r"\s*([^|]+?)\s*\|",            # SR 物理表名
        re.MULTILINE
    )

    for match in pattern.finditer(content):
        chinese_name = match.group(1).strip()
        # 跳过表头行和分隔行
        if chinese_name in ("中文名", "--------", ""):
            continue

        domain = match.group(2).strip()
        entity = match.group(3).strip()
        logical_id = match.group(4).strip()
        aliases_str = match.group(5).strip()
        hive_table = match.group(6).strip()
        sr_table = match.group(7).strip()

        # 解析 aliases JSON 字符串（去除 Markdown 反引号后 eval）
        aliases_str = aliases_str.strip("`'")
        aliases = []
        try:
            aliases = eval(aliases_str)
            if not isinstance(aliases, list):
                aliases = [aliases] if aliases else []
        except Exception:
            aliases = [aliases_str] if aliases_str else []

        tables.append({
            "chinese_name": chinese_name,
            "domain": domain,
            "entity": entity,
            "logical_id": logical_id,
            "aliases": aliases,
            "hive_table": hive_table,
            "sr_table": sr_table,
        })

    return tables


# ──────────────────────── 读取旧 YAML ────────────────────────
def read_old_yaml(yaml_path):
    import yaml
    with open(yaml_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def yaml_escape(value):
    """对 YAML 字符串值进行简单转义/引号处理"""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if not isinstance(value, str):
        value = str(value)
    # 如果包含 YAML 特殊字符，则加引号
    if any(c in value for c in ('"', ":", "'", "\n", "#", ">", "|")):
        # 双引号内需要转义双引号和反斜杠
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return value


# ──────────────────────── 自定义 YAML 序列化 ────────────────────────
def dump_yaml_custom(data, filepath):
    """
    手动构造目标格式的 YAML 字符串，避免 PyYAML 对 aliases 等结构的默认行为。
    """
    lines = []
    lines.append(f"# {filepath}\n")
    lines.append(f"logical_id: {data['logical_id']}")
    lines.append(f"logical_name: {data['logical_name']}")

    # aliases
    lines.append("aliases:")
    for alias in data["aliases"]:
        if isinstance(alias, str):
            lines.append(f"  - {alias}")
        elif isinstance(alias, dict):
            # alias: xxx
            # weight: 1.5
            first = True
            for k, v in alias.items():
                if first:
                    lines.append(f"  - {k}: {v}")
                    first = False
                else:
                    lines.append(f"    {k}: {v}")

    # physical_instances
    lines.append("physical_instances:")
    for inst in data["physical_instances"]:
        lines.append(f"  - physical_name: {inst['physical_name']}")
        lines.append(f"    engine: {inst['engine']}")
        lines.append(f"    database: {inst['database']}")
        pf = inst['partition_field']
        lines.append(f"    partition_field: {yaml_escape(pf)}")
        lines.append(f"    role: {inst['role']}")

    # fields
    lines.append("fields:")
    for field in data["fields"]:
        lines.append(f"  - name: {field['name']}")
        lines.append(f"    type: {field['type']}")
        lines.append(f"    semantic_type: {field['semantic_type']}")
        lines.append(f"    pii_level: {field['pii_level']}")
        desc = field.get('description', '')
        if desc is None:
            desc = ''
        # 对 description 进行 YAML 值转义
        lines.append(f"    description: {yaml_escape(desc)}")

    # metadata
    lines.append(f"version: \"{data['version']}\"")
    lines.append(f"created_at: \"{data['created_at']}\"")
    lines.append(f"updated_at: \"{data['updated_at']}\"")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


# ──────────────────────── 主流程 ────────────────────────
def main():
    mappings = parse_naming_mapping(MAPPING_FILE)
    print(f"[INFO] Parsed {len(mappings)} table mappings from naming-mapping.md")

    generated = 0
    for mapping in mappings:
        chinese_name = mapping["chinese_name"]
        old_path = TABLES_DIR / f"{chinese_name}.yml"
        new_filename = f"table.{mapping['domain']}.{mapping['entity']}.yml"
        new_path = TABLES_DIR / new_filename

        if not old_path.exists():
            print(f"[WARN] Old YAML not found: {old_path}")
            continue

        # 读取旧 YAML
        old_data = read_old_yaml(old_path)

        # 构建 aliases：第一项直接字符串，其余转为 alias dict
        aliases = []
        if mapping["aliases"]:
            aliases.append(mapping["aliases"][0])
            for alias in mapping["aliases"][1:]:
                aliases.append({"alias": alias, "weight": 1.5})

        # physical_instances：根据 Hive / SR 表名构建
        physical_instances = []
        if mapping["hive_table"]:
            physical_instances.append({
                "physical_name": mapping["hive_table"],
                "engine": "hive",
                "database": mapping["hive_table"].split(".")[0],
                "partition_field": None,
                "role": "primary"
            })
        if mapping["sr_table"]:
            physical_instances.append({
                "physical_name": mapping["sr_table"],
                "engine": "starrocks",
                "database": mapping["sr_table"].split(".")[0],
                "partition_field": None,
                "role": "secondary"
            })

        new_data = {
            "logical_id": mapping["logical_id"],
            "logical_name": mapping["chinese_name"],
            "aliases": aliases,
            "physical_instances": physical_instances,
            "fields": old_data.get("fields", []),
            "version": old_data.get("version", "1.0.0"),
            "created_at": old_data.get("created_at", "2026-07-03T00:00:00Z"),
            "updated_at": old_data.get("updated_at", "2026-07-03T00:00:00Z"),
        }

        dump_yaml_custom(new_data, str(new_path))
        print(f"[OK] {chinese_name} -> {new_filename}")
        generated += 1

    print(f"\n[INFO] Generated {generated} new YAML files in {TABLES_DIR}")


if __name__ == "__main__":
    main()
