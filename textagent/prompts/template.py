"""
Prompt templates and builders.

This module provides utilities for building consistent, well-structured
prompts for LLM agents.
"""

from typing import Any, Optional

from pydantic import BaseModel, Field


# ============================================================================
# Prompt Template
# ============================================================================


class PromptTemplate(BaseModel):
    """
    A template for generating prompts with variable substitution.

    Supports simple string formatting (can be extended to Jinja2 if needed).

    Example:
        template = PromptTemplate(
            template="Hello {name}, you are a {role}.",
            variables={"name": "Claude", "role": "helpful assistant"}
        )
        prompt = template.render()  # "Hello Claude, you are a helpful assistant."

    Attributes:
        template: Template string with {variable} placeholders
        variables: Values to substitute into template
    """

    template: str
    variables: dict[str, Any] = Field(default_factory=dict)

    def render(self) -> str:
        """
        Render the template with current variables.

        Returns:
            Formatted string with variables substituted
        """
        return self.template.format(**self.variables)

    def update(self, **kwargs: Any) -> "PromptTemplate":
        """
        Update template variables.

        Args:
            **kwargs: New variable values

        Returns:
            Self for method chaining
        """
        self.variables.update(kwargs)
        return self


# ============================================================================
# Example Scenario
# ============================================================================


class ExampleScenario(BaseModel):
    """
    An example for few-shot learning.

    Examples help the LLM understand the desired format and behavior.

    Attributes:
        description: What this example demonstrates
        input: The input/query
        ideal_output: The desired response
    """

    description: str
    input: str
    ideal_output: str


# ============================================================================
# System Prompt Builder
# ============================================================================


class SystemPromptBuilder:
    """
    Builds consistent system prompts with standard structure.

    A well-structured system prompt includes:
    - Persona/role definition
    - Capabilities (what the agent can do)
    - Approach (how to approach tasks)
    - Tools available
    - Policies and constraints
    - Examples

    Example:
        builder = SystemPromptBuilder()
        prompt = builder.build(
            persona="You are a helpful customer support agent",
            capabilities=["Search knowledge base", "Create tickets"],
            approach=["Think step by step", "Ask clarifying questions"],
            tools=tool_specs,
            policies=["Be polite", "Protect user privacy"],
        )
    """

    @staticmethod
    def build(
        persona: str,
        capabilities: list[str],
        approach: list[str],
        tools: list[Any],  # ToolSpec
        policies: list[str],
        examples: Optional[list[ExampleScenario]] = None,
    ) -> str:
        """
        Build a comprehensive system prompt.

        Args:
            persona: Role/identity description
            capabilities: What the agent can do
            approach: How to approach tasks (methodology)
            tools: Available tools (ToolSpecs)
            policies: Rules and constraints
            examples: Optional few-shot examples

        Returns:
            Formatted system prompt
        """
        sections = []

        # Persona
        sections.append("# Role")
        sections.append(persona)
        sections.append("")

        # Capabilities
        if capabilities:
            sections.append("# Capabilities")
            for cap in capabilities:
                sections.append(f"- {cap}")
            sections.append("")

        # Approach
        if approach:
            sections.append("# Approach")
            for step in approach:
                sections.append(f"- {step}")
            sections.append("")

        # Tools
        if tools:
            sections.append("# Available Tools")
            for tool in tools:
                sections.append(f"## {tool.name}")
                sections.append(tool.description)
                sections.append("")

        # Policies
        if policies:
            sections.append("# Policies and Constraints")
            for policy in policies:
                sections.append(f"- {policy}")
            sections.append("")

        # Examples
        if examples:
            sections.append("# Examples")
            for i, example in enumerate(examples, 1):
                sections.append(f"## Example {i}: {example.description}")
                sections.append(f"Input: {example.input}")
                sections.append(f"Output: {example.ideal_output}")
                sections.append("")

        return "\n".join(sections)
