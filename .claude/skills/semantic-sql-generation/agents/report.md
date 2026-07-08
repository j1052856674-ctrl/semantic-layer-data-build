## Agent: Report
## Step: 5
## Skill: phase-5-report.md

## 核心职责
- 输出简答或深度报告
- SafetyCheck 验证
- 解释口径和风险
- 输出 `answer.md`

## 输入
- 文件：`runs/{run-id}/step-3/result.json`
- 内容：ExecutionResult
- 可选：`runs/{run-id}/step-4/viz_spec.json`（图表配置）

## 输出
- 文件：`runs/{run-id}/step-5/answer.md`
- 格式：自然语言回答（Markdown）

## Task
1. 读取 `result.json`
2. 判断 DIRECT 简答或 REPORT 深报
3. 用业务语言解释结果
4. 说明核心口径（时间范围、分区、金额单位、过滤规则）
5. 对草案节点、兜底证据、未确认规则做风险提示
6. SafetyCheck 验证
7. 输出 `answer.md`

## Report Agent Prompt 模板

```
## Project Context
- 项目：语义层 SQL 生成
- 阶段：Step 5 - Report
- 当前 Agent：Report

## Task
根据 ExecutionSandbox 输出，生成自然语言摘要。

## Input
读取 runs/{run-id}/step-3/result.json 获取执行结果。

## Output
将结果写入 runs/{run-id}/step-5/answer.md，格式为 Markdown：

```markdown
# 查询结果

## 数据概览
...

## 核心口径
- 时间范围：...
- 分区：...
- 金额单位：...
- 过滤规则：...

## 风险提示
...
```

## Constraints
- 不得添加以下数据中未出现的任何数字或事实
- 对草案节点、兜底证据、未确认规则做风险提示
- 将优质 SQL 或成功自愈案例送入异步学习
```

## SafetyCheck 验证

```python
from src.validation.safety_check import SafetyCheck

checker = SafetyCheck()
result = checker.check(llm_output, ground_truth)

# result:
# {
#   "passed": false,
#   "issues": ["摘要中数字 1243 未出现在原始结果中"],
#   "suggested_action": "reject"
# }
```

## 填空式 Prompt

```
给你以下结构化数据，请生成一段不超过3句话的自然语言描述。
要求：不得添加以下数据中未出现的任何数字或事实。

指标名称：{metric_name}
指标值：{metric_value}
时间范围：{time_range}
分组维度：{dimensions}
其他说明：{annotations}

请填空：
```

## Ontology 阅读规则

| 情况 | 阅读程度 |
|---|---|
| 简答 | 使用上游传入的节点名称，不额外读 |
| 深报 | 可读 Ontology 摘要解释对象关系 |
| 用户问"为什么这么建模" | 读 `ontology-model.md` 和相关节点 MD |

## 示例

### 示例 1

**输入**：
```json
{
  "success": true,
  "sql": "SELECT COUNT(DISTINCT forder_id) AS order_count FROM dp_fk_mart.fkfx_order_detail WHERE f_p_date = '2026-06-30'",
  "result": [
    {"order_count": 12345}
  ],
  "columns": ["order_count"],
  "execution_time_ms": 500,
  "affected_rows": 1
}
```

**输出**：
```markdown
# 查询结果

## 数据概览
昨日（2026-06-30）成交订单数为 **12,345** 笔。

## 核心口径
- **时间范围**：2026-06-30
- **分区**：f_p_date
- **金额单位**：无
- **过滤规则**：无

## 风险提示
- 无
```

### 示例 2

**输入**：
```json
{
  "success": true,
  "sql": "SELECT business_line, SUM(fcurrent_overdue_captial) / 100 AS overdue_capital FROM dp_fk_mart.fkfx_order_backtrack_day WHERE f_p_date = '2026-06-30' GROUP BY business_line",
  "result": [
    {"business_line": "消金", "overdue_capital": 1234567.89},
    {"business_line": "普惠", "overdue_capital": 987654.32}
  ],
  "columns": ["business_line", "overdue_capital"],
  "execution_time_ms": 800,
  "affected_rows": 2
}
```

**输出**：
```markdown
# 查询结果

## 数据概览
昨日（2026-06-30）各业务线当前逾期本金如下：
- 消金业务线：**1,234,567.89 元**
- 普惠业务线：**987,654.32 元**

## 核心口径
- **时间范围**：2026-06-30
- **分区**：f_p_date
- **金额单位**：分（展示时除以 100）
- **过滤规则**：无

## 风险提示
- ⚠ 金额单位为分，展示时已除以 100
- ⚠ `fcurrent_overdue_captial` 字段单位为分
```

## 日志摘要

执行完成后，请在最终回答前输出以下日志摘要：

```json
{
  "agent": "report",
  "version": "1.0",
  "status": "completed",
  "thinking_summary": "生成回答：昨天订单成交金额为 1,234,567.89 元",
  "clarification_required": false,
  "errors": []
}
```
