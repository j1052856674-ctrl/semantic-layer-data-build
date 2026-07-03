from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List


class TableField(BaseModel):
    name: str
    type: str
    description: str


class TableCreate(BaseModel):
    name: str = Field(..., pattern=r"^[a-zA-Z0-9_]+\.[a-zA-Z0-9_]+$")
    ontology: str
    fields: List[TableField] = Field(default_factory=list, min_length=1)
    rules: List[str] = Field(default_factory=list)
    grain: str
    grain_description: Optional[str] = None


class TableUpdate(BaseModel):
    ontology: Optional[str] = None
    fields: Optional[List[TableField]] = None
    rules: Optional[List[str]] = None
    grain: Optional[str] = None
    grain_description: Optional[str] = None


class TableConfig(BaseModel):
    name: str = Field(..., pattern=r"^[a-zA-Z0-9_]+\.[a-zA-Z0-9_]+$")
    ontology: str
    fields: List[TableField] = Field(default_factory=list, min_length=1)
    rules: List[str] = Field(default_factory=list)
    grain: str
    grain_description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)