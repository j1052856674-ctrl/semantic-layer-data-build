"""Resolve routing hits to Ontology node targets and dimension hints."""

from registry import Registry


def resolve_ontology_targets(routing_hits: list[dict], registry: Registry) -> tuple[list[dict], list[dict]]:
    """From routing hits, resolve to Ontology node details.

    Returns:
        (targets, dimensions)
        - targets: list of Ontology target dicts
        - dimensions: list of dimension hint dicts (from field_route)
    """
    targets = []
    dimensions = []
    seen_nodes = set()

    for hit in routing_hits:
        hit_type = hit.get("type", "unknown")
        target_str = hit.get("target", "")
        if not target_str:
            continue

        # field_route resolves to field names, NOT ontology nodes
        if hit_type == "field_route":
            dim_keywords = hit.get("keywords", [])
            dimensions.append({
                "dimension": dim_keywords[-1] if dim_keywords else "unknown",
                "field_hint": target_str,
                "confidence": "medium",
                "source": "data/semantic-registry/routing_index.jsonl"
            })
            continue

        # target can be single or "/" separated
        nodes = [n.strip() for n in target_str.split("/")]
        for node in nodes:
            if node in seen_nodes:
                continue
            seen_nodes.add(node)

            # Look up in ontology_nodes
            node_info = None
            for n in registry.ontology_nodes:
                if n.get("id", "") == node or node in n.get("aliases", []):
                    node_info = n
                    break

            if not node_info:
                # Try partial match
                for n in registry.ontology_nodes:
                    if node.lower() in n.get("id", "").lower():
                        node_info = n
                        break

            is_dimension = "Analytics Dimension" in node

            targets.append({
                "node": node,
                "type": "analytics_dimension" if is_dimension else hit_type,
                "confidence": "high" if hit["match_score"] >= 3 else "medium",
                "reason": f"命中关键词: {hit.get('matched_query_keywords', [])}",
                "description": node_info.get("description", "") if node_info else hit.get("description", ""),
                "status": node_info.get("status", "unknown") if node_info else "unknown",
                "source": "data/semantic-registry/routing_index.jsonl"
            })

            # For Analytics Dimension targets, also add the base node
            if is_dimension:
                base_node = node.replace(" + Analytics Dimension", "").strip()
                if base_node not in seen_nodes:
                    seen_nodes.add(base_node)
                    base_info = None
                    for n in registry.ontology_nodes:
                        if n.get("id", "") == base_node:
                            base_info = n
                            break
                    targets.append({
                        "node": base_node,
                        "type": "ontology_route",
                        "confidence": "medium",
                        "reason": f"由维度路由推导: {node} → {base_node}",
                        "description": base_info.get("description", "") if base_info else "",
                        "status": base_info.get("status", "unknown") if base_info else "unknown",
                        "source": "data/semantic-registry/routing_index.jsonl"
                    })

    return targets, dimensions
