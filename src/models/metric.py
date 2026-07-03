from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List


class MetricCreate(BaseModel):
    id: str = Field(..., pattern=r"^metric\.[a-zA-Z0-9_]+$")
    name: str
    description: str
    ontology_id: str
    rule_ids: List[str] = Field(default_factory=list, min_length=1)
    unit: Optional[str] = None


class MetricUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    ontology_id: Optional[str] = None
    rule_ids: Optional[List[str]] = None
    unit: Optional[str] = None


class Metric(BaseModel):
    id: str = Field(..., pattern=r"^metric\.[a-zA-Z0-9_]+$")
    name: str
    description: str
    ontology_id: str
    rule_ids: List[str] = Field(default_factory=list, min_length=1)
    unit: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)