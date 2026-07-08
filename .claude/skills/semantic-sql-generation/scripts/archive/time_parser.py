"""Extract time context from user question."""

import re


_TIME_PATTERNS = {
    r'昨天|昨日': {"resolved": "yesterday", "range": "dt = date_sub(current_date, interval 1 day)"},
    r'前天': {"resolved": "day before yesterday", "range": "dt = date_sub(current_date, interval 2 days)"},
    r'今天': {"resolved": "today", "range": "dt = current_date"},
    r'本周': {"resolved": "this week", "range": "dt >= date_trunc('week', current_date)"},
    r'上月': {"resolved": "last month", "range": "dt >= date_trunc('month', date_sub(current_date, interval 1 month)) AND dt < date_trunc('month', current_date)"},
    r'本月': {"resolved": "this month", "range": "dt >= date_trunc('month', current_date)"},
    r'最近\s*(\d+)\s*天|近\s*(\d+)\s*天': {"resolved": "last N days", "range": "dt >= date_sub(current_date, interval N day)"},
    r'近\s*(\d+)\s*个月|最近\s*(\d+)\s*个月': {"resolved": "last N months", "range": "dt >= date_sub(current_date, interval N month)"},
    r'最近\s*30\s*天|近30天': {"resolved": "last 30 days", "range": "dt >= date_sub(current_date, interval 30 day)"},
}


def extract_time_context(question: str) -> dict:
    """Extract time context from question."""
    for pattern, info in _TIME_PATTERNS.items():
        m = re.search(pattern, question)
        if m:
            if m.groups():
                n = m.group(1) or m.group(2)
                info["range"] = info["range"].replace("N", n)
            return {
                "explicit_time": m.group(0),
                "resolved_time_range": info["range"],
                "needs_time_clarification": False
            }

    return {
        "explicit_time": None,
        "resolved_time_range": None,
        "needs_time_clarification": True
    }
