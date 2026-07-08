import warnings
from pydantic import BaseModel, Field, ConfigDict, model_validator
from datetime import datetime
from typing import Optional, List, Literal


class RuleBase(BaseModel):
    id: str = Field(..., pattern=r"^rule\.[\w一-鿿]+(\.[\w一-鿿]+)?$")
    name: Optional[str] = None
    sql: Optional[str] = None
    description: Optional[str] = None
    tables: List[str] = Field(default_factory=list)
    fields: List[str] = Field(default_factory=list)
    metric_id: Optional[str] = None
    dimensions: List[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_domain_consistency(self):
        """校验 Rule 关联的 tables 是否属于同一个 domain"""
        if not self.tables:
            return self

        parts = self.id.split(".")
        rule_domain = parts[1] if len(parts) >= 3 else ""
        if not rule_domain:
            return self

        for table_id in self.tables:
            table_parts = table_id.split(".")
            if len(table_parts) >= 3:
                table_domain = table_parts[1]
                if table_domain != rule_domain:
                    warnings.warn(
                        f"Rule '{self.id}' domain '{rule_domain}' does not match "
                        f"table '{table_id}' domain '{table_domain}'",
                        UserWarning,
                        stacklevel=2,
                    )
        return self


class RuleCreate(RuleBase):
    status: Literal["draft", "approved", "rejected", "deprecated"] = "draft"


class RuleUpdate(BaseModel):
    sql: Optional[str] = None
    description: Optional[str] = None
    metric_id: Optional[str] = None
    tables: Optional[List[str]] = None
    fields: Optional[List[str]] = None
    dimensions: Optional[List[str]] = None


class Rule(RuleBase):
    status: str = "draft"
    version: str = "1.0.0"
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    updated_by: Optional[str] = None
    approved_by: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
