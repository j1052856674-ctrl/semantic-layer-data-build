"""SQL validation and retry logic —— Phase 4 of the pipeline."""

import re
from typing import Optional


def resolve_validations(tables: list[dict], registry) -> list[dict]:
    """Get validation rules for candidate tables."""
    validations = []
    if not tables:
        return validations

    table_nodes = set()
    for t in tables:
        table_nodes.add(t.get("ontology_node", ""))

    for v in registry.validation_rules:
        applies = v.get("applies_to", "")
        for node in applies.split(","):
            if node.strip() in table_nodes:
                validations.append({
                    "id": v["id"],
                    "type": v.get("type", ""),
                    "severity": v.get("severity", ""),
                    "description": v.get("description", ""),
                    "expression": v.get("expression", "")
                })
                break

    return validations


class SQLValidator:
    """Validates generated SQL for syntax, partitions, and aggregation consistency."""

    def __init__(self):
        self.errors = []

    def validate(self, sql: str, *, spec: dict = None) -> dict:
        """
        Run all validation checks on generated SQL.

        Returns:
            {
                "valid": bool,
                "errors": list[dict],
                "retry_context": dict | None,
            }
        """
        self.errors = []

        # 1. Syntax validation
        self._check_syntax(sql)

        # 2. Partition field validation (if applicable)
        if spec:
            self._check_partition_fields(sql, spec)

        # 3. Aggregation consistency
        self._check_aggregation(sql)

        # 4. Forbidden patterns
        self._check_forbidden_patterns(sql)

        # Build retry context if there are errors
        retry_context = None
        if self.errors:
            retry_context = self._build_retry_context(sql)

        return {
            "valid": len(self.errors) == 0,
            "errors": self.errors,
            "retry_context": retry_context,
        }

    def _check_syntax(self, sql: str) -> None:
        """Basic SQL syntax checks."""
        # Check for basic SQL keywords
        sql_upper = sql.upper()
        if "SELECT" not in sql_upper:
            self.errors.append({
                "type": "syntax_error",
                "description": "SQL 缺少 SELECT 关键字",
                "suggested_fix": "添加 SELECT 关键字，例如 'SELECT forder_id, SUM(fpay_amount)'",
            })
        if "FROM" not in sql_upper:
            self.errors.append({
                "type": "syntax_error",
                "description": "SQL 缺少 FROM 关键字",
                "suggested_fix": "添加 FROM 关键字，例如 'FROM dp_fk_mart.fkfx_order_detail'",
            })

        # Check for unbalanced parentheses
        open_count = sql.count("(")
        close_count = sql.count(")")
        if open_count != close_count:
            self.errors.append({
                "type": "syntax_error",
                "description": f"括号不匹配：{open_count} 个开括号，{close_count} 个闭括号",
                "suggested_fix": "检查 SQL 中的括号配对",
            })

    def _check_partition_fields(self, sql: str, spec: dict) -> None:
        """Check if partition fields are included when required."""
        constraints = spec.get("constraints", {})
        partition_hints = constraints.get("partition_hints", [])
        partition_required = constraints.get("partition_required", False)

        if not partition_required or not partition_hints:
            return

        sql_upper = sql.upper()
        for hint in partition_hints:
            # Extract partition field from hint (e.g., "f_p_date")
            if "f_p_date" in hint:
                if "f_p_date" not in sql and "f_p_date".upper() not in sql_upper:
                    self.errors.append({
                        "type": "partition_missing",
                        "description": f"分区表缺少分区字段过滤：{hint}",
                        "suggested_fix": f"添加 WHERE f_p_date = ... 条件（{hint}）",
                    })

    def _check_aggregation(self, sql: str) -> None:
        """Check aggregation consistency (GROUP BY vs SELECT)."""
        sql_upper = sql.upper()

        # Check if there's any aggregation function
        has_aggregation = any(
            func in sql_upper for func in ["SUM(", "COUNT(", "AVG(", "MAX(", "MIN("]
        )

        if not has_aggregation:
            return

        # If there's aggregation, check for GROUP BY
        has_group_by = "GROUP BY" in sql_upper

        if has_aggregation and not has_group_by:
            # Check if all non-aggregated fields are in GROUP BY
            # This is a simplified check; full parsing would be more accurate
            self.errors.append({
                "type": "aggregation_mismatch",
                "description": "SQL 包含聚合函数但缺少 GROUP BY 子句",
                "suggested_fix": "添加 GROUP BY 子句，包含所有非聚合字段",
            })

    def _check_forbidden_patterns(self, sql: str) -> None:
        """Check for forbidden SQL patterns."""
        forbidden = [
            ("SELECT *", "禁止 SELECT *"),
            ("CROSS JOIN", "避免 CROSS JOIN，改用 INNER/LEFT JOIN"),
        ]

        sql_upper = sql.upper()
        for pattern, description in forbidden:
            if pattern in sql_upper:
                self.errors.append({
                    "type": "forbidden_pattern",
                    "description": f"检测到禁止模式：{description}",
                    "suggested_fix": f"移除 {pattern}",
                })

    def _build_retry_context(self, sql: str) -> dict:
        """Build RetryContext from validation errors."""
        error_types = [e["type"] for e in self.errors]

        # Determine error category
        if "syntax_error" in error_types:
            error_type = "syntax_error"
        elif "partition_missing" in error_types:
            error_type = "partition_missing"
        elif "aggregation_mismatch" in error_types:
            error_type = "aggregation_mismatch"
        elif "forbidden_pattern" in error_types:
            error_type = "forbidden_pattern"
        else:
            error_type = "unknown"

        # Build suggested fix from all errors
        suggested_fixes = [e["suggested_fix"] for e in self.errors]
        suggested_fix = "; ".join(suggested_fixes)

        return {
            "error_type": error_type,
            "description": self._format_errors(),
            "suggested_fix": suggested_fix,
            "attempt_count": 0,  # Will be incremented by caller
            "max_attempts": 2,
            "original_sql": sql,
        }

    def _format_errors(self) -> str:
        """Format validation errors into human-readable string."""
        parts = []
        for i, error in enumerate(self.errors, 1):
            parts.append(f"{i}. [{error['type']}] {error['description']}")
        return "\n".join(parts)


class RetryContext:
    """Manages retry context for SQL generation."""

    def __init__(self, retry_context: dict = None):
        self.data = retry_context or {}

    def increment_attempt(self) -> int:
        """Increment attempt count and return new value."""
        current = self.data.get("attempt_count", 0)
        self.data["attempt_count"] = current + 1
        return self.data["attempt_count"]

    def is_max_reached(self) -> bool:
        """Check if max attempts reached."""
        return self.data.get("attempt_count", 0) >= self.data.get("max_attempts", 2)

    def to_dict(self) -> dict:
        """Return retry context as dict."""
        return self.data.copy()


def validate_with_retry(
    sql: str,
    spec: dict,
    attempt_count: int = 0,
) -> dict:
    """
    Validate SQL with retry support.

    Args:
        sql: Generated SQL
        spec: SemanticTaskSpec
        attempt_count: Current attempt count

    Returns:
        {
            "valid": bool,
            "errors": list[dict],
            "retry_context": dict | None,
            "should_retry": bool,
        }
    """
    validator = SQLValidator()
    result = validator.validate(sql, spec=spec)

    if result["valid"]:
        return {
            "valid": True,
            "errors": [],
            "retry_context": None,
            "should_retry": False,
        }

    # Build retry context
    retry_ctx = RetryContext(result["retry_context"])
    retry_ctx.increment_attempt()
    retry_ctx.data["attempt_count"] = attempt_count + 1

    # Check if max retries reached
    should_retry = not retry_ctx.is_max_reached()

    return {
        "valid": False,
        "errors": result["errors"],
        "retry_context": retry_ctx.to_dict(),
        "should_retry": should_retry,
    }
