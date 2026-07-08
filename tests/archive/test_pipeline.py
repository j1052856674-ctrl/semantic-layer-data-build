"""Test suite for the semantic SQL generation pipeline."""

import pytest
# NOTE: src.parsers 不存在，此测试需要重构
# from src.parsers.keyword_parser import extract_business_keywords
# from src.parsers.routing_matcher import match_routing
# from src.parsers.metric_matcher import match_metrics
from src.registry import Registry


class TestKeywordParser:
    """Tests for keyword extraction."""

    def test_basic_keywords(self):
        keywords = extract_business_keywords("昨天订单成交金额")
        assert "订单" in keywords
        assert "成交" in keywords
        assert "金额" in keywords

    def test_english_tokens(self):
        keywords = extract_business_keywords("查fuid=123的账单")
        assert "fuid" in keywords


class TestRoutingMatcher:
    """Tests for routing index matching."""

    def setup_method(self):
        self.registry = Registry()

    def test_order_routing(self):
        keywords = extract_business_keywords("订单")
        hits = match_routing(keywords, self.registry)
        assert len(hits) > 0
        assert any("ont.entity.order" in h["target"] for h in hits)


class TestMetricMatcher:
    """Tests for metric matching."""

    def setup_method(self):
        self.registry = Registry()

    def test_revenue_metric(self):
        keywords = extract_business_keywords("成交金额")
        hits = match_metrics(keywords, self.registry, question="成交金额")
        assert len(hits) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
