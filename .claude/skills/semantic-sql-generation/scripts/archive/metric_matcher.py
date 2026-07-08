"""Match user query against metric_index to find relevant metrics."""

from registry import Registry


def _metric_names(metric: dict) -> list[str]:
    return [metric.get("name", "")] + metric.get("aliases", [])


def _normalize_metric_phrase(text: str) -> str:
    for suffix in ("合计", "汇总", "数量"):
        text = text.replace(suffix, "")
    return text.lower()


def match_metrics(query_keywords: set[str], registry: Registry, question: str = "",
                  top_k: int = 3, min_score: int = 3) -> list[dict]:
    """Match keywords against metric_index.

    Uses minimum score threshold to avoid too-many matches.
    Single-char matches (score=1) are filtered out.
    """
    scores: dict[str, int] = {}
    exact_like: dict[str, int] = {}
    query_text = question.lower()
    normalized_query = _normalize_metric_phrase(question)

    for entry in registry.metric_index:
        mid = entry["id"]
        for phrase in _metric_names(entry):
            if not phrase:
                continue
            phrase_lower = phrase.lower()
            normalized_phrase = _normalize_metric_phrase(phrase)
            if phrase_lower in query_text:
                exact_like[mid] = max(exact_like.get(mid, 0), len(phrase) * 10)
            elif normalized_phrase and len(normalized_phrase) >= 4 and normalized_phrase in normalized_query:
                exact_like[mid] = max(exact_like.get(mid, 0), len(normalized_phrase) * 8)

    if exact_like:
        max_score = max(exact_like.values())
        scores = {mid: score for mid, score in exact_like.items() if score == max_score}
    else:
        for kw in query_keywords:
            if len(kw) < 2:
                continue
            kw_lower = kw.lower()
            for entry in registry.metric_index:
                text = (entry.get("name", "") + " " +
                        " ".join(entry.get("aliases", [])) + " " +
                        entry.get("description", "")).lower()
                if kw_lower in text:
                    mid = entry["id"]
                    weight = len(kw)
                    scores[mid] = scores.get(mid, 0) + weight

        if scores:
            best_score = max(scores.values())
            scores = {mid: score for mid, score in scores.items() if score == best_score}

    results = [(mid, score) for mid, score in scores.items() if score >= min_score]
    results.sort(key=lambda x: -x[1])
    results = results[:top_k]

    matched = []
    for mid, score in results:
        for entry in registry.metric_index:
            if entry["id"] == mid:
                matched.append({
                    "id": entry["id"],
                    "name": entry.get("name", ""),
                    "description": entry.get("description", ""),
                    "ontology_node": entry.get("ontology_node", ""),
                    "primary_table": entry.get("primary_table", ""),
                    "business_context": entry.get("business_context", ""),
                    "required_rules": entry.get("required_rules", []),
                    "rules": entry.get("rules", []),
                    "match_score": score
                })
                break
    return matched
