"""
Model layer: LLM abstraction and routing.

This module provides:
- Abstract Model interface for LLM providers
- ModelRouter for intelligent model selection
- Structured responses with tool calling support
"""

from textagent.model.base import Model, ModelResponse, ToolCall
from textagent.model.router import ModelRouter, SimpleRouter

__all__ = [
    "Model",
    "ModelResponse",
    "ModelRouter",
    "SimpleRouter",
    "ToolCall",
]
