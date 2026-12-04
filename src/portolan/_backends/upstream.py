"""Optional adapter for the exact supported Portolan Core release."""

from __future__ import annotations

import importlib
import importlib.metadata
import json
import posixpath
from copy import deepcopy
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Any

from portolan._backends.errors import CoreExecutionError, CoreUnavailableError

if TYPE_CHECKING:
    from portolan.authoring import CatalogGraph, WritePlan

EXPECTED_DISTRIBUTION = "portolan-core"
EXPECTED_VERSION = "0.10.0"


class UpstreamWriterBackend:
    """Translate SDK graphs and plans at the optional upstream boundary."""

    backend_id = "upstream"
    version = EXPECTED_VERSION

    def __init__(self) -> None:
        try:
            version = importlib.metadata.version(EXPECTED_DISTRIBUTION)
        except importlib.metadata.PackageNotFoundError as exc:
            raise CoreUnavailableError(
                "Portolan Core is not installed; install portolan-python[upstream]"
            ) from exc
        if version != EXPECTED_VERSION:
            raise CoreUnavailableError(
                f"Portolan Core {EXPECTED_VERSION} is required, but {version} is installed"
            )
        try:
            self._writer = importlib.import_module("portolan_core.writer")
        except Exception as exc:
            raise CoreUnavailableError("Portolan Core could not be imported") from exc

    def plan(
        self,
        graph: CatalogGraph,
        *,
        prior_managed_keys: tuple[str, ...],
        key_prefix: str,
    ) -> WritePlan:
        from portolan.authoring import DeleteOperation, PutOperation, WritePlan

        documents, documentation = _upstream_inputs(graph)
        try:
            plan = self._writer.plan_catalog(
                documents,
                documentation,
                prior_managed_keys=prior_managed_keys,
                key_prefix=key_prefix,
                spec_version=f"v{graph.spec_version}",
            )
        except Exception as exc:
            raise CoreExecutionError("Portolan Core could not plan the catalog") from exc
        operations: list[PutOperation | DeleteOperation] = []
        for operation in plan.operations:
            content = getattr(operation, "content", None)
            key = getattr(operation, "key", None)
            if not isinstance(key, str):
                raise CoreExecutionError("Portolan Core returned an invalid write operation")
            if isinstance(content, bytes):
                operations.append(PutOperation(key, _canonical_content(key, content)))
            else:
                operations.append(DeleteOperation(key))
        return WritePlan(graph.spec_version, tuple(sorted(operations, key=lambda item: item.key)))


def _canonical_content(key: str, content: bytes) -> bytes:
    """Translate upstream JSON formatting to the stable SDK wire representation."""
    if not key.endswith(".json"):
        return content
    try:
        document = json.loads(content)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CoreExecutionError("Portolan Core returned invalid JSON content") from exc
    if not isinstance(document, dict):
        raise CoreExecutionError("Portolan Core returned non-object JSON content")
    links = document.get("links")
    if isinstance(links, list):
        retained = []
        for link in links:
            if isinstance(link, dict) and isinstance(link.get("href"), str):
                link["href"] = link["href"].removeprefix("./")
            if not isinstance(link, dict) or link.get("rel") != "self":
                retained.append(link)
        links = retained
        if document.get("type") in {"Catalog", "Collection", "Feature"}:
            links.append(
                {
                    "rel": "self",
                    "href": PurePosixPath(key).name,
                    "type": "application/json",
                }
            )
        document["links"] = sorted(
            links,
            key=lambda link: (
                str(link.get("rel", "")) if isinstance(link, dict) else "",
                str(link.get("href", "")) if isinstance(link, dict) else "",
            ),
        )
    if document.get("type") in {"Catalog", "Collection", "Feature"}:
        extensions = document.get("stac_extensions")
        normalized = list(extensions) if isinstance(extensions, list) else []
        schema = "https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json"
        if schema not in normalized:
            normalized.append(schema)
        document["stac_extensions"] = normalized
    return (
        json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")


def _upstream_inputs(
    graph: CatalogGraph,
) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    """Create upstream inputs without exposing or mutating upstream model objects."""
    documents = {entry.key: deepcopy(entry.document) for entry in graph.documents}
    entries = {entry.key: entry for entry in graph.documents}
    for entry in graph.documents:
        links = deepcopy(entry.document.get("links", []))
        if not isinstance(links, list):
            links = []
        if entry.parent_key is not None:
            owner_dir = posixpath.dirname(entry.key) or "."
            links.append(
                {
                    "rel": "parent",
                    "href": posixpath.relpath(entry.parent_key, owner_dir),
                    "type": "application/json",
                }
            )
            parent = entries[entry.parent_key]
            parent_dir = posixpath.dirname(parent.key) or "."
            parent_links = documents[parent.key].setdefault("links", [])
            if not isinstance(parent_links, list):
                parent_links = []
                documents[parent.key]["links"] = parent_links
            link: dict[str, Any] = {
                "rel": entry.relation,
                "href": posixpath.relpath(entry.key, parent_dir),
                "type": "application/geo+json" if entry.relation == "item" else "application/json",
            }
            title = entry.link_title or _title(entry.document)
            if title is not None:
                link["title"] = title
            parent_links.append(link)
        documents[entry.key]["links"] = links
    documentation = {entry.key: entry.content for entry in graph.documentation}
    return documents, documentation


def _title(document: dict[str, Any]) -> str | None:
    title = document.get("title")
    if document.get("type") == "Feature":
        properties = document.get("properties")
        if isinstance(properties, dict):
            title = properties.get("title")
    return title if isinstance(title, str) and title else None
