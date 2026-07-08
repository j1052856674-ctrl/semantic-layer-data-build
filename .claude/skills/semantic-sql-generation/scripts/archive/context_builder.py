"""ContextBuilder Agent: Step 0 - Context enrichment and disambiguation."""

from pathlib import Path

from agents.base import BaseAgent, agent_retry
from time_parser import extract_time_context
from task_classifier import detect_task_type


class ContextBuilderAgent(BaseAgent):
    """ContextBuilder Agent.

    Responsibilities:
    - Multi-round context completion
    - Time expression completion
    - Pronoun resolution (指代消解)
    - Output RefinedQuery
    """

    def __init__(self, run_dir: Path):
        super().__init__("context-builder", run_dir)

    def _get_step_dir(self) -> str:
        return "step-0"

    def _get_default_input_path(self) -> Path:
        return self.run_dir / "prompt.md"

    def _get_default_output_path(self) -> Path:
        return self.step_dir / "contextualized_query.json"

    @agent_retry(max_retries=3, backoff_base=1.0)
    def execute(self, question: str) -> dict:
        """Execute context building.

        Args:
            question: User's original question

        Returns:
            dict with contextualized query information
        """
        # Extract time context
        time_ctx = extract_time_context(question)

        # Detect task type
        task_type = detect_task_type(question, [], [])

        result = {
            "original_query": question,
            "contextualized_query": question,  # In v3.1, no actual rewriting yet
            "time_context": time_ctx,
            "task_type": task_type,
            "business_terms": self._extract_business_terms(question),
            "confidence": 0.95,
        }

        # Write output
        self.write_output(result)

        return result

    def _extract_business_terms(self, question: str) -> list:
        """Extract business terms from question."""
        # Simple keyword extraction for now
        # In production, this could use NLP or LLM
        from keyword_parser import extract_business_keywords
        return list(extract_business_keywords(question))
