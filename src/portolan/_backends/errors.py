"""SDK-owned errors for backend selection and execution."""

from __future__ import annotations


class CoreBackendError(RuntimeError):
    """Base error for backend configuration and delegation."""


class CoreConfigurationError(CoreBackendError, ValueError):
    """The requested backend configuration is invalid."""


class CoreUnavailableError(CoreBackendError):
    """The selected backend cannot be loaded in this environment."""


class CoreUnsupportedError(CoreBackendError):
    """The selected backend does not implement a capability."""


class CoreExecutionError(CoreBackendError):
    """A selected backend failed while executing an operation."""
