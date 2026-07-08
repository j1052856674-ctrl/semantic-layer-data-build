"""Clarification Gate (Phase 2.5) —— sits between routing resolution and SQL build.

Determines whether the current spec can proceed to SQL build, or if it needs
custom clarification from the user. Supports both blocking (must clarify) and
non-blocking (auto-default) modes.
"""

from typing import Any


class ClarificationGate:
    """Evaluates whether a resolved spec needs clarification before SQL build."""

    def __init__(self, registry=None):
        self.registry = registry
        # Thresholds for ambiguity detection
        self.AMBIGUITY_SCORE_DIFF = 2       # Ontology ambiguity threshold
        self.TABLE_RELEVANCE_DIFF = 5       # Table ambiguity threshold
        self.METRIC_SCORE_DIFF = 5          # Metric ambiguity threshold
        self.ABSOLUTE_CONFIDENCE_MIN = 10   # Absolute confidence floor (score < 10 triggers clarification)

    def evaluate(
        self,
        *,
        question: str,
        ontology_targets: list[dict],
        routing_hits: list[dict],
        metric_hits: list[dict],
        time_ctx: dict,
        all_tables: list[dict] = None,
        joins: list[dict] = None,
    ) -> dict:
        """
        Evaluate the current resolved state and decide if clarification is needed.

        Returns:
            {
                "blocked": bool,                    # True = cannot proceed without user input
                "reasons": list[str],               # Human-readable reasons
                "suggested_defaults": dict,         # Auto-applied defaults (if any)
                "auto_resolved": list[str],         # Issues auto-resolved without blocking
                "severity": str,                    # "block" | "warn" | "pass"
            }
        """
        reasons = []
        auto_resolved = []
        suggested_defaults = {}
        blocked = False
        severity = "pass"

        # ── 1. Time Clarification ──────────────────────────────────────────────
        time_result = self._check_time(ontology_targets, time_ctx)
        if time_result["needs_clarification"]:
            if time_result["auto_default"]:
                # Auto-apply latest partition default
                auto_resolved.append(
                    f"时间未明确，但 Ontology 节点 {time_result['affected_nodes']} "
                    f"的 time_policy 为 {time_result['policy']}，自动使用最新分区"
                )
                suggested_defaults["time_range"] = "latest_partition"
                suggested_defaults["time_annotation"] = (
                    "未指定时间范围，默认使用最新分区"
                )
            else:
                reasons.append("请提供时间范围（如'昨天'、'最近7天'等），否则可能全表扫描。")
                blocked = True

        # ── 2. Ontology Ambiguity ──────────────────────────────────────────────
        ambiguity = self._check_ontology_ambiguity(routing_hits)
        if ambiguity:
            reasons.append(f"Ontology 存在歧义：{ambiguity}")
            # Non-blocking: system can auto-select based on priority ranking
            severity = "warn"

        # ── 3. Table Selection Ambiguity ───────────────────────────────────────
        if all_tables and len(all_tables) >= 2:
            ambiguity = self._check_table_ambiguity(all_tables)
            if ambiguity:
                reasons.append(f"表选择存在歧义：{ambiguity}")
                # Non-blocking for table ambiguity — SQL builder can handle ranking
                severity = "warn"

        # ── 4. Low-confidence JOIN ───────────────────────────────────────────────
        if joins:
            low_confidence_joins = [j for j in joins if j.get("confidence") == "low"]
            if low_confidence_joins:
                join_names = ", ".join(j["id"] for j in low_confidence_joins)
                reasons.append(f"以下 JOIN 关系可信度较低，请确认：{join_names}")
                severity = "warn"

        # ── 5. Metric Ambiguity ────────────────────────────────────────────────
        if metric_hits and len(metric_hits) > 1:
            ambiguity = self._check_metric_ambiguity(metric_hits)
            if ambiguity:
                reasons.append(f"指标存在歧义：{ambiguity}")
                severity = "warn"

        # ── 6. Absolute Confidence Floor ───────────────────────────────────────
        # Even if there's no ambiguity (score diff > threshold), if the top score
        # is too low, we should still trigger clarification.
        if routing_hits:
            top_hit = routing_hits[0]
            top_score = top_hit.get("match_score", 0)
            if top_score < self.ABSOLUTE_CONFIDENCE_MIN:
                reasons.append(
                    f"匹配置信度较低（最高得分 {top_score} < {self.ABSOLUTE_CONFIDENCE_MIN}），"
                    f"请确认您的问题是否和数据查询相关，或提供更具体的业务词汇。"
                )
                severity = "warn"

        if blocked:
            severity = "block"

        return {
            "blocked": blocked,
            "reasons": reasons,
            "suggested_defaults": suggested_defaults,
            "auto_resolved": auto_resolved,
            "severity": severity,
        }

    def _check_time(self, ontology_targets: list[dict], time_ctx: dict) -> dict:
        """
        Check if time clarification is needed.

        Returns:
            {
                "needs_clarification": bool,
                "auto_default": bool,
                "affected_nodes": list[str],
                "policy": str,
            }
        """
        explicit_time = time_ctx.get("explicit_time")
        needs_clarification = time_ctx.get("needs_time_clarification", True)

        # If user already specified time, no need to clarify
        if explicit_time:
            return {
                "needs_clarification": False,
                "auto_default": False,
                "affected_nodes": [],
                "policy": "explicit_provided",
            }

        # Check time_policy of all resolved ontology targets
        affected_nodes = []
        has_explicit_required = False

        for target in ontology_targets:
            node_id = target.get("node", "")
            # Look up time_policy from registry
            time_policy_info = self._get_time_policy(node_id)
            time_policy = time_policy_info.get("policy", "explicit_required")

            if time_policy == "explicit_required":
                has_explicit_required = True
                affected_nodes.append(node_id)
            elif time_policy == "latest_snapshot_default":
                affected_nodes.append(node_id)
            # not_applicable: skip

        if not has_explicit_required:
            # All nodes allow latest_snapshot_default or not_applicable
            return {
                "needs_clarification": needs_clarification,
                "auto_default": True,
                "affected_nodes": affected_nodes,
                "policy": "latest_snapshot_default",
            }

        # At least one node requires explicit time
        return {
            "needs_clarification": needs_clarification,
            "auto_default": False,
            "affected_nodes": affected_nodes,
            "policy": "explicit_required",
        }

    def _get_time_policy(self, node_id: str) -> dict:
        """Look up time_policy for an ontology node from registry.

        Returns:
            {
                "policy": str,  # explicit_required | latest_snapshot_default | not_applicable
                "config": dict,  # time_policy_config
            }
        """
        if not self.registry:
            return {"policy": "explicit_required", "config": {}}

        for node in self.registry.ontology_nodes:
            if node.get("id", "") == node_id:
                return {
                    "policy": node.get("time_policy", "explicit_required"),
                    "config": node.get("time_policy_config", {})
                }

        return {"policy": "explicit_required", "config": {}}

    def _check_ontology_ambiguity(self, routing_hits: list[dict]) -> str:
        """Check if there are ambiguous ontology targets (multiple high-confidence hits)."""
        if len(routing_hits) < 2:
            return ""

        # Sort by match_score descending
        sorted_hits = sorted(routing_hits, key=lambda x: -x.get("match_score", 0))
        if len(sorted_hits) < 2:
            return ""

        top_score = sorted_hits[0].get("match_score", 0)
        second_score = sorted_hits[1].get("match_score", 0)

        # If top two are close (within threshold), consider ambiguous
        if top_score - second_score <= self.AMBIGUITY_SCORE_DIFF and second_score > 0:
            targets = [h.get("target", "") for h in sorted_hits[:2]]
            return f"匹配到多个相近 Ontology 节点：{', '.join(targets)}，请明确您关注的是哪个业务对象。"

        return ""

    def _check_table_ambiguity(self, all_tables: list[dict]) -> str:
        """Check if there are ambiguous table choices."""
        if len(all_tables) < 2:
            return ""

        # Check if top two tables have similar relevance scores
        top_relevance = all_tables[0].get("relevance", 0)
        second_relevance = all_tables[1].get("relevance", 0)

        if abs(top_relevance - second_relevance) <= 5 and second_relevance > 0:
            tables = [t.get("physical_table", "") for t in all_tables[:2]]
            return f"两张表相关性接近：{', '.join(tables)}，系统将自动选择排名靠前的表，但建议您确认。"

        return ""

    def _check_metric_ambiguity(self, metric_hits: list[dict]) -> str:
        """Check if there are ambiguous metric choices."""
        if len(metric_hits) < 2:
            return ""

        top_score = metric_hits[0].get("match_score", 0)
        second_score = metric_hits[1].get("match_score", 0)

        if top_score - second_score <= 5:
            names = [m.get("name", "") for m in metric_hits[:2]]
            return f"匹配到多个相近指标：{', '.join(names)}，请明确您要查询的具体指标。"

        return ""
