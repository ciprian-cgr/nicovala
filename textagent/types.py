"""
Core types and data structures for the TextAgent SDK.

This module defines the foundational types used throughout the agent system:
- Messages and roles for conversation
- Missions (task definitions)
- Actions and observations
- Agent state and configuration
"""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


# ============================================================================
# Roles & Messages
# ============================================================================


class Role(str, Enum):
    """Message role in a conversation."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"
    REFLECTION = "reflection"


class Message(BaseModel):
    """
    A single message in a conversation.

    Attributes:
        role: Who sent this message (system, user, assistant, tool, reflection)
        content: The actual text content
        metadata: Optional structured data (tool results, timestamps, etc.)
    """

    role: Role
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# Mission (Task Definition)
# ============================================================================


class MissionOrigin(str, Enum):
    """Where the mission came from."""

    USER = "user"  # Direct user request
    TRIGGER = "trigger"  # Scheduled job, webhook, etc.


class Mission(BaseModel):
    """
    The task definition the agent is trying to complete.

    A mission represents a goal with context, constraints, and priority.
    It's the fundamental unit of work for an agent.

    Attributes:
        id: Unique identifier for this mission
        goal: Natural language description of what to accomplish
        origin: Where this mission came from (user, trigger, etc.)
        constraints: List of restrictions or requirements
        priority: Numeric priority (higher = more important)
        metadata: Additional context (user_id, session_id, etc.)
    """

    id: str
    goal: str
    origin: MissionOrigin
    constraints: list[str] = Field(default_factory=list)
    priority: int = Field(default=0)
    metadata: dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# Action & Observation
# ============================================================================


class ActionType(str, Enum):
    """Type of action the agent can take."""

    TOOL_CALL = "tool_call"  # Execute a tool
    THOUGHT = "thought"  # Internal reasoning step
    FINAL_ANSWER = "final_answer"  # Provide final result
    PLAN = "plan"  # Create or update plan


class Action(BaseModel):
    """
    An action the agent decides to take.

    Actions can be tool calls, thoughts (reasoning steps), final answers,
    or planning artifacts.

    Attributes:
        type: What kind of action this is
        tool_name: Name of tool to call (for TOOL_CALL actions)
        arguments: Structured arguments for tool call
        reasoning: Brief explanation of why this action was chosen
        metadata: Additional context
    """

    type: ActionType
    tool_name: Optional[str] = None
    arguments: Optional[dict[str, Any]] = None
    reasoning: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ObservationSource(str, Enum):
    """Where an observation came from."""

    TOOL = "tool"  # Result of a tool call
    MEMORY = "memory"  # Retrieved from memory store
    SYSTEM = "system"  # System message or status


class Observation(BaseModel):
    """
    What the agent observes as a result of an action.

    Observations capture the outcome of actions, whether successful results,
    errors, or status information.

    Attributes:
        source: Where this observation came from
        content: Human-readable summary of the observation
        raw: Full structured result (can be dict, list, etc.)
        error: Error message if action failed
        metadata: Additional context
    """

    source: ObservationSource
    content: str  # Human-readable summary
    raw: Any = None  # Full result (dict, rows, etc.)
    error: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# Agent State
# ============================================================================


class AgentState(BaseModel):
    """
    The complete in-memory state for a single mission execution.

    This is the primary state container that flows through the agent loop.
    It accumulates the conversation history, actions taken, observations
    received, and any metadata.

    Attributes:
        mission: The current task being executed
        messages: Full conversational context
        actions: All actions taken so far
        observations: All observations received
        iterations: Number of loop iterations completed
        metadata: Runtime state (session_id, user_id, flags, etc.)
    """

    mission: Mission
    messages: list[Message] = Field(default_factory=list)
    actions: list[Action] = Field(default_factory=list)
    observations: list[Observation] = Field(default_factory=list)
    iterations: int = Field(default=0)
    metadata: dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# Agent Configuration
# ============================================================================


class AgentConfig(BaseModel):
    """
    Configuration describing how an agent should think and act.

    This is the primary way to customize agent behavior: which model to use,
    which reasoning strategy, which tools and memories, etc.

    Attributes:
        name: Human-readable name for this agent configuration
        model_route: Logical name used by ModelRouter to select model
        max_iterations: Maximum number of think-act-observe cycles
        reasoning_strategy: How to approach reasoning (CoT, ReAct, etc.)
        reflection_mode: When to reflect (post-action, anticipatory, etc.)
        tools: List of tool names from ToolRegistry
        memories: List of memory store IDs from MemoryManager
        policies: List of security policy IDs to enforce
        max_tokens: Optional token budget
        latency_budget_ms: Optional latency budget in milliseconds
        cost_budget_cents: Optional cost budget in cents
    """

    name: str = Field(default="default")
    model_route: str

    # Core loop configuration
    max_iterations: int = Field(default=16)

    # Reasoning configuration (forward references resolved at runtime)
    reasoning_strategy: str  # ReasoningStrategy enum value
    reflection_mode: str  # ReflectionMode enum value

    # Available capabilities
    tools: list[str] = Field(default_factory=list)
    memories: list[str] = Field(default_factory=list)
    policies: list[str] = Field(default_factory=list)

    # Optional budgets
    max_tokens: Optional[int] = None
    latency_budget_ms: Optional[int] = None
    cost_budget_cents: Optional[float] = None
