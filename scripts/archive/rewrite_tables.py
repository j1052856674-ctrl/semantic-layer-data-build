#!/usr/bin/env python3
"""
批量重写 YAML 表文件：从旧格式（中文文件名）到新格式（table.{domain}.{entity}.yml）。
"""
import os
import re
import yaml
from pathlib import Path
from datetime import datetime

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

        # 解析 aliases JSON 字符串
        aliases = []
        try:
            aliases = eval(aliases_str)
            if not isinstance(aliases, list):
                aliases = [aliases] if aliases else []
        except Exception:
            aliases = [aliases_str.strip('`"')] if aliases_str else []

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
    with open(yaml_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


# ──────────────────────── 构建新 YAML ────────────────────────
def build_new_yaml(old_data, mapping):
    """
    按目标格式重组 YAML 内容，返回 dict。
    """
    # aliases：第一个别名作为主中文名，其余作为 alias 对象
    aliases = mapping["aliases"]
    aliases_output = []
    if aliases:
        # 第一项直接作为字符串
        aliases_output.append(aliases[0])
        # 其余项转为 alias dict（如果有 weight 信息可加上，目前统一 weight=1.5）
        for alias in aliases[1:]:
            aliases_output.append({"alias": alias, "weight": 1.5})

    # physical_instances：根据 Hive / SR 表名构建
    # 注意：Hive 优先 role=primary，SR 为 secondary（示例如此；若原文件有 role 则保留）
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

    # fields：从旧 YAML 中原样保留
    fields = old_data.get("fields", [])

    new_data = {
        "logical_id": mapping["logical_id"],
        "logical_name": mapping["chinese_name"],
        "aliases": aliases_output,
        "physical_instances": physical_instances,
        "fields": fields,
        "version": old_data.get("version", "1.0.0"),
        "created_at": old_data.get("created_at", "2026-07-03T00:00:00Z"),
        "updated_at": old_data.get("updated_at", "2026-07-03T00:00:00Z"),
    }

    return new_data


# ──────────────────────── 自定义 YAML 序列化 ────────────────────────
class CustomDumper(yaml.SafeDumper):
    pass


def _str_representer(dumper, data):
    # 多行或含中文标点的字符串用 | 保留格式
    if '\n' in data or any(c in data for c in '：，。！？；""''（）【】'):
        return dumper.represent_scalar('tag:yaml.org,2002:str', data, style='|')
    # 纯数字/特殊字符串加引号
    if data in ('null', 'true', 'false', 'yes', 'no'):
        return dumper.represent_scalar('tag:yaml.org,2002:str', data, style='"')
    return dumper.represent_scalar('tag:yaml.org,2002:str', data)


CustomDumper.add_representer(str, _str_representer)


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

        # 构建新 YAML 数据
        new_data = build_new_yaml(old_data, mapping)

        # 写入新文件
        with open(new_path, "w", encoding="utf-8") as f:
            # 顶部注释
            f.write(f"# {new_path}\n\n")
            yaml.dump(new_data, f, Dumper=CustomDumper, default_flow_style=False,
                      allow_unicode=True, sort_keys=False)

        print(f"[OK] {chinese_name} -> {new_filename}")
        generated += 1

    print(f"\n[INFO] Generated {generated} new YAML files in {TABLES_DIR}")


if __name__ == "__main__":
    main()
