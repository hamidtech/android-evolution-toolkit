# AET technical specifications

## Stack proposal

| Option | CLI and core | Dashboard | Maintenance trade-off |
| --- | --- | --- | --- |
| Python 3.11+ | `argparse`, typed ports, JSON Schema validator | Static HTML/TypeScript with a local API | One runtime for local orchestration and scripting. A local server and desktop distribution still need packaging decisions |
| TypeScript and Node.js | Shared types across CLI and browser | TypeScript with plain DOM or component framework | Easier shared UI tooling. Runtime validation remains necessary and native/Android tools still run as subprocesses |
| Kotlin and JVM | Typed contracts and mature Android ecosystem | Static frontend with a separate local server | Close fit for Android contributors, with larger runtime and build overhead for the framework-neutral core |
| Go | Single CLI/server executable | Embedded static assets | Straightforward distribution. Rich browser UI still adds its own toolchain and audit integrations need separate tooling |

Use Python for the foundation, standard-library CLI and filesystem APIs, and bounded dependencies on `jsonschema` and its `referencing` resolver. Both are MIT-licensed and the tested versions support Python 3.11+. The resolver bundles schema lookup locally without enabling egress. Propose static HTML first for reports and approve the dashboard server and UI stack after API requirements stabilize. Standard-library `http.server` is suitable for local development only, as described in the Python documentation. Adopt dependencies after verifying purpose, license, maintenance, compatibility and outbound behavior. [Python argparse](https://docs.python.org/3.12/library/argparse.html) · [Python HTTP server](https://docs.python.org/3.12/library/http.server.html) · [JSON Schema 2020-12](https://json-schema.org/draft/2020-12/) · [jsonschema releases](https://pypi.org/project/jsonschema/#history) · [referencing releases](https://pypi.org/project/referencing/#history)

## Implemented commands

| Command | Contract |
| --- | --- |
| `python -m aet discover ROOT` | Prints Discovery v1 JSON. Detects conventional Gradle settings/build filenames and an Android manifest under `src/<sourceSet>`. Records limited Java, Kotlin and XML Views path evidence |
| `python -m aet validate CONTRACT FILE` | Draft 2020-12 structural validation with bundled offline references. Prints the contract name and success result |

Exit `0` means a command produced a valid result, including `not_detected` or `inconclusive`. Exit `1` means input could not be read or failed validation. Exit `2` is CLI misuse. Data goes to stdout and diagnostics to stderr. Discovery reads directory metadata, ignores discovered symlinks and Windows reparse points, and skips common build/cache folders. Limits are 16 directory levels, 50,000 entries and 100 observations. Warnings expose truncated or inaccessible scans. Build evaluation, custom source sets, framework parity inference, Compose classification and project mutation are planned capabilities.

## Workspace and execution model

A registry entry has an immutable project ID and separately configured absolute source and workspace paths. Resolve both paths and reject equal or nested roots involving the AET checkout, the source checkout and any other registered workspace. Reject symlink or junction escapes on path use. Directory roots shared as parents may host separate projects. Private workspace Git is opt-in and must verify destination visibility before any push. Keep source bodies and sensitive evidence local by default even when workspaces use Git.

```text
workspace/<project-id>/
  project.yaml         # JSON syntax within YAML, corresponding to the project schema
  project-profile/     architecture/        specifications/
  web-twin/            design-system/       scenarios/
  device-matrix/       tests/               audits/
  benchmarks/          evidence/            reports/
  backlog/             decisions/           history/
```

The checked-in [JSON project example](../examples/project.json) is valid content for the proposed `project.yaml`. The current validator accepts JSON syntax only. A registry scanner, workspace creation and persistence remain planned.

```mermaid
stateDiagram-v2
    [*] --> Queued
    Queued --> Running
    Queued --> Canceled
    Running --> Succeeded
    Running --> Partial
    Running --> Failed
    Running --> Canceled
    Running --> Interrupted
```

The workspace owns append-only run IDs and emits events against an immutable config snapshot. Write staged artifacts beneath the workspace on the same filesystem, validate and hash, then atomically promote the run manifest. Single writer per project for registry, index and Git operations. Use unique run directories for concurrent independent readers. Recover unfinished runs as interrupted and preserve diagnostics. Store commit plus clean/dirty/not-Git status. A dirty or non-Git run needs a captured content manifest digest to claim reproducibility. Record tool versions, configuration digest and elapsed time. Record costs when a provider supplies usage. Independently reproducible report generation reads the referenced artifact bytes and metric policy revision.

## Proposed dashboard boundary

Serve UI and API from one loopback origin. The CLI starts and stops the local process. The UI selects registered projects and displays runs, findings, evidence status and device coverage. First deliver static interactive reports and read-only routes `GET /v1/projects`, `GET /v1/projects/{id}/runs` and `GET /v1/runs/{id}/report`. Resolve IDs at the core boundary. Implement authenticated command submissions only after grants, origin checks, cancellation and request validation are in place. Version API responses independently from schema revisions.

## JSON contracts

Schemas in [aet/schemas](../aet/schemas/) use stable URI identifiers for local resolution. Those identifiers are names. The validator resolves bundled references without fetching remote documents. Major changes require a new schema major and an explicit migration or supported-reader policy. Artifact envelopes use `schema_version: "1.0"` today.

| Contract | Purpose |
| --- | --- |
| project, discovery | Workspace registration settings and relative inspection evidence |
| device-profile, device-registry | Device metadata, provenance and profile collections |
| scenario | Linked deterministic test intent and fixture reference |
| finding, audit-report | Evidence-bearing findings, metrics, coverage and optional health score |
| benchmark-observation | Dated claim classification and provenance |
| trace-graph | Stable node and typed edge records |
| run-record | Source, tools, config digest, state, errors and referenced artifacts |

Structural validation is implemented. Timestamps use ISO date-time strings with uppercase T and Z or an explicit numeric offset, and standard calendar seconds. Future semantic validation must enforce project membership, unique IDs by identifier, trace DAG and edge types, relative-path confinement, verified device fields, report arithmetic, source consistency and integrity of referenced artifacts.
