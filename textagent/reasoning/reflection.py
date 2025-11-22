"""
Reflection engine for metacognitive evaluation.

The reflection engine evaluates actions and plans to:
- Detect errors and suggest fixes
- Check for task completion
- Identify looping or inefficiency
- Validate plans before execution
"""

from abc import ABC, abstractmethod
from typing import Optional, TYPE_CHECKING

from pydantic import BaseModel, Field

from textagent.types import Action, AgentState, Mission, Observation

if TYPE_CHECKING:
    from textagent.model.router import ModelRouter


# ============================================================================
# Reflection Result
# ============================================================================


class ReflectionResult(BaseModel):
    """
    Result of a reflection operation.

    The reflection engine evaluates recent actions/observations
    and provides guidance on whether to:
    - Continue with current approach
    - Adjust course
    - Stop with error
    - Consider task complete

    Attributes:
        is_error: Whether an error was detected
        is_complete: Whether the task appears complete
        suggested_fix: How to fix an error (if applicable)
        notes: Additional observations or warnings
        metadata: Extra structured data
    """

    is_error: bool = Field(default=False)
    is_complete: bool = Field(default=False)
    suggested_fix: Optional[str] = None
    notes: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# Reflection Engine Interface
# ============================================================================


class ReflectionEngine(ABC):
    """
    Abstract reflection engine for metacognitive evaluation.

    The engine looks at recent actions and observations to provide
    feedback on:
    - Whether actions are making progress
    - Whether errors occurred
    - Whether the task is complete
    - Whether the approach should change

    Attributes:
        router: Model router for LLM access (if using LLM-based reflection)
    """

    def __init__(self, router: "ModelRouter") -> None:
        """
        Initialize reflection engine.

        Args:
            router: Model router for accessing LLMs
        """
        self.router = router

    @abstractmethod
    async def reflect(
        self,
        mission: Mission,
        state: AgentState,
        last_action: Optional[Action],
        last_observation: Optional[Observation],
    ) -> ReflectionResult:
        """
        Reflect on recent actions and observations.

        Args:
            mission: The current mission
            state: Current agent state
            last_action: Most recent action (if any)
            last_observation: Most recent observation (if any)

        Returns:
            Reflection result with guidance
        """
        ...


# ============================================================================
# Post-Action Reflection Engine
# ============================================================================


class PostActionReflectionEngine(ReflectionEngine):
    """
    Reflection engine that evaluates after each action.

    This implements the POST_ACTION reflection mode:
    - After each tool call, check if result makes sense
    - Detect errors and suggest fixes
    - Check for task completion
    - Identify looping behavior

    Good for: Catching errors early, validating tool results.
    """

    async def reflect(
        self,
        mission: Mission,
        state: AgentState,
        last_action: Optional[Action],
        last_observation: Optional[Observation],
    ) -> ReflectionResult:
        """
        Reflect on the last action and observation.

        TODO: Implement actual LLM-based reflection.

        Args:
            mission: Current mission
            state: Current state
            last_action: Most recent action
            last_observation: Most recent observation

        Returns:
            Reflection result
        """
        # Check for obvious errors
        if last_observation and last_observation.error:
            return ReflectionResult(
                is_error=True,
                suggested_fix=f"Tool call failed: {last_observation.error}",
                notes="Consider trying a different approach or tool",
            )

        # Check for iteration limit
        if state.iterations >= 15:  # Close to typical max of 16
            return ReflectionResult(
                is_error=False,
                is_complete=False,
                notes="Approaching iteration limit - consider wrapping up",
            )

        # Check for looping (same action repeated)
        if len(state.actions) >= 3:
            last_three = state.actions[-3:]
            if all(a.tool_name == last_action.tool_name for a in last_three if a.tool_name):
                return ReflectionResult(
                    is_error=False,
                    notes="Potential loop detected - same tool called 3 times in a row",
                    suggested_fix="Consider trying a different approach",
                )

        # TODO: Use LLM to evaluate whether:
        # - The observation answered the question
        # - Progress was made
        # - Task might be complete

        # Placeholder: No issues detected
        return ReflectionResult(
            is_error=False,
            is_complete=False,
            notes="Action executed successfully",
        )


# ============================================================================
# Anticipatory Reflection Engine
# ============================================================================


class AnticipatoryReflectionEngine(ReflectionEngine):
    """
    Reflection engine that evaluates plans before execution.

    This implements ANTICIPATORY reflection:
    - Review plans before executing
    - Check for constraint violations
    - Identify potential pitfalls
    - Suggest improvements

    Good for: High-stakes decisions, constraint checking.
    """

    async def reflect(
        self,
        mission: Mission,
        state: AgentState,
        last_action: Optional[Action],
        last_observation: Optional[Observation],
    ) -> ReflectionResult:
        """
        Reflect on a plan before execution.

        TODO: Implement actual anticipatory reflection.

        Args:
            mission: Current mission
            state: Current state
            last_action: Planned action (not yet executed)
            last_observation: Previous observation

        Returns:
            Reflection result (potential issues with plan)
        """
        # TODO: Use LLM to evaluate plan against:
        # - Mission constraints
        # - Common failure modes
        # - Resource limits
        # - Safety policies

        # Placeholder: No issues
        return ReflectionResult(
            is_error=False,
            notes="Plan appears reasonable",
        )


# ============================================================================
# Continuous Reflection Engine
# ============================================================================


class ContinuousReflectionEngine(ReflectionEngine):
    """
    Reflection engine that combines multiple reflection modes.

    This implements CONTINUOUS reflection:
    - Post-action reflection after tool calls
    - Anticipatory reflection before risky actions
    - Periodic high-level progress checks

    Good for: Complex, long-running tasks.
    """

    def __init__(
        self,
        router: "ModelRouter",
        post_action: Optional[PostActionReflectionEngine] = None,
        anticipatory: Optional[AnticipatoryReflectionEngine] = None,
    ) -> None:
        """
        Initialize continuous reflection engine.

        Args:
            router: Model router
            post_action: Post-action reflection engine (created if None)
            anticipatory: Anticipatory reflection engine (created if None)
        """
        super().__init__(router)
        self.post_action = post_action or PostActionReflectionEngine(router)
        self.anticipatory = anticipatory or AnticipatoryReflectionEngine(router)

    async def reflect(
        self,
        mission: Mission,
        state: AgentState,
        last_action: Optional[Action],
        last_observation: Optional[Observation],
    ) -> ReflectionResult:
        """
        Perform continuous reflection.

        Args:
            mission: Current mission
            state: Current state
            last_action: Most recent or planned action
            last_observation: Most recent observation

        Returns:
            Combined reflection result
        """
        # If we just observed something, do post-action reflection
        if last_observation:
            result = await self.post_action.reflect(mission, state, last_action, last_observation)
            if result.is_error or result.is_complete:
                return result

        # TODO: Add periodic high-level checks
        # - Are we making progress?
        # - Are we drifting from the goal?
        # - Should we stop and reconsider?

        return ReflectionResult(
            is_error=False,
            is_complete=False,
        )
