#!/usr/bin/env python3
"""Run ID generator with conflict detection."""

import re
from datetime import datetime
from pathlib import Path


# 运行时数据目录（通过环境变量配置，默认在项目根目录）
RUNS_DIR = Path(__import__('os').getenv("SEMANTIC_SQL_RUNS_DIR", "runs"))


def generate_run_id(question: str) -> str:
    """
    Generate a unique run-id from a user question.

    Format: {slug}-{timestamp}[-{counter}]
    - slug: first 20 chars of question, special chars replaced with '-'
    - timestamp: YYYYMMDD-HHMMSS
    - counter: auto-increment if conflict (rare)

    Args:
        question: The user's natural language question

    Returns:
        A unique run-id string
    """
    # 1. Generate base ID
    slug = question[:20]
    slug = re.sub(r'[^\w一-鿿]', '-', slug)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base_id = f"{slug}-{timestamp}"[:80]

    # 2. Check for conflicts and auto-increment
    counter = 0
    run_id = base_id
    while (RUNS_DIR / run_id).exists():
        counter += 1
        run_id = f"{base_id}-{counter}"[:80]

    return run_id


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print(generate_run_id(sys.argv[1]))
    else:
        print(generate_run_id("昨天订单成交金额"))
