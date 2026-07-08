"""Shadow Test Runner —— 灰度/影子测试运行器。

v3.1 新增：
- 历史问句回放
- 输出对比（退化检测）
- Registry/Prompt 变更前自动验证
"""

import json
import sys
from datetime import datetime
from pathlib import Path

# Support running from project root
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR.parent.parent))

from src.core.engine import ResolutionEngine


class ShadowTestRunner:
    """灰度/影子测试运行器。"""

    def __init__(self, registry_version: str = "current", baseline_version: str = "baseline"):
        self.registry_version = registry_version
        self.baseline_version = baseline_version
        self.engine = ResolutionEngine()

    def run(self, test_cases: list[dict]) -> dict:
        """运行影子测试并生成报告。

        Args:
            test_cases: [{"question": str, "expected_ontology": str, "expected_table": str}, ...]

        Returns:
            {
                "total": int,
                "regressions": int,
                "improvements": int,
                "unchanged": int,
                "results": list,
            }
        """
        results = []
        regressions = 0
        improvements = 0
        unchanged = 0

        for case in test_cases:
            # 运行当前版本
            new_result = self._run_case(case)

            # 对比（简化版：实际应对比基线结果）
            diff = self._compare(case, new_result)

            if diff["regression"]:
                regressions += 1
            elif diff["improvement"]:
                improvements += 1
            else:
                unchanged += 1

            results.append({
                "question": case["question"],
                "expected": {
                    "ontology": case.get("expected_ontology", ""),
                    "table": case.get("expected_table", ""),
                },
                "actual": new_result,
                "diff": diff,
            })

        return {
            "total": len(test_cases),
            "regressions": regressions,
            "improvements": improvements,
            "unchanged": unchanged,
            "results": results,
        }

    def _run_case(self, case: dict) -> dict:
        """运行单个测试用例。"""
        try:
            spec = self.engine.resolve(case["question"])
            return {
                "ontology_targets": [t["node"] for t in spec.get("ontology_targets", [])],
                "tables": [t["physical_table"] for t in spec.get("mapping_targets", {}).get("tables", [])],
                "fields": [f["field"] for f in spec.get("mapping_targets", {}).get("fields", [])],
                "clarification_required": spec.get("clarification", {}).get("required", False),
                "gate_severity": spec.get("clarification", {}).get("gate_result", {}).get("severity", "pass"),
            }
        except Exception as e:
            return {
                "error": str(e),
                "ontology_targets": [],
                "tables": [],
                "fields": [],
            }

    def _compare(self, case: dict, new_result: dict) -> dict:
        """对比新旧版本结果。

        当前为简化版，实际应加载基线结果进行对比。
        """
        expected_ontology = case.get("expected_ontology", "")
        expected_table = case.get("expected_table", "")

        ontology_ok = expected_ontology in new_result.get("ontology_targets", [])
        table_ok = expected_table in new_result.get("tables", [])

        # 判定退化/改进
        regression = not (ontology_ok and table_ok)
        improvement = ontology_ok and table_ok

        return {
            "regression": regression,
            "improvement": improvement,
            "ontology_ok": ontology_ok,
            "table_ok": table_ok,
        }

    def generate_report(self, results: dict) -> str:
        """生成测试报告。"""
        lines = []
        lines.append("# 灰度/影子测试报告\n")
        lines.append(f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        lines.append(f"> Registry 版本: {self.registry_version}\n")
        lines.append(f"> 基线版本: {self.baseline_version}\n\n")

        lines.append("## 总体结果\n\n")
        lines.append(f"| 指标 | 数值 |\n")
        lines.append(f"|------|------|\n")
        lines.append(f"| 总用例数 | {results['total']} |\n")
        lines.append(f"| 退化 | {results['regressions']} |\n")
        lines.append(f"| 改进 | {results['improvements']} |\n")
        lines.append(f"| 不变 | {results['unchanged']} |\n")
        lines.append(f"| **退化率** | **{results['regressions'] / max(results['total'], 1) * 100:.1f}%** |\n\n")

        lines.append("## 详细结果\n\n")
        for r in results["results"]:
            lines.append(f"### {r['question']}\n\n")
            lines.append(f"- **期望 Ontology**: `{r['expected']['ontology']}`\n")
            lines.append(f"- **期望表**: `{r['expected']['table']}`\n")
            lines.append(f"- **实际 Ontology**: `{', '.join(r['actual'].get('ontology_targets', []))}`\n")
            lines.append(f"- **实际表**: `{', '.join(r['actual'].get('tables', []))}`\n")
            lines.append(f"- **退化**: {r['diff']['regression']}\n")
            lines.append(f"- **改进**: {r['diff']['improvement']}\n\n")

        return "\n".join(lines)


def main():
    """主入口：运行影子测试。"""
    import argparse

    parser = argparse.ArgumentParser(description="Shadow Test Runner")
    parser.add_argument("--cases", required=True, help="测试用例 JSONL 文件")
    parser.add_argument("--output", help="输出报告文件（默认 stdout）")
    args = parser.parse_args()

    # 加载测试用例
    test_cases = []
    with open(args.cases, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                test_cases.append(json.loads(line))

    # 运行测试
    runner = ShadowTestRunner()
    results = runner.run(test_cases)

    # 生成报告
    report = runner.generate_report(results)

    # 输出报告
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"报告已写入: {args.output}")
    else:
        print(report)

    # 如果有退化，返回非零退出码
    if results["regressions"] > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()