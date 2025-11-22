"""
Audit logging for agent actions.

Audit logs provide a tamper-evident record of:
- What actions were taken
- When they occurred
- What the outcomes were
- Who authorized them
"""

from abc import ABC, abstractmethod
from typing import Any, Optional

from pydantic import BaseModel, Field

from textagent.types import Action, Observation


# ============================================================================
# Audit Event
# ============================================================================


class AuditEvent(BaseModel):
    """
    A single audit log entry.

    Attributes:
        timestamp: When the event occurred (Unix timestamp)
        mission_id: Which mission this relates to
        session_id: Which session this relates to
        action: The action that was taken
        observation: The result (if available)
        meta: Additional context (user_id, ip, etc.)
    """

    timestamp: float
    mission_id: str
    session_id: str
    action: Action
    observation: Optional[Observation] = None
    meta: dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# Audit Logger Interface
# ============================================================================


class AuditLogger(ABC):
    """
    Abstract audit logger.

    Implementations can:
    - Write to files
    - Send to SIEM systems
    - Store in databases
    - Forward to compliance systems

    Important: Audit logs should be immutable and tamper-evident.
    """

    @abstractmethod
    async def log(self, event: AuditEvent) -> None:
        """
        Log an audit event.

        Args:
            event: The event to log

        Raises:
            AuditError: If logging fails
        """
        ...


# ============================================================================
# Simple File-Based Logger
# ============================================================================


class FileAuditLogger(AuditLogger):
    """
    Simple file-based audit logger.

    Writes audit events to a JSON lines file.

    Note: This is for development/testing. Production systems
    should use proper audit infrastructure.

    Attributes:
        file_path: Path to audit log file
    """

    def __init__(self, file_path: str) -> None:
        """
        Initialize file audit logger.

        Args:
            file_path: Where to write audit logs
        """
        self.file_path = file_path

    async def log(self, event: AuditEvent) -> None:
        """
        Write event to file as JSON.

        Args:
            event: Event to log
        """
        import json
        from pathlib import Path

        # Ensure directory exists
        Path(self.file_path).parent.mkdir(parents=True, exist_ok=True)

        # Append event as JSON line
        with open(self.file_path, "a") as f:
            f.write(event.model_dump_json() + "\n")


# ============================================================================
# In-Memory Logger (for testing)
# ============================================================================


class InMemoryAuditLogger(AuditLogger):
    """
    In-memory audit logger for testing.

    Stores events in a list. Not suitable for production.
    """

    def __init__(self) -> None:
        """Initialize in-memory logger."""
        self.events: list[AuditEvent] = []

    async def log(self, event: AuditEvent) -> None:
        """
        Store event in memory.

        Args:
            event: Event to log
        """
        self.events.append(event)

    def clear(self) -> None:
        """Clear all logged events."""
        self.events.clear()
