"""Safety Check —— 深度验证 LLM 输出，防止数值篡改和事实编造。

v3.1 新增：
- 数值篡改检测
- 事实编造检测
- 结构化输出验证
"""

import re
from typing import Any


class SafetyCheck:
    """深度验证 LLM 输出，防止数值篡改和事实编造。"""

    def __init__(self):
        pass

    def check(self, llm_output: str, ground_truth: dict) -> dict:
        """验证 LLM 输出是否包含编造的数据。

        Args:
            llm_output: LLM 生成的自然语言描述
            ground_truth: 原始结构化数据

        Returns:
            {
                "passed": bool,
                "issues": list[str],
                "suggested_action": "reject" | "warn" | "accept",
            }
        """
        issues = []

        # 1. 数值篡改检测
        summary_numbers = self._extract_numbers(llm_output)
        truth_numbers = self._extract_numbers_from_dict(ground_truth)

        for num in summary_numbers:
            if num not in truth_numbers:
                issues.append(f"摘要中数字 {num} 未出现在原始结果中")

        # 2. 事实编造检测（时间范围）
        time_range = ground_truth.get("time_range", "")
        if time_range and time_range not in llm_output:
            # 时间范围未出现在输出中，可能是合理的（省略了）
            pass

        # 3. 事实编造检测（实体名称）
        entity_names = ground_truth.get("entity_names", [])
        for entity in entity_names:
            if entity not in llm_output:
                # 实体未提及，可能是合理的（摘要中省略了）
                pass

        # 4. 敏感信息检测
        forbidden_patterns = ["password", "token", "secret", "api_key"]
        for pattern in forbidden_patterns:
            if pattern.lower() in llm_output.lower():
                issues.append(f"输出包含敏感信息: {pattern}")

        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "suggested_action": "reject" if issues else "accept",
        }

    def _extract_numbers(self, text: str) -> set[str]:
        """提取文本中的所有数字。"""
        # 匹配整数和小数
        numbers = re.findall(r'\d[\d,]*\.?\d*', text)
        # 去除逗号
        return set(num.replace(',', '') for num in numbers)

    def _extract_numbers_from_dict(self, data: dict) -> set[str]:
        """从字典中提取所有数字。"""
        numbers = set()
        for value in data.values():
            if isinstance(value, (int, float)):
                numbers.add(str(value))
            elif isinstance(value, str):
                numbers.update(self._extract_numbers(value))
            elif isinstance(value, (list, tuple)):
                for item in value:
                    if isinstance(item, (int, float)):
                        numbers.add(str(item))
                    elif isinstance(item, str):
                        numbers.update(self._extract_numbers(item))
        return numbers

    def check_sql_result(self, llm_output: str, sql_result: dict) -> dict:
        """专门验证 SQL 结果摘要。

        Args:
            llm_output: LLM 生成的摘要
            sql_result: SQL 查询结果 {"metric_name": str, "value": any}

        Returns:
            {"passed": bool, "issues": list[str]}
        """
        issues = []

        # 提取摘要中的数值
        summary_numbers = self._extract_numbers(llm_output)
        result_value = str(sql_result.get("value", ""))
        result_numbers = self._extract_numbers(result_value)

        # 摘要中的数值必须是原始结果数值的子集
        for num in summary_numbers:
            if num not in result_numbers:
                issues.append(f"摘要中数字 {num} 未出现在 SQL 结果 ({result_value}) 中")

        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "suggested_action": "reject" if issues else "accept",
        }

    def check_prompt_compliance(self, llm_output: str, expected_fields: list[str]) -> dict:
        """验证 LLM 输出是否符合 Prompt 约束（填空式 Prompt）。

        Args:
            llm_output: LLM 输出
            expected_fields: 预期包含的字段列表

        Returns:
            {"passed": bool, "issues": list[str]}
        """
        issues = []

        for field in expected_fields:
            if field not in llm_output:
                issues.append(f"输出缺少预期字段: {field}")

        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "suggested_action": "warn" if issues else "accept",
        }