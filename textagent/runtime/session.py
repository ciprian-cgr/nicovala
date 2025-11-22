"""
Session management for persistent agent state.

The SDK does not implement storage - you provide concrete
implementations (in-memory, Redis, database, etc.).
"""

from abc import ABC, abstractmethod
from typing import Optional

from textagent.types import AgentState


class SessionStore(ABC):
    """
    Abstract session persistence.

    Session stores enable:
    - Resuming conversations across requests
    - State recovery after failures
    - Multi-turn interactions
    - Audit trails

    Concrete implementations might use:
    - In-memory (for testing)
    - Redis (for session caching)
    - PostgreSQL (for durability)
    - DynamoDB (for scale)

    Example:
        store = RedisSessionStore(redis_client)

        # Save state
        await store.save_state(session_id, state)

        # Load state
        state = await store.get_state(session_id)
    """

    @abstractmethod
    async def get_state(self, session_id: str) -> Optional[AgentState]:
        """
        Retrieve agent state for a session.

        Args:
            session_id: Session identifier

        Returns:
            Agent state if found, None otherwise
        """
        ...

    @abstractmethod
    async def save_state(self, session_id: str, state: AgentState) -> None:
        """
        Save agent state for a session.

        Args:
            session_id: Session identifier
            state: State to save
        """
        ...

    @abstractmethod
    async def delete_state(self, session_id: str) -> None:
        """
        Delete session state.

        Args:
            session_id: Session to delete
        """
        ...


class InMemorySessionStore(SessionStore):
    """
    Simple in-memory session store.

    WARNING: Data is lost on process restart.
    Only suitable for development/testing.
    """

    def __init__(self) -> None:
        """Initialize in-memory store."""
        self._sessions: dict[str, AgentState] = {}

    async def get_state(self, session_id: str) -> Optional[AgentState]:
        """
        Get state from memory.

        Args:
            session_id: Session ID

        Returns:
            State if found
        """
        return self._sessions.get(session_id)

    async def save_state(self, session_id: str, state: AgentState) -> None:
        """
        Save state to memory.

        Args:
            session_id: Session ID
            state: State to save
        """
        self._sessions[session_id] = state

    async def delete_state(self, session_id: str) -> None:
        """
        Delete state from memory.

        Args:
            session_id: Session to delete
        """
        if session_id in self._sessions:
            del self._sessions[session_id]

    def clear(self) -> None:
        """Clear all sessions."""
        self._sessions.clear()
