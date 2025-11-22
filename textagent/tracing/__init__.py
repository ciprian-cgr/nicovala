"""
Tracing and observability for agent systems.

This module provides:
- Span-based tracing (OpenTelemetry-compatible)
- Tracer interface
"""

from textagent.tracing.types import Span, SpanKind, Tracer

__all__ = [
    "Span",
    "SpanKind",
    "Tracer",
]
