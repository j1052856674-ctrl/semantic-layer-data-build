from fastapi import APIRouter, Body
from src.services.sync_service import SyncService
from src.models.common import APIResponse

router = APIRouter()


def get_sync_service() -> SyncService:
    return SyncService()


@router.post("/sync/preview")
async def preview_sync(entity_ids: list[str] = Body(...)):
    sync_service = get_sync_service()
    result = sync_service.preview_sync(entity_ids)
    return APIResponse(data=result)


@router.post("/sync/dry-run")
async def dry_run_sync():
    sync_service = get_sync_service()
    result = sync_service.dry_run()
    return APIResponse(data=result)