# AET product requirements

AET serves Android maintainers who need repeatable, local evidence and controlled changes across independent projects. Version 1 covers Kotlin, Java, Jetpack Compose and XML Views within Native Android. A versioned adapter interface reserves extension points for Flutter and React Native.

| ID | Requirement | Acceptance |
| --- | --- | --- |
| REQ-01 | Select an existing checkout from CLI and loopback dashboard | Both interfaces target the same registry and use cases. Read-only run leaves the checkout unchanged |
| REQ-02 | Keep independent project workspaces | Two projects have separate config, reports, evidence and run IDs. The registry rejects unsafe root overlap |
| REQ-03 | Discover and inventory Native Android | Fixture suite covers Kotlin-only, Java-only, Compose, XML Views and mixed projects. Unsupported features remain explicit |
| REQ-04 | Prototype approved designs as a Web Twin | Twin runs scenarios in two viewports, supports tokens and responsive states, and emits mapped behavior evidence |
| REQ-05 | Apply approved behavior to native code | A native worktree change links approved specs, tokens, components and tests to an existing Issue and verification |
| REQ-06 | Test representative devices and access conditions | Matrix identifies untested cases across form factors, display variants, orientations and accessibility conditions |
| REQ-07 | Audit and benchmark with evidence | Findings validate against their contract, missing metrics report Not Measured, and claims have explicit provenance |
| REQ-08 | Track and assess change impact | A selected requirement or planned edit traverses affected components, scenarios, tests, Issues and verification |
| REQ-09 | Support Issue, branch, commit and PR workflows | Every actionable change has an Issue. Side-effect plans show their destination and scope before authorized execution |
| REQ-10 | Deliver reproducible reports | JSON, Markdown and interactive HTML refer to one run and identify source revision, configuration and evidence |
| REQ-11 | Control data and external AI | Default run requires no upload or AI provider. Each outward action uses an explicit destination and grant |
| REQ-12 | Assess cross-target parity and release readiness | Known parity exceptions and missing gates remain visible. Publishing and releasing require explicit approval |

## Main workflow

1. Select a local checkout and create a workspace outside it.
2. Inspect the project, then review missing prerequisites or uncertain discoveries.
3. Run the selected audits and inspect evidence attached to findings.
4. Review proposed specifications and a Web Twin for approved UI changes.
5. Link work to an Issue, review impact and implement in an isolated native worktree.
6. Verify results and review readiness gates before merge or release.

The foundation delivers the subset identified in the [roadmap](AET-Development-Roadmap.md). Fleet management, hosted multi-user operation and production Web Twin distribution fall outside v1 scope.
