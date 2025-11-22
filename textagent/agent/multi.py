"""
Multi-agent coordination (optional).

This module provides a coordinator pattern for orchestrating
multiple specialized agents working together on a mission.
"""

from abc import ABC, abstractmethod
from typing import Optional

from textagent.agent.loop import AgentLoop, AgentResult
from textagent.types import AgentConfig, AgentState, Mission


# ============================================================================
# Configured Agent
# ============================================================================


class ConfiguredAgent(ABC):
    """
    Wrapper around AgentLoop with a specific configuration and purpose.

    A configured agent is a specialist - it has specific tools, memory,
    and reasoning strategies tailored to its role.

    Examples:
    - PlanningAgent: Decompose complex tasks
    - ExecutionAgent: Execute tool calls
    - ReflectionAgent: Evaluate quality and correctness
    - MemoryAgent: Retrieve relevant context
    - ConstraintAgent: Validate against requirements
    """

    def __init__(
        self,
        name: str,
        config: AgentConfig,
        loop: AgentLoop,
    ) -> None:
        """
        Initialize configured agent.

        Args:
            name: Human-readable role name
            config: Agent configuration
            loop: The agent loop runtime
        """
        self.name = name
        self.config = config
        self.loop = loop

    async def run(
        self,
        mission: Mission,
        state: AgentState,
    ) -> AgentState:
        """
        Run this agent's partial loop and update state.

        Args:
            mission: Current mission
            state: Current state (will be updated)

        Returns:
            Updated state after this agent's contribution
        """
        # Run the agent loop
        result = await self.loop.run(mission, state.metadata.get("session_id", "default"))

        # Merge results back into state
        state.messages.extend(result.state.messages)
        state.actions.extend(result.state.actions)
        state.observations.extend(result.state.observations)
        state.iterations += result.state.iterations

        return state


# ============================================================================
# Coordinator Agent
# ============================================================================


class CoordinatorAgent:
    """
    Orchestrates multiple specialized agents.

    The coordinator manages a multi-agent workflow where different
    specialists handle different aspects of the mission:

    1. PlanningAgent: Create high-level plan
    2. ConstraintAgent: Validate against requirements
    3. MemoryAgent: Enrich with relevant knowledge
    4. ExecutionAgent: Execute plan using tools
    5. ReflectionAgent: Evaluate outcome and suggest improvements

    This is optional - single-agent loops are often sufficient.
    Use multi-agent only when you need clear separation of concerns.

    Example:
        coordinator = CoordinatorAgent(
            planning_agent=PlanningAgent(...),
            execution_agent=ExecutionAgent(...),
            reflection_agent=ReflectionAgent(...),
            memory_agent=MemoryAgent(...),
            constraint_agent=ConstraintAgent(...),
        )

        result = await coordinator.run(mission, session_id="session-123")
    """

    def __init__(
        self,
        planning_agent: Optional[ConfiguredAgent] = None,
        execution_agent: Optional[ConfiguredAgent] = None,
        reflection_agent: Optional[ConfiguredAgent] = None,
        memory_agent: Optional[ConfiguredAgent] = None,
        constraint_agent: Optional[ConfiguredAgent] = None,
    ) -> None:
        """
        Initialize coordinator with specialized agents.

        Args:
            planning_agent: Agent for planning and decomposition
            execution_agent: Agent for executing actions
            reflection_agent: Agent for evaluation and improvement
            memory_agent: Agent for memory retrieval
            constraint_agent: Agent for constraint validation
        """
        self.planning_agent = planning_agent
        self.execution_agent = execution_agent
        self.reflection_agent = reflection_agent
        self.memory_agent = memory_agent
        self.constraint_agent = constraint_agent

    async def run(
        self,
        mission: Mission,
        session_id: str,
    ) -> AgentResult:
        """
        Execute multi-agent workflow.

        High-level algorithm:
        1. Planning agent creates coarse plan
        2. Constraint agent validates plan against requirements
        3. Memory agent enriches with relevant knowledge
        4. Execution agent executes steps using tools
        5. Reflection agent evaluates outcome

        Args:
            mission: The task to accomplish
            session_id: Session identifier

        Returns:
            Final result from the workflow
        """
        # Initialize state
        state = AgentState(
            mission=mission,
            metadata={"session_id": session_id},
        )

        # Phase 1: Planning
        if self.planning_agent:
            state = await self.planning_agent.run(mission, state)

        # Phase 2: Constraint validation
        if self.constraint_agent:
            state = await self.constraint_agent.run(mission, state)

        # Phase 3: Memory enrichment
        if self.memory_agent:
            state = await self.memory_agent.run(mission, state)

        # Phase 4: Execution
        if self.execution_agent:
            result = await self.execution_agent.loop.run(mission, session_id)
            if result.error:
                return result

            state.messages.extend(result.state.messages)
            state.actions.extend(result.state.actions)
            state.observations.extend(result.state.observations)

        # Phase 5: Reflection and evaluation
        if self.reflection_agent:
            state = await self.reflection_agent.run(mission, state)

        # Extract final answer from state
        final_answer = None
        for observation in reversed(state.observations):
            if observation.content and not observation.error:
                final_answer = observation.content
                break

        return AgentResult(
            state=state,
            final_answer=final_answer,
        )

    def __repr__(self) -> str:
        agents = []
        if self.planning_agent:
            agents.append("planning")
        if self.execution_agent:
            agents.append("execution")
        if self.reflection_agent:
            agents.append("reflection")
        if self.memory_agent:
            agents.append("memory")
        if self.constraint_agent:
            agents.append("constraint")

        return f"CoordinatorAgent(agents={', '.join(agents)})"
