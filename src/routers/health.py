from fastapi import APIRouter
from datetime import datetime
from src.models.common import APIResponse
from src.config import SQLITE_PATH
from src.services.config_service import ConfigService

router = APIRouter()


@router.get("/health")
async def health_check():
    """健康检查端点"""
    sqlite_mtime = None
    if SQLITE_PATH.exists():
        sqlite_mtime = datetime.fromtimestamp(
            SQLITE_PATH.stat().st_mtime
        ).isoformat()

    # 统计各实体数量
    config_service = ConfigService()
    try:
        rule_count = len(config_service.list_all("rule"))
        ontology_count = len(config_service.list_all("ontology"))
        table_count = len(config_service.list_all("table"))
        metric_count = len(config_service.list_all("metric"))
    except Exception:
        rule_count = ontology_count = table_count = metric_count = 0

    # 计算暂存区文件数
    from src.config import STAGING_DIR
    staging_files_count = 0
    if STAGING_DIR.exists():
        staging_files_count = len([f for f in STAGING_DIR.iterdir() if f.is_file()])

    return APIResponse(
        data={
            "status": "healthy",
            "sqlite_last_update_time": sqlite_mtime,
            "sync_status": "synced",
            "pending_sync_count": staging_files_count,
            "version": "4.1.0",
            "metrics": {
                "entity_counts": {
                    "rules": rule_count,
                    "ontologies": ontology_count,
                    "tables": table_count,
                    "metrics": metric_count,
                },
                "cache_hit_rate": None,
                "sync_duration_ms": None,
                "staging_files_count": staging_files_count,
            },
        }
    )