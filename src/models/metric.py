import warnings
from pydantic import BaseModel, Field, ConfigDict, model_validator
from typing import Optional, List


class MetricCreate(BaseModel):
    id: str = Field(..., pattern=r"^metric\.[\w一-鿿]+(\.[\w一-鿿]+)?$")
    name: str
    description: str = ""
    ontology_id: Optional[str] = None
    table_id: Optional[str] = None
    rule_ids: List[str] = Field(default_factory=list)
    unit: Optional[str] = None

    @model_validator(mode="after")
    def check_domain_consistency(self):
        """校验 Metric 关联的 table_id 和 rule_ids 的 domain 一致性"""
        parts = self.id.split(".")
        metric_domain = parts[1] if len(parts) >= 3 else ""

        if self.table_id:
            table_parts = self.table_id.split(".")
            if len(table_parts) >= 3:
                table_domain = table_parts[1]
                if metric_domain and table_domain != metric_domain:
                    warnings.warn(
                        f"Metric '{self.id}' domain '{metric_domain}' does not match "
                        f"table '{self.table_id}' domain '{table_domain}'",
                        UserWarning,
                        stacklevel=2,
                    )

        for rule_id in self.rule_ids:
            rule_parts = rule_id.split(".")
            if len(rule_parts) >= 3:
                rule_domain = rule_parts[1]
                if metric_domain and rule_domain != metric_domain:
                    warnings.warn(
                        f"Metric '{self.id}' domain '{metric_domain}' does not match "
                        f"rule '{rule_id}' domain '{rule_domain}'",
                        UserWarning,
                        stacklevel=2,
                    )

        return self


class MetricUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    ontology_id: Optional[str] = None
    table_id: Optional[str] = None
    rule_ids: Optional[List[str]] = None
    unit: Optional[str] = None


class Metric(BaseModel):
    id: str = Field(..., pattern=r"^metric\.[\w一-鿿]+(\.[\w一-鿿]+)?$")
    name: str
    description: str = ""
    ontology_id: Optional[str] = None
    table_id: Optional[str] = None
    rule_ids: List[str] = Field(default_factory=list)
    unit: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="after")
    def check_domain_consistency(self):
        """校验 Metric 关联的 table_id 和 rule_ids 的 domain 一致性"""
        parts = self.id.split(".")
        metric_domain = parts[1] if len(parts) >= 3 else ""

        if self.table_id:
            table_parts = self.table_id.split(".")
            if len(table_parts) >= 3:
                table_domain = table_parts[1]
                if metric_domain and table_domain != metric_domain:
                    warnings.warn(
                        f"Metric '{self.id}' domain '{metric_domain}' does not match "
                        f"table '{self.table_id}' domain '{table_domain}'",
                        UserWarning,
                        stacklevel=2,
                    )

        for rule_id in self.rule_ids:
            rule_parts = rule_id.split(".")
            if len(rule_parts) >= 3:
                rule_domain = rule_parts[1]
                if metric_domain and rule_domain != metric_domain:
                    warnings.warn(
                        f"Metric '{self.id}' domain '{metric_domain}' does not match "
                        f"rule '{rule_id}' domain '{rule_domain}'",
                        UserWarning,
                        stacklevel=2,
                    )

        return self
