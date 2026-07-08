"""Error Classifier —— 将 SQL 验证错误分类为可重试/不可重试。

v3.1 新增：结构化错误分类，避免"反复重试一样错"。
"""

from enum import Enum


class ErrorCategory(Enum):
    """SQL 验证错误分类。"""

    # 可重试错误
    SYNTAX_ERROR = "syntax_error"  # 语法错误
    MISSING_GROUP_BY = "missing_group_by"  # 缺少 GROUP BY
    MISSING_TABLE_PREFIX = "missing_table_prefix"  # 字段前缀缺失
    TYPE_MISMATCH = "type_mismatch"  # 类型不匹配
    INVALID_ALIAS = "invalid_alias"  # 别名错误
    MISSING_JOIN_CONDITION = "missing_join_condition"  # 缺少 JOIN 条件

    # 不可重试错误
    TABLE_NOT_FOUND = "table_not_found"  # 表不存在（Registry配置错误）
    FIELD_NOT_FOUND = "field_not_found"  # 字段不存在
    INVALID_PARTITION = "invalid_partition"  # 分区字段被误删
    INVALID_RULE = "invalid_rule"  # 规则表达式无效
    PERMISSION_DENIED = "permission_denied"  # 权限不足
    CONNECTION_ERROR = "connection_error"  # 数据库连接错误

    # 警告（不重试，但需提示）
    PARTITION_WARNING = "partition_warning"  # 缺少分区过滤
    SELECT_STAR = "select_star"  # SELECT *
    AGGREGATION_MISMATCH = "aggregation_mismatch"  # 聚合不匹配


class ErrorClassifier:
    """将 SQL 验证错误分类为可重试/不可重试，并提供修复建议。"""

    RETRYABLE_CATEGORIES = {
        ErrorCategory.SYNTAX_ERROR,
        ErrorCategory.MISSING_GROUP_BY,
        ErrorCategory.MISSING_TABLE_PREFIX,
        ErrorCategory.TYPE_MISMATCH,
        ErrorCategory.INVALID_ALIAS,
        ErrorCategory.MISSING_JOIN_CONDITION,
    }

    @classmethod
    def classify(cls, error_message: str) -> dict:
        """分类错误并返回修复建议。

        Args:
            error_message: SQL 验证错误信息

        Returns:
            {
                "category": ErrorCategory,
                "retryable": bool,
                "fix_suggestion": str,
                "escalate_to": str | None,
            }
        """
        error_lower = error_message.lower()

        # 可重试错误
        if "语法错误" in error_lower or "syntax" in error_lower:
            return {
                "category": ErrorCategory.SYNTAX_ERROR.value,
                "retryable": True,
                "fix_suggestion": "检查 SQL 关键字拼写和括号匹配",
                "escalate_to": None,
            }
        elif "group by" in error_lower or "缺少 group by" in error_lower:
            return {
                "category": ErrorCategory.MISSING_GROUP_BY.value,
                "retryable": True,
                "fix_suggestion": "添加 GROUP BY 子句，包含所有非聚合字段",
                "escalate_to": None,
            }
        elif "字段" in error_lower and "前缀" in error_lower:
            return {
                "category": ErrorCategory.MISSING_TABLE_PREFIX.value,
                "retryable": True,
                "fix_suggestion": "为多表 JOIN 中的字段添加表前缀（如 table.field）",
                "escalate_to": None,
            }
        elif "类型不匹配" in error_lower or "type mismatch" in error_lower:
            return {
                "category": ErrorCategory.TYPE_MISMATCH.value,
                "retryable": True,
                "fix_suggestion": "检查字段类型，必要时使用 CAST 转换",
                "escalate_to": None,
            }

        # 不可重试错误
        elif "表不存在" in error_lower or "table not found" in error_lower:
            return {
                "category": ErrorCategory.TABLE_NOT_FOUND.value,
                "retryable": False,
                "fix_suggestion": "Registry 配置可能过时，请检查 table_index",
                "escalate_to": "registry_maintainer",
            }
        elif "字段不存在" in error_lower or "column" in error_lower:
            return {
                "category": ErrorCategory.FIELD_NOT_FOUND.value,
                "retryable": False,
                "fix_suggestion": "Registry 配置可能过时，请检查 field_index",
                "escalate_to": "registry_maintainer",
            }
        elif "分区" in error_lower and "无效" in error_lower:
            return {
                "category": ErrorCategory.INVALID_PARTITION.value,
                "retryable": False,
                "fix_suggestion": "分区字段配置错误，请检查 table_index 的 partition 字段",
                "escalate_to": "registry_maintainer",
            }
        elif "权限" in error_lower or "permission" in error_lower:
            return {
                "category": ErrorCategory.PERMISSION_DENIED.value,
                "retryable": False,
                "fix_suggestion": "当前用户无权限访问该表/字段，请联系 DBA",
                "escalate_to": "dba",
            }

        # 警告
        elif "select *" in error_lower or "select \\*" in error_lower:
            return {
                "category": ErrorCategory.SELECT_STAR.value,
                "retryable": True,
                "fix_suggestion": "明确列出所需字段，避免 SELECT *",
                "escalate_to": None,
            }
        elif "分区" in error_lower and "过滤" in error_lower:
            return {
                "category": ErrorCategory.PARTITION_WARNING.value,
                "retryable": True,
                "fix_suggestion": "添加分区字段过滤条件",
                "escalate_to": None,
            }

        # 默认：未知错误，不可重试
        return {
            "category": ErrorCategory.SYNTAX_ERROR.value,
            "retryable": False,
            "fix_suggestion": "未知错误，请人工检查",
            "escalate_to": "developer",
        }

    @classmethod
    def is_retryable(cls, error_message: str) -> bool:
        """快速判断错误是否可重试。"""
        result = cls.classify(error_message)
        return result["retryable"]

    @classmethod
    def get_fix_suggestion(cls, error_message: str) -> str:
        """获取错误的修复建议。"""
        result = cls.classify(error_message)
        return result["fix_suggestion"]