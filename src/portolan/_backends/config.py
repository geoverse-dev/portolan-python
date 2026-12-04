"""Immutable backend routing configuration."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

from portolan._backends.capabilities import CAPABILITIES, CoreCapability
from portolan._backends.errors import CoreConfigurationError

BACKENDS = frozenset({"automatic", "native", "upstream"})
FALLBACK_POLICIES = frozenset({"raise", "native"})


@dataclass(frozen=True)
class CoreConfig:
    """Snapshot of backend choices for one SDK component.

    ``on_unsupported`` and ``on_unavailable`` are independent and explicit.
    Runtime execution errors always propagate and are never replayed.
    """

    default_backend: str = "automatic"
    overrides: Mapping[str | CoreCapability, str] = field(default_factory=dict)
    on_unsupported: str = "raise"
    on_unavailable: str = "raise"

    def __post_init__(self) -> None:
        _backend(self.default_backend)
        if self.on_unsupported not in FALLBACK_POLICIES:
            raise CoreConfigurationError("on_unsupported must be 'raise' or 'native'")
        if self.on_unavailable not in FALLBACK_POLICIES:
            raise CoreConfigurationError("on_unavailable must be 'raise' or 'native'")
        normalized: dict[str, str] = {}
        known = {capability.value for capability in CAPABILITIES}
        for raw_capability, backend in self.overrides.items():
            capability = (
                raw_capability.value
                if isinstance(raw_capability, CoreCapability)
                else raw_capability
            )
            if capability not in known:
                raise CoreConfigurationError(f"unknown core capability: {capability!r}")
            normalized[capability] = _backend(backend)
        object.__setattr__(self, "overrides", MappingProxyType(normalized))

    def backend_for(self, capability: CoreCapability, operation_backend: str | None = None) -> str:
        """Resolve operation override, then capability override, then instance default."""
        if operation_backend is not None:
            return _backend(operation_backend)
        return self.overrides.get(capability.value, self.default_backend)


def _backend(value: str) -> str:
    if value not in BACKENDS:
        raise CoreConfigurationError(f"unknown core backend: {value!r}")
    return value
