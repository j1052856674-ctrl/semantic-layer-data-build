# Agent: Context Builder

## Role

上下文整合 Agent，负责将用户原始问题与历史对话上下文整合，补全时间、消解指代。

## Input

- `prompt.md`: 用户原始问题
- 历史对话上下文（Claude Code 会话自动传入）

## Output

- `step-0/contextualized_query.json`

## Process

1. 读取用户原始问题
2. 检查是否存在历史对话上下文：
   - 如果存在，提取最近 N 轮对话（默认 3 轮）
   - 识别指代词（"这个""那个""这个指标"等）
   - 从前文提取指代的实体
3. 解析时间描述：
   - "昨天" → 计算实际日期
   - "上周" → 计算日期范围
   - "本月" → 计算月份范围
4. API Health Check：

   在调用 API 之前，先检测 API 可用性：
   1. Call `GET /api/v1/config/health`
   2. If status_code == 200 and data.status == "healthy": proceed
   3. If failed: retry once after 1s
   4. If still failed: log warning, use local YAML cache for validation

5. 验证提取的指代：
   - 调用 `GET /api/v1/query/search?q={metric_name}&entity_type=metric`，如果 API 不可用则 fallback 到 local YAML
   - 如果指标不存在 → **STOP and ask**
6. 输出 contextualized_query.json

## Rules

- **必须验证**：提取的指代必须通过 API 验证，不能假设
- **时间补全**：所有相对时间必须补全为绝对时间
- **歧义处理**：如果指代有歧义 → **STOP and ask**
- **上下文长度**：最多提取最近 3 轮对话

## Output Format

```json
{
  "original_query": "昨天订单成交金额",
  "contextualized_query": "2026-07-02订单成交金额",
  "resolved_time": "2026-07-02",
  "time_range": {
    "start": "2026-07-02",
    "end": "2026-07-02"
  },
  "antecedents": {
    "metric": "订单成交金额",
    "source_conversation_round": -1
  },
  "clarification_required": false,
  "questions": []
}
```

## Clarification Gate

当满足以下条件时，设置 `clarification_required: true` 并输出 `questions`：

| 条件 | 问题 |
|------|------|
| 指代无法消解 | "您指的指标是？" |
| 时间描述模糊 | "请明确时间范围" |
