from fastapi import APIRouter, Query, Depends
from typing import Optional
from datetime import datetime

from src.models.rule import RuleCreate, RuleUpdate, Rule
from src.models.common import APIResponse, PaginatedResponse
from src.services.config_service import ConfigService
from src.utils.errors import NotFoundError, ValidationError

router = APIRouter()


def get_config_service() -> ConfigService:
    """获取 ConfigService 实例（便于测试时通过 dependency_overrides 注入）"""
    return ConfigService()


@router.post("/rules", response_model=APIResponse[Rule])
async def create_rule(rule: RuleCreate, config_service: ConfigService = Depends(get_config_service)):
    existing = config_service.load("rule", rule.id)
    if existing:
        raise ValidationError(f"规则 {rule.id} 已存在")

    data = rule.model_dump()
    data["created_at"] = datetime.now().isoformat()
    data["updated_at"] = data["created_at"]
    data["updated_by"] = "system"
    data["version"] = "1.0.0"

    config_service.save("rule", rule.id, data)
    return APIResponse(data=Rule(**data))


@router.get("/rules", response_model=APIResponse[PaginatedResponse[Rule]])
async def list_rules(
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    config_service: ConfigService = Depends(get_config_service),
):
    rules = config_service.list_all("rule")
    if status:
        rules = [r for r in rules if r.get("status") == status]

    total = len(rules)
    start = (page - 1) * page_size
    end = start + page_size

    return APIResponse(
        data=PaginatedResponse(
            items=[Rule(**r) for r in rules[start:end]],
            total=total,
            page=page,
            page_size=page_size,
        )
    )


@router.get("/rules/{rule_id}", response_model=APIResponse[Rule])
async def get_rule(rule_id: str, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("rule", rule_id)
    if not data:
        raise NotFoundError(f"规则 {rule_id} 不存在")
    return APIResponse(data=Rule(**data))


@router.put("/rules/{rule_id}", response_model=APIResponse[Rule])
async def update_rule(rule_id: str, update: RuleUpdate, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("rule", rule_id)
    if not data:
        raise NotFoundError(f"规则 {rule_id} 不存在")
    if data["status"] != "draft":
        raise ValidationError("仅 draft 状态可编辑")

    update_data = update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        data[field] = value
    data["updated_at"] = datetime.now().isoformat()

    config_service.save("rule", rule_id, data)
    return APIResponse(data=Rule(**data))


@router.delete("/rules/{rule_id}")
async def delete_rule(rule_id: str, config_service: ConfigService = Depends(get_config_service)):
    data = config_service.load("rule", rule_id)
    if not data:
        raise NotFoundError(f"规则 {rule_id} 不存在")
    config_service.delete("rule", rule_id)
    return APIResponse(data={"message": "规则已删除", "id": rule_id})