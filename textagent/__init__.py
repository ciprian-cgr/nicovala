"""
TextAgent: A headless Python SDK for building text-based LLM agents.

Core components:
- types: Foundation types (Message, Mission, Action, etc.)
- model: LLM abstraction and routing
- tools: Tool system with decorators and registry
- memory: Multi-modal memory (short-term, RAG, SQL, experience)
- reasoning: Strategies (CoT, ReAct, DPPM, etc.) and reflection
- agent: Core AgentLoop runtime
- security: Policies and guardrails
- tracing: Observability and evaluation
"""

__version__ = "0.1.0"

from textagent.types import (
    Action,
    ActionType,
    AgentConfig,
    AgentState,
    Message,
    Mission,
    MissionOrigin,
    Observation,
    ObservationSource,
    Role,
)

__all__ = [
    "Action",
    "ActionType",
    "AgentConfig",
    "AgentState",
    "Message",
    "Mission",
    "MissionOrigin",
    "Observation",
    "ObservationSource",
    "Role",
]
