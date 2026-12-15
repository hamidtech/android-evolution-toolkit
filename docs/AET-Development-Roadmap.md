# AET development roadmap

| Stage | Scope | Exit gate |
| --- | --- | --- |
| Foundation | Architecture and contracts, fixtures, CLI discovery and offline schema validation | All ten documents and schemas reviewed, read-only synthetic tests pass, draft PR links the bootstrap Issue |
| MVP 1 | Local registry, source identification, workspace isolation, lifecycle and Native Android inventory | Two fixtures register independently. Java, Kotlin, Compose and XML observations are traceable. Runs can be reopened by ID |
| MVP 2 | Device profile import/export, ADB inventory, evidence-bearing accessibility and compatibility checks, report generation | A fixture registry validates, an authorized device can be inventoried, and partial checks produce honest coverage and Markdown/JSON/HTML reports |
| MVP 3 | Read-only dashboard and GitHub Issue/branch/commit/draft PR workflow | CLI and dashboard agree on runs, outbound tests prove grant enforcement, retry tests prove Issue deduplication, and an isolated fixture branch maps to verified implementation |
| v1 expansion | Web Twin, scenario execution, visual regression, parity, performance/security/privacy audits, benchmarks, release-readiness and history | Native/twin cross-checks and release gates work against reviewed specs and evidence. Shipping remains an approved manual step |
| Later | Flutter/React Native adapters, provider and multi-agent orchestration | Adapter conformance succeeds and grant, cancellation, data-separation and budget tests pass |

Before implementing an actionable item, create or reuse its GitHub Issue. Each stage can advance through multiple Issues. The foundation belongs to [Issue #1](https://github.com/hamidtech/android-evolution-toolkit/issues/1).

## Decisions for human review

| Decision | Proposed starting point | Impact |
| --- | --- | --- |
| OSS license | Select Apache-2.0 or MIT before public release | Contribution terms, reuse and patent terms |
| Desktop support and packaging | Windows first alongside Linux integration tests. Confirm macOS and executable packaging before release | Tool discovery, filesystem behavior and maintenance matrix |
| Dashboard stack | Static HTML and minimal TypeScript. Select loopback API server and runtime packaging after MVP 1 | Dependency footprint and local security model |
| Persistence and migration | JSON files for canonical data initially. Add SQLite if indexing or concurrency warrants it | Recovery and upgrade strategy |
| Representative device baseline | Review test dimensions, available hardware and sourced candidate profiles before declaring baseline | Coverage, cost and reproducibility |
| MVP launch audit gates | Approve measured metrics, severity thresholds and minimum coverage against representative baseline runs | Comparability and release decisions |
| Native/Web Twin pilot | Start with a synthetic app and approve a real pilot checkout and behavior scope afterward | Data consent and evidence fidelity |
| GitHub authentication | Evaluate GitHub CLI versus a narrowly scoped GitHub App and agree on write authorities | Credential storage, permission management and automation |
| External providers | Start disabled. Require explicit data classes, provider budget and retention review before enabling | Privacy, cost and incident response |

Implementation choices in the scaffold are Python, conventional read-only Android markers, strict JSON example settings and offline Draft 2020-12 validation. The repository's default branch is `main`. GitHub required a seed README commit to create the first feature branch from the empty repository. Repository-wide Actions settings were outside the connector's supported read path. No license or deployment config is included in the foundation.
