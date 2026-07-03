from fastapi import APIRouter, Query as QueryParam, Depends
from typing import Optional

from src.models.common import APIResponse, PaginatedResponse
from src.services.config_service import ConfigService

router = APIRouter()


def get_config_service() -> ConfigService:
    return ConfigService()


@router.get("/search")
async def search_entities(
    q: Optional[str] = QueryParam(None, description="搜索关键词"),
    entity_type: Optional[str] = QueryParam(None, description="实体类型: rule/ontology/table/metric"),
    page: int = QueryParam(1, ge=1),
    page_size: int = QueryParam(20, ge=1, le=100),
    config_service: ConfigService = Depends(get_config_service),
):
    """跨实体搜索"""
    results = []
    types = [entity_type] if entity_type else ["rule", "ontology", "table", "metric"]

    for etype in types:
        entities = config_service.list_all(etype)
        for entity in entities:
            if q is None or q.lower() in str(entity).lower():
                results.append({
                    "type": etype,
                    "id": entity.get("id") or entity.get("name"),
                    "data": entity,
                })

    total = len(results)
    start = (page - 1) * page_size
    end = start + page_size

    return APIResponse(
        data=PaginatedResponse(
            items=results[start:end],
            total=total,
            page=page,
            page_size=page_size,
        )
    )
