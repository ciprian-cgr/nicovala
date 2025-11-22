"""
Planning interfaces and implementations.

Planners decide what actions to take based on the mission and current state.
Different planners implement different reasoning strategies.
"""

from abc import ABC, abstractmethod
from typing import Any, Optional, TYPE_CHECKING

from pydantic import BaseModel, Field

from textagent.types import Action, ActionType, AgentState, Mission

if TYPE_CHECKING:
    from textagent.model.router import ModelRouter


# ============================================================================
# Plan Data Structures
# ============================================================================


class PlanStep(BaseModel):
    """
    A single step in a plan.

    Attributes:
        description: Human-readable description of this step
        action_hint: Optional suggested action to take
    """

    description: str
    action_hint: Optional[Action] = None


class Plan(BaseModel):
    """
    A sequence of steps to accomplish a mission.

    Plans can be:
    - Complete (all steps defined upfront)
    - Partial (only next step defined, rest TBD)
    - Dynamic (re-planned after each observation)

    Attributes:
        steps: Ordered list of plan steps
        metadata: Additional context (confidence, alternatives, etc.)
    """

    steps: list[PlanStep]
    metadata: dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# Planner Interface
# ============================================================================


class Planner(ABC):
    """
    Abstract planner that produces Plans or Actions.

    Planners implement different reasoning strategies:
    - CoT: Generate complete plan upfront
    - ReAct: Generate thought + single next action
    - DPPM: Decompose, plan in parallel, merge

    Attributes:
        router: ModelRouter for accessing LLMs
    """

    def __init__(self, router: "ModelRouter") -> None:
        """
        Initialize planner.

        Args:
            router: Model router for LLM access
        """
        self.router = router

    @abstractmethod
    async def plan(
        self,
        mission: Mission,
        state: AgentState,
    ) -> Plan:
        """
        Produce a plan for the mission.

        Args:
            mission: The task to accomplish
            state: Current agent state

        Returns:
            Plan (possibly single-step for ReAct-style planners)
        """
        ...


# ============================================================================
# Chain-of-Thought Planner
# ============================================================================


class CoTPlanner(Planner):
    """
    Chain-of-Thought planner.

    Asks the model to generate a complete plan upfront by thinking
    through the problem step-by-step.

    Good for: Well-defined tasks with clear structure.
    """

    async def plan(
        self,
        mission: Mission,
        state: AgentState,
    ) -> Plan:
        """
        Generate a complete plan using chain-of-thought.

        TODO: Implement actual LLM call to generate plan.

        Args:
            mission: Current mission
            state: Current state

        Returns:
            Complete plan with all steps
        """
        # TODO: Use self.router to get model
        # TODO: Prompt model to generate step-by-step plan
        # TODO: Parse response into Plan

        # Placeholder: Return simple plan
        return Plan(
            steps=[
                PlanStep(
                    description=f"Accomplish goal: {mission.goal}",
                    action_hint=Action(
                        type=ActionType.FINAL_ANSWER,
                        reasoning="CoT planning not yet implemented",
                    ),
                )
            ],
            metadata={"strategy": "cot"},
        )


# ============================================================================
# ReAct Planner
# ============================================================================


class ReActPlanner(Planner):
    """
    ReAct (Reason + Act) planner.

    At each iteration:
    1. Observe current state
    2. Generate reasoning (thought)
    3. Decide next action (tool call or answer)

    This creates a tight loop between thinking and acting,
    allowing the agent to react to observations dynamically.

    Good for: Dynamic environments, tool-heavy tasks, debugging.
    """

    async def plan(
        self,
        mission: Mission,
        state: AgentState,
    ) -> Plan:
        """
        Generate thought + next action using ReAct.

        TODO: Implement actual LLM call for ReAct loop.

        Args:
            mission: Current mission
            state: Current state

        Returns:
            Single-step plan with next action
        """
        # TODO: Use self.router to get model
        # TODO: Prompt model in ReAct format:
        #   Thought: [reasoning about current situation]
        #   Action: [next action to take]
        # TODO: Parse response into Plan with single step

        # Placeholder: Return simple next action
        return Plan(
            steps=[
                PlanStep(
                    description="Think and act on current situation",
                    action_hint=Action(
                        type=ActionType.THOUGHT,
                        reasoning="ReAct planning not yet implemented",
                    ),
                )
            ],
            metadata={"strategy": "react"},
        )


# ============================================================================
# DPPM Planner
# ============================================================================


class DPPMPlanner(Planner):
    """
    DPPM (Decompose → Plan in Parallel → Merge) planner.

    Process:
    1. Decompose mission into independent subtasks
    2. Plan each subtask separately (potentially in parallel)
    3. Merge subplans into coherent global plan

    This is useful for complex tasks that can be broken down
    into independent pieces.

    Good for: Complex multi-step workflows, parallelizable tasks.
    """

    async def plan(
        self,
        mission: Mission,
        state: AgentState,
    ) -> Plan:
        """
        Decompose, plan in parallel, and merge.

        TODO: Implement actual DPPM logic.

        Args:
            mission: Current mission
            state: Current state

        Returns:
            Merged plan from subtask plans
        """
        # TODO: Step 1 - Decompose mission into subtasks
        # TODO: Step 2 - Plan each subtask (potentially in parallel)
        # TODO: Step 3 - Merge subplans

        # Placeholder: Return simple plan
        return Plan(
            steps=[
                PlanStep(
                    description=f"Decompose and solve: {mission.goal}",
                    action_hint=Action(
                        type=ActionType.PLAN,
                        reasoning="DPPM planning not yet implemented",
                    ),
                )
            ],
            metadata={"strategy": "dppm"},
        )
