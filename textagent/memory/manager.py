"""
Memory manager for orchestrating multiple memory stores.

The manager provides a unified interface to query across different
memory types and assemble relevant context for the agent.
"""

from typing import Optional

from textagent.memory.base import MemoryQuery, MemoryRecord, MemoryStore
from textagent.types import AgentState, Mission


class MemoryManager:
    """
    Orchestrates multiple MemoryStore implementations.

    The manager provides a single entry-point for the agent to retrieve
    relevant context from all configured memory stores.

    It can:
    - Query specific stores by ID
    - Query all stores and merge results
    - Apply intelligent selection strategies

    Example:
        manager = MemoryManager([
            ShortTermMemory(),
            RagMemory(),
            ExperienceStore(),
        ])

        # Get relevant context for current mission
        memories = await manager.get_relevant(mission, state)

    Attributes:
        stores: Mapping of store IDs to MemoryStore instances
    """

    def __init__(self, stores: list[MemoryStore]) -> None:
        """
        Initialize the memory manager.

        Args:
            stores: List of memory stores to manage
        """
        self._stores: dict[str, MemoryStore] = {s.id: s for s in stores}

    def get_store(self, id: str) -> MemoryStore:
        """
        Get a specific memory store by ID.

        Args:
            id: Store identifier

        Returns:
            The requested memory store

        Raises:
            KeyError: If store doesn't exist
        """
        if id not in self._stores:
            raise KeyError(
                f"Memory store '{id}' not found. "
                f"Available stores: {', '.join(self._stores.keys())}"
            )

        return self._stores[id]

    def add_store(self, store: MemoryStore) -> "MemoryManager":
        """
        Add a new memory store.

        Args:
            store: Store to add

        Returns:
            Self for method chaining
        """
        self._stores[store.id] = store
        return self

    async def get_relevant(
        self,
        mission: Mission,
        state: AgentState,
        store_ids: Optional[list[str]] = None,
    ) -> list[MemoryRecord]:
        """
        Query configured stores to assemble relevant context.

        Default policy (can be customized):
        - short_term: last N conversation turns
        - rag: top-k docs for mission.goal
        - experience: similar missions if available

        Args:
            mission: Current mission
            state: Current agent state
            store_ids: Optional list of store IDs to query (None = all stores)

        Returns:
            Aggregated list of relevant memory records
        """
        # Determine which stores to query
        stores_to_query = store_ids if store_ids is not None else list(self._stores.keys())

        all_records: list[MemoryRecord] = []

        for store_id in stores_to_query:
            if store_id not in self._stores:
                continue

            store = self._stores[store_id]

            # Build query based on store type
            query = self._build_query_for_store(store_id, mission, state)

            # Execute query
            records = await store.get(query)
            all_records.extend(records)

        return all_records

    def _build_query_for_store(
        self,
        store_id: str,
        mission: Mission,
        state: AgentState,
    ) -> MemoryQuery:
        """
        Build an appropriate query for a specific store.

        This implements default querying strategies per store type.
        Can be overridden for custom behavior.

        Args:
            store_id: Which store we're querying
            mission: Current mission
            state: Current agent state

        Returns:
            Appropriate MemoryQuery for the store
        """
        # Extract session_id from state metadata if available
        session_id = state.metadata.get("session_id")

        # Default strategies per store type
        if store_id == "short_term":
            # Get recent conversation
            return MemoryQuery(
                filters={"session_id": session_id} if session_id else {},
                top_k=20,  # Last 20 messages
            )

        elif store_id == "rag":
            # Semantic search on mission goal
            return MemoryQuery(
                text=mission.goal,
                top_k=5,  # Top 5 relevant documents
            )

        elif store_id == "experience":
            # Find similar past missions
            return MemoryQuery(
                text=mission.goal,
                top_k=3,  # Top 3 similar experiences
            )

        else:
            # Generic query
            return MemoryQuery(
                text=mission.goal,
                top_k=5,
            )

    def list_store_ids(self) -> list[str]:
        """
        Get all registered store IDs.

        Returns:
            List of store identifiers
        """
        return list(self._stores.keys())

    def __len__(self) -> int:
        """Return number of registered stores."""
        return len(self._stores)

    def __repr__(self) -> str:
        return f"MemoryManager(stores={len(self._stores)})"
