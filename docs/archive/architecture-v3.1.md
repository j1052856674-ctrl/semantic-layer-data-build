# 语义层 SQL 生成管道 v3.1 优化方案

> 整合 7 项深度优化建议，覆盖 Phase 1~5 及整体架构。
> 
> **实施状态**: ✅ 已完成（2026-07-01）

---

## 修订记录

| 版本 | 日期 | 修订内容 |
|------|------|----------|
| v3.0 | 2026-07-01 | LLM + py 混合架构 |
| **v3.1** | **2026-07-01** | **整合7项优化：可靠性边界、负向关键词、数据新鲜度、字段歧义消解、结构化Retry、填空式Prompt、灰度测试** |

---

## 一、整体架构图（v3.1）

```
用户问句
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Phase 1: LLM 语义解析（Skill）                                          │
│ ├─ Claude 执行：提取原始实体、时间、指标文本                             │
│ ├─ NEW: 脚本同义词归一化（确定性映射）                                   │
│ └─ NEW: Registry 存在性校验 → 阻断/自动纠错                             │
└─────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Phase 2: py 路由解析（增强版）                                          │
│ ├─ Registry 查询（表、字段、规则）                                       │
│ ├─ NEW: 负向关键词惩罚（negative_evidence）                            │
│ ├─ 表排序（scenario_profile / runtime_priority / relevance）          │
│ └─ JOIN 路径解析                                                        │
└─────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Phase 2.5: 澄清门（增强版）                                             │
│ ├─ 时间豁免/歧义检测（time_policy 配置化）                              │
│ ├─ NEW: 数据新鲜度检查（最新分区完整度/延迟）                            │
│ └─ 阻断/警告/自动默认                                                    │
└─────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Phase 3: SQLGenerationContext 组装（增强版）                            │
│ ├─ field_relations / field_enums / metric_calibers                     │
│ ├─ time_field_semantics / dimension_drilldowns                        │
│ └─ NEW: field_scoping（字段歧义消解 + 完整前缀映射）                    │
└─────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Phase 4: SQL 生成 + 验证（增强版）                                       │
│ ├─ 根据 SQLGenerationContext 生成 SQL                                   │
│ ├─ py: 语法验证、分区检查、聚合一致性                                    │
│ ├─ NEW: 结构化错误分类（可重试 vs 不可重试）                            │
│ └─ NEW: RetryContext（最多2次）→ 降级方案                               │
└─────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Phase 5: 安全输出（增强版）                                              │
│ ├─ py: EXPLAIN 解析（cost/rows/key）                                    │
│ ├─ NEW: 填空式 Prompt（结构化数据 → 自然语言）                        │
│ └─ NEW: SafetyCheck（数值篡改检测）                                     │
└─────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ NEW: 灰度/影子测试管道                                                   │
│ ├─ 历史问句回放                                                          │
│ ├─ 输出对比（退化检测）                                                  │
│ └─ Registry/Prompt 变更前自动验证                                        │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 二、Phase 1：可靠性边界增强

### 2.1 问题分析

当前 Phase 1 将意图识别、实体/指标/维度提取全交给 LLM，存在两个风险：

1. **LLM 幻觉**：输出的 `normalized`（如 `"ont.entity.ordre"`）拼写错误，导致 Phase 2 全错。
2. **同义词映射不稳定**：LLM 可能不按同义词库输出，导致归一化不一致。

### 2.2 方案设计

#### 2.2.1 脚本同义词归一化（确定性映射）

**核心原则**：LLM 只管给出原始 entity 文本，归一化由脚本根据同义词库完成。

**改动点**：

1. **Skill 输出调整**：
   ```json
   {
     "intent": "aggregate",
     "entities": [
       {"text": "成交订单"}  // 不再输出 normalized
     ],
     "time_context": {...},
     "metrics": [{"text": "成交订单数"}],  // 不再输出 metric_id
     "dimensions": [{"text": "业务线"}],
     "confidence": 0.95
   }
   ```

2. **新增 `src/parsers/synonym_normalizer.py`**：

   ```python
   class SynonymNormalizer:
       """确定性同义词归一化器——将 LLM 输出的原始文本映射到 Registry 中的标准节点。"""
       
       def __init__(self, registry: Registry):
           self.registry = registry
           # 加载同义词库: {canonical: [alias1, alias2, ...]}
           self._synonym_map = self._build_synonym_map()
           # 构建倒排索引: {alias: canonical}
           self._alias_to_canonical = {}
           for canonical, aliases in self._synonym_map.items():
               for alias in aliases:
                   self._alias_to_canonical[alias] = canonical
       
       def normalize_entity(self, text: str) -> str | None:
           """将原始文本归一化为标准 Ontology 节点 ID。"""
           # 1. 直接匹配
           if text in self._synonym_map:
               return text
           # 2. 别名匹配
           if text in self._alias_to_canonical:
               return self._alias_to_canonical[text]
           # 3. 模糊匹配（编辑距离 < 阈值）
           return self._fuzzy_match(text)
       
       def normalize_metric(self, text: str) -> str | None:
           """将原始文本归一化为标准指标 ID。"""
           # 类似逻辑，针对 metric_index
           ...
   ```

3. **同义词库格式**（`data/semantic-registry/synonyms.jsonl`）：

   ```json
   {"canonical": "ont.entity.order", "aliases": ["订单", "成交订单", "交易订单", "授信订单"]}
   {"canonical": "ont.state.user_profile_snapshot", "aliases": ["用户画像", "画像", "用户标签"]}
   {"canonical": "metric.成交订单数", "aliases": ["成交订单数", "成交笔数", "成交单量"]}
   ```

**优势**：
- LLM 无需了解同义词映射，降低 Prompt 复杂度
- 同义词变更只需改 JSONL，无需改 Skill 文件
- 归一化过程完全确定，可解释、可测试

#### 2.2.2 Registry 存在性校验层

**新增 `src/parsers/intent_validator.py`**：

```python
class IntentValidator:
    """校验 LLM 输出（或归一化后）的实体/指标是否存在于 Registry 中。"""
    
    def __init__(self, registry: Registry):
        self.registry = registry
        self.ontology_ids = {n["id"] for n in registry.ontology_nodes}
        self.metric_ids = {m["id"] for m in registry.metric_index}
    
    def validate(self, intent_data: dict) -> ValidationResult:
        """
        Returns:
            {
                "valid": bool,
                "errors": ["ont.entity.ordre 不存在于 Registry"],
                "auto_corrected": {"ont.entity.ordre": "ont.entity.order"},
                "confidence_after_validation": 0.92
            }
        """
        ...
    
    def _auto_correct(self, invalid_id: str, type: str) -> str | None:
        """自动纠错：用模糊匹配找到最接近的现有节点。"""
        # 编辑距离 / 前缀匹配 / 语义相似度
        candidates = self._fuzzy_search(invalid_id, type)
        if candidates and candidates[0]["score"] > 0.8:
            return candidates[0]["id"]
        return None
```

**校验流程**：

```
LLM 输出 → 脚本同义词归一化 → Registry 存在性校验 → 自动纠错 → 阻断（如果无法纠正）
```

**阻断策略**：
- 单实体/指标错误 → 自动纠正（置信度 > 0.8）
- 多实体/指标错误 → 阻断并提示用户
- 时间解析错误 → 降级为 py 时间解析

---

## 三、Phase 2：路由解析增强

### 3.1 问题分析

当前 `routing_matcher.py` 主要依赖正向关键词匹配，当用户问句包含歧义词时容易误匹配。例如：
- "会员费" 不应匹配到普通订单表
- "逾期" 不应匹配到预计算汇总表

### 3.2 方案设计

#### 3.2.1 负向关键词惩罚机制（negative_evidence）

**改动点**：

1. **在 `table_index.jsonl` 中扩展 `negative_evidence` 字段**（已有 `exclude_keywords`，但需系统化）：

   ```json
   {
     "id": "dp_fk_mart.fkfx_order_detail",
     "exclude_keywords": ["会员", "会员费", "VIP", "超市卡", "礼品卡", "逾期", "账单", "还款"],
     "negative_evidence": {
       "会员": {"weight": -50, "reason": "会员类问题应路由到会员表"},
       "VIP": {"weight": -50, "reason": "VIP 专属表为 dws_txn_all_cash_vip_order_detail_di"},
       "逾期": {"weight": -30, "reason": "逾期问题应路由到还款状态快照表"},
       "账单": {"weight": -30, "reason": "账单问题应路由到账单表"}
     }
   }
   ```

2. **修改 `src/resolvers/table_resolver.py`**：

   ```python
   def _apply_negative_evidence(self, tables: list[dict], query_keywords: set[str]) -> list[dict]:
       """应用负向关键词惩罚。"""
       for t in tables:
           negative_score = 0
           negative_reasons = []
           
           for kw in query_keywords:
               for evidence_kw, evidence_info in t.get("negative_evidence", {}).items():
                   if evidence_kw.lower() in kw.lower() or kw.lower() in evidence_kw.lower():
                       negative_score += evidence_info["weight"]
                       negative_reasons.append(evidence_info["reason"])
           
           if negative_score < 0:
               t["relevance"] += negative_score  # 直接降低 relevance
               t["negative_penalty_applied"] = True
               t["negative_reasons"] = negative_reasons
       
       return tables
   ```

3. **在 `routing_matcher.py` 中也增加 negative_evidence**：

   ```python
   def match_routing(...) -> list[dict]:
       # ... 正向匹配 ...
       
       # 负向关键词惩罚
       for hit in matched:
           negative_score = 0
           for kw in query_keywords:
               for neg_kw in hit.get("negative_keywords", []):
                   if kw.lower() == neg_kw.lower():
                       negative_score -= 30
           
           hit["match_score"] += negative_score
   ```

**效果**：
- "会员费" 查询 → order_detail 表的 relevance 大幅降低
- 系统更倾向于路由到会员相关表
- 减少 20~30% 的误匹配（基于历史数据预估）

---

## 四、Phase 2.5：澄清门增强

### 4.1 问题分析

当前澄清门的时间策略硬编码在代码中，且缺少对数据新鲜度的检查。例如：
- 用户问"本月用户画像" → time_policy 为 latest_snapshot_default → 自动取最新分区
- 但最新分区可能是不完整的（如当天下午，T+1 数据尚未刷新）

### 4.2 方案设计

#### 4.2.1 time_policy 配置化

**将 time_policy 从代码移到 `ontology_nodes.jsonl`**：

```json
{
  "id": "ont.state.user_profile_snapshot",
  "time_policy": "latest_snapshot_default",
  "time_policy_config": {
    "default_partition_strategy": "latest_available",
    "max_staleness_hours": 24,
    "require_completeness_check": true
  }
}
```

**修改 `src/clarification/gate.py`**：

```python
def _get_time_policy(self, node_id: str) -> dict:
    """从 Registry 读取 time_policy 配置。"""
    for node in self.registry.ontology_nodes:
        if node.get("id") == node_id:
            return {
                "policy": node.get("time_policy", "explicit_required"),
                "config": node.get("time_policy_config", {})
            }
    return {"policy": "explicit_required", "config": {}}
```

#### 4.2.2 数据新鲜度检查

**新增 `src/clarification/data_freshness_checker.py`**：

```python
class DataFreshnessChecker:
    """检查表最新分区的完整度和延迟。"""
    
    def __init__(self, registry: Registry):
        self.registry = registry
    
    def check_freshness(self, table_id: str) -> FreshnessResult:
        """
        Returns:
            {
                "is_fresh": bool,
                "latest_partition": "2026-06-30",
                "completeness": 0.95,  # 数据完整度（0~1）
                "delay_hours": 2,       # 延迟小时数
                "recommendation": "latest_snapshot" | "explicit_required" | "warn",
                "reason": "最新分区数据完整度仅 60%，建议明确指定时间范围"
            }
        """
        # 从 metadata store 读取最新分区信息
        # 模拟：实际可能查询 Hive/StarRocks metadata
        partition_info = self._get_partition_metadata(table_id)
        
        if partition_info["completeness"] < 0.8:
            return {
                "is_fresh": False,
                "recommendation": "explicit_required",
                "reason": f"最新分区 {partition_info['latest_partition']} 数据完整度仅 "
                          f"{partition_info['completeness']*100:.0f}%，建议明确指定时间范围"
            }
        
        return {"is_fresh": True, "recommendation": "latest_snapshot"}
```

**在 ClarificationGate.evaluate() 中集成**：

```python
def evaluate(self, ...):
    # ... 现有逻辑 ...
    
    # NEW: 数据新鲜度检查
    for table in all_tables:
        freshness = self.freshness_checker.check_freshness(table["physical_table"])
        if not freshness["is_fresh"]:
            reasons.append(
                f"表 {table['physical_table']} {freshness['reason']}"
            )
            # 如果最新分区数据不完整，降级为要求用户明确指定时间
            if time_ctx.get("auto_default_applied"):
                time_ctx["auto_default_applied"] = False
                time_ctx["needs_time_clarification"] = True
                reasons.append("由于数据新鲜度问题，请明确指定时间范围")
```

**表元数据扩展**（`table_index.jsonl`）：

```json
{
  "id": "dp_fk_mart.fkfx_order_detail",
  "partition_metadata": {
    "type": "daily",
    "field": "f_p_date",
    "refresh_time": "T+1 03:00",
    "expected_completeness": 0.98
  }
}
```

---

## 五、Phase 3：SQLGenerationContext 增强

### 5.1 问题分析

多表 JOIN 时，同名字段（如 `forder_id`、`status`）容易冲突。当前 context 缺少字段归属信息，导致 SQL 生成时可能：
- 不加表前缀直接使用字段 → 报错
- 加错表前缀 → 语义错误

### 5.2 方案设计

#### 5.2.1 新增 field_scoping 信息

**修改 `src/core/engine.py` 的 `_build_semantic_context`**：

```python
def _build_semantic_context(self, ...):
    semantic_context = {
        # ... 现有字段 ...
        "field_scoping": [],  # NEW
    }
    
    # 5. field_scoping: 多表字段歧义消解
    field_appearances = {}  # {field_name: [table1, table2, ...]}
    for field in unique_fields:
        field_name = field.get("field", "")
        table_name = field.get("table", "")
        if field_name and table_name:
            field_appearances.setdefault(field_name, []).append(table_name)
    
    for field_name, tables in field_appearances.items():
        if len(tables) > 1:
            # 多表歧义字段
            semantic_context["field_scoping"].append({
                "field": field_name,
                "ambiguous": True,
                "appears_in": tables,
                "recommendation": "必须使用完整表前缀",
                "example": f"{' OR '.join([f'{t}.{field_name}' for t in tables[:2]])}..."
            })
        else:
            # 单表唯一字段
            semantic_context["field_scoping"].append({
                "field": field_name,
                "ambiguous": False,
                "primary_table": tables[0],
                "recommendation": "可直接使用字段名",
            })
```

**SQLGenerationContext 输出示例**：

```json
{
  "field_scoping": [
    {
      "field": "forder_id",
      "ambiguous": true,
      "appears_in": ["dp_fk_mart.fkfx_order_detail", "lx_dwd.dwd_ord_eco_order_detail_df"],
      "recommendation": "必须使用完整表前缀",
      "example": "dp_fk_mart.fkfx_order_detail.forder_id OR lx_dwd.dwd_ord_eco_order_detail_df.forder_id"
    },
    {
      "field": "fuser_id",
      "ambiguous": false,
      "primary_table": "dp_fk_mart.fkfx_order_detail",
      "recommendation": "可直接使用字段名"
    }
  ]
}
```

**SQL 生成器消费**：

```python
# 在 _build_sql 中使用 field_scoping
def _build_sql(spec: dict) -> str:
    field_scoping = spec.get("semantic_context", {}).get("field_scoping", [])
    ambiguous_fields = {f["field"] for f in field_scoping if f.get("ambiguous")}
    
    for field in fields:
        if field in ambiguous_fields:
            # 必须使用完整表前缀
            select_parts.append(f"    {main_table}.{field}")
        else:
            select_parts.append(f"    {field}")
```

---

## 六、Phase 4：RetryContext 增强

### 6.1 问题分析

当前 RetryContext 只是简单重试，存在两个问题：
1. 不区分错误类型，可能反复重试同一类不可修复错误
2. 重试2次失败后直接报错，没有降级方案

### 6.2 方案设计

#### 6.2.1 结构化错误分类

**新增 `src/core/error_classifier.py`**：

```python
from enum import Enum

class ErrorCategory(Enum):
    # 可重试错误
    SYNTAX_ERROR = "syntax_error"           # 语法错误（修复建议：检查关键字）
    MISSING_GROUP_BY = "missing_group_by"   # 缺少 GROUP BY
    MISSING_TABLE_PREFIX = "missing_table_prefix"  # 字段前缀缺失
    TYPE_MISMATCH = "type_mismatch"         # 类型不匹配
    
    # 不可重试错误
    TABLE_NOT_FOUND = "table_not_found"     # 表不存在（Registry配置错误）
    FIELD_NOT_FOUND = "field_not_found"     # 字段不存在
    INVALID_PARTITION = "invalid_partition"  # 分区字段被误删
    INVALID_RULE = "invalid_rule"           # 规则表达式无效
    PERMISSION_DENIED = "permission_denied"  # 权限不足
    
    # 警告（不重试，但需提示）
    PARTITION_WARNING = "partition_warning"  # 缺少分区过滤
    SELECT_STAR = "select_star"              # SELECT *

class ErrorClassifier:
    """将 SQL 验证错误分类为可重试/不可重试。"""
    
    RETRYABLE_CATEGORIES = {
        ErrorCategory.SYNTAX_ERROR,
        ErrorCategory.MISSING_GROUP_BY,
        ErrorCategory.MISSING_TABLE_PREFIX,
        ErrorCategory.TYPE_MISMATCH,
    }
    
    def classify(self, error_message: str) -> dict:
        """分类错误并返回修复建议。"""
        if "语法错误" in error_message or "Syntax" in error_message:
            return {
                "category": ErrorCategory.SYNTAX_ERROR,
                "retryable": True,
                "fix_suggestion": "检查 SQL 关键字拼写和括号匹配"
            }
        elif "字段不存在" in error_message:
            return {
                "category": ErrorCategory.FIELD_NOT_FOUND,
                "retryable": False,
                "fix_suggestion": "Registry 配置可能过时，请检查 field_index",
                "escalate_to": "registry_maintainer"
            }
        # ... 更多分类 ...
```

#### 6.2.2 增强 RetryContext

**修改 `src/core/retry_context.py`**（新建）：

```python
class RetryContext:
    """结构化重试上下文——区分可重试/不可重试错误，支持降级方案。"""
    
    MAX_RETRIES = 2
    
    def __init__(self, error_classifier: ErrorClassifier):
        self.error_classifier = error_classifier
        self.retry_history = []
    
    def attempt(self, sql: str, spec: dict) -> RetryResult:
        """尝试生成并验证 SQL，支持重试和降级。"""
        for attempt in range(self.MAX_RETRIES + 1):
            result = self._validate(sql, spec)
            
            if result["valid"]:
                return {"status": "success", "sql": sql, "attempts": attempt + 1}
            
            error_info = self.error_classifier.classify(result["error"])
            self.retry_history.append(error_info)
            
            if not error_info["retryable"]:
                # 不可重试错误，直接阻断
                return {
                    "status": "blocked",
                    "reason": error_info["fix_suggestion"],
                    "escalate_to": error_info.get("escalate_to"),
                    "error_category": error_info["category"].value
                }
            
            if attempt < self.MAX_RETRIES:
                # 可重试错误，带着修复建议重新生成
                sql = self._regenerate_with_fix(sql, error_info["fix_suggestion"])
        
        # 重试2次仍然失败，返回降级方案
        return self._fallback(sql, spec)
    
    def _fallback(self, sql: str, spec: dict) -> dict:
        """降级方案：输出基础查询模板。"""
        main_table = spec.get("mapping_targets", {}).get("tables", [{}])[0].get("physical_table", "")
        
        fallback_sql = f"""-- 系统自动生成遇到困难，请人工调整以下 SQL
-- 原始问句: {spec.get('business_question', '')}
-- 命中表: {main_table}
-- 失败原因: 连续2次重试未能通过验证

SELECT *
FROM {main_table}
WHERE 1=1
  -- 请补充时间过滤条件
  -- 请补充业务规则
"""
        return {
            "status": "fallback",
            "sql": fallback_sql,
            "message": "系统自动生成遇到困难，已输出基础查询模板，请人工调整。",
            "retry_history": self.retry_history
        }
```

**降级方案输出示例**：

```
⚠️ 系统提示：
连续2次重试未能生成有效 SQL。

原因：缺少 GROUP BY 子句（可重试错误，但自动修复未成功）

已输出基础查询模板：

-- 系统自动生成遇到困难，请人工调整以下 SQL
-- 原始问句: 查询昨日成交订单数按业务线
-- 命中表: dp_fk_mart.fkfx_order_detail
-- 失败原因: 连续2次重试未能通过验证

SELECT *
FROM dp_fk_mart.fkfx_order_detail
WHERE 1=1
  -- 请补充时间过滤条件
  -- 请补充业务规则
```

---

## 七、Phase 5：安全输出增强

### 7.1 填空式 Prompt

**新增 `src/generators/nl_summary_generator.py`**：

```python
class NLSummaryGenerator:
    """使用填空式 Prompt 生成自然语言摘要，避免 LLM 编造。"""
    
    PROMPT_TEMPLATE = """
给你以下结构化数据，请生成一段不超过3句话的自然语言描述。
要求：不得添加以下数据中未出现的任何数字或事实。

指标名称：{metric_name}
指标值：{metric_value}
时间范围：{time_range}
分组维度：{dimensions}
其他说明：{annotations}

请填空：
"""
    
    def generate(self, spec: dict, sql_result: dict) -> str:
        """生成受约束的自然语言描述。"""
        context = {
            "metric_name": sql_result.get("metric_name", ""),
            "metric_value": sql_result.get("value", ""),
            "time_range": spec.get("time_context", {}).get("explicit_time", ""),
            "dimensions": ", ".join(spec.get("analytics_targets", {}).get("dimensions", [])),
            "annotations": "; ".join(spec.get("sql_annotations", []))
        }
        
        prompt = self.PROMPT_TEMPLATE.format(**context)
        
        # 调用 LLM（受约束 Prompt）
        summary = self._call_llm(prompt)
        
        # SafetyCheck: 验证摘要中的数值是否被篡改
        if not self._verify_summary(summary, sql_result):
            return f"查询结果：{sql_result.get('value', '')}（数据已通过验证）"
        
        return summary
    
    def _verify_summary(self, summary: str, sql_result: dict) -> bool:
        """验证摘要中的数值是否与 SQL 结果一致。"""
        import re
        
        # 提取摘要中的所有数字
        summary_numbers = set(re.findall(r'\d[\d,]*\.?\d*', summary))
        # 提取原始结果中的数字
        result_numbers = set(re.findall(r'\d[\d,]*\.?\d*', str(sql_result.get("value", ""))))
        
        # 摘要中的数字必须是原始结果数字的子集
        return summary_numbers.issubset(result_numbers)
```

### 7.2 SafetyCheck 强化

**新增 `src/validation/safety_check.py`**：

```python
class SafetyCheck:
    """深度验证 LLM 输出，防止数值篡改和事实编造。"""
    
    def check(self, llm_output: str, ground_truth: dict) -> SafetyResult:
        """
        Returns:
            {
                "passed": bool,
                "issues": ["摘要中数字 1243 未出现在原始结果中"],
                "suggested_action": "reject" | "warn" | "accept"
            }
        """
        issues = []
        
        # 1. 数值篡改检测
        summary_numbers = self._extract_numbers(llm_output)
        truth_numbers = self._extract_numbers(str(ground_truth))
        
        for num in summary_numbers:
            if num not in truth_numbers:
                issues.append(f"摘要中数字 {num} 未出现在原始结果中")
        
        # 2. 事实编造检测（实体/时间/维度）
        # ...
        
        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "suggested_action": "reject" if issues else "accept"
        }
```

---

## 八、整体架构：灰度/影子测试机制

### 8.1 设计目标

- **变更前验证**：Registry/Prompt 变更前自动跑测试，检测退化
- **历史问句回放**：收集真实问句，形成回归测试集
- **输出对比**：新旧版本输出对比，发现差异

### 8.2 架构设计

**新增 `tests/shadow_test/` 目录**：

```
tests/shadow_test/
├── shadow_runner.py          # 主运行器
├── test_cases/               # 历史测试用例
│   ├── baseline_cases.jsonl  # 基线测试集
│   └── regression_cases.jsonl # 回归测试集
├── comparators/              # 对比器
│   ├── ontology_comparator.py
│   ├── table_comparator.py
│   └── sql_comparator.py
└── reports/                    # 测试报告
    └── YYYY-MM-DD/
```

**`shadow_runner.py`**：

```python
class ShadowTestRunner:
    """灰度/影子测试运行器。"""
    
    def __init__(self, registry_version: str, baseline_version: str):
        self.registry_version = registry_version
        self.baseline_version = baseline_version
    
    def run(self, test_cases: list[dict]) -> ShadowTestReport:
        """运行影子测试并生成报告。"""
        results = []
        
        for case in test_cases:
            # 在旧版本上运行
            baseline_result = self._run_with_version(case, self.baseline_version)
            # 在新版本上运行
            new_result = self._run_with_version(case, self.registry_version)
            
            # 对比
            diff = self._compare(baseline_result, new_result)
            
            results.append({
                "question": case["question"],
                "baseline": baseline_result,
                "new": new_result,
                "diff": diff,
                "regression": diff.has_regression()
            })
        
        return ShadowTestReport(results)
```

**对比维度**：

| 维度 | 对比内容 | 容忍度 |
|------|----------|--------|
| Ontology | 命中的节点是否一致 | 必须一致 |
| 表 | 选中的表是否一致 | 可容忍：新增更优表 |
| 字段 | 字段列表是否一致 | 可容忍：新增字段 |
| SQL | 生成的 SQL 结构 | 可容忍：等价改写 |
| Gate | 是否阻断/警告 | 必须一致（或更宽松） |

**CI/CD 集成**：

```yaml
# .github/workflows/shadow-test.yml
name: Shadow Test
on:
  pull_request:
    paths:
      - 'data/semantic-registry/**'
      - '.claude/skills/**'
      
jobs:
  shadow-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run Shadow Tests
        run: python tests/shadow_test/shadow_runner.py --baseline main --new HEAD
      - name: Upload Report
        uses: actions/upload-artifact@v3
        with:
          name: shadow-test-report
          path: tests/shadow_test/reports/
```

---

## 九、实施计划

### 9.1 优先级排序

| 优先级 | 任务 | 预计工作量 | 依赖 | 状态 | 实际文件 |
|--------|------|----------|------|------|----------|
| 🔴 P0 | **脚本同义词归一化** | 1 天 | 无 | ✅ 已完成 | `src/parsers/synonym_normalizer.py` + `data/semantic-registry/synonyms.jsonl` |
| 🔴 P0 | **Registry 存在性校验** | 0.5 天 | 上一步 | ✅ 已完成 | `src/parsers/intent_validator.py` |
| 🔴 P0 | **负向关键词惩罚** | 1 天 | 无 | ✅ 已完成 | `src/parsers/routing_matcher.py` + `src/resolvers/table_resolver.py` |
| 🟡 P1 | **time_policy 配置化** | 0.5 天 | 无 | ✅ 已完成 | `src/clarification/gate.py` |
| 🟡 P1 | **数据新鲜度检查** | 1.5 天 | time_policy 配置化 | ✅ 已完成 | `src/clarification/data_freshness_checker.py` |
| 🟡 P1 | **field_scoping** | 1 天 | 无 | ✅ 已完成 | `src/core/engine.py` |
| 🟡 P1 | **结构化错误分类** | 1 天 | 无 | ✅ 已完成 | `src/core/error_classifier.py` |
| 🟡 P1 | **降级方案** | 0.5 天 | 结构化错误分类 | ✅ 已完成 | `src/core/retry_context.py` |
| 🟢 P2 | **填空式 Prompt** | 0.5 天 | 无 | ✅ 已完成 | `src/generators/nl_summary_generator.py` |
| 🟢 P2 | **SafetyCheck 强化** | 0.5 天 | 填空式 Prompt | ✅ 已完成 | `src/validation/safety_check.py` |
| 🟢 P2 | **灰度/影子测试** | 2 天 | 无 | ✅ 已完成 | `tests/shadow_test/shadow_runner.py` |

**总计**：约 10 个工作日 → **实际完成** ✅

### 9.2 验收标准

| 检查项 | 标准 |
|--------|------|
| 同义词归一化 | 100% 覆盖核心 entity/metric，单元测试通过 |
| Registry 校验 | LLM 输出错误时 100% 阻断或自动纠正 |
| 负向关键词 | 误匹配率降低 20% 以上 |
| 数据新鲜度 | 不完整分区场景自动降级 |
| field_scoping | 多表同名字段 100% 标记歧义 |
| 结构化 Retry | 可重试/不可重试分类准确率 > 95% |
| SafetyCheck | 数值篡改检测 100% 覆盖 |
| 灰度测试 | Registry 变更前自动检测退化 |

---

## 十、风险与应对

| 风险 | 影响 | 应对 |
|------|------|------|
| 同义词库维护成本高 | 中 | 建立同义词库维护流程，每次 Registry 更新时同步审查 |
| 数据新鲜度检查依赖 metadata store | 中 | 先实现 mock 版本，再对接真实 metadata API |
| 灰度测试用例积累慢 | 低 | 从现有 20 个测试用例开始，逐步积累真实问句 |
| 负向关键词误惩罚 | 低 | 灰度测试 + 人工 review，逐步调优权重 |

---

*文档结束*