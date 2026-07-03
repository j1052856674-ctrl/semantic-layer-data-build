from pydantic import BaseModel, Field
from typing import Optional, List, Generic, TypeVar

T = TypeVar("T")


class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int


class APIResponse(BaseModel, Generic[T]):
    code: str = "OK"
    data: Optional[T] = None
    message: Optional[str] = None