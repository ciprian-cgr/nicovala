"""
Agent runtime: Core agent loop and orchestration.

This module provides:
- AgentLoop: Main runtime implementing Think → Act → Observe → Reflect
- AgentResult: Final outcome of mission execution
- Multi-agent coordination (optional)
"""

from textagent.agent.loop import AgentLoop, AgentResult

__all__ = [
    "AgentLoop",
    "AgentResult",
]
