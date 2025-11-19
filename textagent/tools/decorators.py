"""
Decorators for easy tool definition.

The @tool decorator lets you turn a simple async function into a Tool
with automatic schema generation from type hints.
"""

import inspect
from typing import Any, Callable, Optional, get_type_hints

from pydantic import BaseModel

from textagent.tools.base import Tool, ToolSpec


class ToolDecoratorError(Exception):
    """Raised when tool decorator usage is invalid."""

    pass


class DecoratedTool(Tool):
    """
    Tool implementation that wraps a decorated function.

    This is created automatically by the @tool decorator.
    """

    def __init__(
        self,
        spec: ToolSpec,
        input_model: type[BaseModel],
        output_model: type[BaseModel],
        func: Callable[..., Any],
    ) -> None:
        """
        Initialize a decorated tool.

        Args:
            spec: Tool specification
            input_model: Input validation model
            output_model: Output validation model
            func: The async function to execute
        """
        super().__init__(spec, input_model, output_model)
        self._func = func

    async def __call__(
        self,
        args: BaseModel,
        state: Any,  # AgentState
    ) -> BaseModel:
        """
        Execute the decorated function.

        Args:
            args: Validated input arguments
            state: Current agent state

        Returns:
            Validated output from the function
        """
        # Call the underlying function
        result = await self._func(args, state)

        # Validate output (should already be the right model, but double-check)
        if not isinstance(result, self.output_model):
            raise ToolDecoratorError(
                f"Tool '{self.spec.name}' returned {type(result).__name__} "
                f"but expected {self.output_model.__name__}"
            )

        return result


def tool(
    name: Optional[str] = None,
    description: Optional[str] = None,
    safety_policies: Optional[list[str]] = None,
) -> Callable[[Callable[..., Any]], Tool]:
    """
    Decorator that turns an async function into a Tool.

    The function signature MUST be:
        async def fn(args: InputModel, state: AgentState) -> OutputModel

    Where InputModel and OutputModel are Pydantic BaseModel subclasses.

    Usage:
        class SearchInput(BaseModel):
            query: str

        class SearchOutput(BaseModel):
            results: list[str]

        @tool(
            name="search_docs",
            description="Search internal documentation",
            safety_policies=["read_only"]
        )
        async def search_docs(args: SearchInput, state: AgentState) -> SearchOutput:
            # Implementation
            results = perform_search(args.query)
            return SearchOutput(results=results)

    Args:
        name: Tool name (defaults to function name)
        description: Human-readable description for LLM
        safety_policies: List of policy IDs to enforce

    Returns:
        Decorator function that returns a Tool instance

    Raises:
        ToolDecoratorError: If function signature is invalid
    """

    def decorator(func: Callable[..., Any]) -> Tool:
        # Validate that function is async
        if not inspect.iscoroutinefunction(func):
            raise ToolDecoratorError(
                f"Tool function '{func.__name__}' must be async (use 'async def')"
            )

        # Get type hints
        try:
            hints = get_type_hints(func)
        except Exception as e:
            raise ToolDecoratorError(
                f"Failed to extract type hints from '{func.__name__}': {e}"
            ) from e

        # Extract input and output models
        if "args" not in hints:
            raise ToolDecoratorError(
                f"Tool function '{func.__name__}' must have 'args' parameter with type annotation"
            )

        if "return" not in hints:
            raise ToolDecoratorError(
                f"Tool function '{func.__name__}' must have return type annotation"
            )

        input_model = hints["args"]
        output_model = hints["return"]

        # Validate that models are BaseModel subclasses
        if not (isinstance(input_model, type) and issubclass(input_model, BaseModel)):
            raise ToolDecoratorError(
                f"Tool '{func.__name__}' args type must be a Pydantic BaseModel subclass, "
                f"got {input_model}"
            )

        if not (isinstance(output_model, type) and issubclass(output_model, BaseModel)):
            raise ToolDecoratorError(
                f"Tool '{func.__name__}' return type must be a Pydantic BaseModel subclass, "
                f"got {output_model}"
            )

        # Use function name if name not provided
        tool_name = name or func.__name__

        # Use docstring if description not provided
        tool_description = description or func.__doc__ or f"Execute {tool_name}"
        tool_description = tool_description.strip()

        # Create ToolSpec
        spec = ToolSpec(
            name=tool_name,
            description=tool_description,
            input_schema=input_model.model_json_schema(),
            output_schema=output_model.model_json_schema(),
            safety_policies=safety_policies or [],
        )

        # Create and return DecoratedTool
        return DecoratedTool(
            spec=spec,
            input_model=input_model,
            output_model=output_model,
            func=func,
        )

    return decorator
