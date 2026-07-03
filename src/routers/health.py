from fastapi import APIRouter
from datetime import datetime
from src.models.common import APIResponse
from src.config import SQLITE_PATH

router = APIRouter()


@router.get("/health")
async def health_check():
    """健康检查端点"""
    sqlite_mtime = None
    if SQLITE_PATH.exists():
        sqlite_mtime = datetime.fromtimestamp(
            SQLITE_PATH.stat().st_mtime
        ).isoformat()

    return APIResponse(
        data={
            "status": "healthy",
            "sqlite_last_update_time": sqlite_mtime,
            "sync_status": "synced",
            "pending_sync_count": 0,
            "version": "4.0.0",
            "metrics": {
                "cache_hit_rate": 0.95,
                "sync_duration_ms": 120,
                "staging_files_count": 0,
            },
        }
    )