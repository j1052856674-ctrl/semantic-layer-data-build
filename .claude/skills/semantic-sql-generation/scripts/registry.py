"""
Registry loader and index builder.
Loads all JSONL files from data/semantic-registry/ and builds inverted indices.
"""

import json
import sys
from pathlib import Path


# Support both running from project root and from src/
_SCRIPT_DIR = Path(__file__).resolve().parent
if (_SCRIPT_DIR / ".." / "data" / "semantic-registry").exists():
    REGISTRY_DIR = _SCRIPT_DIR / ".." / "data" / "semantic-registry"
else:
    REGISTRY_DIR = _SCRIPT_DIR.parent / "data" / "semantic-registry"
REGISTRY_DIR = REGISTRY_DIR.resolve()


def load_jsonl(filepath: str) -> list[dict]:
    """Load a JSONL file, return list of dicts."""
    records = []
    path = REGISTRY_DIR / filepath
    if not path.exists():
        print(f"WARNING: {path} not found", file=sys.stderr)
        return records
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


class Registry:
    """Semantic registry loader with inverted indices."""

    def __init__(self):
        self.routing_index = load_jsonl("routing_index.jsonl")
        self.ontology_nodes = load_jsonl("ontology_nodes.jsonl")
        self.table_index = load_jsonl("table_index.jsonl")
        self.field_index = load_jsonl("field_index.jsonl")
        self.metric_index = load_jsonl("metric_index.jsonl")
        self.rule_index = load_jsonl("rule_index.jsonl")
        self.validation_rules = load_jsonl("validation_rules.jsonl")
        self.join_graph = load_jsonl("join_graph.jsonl")
        self.ontology_edges = load_jsonl("ontology_edges.jsonl")

        # Build inverted indices
        self._build_routing_keywords()
        self._build_table_by_ontology()
        self._build_field_by_ontology()
        self._build_rule_by_ontology()

        # Stats
        total = (len(self.routing_index) + len(self.ontology_nodes) +
                 len(self.table_index) + len(self.field_index) +
                 len(self.metric_index) + len(self.rule_index) +
                 len(self.join_graph) + len(self.ontology_edges))
        print(f"Registry loaded: {total} total records", file=sys.stderr)

    def _build_routing_keywords(self):
        """Build keyword -> routing_entry inverted index."""
        self._kw_to_routing: dict[str, list[dict]] = {}
        for entry in self.routing_index:
            for kw in entry.get("keywords", []):
                kw_lower = kw.lower()
                self._kw_to_routing.setdefault(kw_lower, []).append(entry)

    def _build_table_by_ontology(self):
        """Build ontology_node -> [tables] index."""
        self._onto_tables: dict[str, list[dict]] = {}
        for t in self.table_index:
            onto = t.get("ontology_node", "")
            self._onto_tables.setdefault(onto, []).append(t)

    def _build_field_by_ontology(self):
        """Build ontology_node -> [fields] index."""
        self._onto_fields: dict[str, list[dict]] = {}
        for f in self.field_index:
            onto = f.get("ontology_node", "")
            self._onto_fields.setdefault(onto, []).append(f)

    def _build_rule_by_ontology(self):
        """Build ontology_node -> [rules] index."""
        self._onto_rules: dict[str, list[dict]] = {}
        for r in self.rule_index:
            applies = r.get("applies_to", "")
            for node in applies.split(","):
                node = node.strip()
                self._onto_rules.setdefault(node, []).append(r)
