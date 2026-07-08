"""Relationships 路由 — JOIN 路径发现与实体关联查询

端点：
- GET /relationships/join-path       — BFS 查找两个实体间的 JOIN 路径
- GET /ontologies/{ontology_id}/relationships — 获取实体的关联关系列表

设计依据：docs/join-implementation-plan-v5.2.md 第 5 节
"""

from fastapi import APIRouter, Query, Depends
from typing import Union

from src.models.common import (
    APIResponse,
    JoinPath,
    UnsafeJoinPathError,
    NoJoinPathFoundError,
)
from src.models.ontology import Relationship
from src.services.config_service import ConfigService
from src.services.relationship_service import RelationshipService
from src.utils.errors import NotFoundError, ValidationError

router = APIRouter()


# ---------------------------------------------------------------------------
# 依赖注入
# ---------------------------------------------------------------------------

def get_config_service() -> ConfigService:
    return ConfigService()


def get_relationship_service(
    config_service: ConfigService = Depends(get_config_service),
) -> RelationshipService:
    return RelationshipService(config_service)


# ---------------------------------------------------------------------------
# GET /relationships/join-path
# ---------------------------------------------------------------------------

@router.get(
    "/relationships/join-path",
    summary="查找两个实体间的 JOIN 路径",
)
async def find_join_path(
    from_entity: str = Query(..., alias="from", description="起始实体 ID"),
    to_entity: str = Query(..., alias="to", description="目标实体 ID"),
    max_hops: int = Query(3, ge=1, le=10, description="最大跳数"),
    allow_grain_expansion: bool = Query(
        False, description="是否允许 1:N 导致的粒度膨胀"
    ),
    relationship_service: RelationshipService = Depends(
        get_relationship_service
    ),
):
    """BFS 查找两个实体间的 JOIN 路径

    三种响应：
    1. 安全路径 → 200 + APIResponse[JoinPath]
    2. UnsafeJoinPathError → 422 + error 响应（含 type/message/paths/suggestion）
    3. NoJoinPathFoundError → 404 + error 响应（含 type/message）
    """
    result = relationship_service.find_join_path(
        from_entity=from_entity,
        to_entity=to_entity,
        max_hops=max_hops,
        allow_grain_expansion=allow_grain_expansion,
    )

    # 安全路径 → 200
    if isinstance(result, JoinPath):
        return APIResponse(data=result)

    # UnsafeJoinPathError → 422（粒度膨胀风险，客户端可据此决策）
    if isinstance(result, UnsafeJoinPathError):
        raise ValidationError(
            message=result.message,
            details={
                "type": result.type,
                "message": result.message,
                "paths": result.paths,
                "suggestion": result.suggestion,
            },
        )

    # NoJoinPathFoundError → 404
    if isinstance(result, NoJoinPathFoundError):
        raise NotFoundError(
            message=result.message,
            details={
                "type": result.type,
                "message": result.message,
            },
        )

    # 兜底（不应到达）
    raise NotFoundError(
        message=f"实体 {from_entity} 与 {to_entity} 之间不存在可用的 JOIN 路径。"
    )


# ---------------------------------------------------------------------------
# GET /ontologies/{ontology_id}/relationships
# ---------------------------------------------------------------------------

@router.get(
    "/ontologies/{ontology_id}/relationships",
    summary="获取实体的关联关系列表",
)
async def get_ontology_relationships(
    ontology_id: str,
    config_service: ConfigService = Depends(get_config_service),
):
    """获取指定实体的关联关系列表

    返回 ontology YAML 中定义的 relationships 字段。
    如果 ontology 不存在 → 404
    如果 ontology 没有 relationships → 200 + data=null
    """
    # 先检查 ontology 是否存在
    ont_data = config_service.load("ontology", ontology_id)
    if ont_data is None:
        raise NotFoundError(f"Ontology {ontology_id} 不存在")

    relationships = config_service.get_ontology_relationships(ontology_id)

    if relationships is None:
        return APIResponse(data=None, message="该实体未定义关联关系")

    return APIResponse(
        data=[r.model_dump() for r in relationships],
    )
