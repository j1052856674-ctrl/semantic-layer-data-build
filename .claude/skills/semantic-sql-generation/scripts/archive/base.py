"""Base Agent class with unified retry strategy."""

import functools
import time
from pathlib import Path
from typing import Any, Callable, Optional


class AgentRetryableError(Exception):
    """Raised when an agent encounters a retryable error."""
    pass


class AgentPermanentError(Exception):
    """Raised when an agent encounters a permanent error."""
    pass


def agent_retry(max_retries: int = 3, backoff_base: float = 1.0):
    """Decorator for unified agent retry strategy.

    Args:
        max_retries: Maximum number of retry attempts (default: 3)
        backoff_base: Base seconds for exponential backoff (default: 1.0)
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except AgentRetryableError as e:
                    last_exception = e
                    if attempt == max_retries - 1:
                        raise AgentPermanentError(
                            f"重试 {max_retries} 次后仍失败: {e}"
                        ) from e
                    wait = backoff_base * (2 ** attempt)
                    time.sleep(wait)
                except AgentPermanentError:
                    raise
            return None
        return wrapper
    return decorator


class BaseAgent:
    """Base class for all agents.

    Each agent has:
    - A unique agent_id
    - Input/output file contracts
    - Structured logging
    """

    def __init__(self, agent_id: str, run_dir: Path):
        self.agent_id = agent_id
        self.run_dir = run_dir
        self.step_dir = run_dir / self._get_step_dir()
        self.step_dir.mkdir(parents=True, exist_ok=True)

    def _get_step_dir(self) -> str:
        """Return the step directory name (e.g., 'step-0')."""
        raise NotImplementedError

    def read_input(self, input_path: Optional[Path] = None) -> dict:
        """Read input from file."""
        path = input_path or self._get_default_input_path()
        if not path.exists():
            raise FileNotFoundError(f"输入文件不存在: {path}")
        import json
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def write_output(self, data: dict, output_path: Optional[Path] = None):
        """Write output to file."""
        path = output_path or self._get_default_output_path()
        import json
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _get_default_input_path(self) -> Path:
        """Return the default input file path."""
        raise NotImplementedError

    def _get_default_output_path(self) -> Path:
        """Return the default output file path."""
        raise NotImplementedError

    def execute(self, *args, **kwargs) -> dict:
        """Execute the agent's logic. Must be implemented by subclasses."""
        raise NotImplementedError
