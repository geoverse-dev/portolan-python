from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from portolan import AuthoringError, Catalog, CatalogGraph, CoreConfig, WritePlanner


def _documented_graph() -> CatalogGraph:
    return CatalogGraph.from_dict(
        {
            "spec_version": "0.3.0",
            "documents": [
                {
                    "key": "catalog.json",
                    "document": {
                        "type": "Catalog",
                        "stac_version": "1.1.0",
                        "id": "demo",
                        "title": "Demo",
                        "description": "A catalog.",
                        "x-owner": {"name": "sdk"},
                    },
                }
            ],
            "documentation": [
                {
                    "owner_key": "catalog.json",
                    "key": "README.md",
                    "rel": "describedby",
                    "content": "# Demo\n",
                },
                {
                    "owner_key": "catalog.json",
                    "key": "AGENTS.md",
                    "rel": "agents",
                    "content": "# Agents\n",
                },
            ],
        }
    )


@pytest.mark.integration
def test_upstream_writer_is_really_invoked_and_returns_sdk_models(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    writer = pytest.importorskip("portolan_core.writer")
    original = writer.plan_catalog
    calls: list[dict[str, Any]] = []

    def recording_plan(*args: Any, **kwargs: Any) -> Any:
        calls.append(kwargs)
        return original(*args, **kwargs)

    monkeypatch.setattr(writer, "plan_catalog", recording_plan)
    planner = WritePlanner(CoreConfig(default_backend="upstream"))

    plan = planner.plan(_documented_graph())

    assert len(calls) == 1
    assert calls[0]["spec_version"] == "v0.3.0"
    assert planner.last_diagnostic is not None
    assert planner.last_diagnostic.resolved_backend == "upstream"
    by_key = {operation.key: operation for operation in plan.operations}
    assert set(by_key) == {"AGENTS.md", "README.md", "catalog.json"}
    assert json.loads(by_key["catalog.json"].content)["x-owner"] == {"name": "sdk"}


@pytest.mark.integration
def test_native_and_upstream_preserve_the_same_canonical_metadata() -> None:
    pytest.importorskip("portolan_core.writer")
    graph = _documented_graph()

    native = WritePlanner().plan(graph)
    upstream = WritePlanner(CoreConfig(default_backend="upstream")).plan(graph)

    native_doc = json.loads(
        next(op.content for op in native.operations if op.key == "catalog.json")
    )
    upstream_doc = json.loads(
        next(op.content for op in upstream.operations if op.key == "catalog.json")
    )
    for field in ("type", "stac_version", "id", "title", "description", "x-owner"):
        assert upstream_doc[field] == native_doc[field]


@pytest.mark.integration
def test_upstream_plan_round_trips_through_the_native_reader(tmp_path: Path) -> None:
    pytest.importorskip("portolan_core.writer")
    plan = WritePlanner(CoreConfig(default_backend="upstream")).plan(_documented_graph())
    for operation in plan.operations:
        target = tmp_path / operation.key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(operation.content)

    catalog = Catalog.open(tmp_path)

    assert catalog.id == "demo"
    assert catalog.data["x-owner"] == {"name": "sdk"}


@pytest.mark.integration
def test_one_planner_can_switch_native_to_upstream_and_back() -> None:
    pytest.importorskip("portolan_core.writer")
    planner = WritePlanner()

    planner.plan(_documented_graph(), backend="native")
    first = planner.last_diagnostic
    planner.plan(_documented_graph(), backend="upstream")
    second = planner.last_diagnostic
    planner.plan(_documented_graph(), backend="native")
    third = planner.last_diagnostic

    assert first is not None and first.resolved_backend == "native"
    assert second is not None and second.resolved_backend == "upstream"
    assert third is not None and third.resolved_backend == "native"


@pytest.mark.integration
def test_publication_preflight_rejects_missing_sidecars_before_backend_execution() -> None:
    pytest.importorskip("portolan_core.writer")
    graph_without_required_upstream_docs = CatalogGraph(
        "0.3.0", _documented_graph().documents
    )

    with pytest.raises(AuthoringError) as raised:
        WritePlanner(
            CoreConfig(
                default_backend="upstream",
                on_unsupported="native",
                on_unavailable="native",
            )
        ).plan(graph_without_required_upstream_docs)

    assert raised.value.code == "MISSING_REQUIRED_METADATA"

