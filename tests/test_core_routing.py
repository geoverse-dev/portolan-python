from __future__ import annotations

import importlib.metadata
import json
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from portolan import (
    CatalogBuilder,
    CoreCapability,
    CoreConfig,
    CoreConfigurationError,
    CoreUnavailableError,
    WritePlanner,
)
from portolan.authoring import DocumentationEntry


def _graph() -> Any:
    graph = (
        CatalogBuilder(id="demo", spec_version="0.3.0")
        .title("Demo")
        .description("A catalog.")
        .extra_fields({"x-owner": "sdk"})
        .build()
    )
    return type(graph)(
        graph.spec_version,
        graph.documents,
        (
            DocumentationEntry("catalog.json", "README.md", "describedby", "# Demo\n"),
            DocumentationEntry("catalog.json", "AGENTS.md", "agents", "# Agents\n"),
        ),
    )


def test_explicit_native_does_not_import_portolan_core() -> None:
    before = {name for name in sys.modules if name.startswith("portolan_core")}

    planner = WritePlanner(CoreConfig(default_backend="native"))
    plan = planner.plan(_graph())

    assert {name for name in sys.modules if name.startswith("portolan_core")} == before
    catalog = next(operation for operation in plan.operations if operation.key == "catalog.json")
    assert json.loads(catalog.content)["x-owner"] == "sdk"
    assert planner.last_diagnostic is not None
    assert planner.last_diagnostic.resolved_backend == "native"


def test_automatic_writer_follows_the_python_runtime() -> None:
    planner = WritePlanner()

    planner.plan(_graph())

    assert planner.last_diagnostic is not None
    assert planner.last_diagnostic.requested_backend == "automatic"
    expected = "upstream" if sys.version_info >= (3, 11) else "native"
    assert planner.last_diagnostic.resolved_backend == expected


def test_config_is_immutable_and_validates_backend_and_capability() -> None:
    source: dict[str | CoreCapability, str] = {CoreCapability.WRITER_PLAN: "upstream"}
    config = CoreConfig(overrides=source)
    source[CoreCapability.WRITER_PLAN] = "native"

    assert config.backend_for(CoreCapability.WRITER_PLAN) == "upstream"
    with pytest.raises(TypeError):
        config.overrides[CoreCapability.WRITER_PLAN.value] = "native"  # type: ignore[index]
    with pytest.raises(CoreConfigurationError, match="unknown core backend"):
        CoreConfig(default_backend="other")
    with pytest.raises(CoreConfigurationError, match="unknown core capability"):
        CoreConfig(overrides={"reader": "native"})


def test_operation_override_has_precedence_and_instances_are_independent() -> None:
    native = WritePlanner(CoreConfig(default_backend="native"))
    configured_upstream = WritePlanner(
        CoreConfig(default_backend="upstream", on_unavailable="native")
    )

    native.plan(_graph())
    configured_upstream.plan(_graph(), backend="native")

    assert native.last_diagnostic is not None
    assert configured_upstream.last_diagnostic is not None
    assert native.last_diagnostic.requested_backend == "native"
    assert configured_upstream.last_diagnostic.requested_backend == "native"


def test_missing_upstream_is_actionable_and_can_fallback_only_when_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_version = importlib.metadata.version

    def missing(name: str) -> str:
        if name == "portolan-core":
            raise importlib.metadata.PackageNotFoundError(name)
        return real_version(name)

    monkeypatch.setattr(importlib.metadata, "version", missing)

    with pytest.raises(CoreUnavailableError, match=r"install portolan-python\[upstream\]"):
        WritePlanner(CoreConfig(default_backend="upstream")).plan(_graph())

    planner = WritePlanner(
        CoreConfig(default_backend="upstream", on_unavailable="native")
    )
    assert planner.plan(_graph()).operations
    assert planner.last_diagnostic is not None
    assert planner.last_diagnostic.resolved_backend == "native"
    assert "unavailable" in planner.last_diagnostic.reason


def test_mismatched_upstream_version_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(importlib.metadata, "version", lambda _name: "0.11.0")

    with pytest.raises(CoreUnavailableError, match="0.10.0 is required"):
        WritePlanner(CoreConfig(default_backend="upstream")).plan(_graph())


def test_upstream_adapter_translates_inputs_and_outputs_without_leaking_types(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    graph = _graph()
    graph = type(graph)(
        graph.spec_version,
        graph.documents,
        (
            DocumentationEntry("catalog.json", "README.md", "describedby", "# Demo\n"),
            DocumentationEntry("catalog.json", "AGENTS.md", "agents", "# Agents\n"),
        ),
    )
    calls: list[tuple[object, object, dict[str, object]]] = []

    def plan_catalog(documents: object, documentation: object, **kwargs: object) -> object:
        calls.append((documents, documentation, kwargs))
        return SimpleNamespace(
            operations=(
                SimpleNamespace(key="catalog.json", content=b"{}\n"),
                SimpleNamespace(key="old.json"),
            )
        )

    monkeypatch.setattr(importlib.metadata, "version", lambda _name: "0.10.0")
    monkeypatch.setattr(
        "importlib.import_module", lambda _name: SimpleNamespace(plan_catalog=plan_catalog)
    )

    plan = WritePlanner(CoreConfig(default_backend="upstream")).plan(graph)

    assert [operation.kind for operation in plan.operations] == ["put", "delete"]
    assert calls[0][2]["spec_version"] == "v0.3.0"
    assert calls[0][1] == {"README.md": "# Demo\n", "AGENTS.md": "# Agents\n"}


def test_broken_upstream_import_does_not_affect_native(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(importlib.metadata, "version", lambda _name: "0.10.0")

    def broken(_name: str) -> object:
        raise RuntimeError("broken package")

    monkeypatch.setattr("importlib.import_module", broken)

    with pytest.raises(CoreUnavailableError, match="could not be imported"):
        WritePlanner(CoreConfig(default_backend="upstream")).plan(_graph())
    assert WritePlanner().plan(_graph()).operations

