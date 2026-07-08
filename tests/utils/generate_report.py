#!/usr/bin/env python3
"""生成真实 API 测试报告"""
import json
from datetime import datetime
from pathlib import Path

def main():
    results = []
    with open("/tmp/api_results.txt", "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split("|", 7)
            if len(parts) >= 7:
                idx, method, path, name, expected, actual, status = parts[:7]
                body = parts[7] if len(parts) > 7 else ""
                results.append({
                    "idx": idx, "method": method, "path": path, "name": name,
                    "expected": expected, "actual": actual, "status": status,
                    "body": body
                })

    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    total = len(results)

    report_dir = Path("tests/reports")
    report_dir.mkdir(exist_ok=True)
    report_path = report_dir / "api_real_test_report.md"

    lines = []
    lines.append("# 语义层 API 真实测试报告\n")
    lines.append(f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    lines.append(f"> 基础 URL: http://127.0.0.1:8000\n")
    lines.append(f"> 测试方式: 读取现有 YAML 数据\n\n")

    lines.append("## 摘要\n\n")
    lines.append(f"| 指标 | 数值 |\n")
    lines.append(f"|------|------|\n")
    lines.append(f"| 总用例 | {total} |\n")
    lines.append(f"| PASS | {passed} |\n")
    lines.append(f"| FAIL | {failed} |\n")
    lines.append(f"| 通过率 | {passed/total*100:.1f}% |\n\n")

    lines.append("## 详细结果\n\n")
    lines.append("| # | 方法 | 路径 | 说明 | 期望 | 实际 | 结果 |\n")
    lines.append("|---|------|------|------|------|------|------|\n")

    for r in results:
        status_icon = "PASS" if r["status"] == "PASS" else "FAIL"
        lines.append(f"| {r['idx']} | `{r['method']}` | `{r['path']}` | {r['name']} | {r['expected']} | {r['actual']} | {status_icon} |\n")

    lines.append("\n## 请求与响应详情\n\n")

    for r in results:
        lines.append(f"### {r['idx']}. {r['name']}\n\n")
        lines.append(f"**请求**: `{r['method']}` `{r['path']}`\n\n")
        lines.append(f"**响应** (HTTP {r['actual']}):\n\n")
        try:
            body_json = json.loads(r["body"])
            lines.append(f"```json\n{json.dumps(body_json, ensure_ascii=False, indent=2)}\n```\n\n")
        except:
            lines.append(f"```\n{r['body'][:500]}\n```\n\n")
        lines.append("---\n\n")

    with open(report_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    print(f"报告已生成: {report_path}")
    print(f"通过: {passed}/{total}")
    print(f"失败: {failed}/{total}")

if __name__ == "__main__":
    main()
