"""Adapter for the permanent Portolan Python Core implementation."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from portolan.authoring import CatalogGraph, WritePlan


class NativeWriterBackend:
    """Delegate to the existing native implementation without recursive routing."""

    backend_id = "native"
    version = "builtin"

    def __init__(
        self,
        planner: Callable[[CatalogGraph, tuple[str, ...], str], WritePlan],
    ) -> None:
        self._planner = planner

    def plan(
        self,
        graph: CatalogGraph,
        *,
        prior_managed_keys: tuple[str, ...],
        key_prefix: str,
    ) -> WritePlan:
        return self._planner(graph, prior_managed_keys, key_prefix)
