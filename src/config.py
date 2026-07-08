import os
from pathlib import Path

# 项目根目录（src/config.py → 项目根目录）
PROJECT_ROOT = Path(__file__).parent.parent.resolve()

# ============================================================================
# 三大根目录（方案 A：data / config / runtime 物理隔离）
# ============================================================================
DATA    = PROJECT_ROOT / "data"      # 业务语义资产（人工维护，只读）
CONFIG  = PROJECT_ROOT / "config"   # YAML API 配置（API 读写）
RUNTIME = PROJECT_ROOT / "runtime"  # 运行时临时数据（可丢弃）

# ============================================================================
# YAML API 配置目录
# ============================================================================
RULES_DIR       = CONFIG / "rules"
ONTOLOGIES_DIR  = CONFIG / "ontologies"
TABLES_DIR      = CONFIG / "tables"
METRICS_DIR     = CONFIG / "metrics"

# ============================================================================
# 运行时目录
# ============================================================================
CACHE_DIR   = RUNTIME / "cache"
LOGS_DIR    = RUNTIME / "logs"
STAGING_DIR = RUNTIME / "staging"
FEEDBACK_DIR = RUNTIME / "feedback"

# ============================================================================
# 具体文件路径
# ============================================================================
SQLITE_PATH     = CACHE_DIR / "config_cache.db"
AUDIT_LOG_PATH  = LOGS_DIR / "audit.log"
ALERT_LOG_PATH  = LOGS_DIR / "alert.log"

# ============================================================================
# Git 配置
# ============================================================================
GIT_REPO_PATH = CONFIG / "config-repo"
GIT_AUTO_PUSH = os.getenv("GIT_AUTO_PUSH", "true").lower() == "true"
GIT_USER_NAME = os.getenv("GIT_USER_NAME", "ConfigBot")
GIT_USER_EMAIL = os.getenv("GIT_USER_EMAIL", "bot@example.com")

# ============================================================================
# 确保目录存在（服务启动时调用）
# ============================================================================
def ensure_dirs():
    """确保所有必需的运行时目录存在。"""
    for path in [RULES_DIR, ONTOLOGIES_DIR, TABLES_DIR, METRICS_DIR,
                  CACHE_DIR, LOGS_DIR, STAGING_DIR, GIT_REPO_PATH,
                  FEEDBACK_DIR]:
        path.mkdir(parents=True, exist_ok=True)


# ============================================================================
# 向后兼容：保留旧的环境变量读取方式
# ============================================================================
if __name__ == "__main__":
    import json
    print(json.dumps({
        "PROJECT_ROOT": str(PROJECT_ROOT),
        "DATA": str(DATA),
        "CONFIG": str(CONFIG),
        "RUNTIME": str(RUNTIME),
        "RULES_DIR": str(RULES_DIR),
        "ONTOLOGIES_DIR": str(ONTOLOGIES_DIR),
        "TABLES_DIR": str(TABLES_DIR),
        "METRICS_DIR": str(METRICS_DIR),
        "CACHE_DIR": str(CACHE_DIR),
        "LOGS_DIR": str(LOGS_DIR),
        "STAGING_DIR": str(STAGING_DIR),
    }, indent=2, ensure_ascii=False))
