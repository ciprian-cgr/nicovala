"""
Tool registry for managing available tools.

The registry is the central place to register and look up tools.
It provides tool discovery and schema extraction for the agent loop.
"""

from typing import Optional

from textagent.tools.base import Tool, ToolSpec


class ToolRegistryError(Exception):
    """Raised when tool registration or lookup fails."""

    pass


class ToolRegistry:
    """
    In-process registry mapping tool names to Tool objects.

    The registry manages the set of tools available to an agent,
    validates uniqueness, and provides easy access to tool specs
    for function calling.

    Example:
        registry = ToolRegistry()
        registry.register(my_tool)
        registry.register(another_tool)

        # Get tool specs for model function calling
        specs = registry.list_specs(["my_tool", "another_tool"])

        # Execute a tool
        tool = registry.get("my_tool")
        result = await tool(args, state)
    """

    def __init__(self) -> None:
        """Initialize an empty tool registry."""
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> "ToolRegistry":
        """
        Register a tool by its spec.name.

        Args:
            tool: The tool instance to register

        Returns:
            Self for method chaining

        Raises:
            ToolRegistryError: If a tool with this name already exists
        """
        name = tool.spec.name
        if name in self._tools:
            raise ToolRegistryError(
                f"Tool '{name}' is already registered. "
                f"Use a different name or unregister the existing tool first."
            )

        self._tools[name] = tool
        return self

    def unregister(self, name: str) -> "ToolRegistry":
        """
        Remove a tool from the registry.

        Args:
            name: Name of the tool to remove

        Returns:
            Self for method chaining

        Raises:
            ToolRegistryError: If the tool doesn't exist
        """
        if name not in self._tools:
            raise ToolRegistryError(f"Tool '{name}' is not registered")

        del self._tools[name]
        return self

    def get(self, name: str) -> Tool:
        """
        Get a tool by name.

        Args:
            name: Name of the tool to retrieve

        Returns:
            The Tool instance

        Raises:
            ToolRegistryError: If the tool doesn't exist
        """
        if name not in self._tools:
            raise ToolRegistryError(
                f"Tool '{name}' is not registered. "
                f"Available tools: {', '.join(self._tools.keys())}"
            )

        return self._tools[name]

    def has(self, name: str) -> bool:
        """
        Check if a tool is registered.

        Args:
            name: Tool name to check

        Returns:
            True if the tool exists, False otherwise
        """
        return name in self._tools

    def list_specs(self, names: Optional[list[str]] = None) -> list[ToolSpec]:
        """
        Get ToolSpecs for registered tools.

        This is used to pass tool schemas to the Model for function calling.

        Args:
            names: Optional list of tool names to filter by.
                   If None, returns specs for all registered tools.

        Returns:
            List of ToolSpec instances

        Raises:
            ToolRegistryError: If any requested tool name doesn't exist
        """
        if names is None:
            # Return all tool specs
            return [tool.spec for tool in self._tools.values()]

        # Filter to requested tools
        specs = []
        for name in names:
            if name not in self._tools:
                raise ToolRegistryError(
                    f"Tool '{name}' is not registered. "
                    f"Available tools: {', '.join(self._tools.keys())}"
                )
            specs.append(self._tools[name].spec)

        return specs

    def list_names(self) -> list[str]:
        """
        Get all registered tool names.

        Returns:
            Sorted list of tool names
        """
        return sorted(self._tools.keys())

    def __len__(self) -> int:
        """Return the number of registered tools."""
        return len(self._tools)

    def __repr__(self) -> str:
        return f"ToolRegistry(tools={len(self._tools)})"
