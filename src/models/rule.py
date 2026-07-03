from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List, Literal


class RuleBase(BaseModel):
    sql: str
    description: str
    metric_id: Optional[str] = None
    tables: List[str] = Field(default_factory=list, min_length=1)
    fields: List[str] = Field(default_factory=list, min_length=1)
    dimensions: List[str] = Field(default_factory=list)


class RuleCreate(RuleBase):
    id: str = Field(..., pattern=r"^rule\.[a-zA-Z0-9_]+$")
    status: Literal["draft", "approved", "rejected", "deprecated"] = "draft"


class RuleUpdate(BaseModel):
    sql: Optional[str] = None
    description: Optional[str] = None
    metric_id: Optional[str] = None
    tables: Optional[List[str]] = None
    fields: Optional[List[str]] = None
    dimensions: Optional[List[str]] = None


class Rule(RuleBase):
    id: str
    status: str
    version: str = "1.0.0"
    created_at: datetime
    updated_at: datetime
    updated_by: str
    approved_by: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)