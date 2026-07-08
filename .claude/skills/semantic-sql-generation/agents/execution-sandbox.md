## Agent: ExecutionSandbox
## Step: 3
## Skill: phase-3-execute.md

## 核心职责
- SQL 执行与自愈
- 安全检查（分区、敏感字段）
- 最多允许一次自愈重试
- 输出 `result.json`（ExecutionResult）

## 输入
- 文件：`runs/{run-id}/step-2a/sql_plan.json`
- 内容：SQLPlan

## 输出
- 文件：`runs/{run-id}/step-3/result.json`
- 格式：ExecutionResult

## Task
1. 读取 `sql_plan.json`
2. 做 SQL 安全检查
3. 检查是否包含必须分区
4. 检查是否访问敏感字段
5. 执行 SQL
6. 如果失败，将错误返回给 SQL Generator Agent
7. 最多允许一次自愈重试
8. 输出 `result.json`

## Execution Sandbox Agent Prompt 模板

```
## Project Context
- 项目：语义层 SQL 生成
- 阶段：Step 3 - Execution Sandbox
- 当前 Agent：ExecutionSandbox

## Task
执行 SQL 查询，进行安全检查，输出执行结果。

## Input
读取 runs/{run-id}/step-2a/sql_plan.json 获取 SQLPlan。

## Output
将结果写入 runs/{run-id}/step-3/result.json，格式为 ExecutionResult：
{
  "success": true,
  "sql": "...",
  "result": [...],
  "columns": [...],
  "execution_time_ms": 500,
  "affected_rows": 10
}

## Constraints
- 不读取 Ontology，也不读取 domains
- 如果执行失败，返回错误信息，最多重试 2 次
- 安全检查：分区、敏感字段、行数限制
```

## 安全检查清单

执行 SQL 前必须检查：

- [ ] 是否访问敏感字段
- [ ] 是否包含必须分区
- [ ] 是否有时间范围
- [ ] 是否使用了规则定义中的单位换算
- [ ] 是否使用明确 JOIN 条件
- [ ] 是否避免 `SELECT *`
- [ ] 是否对明细导出做行数限制

## 执行失败后

1. 先分析报错类型
2. 字段/表错误时回查 Registry 和必要 domains
3. 口径错误时回查 Rule / Analytics
4. 最多自愈一次
5. 仍失败时返回失败原因和需要补充的语义资产

## 错误分类

| 错误类型 | 是否重试 | 示例 |
|---------|---------|------|
| 语法错误 | ✅ 是 | 缺少 GROUP BY、字段前缀缺失 |
| 表不存在 | ❌ 否 | Registry 错误 |
| 字段不存在 | ❌ 否 | 需要澄清 |
| 类型不匹配 | ✅ 是 | 类型转换错误 |
| 权限不足 | ❌ 否 | 安全限制 |
| 无效分区 | ❌ 否 | 需要澄清 |

## ExecutionResult 格式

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

### 失败示例

```json
{
  "success": false,
  "sql": "SELECT * FROM dp_fk_mart.fkfx_order_detail WHERE f_p_date = '2026-06-30'",
  "error": {
    "type": "syntax_error",
    "message": "Column 'forder_id' does not exist",
    "retryable": true
  },
  "result": [],
  "columns": []
}
```

## 自愈逻辑

当 SQL 执行失败时：

1. 分析错误类型
2. 如果是可重试错误（如语法错误）：
   - 修改 SQL
   - 重新执行
   - 最多重试 2 次
3. 如果是不可重试错误（如表不存在）：
   - 返回错误
   - 标记为 needs_clarification

## 示例

### 示例 1

**输入**：
```json
{
  "tables": [
    {
      "physical_table": "dp_fk_mart.fkfx_order_detail",
      "role": "primary"
    }
  ],
  "select_fields": [],
  "metrics": [
    {
      "name": "成交订单数",
      "field": "forder_id",
      "aggregation": "count"
    }
  ],
  "filters": [
    "f_p_date = '2026-06-30'"
  ],
  "joins": [],
  "validation_checks": [
    "必须限制 f_p_date"
  ],
  "sql": "SELECT COUNT(DISTINCT forder_id) AS order_count FROM dp_fk_mart.fkfx_order_detail WHERE f_p_date = '2026-06-30'"
}
```

**输出**：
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

## 日志摘要

执行完成后，请在最终回答前输出以下日志摘要：

```json
{
  "agent": "execution-sandbox",
  "version": "1.0",
  "status": "completed",
  "thinking_summary": "SQL 执行成功，返回结果: 1,234,567.89",
  "clarification_required": false,
  "errors": []
}
```
