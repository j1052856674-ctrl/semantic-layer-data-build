import shutil
import os
import hashlib
from pathlib import Path
from datetime import datetime

def get_file_hash(path):
    """计算文件 MD5"""
    try:
        with open(path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()
    except:
        return None

def sync_prod_to_source():
    """
    将 prod 中更新的内容同步回源项目（E:\语义层数据搭建）
    同时保留两边的备份
    """
    src = r"E:\语义层数据搭建"
    prod = r"E:\semantic-sql-generation-prod"
    backup_dir = r"E:\语义层数据搭建\.sync-backup"

    os.makedirs(backup_dir, exist_ok=True)

    # 需要同步的文件列表（prod 更新 → 源项目）
    sync_files = [
        ".claude/skills/semantic-sql-generation-workflow/SKILL.md",
        ".claude/skills/semantic-sql-generation-workflow/workflow.md",
        ".claude/skills/semantic-sql-generation-workflow/references/api-contracts.md",
        ".claude/skills/semantic-sql-generation-workflow/references/file-contracts.md",
    ]

    print("=" * 60)
    print("  PROD -> 源项目 同步脚本")
    print("=" * 60)
    print(f"\n源项目: {src}")
    print(f"PROD:   {prod}")
    print(f"备份:   {backup_dir}")
    print()

    synced = []
    skipped = []
    errors = []

    for rel_path in sync_files:
        src_path = os.path.join(src, rel_path)
        prod_path = os.path.join(prod, rel_path)

        # 检查 prod 中是否存在
        if not os.path.exists(prod_path):
            print(f"[SKIP] {rel_path} -- prod 中不存在，跳过")
            skipped.append((rel_path, "prod 中不存在"))
            continue

        # 检查源项目中是否存在
        if not os.path.exists(src_path):
            # 源项目中不存在，直接复制
            os.makedirs(os.path.dirname(src_path), exist_ok=True)
            shutil.copy2(prod_path, src_path)
            print(f"[OK] {rel_path} -- 源项目中不存在，已创建")
            synced.append((rel_path, "新增"))
            continue

        # 比较内容
        src_hash = get_file_hash(src_path)
        prod_hash = get_file_hash(prod_path)

        if src_hash == prod_hash:
            print(f"[SAME] {rel_path} -- 内容相同，跳过")
            skipped.append((rel_path, "内容相同"))
            continue

        # 备份源项目旧版本
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(backup_dir, f"{rel_path.replace('/', '_').replace('\\\\', '_')}.{timestamp}.bak")
        shutil.copy2(src_path, backup_path)

        # 复制新版本
        shutil.copy2(prod_path, src_path)
        print(f"[OK] {rel_path} -- 已更新（旧版本备份到 {backup_path}）")
        synced.append((rel_path, "更新"))

    # 汇总
    print()
    print("=" * 60)
    print("  同步完成")
    print("=" * 60)
    print(f"\n已同步: {len(synced)} 个文件")
    for path, action in synced:
        print(f"  [{action}] {path}")
    if skipped:
        print(f"\n已跳过: {len(skipped)} 个文件")
        for path, reason in skipped:
            print(f"  [{reason}] {path}")
    if errors:
        print(f"\n错误: {len(errors)} 个")
        for path, error in errors:
            print(f"  {path}: {error}")

    print(f"\n备份目录: {backup_dir}")

if __name__ == "__main__":
    sync_prod_to_source()
