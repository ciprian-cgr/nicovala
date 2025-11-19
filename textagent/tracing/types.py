"""
Tracing types and interfaces.

This module defines span-based tracing compatible with OpenTelemetry.
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


# ============================================================================
# Span Types
# ============================================================================


class SpanKind(str, Enum):
    """Type of span for categorization."""

    MODEL = "model"  # LLM call
    TOOL = "tool"  # Tool execution
    MEMORY = "memory"  # Memory retrieval
    POLICY = "policy"  # Policy evaluation
    REFLECTION = "reflection"  # Reflection
    AGENT = "agent"  # Agent loop iteration


class Span(BaseModel):
    """
    A single trace span.

    Spans represent units of work with start/end times,
    enabling performance analysis and debugging.

    Attributes:
        name: Human-readable span name
        kind: What type of operation this is
        start_time: Start timestamp (Unix seconds)
        end_time: End timestamp (Unix seconds)
        attributes: Key-value metadata
        error: Error message if span failed
    """

    name: str
    kind: SpanKind
    start_time: float
    end_time: float = Field(default=0.0)
    attributes: dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None

    @property
    def duration_ms(self) -> float:
        """Calculate span duration in milliseconds."""
        return (self.end_time - self.start_time) * 1000


# ============================================================================
# Tracer Interface
# ============================================================================


class Tracer(ABC):
    """
    Abstract tracer for observability.

    Tracers enable performance monitoring, debugging, and
    cost tracking for agent systems.

    Example:
        tracer = MyTracer()

        span = await tracer.start_span("model_call", SpanKind.MODEL)
        try:
            result = await model.complete(...)
            await tracer.end_span(span)
        except Exception as e:
            await tracer.end_span(span, error=str(e))
    """

    @abstractmethod
    async def start_span(
        self,
        name: str,
        kind: SpanKind,
        attributes: Optional[dict[str, Any]] = None,
    ) -> Span:
        """
        Start a new span.

        Args:
            name: Span name
            kind: Span type
            attributes: Optional metadata

        Returns:
            Started span
        """
        ...

    @abstractmethod
    async def end_span(
        self,
        span: Span,
        error: Optional[str] = None,
    ) -> None:
        """
        End a span.

        Args:
            span: Span to end
            error: Optional error message
        """
        ...


# ============================================================================
# Simple In-Memory Tracer
# ============================================================================


class InMemoryTracer(Tracer):
    """
    Simple in-memory tracer for testing and development.

    Stores all spans in memory. Not suitable for production.
    """

    def __init__(self) -> None:
        """Initialize in-memory tracer."""
        self.spans: list[Span] = []

    async def start_span(
        self,
        name: str,
        kind: SpanKind,
        attributes: Optional[dict[str, Any]] = None,
    ) -> Span:
        """
        Start a new span.

        Args:
            name: Span name
            kind: Span type
            attributes: Optional metadata

        Returns:
            Started span
        """
        import time

        span = Span(
            name=name,
            kind=kind,
            start_time=time.time(),
            attributes=attributes or {},
        )
        return span

    async def end_span(
        self,
        span: Span,
        error: Optional[str] = None,
    ) -> None:
        """
        End a span and store it.

        Args:
            span: Span to end
            error: Optional error message
        """
        import time

        span.end_time = time.time()
        if error:
            span.error = error

        self.spans.append(span)

    def clear(self) -> None:
        """Clear all stored spans."""
        self.spans.clear()

    def get_spans_by_kind(self, kind: SpanKind) -> list[Span]:
        """
        Get all spans of a specific kind.

        Args:
            kind: Span type to filter by

        Returns:
            Matching spans
        """
        return [s for s in self.spans if s.kind == kind]
