"""
Base types for the memory system.

This module defines:
- MemoryRecord: A single memory item
- MemoryQuery: A query for retrieving memories
- MemoryStore: Abstract base class for memory implementations
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


# ============================================================================
# Memory Record Types
# ============================================================================


class MemoryRecordType(str, Enum):
    """Type of memory record."""

    CONVERSATION = "conversation"  # Chat message
    DOCUMENT = "document"  # Knowledge base document/chunk
    EXPERIENCE = "experience"  # Past mission trajectory
    OTHER = "other"  # Custom types


class MemoryRecord(BaseModel):
    """
    A single memory item.

    Memory records can represent:
    - Conversation turns (messages)
    - Knowledge base documents or chunks
    - Past experiences (mission outcomes)
    - Custom domain data

    Attributes:
        id: Unique identifier for this record
        type: What kind of memory this is
        content: The actual content (text)
        metadata: Additional structured data
        embedding: Optional vector embedding for semantic search
    """

    id: str
    type: MemoryRecordType
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    embedding: Optional[list[float]] = None


# ============================================================================
# Memory Query
# ============================================================================


class MemoryQuery(BaseModel):
    """
    Query for retrieving relevant memories.

    Queries can be:
    - Semantic (text-based similarity search)
    - Filtered (metadata filters)
    - Hybrid (both semantic and filters)

    Attributes:
        text: Natural language query for semantic search
        filters: Key-value filters on metadata
        top_k: Maximum number of results to return
    """

    text: Optional[str] = None
    filters: dict[str, Any] = Field(default_factory=dict)
    top_k: int = Field(default=5)


# ============================================================================
# Memory Store Interface
# ============================================================================


class MemoryStore(ABC):
    """
    Abstract base class for memory storage implementations.

    Memory stores handle both retrieval (get) and storage (put) of memories.
    Different implementations provide different capabilities:

    - ShortTermMemory: Recent conversation context
    - RagMemory: Semantic search over documents
    - SqlMemory: Structured data queries
    - ExperienceStore: Past mission trajectories

    Attributes:
        id: Unique identifier for this store (used in MemoryManager)
    """

    def __init__(self, id: str) -> None:
        """
        Initialize a memory store.

        Args:
            id: Unique identifier for this store
        """
        self.id = id

    @abstractmethod
    async def get(self, query: MemoryQuery) -> list[MemoryRecord]:
        """
        Retrieve relevant memories for a query.

        Implementation defines retrieval semantics:
        - Short-term: last N messages
        - RAG: vector similarity
        - SQL: query translation
        - Experience: similar missions

        Args:
            query: Query specification

        Returns:
            List of relevant memory records

        Raises:
            MemoryError: If retrieval fails
        """
        ...

    @abstractmethod
    async def put(self, record: MemoryRecord) -> None:
        """
        Store a memory record.

        Args:
            record: The memory to store

        Raises:
            MemoryError: If storage fails
        """
        ...

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.id!r})"
