"""
Experience store for learning from past missions.

This stores complete trajectories (mission + actions + observations + outcome)
to enable learning from past successes and failures.
"""

from typing import Literal

from pydantic import BaseModel, Field

from textagent.memory.base import MemoryQuery, MemoryRecord, MemoryRecordType, MemoryStore
from textagent.types import Action, Mission, Observation


# ============================================================================
# Experience Types
# ============================================================================


class Step(BaseModel):
    """
    A single step in a mission trajectory.

    Represents one think-act-observe cycle.

    Attributes:
        action: The action taken
        observation: The result observed
    """

    action: Action
    observation: Observation


class Experience(BaseModel):
    """
    A complete mission trajectory with outcome.

    This captures everything about how a mission was executed:
    - What was the goal
    - What actions were taken
    - What was observed
    - Did it succeed or fail

    This enables:
    - Few-shot learning (show similar past missions as examples)
    - Avoiding past mistakes
    - Reusing successful strategies

    Attributes:
        mission: The original mission
        steps: Sequence of actions and observations
        outcome: Whether the mission succeeded or failed
        metadata: Additional context (duration, cost, user feedback, etc.)
    """

    mission: Mission
    steps: list[Step]
    outcome: Literal["success", "fail"]
    metadata: dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# Experience Store
# ============================================================================


class ExperienceStore(MemoryStore):
    """
    Specialized store for mission trajectories.

    Unlike other memory stores, this specifically handles complete
    experiences (mission + trajectory + outcome) for learning.

    The store supports:
    - Storing new experiences
    - Retrieving similar past missions
    - Learning from success patterns
    - Avoiding failure patterns

    Attributes:
        id: Store identifier
        max_experiences: Maximum experiences to keep
    """

    def __init__(
        self,
        id: str = "experience",
        max_experiences: int = 1000,
    ) -> None:
        """
        Initialize experience store.

        Args:
            id: Unique identifier for this store
            max_experiences: Maximum number of experiences to retain
        """
        super().__init__(id)
        self.max_experiences = max_experiences
        self._experiences: list[Experience] = []

    async def get(self, query: MemoryQuery) -> list[MemoryRecord]:
        """
        Retrieve similar past experiences.

        TODO: Implement similarity matching based on mission goals.

        Args:
            query: Query with text representing the current mission goal

        Returns:
            Similar past experiences as memory records
        """
        if not query.text:
            return []

        # TODO: Implement semantic similarity on mission.goal
        # For now, simple text matching
        query_lower = query.text.lower()
        similar = [
            exp for exp in self._experiences if query_lower in exp.mission.goal.lower()
        ]

        # Convert experiences to memory records
        records = []
        for exp in similar[: query.top_k]:
            content = self._format_experience(exp)
            record = MemoryRecord(
                id=exp.mission.id,
                type=MemoryRecordType.EXPERIENCE,
                content=content,
                metadata={
                    "outcome": exp.outcome,
                    "num_steps": len(exp.steps),
                    **exp.metadata,
                },
            )
            records.append(record)

        return records

    async def put(self, record: MemoryRecord) -> None:
        """
        Store an experience record.

        Note: For experiences, prefer using put_experience() which takes
        a structured Experience object.

        Args:
            record: Memory record (should be type=EXPERIENCE)
        """
        # This is a generic put - for experiences, use put_experience()
        pass

    async def put_experience(self, experience: Experience) -> None:
        """
        Store a complete experience.

        Args:
            experience: The mission trajectory and outcome
        """
        self._experiences.append(experience)

        # Truncate if needed
        if len(self._experiences) > self.max_experiences:
            self._experiences = self._experiences[-self.max_experiences :]

    async def get_similar(
        self,
        mission: Mission,
        top_k: int = 3,
    ) -> list[Experience]:
        """
        Retrieve similar past missions.

        TODO: Implement better similarity matching.

        Args:
            mission: Current mission to find similar examples for
            top_k: Maximum number of similar experiences to return

        Returns:
            List of similar experiences
        """
        # Simple text matching for now
        goal_lower = mission.goal.lower()
        similar = [exp for exp in self._experiences if goal_lower in exp.mission.goal.lower()]

        return similar[:top_k]

    def _format_experience(self, exp: Experience) -> str:
        """
        Format an experience as a human-readable string.

        Args:
            exp: The experience to format

        Returns:
            Formatted text summary
        """
        lines = [
            f"Mission: {exp.mission.goal}",
            f"Outcome: {exp.outcome}",
            f"Steps taken: {len(exp.steps)}",
            "",
        ]

        for i, step in enumerate(exp.steps, 1):
            lines.append(f"{i}. Action: {step.action.type.value}")
            if step.action.tool_name:
                lines.append(f"   Tool: {step.action.tool_name}")
            lines.append(f"   Result: {step.observation.content[:100]}...")

        return "\n".join(lines)
