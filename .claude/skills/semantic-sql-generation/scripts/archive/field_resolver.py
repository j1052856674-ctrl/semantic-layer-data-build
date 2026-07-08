"""Resolve relevant fields from tables + ontology targets + keywords."""

from registry import Registry


def resolve_fields(ontology_targets: list[dict], tables: list[dict], registry: Registry,
                   query_keywords: set[str] = None, dimension_hints: list[dict] = None,
                   top_n: int = 15, return_candidates: bool = False):
    """From tables + ontology targets, get relevant fields.

    Strategy:
    1. Get all fields for the tables found in Step 5
    2. Score by keyword match (business_meaning, field name, aliases)
    3. Prioritize: keyword match > key fields > important types
    """
    if not tables:
        if return_candidates:
            return [], []
        return []

    # Get candidate table physical names
    table_names = [t["physical_table"] for t in tables]

    # Collect all fields from those tables
    candidate_fields = []
    seen = set()
    for f in registry.field_index:
        ftable = f.get("table", "")
        if ftable in table_names and f.get("id", "") not in seen:
            seen.add(f.get("id", ""))
            candidate_fields.append(f)

    if not candidate_fields:
        # Fallback: search by ontology node (when tables list is empty)
        for target in ontology_targets:
            node = target.get("node", "")
            lookup_node = node.replace(" + Analytics Dimension", "")
            for f in registry._onto_fields.get(lookup_node, []):
                if f.get("id", "") not in seen:
                    seen.add(f.get("id", ""))
                    candidate_fields.append(f)

    if not candidate_fields:
        if return_candidates:
            return [], []
        return []

    # Score fields by keyword relevance
    scored = []
    for f in candidate_fields:
        score = 0
        bm = f.get("business_meaning", "").lower()
        fname = f.get("field", "").lower()
        aliases = " ".join(f.get("aliases", [])).lower()
        text = bm + " " + fname + " " + aliases

        if query_keywords:
            for kw in query_keywords:
                kw_lower = kw.lower()
                if kw_lower in text:
                    score += len(kw)

        for dim in dimension_hints or []:
            if _field_matches_dim_hint(f, dim.get("field_hint", "")):
                score += 50

        # Boost important fields
        if fname in ("fuid", "order_id", "forder_id"):
            score += 1
        if f.get("semantic_type") == "主键标识":
            score += 2

        scored.append((score, f))

    # Sort by score desc, take top-N
    scored.sort(key=lambda x: -x[0])
    result = []
    for score, f in scored[:top_n]:
        result.append({
            "field": f.get("field", ""),
            "ontology_node": f.get("ontology_node", ""),
            "semantic_type": f.get("semantic_type", ""),
            "business_meaning": f.get("business_meaning", ""),
            "data_type": f.get("data_type", ""),
            "relevance_score": score
        })

    if return_candidates:
        return result, candidate_fields
    return result, candidate_fields


def _field_matches_dim_hint(field_entry: dict, field_hint: str) -> bool:
    if not field_hint:
        return False

    field_name = field_entry.get("field", "").lower()
    aliases = " ".join(field_entry.get("aliases", [])).lower()
    meaning = field_entry.get("business_meaning", "").lower()
    searchable = f"{field_name} {aliases} {meaning}"

    for raw_term in field_hint.split(","):
        term = raw_term.strip().lower()
        if not term:
            continue
        if term.endswith("*") and field_name.startswith(term[:-1]):
            return True
        if term in field_name or term in searchable:
            return True
    return False
