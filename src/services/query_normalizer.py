"""查询标准化模块 — 解析自然语言查询中的时间词和常见表达。

将口语化时间表达（如"昨天"、"最近7天"、"上月"）解析为标准时间范围，
并返回移除时间词后的清洗查询文本。
"""

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Optional


@dataclass
class TimeRange:
    """解析后的时间范围。

    Attributes:
        start: 起始时间（含）。
        end: 结束时间（不含），即 end 是下个时间段的起点。
        raw_text: 原始时间表达文本，如"昨天"。
    """

    start: datetime
    end: datetime
    raw_text: str


@dataclass
class NormalizedQuery:
    """标准化后的查询结果。

    Attributes:
        original: 用户原始查询文本。
        time_range: 解析出的时间范围，若无时间词则为 None。
        cleaned_query: 移除时间词后的查询文本。
    """

    original: str
    time_range: Optional[TimeRange]
    cleaned_query: str


# 时间词模式：按匹配优先级排列，长模式优先以防部分匹配
_TIME_PATTERN_ORDER = [
    # 相对天数类：最近N天、近N天
    (r"(最近|近)\s*(\d+)\s*天", "relative_days"),
    # 固定口语词
    (r"前天", "two_days_ago"),
    (r"昨天", "yesterday"),
    (r"今天", "today"),
    # 周期类
    (r"上周", "last_week"),
    (r"本月", "this_month"),
    (r"上月", "last_month"),
    # 月份+N天类
    (r"(最近|近)\s*(\d+)\s*个?月", "relative_months"),
]

# 预编译正则表达式列表
_TIME_REGEXES: list[tuple[re.Pattern, str]] = [
    (re.compile(pattern, re.IGNORECASE), tag)
    for pattern, tag in _TIME_PATTERN_ORDER
]


def _resolve_time_range(
    tag: str,
    match: re.Match,
    ref: date,
) -> TimeRange:
    """根据匹配标签和参考日期计算 TimeRange。

    Args:
        tag: 匹配类型标签。
        match: 正则匹配对象（用于提取数字参数）。
        ref: 基准日期。

    Returns:
        对应的 TimeRange 对象。
    """
    if tag == "today":
        start = datetime(ref.year, ref.month, ref.day)
        end = start + timedelta(days=1)
        return TimeRange(start=start, end=end, raw_text=match.group(0))

    if tag == "yesterday":
        d = ref - timedelta(days=1)
        start = datetime(d.year, d.month, d.day)
        end = start + timedelta(days=1)
        return TimeRange(start=start, end=end, raw_text=match.group(0))

    if tag == "two_days_ago":
        d = ref - timedelta(days=2)
        start = datetime(d.year, d.month, d.day)
        end = start + timedelta(days=1)
        return TimeRange(start=start, end=end, raw_text=match.group(0))

    if tag == "relative_days":
        n = int(match.group(2))
        start = datetime(ref.year, ref.month, ref.day) - timedelta(days=n)
        end = datetime(ref.year, ref.month, ref.day) + timedelta(days=1)
        return TimeRange(start=start, end=end, raw_text=match.group(0))

    if tag == "relative_months":
        n = int(match.group(2))
        # 按月偏移：逐月回退
        start_date = _subtract_months(ref, n)
        start = datetime(start_date.year, start_date.month, start_date.day)
        end = datetime(ref.year, ref.month, ref.day) + timedelta(days=1)
        return TimeRange(start=start, end=end, raw_text=match.group(0))

    if tag == "last_week":
        # 上周：上周一到本周一（不含本周一）
        weekday = ref.weekday()  # 0=Monday
        days_to_monday = weekday  # 本周一距离今天
        this_monday = ref - timedelta(days=days_to_monday)
        last_monday = this_monday - timedelta(days=7)
        start = datetime(last_monday.year, last_monday.month, last_monday.day)
        end = datetime(this_monday.year, this_monday.month, this_monday.day)
        return TimeRange(start=start, end=end, raw_text=match.group(0))

    if tag == "this_month":
        start = datetime(ref.year, ref.month, 1)
        end = _first_day_of_next_month(ref)
        return TimeRange(start=start, end=end, raw_text=match.group(0))

    if tag == "last_month":
        first_of_this_month = date(ref.year, ref.month, 1)
        first_of_last_month = _subtract_months_from_first(first_of_this_month, 1)
        start = datetime(first_of_last_month.year, first_of_last_month.month, 1)
        end = datetime(ref.year, ref.month, 1)
        return TimeRange(start=start, end=end, raw_text=match.group(0))

    # 未知标签，不应到达此处
    raise ValueError(f"Unknown time tag: {tag}")


def _subtract_months(ref: date, months: int) -> date:
    """从参考日期回退 N 个月，保持日号不超过目标月份最大天数。

    Args:
        ref: 基准日期。
        months: 回退月数。

    Returns:
        回退后的日期。
    """
    year = ref.year
    month = ref.month - months
    while month <= 0:
        year -= 1
        month += 12
    day = min(ref.day, _days_in_month(year, month))
    return date(year, month, day)


def _subtract_months_from_first(first: date, months: int) -> date:
    """从月份第一天回退 N 个月。

    Args:
        first: 月份第一天。
        months: 回退月数。

    Returns:
        回退后月份的第一天。
    """
    year = first.year
    month = first.month - months
    while month <= 0:
        year -= 1
        month += 12
    return date(year, month, 1)


def _first_day_of_next_month(ref: date) -> datetime:
    """计算下个月第一天对应的 datetime。

    Args:
        ref: 基准日期。

    Returns:
        下个月1日的 datetime。
    """
    year = ref.year
    month = ref.month + 1
    if month > 12:
        year += 1
        month = 1
    return datetime(year, month, 1)


def _days_in_month(year: int, month: int) -> int:
    """计算指定年份月份的天数。

    Args:
        year: 年份。
        month: 月份。

    Returns:
        该月天数。
    """
    if month == 12:
        next_month = date(year + 1, 1, 1)
    else:
        next_month = date(year, month + 1, 1)
    return (next_month - date(year, month, 1)).days


def normalize(query: str, reference_date: Optional[date] = None) -> NormalizedQuery:
    """标准化自然语言查询，提取时间词并解析为时间范围。

    Args:
        query: 用户原始查询，如"昨天的成交额是多少"。
        reference_date: 基准日期，默认今天。

    Returns:
        NormalizedQuery 对象，包含原始查询、时间范围和清洗后的查询。
    """
    if not query:
        return NormalizedQuery(
            original=query or "",
            time_range=None,
            cleaned_query=query or "",
        )

    ref = reference_date or date.today()

    # 遍历时间词模式，优先匹配长模式
    matched_range: Optional[TimeRange] = None
    matched_text: Optional[str] = None

    for regex, tag in _TIME_REGEXES:
        m = regex.search(query)
        if m:
            matched_range = _resolve_time_range(tag, m, ref)
            matched_text = m.group(0)
            break  # 只取第一个匹配的时间词

    if matched_range is None or matched_text is None:
        return NormalizedQuery(
            original=query,
            time_range=None,
            cleaned_query=query,
        )

    # 移除匹配的时间词文本，清理多余空格和连接词（的/了等）
    cleaned = query.replace(matched_text, "")
    # 移除时间词后可能残留的"的"、"了"等连接词
    cleaned = re.sub(r"^\s*(的+\s*)", "", cleaned)
    cleaned = re.sub(r"\s*的+\s*$", "", cleaned)
    cleaned = re.sub(r"\s*的\s+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # 如果清理后为空，保留原始查询
    if not cleaned:
        cleaned = query

    return NormalizedQuery(
        original=query,
        time_range=matched_range,
        cleaned_query=cleaned,
    )
