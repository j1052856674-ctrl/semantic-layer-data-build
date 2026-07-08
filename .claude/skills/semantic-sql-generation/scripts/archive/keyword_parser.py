"""Extract business keywords from Chinese natural language questions."""

import re


# Common stop words to remove before keyword extraction
_STOP_WORDS = {
    "的", "了", "是", "在", "我", "你", "他", "她", "它",
    "和", "或", "与", "及", "有", "无", "不", "没",
    "一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
    "请", "帮", "看", "查", "询", "算", "统计", "能", "吗",
    "下", "上", "中", "里", "外", "过", "都", "也",
    "按", "组", "分", "排", "总", "合", "平",
    "每", "哪", "谁", "啥", "多", "几",
}


def _is_cjk(c: str) -> bool:
    """Check if a character is a CJK (Chinese, Japanese, Korean) character."""
    return '一' <= c <= '鿿'


def extract_business_keywords(question: str) -> set[str]:
    """Extract business keywords from a Chinese question.

    Returns a set of keywords including Chinese characters and English tokens.
    Uses sliding window to capture overlapping bigrams and trigrams.
    """
    keywords = set()

    # Collect CJK characters
    cjk_chars = [c for c in question if _is_cjk(c)]

    # Single chars
    for c in cjk_chars:
        if c not in _STOP_WORDS:
            keywords.add(c)

    # Sliding window for bigrams (2-char)
    for i in range(len(cjk_chars) - 1):
        bigram = cjk_chars[i] + cjk_chars[i + 1]
        if not (cjk_chars[i] in _STOP_WORDS and cjk_chars[i + 1] in _STOP_WORDS):
            keywords.add(bigram)

    # Sliding window for trigrams (3-char)
    for i in range(len(cjk_chars) - 2):
        trigram = cjk_chars[i] + cjk_chars[i + 1] + cjk_chars[i + 2]
        keywords.add(trigram)

    # Also extract alphanumeric tokens (table names, field names, fuid values)
    alnum = re.findall(r'[a-zA-Z][\w]*', question)
    for a in alnum:
        keywords.add(a.lower())

    return keywords
