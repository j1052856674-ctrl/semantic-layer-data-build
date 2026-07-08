from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Generic, TypeVar

T = TypeVar("T")


class JoinCondition(BaseModel):
    """单条 JOIN 条件（字段比较）"""
    left_field: str          # 左表字段
    right_field: str         # 右表字段
    operator: str = "="      # 比较运算符


class JoinEdge(BaseModel):
    """JOIN 路径中的一跳（从一个实体到另一个实体）"""
    from_entity: str
    to_entity: str
    join_type: str
    conditions: List[JoinCondition]
    cardinality: str         # 1:1, 1:N, N:1, N:M


class JoinPath(BaseModel):
    """两个实体之间的完整 JOIN 路径"""
    hops: int
    edges: List[JoinEdge]


class UnsafeJoinPathError(BaseModel):
    """所有可用路径均包含 1:N 关联，会导致粒度膨胀"""
    type: str = "UnsafeJoinPathError"
    message: str
    paths: List[dict]        # 包含 from_entity, to_entity, cardinality, risk
    suggestion: str


class NoJoinPathFoundError(BaseModel):
    """两个实体之间不存在可用的 JOIN 路径"""
    type: str = "NoJoinPathFound"
    message: str


class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int

    model_config = ConfigDict(from_attributes=True)


class APIResponse(BaseModel, Generic[T]):
    code: str = "OK"
    data: Optional[T] = None
    message: Optional[str] = None
    meta: Optional[dict] = None

    model_config = ConfigDict(from_attributes=True)