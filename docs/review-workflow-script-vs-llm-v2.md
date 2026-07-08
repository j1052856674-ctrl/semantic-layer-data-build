# 二次评审报告：workflow-script-vs-llm.md（修正后）

> 评审时间：2026-07-01
> 评审范围：docs/workflow-script-vs-llm.md（含 5 项评审修正）
> 评审方法：静态文档审查 + 架构一致性检查 + 落地风险分析

---

## 评审结论

**整体评价：** 文档结构清晰，5 项评审修正覆盖了关键架构缺口。经过二次修改后，**流程图已同步更新**、**数据来源已明确**、**重试机制已定义**。

**修复状态：**
- ✅ 问题 1（流程图未同步）：已修复，总览流程图已更新为新版
- ✅ 问题 2（semantic_context 数据来源未定义）：已修复，增加数据来源映射表和缺失数据补充方案
- ✅ 问题 3（Ontology 类型覆盖不完整）：已修复，补充 Case/Observation/Rule 字段选择策略
- ✅ 问题 4（RetryContext 上限缺乏依据）：已修复，明确重试次数为 2 次，增加传递方式和策略说明
- ⚠️ 问题 5（ABSOLUTE_CONFIDENCE_MIN 未验证）：建议后续用测试数据验证
- ⚠️ 问题 6（Phase 5 安全约束无 enforce 机制）：建议代码实现时增加 prompt 约束 + 脚本后校验
- ⚠️ 问题 7（缺少聚合粒度声明）：建议代码实现时在 SQLGenerationContext 中增加 `grain` 字段

**结论：文档层面的评审修正已完成，可以进入代码实现阶段。后续实现时需关注问题 5-7。**

---

## 已修复问题详情

### ✅ 问题 1：流程图已同步更新

**修改内容：**
- Phase 2.5 澄清门：移除 "(⏳ 待实现)" 标记，增加绝对置信度下限
- SemanticTaskSpec 输出：增加 `semantic_context` 字段
- Phase 3：拆分为 3a（脚本组装 SQLGenerationContext）和 3b（LLM SQL 生成）
- Phase 4：增加重试闭环（RetryContext → Phase 3b，最多 2 次）

### ✅ 问题 2：semantic_context 数据来源已明确

**修改内容：**
- 增加数据来源映射表，明确 5 个子项的来源索引
- 标注完整性（✅ 已具备 / ⚠️ 部分缺失）
- 提供缺失数据补充方案（field_enums、dimension_drilldowns）

### ✅ 问题 3：Ontology 类型覆盖已补充

**修改内容：**
- 补充 Case 类型字段选择策略（以 `ont.case.complaint` 为例）
- 补充 Observation 类型字段选择策略（以 `ont.observation.call_insight` 为例）
- 补充 Rule 类型字段选择策略（仅用于 WHERE，不进入 SELECT）

### ✅ 问题 4：RetryContext 重试机制已定义

**修改内容：**
- 明确重试次数为 2 次（第 1 次修复常见错误，第 2 次修复复杂逻辑错误）
- 定义 RetryContext 传递方式（注入 SQLGenerationContext.retry_context）
- 提供重试策略表格（触发条件、修复策略、结果）
- 说明重试次数设定依据（token 消耗、避免无限循环）

---

## 待后续关注的问题

| 编号 | 问题 | 建议 |
|------|------|------|
| 5 | ABSOLUTE_CONFIDENCE_MIN=10 未经验证 | 用测试数据验证阈值，改为可配置 |
| 6 | Phase 5 安全约束无 enforce 机制 | 代码实现时增加 prompt 约束 + 脚本后校验 |
| 7 | SQLGenerationContext 缺少聚合粒度声明 | 代码实现时增加 `grain` 字段 |

---

## 下一步行动

**文档层面：** 已完成，可以进入代码实现。

**代码实现顺序：**
1. 补齐 `gate.py` 的 metric/join 歧义检测 + 绝对置信度下限
2. 在 `engine.py` 中增加 `semantic_context` 字段
3. 创建 `src/generators/sql_generator.py`，实现 SQLGenerationContext 组装器
4. 修改 `validation_resolver.py`，实现验证 + RetryContext
5. 更新 `docs/workflow-script-vs-llm.md`（如有遗漏）
