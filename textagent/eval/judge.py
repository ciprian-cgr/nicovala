"""
Evaluation and judging for agent systems.

This module provides LM-as-judge evaluation capabilities
for measuring agent quality.
"""

from abc import ABC, abstractmethod
from typing import Any, Callable, Optional

from pydantic import BaseModel, Field

from textagent.types import AgentState


# ============================================================================
# Evaluation Dataset
# ============================================================================


class EvalCase(BaseModel):
    """
    A single evaluation case.

    Attributes:
        id: Unique identifier
        input: Input/query for the agent
        expected: Expected output (if available)
        metadata: Additional context
    """

    id: str
    input: str
    expected: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvalDataset(BaseModel):
    """
    A collection of evaluation cases.

    Attributes:
        name: Dataset name
        cases: List of evaluation cases
        metadata: Dataset-level metadata
    """

    name: str
    cases: list[EvalCase]
    metadata: dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# Judge Result
# ============================================================================


class JudgeResult(BaseModel):
    """
    Result from LM-as-judge evaluation.

    Attributes:
        correct: Whether output is correct
        score: Numeric score (0-1 or 0-100)
        reasoning: Judge's reasoning
    """

    correct: bool
    score: float  # [0, 1] or [0, 100]
    reasoning: Optional[str] = None


# ============================================================================
# LM-as-Judge Interface
# ============================================================================


class LMJudge(ABC):
    """
    Abstract LM-as-judge interface.

    Judges use an LLM to evaluate agent outputs against
    quality criteria like:
    - Correctness
    - Completeness
    - Helpfulness
    - Safety
    - Hallucination rate

    Example:
        judge = GPT4Judge()

        result = await judge.judge(
            case=eval_case,
            output=agent_output,
            trace=agent_state,
        )

        print(f"Score: {result.score}")
        print(f"Reasoning: {result.reasoning}")
    """

    @abstractmethod
    async def judge(
        self,
        case: EvalCase,
        output: str,
        trace: Optional[AgentState] = None,
    ) -> JudgeResult:
        """
        Evaluate an agent output.

        Args:
            case: The evaluation case
            output: Agent's output
            trace: Optional full agent state for analysis

        Returns:
            Judge result with score and reasoning
        """
        ...


# ============================================================================
# Evaluation Metrics
# ============================================================================


class EvalMetrics(BaseModel):
    """
    Aggregated evaluation metrics.

    Attributes:
        completion_rate: % of cases that completed
        accuracy: % of cases judged correct
        hallucination_rate: % of cases with hallucinations
        tool_correctness: % of tool calls that were appropriate
        latency_stats: Latency statistics (p50, p95, p99)
    """

    completion_rate: float
    accuracy: float
    hallucination_rate: float = Field(default=0.0)
    tool_correctness: float = Field(default=0.0)
    latency_stats: dict[str, float] = Field(default_factory=dict)


# ============================================================================
# Evaluation Runner
# ============================================================================


class EvalRunner:
    """
    Runs an agent against an evaluation dataset.

    The runner:
    1. Executes agent on each eval case
    2. Uses judge to score outputs
    3. Computes aggregate metrics

    Example:
        runner = EvalRunner(
            agent_factory=lambda: create_my_agent(),
            judge=GPT4Judge(),
        )

        metrics = await runner.run(dataset)
        print(f"Accuracy: {metrics.accuracy:.2%}")

    Attributes:
        agent_factory: Factory function to create agent instances
        judge: LM-as-judge for scoring
    """

    def __init__(
        self,
        agent_factory: Callable[[], Any],  # Returns AgentLoop
        judge: LMJudge,
    ) -> None:
        """
        Initialize evaluation runner.

        Args:
            agent_factory: Function that creates a fresh agent instance
            judge: Judge for scoring outputs
        """
        self.agent_factory = agent_factory
        self.judge = judge

    async def run(self, dataset: EvalDataset) -> EvalMetrics:
        """
        Run evaluation on a dataset.

        Args:
            dataset: Evaluation dataset

        Returns:
            Aggregated metrics
        """
        from textagent.types import Mission, MissionOrigin

        total_cases = len(dataset.cases)
        completed = 0
        correct = 0

        for case in dataset.cases:
            # Create fresh agent instance
            agent = self.agent_factory()

            # Create mission from eval case
            mission = Mission(
                id=case.id,
                goal=case.input,
                origin=MissionOrigin.USER,
            )

            # Run agent
            try:
                result = await agent.run(mission, session_id=f"eval_{case.id}")

                if result.final_answer:
                    completed += 1

                    # Judge the output
                    judge_result = await self.judge.judge(
                        case=case,
                        output=result.final_answer,
                        trace=result.state,
                    )

                    if judge_result.correct:
                        correct += 1

            except Exception:
                # Case failed to complete
                pass

        # Calculate metrics
        completion_rate = completed / total_cases if total_cases > 0 else 0
        accuracy = correct / completed if completed > 0 else 0

        return EvalMetrics(
            completion_rate=completion_rate,
            accuracy=accuracy,
        )


# ============================================================================
# Simple Rule-Based Judge (for testing)
# ============================================================================


class SimpleJudge(LMJudge):
    """
    Simple rule-based judge for testing.

    Checks if expected output appears in agent output.
    """

    async def judge(
        self,
        case: EvalCase,
        output: str,
        trace: Optional[AgentState] = None,
    ) -> JudgeResult:
        """
        Simple substring matching judge.

        Args:
            case: Eval case
            output: Agent output
            trace: Optional trace

        Returns:
            Judge result
        """
        if not case.expected:
            # No expected output - assume correct
            return JudgeResult(correct=True, score=1.0)

        # Check if expected text appears in output
        correct = case.expected.lower() in output.lower()

        return JudgeResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            reasoning=f"Expected '{case.expected}' {'found' if correct else 'not found'} in output",
        )
