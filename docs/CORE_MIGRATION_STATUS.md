# Core integration status

## Current state

All implementation phases in the dual-core specification have an implemented gate.
The upstream coverage remains intentionally narrow.

| Phase | Result | Evidence |
|---|---|---|
| 0. Discovery | Complete | Baseline, package metadata, source review, and compatibility matrix |
| 1. Core router | Complete | Immutable configuration, runtime-aware defaults, diagnostics, and isolation tests |
| 2. Writer pilot | Complete | Real call to `portolan_core.writer.plan_catalog` and SDK plan translation |
| 3. Coverage review | Complete for 0.10.0 | Other public SDK capabilities have no verified upstream API |
| 4. Verification | Complete for applicable coverage | Native full profiles and focused upstream and hybrid tests |
| 5. Release readiness | Complete for 1.0.0rc6 | Documentation, conditional dependency, CI matrix, and clean builds |

## Architectural decisions

- Keep all reading and uncovered public operations native.
- Keep SDK models at the integration boundary.
- Route only `writer.plan` to Portolan Core 0.10.0.
- Use upstream writing automatically on Python 3.11 and newer.
- Use native writing automatically on Python 3.10.
- Apply one strict publication preflight before either writer.
- Separate unavailable and unsupported policy choices.
- Never replay an upstream runtime failure with another writer.
- Do not add an application-global mutable default.

## Upstream evidence

The inspected wheel is `portolan-core==0.10.0` for Python 3.11 and newer.
It depends on `obstore`, `PyYAML`, and `rashid-core`.
Its distribution and this SDK use Apache-2.0.
The verified source symbol is `portolan_core.writer.plan_catalog`.
The candidate source revision is `fc5df848fd712a02ac7036fa24d2c668b6d33824`.

## Limitations

- Portolan Core 0.10.0 provides no supported reader API.
- Both writers require catalog and collection sidecars.
- The adapter normalizes upstream JSON into the stable SDK representation.
- Both writers implement Write Profile v1.3.
- Reading remains tolerant and native.
- No benchmark threshold exists. The pilot adds translation and dynamic import overhead only when selected.

## Performance observation

A local 200-plan sample used one root catalog with both required sidecars.
The native route averaged 0.306 ms per plan with 3.8 KiB peak traced memory.
The upstream route averaged 1.473 ms per plan with 161.9 KiB peak traced memory.
These figures describe one development machine and are not release thresholds.

## Verification commands

Run native checks in an isolated Python 3.10 environment:

```bash
make check-native
make check-conformance-all
```

Run the real upstream pilot and routing tests:

```bash
make check-upstream
```

Build both package variants:

```bash
make build
```

The release process publishes this implementation as Portolan Python 1.0.0rc6.

## Recorded results

The baseline at `b9d32b2f2f3d503e7a557d11898c7fe4da210b73` had 83 passing tests.
The final native isolation run had 90 passes and six expected upstream skips.
The combined development run had 97 passes with both backends installed.
The focused Python 3.12 upstream run had 13 passes.
Combined coverage was 87.58 percent, above the required 85 percent floor.

Conformance v0.8.0 includes Write Profile v1.3:

- Read Profile: 31 of 31.
- Resource Resolution Profile: 12 of 12.
- Compatibility Profile: 6 of 6.
- Write Profile: 56 of 56 through the automatic upstream route.
- Traversal Resilience Profile: 10 of 10.

Write Profile v1.3 covers the deterministic publication structure.
Rashid remains responsible for normative validation after materialization.

