"""
Base model abstraction for LLM providers.

This module defines the core Model interface that all LLM providers must implement.
It uses pydantic-ai internally for structured I/O and tool calling.
"""

from abc import ABC, abstractmethod
from typing import Any, Optional, TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from textagent.tools.base import ToolSpec
    from textagent.types import Message


# ============================================================================
# Model Response Types
# ============================================================================


class ToolCall(BaseModel):
    """
    A structured tool call returned by the model.

    When the model decides to use a tool, it returns the tool name
    and arguments in this structured format.

    Attributes:
        name: The name of the tool to call
        arguments: Validated arguments for the tool (dict form)
    """

    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ModelResponse(BaseModel):
    """
    Response from a model completion call.

    The model can return either normal text content, structured tool calls,
    or both depending on the provider and prompt.

    Attributes:
        content: Normal assistant text response
        tool_calls: List of structured tool calls the model wants to make
        raw: Provider-specific raw response (for debugging/logging)
    """

    content: Optional[str] = None
    tool_calls: list[ToolCall] = Field(default_factory=list)
    raw: Any = None


# ============================================================================
# Model Interface
# ============================================================================


class Model(ABC):
    """
    Abstract base class for LLM models.

    Implementations wrap specific providers (OpenAI, Anthropic, Google, etc.)
    but expose a uniform interface using Messages and ToolSpecs.

    The implementation internally uses pydantic-ai to:
    - Define tools and their schemas
    - Call the LLM with function calling
    - Parse tool calls into structured arguments

    Attributes:
        name: Human-readable model identifier
    """

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    async def complete(
        self,
        messages: list["Message"],
        tools_schema: Optional[list["ToolSpec"]] = None,
        extra: Optional[dict[str, Any]] = None,
    ) -> ModelResponse:
        """
        Call the underlying LLM.

        Args:
            messages: Conversation history (system/user/assistant/tool messages)
            tools_schema: Optional list of available tools for function calling
            extra: Provider-specific options (temperature, top_p, etc.)

        Returns:
            ModelResponse containing either text content, tool calls, or both

        Raises:
            ModelError: If the model call fails
        """
        ...

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r})"
