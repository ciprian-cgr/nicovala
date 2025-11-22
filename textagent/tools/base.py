"""
Base types for the tools system.

This module defines:
- ToolSpec: Schema and metadata for a tool
- Tool: Abstract base class for tool implementations
"""

from abc import ABC, abstractmethod
from typing import Any, TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from textagent.types import AgentState


# ============================================================================
# Tool Specification
# ============================================================================


class ToolSpec(BaseModel):
    """
    Schema and metadata for a tool.

    This is used to:
    1. Expose tools to the LLM (function calling schema)
    2. Validate input arguments and output results
    3. Document tool capabilities
    4. Enforce security policies

    Attributes:
        name: Unique identifier for this tool
        description: Human-readable description for the LLM
        input_model: Pydantic model class for validating inputs
        output_model: Pydantic model class for validating outputs
        safety_policies: List of policy IDs that must be checked
    """

    name: str
    description: str
    # Note: We store the model types as strings to avoid serialization issues
    # Actual type[BaseModel] is stored on the Tool instance
    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)
    safety_policies: list[str] = Field(default_factory=list)

    class Config:
        # Allow arbitrary types for flexibility
        arbitrary_types_allowed = True


# ============================================================================
# Tool Interface
# ============================================================================


class Tool(ABC):
    """
    Abstract base class for tool implementations.

    A tool represents an action the agent can take - from information
    retrieval to state changes to human-in-the-loop interactions.

    Tool categories (conceptual, not enforced):
    - Information Retrieval: search_docs, query_rag, lookup_customer
    - Actions: send_email, create_ticket, update_record
    - HITL: request_confirmation, ask_human

    Attributes:
        spec: The tool's specification (schema, description, policies)
        input_model: Pydantic model for input validation
        output_model: Pydantic model for output validation
    """

    def __init__(
        self,
        spec: ToolSpec,
        input_model: type[BaseModel],
        output_model: type[BaseModel],
    ) -> None:
        """
        Initialize a tool with its specification and models.

        Args:
            spec: Tool specification
            input_model: Pydantic model for validating inputs
            output_model: Pydantic model for validating outputs
        """
        self.spec = spec
        self.input_model = input_model
        self.output_model = output_model

    @abstractmethod
    async def __call__(
        self,
        args: BaseModel,
        state: "AgentState",
    ) -> BaseModel:
        """
        Execute the tool.

        Args:
            args: Validated input model instance
            state: Current agent state (for context, user_id, etc.)

        Returns:
            Validated output model instance

        Raises:
            ToolExecutionError: If execution fails
        """
        ...

    def __repr__(self) -> str:
        return f"Tool(name={self.spec.name!r})"
