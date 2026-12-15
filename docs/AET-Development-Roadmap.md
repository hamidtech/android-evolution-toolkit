# AET development roadmap

| Stage | Scope | Exit gate |
| --- | --- | --- |
| Foundation | Architecture and contracts, fixtures, CLI discovery and offline schema validation | All ten documents and schemas reviewed, read-only synthetic tests pass, draft PR links the bootstrap Issue |
| MVP 1 | Local registry, source identification, workspace isolation, lifecycle and Native Android inventory | Two fixtures register independently. Java, Kotlin, Compose and XML observations are traceable. Runs can be reopened by ID |
| MVP 2 | Device profile import/export, ADB inventory, evidence-bearing accessibility and compatibility checks, report generation | A fixture registry validates, an authorized device can be inventoried, and partial checks produce honest coverage and Markdown/JSON/HTML reports |
| MVP 3 | Read-only dashboard and GitHub Issue/branch/commit/draft PR workflow | CLI and dashboard agree on runs, outbound tests prove grant enforcement, retry tests prove Issue deduplication, and an isolated fixture branch maps to verified implementation |
| v1 expansion | Web Twin, scenario execution, visual regression, parity, performance/security/privacy audits, benchmarks, release-readiness and history | Native/twin cross-checks and release gates work against reviewed specs and evidence. Shipping remains an approved manual step |
| Later | Flutter/React Native adapters, provider and multi-agent orchestration | Adapter conformance succeeds and grant, cancellation, data-separation and budget tests pass |

Before implementing an actionable item, create or reuse its GitHub Issue. The foundation belongs to [Issue #1](https://github.com/hamidtech/android-evolution-toolkit/issues/1). Runtime delivery is tracked across [Issue #3](https://github.com/hamidtech/android-evolution-toolkit/issues/3), [Issue #4](https://github.com/hamidtech/android-evolution-toolkit/issues/4) and [Issue #5](https://github.com/hamidtech/android-evolution-toolkit/issues/5).

## Local workflows and extensions

The local runtime covers project registration and an isolated workspace, Android source inventory, ADB profiles, local audit checks, evidence history, interactive HTML reports, loopback dashboard, a state-based Web Twin, test fixtures, instrumented test invocation, image comparison, parity, trace impact and benchmark intake. Issue creation, branch/worktree and draft PR operations have explicit apply controls. Apache-2.0 attribution and citation are configured.

Expand native UI coverage with a maintainer-approved pilot and reviewed device matrix. Add deeper Gradle variant analysis, browser-driven scenario evidence, device/performance collectors and benchmark comparison protocols as evidence sources stabilize. The pipeline coordinates allowlisted local audit jobs sequentially. Autonomous agent dispatch, alternate framework adapters, and private workspace synchronization remain future extensions. The provider command sends only an explicitly selected prompt after a preview and separate grant.

## Decisions for human review

| Decision | Proposed starting point | Impact |
| --- | --- | --- |
| Desktop support and packaging | Windows first alongside Linux integration tests. Confirm macOS and executable packaging before release | Tool discovery, filesystem behavior and maintenance matrix |
| Dashboard expansion | Current read-only Python loopback server with HTML and JavaScript. Review any interactive write operations independently | Local security model |
| Persistence and migration | JSON files for canonical data initially. Add SQLite if indexing or concurrency warrants it | Recovery and upgrade strategy |
| Representative device baseline | Review test dimensions, available hardware and sourced candidate profiles before declaring baseline | Coverage, cost and reproducibility |
| MVP launch audit gates | Approve measured metrics, severity thresholds and minimum coverage against representative baseline runs | Comparability and release decisions |
| Native/Web Twin pilot | Start with a synthetic app and approve a real pilot checkout and behavior scope afterward | Data consent and evidence fidelity |
| GitHub authentication | Use GitHub CLI for operator-initiated operations. Review narrower GitHub App credentials for future automation | Credential storage, permission management and automation |
| External providers | Start disabled. Require explicit data classes, provider budget and retention review before enabling | Privacy, cost and incident response |

The repository default branch is `main`. The current work is on `feat/aet-foundation`. The read-only dashboard uses the Python HTTP server on loopback. AET has no deployment configuration.
