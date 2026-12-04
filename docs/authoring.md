# Author catalogs in memory

The authoring API builds Portolan 0.3.0 metadata without a storage destination.
It returns a deterministic `WritePlan`; your application decides how to store it.

```python
from portolan import CatalogBuilder, WritePlanner

graph = (
    CatalogBuilder(id="nepal", spec_version="0.3.0")
    .title("Nepal data")
    .description("Climate and geographic data.")
    .build()
)

plan = WritePlanner().plan(graph)
for operation in plan.operations:
    print(operation.kind, operation.key, operation.content)
```

`CatalogGraph.from_dict()` imports an existing STAC dictionary graph.
It preserves unknown document fields and existing asset references.
The planner adds required structural links and the pinned Portolan 0.3.0 schema URI.
It adds the root catalog's `root` link and titles generated `child` and `item` links.
Generated `item` links use `application/geo+json`.
Set `ManagedDocument.link_title` when an item has no `properties.title`.

New graph plans contain PUT operations only.
`CatalogEditor` applies copy-on-write field, document, asset, and documentation changes.
Use `set_documentation()` and `remove_documentation()` for files such as
`README.md` and `AGENTS.md`.
When the caller supplies `prior_managed_keys`, the planner can add DELETE operations
for metadata that the caller explicitly identifies as previously managed.
It never infers deletions by scanning storage and never deletes asset data implicitly.

Plans never open a filesystem path, contact object storage, or inspect asset bytes.
The caller must supply README and AGENTS content when those files belong in the plan.

Planner preflight checks required metadata, managed paths, and graph ownership.
These checks protect plan construction but do not prove normative conformance.
Use `rashid` after materialization to validate the complete catalog and its assets.

Storage sinks and automatic storage reconciliation remain outside the SDK.

## Select a core backend

Python 3.11 and newer use Portolan Core 0.10.0 for writing by default.
Python 3.10 uses Portolan Python Core because upstream does not support that runtime.
Reading and every uncovered capability remain native on all Python versions.

Select Portolan Core 0.10.0 for one planner instance:

```python
from portolan import CoreConfig, WritePlanner

planner = WritePlanner(CoreConfig(default_backend="upstream"))
plan = planner.plan(graph)
print(planner.last_diagnostic)
```

Select it for one operation without changing the instance default:

```python
planner = WritePlanner()
plan = planner.plan(graph, backend="upstream")
```

Use a capability override for a mixed configuration:

```python
from portolan import CoreCapability, CoreConfig, WritePlanner

config = CoreConfig(
    default_backend="native",
    overrides={CoreCapability.WRITER_PLAN: "upstream"},
)
planner = WritePlanner(config)
```

Every writer requires `README.md` and `AGENTS.md` for each catalog and collection.
This implements the deterministic SDK portion of Portolan 0.3.0 publication requirements.
The SDK raises an authoring error before routing when the graph is incomplete.
It never retries that write through the native backend.

Set `on_unavailable="native"` only when a missing or mismatched optional package may use native.
This policy applies before writer execution.
It does not catch invalid input or runtime failures.

See the [core compatibility matrix](CORE_COMPATIBILITY_MATRIX.md) for coverage and limits.

The [custom sink example](../examples/custom_sink.py) applies a plan through
application-owned `put` and `delete` methods. The example uses memory and adds no dependency.
