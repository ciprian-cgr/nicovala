"""
RAG (Retrieval-Augmented Generation) memory.

This is an abstract base for vector-based semantic search.
Concrete implementations would wrap specific vector databases
(Pinecone, Weaviate, Chroma, etc.).
"""

from textagent.memory.base import MemoryQuery, MemoryRecord, MemoryStore


class RagMemory(MemoryStore):
    """
    Retrieval-Augmented Generation memory store.

    This is a base implementation that defines the interface.
    Concrete subclasses should implement actual vector DB integration.

    RAG memory is used for:
    - Enterprise documentation
    - Knowledge base articles
    - Policies and procedures
    - Product catalogs
    - etc.

    The store handles:
    - put(): Store documents/chunks with embeddings
    - get(): Retrieve semantically similar chunks

    Attributes:
        id: Store identifier
        embedding_model: Name of the embedding model to use
    """

    def __init__(
        self,
        id: str = "rag",
        embedding_model: str = "text-embedding-ada-002",
    ) -> None:
        """
        Initialize RAG memory.

        Args:
            id: Unique identifier for this store
            embedding_model: Which embedding model to use
        """
        super().__init__(id)
        self.embedding_model = embedding_model
        self._documents: list[MemoryRecord] = []

    async def get(self, query: MemoryQuery) -> list[MemoryRecord]:
        """
        Retrieve semantically similar documents.

        TODO: Implement actual vector similarity search.
        This base implementation just does simple text matching as a placeholder.

        Args:
            query: Query with text for semantic search

        Returns:
            Top-k most similar documents
        """
        if not query.text:
            return []

        # Placeholder: Simple text matching
        # Real implementation would use vector embeddings + cosine similarity
        query_lower = query.text.lower()
        matches = [
            doc
            for doc in self._documents
            if query_lower in doc.content.lower() or doc.content.lower() in query_lower
        ]

        return matches[: query.top_k]

    async def put(self, record: MemoryRecord) -> None:
        """
        Store a document with embedding.

        TODO: Generate embedding and store in vector DB.
        This base implementation just stores in memory.

        Args:
            record: Document to store (may include pre-computed embedding)
        """
        # TODO: If record.embedding is None, generate it
        # For now, just store the document
        self._documents.append(record)

    def clear(self) -> None:
        """Clear all documents from memory."""
        self._documents.clear()
