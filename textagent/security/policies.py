"""
Policy engine for deterministic security and business rules.

Policies provide guardrails for agent behavior through:
- Pre-execution validation
- HITL confirmation requirements
- Resource limits
- Access controls
"""

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field

from textagent.types import Action, AgentState, Mission


# ============================================================================
# Policy Types
# ============================================================================


class PolicyContext(BaseModel):
    """
    Context for policy evaluation.

    Attributes:
        mission: Current mission
        state: Current agent state
        action: Action being evaluated
    """

    mission: Mission
    state: AgentState
    action: Action


class PolicyResult(BaseModel):
    """
    Result of policy evaluation.

    Attributes:
        allowed: Whether the action is allowed
        reason: Explanation (required if not allowed)
        require_confirmation: Whether HITL confirmation is needed
    """

    allowed: bool = Field(default=True)
    reason: Optional[str] = None
    require_confirmation: bool = Field(default=False)


# ============================================================================
# Policy Interface
# ============================================================================


class Policy(ABC):
    """
    Abstract policy for validating agent actions.

    Policies are deterministic rules that can:
    - Allow or deny actions
    - Require human confirmation
    - Enforce business constraints
    - Validate security requirements

    Example policies:
    - High-value transactions require approval
    - PII access requires authorization
    - Rate limits on API calls
    - Budget constraints

    Attributes:
        id: Unique identifier for this policy
    """

    def __init__(self, id: str) -> None:
        """
        Initialize policy.

        Args:
            id: Unique identifier
        """
        self.id = id

    @abstractmethod
    async def check(self, ctx: PolicyContext) -> PolicyResult:
        """
        Evaluate whether an action is allowed.

        Args:
            ctx: Policy evaluation context

        Returns:
            Policy result (allowed/denied/needs-confirmation)
        """
        ...

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.id!r})"


# ============================================================================
# Policy Engine
# ============================================================================


class PolicyEngine:
    """
    Runs deterministic security and business rules.

    The engine evaluates actions against registered policies and
    aggregates results.

    Example:
        policies = [
            HighValueTransactionPolicy(),
            PIIAccessPolicy(),
            RateLimitPolicy(),
        ]

        engine = PolicyEngine(policies)

        result = await engine.evaluate(
            action=action,
            mission=mission,
            state=state,
            applicable_policy_ids=["high_value", "pii_access"],
        )

        if not result.allowed:
            raise PermissionError(result.reason)

    Attributes:
        policies: Mapping of policy IDs to Policy instances
    """

    def __init__(self, policies: list[Policy]) -> None:
        """
        Initialize policy engine.

        Args:
            policies: List of policies to enforce
        """
        self._policies: dict[str, Policy] = {p.id: p for p in policies}

    async def evaluate(
        self,
        action: Action,
        mission: Mission,
        state: AgentState,
        applicable_policy_ids: list[str],
    ) -> PolicyResult:
        """
        Evaluate action against applicable policies.

        Aggregation logic:
        - If any policy denies, deny
        - If any requires confirmation, require confirmation
        - Otherwise, allow

        Args:
            action: Action to evaluate
            mission: Current mission
            state: Current state
            applicable_policy_ids: Which policies to check

        Returns:
            Aggregated policy result
        """
        # Build context
        ctx = PolicyContext(
            mission=mission,
            state=state,
            action=action,
        )

        # Track aggregated results
        all_allowed = True
        needs_confirmation = False
        deny_reasons = []

        # Evaluate each applicable policy
        for policy_id in applicable_policy_ids:
            if policy_id not in self._policies:
                continue

            policy = self._policies[policy_id]
            result = await policy.check(ctx)

            if not result.allowed:
                all_allowed = False
                if result.reason:
                    deny_reasons.append(f"{policy_id}: {result.reason}")

            if result.require_confirmation:
                needs_confirmation = True

        # Aggregate results
        if not all_allowed:
            return PolicyResult(
                allowed=False,
                reason="; ".join(deny_reasons),
            )

        if needs_confirmation:
            return PolicyResult(
                allowed=True,
                require_confirmation=True,
                reason="Human confirmation required",
            )

        return PolicyResult(allowed=True)

    def register(self, policy: Policy) -> "PolicyEngine":
        """
        Register a new policy.

        Args:
            policy: Policy to register

        Returns:
            Self for method chaining
        """
        self._policies[policy.id] = policy
        return self

    def list_policy_ids(self) -> list[str]:
        """
        Get all registered policy IDs.

        Returns:
            List of policy identifiers
        """
        return list(self._policies.keys())

    def __repr__(self) -> str:
        return f"PolicyEngine(policies={len(self._policies)})"
