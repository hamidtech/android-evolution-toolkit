# AET master architecture

AET runs on the operator's machine against explicitly selected projects. CLI and dashboard call the same application use cases. A run receives a versioned project configuration, explicit capability grants and a bounded execution context. Outputs belong to the selected project's workspace. The source checkout and AET installation have independent lifecycles.

```mermaid
flowchart TD
    CLI["CLI"] --> USE["Application use cases"]
    UI["Loopback dashboard"] --> USE
    USE --> RUN["Run coordinator"]
    RUN --> ENG["Engineering modules"]
    RUN --> WS["Project workspace"]
    ENG --> PORT["Framework adapter ports"]
    ENG --> DATA["Artifacts and trace graph"]
    ENG --> EXT["Optional integration ports"]
    PORT --> SRC["Selected Android checkout and tools"]
    DATA --> WS
    EXT --> GH["GitHub and configured providers"]
```

The CLI and core compile independently of Android SDK tooling. The Native Android adapter owns Gradle conventions, Android tools and UI toolkit evidence. GitHub has a separate port. Reverse dependencies are prohibited. The adapter and integrations return versioned artifacts or explicit unavailable states. See the [adapter contract](AET-Framework-Adapter-Contract.md) and [technical specifications](AET-Technical-Specifications.md).

## Module contracts

The registry assigns a workspace and project ID. The coordinator supplies project scope, read/write grants, time budget and run ID to each interface below. Artifacts are versioned. The names below define planned application ports. The [technical specifications](AET-Technical-Specifications.md) and [roadmap](AET-Development-Roadmap.md) describe the implemented local workflow and the remaining extension points.

| Module and responsibility | Interface, input and output | Dependencies | Failure handling | Acceptance test |
| --- | --- | --- | --- | --- |
| 1. Project Registry resolves project identity and workspace placement | `register/open(ProjectConfig) → ProjectHandle` with canonical roots and adapter ID | Workspace policy, filesystem | Reject aliases, overlaps and unsafe paths before creating files. Retry returns existing identity | Register two synthetic roots, reopen each by ID, and reject overlapping source and workspace paths |
| 2. Project Discovery identifies frameworks and tool prerequisites | `discover(ProjectHandle) → Discovery` with relative evidence paths and warnings | Adapter, registry | Return inconclusive when inspection is incomplete and evidence cannot establish detection | Discover a multi-module fixture, classify a generic Gradle checkout, and exercise inaccessible inputs |
| 3. Reverse Engineering inventories architecture, flows and UI | `inventory(Discovery, InspectionGrants) → ProjectProfile` with components, evidence and unknowns | Discovery, adapter | Record unsupported surfaces and continue independent steps after failure | Compare inventories for known Compose/XML fixtures and verify every extracted claim has a source |
| 4. Specification Engine turns observations and decisions into reviewable requirements | `propose(ProjectProfile, ApprovedDecisions) → SpecificationSet` with requirements, component references and criteria | Inventory, traceability | Keep proposals pending and block promotion if evidence or approval is missing | A changed observation creates a new revision while prior approved requirements remain addressable |
| 5. Web Twin represents approved behavior in a browser | `build(ApprovedSpecificationSet, Tokens, Scenarios) → TwinBundle` with provenance and runnable preview | Specifications, scenario factory | Report unsupported native interactions as parity gaps and block acceptance of affected scenarios | Exercise responsive layouts and functional scenarios against the approved spec, then export linked evidence |
| 6. Scenario & Test Data Factory creates deterministic test inputs | `prepare(Scenario, Seed, FixturePolicy) → FixtureBundle` with digest and assertions | Specifications, security policy | Reject unsupported conditions or disallowed fixture data before running | Regenerate identical fixture bytes from the same seed and prove isolation between cases |
| 7. Device Compatibility Lab manages profiles and assignments | `import/list/detect/plan(DeviceRegistry, Constraints) → CoveragePlan` with profile/configuration references | JSON contracts, Android device port | Return unavailable or unverified states for absent or unauthorized devices and incomplete sources | Import/export a valid mixed matrix, reject invalid fixtures and report uncovered dimensions |
| 8. Functional Testing drives approved scenarios | `execute(Scenario, FixtureBundle, Target) → TestResult` with assertions and evidence | Adapter, twin, fixtures, device lab | Distinguish assertion failure, unavailable prerequisites and timeout | Run happy, edge and permission-denied cases with stable assertion IDs |
| 9. Visual Regression compares captures to reviewed baselines | `compare(Capture, Baseline, Tolerance) → VisualResult` with masked diff and environment metadata | Scenario execution, device lab | Return not measured for unstable or unmatched environments | Verify known image diffs and confirm a mismatched device profile cannot produce a pass |
| 10. Accessibility assesses automation and manual observations | `assess(Target, Rules, ManualEvidence) → Findings` with evidence and coverage | Adapter, scenarios | Mark manual-only checks unmeasured until reviewed | Detect a known missing label and retain unexecuted screen-reader flows as unmeasured |
| 11. Audit Orchestrator runs checks and aggregates findings | `audit(AuditPlan, ProjectHandle) → AuditReport` with check states and metrics | Discovery, testing ports, security governance | Mark partial results on independent check failures and preserve evidence | Fail one checker and verify healthy sibling results remain available with correct coverage |
| 12. Product Intelligence derives gaps and trends from evidence | `evaluate(AuditHistory, MetricPolicy, Specs) → ProductAssessment` with scoring inputs and change explanations | Audit, history, reporting | Report insufficient coverage and retain missing metric reasons | Recompute configured scores by hand and reproduce trends across eligible runs |
| 13. Competitive Benchmark records comparable scenarios and sources | `benchmark(Protocol, Observations) → BenchmarkSet` with claimant, context and classification | Scenarios, evidence, approved external sources | Flag incomparable runs and unverified claims | Omit unsupported quantitative comparisons and trace every verified fact to dated evidence |
| 14. Traceability links immutable artifact revisions | `record/query(Nodes, Edges) → TraceGraph` with references to run and workspace artifacts | Contracts, project store | Reject missing references and invalid lineage order before commit | Traverse a full requirement-to-verification fixture and reject dangling lineage |
| 15. Change Impact identifies affected work before edits | `estimate(ChangeSet, TraceGraph) → ImpactPlan` with reasons and tests | Traceability, source mapping | Flag unknown ownership and inherited mappings for review | Compare graph results against a known shared component change and list untracked paths |
| 16. Backlog Manager deduplicates findings and links Issues | `reconcile(Findings, RemoteIssueIndex, Approval) → IssuePlan/Receipt` | Audit, traceability, GitHub port | Persist an uncertain mutation receipt and reconcile remotely before retry | Simulate response loss, recover the original Issue by marker, and avoid a duplicate |
| 17. Android Implementation prepares native changes | `apply(ApprovedIssue, Specs, ImpactPlan, WorktreeGrant) → ChangeReceipt` | Native adapter, Git, policy and tests | Block incorrect base, dirty target or absent grants. Preserve scratch evidence on failure | Use an isolated fixture worktree and verify source branch and original checkout are unchanged |
| 18. Cross-platform Parity compares behavior across targets | `compare(Contract, ResultSetByTarget) → ParityReport` | Twin, adapter, functional and visual testing | Record unsupported target behavior and missing evidence separately | Compare twin/native outcomes and retain platform-approved differences with reason |
| 19. Reporting renders immutable run data | `render(RunRecord, Artifacts, Format) → ReportBundle` for JSON, Markdown and interactive HTML | History, schema, evidence | Fail with missing-artifact references and preserve canonical input | Re-render a run with the same versions, verify matching normalized output and escaped HTML |
| 20. Release Readiness evaluates configured gates | `evaluate(ReleasePolicy, EvidenceSet) → GateReport` with pass, fail or unknown and blockers | Audit, regression, parity, governance | Block readiness if a mandatory gate fails or has no evidence | Missing device run prevents readiness and no publication operation occurs |
| 21. Security & Privacy Governance enforces operation grants | `authorize(Operation, Context, Grant) → PolicyDecision` with reason | Config, identity, local policy | Deny unknown actions and disallowed data recipients | Attempt out-of-root reads, unapproved egress and mutation without a grant |
| 22. Multi-Agent Orchestrator dispatches bounded jobs | `dispatch(Plan, RoleGrants, Budgets) → TaskResults` with provenance | Policy, run coordinator, history | Cancel or time out jobs, retain partial outputs, and keep unapproved mutations blocked | Exhaust budget in one job, verify no side effects spill across tasks or projects |
| 23. Execution History & Cost records runs and measured usage | `append/query(RunEvents) → RunRecord/History` with tools, elapsed time, budgets and cost | Workspace store, artifacts and provider receipts | Recover interrupted runs and report absent usage as unknown | Kill a writer during a run, recover without promoting incomplete output, and preserve prior runs |
| 24. AET Self-Validation checks toolkit and adapters | `verify(ContractManifest, Fixtures) → ConformanceReport` | Schemas, CLI, adapter contract | Fail the gate on incompatibility with supported versions and list exact artifacts | Execute current and supported prior fixtures through CLI and adapter conformance entry points |

Core records and security policy have no dependencies on presentation or vendor SDKs. Modules may share typed artifact contracts and use-case ports. Each external adapter has bounded execution and supplies capability and provenance. The run coordinator owns lifecycle and access. Module-specific failure never grants additional permissions.
