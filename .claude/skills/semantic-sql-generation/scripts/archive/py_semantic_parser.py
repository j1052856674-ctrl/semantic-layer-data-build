"""Py Semantic Parser —— 封装现有纯 py 解析链路，作为 LLM 不可用时回退。"""

from typing import Any

from keyword_parser import extract_business_keywords
from routing_matcher import match_routing
from metric_matcher import match_metrics
from time_parser import extract_time_context


class StructuredIntent:
    """结构化意图，与 LLMSemanticParser 输出保持一致。"""

    def __init__(
        self,
        *,
        intent: str = "query",
        entities: list[dict] = None,
        time_context: dict = None,
        metrics: list[str] = None,
        dimensions: list[str] = None,
        confidence: float = 0.0,
        raw_output: str = "",
        source: str = "py",  # "llm" or "py"
    ):
        self.intent = intent
        self.entities = entities or []
        self.time_context = time_context or {}
        self.metrics = metrics or []
        self.dimensions = dimensions or []
        self.confidence = confidence
        self.raw_output = raw_output
        self.source = source

    def to_dict(self) -> dict:
        return {
            "intent": self.intent,
            "entities": self.entities,
            "time_context": self.time_context,
            "metrics": self.metrics,
            "dimensions": self.dimensions,
            "confidence": self.confidence,
            "raw_output": self.raw_output,
            "source": self.source,
        }


class PySemanticParser:
    """纯 py 语义解析器，封装现有解析链路。"""

    def __init__(self, registry=None):
        self.registry = registry

    def parse(self, question: str) -> StructuredIntent:
        """
        使用纯 py 脚本解析用户问句。

        Args:
            question: 用户自然语言问句

        Returns:
            StructuredIntent
        """
        # Step 1: 提取关键词
        keywords = extract_business_keywords(question)

        # Step 2: 路由匹配
        routing_hits = []
        if self.registry:
            routing_hits = match_routing(keywords, self.registry)

        # Step 3: 指标匹配
        metric_hits = []
        if self.registry:
            metric_hits = match_metrics(keywords, self.registry)

        # Step 4: 时间解析
        time_ctx = extract_time_context(question)

        # Build entities from routing hits
        entities = []
        for hit in routing_hits[:3]:  # Top 3
            target = hit.get("target", "")
            if target:
                entities.append({
                    "text": hit.get("matched_query_keywords", [target])[0] if hit.get("matched_query_keywords") else target,
                    "normalized": target,
                })

        # Build metrics list
        metrics = [m.get("id", "") for m in metric_hits[:3]]

        return StructuredIntent(
            intent="query",
            entities=entities,
            time_context=time_ctx,
            metrics=metrics,
            dimensions=[],
            confidence=0.6,  # py 解析器的默认置信度
            raw_output=f"keywords: {sorted(keywords)}",
            source="py",
        )


def parse_with_py(question: str, registry=None) -> StructuredIntent:
    """Convenience function for pure-py parsing."""
    parser = PySemanticParser(registry=registry)
    return parser.parse(question)
