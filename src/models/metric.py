from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List


class Metric(BaseModel):
    id: str = Field(..., pattern=r"^metric\.[a-zA-Z0-9_]+$")
    name: str
    description: str
    ontology_id: str
    rule_ids: List[str] = Field(default_factory=list, min_length=1)
    unit: Optional[str] = None
    created_at: datetime
    updated_at: datetime