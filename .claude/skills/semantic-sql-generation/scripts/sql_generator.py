"""SQLGenerationContext assembler —— translates SemanticTaskSpec to structured context for LLM SQL generation."""

import logging
from typing import Any, Optional

logger = logging.getLogger("sql_generator")


class SQLGenerationContextAssembler:
    """Assembles SQLGenerationContext from SemanticTaskSpec for LLM SQL generation."""

    def __init__(self):
        self.forbidden_patterns = [
            "SELECT *",
            "CROSS JOIN",
        ]

    def _resolve_primary_table(self, spec: dict) -> tuple[Optional[str], Optional[str]]:
        """
        Resolve primary physical table with three-tier priority.

        Priority 1: metric.table_id → load logical table → find primary role physical instance
        Priority 2: metric.primary_table (physical name) → reverse lookup logical table → find primary role physical instance
        Priority 3: mapping_targets.tables fallback (original behavior)

        Returns:
            (physical_table_name, resolution_source) — source is for debug logging.
        """
        # --- Priority 1: metric_table_id ---
        # spec may carry metric_table_id directly (future), or in analytics_targets
        metric_table_id = spec.get("metric_table_id") or spec.get("analytics_targets", {}).get("metric_table_id")
        if metric_table_id:
            try:
                from src.services.config_service import ConfigService
                cs = ConfigService()
                table_data = cs.load("table", metric_table_id)
                if table_data:
                    primary_instance = self._find_primary_instance(table_data)
                    if primary_instance:
                        physical_name = primary_instance.get("physical_name")
                        logger.info(
                            "primary_table resolved via metric_table_id",
                            extra={"metric_table_id": metric_table_id, "physical_name": physical_name}
                        )
                        return physical_name, "metric_table_id"
                    logger.warning(
                        "metric_table_id found but no primary role instance",
                        extra={"metric_table_id": metric_table_id}
                    )
            except Exception as e:
                logger.warning(
                    "metric_table_id lookup failed, falling back",
                    extra={"metric_table_id": metric_table_id, "error": str(e)}
                )

        # --- Priority 2: metric_primary_table (physical name reverse lookup) ---
        metric_primary_table = spec.get("metric_primary_table") or spec.get("analytics_targets", {}).get("metric_primary_table")
        if metric_primary_table:
            try:
                from src.services.config_service import ConfigService
                cs = ConfigService()
                table_data = cs.get_table_by_physical_name(metric_primary_table)
                if table_data:
                    primary_instance = self._find_primary_instance(table_data)
                    if primary_instance:
                        physical_name = primary_instance.get("physical_name")
                        logger.info(
                            "primary_table resolved via metric_primary_table reverse lookup",
                            extra={"metric_primary_table": metric_primary_table, "physical_name": physical_name}
                        )
                        return physical_name, "metric_primary_table"
                    logger.warning(
                        "metric_primary_table reverse lookup found logical table but no primary role instance",
                        extra={"metric_primary_table": metric_primary_table}
                    )
            except Exception as e:
                logger.warning(
                    "metric_primary_table reverse lookup failed, falling back",
                    extra={"metric_primary_table": metric_primary_table, "error": str(e)}
                )

        # --- Priority 3: mapping_targets fallback ---
        tables = spec.get("mapping_targets", {}).get("tables", [])
        primary_table = tables[0].get("physical_table") if tables else None
        if primary_table:
            logger.info(
                "primary_table resolved via mapping_targets fallback",
                extra={"physical_table": primary_table}
            )
        else:
            logger.warning("no primary_table could be resolved from any source")
        return primary_table, "mapping_targets_fallback"

    @staticmethod
    def _find_primary_instance(table_data: dict) -> Optional[dict]:
        """Find the physical instance with role='primary' from a logical table definition."""
        instances = table_data.get("physical_instances", [])
        for instance in instances:
            if instance.get("role") == "primary":
                return instance
        # If no explicit primary role, return first instance as implicit primary
        return instances[0] if instances else None

    def assemble(
        self,
        *,
        spec: dict,
        semantic_context: dict = None,
        retry_context: dict = None,
    ) -> dict:
        """
        Assemble SQLGenerationContext from SemanticTaskSpec.

        Args:
            spec: The SemanticTaskSpec from engine.resolve()
            semantic_context: Optional semantic context override
            retry_context: Optional retry context for error recovery

        Returns:
            SQLGenerationContext dict
        """
        # Extract components from spec
        mapping_targets = spec.get("mapping_targets", {})
        ontology_targets = spec.get("ontology_targets", [])
        time_context = spec.get("time_context", {})
        analytics_targets = spec.get("analytics_targets", {})
        join_candidates = spec.get("join_candidates") or []
        clarification = spec.get("clarification", {})

        # Determine primary table (three-tier priority)
        primary_table, resolution_source = self._resolve_primary_table(spec)

        # Determine primary table alias (first part of table name)
        primary_alias = self._extract_alias(primary_table) if primary_table else None

        # Build select fields based on ontology type and metrics
        select_fields = self._build_select_fields(
            ontology_targets=ontology_targets,
            fields=mapping_targets.get("fields", []),
            metrics=analytics_targets.get("metrics", []),
        )

        # Build WHERE clauses from time context and rules
        where_clauses = self._build_where_clauses(
            time_context=time_context,
            rules=mapping_targets.get("rules", []),
        )

        # Build JOIN clauses
        join_clauses = self._build_join_clauses(join_candidates)

        # Build GROUP BY fields from dimensions and metrics
        group_by_fields = self._build_group_by_fields(
            dimensions=analytics_targets.get("dimensions", []),
            fields=mapping_targets.get("fields", []),
        )

        # Build ORDER BY fields (default to first dimension or time field)
        order_by_fields = self._build_order_by_fields(
            dimensions=analytics_targets.get("dimensions", []),
            fields=mapping_targets.get("fields", []),
            time_context=time_context,
        )

        # Determine grain (aggregation level)
        grain = self._determine_grain(
            dimensions=analytics_targets.get("dimensions", []),
            fields=mapping_targets.get("fields", []),
        )

        context = {
            "primary_table": primary_table,
            "primary_alias": primary_alias,
            "resolution_source": resolution_source,
            "select_fields": select_fields,
            "where_clauses": where_clauses,
            "join_clauses": join_clauses,
            "group_by_fields": group_by_fields,
            "order_by_fields": order_by_fields,
            "grain": grain,
            "forbidden_patterns": self.forbidden_patterns,
            "semantic_context": semantic_context or spec.get("semantic_context", {}),
            "retry_context": retry_context,
            "clarification_required": clarification.get("required", False),
            "clarification_questions": clarification.get("questions", []),
        }

        return context

    def _extract_alias(self, table_name: str) -> str:
        """Extract a short alias from table name (e.g., 'dp_fk_mart.fkfx_order_detail' -> 'fkfx_order_detail')."""
        if not table_name:
            return "t"
        parts = table_name.split(".")
        return parts[-1] if parts else "t"

    def _build_select_fields(
        self,
        ontology_targets: list[dict],
        fields: list[dict],
        metrics: list[str],
    ) -> list[dict]:
        """Build SELECT fields based on ontology type and metrics."""
        select_fields = []

        # Determine ontology types
        ontology_types = set()
        for target in ontology_targets:
            node = target.get("node", "")
            if ".entity." in node:
                ontology_types.add("Entity")
            elif ".event." in node:
                ontology_types.add("Event")
            elif ".state." in node:
                ontology_types.add("State")
            elif ".case." in node:
                ontology_types.add("Case")
            elif ".observation." in node:
                ontology_types.add("Observation")
            elif ".rule." in node:
                ontology_types.add("Rule")

        # Select fields based on ontology type
        if "Entity" in ontology_types or "State" in ontology_types:
            # For Entity/State: select entity_id + key fields
            for field in fields:
                field_name = field.get("field", "")
                semantic_type = field.get("semantic_type", "")

                # Identify entity_id fields (typically containing "id" or "_id")
                if "id" in field_name.lower():
                    select_fields.append({
                        "field": field_name,
                        "role": "entity_id",
                        "alias": self._humanize_name(field_name),
                    })

        # For metrics: add aggregation fields
        for metric in metrics:
            # Metrics typically map to measure fields
            select_fields.append({
                "field": metric,
                "role": "measure",
                "aggregation": "SUM",  # Default aggregation
                "alias": self._humanize_name(metric),
            })

        # For all ontology types: add dimension fields
        for field in fields:
            field_name = field.get("field", "")
            semantic_type = field.get("semantic_type", "")

            # Skip already added fields
            if any(f["field"] == field_name for f in select_fields):
                continue

            # Add dimension fields (non-measure, non-id)
            if semantic_type and "数值" not in str(semantic_type) and "measure" not in str(semantic_type).lower():
                select_fields.append({
                    "field": field_name,
                    "role": "dimension",
                    "alias": self._humanize_name(field_name),
                })

        return select_fields

    def _build_where_clauses(self, time_context: dict, rules: list[str]) -> list[dict]:
        """Build WHERE clauses from time context and rules."""
        where_clauses = []

        # Time condition
        explicit_time = time_context.get("explicit_time")
        resolved_range = time_context.get("resolved_time_range")
        auto_default_applied = time_context.get("auto_default_applied", False)

        if explicit_time and resolved_range:
            where_clauses.append({
                "type": "time",
                "expression": f"faccount_date = '{resolved_range}'",
                "source": "time_context",
            })
        elif auto_default_applied:
            where_clauses.append({
                "type": "time",
                "expression": "faccount_date = (SELECT MAX(faccount_date) FROM {primary_table})",
                "source": "time_context (latest_snapshot_default)",
            })

        # Business rules
        for rule in rules:
            where_clauses.append({
                "type": "rule",
                "expression": f"/* {rule} */",
                "source": rule,
            })

        return where_clauses

    def _build_join_clauses(self, join_candidates: list[dict]) -> list[dict]:
        """Build JOIN clauses from join candidates."""
        joins = []
        for join in join_candidates:
            joins.append({
                "left": join.get("left", ""),
                "right": join.get("right", ""),
                "on": join.get("on", ""),
                "type": join.get("type", "LEFT"),
                "confidence": join.get("confidence", "medium"),
            })
        return joins

    def _build_group_by_fields(self, dimensions: list[str], fields: list[dict]) -> list[dict]:
        """Build GROUP BY fields from dimensions."""
        group_by = []
        for dim in dimensions:
            group_by.append({
                "field": dim,
                "role": "dimension",
            })
        return group_by

    def _build_order_by_fields(
        self,
        dimensions: list[str],
        fields: list[dict],
        time_context: dict,
    ) -> list[dict]:
        """Build ORDER BY fields (default to first dimension or time field)."""
        order_by = []

        # Prefer time-based ordering
        if time_context.get("explicit_time") or time_context.get("auto_default_applied"):
            order_by.append({
                "field": "faccount_date",
                "direction": "DESC",
                "source": "time_context",
            })

        # Add dimension ordering
        for dim in dimensions:
            if not any(o["field"] == dim for o in order_by):
                order_by.append({
                    "field": dim,
                    "direction": "ASC",
                    "source": "dimension",
                })

        return order_by

    def _determine_grain(self, dimensions: list[str], fields: list[dict]) -> list[str]:
        """Determine aggregation grain (dimensions that define the GROUP BY)."""
        grain = []

        # Primary grain: explicit dimensions
        for dim in dimensions:
            grain.append(dim)

        # Secondary grain: time fields (if not already in dimensions)
        for field in fields:
            field_name = field.get("field", "")
            semantic_type = field.get("semantic_type", "")
            if "时间" in str(semantic_type) or "time" in str(semantic_type).lower():
                if field_name not in grain:
                    grain.append(field_name)

        return grain

    def _humanize_name(self, name: str) -> str:
        """Convert snake_case to human-readable name."""
        if not name:
            return ""
        # Remove common prefixes
        cleaned = name
        for prefix in ["f", "t", "d", "v"]:
            if cleaned.startswith(prefix) and len(cleaned) > 1 and cleaned[1].islower():
                cleaned = cleaned[1:]
                break
        # Replace underscores with spaces and capitalize
        return cleaned.replace("_", " ").title()


# Convenience function for direct usage
def assemble_sql_generation_context(
    spec: dict,
    semantic_context: dict = None,
    retry_context: dict = None,
) -> dict:
    """Convenience function to assemble SQLGenerationContext."""
    assembler = SQLGenerationContextAssembler()
    return assembler.assemble(
        spec=spec,
        semantic_context=semantic_context,
        retry_context=retry_context,
    )
