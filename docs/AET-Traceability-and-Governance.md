# AET traceability and governance

```mermaid
flowchart TD
    R["Requirement"] --> S["Specification"]
    S --> C["Component"]
    C --> SC["Scenario"]
    SC --> T["Test"]
    T --> F["Finding"]
    F --> I["GitHub Issue"]
    I --> X["Native implementation"]
    X --> V["Verification"]
```

Use stable project-scoped IDs and revision-specific references. Nodes use the [trace graph schema](../aet/schemas/trace-graph.schema.json). `lineage` edges follow the stage order, allowing explicit stage skips for paths without findings. `affects` edges represent dependencies and may form cycles. Validate unique IDs, valid endpoints, project scope, lineage acyclicity and referential integrity during persistence. Verification includes the test result and exact run/context. Shared components and tests may have multiple parents. Record new revisions and supersession decisions while preserving prior evidence.

## Impact analysis

Resolve proposed changes to requirement, component or source mapping nodes. Traverse reverse lineage to origins and forward lineage and dependent `affects` edges to observations, tests and gates. For an `affects` edge A → B, changes to A may affect B. Use a visited set for cycles. Return impacted nodes and the reason path, required verification, and unknown paths for review. Save the plan before modifying the worktree.

## Controlled GitHub lifecycle

1. Match findings and proposals against existing Issues. Adopt existing Issue references where appropriate. Obtain the authorized destination before creating an Issue for actionable work.
2. Record Issue number, base ref and commit, scope, and grant. Create an isolated branch/worktree. Record state before edits.
3. Link commits and the draft PR to the Issue and identify the exact verification run. Approval to implement does not grant authority to merge or release.
4. Keep review decisions tied to approved head SHA, scope and timestamp. If the reviewed head changes, obtain renewed approval for merge. Publication and release each require explicit approval.

Use a provider port for Issues, branches, commits and PRs. Remote writes use an operation key scoped by repo, project and action. Use deterministic Issue markers, verify remote existing objects after ambiguous outcomes, and resume using recorded receipts. Use guarded ref updates and retain original worktree status. When the host cannot perform an operation, persist the intended action and report the limitation. Review remote visibility and redact protected evidence before posting. [GitHub CLI Issue creation](https://cli.github.com/manual/gh_issue_create) · [GitHub CLI pull request creation](https://cli.github.com/manual/gh_pr_create)
