"""Unit tests for resolve_with_intent —— LLM (Skill) → py 交互."""

import json
import sys
import io
from pathlib import Path

# Fix Windows terminal encoding
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.engine import ResolutionEngine


def test_resolve_with_intent_basic():
    """Test basic resolve_with_intent with a simple intent."""
    engine = ResolutionEngine()

    intent_data = {
        "intent": "aggregate",
        "entities": [
            {"text": "成交订单", "normalized": "ont.entity.order"}
        ],
        "time_context": {
            "explicit_time": "昨天",
            "time_type": "yesterday"
        },
        "metrics": [],
        "dimensions": [],
        "confidence": 0.95
    }

    spec = engine.resolve_with_intent("查询昨日成交订单数", intent_data=intent_data)

    assert spec is not None
    assert spec["business_question"] == "查询昨日成交订单数"
    assert len(spec["ontology_targets"]) > 0
    assert spec["ontology_targets"][0]["node"] == "ont.entity.order"
    assert spec["time_context"]["explicit_time"] == "昨天"
    print("[PASS] test_resolve_with_intent_basic")


def test_resolve_with_intent_no_entities():
    """Test resolve_with_intent with no entities (should return clarification)."""
    engine = ResolutionEngine()

    intent_data = {
        "intent": "query",
        "entities": [],
        "time_context": {},
        "metrics": [],
        "dimensions": [],
        "confidence": 0.0
    }

    spec = engine.resolve_with_intent("查询", intent_data=intent_data)

    assert spec is not None
    assert spec["task_type"] == "clarification"
    assert spec["clarification"]["required"] == True
    print("[PASS] test_resolve_with_intent_no_entities")


def test_resolve_with_intent_multiple_entities():
    """Test resolve_with_intent with multiple entities."""
    engine = ResolutionEngine()

    intent_data = {
        "intent": "aggregate",
        "entities": [
            {"text": "用户画像", "normalized": "ont.state.user_profile_snapshot"},
            {"text": "风险等级", "normalized": "ont.state.risk_level"}
        ],
        "time_context": {
            "explicit_time": "本月",
            "time_type": "this_month"
        },
        "metrics": [],
        "dimensions": [],
        "confidence": 0.92
    }

    spec = engine.resolve_with_intent("查询本月用户画像和风险等级", intent_data=intent_data)

    assert spec is not None
    assert len(spec["ontology_targets"]) == 2
    nodes = [t["node"] for t in spec["ontology_targets"]]
    assert "ont.state.user_profile_snapshot" in nodes
    assert "ont.state.risk_level" in nodes
    print("[PASS] test_resolve_with_intent_multiple_entities")


def test_resolve_with_intent_time_context():
    """Test resolve_with_intent with different time contexts."""
    engine = ResolutionEngine()

    test_cases = [
        ("昨天", "yesterday"),
        ("本月", "this_month"),
        ("最近7天", "last_7_days"),
    ]

    for explicit_time, expected_type in test_cases:
        intent_data = {
            "intent": "aggregate",
            "entities": [
                {"text": "订单", "normalized": "ont.entity.order"}
            ],
            "time_context": {
                "explicit_time": explicit_time,
                "time_type": expected_type
            },
            "metrics": [],
            "dimensions": [],
            "confidence": 0.9
        }

        spec = engine.resolve_with_intent(f"查询{explicit_time}订单数", intent_data=intent_data)

        assert spec is not None
        assert spec["time_context"]["explicit_time"] == explicit_time
        print(f"  [PASS] time context '{explicit_time}' -> '{expected_type}'")


if __name__ == "__main__":
    print("Running resolve_with_intent tests...")
    test_resolve_with_intent_basic()
    test_resolve_with_intent_no_entities()
    test_resolve_with_intent_multiple_entities()
    test_resolve_with_intent_time_context()
    print("\nAll tests passed!")
