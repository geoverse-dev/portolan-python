from __future__ import annotations

import json

import pytest

from portolan import (
    AuthoringError,
    CatalogBuilder,
    CatalogEditor,
    CatalogGraph,
    CoreConfig,
    DocumentationEntry,
    ManagedDocument,
    WritePlanner,
)


def _complete(graph: CatalogGraph) -> CatalogGraph:
    entries = list(graph.documentation)
    for owner in graph.documents:
        if owner.document.get("type") not in {"Catalog", "Collection"}:
            continue
        directory = owner.key.rpartition("/")[0]
        prefix = f"{directory}/" if directory else ""
        entries.extend(
            (
                DocumentationEntry(owner.key, f"{prefix}README.md", "describedby", "# Docs\n"),
                DocumentationEntry(owner.key, f"{prefix}AGENTS.md", "agents", "# Agents\n"),
            )
        )
    return CatalogGraph(graph.spec_version, graph.documents, tuple(entries))


def _root(extra: dict[str, object] | None = None) -> CatalogGraph:
    return (
        CatalogBuilder(id="demo", spec_version="0.3.0")
        .title("Demo")
        .description("Catalog")
        .extra_fields(extra or {})
        .build()
    )


def test_unicode_null_numbers_and_unknown_nested_fields_survive_planning() -> None:
    graph = _root(
        {
            "x-vendor": {
                "unicode": "Córdoba",
                "null": None,
                "integer": 1,
                "decimal": 1.5,
                "values": [True, 2, None],
            }
        }
    )

    document = json.loads(
        next(
            operation.content
            for operation in WritePlanner(CoreConfig(default_backend="native"))
            .plan(_complete(graph))
            .operations
            if operation.key == "catalog.json"
        )
    )

    assert document["x-vendor"] == graph.documents[0].document["x-vendor"]


def test_duplicate_authored_links_are_normalized_without_mutating_source() -> None:
    links = [
        {"rel": "describedby", "href": "README.md", "type": "text/markdown"},
        {"rel": "describedby", "href": "README.md", "type": "text/markdown"},
    ]
    graph = _root({"links": links})

    document = json.loads(
        next(
            operation.content
            for operation in WritePlanner(CoreConfig(default_backend="native"))
            .plan(_complete(graph))
            .operations
            if operation.key == "catalog.json"
        )
    )

    assert sum(link["rel"] == "describedby" for link in document["links"]) == 1
    assert graph.documents[0].document["links"] == links


def test_repeated_planning_of_large_tree_is_deterministic() -> None:
    editor = CatalogEditor(_root())
    for number in range(100):
        editor.add_document(
            CatalogGraph.from_dict(
                {
                    "spec_version": "0.3.0",
                    "documents": [
                        {
                            "key": f"collections/{number}/collection.json",
                            "parent_key": "catalog.json",
                            "document": {
                                "type": "Collection",
                                "stac_version": "1.1.0",
                                "id": f"collection-{number}",
                                "title": f"Collection {number}",
                                "description": "Data.",
                                "license": "CC-BY-4.0",
                                "extent": {},
                            },
                        }
                    ],
                }
            ).documents[0]
        )
    graph = editor.build()

    graph = _complete(graph)
    first = WritePlanner(CoreConfig(default_backend="native")).plan(graph)
    second = WritePlanner(CoreConfig(default_backend="native")).plan(graph)

    assert first == second
    assert len(first.operations) == 303


def test_serialization_failure_keeps_original_graph_unchanged() -> None:
    unsupported = object()
    graph = _root({"x-unsupported": unsupported})
    original_value = graph.documents[0].document["x-unsupported"]

    with pytest.raises(AuthoringError, match="serialize") as raised:
        WritePlanner(CoreConfig(default_backend="native")).plan(_complete(graph))

    assert raised.value.code == "WRITE_ERROR"
    assert graph.documents[0].document["x-unsupported"] is original_value


def test_mixed_profile_version_is_rejected_explicitly() -> None:
    graph = CatalogBuilder(id="old", spec_version="0.2.0").title("Old").description("Old").build()

    with pytest.raises(AuthoringError) as raised:
        WritePlanner(CoreConfig(default_backend="native")).plan(_complete(graph))

    assert raised.value.code == "UNSUPPORTED_SPEC_VERSION"


def test_planner_rejects_disconnected_and_cyclic_graphs() -> None:
    root = _root().documents[0]
    orphan = ManagedDocument("orphan/catalog.json", {**root.document, "id": "orphan"})
    with pytest.raises(AuthoringError) as disconnected:
        WritePlanner().plan(CatalogGraph("0.3.0", (root, orphan)))
    assert disconnected.value.code == "INVALID_REQUEST"

    a = ManagedDocument(
        "a/catalog.json", {**root.document, "id": "a"}, "b/catalog.json"
    )
    b = ManagedDocument(
        "b/catalog.json", {**root.document, "id": "b"}, "a/catalog.json"
    )
    with pytest.raises(AuthoringError) as cyclic:
        WritePlanner().plan(CatalogGraph("0.3.0", (root, a, b)))
    assert cyclic.value.code == "INVALID_REQUEST"


def test_planner_replaces_structural_links_and_preserves_opaque_links() -> None:
    graph = _root(
        {
            "links": [
                {"rel": "self", "href": "stale.json", "type": "text/plain"},
                {"rel": "root", "href": "stale-root.json"},
                {"rel": "alternate", "href": "https://example.test/catalog.json", "x": True},
            ]
        }
    )

    document = json.loads(
        next(
            operation.content
            for operation in WritePlanner(CoreConfig(default_backend="native"))
            .plan(_complete(graph))
            .operations
            if operation.key == "catalog.json"
        )
    )

    assert document["links"] == [
        {"href": "AGENTS.md", "rel": "agents", "type": "text/markdown"},
        {"href": "https://example.test/catalog.json", "rel": "alternate", "x": True},
        {"href": "README.md", "rel": "describedby", "type": "text/markdown"},
        {"href": "catalog.json", "rel": "root", "type": "application/json"},
        {"href": "catalog.json", "rel": "self", "type": "application/json"},
    ]
