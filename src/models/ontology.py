from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List


class OntologyField(BaseModel):
    name: str
    type: str
    description: str


class OntologyCreate(BaseModel):
    id: str = Field(..., pattern=r"^ont\.[a-zA-Z]+\.[a-zA-Z0-9_]+$")
    name: str
    type: str = "Entity"
    tables: List[str] = Field(default_factory=list, min_length=1)
    metrics: List[str] = Field(default_factory=list, min_length=1)
    fields: List[OntologyField] = Field(default_factory=list, min_length=1)


class OntologyUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    tables: Optional[List[str]] = None
    metrics: Optional[List[str]] = None
    fields: Optional[List[OntologyField]] = None
    status: Optional[str] = None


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

    model_config = ConfigDict(from_attributes=True)