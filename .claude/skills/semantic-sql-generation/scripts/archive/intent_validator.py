"""Intent Validator —— 校验 LLM 输出（或归一化后）的实体/指标是否存在于 Registry 中。

提供轻量级校验和自动纠错能力。
"""

from synonym_normalizer import SynonymNormalizer
from registry import Registry


class ValidationResult:
    """校验结果。"""

    def __init__(self):
        self.valid = True
        self.errors = []
        self.auto_corrected = {}  # {invalid: corrected}
        self.warnings = []
        self.confidence_after_validation = 1.0

    def to_dict(self) -> dict:
        return {
            "valid": self.valid,
            "errors": self.errors,
            "auto_corrected": self.auto_corrected,
            "warnings": self.warnings,
            "confidence_after_validation": self.confidence_after_validation,
        }


class IntentValidator:
    """校验 LLM 输出的意图数据是否合法。"""

    def __init__(self, registry: Registry):
        self.registry = registry
        self.normalizer = SynonymNormalizer(registry=registry)
        # 从 Registry 加载标准 Ontology 节点和指标
        self._ontology_ids = {n.get("id", "") for n in registry.ontology_nodes}
        self._metric_ids = {m.get("id", "") for m in registry.metric_index}

    def validate(self, intent_data: dict) -> ValidationResult:
        """校验 intent_data 中的实体和指标是否存在于 Registry 中。

        Args:
            intent_data: LLM 输出的 StructuredIntent

        Returns:
            ValidationResult
        """
        result = ValidationResult()

        # 1. 校验 entities
        entities = intent_data.get("entities", [])
        for entity in entities:
            normalized = entity.get("normalized", "")
            if not normalized:
                continue
            if not self.normalizer.validate_ontology_id(normalized):
                # 尝试自动纠错
                corrected = self.normalizer.auto_correct_ontology(normalized)
                if corrected:
                    result.auto_corrected[normalized] = corrected
                    entity["normalized"] = corrected
                    result.warnings.append(
                        f"Ontology 节点 '{normalized}' 不存在，已自动纠正为 '{corrected}'"
                    )
                else:
                    result.errors.append(
                        f"Ontology 节点 '{normalized}' 不存在于 Registry，且无法自动纠正"
                    )
                    result.valid = False

        # 2. 校验 metrics
        metrics = intent_data.get("metrics", [])
        for i, metric in enumerate(metrics):
            if isinstance(metric, dict):
                metric_id = metric.get("id", "")
            else:
                metric_id = metric
            if not metric_id:
                continue
            if not self.normalizer.validate_metric_id(metric_id):
                corrected = self.normalizer.auto_correct_metric(metric_id)
                if corrected:
                    result.auto_corrected[metric_id] = corrected
                    if isinstance(metric, dict):
                        metrics[i]["id"] = corrected
                    else:
                        metrics[i] = corrected
                    result.warnings.append(
                        f"指标 '{metric_id}' 不存在，已自动纠正为 '{corrected}'"
                    )
                else:
                    result.errors.append(
                        f"指标 '{metric_id}' 不存在于 Registry，且无法自动纠正"
                    )
                    result.valid = False

        # 3. 校验时间类型
        time_ctx = intent_data.get("time_context", {})
        time_type = time_ctx.get("time_type", "")
        valid_time_types = {
            "yesterday", "today", "this_week", "this_month",
            "last_month", "last_7_days", "last_30_days", "custom", "none"
        }
        if time_type and time_type not in valid_time_types:
            result.warnings.append(
                f"时间类型 '{time_type}' 非标准值，将降级为 py 解析"
            )
            time_ctx["time_type"] = "none"

        # 4. 计算校验后的置信度
        if result.auto_corrected:
            result.confidence_after_validation = max(
                0.6, intent_data.get("confidence", 1.0) * 0.9
            )
        if result.errors:
            result.confidence_after_validation = 0.0

        return result