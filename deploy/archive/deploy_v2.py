#!/usr/bin/env python3
"""
语义层 SQL 生成项目 — 正式环境部署脚本（精简版 v2）

说明：
- 包含核心运行时（src/, config/, 根目录文件）
- 不包含 .claude/ 目录
- 将 Skill 定义单独放在 semantic-sql-generation-workflow/ 下（不嵌套在 .claude 中）
- 不包含 tests/、scripts/、docs/ 等开发和文档目录
"""

import shutil
import os
import sys


def deploy():
    src = r"E:\语义层数据搭建"
    dst = r"E:\semantic-sql-generation-prod"

    # Clean and recreate
    if os.path.exists(dst):
        print(f"Removing old: {dst}")
        shutil.rmtree(dst)
    os.makedirs(dst, exist_ok=True)

    # --- 1. 根目录入口文件 ---
    print("[1/4] Copying root files...")
    root_files = ["main.py", "requirements.txt", "pytest.ini", ".env.example"]
    for f in root_files:
        s = os.path.join(src, f)
        if os.path.exists(s):
            shutil.copy2(s, dst)
            print(f"  OK: {f}")

    # --- 2. src/ 源码 ---
    print("[2/4] Copying src/...")
    shutil.copytree(os.path.join(src, "src"), os.path.join(dst, "src"))
    print("  OK: src/")

    # --- 3. config/ 配置 ---
    print("[3/4] Copying config/...")
    shutil.copytree(os.path.join(src, "config"), os.path.join(dst, "config"))
    print("  OK: config/")

    # --- 4. Skill 定义（独立出来，不放在 .claude 下）---
    print("[4/4] Copying semantic-sql-generation-workflow/...")
    skill_src = os.path.join(src, ".claude", "skills", "semantic-sql-generation-workflow")
    skill_dst = os.path.join(dst, "semantic-sql-generation-workflow")
    if os.path.exists(skill_src):
        shutil.copytree(skill_src, skill_dst)
        print(f"  OK: semantic-sql-generation-workflow/")
    else:
        print(f"  SKIP: Source skill not found at {skill_src}")

    # --- 生成 README ---
    readme = """# Semantic SQL Generation Project

## Quick Start

```bash
python -m venv venv
venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env for production
python main.py
```

## Directory Structure

- `src/` — API source code (models, routers, services, middleware, utils)
- `config/` — YAML configuration (tables, rules, ontologies, metrics)
- `semantic-sql-generation-workflow/` — Latest Skill definition (independent)

## What's New

- Added relationships router for JOIN path discovery
- Expanded rules from 2 to 11
- Added ontologies and metrics
- FEEDBACK_DIR moved to runtime/feedback/

## API Endpoints (33 total)

| Router | Endpoints |
|--------|-----------|
| feedback | POST/GET/PUT/DELETE /feedback, /feedback/{id}, /feedback/cleanup, /feedback/{id}/archive |
| health | GET /health |
| metrics | POST/GET/PUT/DELETE /metrics, /metrics/{id} |
| ontologies | POST/GET/PUT/DELETE /ontologies, /ontologies/{id} |
| query | GET /query/search |
| relationships | GET /relationships/join-path, /ontologies/{id}/relationships |
| rules | POST/GET/PUT/DELETE /rules, /rules/{id} |
| sync | POST /sync/dry-run, /sync/preview |
| tables | POST/GET/PUT/DELETE /tables, /tables/{id} |
"""

    with open(os.path.join(dst, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme)
    print("  OK: README.md")

    # --- Summary ---
    total = sum(len(files) for _, _, files in os.walk(dst))
    print(f"\n{'='*50}")
    print(f"Done! Total files: {total}")
    print(f"Target: {dst}")
    print(f"{'='*50}")


if __name__ == "__main__":
    deploy()
