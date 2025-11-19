"""
Model routing for intelligent model selection.

The router decides which model to use based on the mission, current state,
and optimization criteria (cost, latency, capability).
"""

from abc import ABC, abstractmethod
from typing import Optional

from textagent.model.base import Model
from textagent.types import AgentState, Mission


# ============================================================================
# Router Interface
# ============================================================================


class ModelRouter(ABC):
    """
    Abstract router that selects which Model to use.

    Routers implement strategies for choosing models based on:
    - Mission complexity (simple queries vs. complex reasoning)
    - Cost constraints
    - Latency requirements
    - Required capabilities

    This enables patterns like:
    - Use fast/cheap models for simple queries
    - Use frontier models for complex reasoning
    - Route based on explicit mission metadata
    """

    @abstractmethod
    async def select(
        self,
        mission: Mission,
        state: AgentState,
    ) -> Model:
        """
        Select the appropriate model for the current mission and state.

        Args:
            mission: The task being executed
            state: Current agent state (context, iteration count, etc.)

        Returns:
            Model instance to use for the next completion

        Raises:
            RoutingError: If no suitable model can be selected
        """
        ...


# ============================================================================
# Simple Router Implementation
# ============================================================================


class SimpleRouter(ModelRouter):
    """
    Simple router that uses a default model with optional overrides.

    This is a basic implementation that:
    1. Checks mission.metadata for explicit "model" override
    2. Falls back to the configured default model

    More sophisticated routers can implement complexity scoring,
    budget tracking, or other selection criteria.

    Attributes:
        default_model: The model to use by default
        models: Registry of available models by name
    """

    def __init__(
        self,
        default_model: Model,
        models: Optional[dict[str, Model]] = None,
    ) -> None:
        """
        Initialize the simple router.

        Args:
            default_model: Model to use when no override is specified
            models: Optional mapping of model names to Model instances
        """
        self.default_model = default_model
        self.models = models or {}
        # Add default model to registry
        self.models[default_model.name] = default_model

    async def select(
        self,
        mission: Mission,
        state: AgentState,
    ) -> Model:
        """
        Select model based on mission metadata or default.

        Checks mission.metadata["model"] for an explicit override,
        otherwise returns the default model.

        Args:
            mission: Current mission
            state: Current agent state (unused in simple implementation)

        Returns:
            Selected Model instance
        """
        # Check for explicit model override in mission metadata
        model_name = mission.metadata.get("model")
        if model_name and model_name in self.models:
            return self.models[model_name]

        # Fall back to default
        return self.default_model

    def register_model(self, model: Model) -> "SimpleRouter":
        """
        Register a model for use by this router.

        Args:
            model: Model instance to register

        Returns:
            Self for method chaining
        """
        self.models[model.name] = model
        return self
