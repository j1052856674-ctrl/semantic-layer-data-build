"""Resolve JOIN paths between candidate tables."""

from registry import Registry


def resolve_joins(tables: list[dict], registry: Registry,
                  dimension_hints: list[dict] = None) -> list[dict]:
    """Resolve JOIN paths between candidate tables.

    Also resolves by ontology node when physical table is wildcard (*).
    """
    table_ids = [t["physical_table"] for t in tables]
    table_ont_nodes = [t.get("ontology_node", "") for t in tables]
    joins = []
    seen = set()

    for j in registry.join_graph:
        left = j.get("left_table", j.get("left", ""))
        right = j.get("right_table", j.get("right", ""))
        left_ont = j.get("left_ontology_node", "")
        right_ont = j.get("right_ontology_node", "")

        # Generic join catches everything — skip
        if left == "*" and right == "*":
            continue

        # Match by physical table
        left_match = (left in table_ids or left == "*")
        right_match = (right in table_ids or right == "*")

        # Also match by ontology node (for wildcard tables like "*")
        if left == "*" and left_ont:
            left_match = left_ont in table_ont_nodes
        if right == "*" and right_ont:
            right_match = right_ont in table_ont_nodes

        # A join should connect two in-scope tables, or an in-scope table to a
        # requested dimension. Matching just one side of an ontology edge is too
        # noisy for runtime planning.
        dimension_match = False
        for dim in dimension_hints or []:
            dim_terms = [dim.get("dimension", ""), dim.get("field_hint", "").replace("*", "")]
            desc = j.get("description", "").lower()
            if any(term and term.lower() in desc for term in dim_terms):
                dimension_match = True

        if (left_match and right_match) or dimension_match:
            jid = j["id"]
            if jid in seen:
                continue
            seen.add(jid)
            joins.append({
                "id": jid,
                "condition": j.get("condition", ""),
                "confidence": j.get("confidence", ""),
                "risk": j.get("risk", ""),
                "required_filters": j.get("required_filters", []),
                "description": j.get("description", "")
            })

    # Re-search JOIN graph for dimension-specific joins
    for j in registry.join_graph:
        desc = j.get("description", "").lower()
        for dim in dimension_hints or []:
            dim_name = dim["dimension"]
            if dim_name in desc:
                jid = j["id"]
                existing_ids = [jj["id"] for jj in joins]
                if jid not in existing_ids:
                    joins.append({
                        "id": jid,
                        "condition": j.get("condition", ""),
                        "confidence": j.get("confidence", ""),
                        "risk": j.get("risk", ""),
                        "required_filters": j.get("required_filters", []),
                        "description": j.get("description", "")
                    })

    return joins
