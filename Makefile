.PHONY: help setup test coverage lint typecheck check check-native check-upstream check-conformance check-conformance-read check-conformance-resource-resolution check-conformance-compatibility check-conformance-write check-conformance-traversal-resilience check-conformance-all build clean

UV ?= uv
ADAPTER_PYTHON ?= $(UV) run python
CONFORMANCE_REPOSITORY ?= https://github.com/geoverse-dev/portolan-conformance.git
CONFORMANCE_VERSION ?= v0.8.0
CONFORMANCE ?= uvx --from 'git+$(CONFORMANCE_REPOSITORY)@$(CONFORMANCE_VERSION)' portolan-conformance
CONFORMANCE_REPORT ?= read-profile-report.json
CONFORMANCE_RESOURCE_REPORT ?= resource-resolution-profile-report.json
CONFORMANCE_COMPATIBILITY_REPORT ?= compatibility-profile-report.json
CONFORMANCE_WRITE_REPORT ?= write-profile-report.json
CONFORMANCE_TRAVERSAL_REPORT ?= traversal-resilience-profile-report.json

help:
	@printf '%s\n' 'Targets: setup test coverage lint typecheck check check-native check-upstream check-conformance check-conformance-read check-conformance-write check-conformance-all build clean'

setup:
	$(UV) sync --extra dev

test:
	$(UV) run --extra dev pytest

coverage:
	$(UV) run --extra dev pytest --cov=portolan --cov-report=term-missing

lint:
	$(UV) run --extra dev ruff check .

typecheck:
	$(UV) run --extra dev mypy

check: lint typecheck test

check-native:
	$(UV) run --isolated --python 3.10 --extra dev pytest --no-cov

check-upstream:
	$(UV) run --isolated --python 3.12 --extra dev pytest --no-cov tests/test_core_routing.py tests/test_upstream_integration.py
	$(UV) run --isolated --python 3.12 --extra dev mypy
	$(UV) run --isolated --python 3.12 --extra dev ruff check .

check-conformance: check-conformance-all

check-conformance-all: check-conformance-read check-conformance-resource-resolution check-conformance-compatibility check-conformance-write check-conformance-traversal-resilience

check-conformance-read:
	$(CONFORMANCE) run \
		--profile read \
		--adapter '$(ADAPTER_PYTHON) $(CURDIR)/tests/conformance_adapter.py' \
		--report '$(CONFORMANCE_REPORT)'

check-conformance-resource-resolution:
	$(CONFORMANCE) run \
		--profile resource-resolution \
		--adapter '$(ADAPTER_PYTHON) $(CURDIR)/tests/conformance_adapter.py' \
		--report '$(CONFORMANCE_RESOURCE_REPORT)'

check-conformance-compatibility:
	$(CONFORMANCE) run \
		--profile compatibility \
		--adapter '$(ADAPTER_PYTHON) $(CURDIR)/tests/conformance_adapter.py' \
		--report '$(CONFORMANCE_COMPATIBILITY_REPORT)'

check-conformance-write:
	$(CONFORMANCE) run \
		--profile write \
		--adapter '$(ADAPTER_PYTHON) $(CURDIR)/tests/conformance_adapter.py' \
		--report '$(CONFORMANCE_WRITE_REPORT)'

check-conformance-traversal-resilience:
	$(CONFORMANCE) run \
		--profile traversal-resilience \
		--adapter '$(ADAPTER_PYTHON) $(CURDIR)/tests/conformance_adapter.py' \
		--report '$(CONFORMANCE_TRAVERSAL_REPORT)'

build:
	$(UV) build

clean:
	rm -rf dist build *.egg-info .pytest_cache .ruff_cache .mypy_cache htmlcov
