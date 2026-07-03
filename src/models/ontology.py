from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List


class OntologyField(BaseModel):
    name: str
    type: str
    description: str


class Ontology(BaseModel):
    id: str = Field(..., pattern=r"^ont\.[a-zA-Z]+\.[a-zA-Z0-9_]+$")
    name: str
    type: str = "Entity"
    tables: List[str] = Field(default_factory=list, min_length=1)
    metrics: List[str] = Field(default_factory=list, min_length=1)
    fields: List[OntologyField] = Field(default_factory=list, min_length=1)
    status: str = "active"
    created_at: datetime
    updated_at: datetime