"""Side-effect-aware backend selection and diagnostics."""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from portolan._backends.capabilities import CoreCapability
from portolan._backends.config import CoreConfig
from portolan._backends.errors import CoreUnavailableError, CoreUnsupportedError

if TYPE_CHECKING:
    from portolan._backends.spi import WriterBackend


@dataclass(frozen=True)
class CoreDiagnostic:
    """Observable result of resolving one capability."""

    capability: str
    requested_backend: str
    resolved_backend: str | None
    supported: bool
    version: str | None
    reason: str


class CoreRouter:
    """Resolve a writer backend before the operation has side effects."""

    def __init__(
        self,
        config: CoreConfig,
        native: WriterBackend,
        upstream_factory: Callable[[], WriterBackend],
    ) -> None:
        self._config = config
        self._native = native
        self._upstream_factory = upstream_factory

    def writer(self, operation_backend: str | None = None) -> tuple[WriterBackend, CoreDiagnostic]:
        capability = CoreCapability.WRITER_PLAN
        requested = self._config.backend_for(capability, operation_backend)
        if requested == "automatic" and sys.version_info < (3, 11):
            return self._native, CoreDiagnostic(
                capability.value,
                requested,
                "native",
                True,
                self._native.version,
                "Portolan Core 0.10.0 requires Python 3.11 or newer",
            )
        automatic = requested == "automatic"
        if automatic:
            requested = "upstream"
        if requested == "native":
            return self._native, CoreDiagnostic(
                capability.value, requested, "native", True, self._native.version, "selected"
            )
        try:
            upstream = self._upstream_factory()
        except CoreUnsupportedError as exc:
            if self._config.on_unsupported == "native":
                return self._native, CoreDiagnostic(
                    capability.value,
                    requested,
                    "native",
                    True,
                    self._native.version,
                    f"unsupported upstream capability: {exc}",
                )
            raise
        except CoreUnavailableError as exc:
            if automatic or self._config.on_unavailable == "native":
                return self._native, CoreDiagnostic(
                    capability.value,
                    "automatic" if automatic else requested,
                    "native",
                    True,
                    self._native.version,
                    f"automatic upstream unavailable: {exc}",
                )
            raise
        return upstream, CoreDiagnostic(
            capability.value,
            "automatic" if automatic else requested,
            "upstream",
            True,
            upstream.version,
            "default writer for Python 3.11 or newer" if automatic else "selected",
        )
