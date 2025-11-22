"""
Core agent loop implementation.

This module contains the AgentLoop class, which implements the
Think → Act → Observe → Reflect cycle that drives agent execution.
"""

from typing import Optional, TYPE_CHECKING

from pydantic import BaseModel, Field

from textagent.types import (
    Action,
    ActionType,
    AgentConfig,
    AgentState,
    Message,
    Mission,
    Observation,
    ObservationSource,
    Role,
)

if TYPE_CHECKING:
    from textagent.memory.manager import MemoryManager
    from textagent.model.router import ModelRouter
    from textagent.reasoning.planner import Planner
    from textagent.reasoning.reflection import ReflectionEngine
    from textagent.security.policies import PolicyEngine
    from textagent.tools.base import ToolRegistry
    from textagent.tracing.types import Tracer


# ============================================================================
# Agent Result
# ============================================================================


class AgentResult(BaseModel):
    """
    Final result of agent execution.

    Attributes:
        state: The final agent state
        final_answer: The answer if successful
        error: Error message if failed
    """

    state: AgentState
    final_answer: Optional[str] = None
    error: Optional[str] = None


# ============================================================================
# Agent Loop
# ============================================================================


class AgentLoop:
    """
    Core runtime implementing the 5-step operational loop:

    1. Get Mission
    2. Scan the Scene (retrieve context from memory)
    3. Think It Through (plan next actions)
    4. Take Action (execute tools or provide answer)
    5. Observe and Iterate (capture results, reflect, repeat)

    This class is pure Python and framework-agnostic - it can be used
    in any context (FastAPI, Django, workers, CLI, etc.).

    Example:
        agent = AgentLoop(
            config=config,
            router=router,
            tools=tools,
            memory=memory,
            planner=planner,
            reflection=reflection,
            policies=policies,
        )

        result = await agent.run(mission, session_id="user-123")
        print(result.final_answer)

    Attributes:
        config: Agent configuration
        router: Model router for LLM selection
        tools: Tool registry
        memory: Memory manager
        planner: Planner implementation
        reflection: Reflection engine
        policies: Policy engine for security
        tracer: Optional tracer for observability
    """

    def __init__(
        self,
        config: AgentConfig,
        router: "ModelRouter",
        tools: "ToolRegistry",
        memory: "MemoryManager",
        planner: "Planner",
        reflection: "ReflectionEngine",
        policies: "PolicyEngine",
        tracer: Optional["Tracer"] = None,
    ) -> None:
        """
        Initialize the agent loop.

        Args:
            config: Agent configuration
            router: Model router
            tools: Tool registry
            memory: Memory manager
            planner: Planner implementation
            reflection: Reflection engine
            policies: Policy engine
            tracer: Optional tracer
        """
        self.config = config
        self.router = router
        self.tools = tools
        self.memory = memory
        self.planner = planner
        self.reflection = reflection
        self.policies = policies
        self.tracer = tracer

    async def run(
        self,
        mission: Mission,
        session_id: str,
    ) -> AgentResult:
        """
        Execute the agent loop until completion.

        The loop continues until:
        - Mission is complete (final answer provided)
        - Error is detected (by reflection or execution)
        - max_iterations is reached

        Algorithm:
        1. Initialize AgentState
        2. Retrieve context from MemoryManager
        3. While not done:
            a. Select model via ModelRouter
            b. Use Planner to get next step/plan
            c. Optionally run ANTICIPATORY reflection
            d. Execute next Action
            e. Capture Observation
            f. Run POST-ACTION reflection
            g. Update memory
            h. Check for completion/errors
        4. Return AgentResult

        Args:
            mission: The task to accomplish
            session_id: Session identifier for context

        Returns:
            AgentResult with final answer or error
        """
        # Step 1: Initialize state
        state = AgentState(
            mission=mission,
            metadata={"session_id": session_id},
        )

        # Step 2: Retrieve relevant context from memory
        await self._scan_the_scene(state)

        # Main loop
        while state.iterations < self.config.max_iterations:
            state.iterations += 1

            # Step 3: Think it through (plan next action)
            plan = await self.planner.plan(mission, state)

            # Get next action from plan
            next_action = self._extract_next_action(plan, state)

            # Anticipatory reflection (if enabled)
            if self.config.reflection_mode in ["anticipatory", "continuous"]:
                reflection = await self.reflection.reflect(
                    mission, state, next_action, None
                )
                if reflection.is_error:
                    return AgentResult(
                        state=state,
                        error=f"Reflection detected error: {reflection.suggested_fix}",
                    )

            # Step 4: Take action
            observation = await self._take_action(next_action, state)

            # Record action and observation
            state.actions.append(next_action)
            state.observations.append(observation)

            # Add to message history
            if next_action.reasoning:
                state.messages.append(
                    Message(role=Role.ASSISTANT, content=next_action.reasoning)
                )

            state.messages.append(
                Message(
                    role=Role.TOOL if observation.source == ObservationSource.TOOL else Role.SYSTEM,
                    content=observation.content,
                )
            )

            # Step 5: Observe and reflect
            if self.config.reflection_mode != "none":
                reflection = await self.reflection.reflect(
                    mission, state, next_action, observation
                )

                # Check for errors
                if reflection.is_error:
                    if reflection.suggested_fix:
                        # Could implement retry logic here
                        pass
                    else:
                        return AgentResult(
                            state=state,
                            error=observation.error or "Action failed",
                        )

                # Check for completion
                if reflection.is_complete:
                    return AgentResult(
                        state=state,
                        final_answer=observation.content,
                    )

            # Check if action was final answer
            if next_action.type == ActionType.FINAL_ANSWER:
                return AgentResult(
                    state=state,
                    final_answer=observation.content,
                )

        # Max iterations reached
        return AgentResult(
            state=state,
            error=f"Max iterations ({self.config.max_iterations}) reached without completion",
        )

    async def _scan_the_scene(self, state: AgentState) -> None:
        """
        Retrieve relevant context from memory stores.

        Args:
            state: Current agent state (updated in place)
        """
        # Get relevant memories
        memories = await self.memory.get_relevant(
            mission=state.mission,
            state=state,
            store_ids=self.config.memories if self.config.memories else None,
        )

        # Convert memories to messages and add to state
        for memory in memories:
            state.messages.append(
                Message(
                    role=Role.SYSTEM,
                    content=f"[Memory] {memory.content}",
                    metadata=memory.metadata,
                )
            )

    def _extract_next_action(self, plan: "Plan", state: AgentState) -> Action:
        """
        Extract the next action from a plan.

        Args:
            plan: The plan from the planner
            state: Current state

        Returns:
            Next action to execute
        """
        # Get first step from plan
        if plan.steps:
            step = plan.steps[0]
            if step.action_hint:
                return step.action_hint

            # Create action from step description
            return Action(
                type=ActionType.THOUGHT,
                reasoning=step.description,
            )

        # No plan steps - default to thought
        return Action(
            type=ActionType.THOUGHT,
            reasoning="Thinking about next step...",
        )

    async def _take_action(
        self,
        action: Action,
        state: AgentState,
    ) -> Observation:
        """
        Execute an action and return the observation.

        Args:
            action: The action to execute
            state: Current agent state

        Returns:
            Observation from the action
        """
        # Check policies
        if action.tool_name and self.config.policies:
            # TODO: Implement policy checking
            pass

        # Handle different action types
        if action.type == ActionType.TOOL_CALL:
            return await self._execute_tool(action, state)

        elif action.type == ActionType.FINAL_ANSWER:
            # Extract answer content
            answer = action.reasoning or "Task completed"
            return Observation(
                source=ObservationSource.SYSTEM,
                content=answer,
            )

        elif action.type == ActionType.THOUGHT:
            # Internal reasoning - no external observation
            return Observation(
                source=ObservationSource.SYSTEM,
                content="Thought recorded",
            )

        else:
            return Observation(
                source=ObservationSource.SYSTEM,
                content=f"Unknown action type: {action.type}",
                error="Invalid action type",
            )

    async def _execute_tool(
        self,
        action: Action,
        state: AgentState,
    ) -> Observation:
        """
        Execute a tool call.

        Args:
            action: Tool call action
            state: Current state

        Returns:
            Observation with tool result or error
        """
        if not action.tool_name:
            return Observation(
                source=ObservationSource.SYSTEM,
                content="No tool specified",
                error="Missing tool name",
            )

        try:
            # Get tool from registry
            tool = self.tools.get(action.tool_name)

            # Validate and convert arguments to input model
            args_dict = action.arguments or {}
            args = tool.input_model(**args_dict)

            # Execute tool
            result = await tool(args, state)

            # Convert result to observation
            return Observation(
                source=ObservationSource.TOOL,
                content=str(result),
                raw=result.model_dump(),
            )

        except Exception as e:
            return Observation(
                source=ObservationSource.TOOL,
                content=f"Tool execution failed: {str(e)}",
                error=str(e),
            )

    def __repr__(self) -> str:
        return f"AgentLoop(config={self.config.name!r})"
