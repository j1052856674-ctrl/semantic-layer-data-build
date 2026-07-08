"""Main resolution engine: combines all phases to resolve a question to SemanticTaskSpec."""

try:
    # When running from project root
    from keyword_parser import extract_business_keywords
    from routing_matcher import match_routing
    from metric_matcher import match_metrics
    from ontology_resolver import resolve_ontology_targets
    from synonym_normalizer import SynonymNormalizer
    from intent_validator import IntentValidator
    from table_resolver import resolve_tables, add_dimension_support_tables
    from field_resolver import resolve_fields
    from rule_resolver import resolve_rules
    from validation_resolver import resolve_validations
    from join_resolver import resolve_joins
    from time_parser import extract_time_context
    from task_classifier import detect_task_type
    from registry import Registry
    from logger import get_logger
    from gate import ClarificationGate
except ImportError:
    # When running from skill scripts directory
    from keyword_parser import extract_business_keywords
    from routing_matcher import match_routing
    from metric_matcher import match_metrics
    from ontology_resolver import resolve_ontology_targets
    from synonym_normalizer import SynonymNormalizer
    from intent_validator import IntentValidator
    from table_resolver import resolve_tables, add_dimension_support_tables
    from field_resolver import resolve_fields
    from rule_resolver import resolve_rules
    from validation_resolver import resolve_validations
    from join_resolver import resolve_joins
    from time_parser import extract_time_context
    from task_classifier import detect_task_type
    from registry import Registry
    from logger import get_logger
    from gate import ClarificationGate


class ResolutionEngine:
    """Main engine that orchestrates the full resolution pipeline."""

    def __init__(self):
        self.registry = Registry()
        self.clarification_gate = ClarificationGate(registry=self.registry)

    def resolve(self, question: str, verbose: bool = False) -> dict:
        """Resolve a natural language question to SemanticTaskSpec."""
        logger = get_logger("semantic-parse")

        logger.info("Starting resolution", question=question)

        # Step 1: Extract keywords
        keywords = extract_business_keywords(question)
        logger.step("keyword_extraction",
                    input_data=question,
                    output_data={"keywords": sorted(keywords), "count": len(keywords)})

        # Step 2: Routing index match
        routing_hits = match_routing(keywords, self.registry)
        logger.step("routing_match",
                    output_data={"hits": len(routing_hits), "top_targets": [h["target"] for h in routing_hits[:3]]})

        if not routing_hits:
            return {
                "task_type": "clarification",
                "business_question": question,
                "clarification": {
                    "required": True,
                    "questions": [
                        "未找到匹配的业务关键词。请确认问题是数据查询类问题，或提供更具体的业务词汇。",
                        f"当前关键词: {sorted(keywords)}"
                    ]
                },
                "ontology_targets": [],
                "analytics_targets": {"metrics": [], "dimensions": [], "features": []},
                "mapping_targets": {"tables": [], "fields": [], "rules": []},
                "constraints": {"time_required": False, "partition_required": False},
                "time_context": extract_time_context(question),
                "validation_checks": []
            }

        # Step 3: Metric match
        metric_hits = match_metrics(keywords, self.registry, question=question)
        logger.step("metric_match",
                    output_data={"hits": len(metric_hits), "metrics": [m["name"] for m in metric_hits]})

        # Step 3.5: Enrich routing_hits with metric ontology nodes
        metric_nodes = set()
        for m in metric_hits:
            for node in m.get("ontology_node", "").split(","):
                node = node.strip()
                if node:
                    metric_nodes.add(node)
        routing_nodes = {h["target"] for h in routing_hits}
        for node in metric_nodes:
            if node and node not in routing_nodes:
                node_info = None
                for n in self.registry.ontology_nodes:
                    if n.get("id", "") == node:
                        node_info = n
                        break
                routing_hits.append({
                    "id": f"metric_derived.{node}",
                    "type": "metric_derived",
                    "target": node,
                    "keywords": [],
                    "description": node_info.get("description", "") if node_info else "",
                    "match_score": 1,
                    "matched_query_keywords": []
                })

        # Step 4: Resolve Ontology targets (separates dimensions)
        ontology_targets, dimension_hints = resolve_ontology_targets(routing_hits, self.registry)
        logger.step("ontology_resolution",
                    output_data={
                        "targets": [t["node"] for t in ontology_targets],
                        "dimensions": [d["dimension"] for d in dimension_hints]
                    })

        # Step 5: Resolve tables
        all_tables = resolve_tables(
            [t for t in ontology_targets if t.get("type") != "analytics_dimension"],
            self.registry,
            metric_hits=metric_hits,
            query_keywords=keywords
        )
        all_tables = add_dimension_support_tables(all_tables, dimension_hints, self.registry)
        logger.step("table_resolution",
                    output_data={
                        "tables": [t["physical_table"] for t in all_tables],
                        "count": len(all_tables)
                    })

        # Step 6: Resolve fields
        unique_fields, candidate_fields = resolve_fields(
            ontology_targets, all_tables, self.registry,
            query_keywords=keywords, dimension_hints=dimension_hints,
            return_candidates=True
        )
        logger.step("field_resolution",
                    output_data={"fields": [f["field"] for f in unique_fields[:15]], "count": len(unique_fields)})

        # Step 7: Resolve rules
        all_rules = resolve_rules(ontology_targets, metric_hits, self.registry, tables=all_tables)
        logger.step("rule_resolution",
                    output_data={"rules": [r["id"] for r in all_rules], "count": len(all_rules)})

        # Step 8: Resolve validations
        validations = resolve_validations(all_tables, self.registry)
        logger.step("validation_resolution",
                    output_data={"validations": [v["id"] for v in validations], "count": len(validations)})

        # Step 9: Resolve JOINs
        joins = resolve_joins(all_tables, self.registry, dimension_hints=dimension_hints)
        logger.step("join_resolution",
                    output_data={"joins": [j["id"] for j in joins], "count": len(joins)})

        # Step 10: Time context
        time_ctx = extract_time_context(question)
        logger.step("time_extraction", output_data=time_ctx)

        # Step 11: Clarification Gate (NEW)
        gate_result = self.clarification_gate.evaluate(
            question=question,
            ontology_targets=ontology_targets,
            routing_hits=routing_hits,
            metric_hits=metric_hits,
            time_ctx=time_ctx,
            all_tables=all_tables,
            joins=joins,
        )
        logger.step("clarification_gate",
                    output_data={
                        "blocked": gate_result["blocked"],
                        "reasons": gate_result["reasons"],
                        "auto_resolved": gate_result["auto_resolved"],
                        "severity": gate_result["severity"],
                    })

        # Apply auto-defaults for time if any
        if gate_result["auto_resolved"]:
            time_ctx["needs_time_clarification"] = False
            time_ctx["auto_default_applied"] = True
            time_ctx["auto_default_reason"] = gate_result["auto_resolved"]

        # Step 12: Task type
        task_type = detect_task_type(question, routing_hits, metric_hits)
        logger.step("task_classification", output_data={"task_type": task_type})

        # Step 13: Build semantic_context (NEW)
        # Assembles structured semantic context for Phase 3 SQL generation
        semantic_context = self._build_semantic_context(
            ontology_targets=ontology_targets,
            all_tables=all_tables,
            unique_fields=unique_fields,
            all_rules=all_rules,
            metric_hits=metric_hits,
            time_ctx=time_ctx,
            dimension_hints=dimension_hints,
        )
        logger.step("semantic_context",
                    output_data={
                        "field_relations": len(semantic_context.get("field_relations", [])),
                        "field_enums": len(semantic_context.get("field_enums", {})),
                        "metric_calibers": len(semantic_context.get("metric_calibers", [])),
                        "time_field_semantics": len(semantic_context.get("time_field_semantics", [])),
                        "dimension_drilldowns": len(semantic_context.get("dimension_drilldowns", [])),
                    })

        # Build final spec
        draft_warnings = [f"{t['node']} 状态为 {t['status']}, 待业务确认"
                          for t in ontology_targets if "draft" in t.get("status", "")]

        pending_review_nodes = [t["node"] for t in ontology_targets if "draft" in t.get("status", "")]
        sql_annotations = []
        if pending_review_nodes:
            sql_annotations.append(f"⚠ 待复核 Ontology: {', '.join(pending_review_nodes)}")
        if time_ctx.get("resolved_time_range"):
            sql_annotations.append(f"时间解析: {time_ctx['explicit_time']} → {time_ctx['resolved_time_range']}")
        elif time_ctx.get("auto_default_applied"):
            sql_annotations.append("时间策略: 未指定时间，自动使用最新分区")

        # Add auto-resolved annotations
        for resolved in gate_result["auto_resolved"]:
            sql_annotations.append(f"自动解决: {resolved}")

        partition_info = []
        for t in all_tables:
            p = t.get("partition", "")
            if p and p not in ("无分区信息", "待确认", None):
                partition_info.append(f"{t['physical_table']} 分区: {p}")
            elif p in ("待确认", None) and "backtrack" in t.get('physical_table', ''):
                partition_info.append(f"{t['physical_table']} 疑似分区: f_p_date (需确认)")

        partition_required = bool(partition_info) or any(
            "snapshot" in t.get("ontology_node", "") for t in ontology_targets
        )

        table_list = []
        for t in all_tables:
            tl = {"physical_table": t["physical_table"], "source": "data/semantic-registry/table_index.jsonl"}
            if t.get("logical_table"):
                tl["logical_table"] = t["logical_table"]
            table_list.append(tl)

        field_list = [{"field": f["field"], "semantic_type": f.get("semantic_type", "")}
                      for f in unique_fields[:15]]
        dimension_list = [d["dimension"] for d in dimension_hints] if dimension_hints else []
        rule_list = [r["id"] for r in all_rules]

        # Extract metric table references for SQL builder (table_id > primary_table)
        metric_table_id = None
        metric_primary_table = None
        if metric_hits:
            first_metric = metric_hits[0]
            metric_table_id = first_metric.get("table_id")
            metric_primary_table = first_metric.get("primary_table")

        spec = {
            "task_type": task_type,
            "business_question": question,
            "ontology_targets": ontology_targets,
            "metric_table_id": metric_table_id,
            "metric_primary_table": metric_primary_table,
            "analytics_targets": {
                "metrics": [m["id"] for m in metric_hits],
                "dimensions": dimension_list,
                "features": []
            },
            "mapping_targets": {
                "tables": table_list,
                "fields": field_list,
                "rules": rule_list
            },
            "constraints": {
                "time_required": time_ctx.get("explicit_time") is not None or not time_ctx.get("needs_time_clarification"),
                "partition_required": partition_required,
                "partition_hints": partition_info,
                "pii_policy": "mask_or_aggregate",
                "security_level": "normal"
            },
            "time_context": time_ctx,
            "join_candidates": joins if joins else None,
            "evidence_policy": {
                "domains_read_required": len(draft_warnings) > 0,
                "reason": "; ".join(draft_warnings) if draft_warnings else ""
            },
            "sql_annotations": sql_annotations,
            "semantic_context": semantic_context,  # NEW
            "clarification": {
                "required": False,
                "questions": [],
                "gate_result": gate_result,
            }
        }

        # Populate clarification questions from gate_result
        if gate_result["blocked"]:
            spec["clarification"]["required"] = True
            spec["clarification"]["questions"] = gate_result["reasons"]
        elif gate_result["reasons"]:
            # Non-blocking warnings
            spec["clarification"]["questions"] = gate_result["reasons"]
            spec["clarification"]["severity"] = gate_result["severity"]

        for j in joins:
            if j.get("confidence") == "low":
                spec["clarification"]["questions"].append(
                    f"JOIN 关系 {j['id']} 可信度为 low，{j.get('risk', '')}")

        spec["validation_checks"] = []
        if partition_required:
            spec["validation_checks"].append("SQL 必须包含分区字段过滤")
        for r in all_rules:
            if "unit" in r.get("id", "") or "换算" in r.get("name", ""):
                spec["validation_checks"].append(r.get("name", "") + ": " + r.get("expression", ""))
        spec["validation_checks"].append("禁止 SELECT *，明确列出所需字段")

        return spec

    def resolve_with_intent(self, question: str, intent_data: dict, verbose: bool = False) -> dict:
        """
        Resolve with StructuredIntent from LLM (Skill).

        When intent_data is provided, skip keyword/routing/metric py parsing
        and use entities/metrics/time from LLM directly.

        Args:
            question: User natural language question
            intent_data: StructuredIntent JSON from LLM (Skill)
                          {
                              "intent": "query",
                              "entities": [{"text": "...", "normalized": "ont.xxx"}],
                              "time_context": {"explicit_time": "...", "time_type": "..."},
                              "metrics": ["metric.xxx"],
                              "dimensions": ["..."],
                              "confidence": 0.92
                          }
            verbose: Debug flag

        Returns:
            SemanticTaskSpec dict
        """
        logger = get_logger("semantic-parse")
        logger.info("Starting resolution with LLM intent", question=question)

        # NEW v3.1: Synonym normalization + Registry validation
        normalizer = SynonymNormalizer(registry=self.registry)
        validator = IntentValidator(registry=self.registry)

        # Normalize entities: LLM 输出原始文本 → 脚本确定性归一化
        entities = intent_data.get("entities", [])
        for entity in entities:
            text = entity.get("text", "")
            normalized = entity.get("normalized", "")
            if text and not normalized:
                # LLM 只给了 text，脚本归一化
                entity["normalized"] = normalizer.normalize_entity(text) or ""
            elif text and normalized:
                # LLM 给了 normalized，脚本校验并可能纠正
                if not normalizer.validate_ontology_id(normalized):
                    corrected = normalizer.auto_correct_ontology(normalized)
                    if corrected:
                        entity["normalized"] = corrected

        # Normalize metrics
        metrics = intent_data.get("metrics", [])
        for i, metric in enumerate(metrics):
            if isinstance(metric, dict):
                text = metric.get("text", "")
                if text and not metric.get("id"):
                    metric["id"] = normalizer.normalize_metric(text) or ""
            elif isinstance(metric, str):
                # metric 是字符串 ID，校验存在性
                if not normalizer.validate_metric_id(metric):
                    corrected = normalizer.auto_correct_metric(metric)
                    if corrected:
                        metrics[i] = corrected

        # Validate intent_data against Registry
        validation_result = validator.validate(intent_data)
        if not validation_result.valid:
            logger.error("Intent validation failed", errors=validation_result.errors)
            return {
                "task_type": "clarification",
                "business_question": question,
                "clarification": {
                    "required": True,
                    "questions": [
                        "LLM 解析结果存在以下问题，请确认：",
                        *validation_result.errors
                    ],
                    "auto_corrected": validation_result.auto_corrected,
                    "warnings": validation_result.warnings,
                },
                "ontology_targets": [],
                "analytics_targets": {"metrics": [], "dimensions": [], "features": []},
                "mapping_targets": {"tables": [], "fields": [], "rules": []},
                "constraints": {"time_required": False, "partition_required": False},
                "time_context": intent_data.get("time_context", {}),
                "validation_checks": []
            }

        # Log auto-corrections
        if validation_result.auto_corrected:
            logger.warning(
                "Auto-corrected intent entities/metrics",
                corrections=validation_result.auto_corrected
            )

        # Step 1~3: Build routing_hits and metric_hits from intent_data
        routing_hits = self._build_routing_from_intent(intent_data)
        metric_hits = self._build_metrics_from_intent(intent_data)

        logger.step("llm_intent_parse",
                    output_data={
                        "entities": [e.get("normalized", "") for e in intent_data.get("entities", [])],
                        "metrics": intent_data.get("metrics", []),
                        "confidence": intent_data.get("confidence", 0.0),
                        "auto_corrected": validation_result.auto_corrected,
                        "validation_warnings": validation_result.warnings,
                    })

        if not routing_hits:
            return {
                "task_type": "clarification",
                "business_question": question,
                "clarification": {
                    "required": True,
                    "questions": [
                        "LLM 未解析到有效的业务实体。请确认问题是数据查询类问题，或提供更具体的业务词汇。",
                        f"当前意图: {intent_data}"
                    ]
                },
                "ontology_targets": [],
                "analytics_targets": {"metrics": [], "dimensions": [], "features": []},
                "mapping_targets": {"tables": [], "fields": [], "rules": []},
                "constraints": {"time_required": False, "partition_required": False},
                "time_context": intent_data.get("time_context", {}),
                "validation_checks": []
            }

        # Step 3.5: Enrich routing_hits with metric ontology nodes
        metric_nodes = set()
        for m in metric_hits:
            for node in m.get("ontology_node", "").split(","):
                node = node.strip()
                if node:
                    metric_nodes.add(node)
        routing_nodes = {h["target"] for h in routing_hits}
        for node in metric_nodes:
            if node and node not in routing_nodes:
                node_info = None
                for n in self.registry.ontology_nodes:
                    if n.get("id", "") == node:
                        node_info = n
                        break
                routing_hits.append({
                    "id": f"metric_derived.{node}",
                    "type": "metric_derived",
                    "target": node,
                    "keywords": [],
                    "description": node_info.get("description", "") if node_info else "",
                    "match_score": 1,
                    "matched_query_keywords": []
                })

        # Step 4+: Same as resolve()
        return self._resolve_from_hits(question, routing_hits, metric_hits, intent_data)

    def _build_routing_from_intent(self, intent_data: dict) -> list[dict]:
        """Build routing_hits from LLM intent entities."""
        routing_hits = []
        entities = intent_data.get("entities", [])

        for entity in entities:
            normalized = entity.get("normalized", "")
            if not normalized:
                continue

            # Look up node in registry
            node_info = None
            for n in self.registry.ontology_nodes:
                if n.get("id", "") == normalized:
                    node_info = n
                    break

            if node_info:
                routing_hits.append({
                    "id": f"llm_derived.{normalized}",
                    "type": "llm_derived",
                    "target": normalized,
                    "keywords": entity.get("text", "").split(),
                    "description": node_info.get("description", ""),
                    "match_score": intent_data.get("confidence", 0.8),
                    "matched_query_keywords": [entity.get("text", "")],
                })

        return routing_hits

    def _build_metrics_from_intent(self, intent_data: dict) -> list[dict]:
        """Build metric_hits from LLM intent metrics."""
        metric_hits = []
        metrics = intent_data.get("metrics", [])

        for metric_id in metrics:
            # Look up metric in registry
            for m in self.registry.metric_index:
                if m.get("id", "") == metric_id:
                    metric_hits.append(m)
                    break

        return metric_hits

    def _resolve_from_hits(self, question: str, routing_hits: list, metric_hits: list, intent_data: dict) -> dict:
        """Continue resolution from routing_hits and metric_hits (same as resolve() Step 4+)."""
        logger = get_logger("semantic-parse")

        # Step 4: Resolve Ontology targets (separates dimensions)
        ontology_targets, dimension_hints = resolve_ontology_targets(routing_hits, self.registry)
        logger.step("ontology_resolution",
                    output_data={
                        "targets": [t["node"] for t in ontology_targets],
                        "dimensions": [d["dimension"] for d in dimension_hints]
                    })

        # Step 5: Resolve tables
        all_tables = resolve_tables(
            [t for t in ontology_targets if t.get("type") != "analytics_dimension"],
            self.registry,
            metric_hits=metric_hits,
            query_keywords=set()  # No keywords from LLM intent
        )
        all_tables = add_dimension_support_tables(all_tables, dimension_hints, self.registry)
        logger.step("table_resolution",
                    output_data={
                        "tables": [t["physical_table"] for t in all_tables],
                        "count": len(all_tables)
                    })

        # Step 6: Resolve fields
        unique_fields, candidate_fields = resolve_fields(
            ontology_targets, all_tables, self.registry,
            query_keywords=set(), dimension_hints=dimension_hints,
            return_candidates=True
        )
        logger.step("field_resolution",
                    output_data={"fields": [f["field"] for f in unique_fields[:15]], "count": len(unique_fields)})

        # Step 7: Resolve rules
        all_rules = resolve_rules(ontology_targets, metric_hits, self.registry, tables=all_tables)
        logger.step("rule_resolution",
                    output_data={"rules": [r["id"] for r in all_rules], "count": len(all_rules)})

        # Step 8: Resolve validations
        validations = resolve_validations(all_tables, self.registry)
        logger.step("validation_resolution",
                    output_data={"validations": [v["id"] for v in validations], "count": len(validations)})

        # Step 9: Resolve JOINs
        joins = resolve_joins(all_tables, self.registry, dimension_hints=dimension_hints)
        logger.step("join_resolution",
                    output_data={"joins": [j["id"] for j in joins], "count": len(joins)})

        # Step 10: Time context (from LLM intent or extract)
        time_ctx = intent_data.get("time_context", {})
        if not time_ctx:
            time_ctx = extract_time_context(question)
        logger.step("time_extraction", output_data=time_ctx)

        # Step 11: Clarification Gate
        gate_result = self.clarification_gate.evaluate(
            question=question,
            ontology_targets=ontology_targets,
            routing_hits=routing_hits,
            metric_hits=metric_hits,
            time_ctx=time_ctx,
            all_tables=all_tables,
            joins=joins,
        )
        logger.step("clarification_gate",
                    output_data={
                        "blocked": gate_result["blocked"],
                        "reasons": gate_result["reasons"],
                        "auto_resolved": gate_result["auto_resolved"],
                        "severity": gate_result["severity"],
                    })

        # Apply auto-defaults for time if any
        if gate_result["auto_resolved"]:
            time_ctx["needs_time_clarification"] = False
            time_ctx["auto_default_applied"] = True
            time_ctx["auto_default_reason"] = gate_result["auto_resolved"]

        # Step 12: Task type
        task_type = detect_task_type(question, routing_hits, metric_hits)
        logger.step("task_classification", output_data={"task_type": task_type})

        # Step 13: Build semantic_context
        semantic_context = self._build_semantic_context(
            ontology_targets=ontology_targets,
            all_tables=all_tables,
            unique_fields=unique_fields,
            all_rules=all_rules,
            metric_hits=metric_hits,
            time_ctx=time_ctx,
            dimension_hints=dimension_hints,
        )
        logger.step("semantic_context",
                    output_data={
                        "field_relations": len(semantic_context.get("field_relations", [])),
                        "field_enums": len(semantic_context.get("field_enums", {})),
                        "metric_calibers": len(semantic_context.get("metric_calibers", [])),
                        "time_field_semantics": len(semantic_context.get("time_field_semantics", [])),
                        "dimension_drilldowns": len(semantic_context.get("dimension_drilldowns", [])),
                    })

        # Build final spec
        draft_warnings = [f"{t['node']} 状态为 {t['status']}, 待业务确认"
                          for t in ontology_targets if "draft" in t.get("status", "")]

        pending_review_nodes = [t["node"] for t in ontology_targets if "draft" in t.get("status", "")]
        sql_annotations = []
        if pending_review_nodes:
            sql_annotations.append(f"⚠ 待复核 Ontology: {', '.join(pending_review_nodes)}")
        if time_ctx.get("resolved_time_range"):
            sql_annotations.append(f"时间解析: {time_ctx['explicit_time']} → {time_ctx['resolved_time_range']}")
        elif time_ctx.get("auto_default_applied"):
            sql_annotations.append("时间策略: 未指定时间，自动使用最新分区")

        # Add auto-resolved annotations
        for resolved in gate_result["auto_resolved"]:
            sql_annotations.append(f"自动解决: {resolved}")

        partition_info = []
        for t in all_tables:
            p = t.get("partition", "")
            if p and p not in ("无分区信息", "待确认", None):
                partition_info.append(f"{t['physical_table']} 分区: {p}")
            elif p in ("待确认", None) and "backtrack" in t.get('physical_table', ''):
                partition_info.append(f"{t['physical_table']} 疑似分区: f_p_date (需确认)")

        partition_required = bool(partition_info) or any(
            "snapshot" in t.get("ontology_node", "") for t in ontology_targets
        )

        table_list = []
        for t in all_tables:
            tl = {"physical_table": t["physical_table"], "source": "data/semantic-registry/table_index.jsonl"}
            if t.get("logical_table"):
                tl["logical_table"] = t["logical_table"]
            table_list.append(tl)

        field_list = [{"field": f["field"], "semantic_type": f.get("semantic_type", "")}
                      for f in unique_fields[:15]]
        dimension_list = [d["dimension"] for d in dimension_hints] if dimension_hints else []
        rule_list = [r["id"] for r in all_rules]

        # Extract metric table references for SQL builder (table_id > primary_table)
        metric_table_id = None
        metric_primary_table = None
        if metric_hits:
            first_metric = metric_hits[0]
            metric_table_id = first_metric.get("table_id")
            metric_primary_table = first_metric.get("primary_table")

        spec = {
            "task_type": task_type,
            "business_question": question,
            "ontology_targets": ontology_targets,
            "metric_table_id": metric_table_id,
            "metric_primary_table": metric_primary_table,
            "analytics_targets": {
                "metrics": [m["id"] for m in metric_hits],
                "dimensions": dimension_list,
                "features": []
            },
            "mapping_targets": {
                "tables": table_list,
                "fields": field_list,
                "rules": rule_list
            },
            "constraints": {
                "time_required": time_ctx.get("explicit_time") is not None or not time_ctx.get("needs_time_clarification"),
                "partition_required": partition_required,
                "partition_hints": partition_info,
                "pii_policy": "mask_or_aggregate",
                "security_level": "normal"
            },
            "time_context": time_ctx,
            "join_candidates": joins if joins else None,
            "evidence_policy": {
                "domains_read_required": len(draft_warnings) > 0,
                "reason": "; ".join(draft_warnings) if draft_warnings else ""
            },
            "sql_annotations": sql_annotations,
            "semantic_context": semantic_context,
            "clarification": {
                "required": False,
                "questions": [],
                "gate_result": gate_result,
            },
            "llm_intent": intent_data,  # NEW: include LLM intent for debugging
        }

        # Populate clarification questions from gate_result
        if gate_result["blocked"]:
            spec["clarification"]["required"] = True
            spec["clarification"]["questions"] = gate_result["reasons"]
        elif gate_result["reasons"]:
            spec["clarification"]["questions"] = gate_result["reasons"]
            spec["clarification"]["severity"] = gate_result["severity"]

        for j in joins:
            if j.get("confidence") == "low":
                spec["clarification"]["questions"].append(
                    f"JOIN 关系 {j['id']} 可信度为 low，{j.get('risk', '')}")

        spec["validation_checks"] = []
        if partition_required:
            spec["validation_checks"].append("SQL 必须包含分区字段过滤")
        for r in all_rules:
            if "unit" in r.get("id", "") or "换算" in r.get("name", ""):
                spec["validation_checks"].append(r.get("name", "") + ": " + r.get("expression", ""))
        spec["validation_checks"].append("禁止 SELECT *，明确列出所需字段")

        return spec

    def _build_semantic_context(
        self,
        ontology_targets: list[dict],
        all_tables: list[dict],
        unique_fields: list[dict],
        all_rules: list[dict],
        metric_hits: list[dict],
        time_ctx: dict,
        dimension_hints: list[dict],
    ) -> dict:
        """
        Build semantic_context from Registry data for Phase 3 SQL generation.

        Sources:
        - field_relations: rule_index.expression + required_fields
        - field_enums: field_index.semantic_type (discrete enum fields)
        - metric_calibers: metric_index.value_field + rule_index.expression
        - time_field_semantics: field_index.business_meaning (time fields)
        - dimension_drilldowns: ontology_nodes.dimensions + field_index
        """
        semantic_context = {
            "field_relations": [],
            "field_enums": {},
            "metric_calibers": [],
            "time_field_semantics": [],
            "dimension_drilldowns": [],
        }

        # 1. field_relations: extract from rules
        for rule in all_rules:
            expression = rule.get("expression", "")
            required_fields = rule.get("required_fields", [])
            if expression and required_fields:
                semantic_context["field_relations"].append({
                    "rule_id": rule.get("id", ""),
                    "expression": expression,
                    "required_fields": required_fields,
                    "source": "rule_index",
                })

        # 2. field_enums: find fields with semantic_type containing "枚举" (enum/discrete)
        for field in unique_fields:
            semantic_type = field.get("semantic_type", "")
            if "枚举" in str(semantic_type) or "enum" in str(semantic_type).lower():
                # Note: actual enum values are not yet in field_index
                # This marks the field as needing enum values
                semantic_context["field_enums"][field.get("field", "")] = {
                    "semantic_type": semantic_type,
                    "status": "enum_values_not_available",
                    "note": "Enum values need to be added to field_index or a separate mapping file",
                }

        # 3. metric_calibers: extract from metric hits and rules
        for metric in metric_hits:
            metric_id = metric.get("id", "")
            value_field = metric.get("value_field", "")
            unit = metric.get("unit", "")
            # Find applicable rules for this metric
            applicable_rules = []
            for rule in all_rules:
                applies_to_metrics = rule.get("applies_to_metrics", [])
                if metric.get("name", "") in applies_to_metrics or metric_id in applies_to_metrics:
                    applicable_rules.append(rule.get("id", ""))

            if value_field:
                semantic_context["metric_calibers"].append({
                    "metric_id": metric_id,
                    "name": metric.get("name", ""),
                    "value_field": value_field,
                    "unit": unit,
                    "applicable_rules": applicable_rules,
                    "source": "metric_index + rule_index",
                })

        # 4. time_field_semantics: find fields with semantic_type containing "时间" (time)
        for field in unique_fields:
            semantic_type = field.get("semantic_type", "")
            business_meaning = field.get("business_meaning", "")
            if "时间" in str(semantic_type) or "time" in str(semantic_type).lower():
                semantic_context["time_field_semantics"].append({
                    "field": field.get("field", ""),
                    "semantic_type": semantic_type,
                    "business_meaning": business_meaning,
                    "source": "field_index",
                })

        # 5. dimension_drilldowns: from dimension hints and ontology targets
        # First, collect dimension fields from unique_fields that are not measures
        dimension_fields = []
        for field in unique_fields:
            semantic_type = field.get("semantic_type", "")
            # Exclude measure/数值 fields from dimensions
            if semantic_type and "数值" not in str(semantic_type) and "measure" not in str(semantic_type).lower():
                dimension_fields.append(field.get("field", ""))

        if dimension_fields:
            semantic_context["dimension_drilldowns"].append({
                "dimension": "可用维度",
                "fields": dimension_fields,
                "source": "field_index (non-measure fields)",
            })

        # 6. field_scoping: 多表字段歧义消解
        field_appearances = {}  # {field_name: [table1, table2, ...]}
        for field in unique_fields:
            field_name = field.get("field", "")
            table_name = field.get("table", "")
            if field_name and table_name:
                field_appearances.setdefault(field_name, []).append(table_name)

        semantic_context["field_scoping"] = []
        for field_name, tables in field_appearances.items():
            if len(tables) > 1:
                # 多表歧义字段
                semantic_context["field_scoping"].append({
                    "field": field_name,
                    "ambiguous": True,
                    "appears_in": tables,
                    "recommendation": "必须使用完整表前缀",
                    "example": f"{' OR '.join([f'{t}.{field_name}' for t in tables[:2]])}..."
                })
            else:
                # 单表唯一字段
                semantic_context["field_scoping"].append({
                    "field": field_name,
                    "ambiguous": False,
                    "primary_table": tables[0],
                    "recommendation": "可直接使用字段名",
                })

        return semantic_context
