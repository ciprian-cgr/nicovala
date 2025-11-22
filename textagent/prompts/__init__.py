"""
Prompt engineering and templates.

This module provides:
- Prompt templates with variable substitution
- System prompt builder
- Example scenarios for few-shot learning
"""

from textagent.prompts.template import ExampleScenario, PromptTemplate, SystemPromptBuilder

__all__ = [
    "ExampleScenario",
    "PromptTemplate",
    "SystemPromptBuilder",
]
