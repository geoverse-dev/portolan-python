"""Typed internal service-provider interfaces."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from portolan.authoring import CatalogGraph, WritePlan


class WriterBackend(Protocol):
    """Backend contract for storage-independent catalog planning."""

    backend_id: str
    version: str

    def plan(
        self,
        graph: CatalogGraph,
        *,
        prior_managed_keys: tuple[str, ...],
        key_prefix: str,
    ) -> WritePlan:
        """Return only SDK-owned write-plan values."""
