# 语义层 Text-to-SQL v3.0 — LLM + py 混合架构方案

> 状态：方案待评审
> 作者：AI Agent
> 日期：2026-07-01

---

## 1. 问题陈述

当前 Runtime（v2.9）采用**纯 py 脚本**实现语义解析：

- `keyword_parser.py` —— CJK 分词 + 正则提取关键词
- `routing_matcher.py` —— 关键词 → Ontology 节点匹配
- `metric_matcher.py` —— 关键词 → 指标匹配
- `time_parser.py` —— 正则匹配时间词

**痛点**：
1. **同义词覆盖不足**："逾期天数"、"超期天数"、"晚还天数" 需要手动映射
2. **意图理解受限**：无法处理复杂问句（如"查询授信通过且成交的订单"）
3. **维护成本高**：每新增一个业务概念，要改 parser + matcher + registry
4. **歧义处理死板**：阈值固定（`AMBIGUITY_SCORE_DIFF=2`），无法根据上下文动态调整

---

## 2. 目标架构（LLM + py 混合）

### 2.1 核心原则

| 原则 | 说明 |
|------|------|
| **LLM 负责理解，py 负责执行** | LLM 做语义理解（意图、实体、时间、歧义），py 做确定性操作（查表、字段映射、SQL 组装、验证） |
| **脚本兜底** | LLM 不可用或置信度低时，回退到 py 脚本 |
| **结构化输出** | LLM 输出必须是可以被 py 解析的结构化数据（JSON），禁止自由文本 |
| **可验证** | LLM 输出必须经过 py 验证，验证失败触发 Retry |

### 2.2 新数据流

```
用户问句
  │
  ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 1: LLM 语义解析（新）                                  │
│  ├─ 意图识别（查询/统计/对比）                                │
│  ├─ 实体提取（Ontology 节点、指标、维度）                    │
│  ├─ 时间解析（昨天/本月/最近7天/...）                         │
│  ├─ 同义词归一（逾期天数 ↔ 超期天数）                        │
│  └─ 置信度评分                                              │
│     LLM 输出: StructuredIntent {                            │
│       intent, entities, time_context, metrics, dimensions,  │
│       confidence, raw_llm_output                            │
│     }                                                       │
└─────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 2: py 确定性执行（保留 + 增强）                        │
│  ├─ Registry 查询（查表、查字段、查规则）                    │
│  ├─ 表排序（scenario_profile / runtime_priority）          │
│  ├─ JOIN 路径解析                                           │
│  └─ 规则匹配（rule_index）                                   │
│     py 输出: SemanticTaskSpec（保持不变）                    │
└─────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 2.5: Clarification Gate（保留）                        │
│  ├─ 时间豁免（latest_snapshot_default）                      │
│  ├─ 歧义检测（Ontology/表/指标/JOIN）                        │
│  └─ 阻断/警告/自动默认                                       │
└─────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 3: SQLGenerationContext 组装（保留）                  │
│  └─ 组装 SQLGenerationContext                                │
└─────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 4: SQL 生成 + 验证（LLM + py 混合）                    │
│  ├─ LLM: 根据 SQLGenerationContext 生成 SQL                  │
│  ├─ py: 语法验证、分区检查、聚合一致性                       │
│  └─ RetryContext: 验证失败 → 自动重试（最多2次）             │
└─────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 5: 安全输出（保留）                                    │
│  ├─ py: EXPLAIN 解析（cost/rows/key）                        │
│  ├─ LLM: 结构化指标 → 自然语言翻译（受约束）                  │
│  └─ SafetyCheck: 验证 LLM 未编造数据                         │
└─────────────────────────────────────────────────────────────┘
```

### 2.3 LLM vs py 分工矩阵

| 任务 | 负责方 | 原因 |
|------|--------|------|
| 意图识别 | **LLM** | 需要理解自然语言语义 |
| 同义词归一 | **LLM** | "逾期"、"超期"、"晚还" 是语义等价词 |
| 复杂时间解析 | **LLM** | "上周一到周三"、"上个月" 需要理解 |
| 简单时间解析（昨天/今天/本月） | **py**（保留） | 确定性强，无需 LLM |
| 实体 → Ontology 映射 | **py**（Registry 查询） | 确定性查询，LLM 不直接查库 |
| 表排序 | **py**（scenario_profile） | 确定性规则 |
| JOIN 路径解析 | **py**（join_graph） | 确定性图遍历 |
| SQL 生成 | **LLM**（受 schema 约束） | 灵活拼装，但需结构化输入 |
| SQL 语法验证 | **py**（SQLValidator） | 确定性规则 |
| EXPLAIN 解析 | **py**（脚本解析） | 结构化数据提取 |
| 自然语言翻译 | **LLM**（受约束） | 灵活表达，但禁止编造数据 |

---

## 3. 新增模块设计

### 3.1 `src/parsers/llm_semantic_parser.py`（新）

```python
class LLMSemanticParser:
    """LLM 驱动的语义解析器，替代 keyword_parser + routing_matcher + metric_matcher。"""

    def parse(self, question: str) -> StructuredIntent:
        """
        调用 LLM 解析用户问句，输出结构化意图。

        Returns:
            StructuredIntent {
                "intent": "query",           # query | aggregate | compare
                "entities": [                # 提取的业务实体
                    {"text": "用户画像", "normalized": "ont.state.user_profile_snapshot"},
                ],
                "time_context": {            # 时间语义
                    "explicit_time": "本月",
                    "time_type": "this_month",
                    "needs_clarification": False,
                },
                "metrics": ["metric.订单数"],  # 指标
                "dimensions": [],            # 维度
                "confidence": 0.92,          # LLM 置信度
                "raw_llm_output": "...",     # 原始 LLM 输出（用于调试）
            }
        """
```

**Prompt 设计原则**：
- 使用 few-shot 示例（3-5 个）
- 输出必须是指定格式的 JSON
- 提供 Registry 中的 Ontology 节点列表作为上下文（不暴露全量，只提供相关候选）
- 温度参数 `temperature=0.1`（降低随机性）

### 3.2 `src/parsers/hybrid_parser.py`（新）

```python
class HybridParser:
    """混合解析器：优先 LLM，LLM 不可用/置信度低时回退到 py。"""

    def __init__(self, llm_parser=None, py_parser=None):
        self.llm_parser = llm_parser or LLMSemanticParser()
        self.py_parser = py_parser or PySemanticParser()

    def parse(self, question: str) -> StructuredIntent:
        # 1. 尝试 LLM 解析
        intent = self.llm_parser.parse(question)
        if intent.confidence >= 0.8:
            return intent

        # 2. LLM 置信度低，回退到 py
        return self.py_parser.parse(question)
```

### 3.3 改造 `src/core/engine.py`

当前 `engine.resolve()` 的流程：
```
keyword_parser → routing_matcher → metric_matcher → ...
```

新流程：
```
llm_semantic_parser.parse(question) → Registry.query(intent) → ...
```

或（回退模式）：
```
llm_semantic_parser.parse(question) [置信度低]
  → 回退到 py: keyword_parser + routing_matcher + metric_matcher
```

---

## 4. 需要修改的文件

### 4.1 新增文件

| 文件 | 说明 |
|------|------|
| `src/parsers/llm_semantic_parser.py` | LLM 语义解析器（核心新增） |
| `src/parsers/hybrid_parser.py` | 混合解析器（LLM + py 回退） |
| `src/parsers/py_semantic_parser.py` | py 语义解析器（封装现有 parser，用于回退） |
| `memory-hub/decisions/llm-py-hybrid-architecture.md` | 架构决策记录 |

### 4.2 修改文件

| 文件 | 修改内容 |
|------|---------|
| `src/core/engine.py` | 接入 hybrid_parser，替换原有解析链路 |
| `README.md` | 更新架构说明、数据流图、目录结构 |
| `AGENTS.md` | 更新 Runtime 改造纪律、新增 LLM 相关规范 |
| `memory-hub/arch/architecture-map.md` | 更新架构图，标注 LLM/py 边界 |
| `memory-hub/status/project-status.md` | 更新当前阶段、新增待办 |

### 4.3 归档文件（不再使用）

| 文件 | 归档原因 |
|------|---------|
| `src/parsers/keyword_parser.py` | 功能被 LLM 语义解析替代，但保留作为 py 回退 |
| `src/parsers/routing_matcher.py` | 功能被 LLM + Registry 查询替代，但保留作为 py 回退 |
| `src/parsers/metric_matcher.py` | 功能被 LLM + Registry 查询替代，但保留作为 py 回退 |

> **注意**：不删除上述文件，而是作为 py 回退保留在 `src/parsers/` 中，由 `hybrid_parser.py` 按需调用。

---

## 5. Prompt 模板设计（示例）

```
## Role
你是一个语义层解析助手，负责将用户的自然语言问句解析为结构化的意图。

## Context
以下是可用的 Ontology 节点（部分）：
- ont.state.user_profile_snapshot: 用户画像快照
- ont.entity.order: 订单实体
- ont.event.collection_call: 催收通话事件
- metric.订单数: 成交订单数量
- metric.成交总金额: 成交金额汇总

## Task
请解析以下用户问句，提取意图、实体、时间、指标、维度。

## User Question
{question}

## Output Format（必须严格遵守）
请输出以下格式的 JSON：
{
  "intent": "query",
  "entities": [{"text": "...", "normalized": "ont.xxx"}],
  "time_context": {"explicit_time": "...", "time_type": "..."},
  "metrics": ["metric.xxx"],
  "dimensions": ["..."],
  "confidence": 0.0~1.0
}
```

---

## 6. 实施步骤

### Step 1: 基础准备（本次迭代）

1. 输出本方案文档
2. 修改 `README.md`、`AGENTS.md` 反映新架构
3. 修改 `memory-hub/arch/architecture-map.md`
4. 新增 `memory-hub/decisions/llm-py-hybrid-architecture.md`

### Step 2: LLM 语义解析器开发

1. 实现 `src/parsers/llm_semantic_parser.py`
2. 实现 `src/parsers/hybrid_parser.py`
3. 封装 `src/parsers/py_semantic_parser.py`（整合现有 keyword_parser + routing_matcher + metric_matcher）
4. 编写 Prompt 模板（带 few-shot 示例）

### Step 3: Engine 改造

1. 修改 `src/core/engine.py`，接入 `HybridParser`
2. 保持 backward compatibility（LLM 不可用时回退到 py）
3. 更新 `semantic_context` 构建逻辑

### Step 4: 测试与验证

1. 编写 LLM 语义解析器的单元测试
2. 验证 Hybrid 模式的回退逻辑
3. 跑通 20 个测试用例
4. 评估 LLM 调用成本和延迟

---

## 7. 维护成本对比

| 维护项 | 纯 py（当前） | LLM + py（新） |
|--------|-------------|---------------|
| 关键词词典 | 高（手动维护同义词） | 低（LLM 自动理解） |
| 匹配规则 | 中（阈值调优） | 低（LLM 动态理解） |
| Prompt 模板 | 无 | 高（需持续优化） |
| few-shot 示例 | 无 | 中（需积累高质量示例） |
| Registry 索引 | 中 | 中（不变） |
| SQL 生成质量 | 中 | 高（LLM 更灵活） |
| 调试复杂度 | 低 | 高（LLM 输出不可完全预测） |
| 运行成本 | 低（无 LLM 费用） | 中（每次调用消耗 Token） |

---

## 8. 风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| LLM 幻觉 | 高 | 结构化输出 + py 验证 + Retry |
| LLM 不可用 | 中 | py 回退机制（keyword_parser 保留） |
| Token 成本高 | 中 | 缓存常见问法、批量处理 |
| 延迟增加 | 中 | 异步处理、预解析热点问法 |
| Prompt 泄露 | 低 | Prompt 中不暴露敏感信息 |

---

## 9. 决策点

1. **是否采纳本方案？**
2. **LLM 提供商选择？**（OpenAI / Anthropic / 本地模型）
3. **是否立即实施 Step 1（文档更新）？**
4. **是否立即实施 Step 2（LLM Parser 开发）？**
