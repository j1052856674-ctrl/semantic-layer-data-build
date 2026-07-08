"""Resolve physical tables from Ontology targets."""

from registry import Registry


ROLE_ORDER = {"P0 核心表": 0, "P1 辅助表": 1, "P2 映射表": 2, "P2 归档/临时表": 3}


def resolve_tables(ontology_targets: list[dict], registry: Registry,
                   metric_hits: list[dict] = None, query_keywords: set[str] = None) -> list[dict]:
    """From ontology targets, resolve to physical tables (P0 first)."""
    tables = []
    seen = set()

    # Collect ontology nodes from metric hits for priority scoring
    metric_onto_nodes = set()
    metric_primary_tables = set()
    metric_contexts = set()
    metric_names_set = set()
    if metric_hits:
        for m in metric_hits:
            for node in m.get("ontology_node", "").split(","):
                metric_onto_nodes.add(node.strip())
            if m.get("primary_table"):
                metric_primary_tables.add(m["primary_table"])
            if m.get("business_context"):
                metric_contexts.add(m["business_context"])
            if m.get("name"):
                metric_names_set.add(m["name"])

    for target in ontology_targets:
        node = target["node"]
        lookup_node = node.replace(" + Analytics Dimension", "")
        for t in registry._onto_tables.get(lookup_node, []):
            tid = t.get("physical_table", t.get("id", ""))
            if tid in seen:
                continue
            seen.add(tid)
            t_onto = t.get("ontology_node", "")
            metric_align = 0 if tid in metric_primary_tables else (1 if t_onto in metric_onto_nodes else 2)

            # Relevance score from aliases, logical_table, domain matching query keywords
            relevance = 0
            excluded = False
            if query_keywords:
                aliases_text = " ".join(t.get("aliases", [])).lower()
                logical_text = t.get("logical_table", "").lower()
                domain_text = (t.get("domain") or "").lower()
                combined = aliases_text + " " + logical_text + " " + domain_text
                for kw in query_keywords:
                    if kw.lower() in combined:
                        relevance += len(kw)
                include_text = " ".join(t.get("include_keywords", [])).lower()
                exclude_text = " ".join(t.get("exclude_keywords", [])).lower()
                for kw in query_keywords:
                    kw_lower = kw.lower()
                    if len(kw) >= 2 and kw_lower in include_text:
                        relevance += len(kw) * 3
                    if len(kw) >= 2 and kw_lower in exclude_text:
                        excluded = True

            # Precomputed tables get priority when time keywords are present
            rp = t.get("runtime_priority") or 0
            if rp > 100 and query_keywords and any(kw in include_text for kw in query_keywords if len(kw) >= 2):
                metric_align = 0
            if metric_names_set and set(t.get("primary_metrics", [])) & metric_names_set:
                relevance += 30

            if metric_primary_tables and tid not in metric_primary_tables and excluded:
                continue
            if metric_primary_tables and tid not in metric_primary_tables and t.get("scenario_profile") and t.get("scenario_profile") not in metric_contexts:
                continue

            # Penalize excluded tables even if they are in metric_primary_tables
            if excluded and metric_align == 0:
                metric_align = 3  # Lower priority for excluded tables

            # NEW v3.1: Apply negative evidence penalties
            negative_score = 0
            negative_reasons = []
            if query_keywords:
                for kw in query_keywords:
                    kw_lower = kw.lower()
                    for evidence_kw, evidence_info in t.get("negative_evidence", {}).items():
                        if kw_lower == evidence_kw.lower() or evidence_kw.lower() in kw_lower:
                            negative_score += evidence_info.get("weight", -30)
                            negative_reasons.append(evidence_info.get("reason", "负向关键词匹配"))

            if negative_score < 0:
                relevance += negative_score
                # Also downgrade metric_align if heavily penalized
                if negative_score <= -50:
                    metric_align = max(metric_align, 2)

            tables.append({
                "physical_table": tid,
                "logical_table": t.get("logical_table", ""),
                "ontology_node": node,
                "ontology_type": t.get("ontology_type", ""),
                "role": t.get("role", ""),
                "partition": t.get("partition", ""),
                "sort_key": ROLE_ORDER.get(t.get("role", ""), 9),
                "metric_align": metric_align,
                "relevance": relevance,
                "runtime_priority": t.get("runtime_priority") or 0,
                "scenario_profile": t.get("scenario_profile"),
                "primary_metrics": t.get("primary_metrics", []),
                "negative_penalty_applied": negative_score < 0,
                "negative_reasons": negative_reasons if negative_score < 0 else [],
            })

    # Sort: metric-aligned first, then precomputed tables (high runtime_priority), then by relevance desc
    tables.sort(key=lambda x: (x.get("metric_align", 2), -x.get("runtime_priority", 0), -x.get("relevance", 0), x["sort_key"], x["physical_table"]))
    return tables


def add_dimension_support_tables(tables: list[dict], dimension_hints: list[dict],
                                  registry: Registry) -> list[dict]:
    """Add joinable tables needed to provide requested dimensions."""
    if not tables or not dimension_hints:
        return tables

    scoped_table_ids = {t["physical_table"] for t in tables}
    added = []

    for dim in dimension_hints:
        field_hint = dim.get("field_hint", "")
        if not field_hint:
            continue

        in_scope = any(
            _field_matches_hint(f, field_hint) and f.get("table", "") in scoped_table_ids
            for f in registry.field_index
        )
        if in_scope:
            continue

        candidates = []
        for f in registry.field_index:
            table_id = f.get("table", "")
            if not table_id or table_id in scoped_table_ids:
                continue
            if not _field_matches_hint(f, field_hint):
                continue
            if not _table_connected_to_scope(table_id, scoped_table_ids, registry):
                continue

            table_info = next(
                (t for t in registry.table_index if t.get("physical_table", t.get("id", "")) == table_id),
                None,
            )
            if not table_info:
                continue
            candidates.append(table_info)

        candidates.sort(key=lambda t: (-(t.get("runtime_priority") or 0), t.get("physical_table", t.get("id", ""))))
        if not candidates:
            continue

        chosen = candidates[0]
        table_id = chosen.get("physical_table", chosen.get("id", ""))
        scoped_table_ids.add(table_id)
        added.append({
            "physical_table": table_id,
            "logical_table": chosen.get("logical_table", ""),
            "ontology_node": chosen.get("ontology_node", ""),
            "ontology_type": chosen.get("ontology_type", ""),
            "role": chosen.get("role", ""),
            "partition": chosen.get("partition", ""),
            "sort_key": 8,
            "metric_align": 1,
            "relevance": 10,
            "runtime_priority": chosen.get("runtime_priority") or 0,
            "scenario_profile": chosen.get("scenario_profile"),
            "primary_metrics": chosen.get("primary_metrics", []),
            "support_reason": f"补充维度 {dim.get('dimension', '')}",
            "support_dimension": dim.get("dimension", "")
        })

    return tables + added


def _field_matches_hint(field_entry: dict, field_hint: str) -> bool:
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


def _table_connected_to_scope(table_id: str, scoped_table_ids: set, registry: Registry) -> bool:
    if table_id in scoped_table_ids:
        return True

    for j in registry.join_graph:
        left = j.get("left_table", j.get("left", ""))
        right = j.get("right_table", j.get("right", ""))
        if left == "*" or right == "*":
            continue
        if left == table_id and right in scoped_table_ids:
            return True
        if right == table_id and left in scoped_table_ids:
            return True
    return False
