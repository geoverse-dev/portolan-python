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


def _root() -> CatalogGraph:
    return (
        CatalogBuilder(id="demo", spec_version="0.3.0")
        .title("Demo")
        .description("Before")
        .extra_fields({"x-vendor": {"keep": True}})
        .build()
    )


def _collection(key: str = "roads/collection.json") -> ManagedDocument:
    return ManagedDocument(
        key,
        {
            "type": "Collection",
            "stac_version": "1.1.0",
            "id": "roads",
            "title": "Roads",
            "description": "Road data.",
            "license": "CC-BY-4.0",
            "extent": {
                "spatial": {"bbox": [[-59, -38, -58, -37]]},
                "temporal": {"interval": [[None, None]]},
            },
        },
        "catalog.json",
    )


def test_editor_is_copy_on_write_and_preserves_unknown_fields() -> None:
    original = _root()
    edited = CatalogEditor(original).set_field("catalog.json", "description", "After").build()

    assert original.documents[0].document["description"] == "Before"
    assert edited.documents[0].document["description"] == "After"
    assert edited.documents[0].document["x-vendor"] == {"keep": True}


def test_editor_adds_and_removes_documents_and_assets() -> None:
    with_collection = CatalogEditor(_root()).add_document(_collection()).build()
    with_asset = (
        CatalogEditor(with_collection)
        .set_asset("roads/collection.json", "data", {"href": "roads.parquet", "roles": ["data"]})
        .build()
    )
    without_asset = (
        CatalogEditor(with_asset).remove_asset("roads/collection.json", "data").build()
    )
    without_collection = (
        CatalogEditor(without_asset).remove_document("roads/collection.json").build()
    )

    assert with_asset.documents[1].document["assets"]["data"]["href"] == "roads.parquet"
    assert without_asset.documents[1].document["assets"] == {}
    assert [entry.key for entry in without_collection.documents] == ["catalog.json"]


def test_delta_deletes_only_explicit_prior_managed_metadata() -> None:
    plan = WritePlanner(CoreConfig(default_backend="native")).plan(
        _complete(_root()), prior_managed_keys=("catalog.json", "old/collection.json")
    )

    assert [(operation.kind, operation.key) for operation in plan.operations] == [
        ("put", "AGENTS.md"),
        ("put", "README.md"),
        ("put", "catalog.json"),
        ("delete", "old/collection.json"),
    ]


def test_unmanaged_files_are_never_inferred_as_deletions() -> None:
    plan = WritePlanner(CoreConfig(default_backend="native")).plan(
        _complete(_root()), prior_managed_keys=("catalog.json",)
    )

    assert all(operation.key != "notes.txt" for operation in plan.operations)


def test_export_prefix_changes_keys_but_not_relative_links() -> None:
    graph = CatalogEditor(_root()).add_document(_collection()).build()
    plan = WritePlanner(CoreConfig(default_backend="native")).plan(
        _complete(graph), key_prefix="exports/v2"
    )
    operations = {operation.key: operation for operation in plan.operations}

    assert set(operations) == {
        "exports/v2/AGENTS.md",
        "exports/v2/README.md",
        "exports/v2/catalog.json",
        "exports/v2/roads/AGENTS.md",
        "exports/v2/roads/README.md",
        "exports/v2/roads/collection.json",
    }
    root = json.loads(operations["exports/v2/catalog.json"].content)
    assert next(link for link in root["links"] if link["rel"] == "child")["href"] == (
        "roads/collection.json"
    )


def test_repeated_planning_is_stable_and_side_effect_free() -> None:
    graph = CatalogEditor(_root()).add_document(_collection()).build()

    graph = _complete(graph)
    assert WritePlanner(CoreConfig(default_backend="native")).plan(graph) == WritePlanner(
        CoreConfig(default_backend="native")
    ).plan(graph)


def test_editor_adds_replaces_and_removes_documentation_copy_on_write() -> None:
    original = _root()
    first = DocumentationEntry("catalog.json", "README.md", "describedby", "# First\n")
    replacement = DocumentationEntry("catalog.json", "README.md", "describedby", "# Second\n")

    added = CatalogEditor(original).set_documentation(first).build()
    replaced = CatalogEditor(added).set_documentation(replacement).build()
    removed = CatalogEditor(replaced).remove_documentation("README.md").build()

    assert original.documentation == ()
    assert added.documentation == (first,)
    assert replaced.documentation == (replacement,)
    assert removed.documentation == ()


def test_editor_rejects_documentation_with_missing_owner() -> None:
    entry = DocumentationEntry("missing.json", "README.md", "describedby", "# Demo\n")

    with pytest.raises(AuthoringError, match="owner") as raised:
        CatalogEditor(_root()).set_documentation(entry)

    assert raised.value.code == "MISSING_REQUIRED_METADATA"


def test_item_link_uses_geojson_media_type_and_explicit_title() -> None:
    item = ManagedDocument(
        "roads/road-1.json",
        {
            "type": "Feature",
            "stac_version": "1.1.0",
            "id": "road-1",
            "collection": "roads",
            "geometry": None,
            "bbox": None,
            "properties": {},
        },
        "roads/collection.json",
        "item",
        "Road segment 1",
    )
    graph = CatalogEditor(_root()).add_document(_collection()).add_document(item).build()

    operations = {
        operation.key: operation
        for operation in WritePlanner(CoreConfig(default_backend="native"))
        .plan(_complete(graph))
        .operations
    }
    collection = json.loads(operations["roads/collection.json"].content)
    link = next(link for link in collection["links"] if link["rel"] == "item")

    assert link == {
        "href": "road-1.json",
        "rel": "item",
        "title": "Road segment 1",
        "type": "application/geo+json",
    }
