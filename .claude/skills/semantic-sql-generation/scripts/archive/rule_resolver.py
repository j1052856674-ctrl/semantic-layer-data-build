"""Resolve rules from metric dependencies and ontology nodes."""

from registry import Registry


def resolve_rules(ontology_targets: list[dict], metric_hits: list[dict],
                  registry: Registry, tables: list[dict] = None) -> list[dict]:
    """Resolve rules from metric dependencies first, then ontology nodes.

    Rules from metrics are always included. Rules from ontology nodes are
    only included if they apply to a table that's actually in scope.
    """
    rules = []
    seen = set()
    table_ids = {t.get("physical_table", "") for t in (tables or [])}
    metric_names_selected = {m.get("name", "") for m in metric_hits}
    dimension_support_table_ids = {
        t.get("physical_table", "")
        for t in (tables or [])
        if t.get("support_dimension")
    }

    # Rules from metrics — always included (most specific)
    for m in metric_hits:
        for rid in m.get("required_rules", []) + m.get("rules", []):
            if rid in seen:
                continue
            seen.add(rid)
            for r in registry.rule_index:
                if r["id"] == rid:
                    rules.append({
                        "id": r["id"],
                        "name": r.get("name", ""),
                        "expression": r.get("expression", ""),
                        "applies_to": r.get("applies_to", ""),
                        "applies_to_tables": r.get("applies_to_tables", []),
                        "applies_to_metrics": r.get("applies_to_metrics", []),
                        "source": "metric_dependency"
                    })
                    break

    # Rules from ontology nodes
    for target in ontology_targets:
        node = target["node"]
        lookup_node = node.replace(" + Analytics Dimension", "")
        is_secondary = "由维度路由推导" in target.get("reason", "")
        for r in registry._onto_rules.get(lookup_node, []):
            rid = r["id"]
            if rid in seen:
                continue
            applies_to_tables = set(r.get("applies_to_tables", []))
            applies_to_metrics = set(r.get("applies_to_metrics", []))
            # STRICT: if rule specifies tables, must overlap with scope tables
            if applies_to_tables and table_ids and not (applies_to_tables & table_ids):
                continue
            # STRICT: if rule specifies metrics, must overlap with selected metrics
            # When no metrics selected, only include rules with empty applies_to_metrics
            if applies_to_metrics:
                if metric_names_selected and not (applies_to_metrics & metric_names_selected):
                    continue
                # If no metrics selected, require the rule to be required by some table in scope
                if not metric_names_selected:
                    # Only keep rules that are directly required by scope tables
                    if not (applies_to_tables & table_ids):
                        continue
            is_dimension_support_rule = bool(applies_to_tables & dimension_support_table_ids)
            if metric_names_selected and applies_to_metrics and not (applies_to_metrics & metric_names_selected) and not is_dimension_support_rule:
                continue
            seen.add(rid)
            rules.append({
                "id": rid,
                "name": r.get("name", ""),
                "expression": r.get("expression", ""),
                "applies_to": r.get("applies_to", ""),
                "applies_to_tables": r.get("applies_to_tables", []),
                "applies_to_metrics": r.get("applies_to_metrics", []),
                "source": "ontology_node_derived" if is_secondary else "ontology_node"
            })

    return rules
