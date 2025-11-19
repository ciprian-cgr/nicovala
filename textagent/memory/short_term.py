"""
Short-term memory for recent conversation context.

This is a simple in-memory store that keeps recent messages
to maintain context within the model's window.
"""

from collections import defaultdict
from typing import Optional

from textagent.memory.base import MemoryQuery, MemoryRecord, MemoryRecordType, MemoryStore
from textagent.types import Message, Role


class ShortTermMemory(MemoryStore):
    """
    Simple in-memory/session-bound memory.

    Stores recent conversation turns and tool results to keep context
    inside the model window. Automatically truncates to max_messages.

    This is the most basic memory store - it just maintains a rolling
    window of recent messages per session.

    Attributes:
        id: Store identifier
        max_messages: Maximum messages to keep per session
    """

    def __init__(
        self,
        id: str = "short_term",
        max_messages: int = 50,
    ) -> None:
        """
        Initialize short-term memory.

        Args:
            id: Unique identifier for this store
            max_messages: Maximum messages to keep per session
        """
        super().__init__(id)
        self.max_messages = max_messages
        self._by_session: dict[str, list[MemoryRecord]] = defaultdict(list)

    async def get(
        self,
        query: MemoryQuery,
    ) -> list[MemoryRecord]:
        """
        Retrieve recent messages for a session.

        Args:
            query: Must include filters["session_id"] to identify the session

        Returns:
            Recent memory records (up to query.top_k or max_messages)
        """
        session_id = query.filters.get("session_id")
        if not session_id:
            return []

        records = self._by_session.get(session_id, [])

        # Return most recent messages up to top_k
        limit = min(query.top_k, len(records))
        return records[-limit:] if records else []

    async def put(self, record: MemoryRecord) -> None:
        """
        Store a conversation record for a session.

        Args:
            record: Must include metadata["session_id"]
        """
        session_id = record.metadata.get("session_id")
        if not session_id:
            raise ValueError("ShortTermMemory.put requires metadata['session_id']")

        records = self._by_session[session_id]
        records.append(record)

        # Truncate if needed
        if len(records) > self.max_messages:
            self._by_session[session_id] = records[-self.max_messages :]

    def add_message(
        self,
        message: Message,
        session_id: str,
    ) -> None:
        """
        Convenience method to add a Message directly.

        Args:
            message: The message to add
            session_id: Session identifier
        """
        record = MemoryRecord(
            id=f"{session_id}_{len(self._by_session[session_id])}",
            type=MemoryRecordType.CONVERSATION,
            content=message.content,
            metadata={"session_id": session_id, "role": message.role.value, **message.metadata},
        )

        # Use asyncio.create_task if we need to call async put
        # For now, just store directly
        records = self._by_session[session_id]
        records.append(record)
        if len(records) > self.max_messages:
            self._by_session[session_id] = records[-self.max_messages :]

    def clear_session(self, session_id: str) -> None:
        """
        Clear all memories for a session.

        Args:
            session_id: Session to clear
        """
        if session_id in self._by_session:
            del self._by_session[session_id]
