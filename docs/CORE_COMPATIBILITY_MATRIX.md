# Core compatibility matrix

Portolan Python Core is the permanent `native` backend.
The `upstream` writer uses `portolan-core==0.10.0` by default on Python 3.11 or newer.
Python 3.10 resolves every capability to native.

The table records verified behavior. An upstream module name does not imply support.

| SDK operation | Native entry | Upstream symbol and source | Stability | Semantics and I/O | Capability | Status | Routing and fallback | Tests |
|---|---|---|---|---|---|---|---|---|
| Plan catalog writes | `WritePlanner.plan` | `portolan_core.writer.plan_catalog` | Public writer API in 0.10.0 | Pure, storage-independent plan | `writer.plan` | Verified | Automatic on Python 3.11+. Native on 3.10. No runtime replay. | Write Profile v1.3 and integration tests |
| Build and edit graphs | `CatalogBuilder`, `CatalogEditor`, `CatalogGraph` | No verified equivalent | Not applicable | SDK-owned in-memory models | authoring | Unsupported | Native only | Authoring unit tests |
| Serialize one document | `serialize_document` | Private JSON encoding inside `writer.py` | Private | Native output is compact and sorted. Upstream output differs. | serialization | Incompatible | Native only | Authoring unit tests |
| Open metadata | `open_document`, `Catalog.open` | No supported upstream reader | Not available | Local and HTTP reads | reader | Unsupported | Native only | Read Profile and catalog tests |
| Navigate links and items | `Catalog`, `Collection`, `Item` | No supported upstream reader | Not available | Lazy SDK-owned navigation | traversal | Unsupported | Native only | Read and Traversal Profiles |
| Resolve HREFs and assets | `Link`, `Asset` | No supported upstream reader | Not available | Preserves original and resolved HREFs | resource resolution | Unsupported | Native only | Resource Resolution Profile |
| Validate metadata | `Validator` | `rashid_core` is transitive upstream internals | Not an upstream SDK API | Strict and relaxed SDK validation | validation | Unverified | Native only | Compatibility Profile and unit tests |
| Read registry exports | `load_registry_entries`, `download_registry_catalog` | No verified equivalent | Not available | HTTP and local snapshot operations | registry | Unsupported | Native only | Registry unit tests |
| Models and bounding boxes | SDK document wrappers | `portolan_core.models`, `portolan_core.bbox` | Not exported as supported API | Types and validation differ | models | Unverified | Native only | Native API tests |
| Checksums, queries, versions | No matching public SDK operation | Internal upstream modules | Internal | No existing API to route | none | Out of scope | No route | Not applicable |

## Verified writer slice

The adapter accepts an SDK `CatalogGraph` and returns an SDK `WritePlan`.
It calls the upstream planner once and translates every operation.
No upstream model or exception becomes a public domain model.

Both writers require `README.md` and `AGENTS.md` beside each catalog and collection.
The shared preflight also requires their normative relations, media type, and README title.
An incomplete graph raises `AuthoringError` before backend execution.

The upstream planner also uses `v0.3.0` for its profile argument.
The SDK continues to expose `0.3.0` in `CatalogGraph` and `WritePlan`.

## Runtime support

The base package supports Python 3.10 and newer.
It installs Portolan Core conditionally on Python 3.11 and newer.
The automatic writer is upstream on those runtimes and native on Python 3.10.

