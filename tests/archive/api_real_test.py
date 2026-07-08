#!/usr/bin/env python3
"""真实 API 测试脚本 - 生成完整报告"""
import json
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path

BASE_URL = "http://127.0.0.1:8000"


def call_api(method, path, body=None):
    """调用 API 并返回状态码和响应体"""
    url = f"{BASE_URL}{path}"
    try:
        if body:
            data = json.dumps(body).encode('utf-8')
            req = urllib.request.Request(url, data=data, method=method)
            req.add_header('Content-Type', 'application/json')
        else:
            req = urllib.request.Request(url, method=method)

        with urllib.request.urlopen(req) as resp:
            resp_body = resp.read().decode('utf-8')
            return resp.status, resp_body
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8')
    except Exception as e:
        return 0, str(e)


def main():
    tests = [
        ("健康检查", "GET", "/api/v1/config/health", 200, None),
        ("列出规则", "GET", "/api/v1/config/rules", 200, None),
        ("获取规则", "GET", "/api/v1/config/rules/rule.eco.order_trade_success", 200, None),
        ("规则404", "GET", "/api/v1/config/rules/nonexistent", 404, None),
        ("列出表", "GET", "/api/v1/config/tables", 200, None),
        ("获取表", "GET", "/api/v1/config/tables/table.eco.order_detail", 200, None),
        ("表404", "GET", "/api/v1/config/tables/nonexistent", 404, None),
        ("列出本体", "GET", "/api/v1/config/ontologies", 200, None),
        ("获取本体", "GET", "/api/v1/config/ontologies/ont.entity.order", 200, None),
        ("本体404", "GET", "/api/v1/config/ontologies/nonexistent", 404, None),
        ("列出指标", "GET", "/api/v1/config/metrics", 200, None),
        ("指标404", "GET", "/api/v1/config/metrics/nonexistent", 404, None),
        ("同步预览", "POST", "/api/v1/config/sync/preview", 200, ["rule.eco.order_trade_success"]),
        ("同步DryRun", "POST", "/api/v1/config/sync/dry-run", 200, None),
        ("搜索", "GET", "/api/v1/query/search?q=order", 200, None),
        ("搜索空", "GET", "/api/v1/query/search", 200, None),
    ]

    results = []
    for name, method, path, expected, body in tests:
        status, resp_body = call_api(method, path, body)
        ok = status == expected
        results.append({
            "name": name,
            "method": method,
            "path": path,
            "expected": expected,
            "actual": status,
            "ok": ok,
            "body": resp_body
        })
        print(f"{'PASS' if ok else 'FAIL'}: {method} {path} => {status}")

    # 生成报告
    report_dir = Path("tests/reports")
    report_dir.mkdir(exist_ok=True)
    report_path = report_dir / "api_real_test_report.md"

    lines = []
    lines.append("# 语义层 API 真实测试报告\n")
    lines.append(f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    lines.append(f"> 基础 URL: {BASE_URL}\n")
    lines.append(f"> 测试方式: 读取现有 YAML 数据\n\n")

    passed = sum(1 for r in results if r["ok"])
    failed = len(results) - passed

    lines.append("## 摘要\n\n")
    lines.append(f"| 指标 | 数值 |\n")
    lines.append(f"|------|------|\n")
    lines.append(f"| 总用例 | {len(results)} |\n")
    lines.append(f"| PASS | {passed} |\n")
    lines.append(f"| FAIL | {failed} |\n")
    lines.append(f"| 通过率 | {passed/len(results)*100:.1f}% |\n\n")

    lines.append("## 详细结果\n\n")
    lines.append("| # | 方法 | 路径 | 说明 | 期望 | 实际 | 结果 |\n")
    lines.append("|---|------|------|------|------|------|------|\n")

    for i, r in enumerate(results, 1):
        status_icon = "PASS" if r["ok"] else "FAIL"
        lines.append(f"| {i} | `{r['method']}` | `{r['path']}` | {r['name']} | {r['expected']} | {r['actual']} | {status_icon} |\n")

    lines.append("\n## 请求与响应详情\n\n")

    for i, r in enumerate(results, 1):
        lines.append(f"### {i}. {r['name']}\n\n")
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

    print(f"\n报告已生成: {report_path}")
    print(f"通过: {passed}/{len(results)}")
    print(f"失败: {failed}/{len(results)}")


if __name__ == "__main__":
    main()
