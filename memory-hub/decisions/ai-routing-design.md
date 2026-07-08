---
name: ai-routing-design
description: AI 问数路由设计决策——_ai-routing.md 作为 AI Agent 与语义层之间的导航层
metadata:
  type: decision
  created: 2026-06-16
  bridge: true
---

# AI 问数路由设计

## 背景

语义层 MD 文件是给人阅读的（字段语义、业务规则、指标口径），但 AI Agent 做 text-to-SQL 时需要的是**可机器匹配的导航层**——从自然语言关键词快速定位到正确的表和字段。

## 决策

创建 `data/_ai-routing.md`，作为 AI Agent 与语义层之间的路由层。

### 设计原则

1. **关键词匹配优先**：AI 从用户自然语言中提取关键词，按路由表定位，而非理解大段自然语言
2. **结构化表格**：所有路由信息用表格呈现，AI 可用 grep/keyword 匹配定位
3. **不重复 MD 细节**：路由表只做导航，详情指向对应表 MD 文件
4. **业务规则显式化**：阈值、过滤条件、单位约定以 SQL 表达式形式给出，AI 可直接嵌入

### 文件结构（8 章）

| 章节 | 内容 | 用途 |
|------|------|------|
| 一、目录导航 | 域→表→物理表 映射 + 跨域关系 | AI 初始化时加载，建立全局视图 |
| 二、关键词→表路由 | 自然语言关键词 → 目标表 | 意图识别后定位表 |
| 三、关键词→字段路由 | 自然语言关键词 → 物理字段名 | 生成 SELECT/WHERE 时使用 |
| 四、指标口径速查 | 11 个指标 → SQL 模板 | 聚合查询直接套用 |
| 五、时间/分区速查 | 分区策略 → WHERE 模板 | 确保分区过滤 |
| 六、业务规则速查 | 阈值/过滤条件 → SQL 表达式 | 确保业务规则正确应用 |
| 七、跨域联合查询 | JOIN 模板 | 跨表关联时参考 |
| 八、AI 使用约定 | system prompt 规则 | 直接嵌入 Agent 指令 |

### AI 使用流程

```
用户: "这个用户逾期了多久"
  ↓
AI 提取关键词: "逾期"
  ↓
查 §二 路由表: "逾期" → 用户账单宽表
  ↓
查 §三 字段路由: "逾期天数" → fcurrent_overdue_day
  ↓
查 §五 分区: f_p_date, T0
  ↓
生成 SQL:
  SELECT fuid, fcurrent_overdue_day
  FROM dp_fk_mart.fkfx_order_backtrack_day
  WHERE fuid = {uid}
  AND f_p_date = '{T0_DATE}'
```