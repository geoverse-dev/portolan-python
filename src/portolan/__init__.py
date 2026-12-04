"""Public API for Portolan catalog access."""

from __future__ import annotations

from portolan._backends.capabilities import CoreCapability
from portolan._backends.config import CoreConfig
from portolan._backends.errors import (
    CoreBackendError,
    CoreConfigurationError,
    CoreExecutionError,
    CoreUnavailableError,
    CoreUnsupportedError,
)
from portolan._backends.router import CoreDiagnostic
from portolan.authoring import (
    AuthoringError,
    CatalogBuilder,
    CatalogEditor,
    CatalogGraph,
    DeleteOperation,
    DocumentationEntry,
    ManagedDocument,
    PutOperation,
    WritePlan,
    WritePlanner,
    serialize_document,
)
from portolan.catalog import (
    Asset,
    AssetFormat,
    Catalog,
    Collection,
    Item,
    Link,
    StacDocument,
    TraversalDiagnostic,
    TraversalResult,
    is_stac_metadata,
    open_document,
)
from portolan.registry import (
    DEFAULT_REGISTRY_URL,
    RegistryCatalogEntry,
    download_registry_catalog,
    load_registry_entries,
)
from portolan.validation import ValidationError, ValidationResult, Validator

__all__ = [
    "Asset",
    "AssetFormat",
    "AuthoringError",
    "Catalog",
    "CatalogBuilder",
    "CatalogEditor",
    "CatalogGraph",
    "Collection",
    "CoreBackendError",
    "CoreCapability",
    "CoreConfig",
    "CoreConfigurationError",
    "CoreDiagnostic",
    "CoreExecutionError",
    "CoreUnavailableError",
    "CoreUnsupportedError",
    "DEFAULT_REGISTRY_URL",
    "DeleteOperation",
    "DocumentationEntry",
    "Item",
    "Link",
    "ManagedDocument",
    "PutOperation",
    "RegistryCatalogEntry",
    "StacDocument",
    "TraversalDiagnostic",
    "TraversalResult",
    "ValidationError",
    "ValidationResult",
    "Validator",
    "WritePlan",
    "WritePlanner",
    "download_registry_catalog",
    "is_stac_metadata",
    "load_registry_entries",
    "open_document",
    "serialize_document",
]
