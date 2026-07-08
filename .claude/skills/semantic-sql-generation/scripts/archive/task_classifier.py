"""Determine task type from query characteristics."""


def detect_task_type(query: str, routing_hits: list[dict], metric_hits: list[dict]) -> str:
    """Determine task type from query characteristics."""
    diagnostic_words = ["为什么", "为啥", "导致", "原因", "贡献", "下钻", "拆解"]
    report_words = ["报告", "报表", "日报", "周报"]

    for w in diagnostic_words:
        if w in query:
            return "diagnostic_query"
    for w in report_words:
        if w in query:
            return "report_query"

    if metric_hits and len(routing_hits) > 2:
        return "compound_query"
    if metric_hits:
        return "simple_query"
    return "simple_query"
