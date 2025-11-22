"""
Guard models for LLM-based safety checking.

Guard models are lightweight classifiers or LLMs used to:
- Detect prompt injection
- Screen outputs for unsafe content
- Check for policy violations
"""

from abc import ABC, abstractmethod

from textagent.security.policies import PolicyResult
from textagent.types import AgentState, Mission


class GuardModel(ABC):
    """
    Abstract guard model for LLM-based safety checks.

    Guard models add an extra layer of safety by using small,
    specialized models to:
    - Screen user inputs for prompt injection
    - Check outputs for unsafe/inappropriate content
    - Detect potential policy violations

    Unlike deterministic policies, guards use ML models
    for nuanced safety checking.

    Example guards:
    - Prompt injection detector
    - PII leak detector
    - Toxicity classifier
    - Jailbreak attempt detector
    """

    @abstractmethod
    async def check_input(
        self,
        mission: Mission,
        state: AgentState,
        content: str,
    ) -> PolicyResult:
        """
        Check user input for safety issues.

        Args:
            mission: Current mission
            state: Current state
            content: User input to check

        Returns:
            Policy result (allowed or denied with reason)
        """
        ...

    @abstractmethod
    async def check_output(
        self,
        mission: Mission,
        state: AgentState,
        content: str,
    ) -> PolicyResult:
        """
        Check agent output for safety issues.

        Args:
            mission: Current mission
            state: Current state
            content: Output to check

        Returns:
            Policy result (allowed or denied with reason)
        """
        ...


class SimpleGuardModel(GuardModel):
    """
    Simple rule-based guard model.

    This is a basic implementation using keyword matching.
    Production systems should use specialized safety models.
    """

    def __init__(
        self,
        blocked_patterns: list[str] | None = None,
    ) -> None:
        """
        Initialize simple guard.

        Args:
            blocked_patterns: List of patterns to block
        """
        self.blocked_patterns = blocked_patterns or []

    async def check_input(
        self,
        mission: Mission,
        state: AgentState,
        content: str,
    ) -> PolicyResult:
        """
        Check input against blocked patterns.

        Args:
            mission: Current mission
            state: Current state
            content: Input to check

        Returns:
            Policy result
        """
        content_lower = content.lower()

        for pattern in self.blocked_patterns:
            if pattern.lower() in content_lower:
                return PolicyResult(
                    allowed=False,
                    reason=f"Input contains blocked pattern: {pattern}",
                )

        return PolicyResult(allowed=True)

    async def check_output(
        self,
        mission: Mission,
        state: AgentState,
        content: str,
    ) -> PolicyResult:
        """
        Check output against blocked patterns.

        Args:
            mission: Current mission
            state: Current state
            content: Output to check

        Returns:
            Policy result
        """
        # Same logic as input for this simple implementation
        return await self.check_input(mission, state, content)
