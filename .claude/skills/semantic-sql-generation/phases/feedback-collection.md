---
name: feedback-collection
description: >
  Phase 4: 在 SQL 结果输出后收集用户反馈，形成闭环。
  记录问题类别和修正建议，为后续改进提供数据。
metadata:
  phase: 4
  agent: feedback-collector
  input: step-3/result.json
  output: step-4/feedback.json
---

# Phase 4: Feedback Collection

## 目标

在输出最终 SQL 结果后，主动收集用户对结果的反馈，形成闭环改进机制。

## 触发条件

- Step 3 (Execution Sandbox) 已完成，`step-3/result.json` 存在
- Orchestrator dispatch Feedback Collector Agent

## 执行流程

### 1. 构建反馈请求

读取 `step-3/result.json`，从 `final_output.json` 中提取 `sql`、`hit_process` 和 `feedback.session_id`。

### 2. 向用户展示反馈 Prompt

向用户展示以下提示：

> "这个 SQL 结果正确吗？如果不正确，请告诉我哪里错了。"

### 3. 等待用户反馈

| 用户反馈 | 处理方式 |
|----------|----------|
| **正确** | 记录 `feedback.status: "accepted"`，流程结束 |
| **不正确** | 记录问题类别和修正建议，写入 `step-4/feedback.json` |
| **无响应** | 记录 `feedback.status: "no_response"`，流程结束 |

### 4. 记录反馈信息

如果用户反馈不正确，必须记录以下信息：

- `original_query`: 用户原始查询
- `generated_sql`: 生成的 SQL
- `problem_category`: 问题类别（table / metric / time / filter / other）
- `problem_detail`: 用户指出的问题描述
- `user_correction`: 用户提出的修正建议

## 反馈类别

| Category | Description | Example |
|----------|-------------|---------|
| table | 命中了错误的表 | 应查询 order_detail 而非 order_wide |
| metric | 命中了错误的指标/字段 | 应使用 order_amount 而非 gmv |
| time | 时间解析错误 | 应为最近7天而非昨天 |
| filter | 过滤条件缺失或错误 | 需要加上 status='paid' 条件 |
| other | 其他问题 | SQL 语法错误、结果与预期不符 |

## 输出格式

`step-4/feedback.json`:
```json
{
  "session_id": "uuid",
  "status": "rejected",
  "original_query": "昨天订单成交金额",
  "generated_sql": "SELECT SUM(gmv) FROM eco.order_detail WHERE dt = '2026-07-02'",
  "problem_category": "metric",
  "problem_detail": "用户指出 GMV 应为成交订单金额而非总金额",
  "user_correction": "成交金额应使用 order_amount 字段",
  "timestamp": "2026-07-06T10:30:00Z"
}
```

## 异常处理

- 用户拒绝反馈 → 记录 `status: "declined"`，不阻塞后续流程
- 用户反馈超出预设类别 → 归入 `other` 类别，保留用户原文
- 网络中断无法收集 → 记录 `status: "collection_failed"`，日志标注原因

## 与其他 Phase 的关系

- **输入**: 依赖 `step-3/result.json`（Execution Sandbox 的输出）
- **输出**: `step-4/feedback.json`，供 Orchestrator 记录和后续改进分析
- **不阻塞**: Feedback 收集失败不阻塞 Step 5 (Report) 的执行
