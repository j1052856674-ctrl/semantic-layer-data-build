#!/usr/bin/env python3
"""
sync_ontology_to_config.py
将 data/ontology/ 下的 Markdown 同步到 config/ontologies/ 和 config/states/
"""

import re
import yaml
from pathlib import Path
from datetime import datetime


def parse_md_file(filepath: Path) -> dict:
    """解析 Markdown 文件，提取结构化数据"""
    text = filepath.read_text(encoding="utf-8")
    lines = text.splitlines()

    result = {
        "id": None,
        "name": None,
        "type": None,
        "status": None,
        "subject": None,
        "description": "",
        "fields": [],
        "relations": [],
        "states": [],
        "key_fields": [],
        "tables": [],
        "metrics": [],
    }

    # 解析标题行：# Entity: Name 中文名
    title_match = re.search(r"^#\s*(?:Entity|State):\s*(\S+)\s*(.+)$", lines[0]) if lines else None
    if title_match:
        result["name"] = title_match.group(2).strip()

    # 解析 frontmatter（id, type, status, subject）
    for line in lines:
        if "id:" in line and "`" in line:
            id_match = re.search(r"`([^`]+)`", line)
            if id_match:
                result["id"] = id_match.group(1)
        elif "type:" in line and "`" in line:
            type_match = re.search(r"`([^`]+)`", line)
            if type_match:
                result["type"] = type_match.group(1)
        elif "status:" in line and "`" in line:
            status_match = re.search(r"`([^`]+)`", line)
            if status_match:
                result["status"] = status_match.group(1)
        elif "subject:" in line and "`" in line:
            subject_match = re.search(r"`([^`]+)`", line)
            if subject_match:
                result["subject"] = subject_match.group(1)

    # 解析定义部分
    in_definition = False
    for i, line in enumerate(lines):
        if "## 定义" in line or "## 说明" in line:
            in_definition = True
            continue
        if in_definition and line.startswith("## "):
            break
        if in_definition and line.strip() and not line.startswith("## "):
            result["description"] += line.strip() + "\n"

    result["description"] = result["description"].strip()

    # 解析表格中的字段
    for i, line in enumerate(lines):
        # 来源字段示例
        if "来源字段示例" in line:
            # 读取接下来的表格
            j = i + 1
            while j < len(lines) and not lines[j].startswith("## "):
                if "|" in lines[j] and "`" in lines[j]:
                    # 提取字段名
                    field_match = re.search(r"`(\w+)`", lines[j])
                    if field_match:
                        field_name = field_match.group(1)
                        if field_name not in ["字段", "语义", "说明"]:
                            result["fields"].append({
                                "name": field_name,
                                "type": "string",  # 默认值
                                "description": field_name
                            })
                j += 1

        # 关系
        if "## 关系" in line:
            j = i + 1
            while j < len(lines) and not lines[j].startswith("## "):
                if "|" in lines[j] and "`" in lines[j]:
                    parts = [p.strip() for p in lines[j].split("|")]
                    if len(parts) >= 4:
                        rel_name = parts[1].strip().replace("`", "")
                        rel_target = parts[2].strip().replace("`", "")
                        if rel_name and rel_target and rel_name not in ["关系", "目标节点", "说明"]:
                            result["relations"].append({
                                "name": rel_name,
                                "target": rel_target
                            })
                j += 1

        # 关键字段
        if "关键字段" in line:
            j = i + 1
            while j < len(lines) and not lines[j].startswith("## "):
                if "`" in lines[j]:
                    field_match = re.search(r"`(\w+)`", lines[j])
                    if field_match:
                        result["key_fields"].append(field_match.group(1))
                j += 1

        # 状态机 / 生命周期节点 - 只在特定标题下解析
        if "## 状态" in line or "## 生命周期节点" in line or "## 生命周期" in line:
        if "生命周期节点" in line or "状态" in line:
            j = i + 1
            while j < len(lines) and not lines[j].startswith("## "):
                if "|" in lines[j] and "`" in lines[j]:
                    parts = [p.strip() for p in lines[j].split("|")]
                    if len(parts) >= 3:
                        state_id = parts[1].strip().replace("`", "")
                        state_name = parts[2].strip().replace("`", "")
                        if state_id and state_name and state_id not in ["字段", "节点", "语义"]:
                            # 尝试转换为数字
                            try:
                                state_id = int(state_id)
                            except ValueError:
                                pass
                            result["states"].append({
                                "id": state_id,
                                "name": state_name
                            })
                j += 1

    return result


def sync_entities():
    """同步 entities"""
    entities_dir = Path("data/ontology/entities")
    config_dir = Path("config/ontologies")
    config_dir.mkdir(parents=True, exist_ok=True)

    print("=== 同步 Entities ===")
    for md_file in entities_dir.glob("*.md"):
        data = parse_md_file(md_file)
        if not data["id"]:
            print(f"  ⚠️ 跳过 {md_file.name} (缺少 id)")
            continue

        yaml_path = config_dir / f"{data['id']}.yml"
        with open(yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, sort_keys=False)
        print(f"  [OK] {md_file.name} -> {yaml_path.name}")


def sync_states():
    """同步 states"""
    states_dir = Path("data/ontology/states")
    config_dir = Path("config/ontologies")  # states 也放在 ontologies 目录
    config_dir.mkdir(parents=True, exist_ok=True)

    print("\n=== 同步 States ===")
    for md_file in states_dir.glob("*.md"):
        data = parse_md_file(md_file)
        if not data["id"]:
            print(f"  ⚠️ 跳过 {md_file.name} (缺少 id)")
            continue

        yaml_path = config_dir / f"{data['id']}.yml"
        with open(yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, sort_keys=False)
        print(f"  [OK] {md_file.name} -> {yaml_path.name}")


def main():
    sync_entities()
    sync_states()
    print("\n同步完成！")


if __name__ == "__main__":
    main()
