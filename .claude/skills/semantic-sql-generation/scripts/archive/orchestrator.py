"""Orchestrator: Main controller for the Agent-Driven pipeline."""

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import yaml

try:
    import filelock
except ImportError:
    filelock = None

from registry import Registry
from logger import get_logger
from agents.base import AgentPermanentError


class Orchestrator:
    """Orchestrator that manages the full Agent-Driven pipeline.

    Design decisions:
    - Same-process function calls (not distributed)
    - Registry shared in-memory (not serialized)
    - File I/O only for persistence (checkpoints, audit)
    """

    def __init__(self, registry: Optional[Registry] = None):
        self.registry = registry or Registry()
        self.logger = get_logger("orchestrator")

    def run_pipeline(self, question: str, run_id: Optional[str] = None) -> dict:
        """Run the full pipeline for a user question.

        Args:
            question: User's natural language question
            run_id: Optional run ID (auto-generated if not provided)

        Returns:
            dict with status, sql, answer, etc.
        """
        # Create run directory
        run_dir = self._create_run_dir(question, run_id)
        run_logger = get_logger(f"run-{run_dir.name}")
        run_logger.info("Pipeline started", question=question)

        try:
            return self._execute_pipeline(question, run_dir, run_logger)
        except AgentPermanentError as e:
            run_logger.error("Pipeline failed permanently", error=str(e))
            self._update_state(run_dir, {
                "status": "failed",
                "error": str(e),
                "completed_at": datetime.now(timezone.utc).isoformat(),
            })
            return {"status": "failed", "error": str(e)}
        except Exception as e:
            run_logger.error("Pipeline failed unexpectedly", error=str(e))
            self._update_state(run_dir, {
                "status": "failed",
                "error": f"未预期错误: {e}",
                "completed_at": datetime.now(timezone.utc).isoformat(),
            })
            return {"status": "failed", "error": f"未预期错误: {e}"}

    def _execute_pipeline(self, question: str, run_dir: Path, run_logger) -> dict:
        """Execute pipeline steps."""
        from agents.context_builder import ContextBuilderAgent
        from agents.gateway import GatewayAgent
        from agents.sql_generator import SQLGeneratorAgent
        from agents.execution_sandbox import ExecutionSandboxAgent
        from agents.report import ReportAgent

        # Step 0: ContextBuilder
        self._update_state(run_dir, {"status": "in_progress", "current_step": "step-0"})
        context_builder = ContextBuilderAgent(run_dir=run_dir)
        contextualized = context_builder.execute(question)
        self._log_agent_step(run_dir, "step-0", "completed", contextualized)

        # Step 1: Gateway
        self._update_state(run_dir, {"current_step": "step-1"})
        gateway = GatewayAgent(run_dir=run_dir, registry=self.registry)
        spec = gateway.execute(contextualized)
        self._log_agent_step(run_dir, "step-1", "completed", spec)

        if spec.get("clarification", {}).get("required"):
            return self._handle_clarification(run_dir, spec)

        # Step 2: SQL Generator
        self._update_state(run_dir, {"current_step": "step-2"})
        sql_generator = SQLGeneratorAgent(run_dir=run_dir, registry=self.registry)
        sql_plan = sql_generator.execute(spec)
        self._log_agent_step(run_dir, "step-2", "completed", sql_plan)

        # Step 3: Execution Sandbox
        self._update_state(run_dir, {"current_step": "step-3"})
        execution = ExecutionSandboxAgent(run_dir=run_dir)
        result = execution.execute(sql_plan)
        self._log_agent_step(run_dir, "step-3", "completed", result)

        if not result.get("success"):
            # Retry 2 times
            for i in range(2):
                result = execution.retry(sql_plan, result)
                if result.get("success"):
                    break
            else:
                return self._handle_fallback(run_dir, spec, "SQL 执行失败")

        # Step 5: Report
        self._update_state(run_dir, {"current_step": "step-5"})
        report = ReportAgent(run_dir=run_dir)
        answer = report.execute(result)
        self._log_agent_step(run_dir, "step-5", "completed", answer)

        # Complete
        self._update_state(run_dir, {
            "status": "completed",
            "completed_at": datetime.now(timezone.utc).isoformat(),
        })

        return {
            "status": "completed",
            "sql": result.get("sql"),
            "answer": answer,
            "run_dir": str(run_dir),
        }

    def _create_run_dir(self, question: str, run_id: Optional[str] = None) -> Path:
        """Create run directory and initialize state."""
        if run_id is None:
            run_id = f"run-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"

        run_dir = Path("runs") / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        # Write prompt
        (run_dir / "prompt.md").write_text(question, encoding="utf-8")

        # Initialize state.yaml
        state = {
            "run_id": run_id,
            "status": "in_progress",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "clarification_round": 0,
            "phases": {},
            "errors": [],
        }
        with open(run_dir / "state.yaml", "w", encoding="utf-8") as f:
            yaml.dump(state, f, default_flow_style=False, allow_unicode=True)

        return run_dir

    def _update_state(self, run_dir: Path, updates: dict):
        """Update state.yaml with thread-safe file locking."""
        state_path = run_dir / "state.yaml"
        lock_path = run_dir / "state.lock"

        if filelock is not None:
            lock = filelock.FileLock(str(lock_path), timeout=10)
        else:
            # Fallback if filelock is not installed
            lock = _NoOpLock()

        with lock:
            with open(state_path, "r", encoding="utf-8") as f:
                state = yaml.safe_load(f)

            state.update(updates)

            # Atomic write
            with tempfile.NamedTemporaryFile(
                mode="w", dir=run_dir, delete=False, suffix=".tmp"
            ) as tmp:
                yaml.dump(state, tmp, default_flow_style=False, allow_unicode=True)
                tmp_path = tmp.name

            os.replace(tmp_path, state_path)

    def _log_agent_step(self, run_dir: Path, step: str, status: str, data: dict):
        """Log agent step to run-log.md."""
        log_file = run_dir / "run-log.md"
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "step": step,
            "status": status,
            "data_summary": self._summarize_data(data),
        }
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _summarize_data(self, data: dict, max_length: int = 200) -> str:
        """Summarize data for logging."""
        text = json.dumps(data, ensure_ascii=False)
        if len(text) > max_length:
            return text[:max_length] + "..."
        return text

    def _handle_clarification(self, run_dir: Path, spec: dict) -> dict:
        """Handle clarification interruption."""
        # Read current state
        with open(run_dir / "state.yaml", "r", encoding="utf-8") as f:
            state = yaml.safe_load(f)

        clarification_round = state.get("clarification_round", 0)

        if clarification_round >= 3:
            return {
                "status": "fallback",
                "message": "已尝试澄清 3 次仍无法确定意图，请重新描述问题。",
                "spec": spec,
            }

        # Save blocked state
        blocked_dir = run_dir / "blocked"
        blocked_dir.mkdir(exist_ok=True)

        blocked_state = {
            "run_id": run_dir.name,
            "paused_at_step": "step-1",
            "paused_at": datetime.now(timezone.utc).isoformat(),
            "clarification_round": clarification_round + 1,
            "questions": spec.get("clarification", {}).get("questions", []),
        }
        with open(blocked_dir / "state.json", "w", encoding="utf-8") as f:
            json.dump(blocked_state, f, ensure_ascii=False)

        # Update state
        self._update_state(run_dir, {
            "status": "blocked",
            "clarification_round": clarification_round + 1,
        })

        return {
            "status": "needs_clarification",
            "questions": spec.get("clarification", {}).get("questions", []),
        }

    def _handle_fallback(self, run_dir: Path, spec: dict, reason: str) -> dict:
        """Handle fallback when execution fails."""
        self._update_state(run_dir, {
            "status": "fallback",
            "fallback_reason": reason,
        })

        return {
            "status": "fallback",
            "message": f"执行失败: {reason}",
            "spec": spec,
        }


class _NoOpLock:
    """No-op lock for when filelock is not installed."""

    def __enter__(self):
        pass

    def __exit__(self, *args):
        pass
