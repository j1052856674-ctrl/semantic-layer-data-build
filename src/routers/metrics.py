from fastapi import APIRouter, Query, Depends
from typing import Optional
from datetime import datetime

from src.models.metric import MetricCreate, MetricUpdate, Metric
from src.models.common import APIResponse, PaginatedResponse
from src.services.config_service import ConfigService
from src.utils.errors import NotFoundError, ValidationError

router = APIRouter()


def get_config_service() -> ConfigService:
    return ConfigService()


@router.post("/metrics", response_model=APIResponse[Metric])
async def create_metric(metric: MetricCreate, config_service: ConfigService = Depends(get_config_service)):
    existing = config_service.load("metric", metric.id)
    if existing:
        raise ValidationError(f"Metric {metric.id} 已存在")

    data = metric.model_dump()
    data["created_at"] = datetime.now().isoformat()
    data["updated_at"] = data["created_at"]

    config_service.save("metric", metric.id, data)
    return APIResponse(data=Metric(**data))


@router.get("/metrics", response_model=APIResponse[PaginatedResponse[Metric]])
async def list_metrics(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    config_service: ConfigService = Depends(get_config_service),
):
    try:
        metrics = config_service.list_all("metric")

        total = len(metrics)
        start = (page - 1) * page_size
        end = start + page_size

        return APIResponse(
            data=PaginatedResponse(
                items=[Metric(**m) for m in metrics[start:end]],
                total=total,
                page=page,
                page_size=page_size,
            )
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise


@router.get("/metrics/{metric_id}", response_model=APIResponse[Metric])
async def get_metric(metric_id: str, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("metric", metric_id)
    if not data:
        raise NotFoundError(f"Metric {metric_id} 不存在")
    return APIResponse(data=Metric(**data))


@router.put("/metrics/{metric_id}", response_model=APIResponse[Metric])
async def update_metric(metric_id: str, update: MetricUpdate, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("metric", metric_id)
    if not data:
        raise NotFoundError(f"Metric {metric_id} 不存在")

    update_data = update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        data[field] = value
    data["updated_at"] = datetime.now()

    config_service.save("metric", metric_id, data)
    return APIResponse(data=Metric(**data))


@router.delete("/metrics/{metric_id}")
async def delete_metric(metric_id: str, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("metric", metric_id)
    if not data:
        raise NotFoundError(f"Metric {metric_id} 不存在")
    config_service.delete("metric", metric_id)
    return APIResponse(data={"message": "Metric 已删除", "id": metric_id})
