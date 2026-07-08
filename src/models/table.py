from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List


class PhysicalInstance(BaseModel):
    physical_name: str
    engine: str
    database: str
    partition_field: Optional[str] = None
    role: str = "primary"


class TableField(BaseModel):
    name: str
    type: str
    semantic_type: Optional[str] = None
    pii_level: Optional[str] = None
    description: Optional[str] = None


class TableCreate(BaseModel):
    id: str
    logical_name: Optional[str] = None
    aliases: List[str] = Field(default_factory=list)
    physical_instances: List[PhysicalInstance] = Field(default_factory=list)
    fields: List[TableField] = Field(default_factory=list)
    grain: Optional[str] = None
    grain_description: Optional[str] = None


class TableUpdate(BaseModel):
    logical_name: Optional[str] = None
    aliases: Optional[List[str]] = None
    physical_instances: Optional[List[PhysicalInstance]] = None
    fields: Optional[List[TableField]] = None
    grain: Optional[str] = None
    grain_description: Optional[str] = None


class Table(BaseModel):
    id: str
    logical_name: Optional[str] = None
    aliases: List[str] = Field(default_factory=list)
    physical_instances: List[PhysicalInstance] = Field(default_factory=list)
    fields: List[TableField] = Field(default_factory=list)
    grain: Optional[str] = None
    grain_description: Optional[str] = None
    version: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    updated_by: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
