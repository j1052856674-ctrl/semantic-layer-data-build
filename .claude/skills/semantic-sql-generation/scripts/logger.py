"""
Structured logging for semantic-layer SQL generation.

Usage:
    from logger import get_logger
    logger = get_logger("semantic-parse")
    logger.step("keyword_extraction", input="...", output="...")

Each phase gets its own log file under logs/YYYY-MM-DD/.
"""

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


# 运行时数据目录（通过环境变量配置，默认在项目根目录）
RUNS_DIR = Path(os.getenv("SEMANTIC_SQL_RUNS_DIR", "runs"))


class SemanticLogger:
    """Structured logger for a single phase of the SQL generation pipeline."""

    def __init__(self, phase: str, log_dir: Optional[Path] = None, run_id: Optional[str] = None):
        self.phase = phase
        self.start_time = time.time()
        self.entries: list[dict] = []

        if run_id:
            # Run-Centric：写入 runs/{run-id}/logs/scripts/
            self.log_dir = log_dir or (RUNS_DIR / run_id / "logs" / "scripts")
        else:
            # Fallback：按日期归档（向后兼容）
            today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            # __file__ = src/logging/logger.py → parents[2] = project root
            self.log_dir = log_dir or (Path(__file__).resolve().parents[2] / "logs" / today)

        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.log_dir / f"{phase}.log"

    def _write(self, entry: dict):
        """Append a structured log entry."""
        entry["timestamp"] = datetime.now(timezone.utc).isoformat()
        entry["phase"] = self.phase
        self.entries.append(entry)
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def step(self, step_name: str, *, input_data: Any = None, output_data: Any = None,
             status: str = "success", duration_ms: Optional[float] = None,
             extra: Optional[dict] = None):
        """Log a single step within this phase."""
        entry = {
            "step": step_name,
            "status": status,
        }
        if input_data is not None:
            entry["input"] = input_data
        if output_data is not None:
            entry["output"] = output_data
        if duration_ms is not None:
            entry["duration_ms"] = duration_ms
        if extra:
            entry.update(extra)
        self._write(entry)

    def info(self, message: str, **kwargs):
        """Log an informational message."""
        self._write({"level": "info", "message": message, **kwargs})

    def warning(self, message: str, **kwargs):
        """Log a warning."""
        self._write({"level": "warning", "message": message, **kwargs})

    def error(self, message: str, **kwargs):
        """Log an error."""
        self._write({"level": "error", "message": message, **kwargs})

    def finalize(self) -> dict:
        """Return a summary of this phase's execution."""
        total_duration_ms = (time.time() - self.start_time) * 1000
        summary = {
            "phase": self.phase,
            "total_steps": len(self.entries),
            "total_duration_ms": round(total_duration_ms, 2),
            "log_file": str(self.log_file),
        }
        self._write({"step": "_finalize", "status": "complete", "summary": summary})
        return summary


# Global logger cache so we don't create duplicates
_loggers: dict[str, SemanticLogger] = {}


def get_logger(phase: str, run_id: Optional[str] = None) -> SemanticLogger:
    """Get or create a logger for a given phase."""
    cache_key = f"{run_id or 'default'}:{phase}"
    if cache_key not in _loggers:
        _loggers[cache_key] = SemanticLogger(phase, run_id=run_id)
    return _loggers[cache_key]


def reset_loggers():
    """Reset all loggers (useful for testing)."""
    global _loggers
    _loggers = {}
