#!/usr/bin/env python3
"""Cleanup old run directories."""

import argparse
import shutil
from datetime import datetime, timedelta
from pathlib import Path


def cleanup_runs(logs_dir: Path, older_than_days: int):
    """Remove run directories older than N days, respecting retain flag."""
    cutoff = datetime.now() - timedelta(days=older_than_days)
    removed = 0

    for run_dir in logs_dir.iterdir():
        if not run_dir.is_dir():
            continue

        # Check retain flag
        state_file = run_dir / "state.yaml"
        if state_file.exists():
            content = state_file.read_text()
            if "retain: true" in content:
                continue

        # Check modification time
        mtime = datetime.fromtimestamp(run_dir.stat().st_mtime)
        if mtime < cutoff:
            shutil.rmtree(run_dir)
            removed += 1
            print(f"Removed: {run_dir}")

    print(f"Cleanup complete: {removed} runs removed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean up old run directories")
    parser.add_argument("--older-than", type=int, default=30, help="Remove runs older than N days")
    args = parser.parse_args()

    cleanup_runs(Path("runs"), args.older_than)
