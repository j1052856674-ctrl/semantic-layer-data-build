"""Retry Context —— 结构化重试上下文，区分可重试/不可重试错误，支持降级方案。

v3.1 新增：
- 结构化错误分类（可重试 vs 不可重试）
- 重试2次失败后返回降级方案（基础查询模板）
"""

from error_classifier import ErrorClassifier


class RetryContext:
    """结构化重试上下文——区分可重试/不可重试错误，支持降级方案。"""

    MAX_RETRIES = 2

    def __init__(self, error_classifier: ErrorClassifier = None):
        self.error_classifier = error_classifier or ErrorClassifier()
        self.retry_history = []

    def attempt(self, sql: str, spec: dict, validator_func=None) -> dict:
        """尝试生成并验证 SQL，支持重试和降级。

        Args:
            sql: 生成的 SQL
            spec: SemanticTaskSpec
            validator_func: 验证函数（可选）

        Returns:
            {
                "status": "success" | "blocked" | "fallback",
                "sql": str,
                "message": str,
                "attempts": int,
                "retry_history": list,
            }
        """
        for attempt in range(self.MAX_RETRIES + 1):
            # 验证 SQL
            if validator_func:
                result = validator_func(sql, spec)
            else:
                result = self._default_validate(sql, spec)

            if result["valid"]:
                return {
                    "status": "success",
                    "sql": sql,
                    "message": "SQL 验证通过",
                    "attempts": attempt + 1,
                    "retry_history": self.retry_history,
                }

            # 分类错误
            error_info = self.error_classifier.classify(result["error"])
            self.retry_history.append(error_info)

            if not error_info["retryable"]:
                # 不可重试错误，直接阻断
                return {
                    "status": "blocked",
                    "sql": sql,
                    "message": error_info["fix_suggestion"],
                    "escalate_to": error_info.get("escalate_to"),
                    "error_category": error_info["category"],
                    "attempts": attempt + 1,
                    "retry_history": self.retry_history,
                }

            if attempt < self.MAX_RETRIES:
                # 可重试错误，带着修复建议重新生成
                sql = self._regenerate_with_fix(sql, error_info["fix_suggestion"], spec)

        # 重试2次仍然失败，返回降级方案
        return self._fallback(sql, spec)

    def _default_validate(self, sql: str, spec: dict) -> dict:
        """默认验证逻辑。"""
        import re

        errors = []

        # 检查 1: SELECT * is forbidden
        if re.search(r'SELECT\s+\*', sql, re.IGNORECASE):
            errors.append("禁止 SELECT *，必须明确列出字段")

        # 检查 2: Time filter if required
        time_required = spec.get("constraints", {}).get("time_required", False)
        if time_required and not re.search(r'(faccount_date|f_p_date|dt)', sql, re.IGNORECASE):
            errors.append("SQL 缺少时间过滤条件")

        # 检查 3: Partition filter if required
        partition_required = spec.get("constraints", {}).get("partition_required", False)
        if partition_required and not re.search(r'f_p_date', sql, re.IGNORECASE):
            errors.append("SQL 缺少分区过滤条件")

        return {
            "valid": len(errors) == 0,
            "error": errors[0] if errors else "",
        }

    def _regenerate_with_fix(self, sql: str, fix_suggestion: str, spec: dict) -> str:
        """根据修复建议重新生成 SQL。

        当前为简单实现，实际应调用 SQL 生成器。
        """
        # 记录修复尝试
        # 实际应调用 Phase 3 SQL 生成器，传入 fix_suggestion
        return sql  # 返回原始 SQL（由上层生成器处理）

    def _fallback(self, sql: str, spec: dict) -> dict:
        """降级方案：输出基础查询模板。"""
        tables = spec.get("mapping_targets", {}).get("tables", [{}])
        main_table = tables[0].get("physical_table", "") if tables else ""
        question = spec.get("business_question", "")

        fallback_sql = f"""-- 系统自动生成遇到困难，请人工调整以下 SQL
-- 原始问句: {question}
-- 命中表: {main_table}
-- 失败原因: 连续{self.MAX_RETRIES}次重试未能通过验证
-- 重试历史:
{chr(10).join([f"--   {i+1}. [{h['category']}] {h['fix_suggestion']}" for i, h in enumerate(self.retry_history)])}

SELECT *
FROM {main_table or 'unknown_table'}
WHERE 1=1
  -- 请补充时间过滤条件
  -- 请补充业务规则
"""

        return {
            "status": "fallback",
            "sql": fallback_sql,
            "message": "系统自动生成遇到困难，已输出基础查询模板，请人工调整。",
            "attempts": self.MAX_RETRIES + 1,
            "retry_history": self.retry_history,
        }