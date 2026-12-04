# Development

The project uses `uv` for dependency management and build isolation.

## Setup

```bash
make setup
```

This installs runtime and development dependencies from `pyproject.toml`.

## Test and check

```bash
make test
make lint
make typecheck
make check
```

`make check` runs lint, type checking, and the test suite. The test command also
enforces the configured coverage floor.

`make check-native` creates an isolated Python 3.10 environment without Portolan Core.
It runs the complete SDK suite through the automatic native route. The main
`make check` target enforces the shared 85 percent coverage gate because the
Python 3.10 environment cannot execute the upstream adapter.

`make check-upstream` uses Python 3.12 and the exact conditional dependency.
It runs routing, differential, and real delegation tests.

## Build

```bash
make build
```

The build target creates source and wheel distributions in `dist/`.

## Clean local artifacts

```bash
make clean
```

This removes local build, cache, and coverage directories. It does not remove
source files or the virtual environment.
