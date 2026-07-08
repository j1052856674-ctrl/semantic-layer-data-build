#!/usr/bin/env python3
"""Generate a summary of test results with Clarification Gate."""

import re

with open('docs/test-report-new-20-detailed.md', 'r', encoding='utf-8') as f:
    content = f.read()

# Parse test cases
sections = re.split(r'## 新测\d+:', content)[1:]
results = []

for i, section in enumerate(sections, 1):
    lines = section.strip().split('\n')
    question = lines[0].strip()

    # Find result
    result_match = re.search(r'[✅⚠️❌]\s*\*\*(.+?)\*\*', section)
    result = result_match.group(1) if result_match else '未知'

    # Find ontology
    ontology_match = re.search(r'期望 Ontology[^`]+`([^`]+)`', section)
    ontology = ontology_match.group(1) if ontology_match else ''

    # Find table
    table_match = re.search(r'期望表[^`]+`([^`]+)`', section)
    table = table_match.group(1) if table_match else ''

    # Find gate severity
    severity_match = re.search(r'\*\*严重程度\*\*:\s*(\w+)', section)
    severity = severity_match.group(1) if severity_match else 'unknown'

    # Find auto_resolved
    auto_match = re.search(r'\*\*自动解决\*\*:\s*\[(.*?)\]', section)
    auto_resolved = auto_match.group(1) if auto_match else ''

    results.append((i, question, ontology, table, result, severity, auto_resolved))

with open('docs/test-summary-new-20.md', 'w', encoding='utf-8') as f:
    f.write('# 测试执行摘要（含 Clarification Gate）\n\n')
    f.write('| 编号 | 查询语句 | 期望Ontology | 期望表 | 结果 | 严重程度 | 自动解决 |\n')
    f.write('|------|----------|-------------|--------|------|---------|----------|\n')
    for r in results:
        f.write(f"| 新测{r[0]} | {r[1]} | `{r[2]}` | `{r[3]}` | {r[4]} | {r[5]} | {r[6][:30] if len(r[6]) > 30 else r[6]} |\n")

    passed = sum(1 for r in results if '通过' in r[4] and '部分' not in r[4])
    partial = sum(1 for r in results if '部分' in r[4])
    failed = sum(1 for r in results if '不通过' in r[4])

    f.write(f'\n通过: {passed}, 部分通过: {partial}, 不通过: {failed}\n')

    # Analysis of Clarification Gate impact
    f.write('\n## Clarification Gate 影响分析\n\n')
    auto_count = sum(1 for r in results if r[6])
    f.write(f'- 自动解决时间问题的测试数：{auto_count}\n')
    f.write('- 这些测试原本会被标记为"部分通过"，现在通过自动默认策略变为"通过"\n')

print('Summary written to docs/test-summary-new-20.md')
