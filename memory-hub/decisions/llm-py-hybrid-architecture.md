---
name: llm-py-hybrid-architecture
description: LLM + py 混合架构决策——从纯 py 脚本升级为 LLM 语义理解 + py 确定性执行的混合架构
metadata:
  type: decision
  created: 2026-07-01
  bridge: true
---

# LLM + py 混合架构决策

## 决策编号

DECISION-2026-0701-001

## 背景

v2.9 采用纯 py 脚本实现语义解析：

- `keyword_parser.py` —— CJK 分词 + 正则提取关键词
- `routing_matcher.py` —— 关键词 → Ontology 节点匹配
- `metric_matcher.py` —— 关键词 → 指标匹配

**痛点**：
1. 同义词覆盖不足（"逾期"、"超期"、"晚还"）
2. 意图理解受限（复杂问句）
3. 维护成本高（每新增业务概念要改 parser + matcher）
4. 歧义处理死板（固定阈值）

## 决策

采纳 **LLM + py 混合架构**：

| 任务 | 负责方 | 原因 |
|------|--------|------|
| 意图识别 | **LLM（Skill）** | Claude 执行 Skill 完成语义理解 |
| 同义词归一 | **LLM（Skill）** | 语义等价词自动归一 |
| 复杂时间解析 | **LLM（Skill）** | "上周一到周三" 需要理解 |
| 简单时间解析 | **py** | 确定性强 |
| Registry 查询 | **py** | 确定性查询 |
| SQL 生成 | **LLM（Skill）**（受约束） | 灵活拼装 |
| SQL 验证 | **py** | 确定性规则 |
| EXPLAIN 解析 | **py** | 结构化提取 |
| 自然语言翻译 | **LLM（Skill）**（受约束） | 灵活表达 |

### 关键澄清（2026-07-01）

**之前理解有误**：以为 LLM 解析需要调用外部 API（OpenAI / Anthropic）。

**正确理解**：
- **LLM 解析由 Skill 完成**：`.claude/skills/llm-semantic-parse/SKILL.md` 定义 Prompt 和输出格式
- **Claude 执行 Skill**：在对话中直接完成语义解析，输出 StructuredIntent JSON
- **py 接收 JSON**：`src/core/engine.py` 读取 StructuredIntent，继续执行 Registry 查询
- **py 回退**：当 Skill 不可用或置信度低时，回退到 `py_semantic_parser.py`

## 核心原则

1. **LLM 负责理解，py 负责执行**
2. **脚本兜底**：LLM 不可用时回退到 py
3. **结构化输出**：LLM 输出必须是 JSON，禁止自由文本
4. **可验证**：LLM 输出必须经过 py 验证

## 新增模块

- `.claude/skills/llm-semantic-parse/SKILL.md` — LLM 语义解析 Skill（Prompt + few-shot）
- `src/parsers/py_semantic_parser.py` — py 语义解析器（回退用）

## 保留模块

- `src/core/engine.py` — 主引擎（接收 Skill 输出，继续执行 Registry 查询）
- `src/clarification/gate.py` — 保持不变
- `src/generators/sql_generator.py` — 保持不变
- `src/resolvers/validation_resolver.py` — 保持不变
- `src/output/sql_explainer.py` — 保持不变

## 风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| LLM 幻觉 | 高 | 结构化输出 + py 验证 + Retry |
| LLM 不可用 | 中 | py 回退机制 |
| Token 成本高 | 中 | 缓存、批量处理 |
| 延迟增加 | 中 | 异步、预解析 |

## 参考文档

- [docs/llm-py-hybrid-architecture-v3.md](../../docs/llm-py-hybrid-architecture-v3.md)
- [memory-hub/arch/architecture-map.md](architecture-map.md)
