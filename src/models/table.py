from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List


class TableField(BaseModel):
    name: str
    type: str
    description: str


class TableConfig(BaseModel):
    name: str = Field(..., pattern=r"^[a-zA-Z0-9_]+\.[a-zA-Z0-9_]+$")
    ontology: str
    fields: List[TableField] = Field(default_factory=list, min_length=1)
    rules: List[str] = Field(default_factory=list)
    grain: str
    grain_description: Optional[str] = None
    created_at: datetime
    updated_at: datetime