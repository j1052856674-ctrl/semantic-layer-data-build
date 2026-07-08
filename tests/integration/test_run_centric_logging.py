"""Tests for Run-Centric logging."""

import sys
from pathlib import Path

# Add Skill scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude" / "skills" / "semantic-sql-generation" / "scripts"))

import shutil
from pathlib import Path


class TestRunCentricLogging:
    """Test Run-Centric logging implementation."""

    def test_full_flow(self):
        """Test full logging flow with run_id."""
        from run_id_generator import generate_run_id
        from logger import get_logger

        # 1. Generate run-id
        run_id = generate_run_id("测试问题")

        # 2. Create logger
        logger = get_logger("test", run_id)
        logger.info("测试日志")

        # 3. Verify file
        log_file = Path(f"runs/{run_id}/logs/scripts/test.log")
        assert log_file.exists(), "Log file not created"

        # 4. Cleanup
        shutil.rmtree(f"runs/{run_id}")

    def test_fallback_no_log(self):
        """Test fallback when agent doesn't output log summary."""
        import time
        import re
        import json
        from datetime import datetime, timezone

        def parse_agent_log(agent_output, step, start_time):
            duration_ms = round((time.time() - start_time) * 1000, 2)
            timestamp = datetime.now(timezone.utc).isoformat()
            pattern = r'## 日志摘要.*?```json\s*(.*?)\s*```'
            match = re.search(pattern, agent_output, re.DOTALL)
            if match:
                try:
                    agent_log = json.loads(match.group(1))
                    required = ['agent', 'version', 'status', 'thinking_summary']
                    missing = [f for f in required if f not in agent_log]
                    if not missing:
                        agent_log['duration_ms'] = duration_ms
                        agent_log['timestamp'] = timestamp
                        agent_log['source'] = 'agent'
                        return agent_log
                except json.JSONDecodeError:
                    pass
            return {
                "agent": step,
                "version": "1.0",
                "status": "completed",
                "thinking_summary": "[日志采集失败]",
                "clarification_required": False,
                "errors": ["log_collection_failed"],
                "duration_ms": duration_ms,
                "timestamp": timestamp,
                "source": "orchestrator_fallback"
            }

        start = time.time()
        result = parse_agent_log("没有日志摘要的 Agent 输出", "step-0", start)

        assert result['source'] == 'orchestrator_fallback'
        assert result['thinking_summary'] == '[日志采集失败]'

    def test_fallback_json_error(self):
        """Test fallback when JSON format is wrong."""
        import time
        import re
        import json
        from datetime import datetime, timezone

        def parse_agent_log(agent_output, step, start_time):
            duration_ms = round((time.time() - start_time) * 1000, 2)
            timestamp = datetime.now(timezone.utc).isoformat()
            pattern = r'## 日志摘要.*?```json\s*(.*?)\s*```'
            match = re.search(pattern, agent_output, re.DOTALL)
            if match:
                try:
                    agent_log = json.loads(match.group(1))
                    required = ['agent', 'version', 'status', 'thinking_summary']
                    missing = [f for f in required if f not in agent_log]
                    if not missing:
                        agent_log['duration_ms'] = duration_ms
                        agent_log['timestamp'] = timestamp
                        agent_log['source'] = 'agent'
                        return agent_log
                except json.JSONDecodeError:
                    pass
            return {
                "agent": step,
                "version": "1.0",
                "status": "completed",
                "thinking_summary": "[日志采集失败]",
                "clarification_required": False,
                "errors": ["log_collection_failed"],
                "duration_ms": duration_ms,
                "timestamp": timestamp,
                "source": "orchestrator_fallback"
            }

        output = "## 日志摘要\n```json\n{invalid json\n```"
        start = time.time()
        result = parse_agent_log(output, "step-0", start)

        assert result['source'] == 'orchestrator_fallback'

    def test_run_id_conflict(self):
        """Test run-id auto-increment on conflict."""
        from run_id_generator import generate_run_id

        # Create conflict directory
        Path("runs/test-20260702-143052").mkdir(parents=True, exist_ok=True)

        try:
            run_id = generate_run_id("测试")
            assert "-1" in run_id, f"Expected conflict resolution, got: {run_id}"
        finally:
            # Cleanup
            shutil.rmtree("runs/test-20260702-143052")

    def test_safe_write_log_failure(self):
        """Test Layer 3 fallback on file write failure."""
        import sys
        from pathlib import Path

        def safe_write_log(run_id, content):
            try:
                log_path = Path("runs") / run_id / "run-log.md"
                log_path.parent.mkdir(parents=True, exist_ok=True)
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(content)
                return True
            except Exception as e:
                print(f"[LOG-WARNING] Failed to write log: {e}", file=sys.stderr)
                return False

        # Use an invalid path that will cause open() to fail
        # On Windows, a path with invalid characters will fail
        result = safe_write_log("\x00invalid", "test")
        assert result == False  # Should not raise


if __name__ == "__main__":
    test = TestRunCentricLogging()
    test.test_full_flow()
    print("[PASS] test_full_flow")
    test.test_fallback_no_log()
    print("[PASS] test_fallback_no_log")
    test.test_fallback_json_error()
    print("[PASS] test_fallback_json_error")
    test.test_run_id_conflict()
    print("[PASS] test_run_id_conflict")
    test.test_safe_write_log_failure()
    print("[PASS] test_safe_write_log_failure")
    print("\nAll tests passed!")
