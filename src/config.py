import os
from pathlib import Path

# 数据根目录
DATA_ROOT = Path(os.getenv("DATA_ROOT", "data"))

# 各配置目录
RULES_DIR = Path(os.getenv("RULES_DIR", DATA_ROOT / "rules"))
ONTOLOGIES_DIR = Path(os.getenv("ONTOLOGIES_DIR", DATA_ROOT / "ontologies"))
TABLES_DIR = Path(os.getenv("TABLES_DIR", DATA_ROOT / "tables"))
METRICS_DIR = Path(os.getenv("METRICS_DIR", DATA_ROOT / "metrics"))

# 缓存与暂存
SQLITE_PATH = Path(os.getenv("SQLITE_PATH", DATA_ROOT / "cache" / "config_cache.db"))
STAGING_DIR = Path(os.getenv("STAGING_DIR", DATA_ROOT / "staging"))

# 日志
AUDIT_LOG_PATH = Path(os.getenv("AUDIT_LOG_PATH", DATA_ROOT / "logs" / "audit.log"))
ALERT_LOG_PATH = Path(os.getenv("ALERT_LOG_PATH", DATA_ROOT / "logs" / "alert.log"))

# Git
GIT_REPO_PATH = Path(os.getenv("GIT_REPO_PATH", DATA_ROOT / "config-repo"))
GIT_AUTO_PUSH = os.getenv("GIT_AUTO_PUSH", "true").lower() == "true"
GIT_USER_NAME = os.getenv("GIT_USER_NAME", "ConfigBot")
GIT_USER_EMAIL = os.getenv("GIT_USER_EMAIL", "bot@example.com")

# 确保目录存在
def ensure_dirs():
    for path in [RULES_DIR, ONTOLOGIES_DIR, TABLES_DIR, METRICS_DIR,
                  DATA_ROOT / "cache", STAGING_DIR, DATA_ROOT / "logs"]:
        path.mkdir(parents=True, exist_ok=True)