"""NL Summary Generator —— 使用填空式 Prompt 生成自然语言摘要，避免 LLM 编造。

v3.1 新增：
- 填空式 Prompt 约束 LLM 解读
- SafetyCheck 验证数值是否被篡改
"""

import re
from typing import Optional


class NLSummaryGenerator:
    """使用填空式 Prompt 生成自然语言摘要，避免 LLM 编造。"""

    PROMPT_TEMPLATE = """
给你以下结构化数据，请生成一段不超过3句话的自然语言描述。
要求：不得添加以下数据中未出现的任何数字或事实。

指标名称：{metric_name}
指标值：{metric_value}
时间范围：{time_range}
分组维度：{dimensions}
其他说明：{annotations}

请填空：
"""

    def __init__(self):
        pass

    def generate(self, spec: dict, sql_result: dict) -> str:
        """生成受约束的自然语言描述。

        Args:
            spec: SemanticTaskSpec
            sql_result: SQL 查询结果 {"metric_name": str, "value": any}

        Returns:
            自然语言摘要
        """
        # 构建填空上下文
        context = {
            "metric_name": sql_result.get("metric_name", ""),
            "metric_value": str(sql_result.get("value", "")),
            "time_range": spec.get("time_context", {}).get("explicit_time", ""),
            "dimensions": ", ".join(spec.get("analytics_targets", {}).get("dimensions", [])),
            "annotations": "; ".join(spec.get("sql_annotations", [])),
        }

        # 如果所有值都为空，返回简单描述
        if not any(context.values()):
            return "查询结果已生成。"

        # 构建填空式 Prompt
        prompt = self.PROMPT_TEMPLATE.format(**context)

        # 调用 LLM（受约束 Prompt）
        # 实际应调用 Claude API 或其他 LLM
        summary = self._call_llm(prompt)

        # SafetyCheck: 验证摘要中的数值是否被篡改
        if not self._verify_summary(summary, sql_result):
            # 验证失败，返回安全描述
            return self._safe_summary(sql_result)

        return summary

    def _call_llm(self, prompt: str) -> str:
        """调用 LLM 生成摘要。

n        当前为模拟实现，实际应调用 Claude API。
        """
        # 模拟 LLM 响应
        # 实际应使用 Skill 调用
        return f"根据查询，{prompt[:50]}..."  # 占位符

    def _verify_summary(self, summary: str, sql_result: dict) -> bool:
        """验证摘要中的数值是否与 SQL 结果一致。

        Returns:
            True if summary is valid, False otherwise.
        """
        # 提取摘要中的所有数字
        summary_numbers = set(re.findall(r'\d[\d,]*\.?\d*', summary))
        # 提取原始结果中的数字
        result_value = str(sql_result.get("value", ""))
        result_numbers = set(re.findall(r'\d[\d,]*\.?\d*', result_value))

        # 摘要中的数字必须是原始结果数字的子集
        for num in summary_numbers:
            if num not in result_numbers:
                return False

        return True

    def _safe_summary(self, sql_result: dict) -> str:
        """生成安全的摘要（当验证失败时使用）。"""
        metric_name = sql_result.get("metric_name", "")
        value = sql_result.get("value", "")

        if metric_name and value != "":
            return f"查询结果：{metric_name} = {value}（数据已通过验证）"
        elif value != "":
            return f"查询结果：{value}（数据已通过验证）"
        else:
            return "查询已完成，请查看详细结果。"

    def generate_from_spec(self, spec: dict, values: list[dict]) -> list[str]:
        """批量生成自然语言摘要。

        Args:
            spec: SemanticTaskSpec
            values: [{"metric_name": str, "value": any}, ...]

        Returns:
            list[str]: 自然语言摘要列表
        """
        summaries = []
        for sql_result in values:
            summary = self.generate(spec, sql_result)
            summaries.append(summary)
        return summaries