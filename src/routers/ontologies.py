from fastapi import APIRouter, Query, Depends
from typing import Optional
from datetime import datetime

from src.models.ontology import OntologyCreate, OntologyUpdate, Ontology
from src.models.common import APIResponse, PaginatedResponse
from src.services.config_service import ConfigService
from src.utils.errors import NotFoundError, ValidationError

router = APIRouter()


def get_config_service() -> ConfigService:
    return ConfigService()


@router.post("/ontologies", response_model=APIResponse[Ontology])
async def create_ontology(ontology: OntologyCreate, config_service: ConfigService = Depends(get_config_service)):
    existing = config_service.load("ontology", ontology.id)
    if existing:
        raise ValidationError(f"Ontology {ontology.id} 已存在")

    data = ontology.model_dump()
    data["status"] = "active"
    data["created_at"] = datetime.now().isoformat()
    data["updated_at"] = data["created_at"]

    config_service.save("ontology", ontology.id, data)
    return APIResponse(data=Ontology(**data))


@router.get("/ontologies", response_model=APIResponse[PaginatedResponse[Ontology]])
async def list_ontologies(
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    config_service: ConfigService = Depends(get_config_service),
):
    ontologies = config_service.list_all("ontology")
    if status:
        ontologies = [o for o in ontologies if o.get("status") == status]

    total = len(ontologies)
    start = (page - 1) * page_size
    end = start + page_size

    return APIResponse(
        data=PaginatedResponse(
            items=[Ontology(**o) for o in ontologies[start:end]],
            total=total,
            page=page,
            page_size=page_size,
        )
    )


@router.get("/ontologies/{ontology_id}", response_model=APIResponse[Ontology])
async def get_ontology(ontology_id: str, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("ontology", ontology_id)
    if not data:
        raise NotFoundError(f"Ontology {ontology_id} 不存在")
    return APIResponse(data=Ontology(**data))


@router.put("/ontologies/{ontology_id}", response_model=APIResponse[Ontology])
async def update_ontology(ontology_id: str, update: OntologyUpdate, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("ontology", ontology_id)
    if not data:
        raise NotFoundError(f"Ontology {ontology_id} 不存在")

    update_data = update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        data[field] = value
    data["updated_at"] = datetime.now()

    config_service.save("ontology", ontology_id, data)
    return APIResponse(data=Ontology(**data))


@router.delete("/ontologies/{ontology_id}")
async def delete_ontology(ontology_id: str, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("ontology", ontology_id)
    if not data:
        raise NotFoundError(f"Ontology {ontology_id} 不存在")
    config_service.delete("ontology", ontology_id)
    return APIResponse(data={"message": "Ontology 已删除", "id": ontology_id})
