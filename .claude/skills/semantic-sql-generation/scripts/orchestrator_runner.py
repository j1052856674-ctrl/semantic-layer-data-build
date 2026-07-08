#!/usr/bin/env python3
"""
Orchestrator Runner - Agent-Driven 架构入口

负责初始化 run 目录并启动 Orchestrator Agent。
"""

import argparse
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.run_id_generator import generate_run_id

# 运行时数据目录（通过环境变量配置，默认在项目根目录）
RUNS_DIR = Path(os.getenv("SEMANTIC_SQL_RUNS_DIR", "runs"))


def initialize_run(question: str) -> str:
    """Initialize run directory and return run_id."""
    run_id = generate_run_id(question)
    run_dir = RUNS_DIR / run_id

    # Create directory structure
    for subdir in ["step-0", "step-1", "step-2a", "step-3", "step-5", "blocked", "logs/scripts"]:
        (run_dir / subdir).mkdir(parents=True, exist_ok=True)

    # Write prompt.md
    (run_dir / "prompt.md").write_text(question, encoding="utf-8")

    # Initialize state.yaml
    import yaml
    state = {
        "run_id": run_id,
        "status": "in_progress",
        "clarification_round": 0,
        "phases": {},
        "errors": []
    }
    (run_dir / "state.yaml").write_text(yaml.dump(state, allow_unicode=True), encoding="utf-8")

    return run_id


def main():
    parser = argparse.ArgumentParser(description="Agent-Driven SQL Generation Orchestrator")
    parser.add_argument("question", help="User question in natural language")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")

    args = parser.parse_args()

    # 1. Initialize run
    run_id = initialize_run(args.question)
    print(f"[Orchestrator] Run initialized: {run_id}")

    # 2. Start Orchestrator Agent
    # Note: This is where the Agent tool would be called
    # In practice, this script would be executed by the main session

    print(f"[Orchestrator] Starting Agent dispatch...")
    print(f"[Orchestrator] Run directory: runs/{run_id}/")
    print(f"[Orchestrator] To dispatch manually, use Agent() tool with orchestrator.md")

    return run_id


if __name__ == "__main__":
    main()
