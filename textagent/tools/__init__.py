"""
Tools system: Hands and external actions for agents.

This module provides:
- Tool specification and execution
- Tool registry for managing available tools
- Decorator-based tool definition
"""

from textagent.tools.base import Tool, ToolSpec
from textagent.tools.decorators import tool
from textagent.tools.registry import ToolRegistry

__all__ = [
    "Tool",
    "ToolSpec",
    "ToolRegistry",
    "tool",
]
