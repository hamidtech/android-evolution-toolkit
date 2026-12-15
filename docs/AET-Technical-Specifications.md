# AET technical specifications

## Stack proposal

| Option | CLI and core | Dashboard | Maintenance trade-off |
| --- | --- | --- | --- |
| Python 3.11+ | `argparse`, typed ports, JSON Schema validator | Static HTML/TypeScript with a local API | One runtime for local orchestration and scripting. A local server and desktop distribution still need packaging decisions |
| TypeScript and Node.js | Shared types across CLI and browser | TypeScript with plain DOM or component framework | Easier shared UI tooling. Runtime validation remains necessary and native/Android tools still run as subprocesses |
| Kotlin and JVM | Typed contracts and mature Android ecosystem | Static frontend with a separate local server | Close fit for Android contributors, with larger runtime and build overhead for the framework-neutral core |
| Go | Single CLI/server executable | Embedded static assets | Straightforward distribution. Rich browser UI still adds its own toolchain and audit integrations need separate tooling |

Use Python for the foundation, standard-library CLI and filesystem APIs, and bounded dependencies on `jsonschema` and its `referencing` resolver. Both are MIT-licensed and the tested versions support Python 3.11+. The resolver bundles schema lookup locally without enabling egress. Use static HTML with small client-side scripts and the standard-library loopback HTTP server. Pillow provides bounded PNG decoding and comparison. The tested Pillow version is 13.0.0, licensed MIT-CMU. [Pillow releases and metadata](https://pypi.org/project/pillow/) Adopt dependencies after verifying purpose, license, maintenance, compatibility and outbound behavior. [Python argparse](https://docs.python.org/3.12/library/argparse.html) · [Python HTTP server](https://docs.python.org/3.12/library/http.server.html) · [JSON Schema 2020-12](https://json-schema.org/draft/2020-12/) · [jsonschema releases](https://pypi.org/project/jsonschema/#history) · [referencing releases](https://pypi.org/project/referencing/#history)

## Discovery and validation commands

| Command | Contract |
| --- | --- |
| `python -m aet discover ROOT` | Prints Discovery v1 JSON. Detects conventional Gradle settings/build filenames and an Android manifest under `src/<sourceSet>`. Records limited Java, Kotlin and XML Views path evidence |
| `python -m aet validate CONTRACT FILE` | Draft 2020-12 structural validation with bundled offline references. Prints the contract name and success result |

Exit `0` means a command produced a valid result, including `not_detected` or `inconclusive`. Exit `1` means input could not be read or failed validation. Exit `2` is CLI misuse. Data goes to stdout and diagnostics to stderr. Discovery reads directory metadata, ignores discovered symlinks and Windows reparse points, and skips common build/cache folders. Limits are 16 directory levels, 50,000 entries and 100 observations. Warnings expose truncated or inaccessible scans. The separate `inventory` command adds bounded source inspection and conventional Compose markers. Build evaluation and custom source-set discovery remain deferred.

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

The checked-in [JSON project example](../examples/project.json) is valid content for the proposed `project.yaml`. The current validator accepts JSON syntax only. The local registry creates the workspace, records canonical identities and prevents registered source or workspace overlap. Private workspace sync remains deferred.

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

## Dashboard boundary

Serve UI and API from one loopback origin. The CLI starts and stops the local process. The UI selects registered projects and displays runs, findings, evidence status and device coverage. The running dashboard exposes `GET /api/v1/projects`, `GET /api/v1/projects/{id}/runs` and HTML report routes. IDs resolve through the registry. The server validates loopback Host and rejects cross-site requests. It provides no command submission routes. Version API responses independently from schema revisions.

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

The JSON validator checks schema structure. Timestamps use ISO date-time strings with uppercase T and Z or an explicit numeric offset, and standard calendar seconds. Future semantic validation must enforce project membership, unique IDs by identifier, trace DAG and edge types, relative-path confinement, verified device fields, report arithmetic, source consistency and integrity of referenced artifacts.


## Runtime measurements and verification

The built-in measurements cover conventional Android project identification and XML `ImageButton` labels in the inspected sample. A declaration in source XML alone does not establish runtime behavior. Release readiness requires instrumented or reviewed evidence for the mandatory categories. Supply `aet audit PROJECT --measurements FILE` with JSON version `1.0`, a copy of `source` from a prior matching `run.json`, and a `measurements` array. Each entry has a `category`, numeric `score`, `method` and an `evidence` array of `file` and `sha256` pairs. Evidence must exist beside or beneath the bundle and match its digest. The operator is responsible for the measurement method and attestation. Reports retain the attestations and evidence references. Use `verify-run` to verify the recorded bundle.

The snapshot digest covers bounded source observations. It does not identify every byte in a dirty checkout. A release decision should use a reviewed clean Git commit. Interrupted runs leave hidden staging directories for local inspection. Explicit failures write a failed run record.
