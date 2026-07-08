"""
语义层 SQL 生成项目 — 增量更新脚本 (Python 版)
说明: 只更新源码和配置，保留运行时数据（data/、.env、venv/ 等）
"""

import shutil
import os
import sys


def incremental_deploy(source_dir: str, target_dir: str):
    """增量更新：只更新源码和配置，保留运行时数据"""

    source_dir = os.path.abspath(source_dir)
    target_dir = os.path.abspath(target_dir)

    print("=" * 50)
    print("  语义层 SQL 生成项目 — 增量更新 (Python 版)")
    print("=" * 50)
    print()
    print(f"源目录: {source_dir}")
    print(f"目标目录: {target_dir}")
    print()

    # 检查目标目录是否存在
    if not os.path.exists(target_dir):
        print("❌ 目标目录不存在，请先执行首次部署 (do_deploy.py)")
        sys.exit(1)

    confirm = input("确认开始增量更新? (y/n): ")
    if confirm.lower() != "y":
        print("已取消更新。")
        sys.exit(0)

    print()
    print("开始增量更新...")
    print()

    # ===========================
    # 1. 复制根目录入口文件（覆盖）
    # ===========================
    print("[1/4] 更新根目录入口文件...")
    root_files = ["main.py", "requirements.txt", "pytest.ini"]
    for file in root_files:
        src = os.path.join(source_dir, file)
        if os.path.exists(src):
            shutil.copy2(src, target_dir)
            print(f"  ✓ {file}")
    print()

    # ===========================
    # 2. 更新 src/ 源码（删除旧版 → 复制新版）
    # ===========================
    print("[2/4] 更新 src/ 源码...")
    src_source = os.path.join(source_dir, "src")
    src_target = os.path.join(target_dir, "src")

    if os.path.exists(src_source):
        if os.path.exists(src_target):
            shutil.rmtree(src_target)
        shutil.copytree(src_source, src_target)
        count = sum(1 for _, _, files in os.walk(src_target) for _ in files)
        print(f"  ✓ src/ 更新完成 ({count} 个文件)")
    else:
        print("  ⚠ src/ 目录不存在于源目录")
    print()

    # ===========================
    # 3. 更新 config/ 配置（删除旧版 → 复制新版）
    # ===========================
    print("[3/4] 更新 config/ 配置...")
    config_source = os.path.join(source_dir, "config")
    config_target = os.path.join(target_dir, "config")

    if os.path.exists(config_source):
        if os.path.exists(config_target):
            shutil.rmtree(config_target)
        shutil.copytree(config_source, config_target)
        count = sum(1 for _, _, files in os.walk(config_target) for _ in files)
        print(f"  ✓ config/ 更新完成 ({count} 个文件)")
    else:
        print("  ⚠ config/ 目录不存在于源目录")
    print()

    # ===========================
    # 4. 更新 Skill 定义（删除旧版 → 复制新版）
    # ===========================
    print("[4/4] 更新 Skill 定义...")
    skill_source = os.path.join(source_dir, ".claude", "skills", "semantic-sql-generation-workflow")
    skill_target = os.path.join(target_dir, ".claude", "skills", "semantic-sql-generation-workflow")

    if os.path.exists(skill_source):
        if os.path.exists(skill_target):
            shutil.rmtree(skill_target)
        os.makedirs(os.path.dirname(skill_target), exist_ok=True)
        shutil.copytree(skill_source, skill_target)
        count = sum(1 for _, _, files in os.walk(skill_target) for _ in files)
        print(f"  ✓ Skill 更新完成 ({count} 个文件)")
    else:
        print("  ⚠ Skill 目录不存在于源目录")
    print()

    # ===========================
    # 5. 保留的数据（不碰）
    # ===========================
    print("保留的数据（未改动）:")
    print("  ℹ data/     — 运行时数据、SQLite 缓存")
    print("  ℹ .env      — 生产环境配置")
    print("  ℹ venv/     — 虚拟环境（如果在项目内）")
    print("  ℹ logs/     — 日志文件")
    print("  ℹ README.md — 部署说明")
    print()

    # 统计结果
    total_files = sum(len(files) for _, _, files in os.walk(target_dir))
    print("=" * 50)
    print("  增量更新完成!")
    print("=" * 50)
    print()
    print(f"目标目录: {target_dir}")
    print(f"文件总数: {total_files}")
    print()
    print("下一步:")
    print("  1. 如需更新依赖: pip install -r requirements.txt")
    print("  2. 重启服务: python main.py")
    print()


if __name__ == "__main__":
    # 默认从当前目录更新到 E:\\semantic-sql-generation-prod
    source = "."
    target = r"E:\semantic-sql-generation-prod"

    # 支持命令行参数
    if len(sys.argv) >= 2:
        source = sys.argv[1]
    if len(sys.argv) >= 3:
        target = sys.argv[2]

    incremental_deploy(source, target)
