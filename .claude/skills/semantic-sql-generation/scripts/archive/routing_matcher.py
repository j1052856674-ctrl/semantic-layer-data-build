"""Match user query keywords against the routing index to find Ontology nodes."""

from registry import Registry


def match_routing(query_keywords: set[str], registry: Registry, top_k: int = 5,
                  min_score: int = 2) -> list[dict]:
    """Match keywords against routing_index, return scored candidates.

    Two-pass matching:
    - Exact/inverted-index match first, higher weight for longer keywords
    - Substring match as fallback

    Single-char matches (score=1) are filtered out to reduce noise.
    """
    scores: dict[str, tuple] = {}
    matched_kw_map: dict[str, set] = {}

    for kw in query_keywords:
        kw_lower = kw.lower()

        # --- Exact keyword match (inverted index) ---
        for entry in registry._kw_to_routing.get(kw_lower, []):
            eid = entry["id"]
            weight = len(kw)
            scores[eid] = (scores.get(eid, (0, None))[0] + weight, entry)
            matched_kw_map.setdefault(eid, set()).add(kw)

        # --- Substring match: query kw is substring of registry keyword ---
        for entry in registry.routing_index:
            for rk in entry.get("keywords", []):
                if kw_lower in rk.lower() and rk.lower() != kw_lower:
                    eid = entry["id"]
                    if len(kw) == 1:
                        weight = 0
                    else:
                        weight = max(1, len(kw) // 2)
                    scores[eid] = (scores.get(eid, (0, None))[0] + weight, entry)
                    matched_kw_map.setdefault(eid, set()).add(kw)

        # --- Reverse substring: registry keyword is substring of query kw ---
        for entry in registry.routing_index:
            eid = entry["id"]
            for rk in entry.get("keywords", []):
                if rk.lower() in kw_lower and len(rk) >= 2:
                    weight = len(rk)
                    scores[eid] = (scores.get(eid, (0, None))[0] + weight, entry)
                    matched_kw_map.setdefault(eid, set()).add(kw)

    results = [(eid, s) for eid, s in scores.items() if s[0] >= min_score]
    results.sort(key=lambda x: -x[1][0])

    matched = []
    for eid, (score, entry) in results[:top_k]:
        matched.append({
            "id": entry["id"],
            "type": entry.get("type", "unknown"),
            "target": entry.get("target", ""),
            "keywords": entry.get("keywords", []),
            "description": entry.get("description", ""),
            "match_score": score,
            "matched_query_keywords": sorted(matched_kw_map.get(eid, set()))
        })

    # NEW v3.1: Apply negative evidence penalties
    for hit in matched:
        negative_score = 0
        negative_reasons = []
        for neg_kw in hit.get("negative_keywords", []):
            for kw in query_keywords:
                if neg_kw.lower() in kw.lower() or kw.lower() in neg_kw.lower():
                    negative_score -= 30
                    negative_reasons.append(f"命中负向关键词: {neg_kw}")
        if negative_score < 0:
            hit["match_score"] += negative_score
            hit["negative_penalty_applied"] = True
            hit["negative_reasons"] = negative_reasons

    # Filter out entries with score below min_score after penalties
    matched = [h for h in matched if h["match_score"] >= min_score]

    # Sort by priority: Entity > State > Event > Observation > Case
    _TYPE_PRIORITY = {
        "ontology_route": 0,
        "scenario_route": 1,
        "field_route": 2,
    }

    def _get_priority(entry):
        target = entry.get("target", "")
        if "ont.entity." in target:
            return 0
        if "ont.state." in target:
            return 1
        if "ont.event." in target:
            return 2
        if "ont.observation." in target:
            return 3
        if "ont.case." in target:
            return 4
        return 5

    matched.sort(key=lambda x: (_get_priority(x), -x["match_score"]))
    return matched
