from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List


class RelationshipCondition(BaseModel):
    """JOIN 条件中的单条字段比较"""
    left_field: str          # 左表字段（如 fuid）
    right_field: str         # 右表字段（如 fuid）
    operator: str = "="      # 比较运算符


class RelationshipPath(BaseModel):
    """实体间的一条 JOIN 路径"""
    id: str                  # 路径唯一标识
    from_table: str          # 起始表 ID
    to_table: str            # 目标表 ID
    conditions: List[RelationshipCondition]
    join_type: str = "LEFT JOIN"
    cardinality: str         # 1:1, 1:N, N:1, N:M
    priority: int = 1        # 路径优先级（同一起止点多路径时）
    description: Optional[str] = None


class Relationship(BaseModel):
    """实体间的关系定义"""
    target: str              # 目标实体 ID（如 ont.entity.user）
    relation_type: str       # 关系类型（如 placed_by, has_state）
    paths: List[RelationshipPath]


class OntologyState(BaseModel):
    id: int
    name: str


class OntologyField(BaseModel):
    name: str
    type: str
    description: Optional[str] = None


class OntologyCreate(BaseModel):
    id: str = Field(..., pattern=r"^ont\.[a-zA-Z]+\.[a-zA-Z0-9_]+$")
    name: str
    type: str = "Entity"
    tables: List[str] = Field(default_factory=list)
    key_fields: List[str] = Field(default_factory=list)
    states: List[OntologyState] = Field(default_factory=list)
    metrics: List[str] = Field(default_factory=list)
    fields: List[OntologyField] = Field(default_factory=list)
    relationships: Optional[List[Relationship]] = None


class OntologyUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    tables: Optional[List[str]] = None
    key_fields: Optional[List[str]] = None
    states: Optional[List[OntologyState]] = None
    metrics: Optional[List[str]] = None
    fields: Optional[List[OntologyField]] = None
    relationships: Optional[List[Relationship]] = None
    status: Optional[str] = None


class Ontology(BaseModel):
    id: str = Field(..., pattern=r"^ont\.[a-zA-Z]+\.[a-zA-Z0-9_]+$")
    name: str
    type: str = "Entity"
    tables: List[str] = Field(default_factory=list)
    key_fields: List[str] = Field(default_factory=list)
    states: List[OntologyState] = Field(default_factory=list)
    metrics: List[str] = Field(default_factory=list)
    fields: List[OntologyField] = Field(default_factory=list)
    relationships: Optional[List[Relationship]] = None
    status: str = "active"
    version: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
