from fastapi import APIRouter, Query, Depends
from typing import Optional
from datetime import datetime

from src.models.table import TableCreate, TableUpdate, Table
from src.models.common import APIResponse, PaginatedResponse
from src.services.config_service import ConfigService
from src.utils.errors import NotFoundError, ValidationError

router = APIRouter()


def get_config_service() -> ConfigService:
    return ConfigService()


@router.post("/tables", response_model=APIResponse[Table])
async def create_table(table: TableCreate, config_service: ConfigService = Depends(get_config_service)):
    table_id = table.id
    existing = config_service.load("table", table_id)
    if existing:
        raise ValidationError(f"Table {table_id} 已存在")

    data = table.model_dump()
    data["created_at"] = datetime.now().isoformat()
    data["updated_at"] = data["created_at"]

    config_service.save("table", table_id, data)
    return APIResponse(data=Table(**data))


@router.get("/tables", response_model=APIResponse[PaginatedResponse[Table]])
async def list_tables(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    config_service: ConfigService = Depends(get_config_service),
):
    tables = config_service.list_all("table")

    total = len(tables)
    start = (page - 1) * page_size
    end = start + page_size

    return APIResponse(
        data=PaginatedResponse(
            items=[Table(**t) for t in tables[start:end]],
            total=total,
            page=page,
            page_size=page_size,
        )
    )


@router.get("/tables/{table_id}", response_model=APIResponse[Table])
async def get_table(table_id: str, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("table", table_id)
    if not data:
        raise NotFoundError(f"Table {table_id} 不存在")
    return APIResponse(data=Table(**data))


@router.put("/tables/{table_id}", response_model=APIResponse[Table])
async def update_table(table_id: str, update: TableUpdate, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("table", table_id)
    if not data:
        raise NotFoundError(f"Table {table_id} 不存在")

    update_data = update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        data[field] = value
    data["updated_at"] = datetime.now().isoformat()

    config_service.save("table", table_id, data)
    return APIResponse(data=Table(**data))


@router.delete("/tables/{table_id}")
async def delete_table(table_id: str, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("table", table_id)
    if not data:
        raise NotFoundError(f"Table {table_id} 不存在")
    config_service.delete("table", table_id)
    return APIResponse(data={"message": "Table 已删除", "id": table_id})
