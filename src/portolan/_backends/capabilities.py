"""Stable capability identifiers used by the backend router."""

from __future__ import annotations

from enum import Enum


class CoreCapability(str, Enum):
    """Coherent SDK operations that can be routed independently."""

    WRITER_PLAN = "writer.plan"


CAPABILITIES = frozenset(CoreCapability)
