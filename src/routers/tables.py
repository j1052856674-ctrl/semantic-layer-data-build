from fastapi import APIRouter, Query, Depends
from typing import Optional
from datetime import datetime

from src.models.table import TableCreate, TableUpdate, TableConfig
from src.models.common import APIResponse, PaginatedResponse
from src.services.config_service import ConfigService
from src.utils.errors import NotFoundError, ValidationError

router = APIRouter()


def get_config_service() -> ConfigService:
    return ConfigService()


@router.post("/tables", response_model=APIResponse[TableConfig])
async def create_table(table: TableCreate, config_service: ConfigService = Depends(get_config_service)):
    existing = config_service.load("table", table.name)
    if existing:
        raise ValidationError(f"Table {table.name} 已存在")

    data = table.model_dump()
    data["created_at"] = datetime.now()
    data["updated_at"] = data["created_at"]

    config_service.save("table", table.name, data)
    return APIResponse(data=TableConfig(**data))


@router.get("/tables", response_model=APIResponse[PaginatedResponse[TableConfig]])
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
            items=[TableConfig(**t) for t in tables[start:end]],
            total=total,
            page=page,
            page_size=page_size,
        )
    )


@router.get("/tables/{table_name}", response_model=APIResponse[TableConfig])
async def get_table(table_name: str, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("table", table_name)
    if not data:
        raise NotFoundError(f"Table {table_name} 不存在")
    return APIResponse(data=TableConfig(**data))


@router.put("/tables/{table_name}", response_model=APIResponse[TableConfig])
async def update_table(table_name: str, update: TableUpdate, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("table", table_name)
    if not data:
        raise NotFoundError(f"Table {table_name} 不存在")

    update_data = update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        data[field] = value
    data["updated_at"] = datetime.now()

    config_service.save("table", table_name, data)
    return APIResponse(data=TableConfig(**data))


@router.delete("/tables/{table_name}")
async def delete_table(table_name: str, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("table", table_name)
    if not data:
        raise NotFoundError(f"Table {table_name} 不存在")
    config_service.delete("table", table_name)
    return APIResponse(data={"message": "Table 已删除", "name": table_name})
